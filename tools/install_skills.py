#!/usr/bin/env python3
"""Install the Agent Sprite Forge skills into an agent's skills folder, or check an install for drift.

  python tools/install_skills.py --check --host claude      report drift; exit 1 if any (default mode)
  python tools/install_skills.py --apply --host claude      back up, then replace the installed skills
  python tools/install_skills.py --apply --dest .claude/skills --skills generate2dsprite,generate2dmap

Hosts: claude (~/.claude/skills), codex ($CODEX_HOME/skills, default ~/.codex/skills), grok
($GROK_HOME/skills, default ~/.grok/skills) and agents (~/.agents/skills); --dest names any
other skills folder. Only the skill folders of this checkout are managed (those with a
SKILL.md); other skills in the destination are never touched.

Copied: every file of each skill except __pycache__, *.pyc/*.pyo, dot files and OS junk,
so a working tree never ships bytecode. --apply first copies each installed skill folder it
will replace to a backup folder beside the skills folder (--backup-dir to choose; it must not
exist), stages the new copies beside the skills folder, swaps them in and writes
<skills folder>/.agent-sprite-forge.install.json (every file with its sha256, the source
commit). Any failure restores the previous folders and writes no manifest.

Applying a subset (--skills) merges into the existing manifest instead of replacing it:
the skills that were not applied keep their recorded files, hashes and source, so drift
checks and the doctor still cover the whole install. The top-level "source" then means
the latest apply; "skillSources" records each skill's own source.

--check compares the checkout with the installed copies: missing, changed (marked "edited
locally" when the installed file no longer matches the manifest, "outdated" when the
checkout moved on) and extra files. What an install never ships is never drift either:
__pycache__ and bytecode that running an installed skill writes, dot files and OS junk
are skipped on both sides (D24). forge_doctor.py reads the same manifest to report local
drift with the same rule. Without --skills the check covers what is installed: the skills the
manifest records and those with a folder there; a note names the others. Without a readable
manifest it covers every skill of the checkout. Stdlib only.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import uuid

TOOL = "install_skills/1.0"
MANIFEST = ".agent-sprite-forge.install.json"
MANIFEST_SCHEMA = "agent-sprite-forge.install.v1"
SKIP_DIRS = frozenset({"__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache", ".git", "node_modules"})
SKIP_FILES = frozenset({"Thumbs.db", "desktop.ini"})
SKIP_SUFFIXES = frozenset({".pyc", ".pyo"})
REPO = Path(__file__).resolve().parents[1]


class InstallError(Exception):
    """A request this tool refuses; nothing was changed."""


def _local_utf8_stdio() -> None:
    """Never crash on an unencodable character; this tool itself prints ASCII."""
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="backslashreplace")


def _ascii(text: object) -> str:
    """Console-safe ASCII (Appendix D): non-ASCII characters, such as a user name in a path, become
    backslash escapes on every console code page, not only on one that cannot encode them."""
    return str(text).encode("ascii", "backslashreplace").decode("ascii")


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def shipped(relative: Path) -> bool:
    """Whether a file inside a skill folder belongs in an install."""
    if any(part in SKIP_DIRS or part.startswith(".") for part in relative.parts[:-1]):
        return False
    name = relative.name
    return not (name.startswith(".") or name in SKIP_FILES or Path(name).suffix.lower() in SKIP_SUFFIXES)


def skill_files(folder: Path, *, everything: bool = False) -> dict[str, str]:
    """{posix path relative to the skills root: sha256} for one skill folder."""
    files = {}
    for path in sorted(folder.rglob("*")):
        relative = path.relative_to(folder)
        if path.is_file() and (everything or shipped(relative)):
            files[(Path(folder.name) / relative).as_posix()] = sha256_file(path)
    return files


def source_skills(source: Path, wanted: list[str] | None) -> list[str]:
    available = sorted(p.name for p in source.iterdir() if p.is_dir() and (p / "SKILL.md").is_file())
    if not available:
        raise InstallError(f"no skill folders with a SKILL.md in {source}")
    if wanted is None:
        return available
    unknown = sorted(set(wanted) - set(available))
    if unknown:
        raise InstallError(f"not a skill of this checkout: {', '.join(unknown)} (have {', '.join(available)})")
    return sorted(set(wanted))


def destination(args: argparse.Namespace) -> Path:
    if args.dest:
        return Path(args.dest).expanduser()
    home = Path.home()
    roots = {"claude": home / ".claude", "agents": home / ".agents",
             "codex": Path(os.environ.get("CODEX_HOME") or home / ".codex").expanduser(),
             "grok": Path(os.environ.get("GROK_HOME") or home / ".grok").expanduser()}
    return roots[args.host] / "skills"


def read_manifest(dest: Path) -> dict | None:
    try:
        data = json.loads((dest / MANIFEST).read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) and isinstance(data.get("files"), list) else None


def _preserved_manifest(dest: Path, skills: list[str], *, complete: bool) -> tuple[list[str], list[dict], dict]:
    """(skills, files, sources) recorded in the existing manifest for the skills this apply
    does not replace, so a partial apply keeps the rest of the install on record.

    A manifest that exists but cannot be read, or whose preserved entries are malformed,
    is refused for a partial apply: overwriting it would silently drop the other skills'
    records, which is the very loss this merge exists to prevent. A complete apply (every
    skill of the checkout) may still overwrite it, which keeps --apply usable as the
    recovery path. Identical duplicate entries are the one harmless defect and are folded."""
    if not (dest / MANIFEST).exists():
        return [], [], {}
    old = read_manifest(dest)
    recorded = old.get("skills") if old is not None else None
    if old is None or not isinstance(recorded, list):
        if complete:
            return [], [], {}
        raise InstallError(f"the existing install manifest {dest / MANIFEST} cannot be read; "
                           "apply every skill to replace it, or remove it first")
    applied = set(skills)
    preserved: set[str] = set()
    malformed = False
    for name in recorded:
        if not isinstance(name, str) or not name or "/" in name or "\\" in name or name in (".", ".."):
            malformed = True
        elif name not in applied:
            preserved.add(name)
    files: list[dict] = []
    seen: dict[str, str] = {}
    for item in old["files"]:
        path = item.get("path") if isinstance(item, dict) else None
        if isinstance(path, str) and path.split("/")[0] in applied:
            continue  # replaced by this apply; its old record no longer matters
        digest = item.get("sha256") if isinstance(item, dict) else None
        parts = path.split("/") if isinstance(path, str) else []
        if (len(parts) < 2 or "" in parts or "." in parts or ".." in parts or "\\" in path
                or (len(path) > 1 and path[1] == ":") or not isinstance(digest, str)
                or len(digest) != 64 or any(char not in "0123456789abcdef" for char in digest)):
            malformed = True
            continue
        if path in seen:
            malformed = malformed or seen[path] != digest
            continue
        entry = {"path": path, "sha256": digest}
        size = item.get("bytes")
        if isinstance(size, int) and not isinstance(size, bool) and size >= 0:
            entry["bytes"] = size
        seen[path] = digest
        files.append(entry)
        preserved.add(parts[0])
    if malformed:
        if complete:
            return [], [], {}
        raise InstallError(f"the existing install manifest {dest / MANIFEST} is malformed; "
                           "apply every skill to replace it, or remove it first")
    raw_sources = old.get("skillSources")
    if isinstance(raw_sources, dict):
        sources = {name: raw_sources[name] for name in preserved if isinstance(raw_sources.get(name), dict)}
    elif isinstance(old.get("source"), dict):
        sources = {name: old["source"] for name in preserved}
    else:
        sources = {}
    return sorted(preserved), files, sources


def source_commit(source: Path) -> dict:
    """The checkout's commit and whether its skills differ from it (None when git is unavailable)."""
    def git(*command: str) -> str | None:
        try:
            result = subprocess.run(["git", *command], cwd=source, capture_output=True, text=True, encoding="utf-8",
                                    errors="replace", timeout=10, stdin=subprocess.DEVNULL)
        except (OSError, subprocess.SubprocessError):
            return None
        return result.stdout.strip() if result.returncode == 0 else None

    commit = git("rev-parse", "HEAD")
    status = git("status", "--porcelain", "--", ".") if commit else None
    return {"commit": commit, "dirty": None if status is None else bool(status)}


def drift(source: Path, dest: Path, skills: list[str]) -> list[tuple[str, str]]:
    """[(kind, path)] where kind is missing, changed (edited locally), changed (outdated),
    changed or extra; an empty list means the install matches the checkout. Installed files that
    an install never ships (shipped() is false: __pycache__, bytecode, dot files, OS junk) are not
    extras: running an installed skill writes them (D24)."""
    manifest = read_manifest(dest)
    installed_as = {item["path"]: item.get("sha256") for item in manifest["files"]} if manifest else {}
    problems = []
    for skill in skills:
        wanted = skill_files(source / skill)
        present = skill_files(dest / skill) if (dest / skill).is_dir() else {}
        for path, digest in wanted.items():
            if path not in present:
                problems.append(("missing", path))
            elif present[path] != digest:
                recorded = installed_as.get(path)
                kind = ("changed (edited locally)" if recorded and recorded != present[path]
                        else "changed (outdated)" if recorded else "changed")
                problems.append((kind, path))
        problems += [("extra", path) for path in present if path not in wanted]
    return problems


def installed_skills(source: Path, dest: Path) -> list[str]:
    """The skills a check without --skills covers: those of this checkout that the manifest
    records or that have a folder in the destination. Every skill when there is no readable
    record of an install, so an empty destination still fails the check."""
    available = source_skills(source, None)
    recorded = (read_manifest(dest) or {}).get("skills")
    if not isinstance(recorded, list):
        return available
    return [name for name in available if name in recorded or (dest / name).is_dir()] or available


def _copy_verified(source: Path, target: Path, digest: str) -> None:
    """Exclusive copy with fsync; the copy must hash to the source's sha256."""
    target.parent.mkdir(parents=True, exist_ok=True)
    with open(source, "rb") as reader, open(target, "xb") as writer:
        shutil.copyfileobj(reader, writer, 1 << 20)
        writer.flush()
        os.fsync(writer.fileno())
    if sha256_file(target) != digest:
        raise InstallError(f"copy of {target.name} failed sha256 verification")


def _write_manifest(dest: Path, data: dict) -> None:
    temporary = dest / f".{MANIFEST}.{uuid.uuid4().hex[:8]}.tmp"
    try:
        temporary.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        os.replace(temporary, dest / MANIFEST)
    finally:
        temporary.unlink(missing_ok=True)


def apply(source: Path, dest: Path, skills: list[str], backup_dir: Path | None) -> dict:
    """Back up, stage, swap in, then write the manifest; any failure restores the old folders."""
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    existing = [s for s in skills if (dest / s).exists()]
    backup = backup_dir or dest.parent / f"{dest.name}.asf-backup-{stamp}"
    if existing and os.path.lexists(backup):
        raise InstallError(f"the backup folder {backup} already exists; choose another --backup-dir")
    plan = {skill: skill_files(source / skill) for skill in skills}
    available = source_skills(source, None)
    preserved_skills, preserved_files, preserved_sources = _preserved_manifest(
        dest, skills, complete=set(skills) >= set(available))
    warnings = [f"{name} is installed but has no manifest record; "
                "run a full apply to record it"
                for name in available
                if name not in skills and name not in preserved_skills
                and (dest / name / "SKILL.md").is_file()]
    for warning in warnings:
        print(_ascii(f"warning: {warning}"), file=sys.stderr)
    dest.mkdir(parents=True, exist_ok=True)
    if existing:
        backup.mkdir(parents=True)
        for skill in existing:
            shutil.copytree(dest / skill, backup / skill, symlinks=True)
    stage = dest.parent / f".{dest.name}.asf-stage-{uuid.uuid4().hex[:8]}"
    stage.mkdir()
    swapped: list[str] = []
    try:
        for skill, files in plan.items():
            for path, digest in files.items():
                _copy_verified(source / path, stage / "new" / path, digest)
        (stage / "old").mkdir()
        for skill in skills:
            if (dest / skill).exists():
                os.rename(dest / skill, stage / "old" / skill)
            swapped.append(skill)
            os.rename(stage / "new" / skill, dest / skill)
        current_source = source_commit(source)
        manifest = {"schema": MANIFEST_SCHEMA, "tool": TOOL,
                    "installedAt": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                    "source": current_source,
                    "skills": sorted(set(preserved_skills) | set(skills)),
                    "skillSources": {**preserved_sources, **{skill: current_source for skill in skills}},
                    "files": sorted(preserved_files + [{"path": path, "sha256": digest,
                                                        "bytes": (source / path).stat().st_size}
                                                       for files in plan.values() for path, digest in files.items()],
                                    key=lambda item: item["path"]),
                    "backup": backup.name if existing else None}
        _write_manifest(dest, manifest)
    except BaseException:
        for skill in reversed(swapped):  # put every replaced folder back
            if (dest / skill).exists():
                os.rename(dest / skill, stage / "new" / skill)
            if (stage / "old" / skill).exists():
                os.rename(stage / "old" / skill, dest / skill)
        if existing:  # restored, so the backup is redundant; if a restore failed it stays as the safety copy
            shutil.rmtree(backup, ignore_errors=True)
        raise
    finally:
        shutil.rmtree(stage, ignore_errors=True)
    return {"status": "applied", "dest": str(dest), "skills": skills, "files": len(manifest["files"]),
            "backup": str(backup) if existing else None, "manifest": str(dest / MANIFEST),
            **({"warnings": warnings} if warnings else {})}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="report drift and exit 1 if there is any (default)")
    mode.add_argument("--apply", action="store_true", help="back up, then install the checkout's skills")
    where = parser.add_mutually_exclusive_group(required=True)
    where.add_argument("--host", choices=("claude", "codex", "grok", "agents"), help="install into that host's skills folder")
    where.add_argument("--dest", help="any other skills folder (for example a project's .claude/skills)")
    parser.add_argument("--skills", help="comma list of skill names (default: --apply takes every "
                        "skill of the checkout, --check the installed ones)")
    parser.add_argument("--backup-dir", type=Path, help="new folder for the replaced copies "
                        "(default: <skills folder>.asf-backup-<UTC time> beside it)")
    parser.add_argument("--source", type=Path, default=REPO / "skills", help=argparse.SUPPRESS)
    return parser


def main(argv: list[str] | None = None) -> int:
    _local_utf8_stdio()
    args = build_parser().parse_args(argv)
    try:
        source = args.source.resolve()
        skills = source_skills(source, [s.strip() for s in args.skills.split(",") if s.strip()] if args.skills else None)
        dest = destination(args)
        if dest.resolve() == source:
            raise InstallError("the destination is this checkout's own skills folder")
        if args.apply:
            if args.backup_dir is not None and os.path.lexists(args.backup_dir):
                raise InstallError(f"the backup folder {args.backup_dir} already exists; choose another --backup-dir")
            summary = apply(source, dest, skills, args.backup_dir)
        else:
            available = source_skills(source, None)
            if not args.skills:
                skills = installed_skills(source, dest)
            problems = drift(source, dest, skills)
            for kind, path in problems:
                print(_ascii(f"{kind}: {path}"), file=sys.stderr)
            if not args.skills and skills != available:
                absent = ", ".join(name for name in available if name not in skills)
                print(_ascii(f"note: not installed: {absent}"), file=sys.stderr)
            if problems:
                # Name the skills when they are not all of them: a bare --apply would install the rest too.
                only = "" if skills == available else f" --skills {','.join(skills)}"
                print(_ascii(f"error: {len(problems)} file(s) differ from this checkout; run with --apply{only} to "
                             "reinstall (the old copies are backed up first)"), file=sys.stderr)
                return 1
            summary = {"status": "in-sync", "dest": str(dest), "skills": skills,
                       "files": sum(len(skill_files(source / s)) for s in skills)}
    except (InstallError, OSError) as exc:
        print(_ascii(f"error: {exc}"), file=sys.stderr)
        return 1
    except Exception as exc:  # noqa: BLE001  (D27: tracebacks are never user-facing)
        print(_ascii(f"error: internal error ({type(exc).__name__}: {exc})"), file=sys.stderr)
        return 1
    print(json.dumps(summary, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

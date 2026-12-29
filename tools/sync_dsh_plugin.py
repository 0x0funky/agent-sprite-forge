#!/usr/bin/env python3
"""Keep the DeepSeek Harness bundle's copy of the Forge skills in sync.

dsh-plugin/ is installed as a self-contained bundle, so it carries a copy of
skills/ that its DSH skill provider reads. Edit skills/ and then mirror it:

  python tools/sync_dsh_plugin.py --check    report drift; exit 1 if any (default)
  python tools/sync_dsh_plugin.py --write    mirror skills/ into dsh-plugin/skills/

--write copies new or changed files byte-for-byte and removes files that no
longer exist under skills/. Cache folders (__pycache__, .pytest_cache), *.pyc
and OS metadata files are ignored on both sides.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

IGNORED_DIRS = frozenset({"__pycache__", ".pytest_cache"})
IGNORED_SUFFIXES = frozenset({".pyc", ".pyo"})
IGNORED_NAMES = frozenset({".DS_Store", "Thumbs.db"})


@dataclass
class Report:
    missing: list[str] = field(default_factory=list)
    stale: list[str] = field(default_factory=list)
    extra: list[str] = field(default_factory=list)
    in_sync: int = 0

    @property
    def drift(self) -> int:
        return len(self.missing) + len(self.stale) + len(self.extra)


def _local_utf8_stdio() -> None:
    """Never crash on an unencodable character; this tool itself prints ASCII."""
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="backslashreplace")


def _ascii(text: object) -> str:
    return str(text).encode("ascii", "backslashreplace").decode("ascii")


def _ignored(relative: Path) -> bool:
    return (
        any(part in IGNORED_DIRS for part in relative.parts[:-1])
        or relative.name in IGNORED_NAMES
        or relative.suffix.lower() in IGNORED_SUFFIXES
    )


def _collect(folder: Path) -> dict[str, Path]:
    if not folder.is_dir():
        return {}
    found: dict[str, Path] = {}
    for path in folder.rglob("*"):
        if not path.is_file():
            continue
        relative = path.relative_to(folder)
        if not _ignored(relative):
            found[relative.as_posix()] = path
    return found


def inspect(root: Path) -> Report:
    source = _collect(root / "skills")
    mirror = _collect(root / "dsh-plugin" / "skills")
    report = Report()
    for key, path in source.items():
        other = mirror.get(key)
        if other is None:
            report.missing.append(key)
        elif other.read_bytes() != path.read_bytes():
            report.stale.append(key)
        else:
            report.in_sync += 1
    report.extra = sorted(key for key in mirror if key not in source)
    return report


def copy_atomically(source: Path, target: Path) -> None:
    """Replace target with the exact bytes of source; readers never see a partial file."""
    target.parent.mkdir(parents=True, exist_ok=True)
    data = source.read_bytes()
    handle = tempfile.NamedTemporaryFile(dir=target.parent, prefix=f".{target.name}.", suffix=".syncing", delete=False)
    temporary = Path(handle.name)
    try:
        with handle:
            handle.write(data)
        os.replace(temporary, target)
    finally:
        temporary.unlink(missing_ok=True)


def write_mirror(root: Path, report: Report) -> tuple[list[str], list[str]]:
    source = root / "skills"
    mirror = root / "dsh-plugin" / "skills"
    written: list[str] = []
    removed: list[str] = []
    for key in [*report.missing, *report.stale]:
        copy_atomically(source / key, mirror / key)
        written.append(key)
    for key in report.extra:
        (mirror / key).unlink()
        removed.append(key)
    if removed and mirror.is_dir():
        for folder in sorted((p for p in mirror.rglob("*") if p.is_dir()), key=lambda p: len(p.parts), reverse=True):
            try:
                folder.rmdir()
            except OSError:
                pass
    return written, removed


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="report drift and exit 1 if there is any (default)")
    mode.add_argument("--write", action="store_true", help="mirror skills/ into dsh-plugin/skills/")
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1],
                        help="repository root (default: the checkout containing this script)")
    return parser


def main(argv: list[str] | None = None) -> int:
    _local_utf8_stdio()
    args = build_parser().parse_args(argv)
    root = args.root.resolve()
    try:
        report = inspect(root)
        written: list[str] = []
        removed: list[str] = []
        if args.write and report.drift:
            written, removed = write_mirror(root, report)
            report = inspect(root)
    except OSError as error:
        print(_ascii(f"error: {error}"), file=sys.stderr)
        return 1
    if report.drift:
        for key in report.missing:
            print(_ascii(f"missing mirror copy: dsh-plugin/skills/{key}"), file=sys.stderr)
        for key in report.stale:
            print(_ascii(f"stale mirror copy: dsh-plugin/skills/{key}"), file=sys.stderr)
        for key in report.extra:
            print(_ascii(f"extra mirror copy: dsh-plugin/skills/{key} (no skills/{key})"), file=sys.stderr)
        print(f"error: {report.drift} DSH bundle mirror problem(s); run python tools/sync_dsh_plugin.py --write", file=sys.stderr)
        return 1
    print(json.dumps({"status": "ok", "mode": "write" if args.write else "check",
                      "files_in_sync": report.in_sync, "written": written, "removed": removed}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

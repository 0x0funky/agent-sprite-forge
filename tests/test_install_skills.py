"""tools/install_skills.py: guarded skill install with a manifest and backup, plus drift checks
(plan B22-T4; F-11, roadmap 7.2).

Hermetic: the home folder points at a temporary one; sources are small synthetic skill trees,
except one test that installs this checkout's real skills into a temporary folder.
"""
from __future__ import annotations

import importlib.util
import json
import os
import sys

import pytest

from forge_testutils import REPO_ROOT, SKILLS_DIR, run_cli

TOOL = REPO_ROOT / "tools" / "install_skills.py"
_spec = importlib.util.spec_from_file_location("forge_tools_install_skills", TOOL)
install = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(install)

SCRIPTS = SKILLS_DIR / "generate2dmedia" / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))
import forge_doctor  # noqa: E402


@pytest.fixture
def source(tmp_path):
    """Two skills with the junk a working tree accumulates, and one folder that is not a skill."""
    root = tmp_path / "checkout" / "skills"
    for skill in ("alpha", "beta"):
        (root / skill / "scripts").mkdir(parents=True)
        (root / skill / "SKILL.md").write_text(f"---\nname: {skill}\n---\n", encoding="utf-8")
        (root / skill / "scripts" / "tool.py").write_text("print('hi')\n", encoding="utf-8")
        (root / skill / "references").mkdir()
        (root / skill / "references" / "notes.md").write_text("notes\n", encoding="utf-8")
        (root / skill / "scripts" / "__pycache__").mkdir()
        (root / skill / "scripts" / "__pycache__" / "tool.cpython-313.pyc").write_bytes(b"\0bytecode")
        (root / skill / ".DS_Store").write_bytes(b"junk")
    (root / "draft").mkdir()
    (root / "draft" / "README.md").write_text("not a skill yet\n", encoding="utf-8")
    return root


@pytest.fixture
def home(tmp_path, monkeypatch):
    folder = tmp_path / "home"
    folder.mkdir()
    for name in ("HOME", "USERPROFILE"):
        monkeypatch.setenv(name, str(folder))
    monkeypatch.delenv("CODEX_HOME", raising=False)
    return folder


def run(capsys, *argv):
    code = install.main([str(a) for a in argv])
    out, err = capsys.readouterr()
    assert out.isascii() and err.isascii()
    return code, json.loads(out) if out.strip() else None, err


def test_help_works_under_cp1252():
    for encoding in ("cp1252", "cp950"):
        result = run_cli([TOOL, "--help"], encoding, timeout=120)
        assert result.returncode == 0 and result.stdout.isascii() and "--apply" in result.stdout, result.stderr


def test_temp_home_apply_works(source, home, capsys):
    code, summary, err = run(capsys, "--apply", "--host", "claude", "--source", source)
    assert code == 0, err
    dest = home / ".claude" / "skills"
    assert summary["dest"] == str(dest) and summary["skills"] == ["alpha", "beta"] and summary["backup"] is None
    installed = sorted(p.relative_to(dest).as_posix() for p in dest.rglob("*") if p.is_file())
    assert installed == [install.MANIFEST, "alpha/SKILL.md", "alpha/references/notes.md", "alpha/scripts/tool.py",
                         "beta/SKILL.md", "beta/references/notes.md", "beta/scripts/tool.py"]  # no bytecode or junk
    manifest = json.loads((dest / install.MANIFEST).read_text(encoding="utf-8"))
    assert manifest["schema"] == "agent-sprite-forge.install.v1" and manifest["skills"] == ["alpha", "beta"]
    assert {f["path"]: f["sha256"] for f in manifest["files"]}["alpha/scripts/tool.py"] == \
        install.sha256_file(source / "alpha" / "scripts" / "tool.py")
    assert run(capsys, "--check", "--host", "claude", "--source", source)[0] == 0
    assert not list(dest.parent.glob(".skills.asf-stage-*"))


def test_drift_detected(source, home, capsys):
    dest = home / ".codex" / "skills"
    assert run(capsys, "--apply", "--host", "codex", "--source", source)[0] == 0
    (dest / "alpha" / "scripts" / "tool.py").write_text("print('edited')\n", encoding="utf-8")
    (dest / "alpha" / "scripts" / "__pycache__").mkdir()
    (dest / "alpha" / "scripts" / "__pycache__" / "tool.cpython-313.pyc").write_bytes(b"\0")
    (dest / "alpha" / "references" / "stray.md").write_text("not from the checkout\n", encoding="utf-8")
    (dest / "beta" / "references" / "notes.md").unlink()
    (source / "beta" / "SKILL.md").write_text("---\nname: beta\n---\nnew text\n", encoding="utf-8")
    code, _, err = run(capsys, "--check", "--host", "codex", "--source", source)
    assert code == 1
    assert "changed (edited locally): alpha/scripts/tool.py" in err
    assert "extra: alpha/references/stray.md" in err
    assert "__pycache__" not in err  # bytecode that running the skill writes is never drift (D24)
    assert "missing: beta/references/notes.md" in err and "changed (outdated): beta/SKILL.md" in err
    assert "error: 4 file(s) differ" in err
    # The doctor sees the same local drift from the manifest, without the checkout.
    report = forge_doctor.diagnose(skills_root=dest, project_dir=home, run_versions=False, console_encoding="utf-8")
    drift = next(c for c in report["checks"] if c["id"] == "skills.install")
    assert drift["status"] == "WARN" and "1 changed, 1 missing, 1 extra" in drift["detail"]


def test_apply_backs_up_then_replaces(source, home, capsys):
    dest = home / ".claude" / "skills"
    (dest / "other-skill").mkdir(parents=True)
    (dest / "other-skill" / "SKILL.md").write_text("someone else's\n", encoding="utf-8")
    assert run(capsys, "--apply", "--host", "claude", "--source", source)[0] == 0
    (dest / "alpha" / "scripts" / "tool.py").write_text("print('edited')\n", encoding="utf-8")
    backup = home / "backup"
    code, summary, err = run(capsys, "--apply", "--host", "claude", "--source", source, "--backup-dir", backup)
    assert code == 0, err
    assert summary["backup"] == str(backup)
    assert (backup / "alpha" / "scripts" / "tool.py").read_text(encoding="utf-8") == "print('edited')\n"
    assert (dest / "alpha" / "scripts" / "tool.py").read_text(encoding="utf-8") == "print('hi')\n"
    assert (dest / "other-skill" / "SKILL.md").is_file() and not (backup / "other-skill").exists()
    assert run(capsys, "--check", "--host", "claude", "--source", source)[0] == 0


def test_refuses_an_existing_backup_dir(source, home, capsys):
    assert run(capsys, "--apply", "--host", "claude", "--source", source)[0] == 0
    backup = home / "backup"
    backup.mkdir()
    code, _, err = run(capsys, "--apply", "--host", "claude", "--source", source, "--backup-dir", backup)
    assert code == 1 and "already exists" in err and not list(backup.iterdir())


def test_console_text_is_ascii_for_non_ascii_paths(source, home, capsys, tmp_path):
    """r3-platform finding 4 (TEMP or a Windows user name in Chinese made test_refuses_an_existing_backup_dir fail):
    error and drift lines escape non-ASCII paths on every console code page, not only where the console cannot
    encode them (raw Big5 under cp950, raw UTF-8 under utf-8 before)."""
    (source / "alpha" / "references" / "筆記 ü.md").write_text("notes\n", encoding="utf-8")
    dest = home / ".claude" / "skills"
    assert run(capsys, "--apply", "--host", "claude", "--source", source)[0] == 0
    (dest / "alpha" / "references" / "筆記 ü.md").write_text("edited\n", encoding="utf-8")
    code, _, err = run(capsys, "--check", "--host", "claude", "--source", source)  # run() asserts ASCII
    assert code == 1 and "changed (edited locally): alpha/references/\\u7b46\\u8a18 \\xfc.md" in err
    backup = tmp_path / "備份 ü"
    backup.mkdir()
    code, _, err = run(capsys, "--apply", "--host", "claude", "--source", source, "--backup-dir", backup)
    assert code == 1 and "\\u5099\\u4efd \\xfc already exists" in err
    for encoding in ("cp950", "utf-8", "cp1252"):
        result = run_cli([TOOL, "--apply", "--host", "claude", "--source", source, "--backup-dir", backup], encoding,
                         env={"HOME": str(home), "USERPROFILE": str(home)}, timeout=120)
        assert result.returncode == 1 and result.stderr.isascii(), (encoding, result.stderr)
        assert "\\u5099\\u4efd \\xfc already exists" in result.stderr, (encoding, result.stderr)


def test_a_failed_apply_restores_everything(source, home, capsys, monkeypatch):
    dest = home / ".claude" / "skills"
    assert run(capsys, "--apply", "--host", "claude", "--source", source)[0] == 0
    (dest / "alpha" / "scripts" / "tool.py").write_text("print('mine')\n", encoding="utf-8")
    before = {p.relative_to(dest).as_posix(): p.read_bytes() for p in dest.rglob("*") if p.is_file()}
    real_copy, calls = install._copy_verified, []

    def flaky(source_path, target, digest):
        calls.append(target)
        if len(calls) == 4:
            raise OSError("disk full")
        real_copy(source_path, target, digest)

    monkeypatch.setattr(install, "_copy_verified", flaky)
    code, _, err = run(capsys, "--apply", "--host", "claude", "--source", source, "--backup-dir", home / "backup")
    assert code == 1 and "disk full" in err
    after = {p.relative_to(dest).as_posix(): p.read_bytes() for p in dest.rglob("*") if p.is_file()}
    assert after == before  # the old install and its manifest are untouched
    assert not (home / "backup").exists() and not list(dest.parent.glob(".skills.asf-stage-*"))
    monkeypatch.setattr(install, "_copy_verified", real_copy)
    real_rename, renames = os.rename, []

    def failing_swap(source_path, target):
        renames.append(target)
        if len(renames) == 3:  # alpha swapped in, then beta's old copy cannot move
            raise OSError("folder in use")
        real_rename(source_path, target)

    monkeypatch.setattr(install.os, "rename", failing_swap)
    code, _, err = run(capsys, "--apply", "--host", "claude", "--source", source)
    monkeypatch.setattr(install.os, "rename", real_rename)
    assert code == 1 and "folder in use" in err
    assert {p.relative_to(dest).as_posix(): p.read_bytes() for p in dest.rglob("*") if p.is_file()} == before


def test_check_after_installing_some_skills_covers_those(source, home, capsys):
    """Issue 103: after --apply --skills alpha into an empty folder, a bare --check called every file of
    beta missing and advised an --apply that would have installed it, while the doctor said OK."""
    dest = home / ".claude" / "skills"
    here = ("--host", "claude", "--source", source)
    assert run(capsys, "--apply", *here, "--skills", "alpha")[0] == 0
    code, summary, err = run(capsys, "--check", *here)
    assert code == 0 and summary["status"] == "in-sync" and summary["skills"] == ["alpha"] and summary["files"] == 3, err
    assert err.splitlines() == ["note: not installed: beta"]
    report = forge_doctor.diagnose(skills_root=dest, project_dir=home, run_versions=False, console_encoding="utf-8")
    assert next(c for c in report["checks"] if c["id"] == "skills.install")["status"] == "OK"
    assert run(capsys, "--check", *here, "--skills", "alpha,beta")[0] == 1  # asked for by name: beta is missing
    # Real drift is still found, and the advice does not install beta.
    (dest / "alpha" / "scripts" / "tool.py").write_text("print('edited')\n", encoding="utf-8")
    for named in ((), ("--skills", "alpha")):
        code, _, err = run(capsys, "--check", *here, *named)
        assert code == 1 and "changed (edited locally): alpha/scripts/tool.py" in err and "missing" not in err
        assert "error: 1 file(s) differ from this checkout; run with --apply --skills alpha to reinstall" in err
    # A recorded skill whose folder is gone is missing, not "not installed".
    install.shutil.rmtree(dest / "alpha")
    code, _, err = run(capsys, "--check", *here)
    assert code == 1 and "missing: alpha/SKILL.md" in err and "missing: beta" not in err


def test_check_covers_a_skill_folder_without_a_record(source, home, capsys):
    dest = home / ".claude" / "skills"
    here = ("--host", "claude", "--source", source)
    assert run(capsys, "--apply", *here, "--skills", "alpha")[0] == 0
    install.shutil.copytree(source / "beta", dest / "beta")
    code, summary, err = run(capsys, "--check", *here)
    assert code == 0 and summary["skills"] == ["alpha", "beta"] and err == ""
    (dest / "beta" / "SKILL.md").write_text("other text\n", encoding="utf-8")
    code, _, err = run(capsys, "--check", *here)
    assert code == 1 and "changed: beta/SKILL.md" in err and "run with --apply to reinstall" in err


@pytest.mark.parametrize("record", ["{broken", '{"files": []}', '{"files": [], "skills": []}'])
def test_check_without_a_usable_record_covers_every_skill(source, home, capsys, record):
    dest = home / ".claude" / "skills"
    dest.mkdir(parents=True)
    (dest / install.MANIFEST).write_text(record, encoding="utf-8")
    code, _, err = run(capsys, "--check", "--host", "claude", "--source", source)
    assert code == 1 and "missing: alpha/SKILL.md" in err and "missing: beta/SKILL.md" in err and "note:" not in err


def test_requests_that_are_refused(source, home, capsys):
    code, _, err = run(capsys, "--check", "--host", "claude", "--source", source, "--skills", "alpha,nope")
    assert code == 1 and "not a skill of this checkout: nope" in err
    code, _, err = run(capsys, "--check", "--dest", source, "--source", source)
    assert code == 1 and "own skills folder" in err
    code, _, err = run(capsys, "--check", "--host", "grok", "--source", source)
    assert code == 1 and "missing: alpha/SKILL.md" in err  # nothing installed yet is drift too


def test_installs_this_checkout_into_a_temp_folder(tmp_path, capsys):
    dest = tmp_path / "skills"
    code, summary, err = run(capsys, "--apply", "--dest", dest)
    assert code == 0, err
    names = sorted(p.name for p in SKILLS_DIR.iterdir() if (p / "SKILL.md").is_file())
    assert summary["skills"] == names
    assert not list(dest.rglob("__pycache__")) and not list(dest.rglob("*.pyc"))
    assert run(capsys, "--check", "--dest", dest)[0] == 0
    report = forge_doctor.diagnose(skills_root=dest, project_dir=tmp_path, run_versions=False, console_encoding="utf-8")
    assert next(c for c in report["checks"] if c["id"] == "skills.install")["status"] == "OK"
    assert next(c for c in report["checks"] if c["id"] == "skills.vendored")["status"] == "OK"


def test_running_an_installed_skill_is_not_drift(source, home, capsys):
    """D24 (reviewer: install, run the installed generate_media.py --help, then --check exits 1 and the doctor
    WARNs): bytecode, dot files and OS junk that using a skill or browsing it leaves behind are not drift, for
    install_skills --check and for forge_doctor's skills.install alike."""
    dest = home / ".claude" / "skills"
    assert run(capsys, "--apply", "--host", "claude", "--source", source)[0] == 0
    for skill in ("alpha", "beta"):
        cache = dest / skill / "scripts" / "__pycache__"
        cache.mkdir()
        (cache / "tool.cpython-313.pyc").write_bytes(b"\0bytecode")
        (dest / skill / "scripts" / "tool.cpython-310.pyo").write_bytes(b"\0")
        (dest / skill / ".DS_Store").write_bytes(b"junk")
        (dest / skill / "references" / "Thumbs.db").write_bytes(b"junk")
        (dest / skill / "references" / "desktop.ini").write_bytes(b"junk")
    code, summary, err = run(capsys, "--check", "--host", "claude", "--source", source)
    assert code == 0 and summary["status"] == "in-sync", err
    report = forge_doctor.diagnose(skills_root=dest, project_dir=home, run_versions=False, console_encoding="utf-8")
    install_check = next(c for c in report["checks"] if c["id"] == "skills.install")
    assert install_check["status"] == "OK", install_check


def test_partial_apply_keeps_the_other_skills_on_record(source, home, capsys):
    """Applying one skill must not erase the other's manifest entries: the doctor and
    --check keep covering the whole install, with each skill's own source recorded.
    A manifest from before skillSources existed keeps its top-level source for the
    preserved skill, and consecutive subset applies accumulate."""
    dest = home / ".claude" / "skills"
    assert run(capsys, "--apply", "--host", "claude", "--source", source)[0] == 0
    legacy = json.loads((dest / install.MANIFEST).read_text(encoding="utf-8"))
    legacy.pop("skillSources", None)
    legacy["source"] = {"commit": "0ldc0mmit", "dirty": False}
    (dest / install.MANIFEST).write_text(json.dumps(legacy), encoding="utf-8")
    (dest / "beta" / "scripts" / "tool.py").write_text("print('edited')\n", encoding="utf-8")
    code, summary, err = run(capsys, "--apply", "--host", "claude", "--source", source,
                             "--skills", "alpha", "--backup-dir", home / "backup-alpha")
    assert code == 0 and summary["skills"] == ["alpha"], err
    manifest = json.loads((dest / install.MANIFEST).read_text(encoding="utf-8"))
    assert manifest["skills"] == ["alpha", "beta"]
    recorded = {f["path"]: f["sha256"] for f in manifest["files"]}
    assert recorded["beta/scripts/tool.py"] == install.sha256_file(source / "beta" / "scripts" / "tool.py")
    assert manifest["skillSources"]["beta"] == {"commit": "0ldc0mmit", "dirty": False}
    # Beta's local edit is still seen as an edit, by --check and by the doctor alike.
    code, _, err = run(capsys, "--check", "--host", "claude", "--source", source)
    assert code == 1 and "changed (edited locally): beta/scripts/tool.py" in err
    report = forge_doctor.diagnose(skills_root=dest, project_dir=home, run_versions=False, console_encoding="utf-8")
    drift = next(c for c in report["checks"] if c["id"] == "skills.install")
    assert drift["status"] == "WARN" and "1 changed, 0 missing, 0 extra" in drift["detail"]
    # A second subset apply, of the other skill, still leaves a complete manifest.
    code, _, err = run(capsys, "--apply", "--host", "claude", "--source", source,
                       "--skills", "beta", "--backup-dir", home / "backup-beta")
    assert code == 0, err
    manifest = json.loads((dest / install.MANIFEST).read_text(encoding="utf-8"))
    assert manifest["skills"] == ["alpha", "beta"] and set(manifest["skillSources"]) == {"alpha", "beta"}
    assert run(capsys, "--check", "--host", "claude", "--source", source)[0] == 0


def test_partial_apply_refuses_an_unreadable_or_malformed_manifest(source, home, capsys):
    """A subset apply must not silently drop the other skills' records when the existing
    manifest cannot be read or its preserved entries are malformed; applying every
    skill remains the recovery path, and a refusal changes nothing."""
    dest = home / ".claude" / "skills"
    assert run(capsys, "--apply", "--host", "claude", "--source", source)[0] == 0
    original = (dest / install.MANIFEST).read_text(encoding="utf-8")
    for broken in ("{broken", None):
        if broken is None:
            data = json.loads(original)
            data["files"] = [f if not f["path"].startswith("beta/") else {**f, "sha256": "nope"}
                             for f in data["files"]]
            broken = json.dumps(data)
        (dest / install.MANIFEST).write_text(broken, encoding="utf-8")
        code, _, err = run(capsys, "--apply", "--host", "claude", "--source", source,
                           "--skills", "alpha", "--backup-dir", home / "backup-alpha")
        assert code == 1 and ("cannot be read" in err or "is malformed" in err)
        assert (dest / install.MANIFEST).read_text(encoding="utf-8") == broken
        assert not (home / "backup-alpha").exists()
    code, _, err = run(capsys, "--apply", "--host", "claude", "--source", source,
                       "--backup-dir", home / "backup-full")
    assert code == 0, err
    manifest = json.loads((dest / install.MANIFEST).read_text(encoding="utf-8"))
    assert manifest["skills"] == ["alpha", "beta"]


def test_partial_apply_warns_about_an_unrecorded_skill(source, home, capsys):
    """An install already damaged by the old behaviour (a skill folder with no manifest
    record) is named, with the way to record it, instead of passing silently."""
    dest = home / ".claude" / "skills"
    (dest / "beta").mkdir(parents=True)
    (dest / "beta" / "SKILL.md").write_text("---\nname: beta\n---\n", encoding="utf-8")
    code, summary, err = run(capsys, "--apply", "--host", "claude", "--source", source,
                             "--skills", "alpha")
    assert code == 0, err
    assert "warning: beta is installed but has no manifest record" in err
    assert summary["warnings"] and "beta" in summary["warnings"][0]

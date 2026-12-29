"""The DeepSeek Harness bundle mirrors the Forge skills and stays installable."""
from __future__ import annotations

import json

import pytest

from forge_testutils import REPO_ROOT, run_cli

TOOL = REPO_ROOT / "tools" / "sync_dsh_plugin.py"
PLUGIN = REPO_ROOT / "dsh-plugin"
SKILLS = REPO_ROOT / "skills"
EXPECTED_SKILLS = {"codeart2d", "generate2dmap", "generate2dmedia", "generate2dsprite", "video2dsprite"}
IGNORED = {"__pycache__", ".pytest_cache"}


def test_dsh_bundle_carries_exactly_the_five_forge_skills():
    assert {path.name for path in (PLUGIN / "skills").iterdir() if path.is_dir()} == EXPECTED_SKILLS
    for name in EXPECTED_SKILLS:
        assert (SKILLS / name / "SKILL.md").is_file(), name
        assert (PLUGIN / "skills" / name / "SKILL.md").is_file(), name


def test_dsh_bundle_manifest_is_a_bundle_patch():
    package = json.loads((PLUGIN / "package.json").read_text(encoding="utf-8"))
    assert package["name"] == "agent-sprite-forge-dsh"
    assert package["type"] == "module"
    assert package["main"] == "index.js"
    assert package["dsh"]["bundle"]["patch"] == "./cordis.patch.yml"
    for name in ("index.js", "skill-provider.js", "cordis.patch.yml", "icon.svg", "README.md", "locale/zh.json"):
        assert (PLUGIN / name).is_file(), name
        assert name in package["files"] or any(entry.startswith(name.split("/")[0]) for entry in package["files"]), name
    patch = (PLUGIN / "cordis.patch.yml").read_text(encoding="utf-8")
    assert "id: agent-sprite-forge" in patch and "name: agent-sprite-forge-dsh" in patch
    for locale in ("en", "zh"):
        data = json.loads((PLUGIN / "locale" / f"{locale}.json").read_text(encoding="utf-8"))
        assert isinstance(data, dict) and data


def test_mirror_is_in_sync():
    result = run_cli([TOOL, "--check"], "cp1252")
    assert result.returncode == 0, result.stderr
    payload = json.loads(result.stdout)
    assert payload["status"] == "ok" and payload["mode"] == "check"
    assert payload["files_in_sync"] > 100


@pytest.mark.parametrize("encoding", ["cp1252", "cp950"])
def test_help_works_on_narrow_consoles(encoding):
    result = run_cli([TOOL, "--help"], encoding)
    assert result.returncode == 0, result.stderr


def test_check_reports_missing_stale_and_extra_and_write_repairs_them(tmp_path):
    source = tmp_path / "skills" / "demo"
    mirror = tmp_path / "dsh-plugin" / "skills" / "demo"
    (source / "scripts").mkdir(parents=True)
    mirror.mkdir(parents=True)
    (source / "SKILL.md").write_text("v2\n", encoding="utf-8")
    (source / "scripts" / "run.py").write_text("print(1)\n", encoding="utf-8")
    (mirror / "SKILL.md").write_text("v1\n", encoding="utf-8")
    (mirror / "gone.txt").write_text("old\n", encoding="utf-8")
    (mirror / "empty").mkdir()
    # Cache files never count as drift.
    for folder in (source, mirror):
        (folder / "__pycache__").mkdir()
        (folder / "__pycache__" / "run.cpython-312.pyc").write_bytes(b"\x00")
        (folder / "notes.pyc").write_bytes(b"\x00")

    check = run_cli([TOOL, "--check", "--root", tmp_path], "cp1252")
    assert check.returncode == 1
    assert "missing mirror copy: dsh-plugin/skills/demo/scripts/run.py" in check.stderr
    assert "stale mirror copy: dsh-plugin/skills/demo/SKILL.md" in check.stderr
    assert "extra mirror copy: dsh-plugin/skills/demo/gone.txt" in check.stderr
    assert "3 DSH bundle mirror problem(s)" in check.stderr

    write = run_cli([TOOL, "--write", "--root", tmp_path], "cp1252")
    assert write.returncode == 0, write.stderr
    payload = json.loads(write.stdout)
    assert payload["status"] == "ok" and payload["mode"] == "write"
    assert sorted(payload["written"]) == ["demo/SKILL.md", "demo/scripts/run.py"]
    assert payload["removed"] == ["demo/gone.txt"]
    assert payload["files_in_sync"] == 2
    assert (mirror / "SKILL.md").read_text(encoding="utf-8") == "v2\n"
    assert (mirror / "scripts" / "run.py").read_text(encoding="utf-8") == "print(1)\n"
    assert not (mirror / "gone.txt").exists()
    # The now-empty mirror subfolder left by the deleted file is removed too.
    assert not (tmp_path / "dsh-plugin" / "skills" / "empty").exists()

    again = run_cli([TOOL, "--check", "--root", tmp_path], "cp1252")
    assert again.returncode == 0, again.stderr
    assert json.loads(again.stdout)["files_in_sync"] == 2

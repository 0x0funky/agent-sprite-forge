"""The DeepSeek Harness bundle is a slim host plugin over the repository's Forge skills."""
from __future__ import annotations

import json

from forge_testutils import REPO_ROOT

PLUGIN = REPO_ROOT / "dsh-plugin"
SKILLS = REPO_ROOT / "skills"
EXPECTED_SKILLS = {"codeart2d", "generate2dmap", "generate2dmedia", "generate2dsprite", "video2dsprite"}


def test_bundle_reuses_the_repository_skills_without_a_mirror():
    present = {path.name for path in SKILLS.iterdir() if path.is_dir() and (path / "SKILL.md").is_file()}
    assert present == EXPECTED_SKILLS
    for name in EXPECTED_SKILLS:
        assert (SKILLS / name / "SKILL.md").is_file(), name
    # The plugin reads the sibling skills/ directory at runtime; there is no
    # duplicated copy and no sync tool to keep in step.
    assert not (PLUGIN / "skills").exists()
    assert not (REPO_ROOT / "tools" / "sync_dsh_plugin.py").exists()


def test_bundle_manifest_and_patch_are_installable():
    package = json.loads((PLUGIN / "package.json").read_text(encoding="utf-8"))
    assert package["name"] == "agent-sprite-forge-dsh"
    assert package["type"] == "module"
    assert package["main"] == "index.js"
    assert package["icon"] == "icon.svg"
    assert package["dsh"]["bundle"]["patch"] == "./cordis.patch.yml"
    assert package["files"] == [
        "index.js",
        "skill-provider.js",
        "cordis.patch.yml",
        "icon.svg",
        "locale/*.json",
        "README.md",
    ]
    assert "skills" not in package["files"]
    for pattern in package["files"]:
        matches = sorted(PLUGIN.glob(pattern))
        assert matches, pattern
        assert all(path.is_file() for path in matches), pattern

    patch = (PLUGIN / "cordis.patch.yml").read_text(encoding="utf-8")
    assert "id: agent-sprite-forge" in patch and "name: agent-sprite-forge-dsh" in patch
    assert "./skills" not in patch

    for locale in ("en", "zh"):
        data = json.loads((PLUGIN / "locale" / f"{locale}.json").read_text(encoding="utf-8"))
        assert isinstance(data, dict) and data
        description = data["meta"]["description"]
        assert isinstance(description, str) and "asf_doctor" in description and "asf_media" in description


def test_bundle_readme_documents_the_shared_skills_directory():
    readme = (PLUGIN / "README.md").read_text(encoding="utf-8")
    for needle in ("skillsDir", "ASF_SKILLS_DIR", "asf_doctor", "asf_media", "dsh-plugin", "ctx.skills.registerProvider"):
        assert needle in readme, needle
    assert "dsh-plugin/skills" not in readme
    assert "sync_dsh_plugin" not in readme

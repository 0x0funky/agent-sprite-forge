"""tools/check_links.py: only srcset values are comma separated candidate lists."""
from __future__ import annotations

import importlib.util

from pathlib import Path

TOOL = Path(__file__).resolve().parents[1] / "tools" / "check_links.py"
_spec = importlib.util.spec_from_file_location("forge_tools_check_links", TOOL)
check_links = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(check_links)


def test_comma_in_a_plain_link_target_is_not_a_separator(tmp_path):
    (tmp_path / "guide,notes.md").write_text("# Guide\n", encoding="utf-8")
    (tmp_path / "index.md").write_text(
        "[guide](guide,notes.md)\n"
        '<a href="guide,notes.md">guide</a>\n'
        "[ref]: guide,notes.md\n",
        encoding="utf-8",
    )
    assert check_links.check(tmp_path) == []


def test_srcset_candidates_are_still_split(tmp_path):
    (tmp_path / "small.png").write_bytes(b"png")
    (tmp_path / "index.md").write_text(
        '<img srcset="small.png 1x, missing.png 2x">\n',
        encoding="utf-8",
    )
    broken = check_links.check(tmp_path)
    assert [(target, why) for _, target, why in broken] == [("missing.png", "missing file")]

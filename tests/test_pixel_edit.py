"""Tests for pixel_edit.py: a drawing as letters, and edits that change the named cells and no others."""
from __future__ import annotations

import json

import numpy as np
import pytest
from PIL import Image

from forge_testutils import assert_cli_help, load_script, run_cli, script_path

SKILL = "generate2dsprite"
EDIT = load_script(SKILL, "pixel_edit")
SCRIPT = script_path(SKILL, "pixel_edit")
INK, RED, ROSE, GREEN = (26, 16, 22), (150, 40, 44), (214, 96, 92), (60, 74, 58)


def drawing() -> np.ndarray:
    """20 x 16 cells: a red block with a light half and an ink outline, and one loose green cell."""
    cells = np.zeros((16, 20, 4), np.uint8)
    cells[3:12, 4:14] = (*INK, 255)
    cells[4:11, 5:13] = (*RED, 255)
    cells[4:7, 5:13] = (*ROSE, 255)
    cells[14, 18] = (*GREEN, 255)
    return cells


@pytest.fixture
def picture(tmp_path):
    path = tmp_path / "block.png"
    Image.fromarray(drawing(), "RGBA").save(path)
    return path


def changed(before, after):
    return {(int(x), int(y)) for y, x in zip(*np.nonzero((before != after).any(-1)))}


def test_letters_show_every_cell_and_can_be_typed_back():
    cells = drawing()
    text, legend = EDIT.as_letters(cells, (2, 2, 16, 13))
    rows = [line[6:] for line in text.splitlines()[2:]]
    assert len(rows) == 11 and {len(row) for row in rows} == {14}
    assert rows[0] == "." * 14 and rows[1] == ".." + {v: k for k, v in legend.items()}[EDIT.hex_of(INK)] * 10 + ".."
    typed, facts = EDIT.edited(np.zeros_like(cells), [{"put": rows, "at": [2, 2], "colors": legend}])
    assert changed(typed[2:13, 2:16], cells[2:13, 2:16]) == set()
    assert facts["changed"] == 90 and facts["box"] == [4, 3, 14, 12]


def test_put_changes_only_what_is_typed():
    before = drawing()
    after, facts = EDIT.edited(before, [{"put": ["..g", "_.."], "at": [6, 5], "colors": {"g": "#3c4a3a"}}])
    assert changed(before, after) == {(8, 5), (6, 6)}
    assert tuple(after[5, 8]) == (*GREEN, 255) and after[6, 6, 3] == 0 and facts["newColors"] == []


def test_ramp_gives_another_colour_the_same_light_and_shade():
    before = drawing()
    after, facts = EDIT.edited(before, [{"recolor": [4, 3, 14, 12], "only": [EDIT.hex_of(RED), EDIT.hex_of(ROSE)],
                                         "ramp": ["#6d7a58", "#1c2018", "#3c4a3a"]}])
    assert facts["changed"] == 7 * 8
    assert tuple(after[5, 6, :3]) == (0x6d, 0x7a, 0x58) and tuple(after[9, 6, :3]) == (0x1c, 0x20, 0x18)
    assert tuple(after[3, 4, :3]) == INK


def test_map_recolours_exactly_and_names_a_colour_that_is_not_there():
    before = drawing()
    after, _ = EDIT.edited(before, [{"recolor": [0, 0, 20, 16], "map": {EDIT.hex_of(RED): "#3c4a3a"}}])
    assert tuple(after[9, 6, :3]) == GREEN and tuple(after[5, 6, :3]) == ROSE
    with pytest.raises(ValueError, match="edit 0: recolor: no cell of #00ff00"):
        EDIT.edited(before, [{"recolor": [0, 0, 20, 16], "map": {"#00ff00": "#3c4a3a"}}])


def test_erase_move_line_and_fill():
    before = drawing()
    after, _ = EDIT.edited(before, [{"erase": [[16, 12], [19, 12], [19, 15], [16, 15]]}])
    assert changed(before, after) == {(18, 14)}
    after, _ = EDIT.edited(before, [{"move": [17, 13, 20, 16], "by": [-1, -2]}])
    assert changed(before, after) == {(18, 14), (17, 12)}
    after, _ = EDIT.edited(before, [{"line": [[4, 1], [8, 1]], "color": "#1a1016"}])
    assert changed(before, after) == {(x, 1) for x in range(4, 9)}
    after, _ = EDIT.edited(before, [{"fill": [4, 3, 14, 12], "color": "#1a1016", "only": [EDIT.hex_of(ROSE)]}])
    assert changed(before, after) == {(x, y) for x in range(5, 13) for y in range(4, 7)}


def test_what_is_to_be_kept_is_kept():
    edits = [{"fill": [4, 3, 14, 12], "color": "#3c4a3a"}]
    with pytest.raises(ValueError, match="was to be kept"):
        EDIT.edited(drawing(), {"keep": [[6, 5, 8, 7]], "edits": edits})
    _, facts = EDIT.edited(drawing(), {"keep": [[15, 12, 20, 16]], "edits": edits})
    assert facts["changed"] == 90


@pytest.mark.parametrize("edit, said", [
    ({"paint": [0, 0, 4, 4]}, "an edit has one of"),
    ({"erase": [0, 0, 4, 4]}, "no such cell"),
    ({"erase": [4, 3, 14, 12], "only": []}, "erase: no such cell"),
    ({"fill": [4, 3, 14, 12], "only": [], "color": "#ffffff"}, "fill: no such cell"),
    ({"recolor": [4, 3, 14, 12], "only": [], "map": {EDIT.hex_of(RED): "#ffffff"}}, "recolor: no such cell"),
    ({"erase": [30, 30, 40, 40]}, "holds no cell"),
    ({"erase": [4, 3, 14, 12], "colour": "#ffffff"}, "erase has no colour"),
    ({"move": [17, 13, 20, 16], "by": [5, 0]}, "leaves the drawing"),
    ({"put": ["x"], "at": [2, 2], "colors": {}}, "uses the letter 'x'"),
    ({"put": ["xx"], "at": [19, 2], "colors": {"x": "#1a1016"}}, "outside of the drawing"),
    ({"recolor": [4, 3, 14, 12]}, "recolor needs"),
    ({"fill": [4, 3, 14, 12], "color": "red"}, "a colour is #rrggbb"),
])
def test_a_wrong_edit_says_what_is_wrong(edit, said):
    with pytest.raises(ValueError, match="edit 0: .*" + said):
        EDIT.edited(drawing(), [edit])


def test_command_line_shows_and_repairs(tmp_path, picture):
    assert_cli_help(SKILL, "pixel_edit")
    done = run_cli([SCRIPT, "show", "--input", picture, "--box", "2,2,16,13", "--output-dir", tmp_path / "part"])
    assert done.returncode == 0, done.stderr
    result = json.loads(done.stdout)
    assert result["colors"] == 3 and (tmp_path / "part" / "part.png").is_file()
    assert EDIT.hex_of(ROSE) in (tmp_path / "part" / "part.txt").read_text(encoding="ascii")
    edits = tmp_path / "edits.json"
    edits.write_text(json.dumps({"edits": [{"erase": [18, 14, 19, 15], "note": "a loose cell"}]}), encoding="utf-8")
    done = run_cli([SCRIPT, "apply", "--input", picture, "--edits", edits, "--output-dir", tmp_path / "out"])
    assert done.returncode == 0, done.stderr
    assert json.loads(done.stdout)["changed"] == 1
    with Image.open(tmp_path / "out" / "block.png") as opened:
        assert changed(drawing(), np.array(opened)) == {(18, 14)}
    assert (tmp_path / "out" / "before_after.png").is_file()


def test_edits_file_may_start_with_a_byte_order_mark(tmp_path, picture):
    edits = tmp_path / "edits.json"  # as Windows PowerShell 5.1 writes it (D28)
    edits.write_text(json.dumps({"edits": [{"erase": [18, 14, 19, 15]}]}), encoding="utf-8-sig")
    done = run_cli([SCRIPT, "apply", "--input", picture, "--edits", edits, "--output-dir", tmp_path / "out"])
    assert done.returncode == 0, done.stderr
    assert json.loads(done.stdout)["changed"] == 1


def test_half_transparent_pictures_are_refused(tmp_path):
    cells = drawing()
    cells[5, 5, 3] = 120
    path = tmp_path / "soft.png"
    Image.fromarray(cells, "RGBA").save(path)
    done = run_cli([SCRIPT, "show", "--input", path, "--output-dir", tmp_path / "part"])
    assert done.returncode == 1 and "half transparent" in done.stderr and not (tmp_path / "part").exists()


@pytest.mark.parametrize("suffix, how", [(".webp", {"lossless": True}), (".jpg", {"quality": 95})])
def test_the_repaired_drawing_is_a_png_whatever_came_in(tmp_path, suffix, how):
    """Saved under the input's own name, a WebP was written lossy (every cell changed) and a JPEG stopped the tool."""
    path = tmp_path / f"block{suffix}"
    Image.fromarray(drawing(), "RGBA").convert("RGB" if suffix == ".jpg" else "RGBA").save(path, **how)
    before = EDIT.load_cells(path)
    edits = tmp_path / "edits.json"
    edits.write_text(json.dumps({"edits": [{"erase": [18, 14, 19, 15]}]}), encoding="utf-8")
    done = run_cli([SCRIPT, "apply", "--input", path, "--edits", edits, "--output-dir", tmp_path / "out"])
    assert done.returncode == 0, done.stderr
    assert json.loads(done.stdout)["file"] == "block.png"
    assert changed(before, EDIT.load_cells(tmp_path / "out" / "block.png")) == {(18, 14)}

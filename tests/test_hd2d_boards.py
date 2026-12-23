"""The letters and painted boards of an HD-2D page: words.json becomes one sheet, a painted board comes down to its true cells."""
from __future__ import annotations

import json

import numpy as np
import pytest
from PIL import Image

from forge_testutils import SKILLS_DIR, assert_cli_help, load_script, run_cli, script_path

SKILL = "generate2dmap"
BOARDS = load_script(SKILL, "hd2d_boards")
SCRIPT = script_path(SKILL, "hd2d_boards")
EXAMPLE = SKILLS_DIR / SKILL / "assets" / "hd2d-page" / "example-words.json"


def made(words: dict, folder, boards=None) -> dict:
    """words.json as the tool reads it -> boards.json, or a skipped test where this computer has no font at all."""
    file = folder / "words.json"
    file.write_text(json.dumps(words), encoding="utf-8")
    (folder / "out").mkdir(exist_ok=True)
    try:
        return BOARDS.make(file, folder / "out", boards)
    except ValueError as problem:
        if "no font" in str(problem):
            pytest.skip(str(problem))
        raise


def english(**more) -> dict:
    told = json.loads(EXAMPLE.read_text(encoding="utf-8"))
    return {"languages": {"en": "English"}, **{key: value["en"] for key, value in told.items() if key != "languages"}, **more}


def test_help():
    assert_cli_help(SKILL, "hd2d_boards")


def test_every_word_lies_on_the_sheet_alone(tmp_path):
    record = made(english(), tmp_path)
    with Image.open(tmp_path / "out" / "words.webp") as opened:
        sheet = np.asarray(opened.convert("RGBA"))
    taken = np.zeros(sheet.shape[:2], int)
    for name, (x, y, wide, high) in record["at"].items():
        assert wide > 0 and high > 0 and x + wide <= sheet.shape[1] and y + high <= sheet.shape[0], name
        assert sheet[y:y + high, x:x + wide, 3].any(), name
    for x, y, wide, high in {tuple(box) for box in record["at"].values()}:                           # pictures that look the same lie there once
        taken[y:y + high, x:x + wide] += 1
    assert taken.max() == 1
    x, y, wide, high = record["at"]["en.title"]
    assert set(np.unique(sheet[y:y + high, x:x + wide, 3])) == {0, 255}                           # letters have hard edges
    assert {"en.title", "en.part.arm", "en.move.slash", "en.note.quake", "en.key.left", "en.key.left.1"} <= set(record["at"])
    assert record["languages"] == {"en": "English"}
    assert record["at"]["en.title"][3] > record["at"]["en.part.arm.sub"][3]                       # a title is larger than a line


@pytest.mark.parametrize("change, words", [({"part.arm.sub": "a hint that goes on and on and on, far past the right edge of the picture"}, "part.arm.sub (en)"),
                                           ({"move.slash": "A VERY LONG NAME FOR A CUT"}, "move.slash (en)")])
def test_words_that_do_not_fit_are_named(tmp_path, change, words):
    with pytest.raises(ValueError, match="say it shorter") as problem:
        made(english(**change), tmp_path)
    assert words in str(problem.value)


def test_missing_words_are_named(tmp_path):
    told = {"languages": {"en": "English", "fr": "Francais"}, "title": {"en": "GATE", "fr": "PORTE"}, "hero": {"en": "SWORD"}, "boss": {"en": "GUARD", "fr": "GARDE"}}
    with pytest.raises(ValueError, match="words are missing") as problem:
        made(told, tmp_path)
    assert "hero (fr)" in str(problem.value) and "(en)" not in str(problem.value)
    with pytest.raises(ValueError, match="languages"):
        made({"title": "GATE"}, tmp_path)


def test_the_interface_wears_the_ink_of_its_fight_and_none_of_its_own(tmp_path):
    spread = lambda value: max(BOARDS.colour(value)) - min(BOARDS.colour(value))  # noqa: E731
    assert all(spread(one) <= 16 for name, value in BOARDS.INK.items() if name not in ("danger", "guard") for one in (value if isinstance(value, list) else [value]))       # white, greys and dark
    plain, red = tmp_path / "plain", tmp_path / "red"
    plain.mkdir(), red.mkdir()
    ink = {"strong": "#ff0000", "line": "#200000", "boss": ["#ff8080", "#ff0000", "#800000"]}
    records = made(english(), plain), made(english(ink=ink), red)
    assert records[0]["ink"] == BOARDS.INK and records[1]["ink"] == {**BOARDS.INK, **ink}
    foot = []
    for record, folder in zip(records, (plain, red)):
        with Image.open(folder / "out" / "words.webp") as opened:
            x, y, wide, high = record["at"]["en.title"]
            title = np.asarray(opened.convert("RGBA"))[y:y + high, x:x + wide].reshape(-1, 4)
        foot.append({tuple(int(v) for v in one[:3]) for one in np.unique(title[title[:, 3] > 0], axis=0)})
    assert (255, 0, 0) in foot[1] and (32, 0, 0) in foot[1] and not (255, 0, 0) in foot[0]
    for wrong, said in (({"gold": "#ffffff"}, "ink knows top, low"), ({"boss": "#ffffff"}, "three colours, light, middle and dark"), ({"top": "white"}, "ink top is a colour")):
        with pytest.raises(ValueError, match=said):
            made(english(ink=wrong), plain)


def test_painted_boards_are_taken_along_and_measured(tmp_path):
    record = made(english(), tmp_path)
    boards = tmp_path / "boards"
    boards.mkdir()
    Image.new("RGBA", (120, 40), (60, 40, 30, 255)).save(boards / "board.boss.png")
    with_board = made(english(), tmp_path, boards)
    assert with_board["at"]["board.boss"][2:] == [120, 40] and "board.boss" not in record["at"]
    Image.new("RGBA", (500, 40), (60, 40, 30, 255)).save(boards / "board.boss.png")
    with pytest.raises(ValueError, match="480 x 270"):
        made(english(), tmp_path, boards)


# ------------------------------------------------------------------ painted sheets
def painted(cells: np.ndarray, cell: int, margin: int = 30) -> np.ndarray:
    """A small drawing as a painter gives it: large cells with uneven colour, on flat green."""
    high, wide = cells.shape[0] * cell + 2 * margin, cells.shape[1] * cell + 2 * margin
    picture = np.zeros((high, wide, 3), np.uint8)
    picture[:] = (0, 255, 0)
    large = np.repeat(np.repeat(cells, cell, 0), cell, 1)
    noise = np.random.default_rng(3).integers(-5, 6, large.shape)
    picture[margin:-margin, margin:-margin] = np.clip(large.astype(int) + noise, 0, 255)
    return picture


def board(high: int, wide: int) -> np.ndarray:
    cells = np.zeros((high, wide, 3), np.uint8)
    cells[:] = (120, 80, 50)
    cells[0], cells[-1], cells[:, 0], cells[:, -1] = ((30, 18, 14),) * 4
    cells[2:4, 2:wide - 2] = (200, 160, 90)
    cells[5:, 4:7] = (70, 40, 30)
    return cells


def test_a_painted_sheet_becomes_true_cells(tmp_path):
    left, right = board(24, 40), board(24, 20)
    sheet = np.concatenate([painted(left, 9), painted(right, 9)], 1)
    Image.fromarray(sheet).save(tmp_path / "sheet.png")
    result = run_cli([SCRIPT, "cut", "--sheet", tmp_path / "sheet.png", "--part", "wide=24", "--part", "narrow=24", "--output-dir", tmp_path / "parts"], timeout=60)
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout)["parts"] == {"wide": [40, 24], "narrow": [20, 24]}
    for name, cells in (("wide", left), ("narrow", right)):
        with Image.open(tmp_path / "parts" / f"{name}.png") as opened:
            read = np.asarray(opened.convert("RGBA")).astype(int)
        assert (read[..., 3] == 255).all() and np.abs(read[..., :3] - cells).max() <= 12, name
    result = run_cli([SCRIPT, "cut", "--sheet", tmp_path / "sheet.png", "--part", "wide=24", "--output-dir", tmp_path / "no"], timeout=60)
    assert result.returncode == 1 and "holds 2 parts" in result.stderr and not (tmp_path / "no").exists()


def test_a_side_is_brought_to_a_wanted_length():
    cells = board(24, 40)
    cells = np.dstack([cells, np.full(cells.shape[:2], 255, np.uint8)])
    for wide in (34, 40, 52):
        fitted = BOARDS.to_width(cells, wide)
        assert fitted.shape == (24, wide, 4) and (fitted[:, 0, :3] == (30, 18, 14)).all() and (fitted[:, -1, :3] == (30, 18, 14)).all(), wide
    with pytest.raises(ValueError, match="too long"):
        BOARDS.to_width(np.random.default_rng(1).integers(0, 255, (24, 90, 4), dtype=np.uint8), 20)


def test_a_sheet_needs_a_flat_ground(tmp_path):
    Image.fromarray(np.random.default_rng(5).integers(0, 255, (90, 90, 3), dtype=np.uint8)).save(tmp_path / "sheet.png")
    result = run_cli([SCRIPT, "cut", "--sheet", tmp_path / "sheet.png", "--part", "a=20", "--output-dir", tmp_path / "out"], timeout=60)
    assert result.returncode == 1 and "flat green, magenta or blue" in result.stderr

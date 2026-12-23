"""Tests for breakable_parts.py: a painted break becomes a part that comes off in any order, on the sprite's own cells."""
from __future__ import annotations

import json

import numpy as np
import pytest
from PIL import Image

from forge_testutils import assert_cli_help, load_script, run_cli, script_path

SKILL = "generate2dsprite"
PARTS = load_script(SKILL, "breakable_parts")
SCRIPT = script_path(SKILL, "breakable_parts")
INK, BODY, LIGHT, HORN, GOLD = (24, 20, 30), (120, 60, 50), (178, 96, 74), (206, 190, 150), (255, 200, 60)


def boss() -> np.ndarray:
    """96 x 72 cells: a body, a long horn on the right and a door in its flank."""
    cells = np.zeros((72, 96, 4), np.uint8)

    def block(left, top, right, bottom, colour):
        cells[top:bottom, left:right] = (*INK, 255)
        cells[top + 1:bottom - 1, left + 1:right - 1] = (*colour, 255)
    block(6, 20, 66, 72, BODY)
    cells[21:30, 7:65] = (*LIGHT, 255)
    block(64, 34, 92, 46, HORN)
    block(16, 38, 40, 62, LIGHT)
    return cells


@pytest.fixture
def work(tmp_path):
    Image.fromarray(boss(), "RGBA").save(tmp_path / "boss.png")
    plan = {"sprite": "boss.png", "parts": {"horn": {"change": "the horn is broken off close to the head"},
                                            "door": {"change": "the door is smashed in, golden light inside", "piece": False}}}
    (tmp_path / "plan.json").write_text(json.dumps(plan), encoding="utf-8")
    done = run_cli([SCRIPT, "ask", "--plan", tmp_path / "plan.json", "--output-dir", tmp_path / "ask"])
    assert done.returncode == 0, done.stderr
    ask = json.loads((tmp_path / "ask" / "ask.json").read_text(encoding="utf-8"))
    with Image.open(tmp_path / "ask" / "reference.png") as opened:
        reference = np.array(opened.convert("RGB"))
    cell, (left, top), key = ask["cell"], ask["at"], PARTS.KEYS[ask["key"]]

    def paint(name, x0, y0, x1, y1, colour):
        """The painter: the reference again with one place changed, one pixel off its place, with a little noise."""
        page = reference.copy()
        page[(top + y0) * cell:(top + y1) * cell, (left + x0) * cell:(left + x1) * cell] = colour or key
        page = np.roll(page, (1, -1), (0, 1)) + np.random.default_rng(4).normal(0, 4, page.shape)
        Image.fromarray(page.clip(0, 255).astype(np.uint8)).save(tmp_path / f"{name}.png")
    paint("horn", 70, 30, 96, 50, None)
    paint("door", 18, 40, 38, 60, GOLD)
    Image.fromarray(reference).save(tmp_path / "same.png")
    return tmp_path


def read(work, *images, target="parts"):
    return run_cli([SCRIPT, "read", "--ask", work / "ask", *[v for i in images for v in ("--image", f"{i[0]}={work / i[1]}")],
                    "--output-dir", work / target])


def cells_of(path):
    with Image.open(path) as opened:
        return np.array(opened.convert("RGBA"))


def test_ask_names_the_change_and_keeps_the_grid(work):
    assert_cli_help(SKILL, "breakable_parts")
    ask = json.loads((work / "ask" / "ask.json").read_text(encoding="utf-8"))
    assert ask["cell"] >= PARTS.SMALLEST_CELL and ask["size"] == [96, 72]
    text = (work / "ask" / "horn.txt").read_text(encoding="utf-8")
    assert "THE ONLY CHANGE: the horn is broken off close to the head." in text and f"{ask['cell']} px" in text


def test_only_the_changed_place_is_taken(work):
    done = read(work, ("horn", "horn.png"), ("door", "door.png"))
    assert done.returncode == 0, done.stderr
    record = json.loads((work / "parts" / "parts.json").read_text(encoding="utf-8"))["parts"]
    assert record["horn"]["restAlike"] > .97 and record["door"]["restAlike"] > .97
    assert record["horn"]["piece"] == "horn-piece.png" and record["door"]["piece"] is None
    whole = cells_of(work / "parts" / "whole.png")
    left, top = json.loads((work / "ask" / "ask.json").read_text(encoding="utf-8"))["at"]
    horn, door = cells_of(work / "parts" / "horn.png"), cells_of(work / "parts" / "door.png")
    untouched = np.ones(whole.shape[:2], bool)
    untouched[top + 28:top + 52, left + 68:left + 96] = False                 # three cells round the break may follow it
    assert (horn[untouched] == whole[untouched]).all()
    assert (horn[top + 36:top + 44, left + 74:left + 90, 3] == 0).all()       # the horn is gone
    inside = door[top + 44:top + 56, left + 22:left + 34]
    assert np.abs(inside[..., :3].astype(int) - GOLD).max() <= 9              # light, a colour the sprite did not have
    piece = cells_of(work / "parts" / "horn-piece.png")
    assert {tuple(c) for c in piece.reshape(-1, 4) if c[3]} <= {tuple(c) for c in whole.reshape(-1, 4) if c[3]}


def test_parts_break_in_any_order_and_the_piece_turns_on_whole_cells(work):
    assert read(work, ("horn", "horn.png"), ("door", "door.png")).returncode == 0
    done = run_cli([SCRIPT, "states", "--parts", work / "parts", "--turns", "8", "--output-dir", work / "states"])
    assert done.returncode == 0, done.stderr
    record = json.loads((work / "states" / "states.json").read_text(encoding="utf-8"))
    assert set(record["states"]) == {"whole", "horn", "door", "horn+door"}
    both, horn, door = (cells_of(work / "states" / record["states"][n]) for n in ("horn+door", "horn", "door"))
    whole = cells_of(work / "states" / "whole.png")
    assert ((both == horn).all(-1) | (both == door).all(-1)).all() and (both != whole).any(-1).sum() == \
        (horn != whole).any(-1).sum() + (door != whole).any(-1).sum()
    side = record["pieces"]["horn"]["side"]
    turns = cells_of(work / "states" / "horn-turns.png")
    assert turns.shape == (side, side * 8, 4) and set(np.unique(turns[..., 3])) == {0, 255}
    area = [(turns[:, k * side:(k + 1) * side, 3] > 0).sum() for k in range(8)]
    assert max(area) < 1.12 * min(area)                                       # it stays as large when it turns
    done = run_cli([SCRIPT, "states", "--parts", work / "parts", "--state", "horn", "--output-dir", work / "one"])
    assert json.loads(done.stdout)["states"] == ["whole", "horn"]


def test_a_painting_that_is_not_the_figure_stops(work):
    done = read(work, ("horn", "same.png"), target="a")
    assert done.returncode == 1 and "shows no change" in done.stderr and not (work / "a").exists()
    page = np.array(Image.open(work / "horn.png").convert("RGB"))
    Image.fromarray(page[:, ::-1]).save(work / "mirrored.png")
    done = read(work, ("horn", "mirrored.png"), target="b")
    assert done.returncode == 1 and "paint it again" in done.stderr and not (work / "b").exists()
    done = read(work, ("tail", "horn.png"), target="c")
    assert done.returncode == 1 and "names one of: horn, door" in done.stderr


def test_wrong_plans_are_named(work):
    for plan, said in (({"sprite": "boss.png"}, '"parts"'), ({"sprite": "boss.png", "parts": {"horn": {}}}, "say what breaks"),
                       ({"sprite": "boss.png", "parts": {"left horn": {"change": "it breaks"}}}, "plain word")):
        (work / "wrong.json").write_text(json.dumps(plan), encoding="utf-8")
        done = run_cli([SCRIPT, "ask", "--plan", work / "wrong.json", "--output-dir", work / "x"])
        assert done.returncode == 1 and said in done.stderr and not (work / "x").exists()

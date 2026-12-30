"""Tests for hd2d_pictures.py: paintings and sprites become the pictures of a stage, with light maps and one anchor a set."""
from __future__ import annotations

import json

import numpy as np
import pytest
from PIL import Image

from forge_testutils import assert_cli_help, load_script, run_cli, script_path

SKILL = "generate2dmap"
TOOL = load_script(SKILL, "hd2d_pictures")
SCRIPT = script_path(SKILL, "hd2d_pictures")
MAGENTA = (255, 0, 255)
INK, STONE, GREEN, FIRE = (26, 22, 34), (120, 112, 104), (70, 120, 70), (255, 170, 50)


def slabs(columns: int, rows: int, px: int, shift: int = 0) -> Image.Image:
    """A painted pavement: slabs of 16 x 12 cells with dark joints, `px` pixels a cell."""
    y, x = np.mgrid[:rows, :columns]
    x = x + shift
    tone = np.random.default_rng(3).normal(0, 9, (8, 8))[(y // 12) % 8, ((x + 8 * (y // 12 % 2)) // 16) % 8]
    page = np.array(STONE)[None, None] + tone[..., None]
    page[(y % 12 == 0) | ((x + 8 * (y // 12 % 2)) % 16 == 0)] = INK
    return Image.fromarray(page.clip(0, 255).astype(np.uint8)).resize((columns * px, rows * px), Image.Resampling.NEAREST)


def on_magenta(width: int, height: int, blocks) -> Image.Image:
    page = np.empty((height, width, 3), np.uint8)
    page[...] = MAGENTA
    for left, top, right, bottom, colour in blocks:
        page[top:bottom, left:right] = colour
    return Image.fromarray(page)


def pose(height: int, left_foot: int, colour=GREEN) -> np.ndarray:
    cells = np.zeros((height, 24, 4), np.uint8)
    cells[2:height - 8, 4:20] = (*colour, 255)
    cells[height - 8:, left_foot:left_foot + 4] = (*INK, 255)
    cells[4:7, 14:17] = (*FIRE, 255)                                          # a small flame on it
    return cells


@pytest.fixture
def plan(tmp_path):
    slabs(140, 96, 4).save(tmp_path / "slabs.png")
    on_magenta(480, 240, [(24, 40, 104, 200, GREEN), (200, 120, 280, 200, STONE), (360, 80, 440, 200, INK)]).save(tmp_path / "props.png")
    on_magenta(240, 160, [(50, 60, 70, 76, FIRE), (160, 40, 200, 76, FIRE), (40, 100, 80, 156, FIRE), (170, 92, 190, 116, FIRE)]).save(tmp_path / "burst.png")
    Image.fromarray(pose(40, 8), "RGBA").save(tmp_path / "hero.png")
    (tmp_path / "boss").mkdir()
    for name, height, foot in (("stand", 40, 8), ("jump", 34, 12), ("rest_0", 40, 8), ("rest_1", 40, 9)):
        Image.fromarray(pose(height, foot), "RGBA").save(tmp_path / "boss" / f"{name}.png")
    (tmp_path / "boss" / "poses.json").write_text(json.dumps({"poses": {
        "stand": {"file": "stand.png", "x": -10, "y": 0}, "jump": {"file": "jump.png", "x": -14, "y": 9},
        "rest_0": {"file": "rest_0.png", "x": -10, "y": 0}, "rest_1": {"file": "rest_1.png", "x": -11, "y": 0}}}), encoding="utf-8")
    Image.effect_noise((192, 128), 60).convert("RGB").save(tmp_path / "far.png")
    entries = {
        "tiles": {"slabs": {"input": "slabs.png", "size": [140, 96], "colors": 12}},
        "sheets": {"props": {"input": "props.png", "cell": 8, "rows": 1, "colors": 8}},
        "figures": {"hero": {"input": "hero.png", "glow": ["#ffaa32"], "reach": .05}},
        "sets": {"boss": {"input": "boss/poses.json"}, "calm": {"input": "boss/poses.json", "only": ["rest"]}},
        "effects": {"burst": {"input": "burst.png", "cell": 4, "rows": 2, "columns": 2, "colors": 4},
                    "dust": {"input": "burst.png", "cell": 4, "rows": 2, "columns": 2, "colors": 4, "stands": True, "lit": True,
                             "from": [[3, 2], [5, 6]]}},
        "far": {"far": {"input": "far.png", "size": [48, 32], "colors": 16}}}
    path = tmp_path / "plan.json"
    path.write_text(json.dumps(entries), encoding="utf-8")
    return path


@pytest.fixture
def made(plan, tmp_path):
    done = run_cli([SCRIPT, "--plan", plan, "--output-dir", tmp_path / "pictures", "--workers", "1"])
    assert done.returncode == 0, done.stderr
    return tmp_path / "pictures", json.loads((tmp_path / "pictures" / "pictures.json").read_text(encoding="utf-8"))["pictures"]


def test_help_is_ascii():
    assert_cli_help(SKILL, "hd2d_pictures")


def test_a_painting_becomes_a_tile_that_repeats(made):
    folder, pictures = made
    record = pictures["slabs"]
    assert 100 <= record["size"][0] < 140 and 56 <= record["size"][1] <= 96   # 140 cells painted, which do not repeat
    assert max(record["seam"].values()) <= .1 and record["colors"] <= 12
    with Image.open(folder / "slabs.png") as opened:
        cells = np.array(opened.convert("L")).astype(int)
    joint, inside = np.abs(cells[:, 0] - cells[:, -1]).mean(), np.abs(np.diff(cells, axis=1)).mean(0).max()
    assert joint <= inside                                                    # no rougher than the pavement's own joints
    with Image.open(folder / "slabs_h.png") as relief, Image.open(folder / "slabs.png") as opened:
        height, tone = np.array(relief).astype(int), np.array(opened.convert("L")).astype(int)
    assert height[tone < 60].mean() + 60 < height[tone > 90].mean()           # dark joints lie low


def test_a_square_is_measured_once_an_axis_whatever_the_overlaps_it_tries(monkeypatch):
    cells = np.asarray(slabs(120, 120, 1)).astype(float)
    real, measured = TOOL.oklab, []
    monkeypatch.setattr(TOOL, "oklab", lambda colour: measured.append(np.shape(colour)) or real(colour))
    tile, _ = TOOL.close_square(cells)
    assert tile.shape[0] == tile.shape[1] and 80 <= tile.shape[0] <= 120
    assert len(measured) == 4                                                 # both axes to choose the overlap, then each once more to join it


def test_objects_of_a_sheet_come_one_by_one_with_light_maps(made):
    folder, pictures = made
    assert [pictures[f"props_{k}"]["size"] for k in range(3)] == [[12, 22], [12, 12], [12, 17]]
    with Image.open(folder / "props_0_r.png") as rim, Image.open(folder / "props_0.png") as opened:
        edge, solid = np.array(rim), np.array(opened)[..., 3] > 0
    assert (edge[~solid] == 0).all() and edge[10, 1, 0] == 255 and edge[10, 10, 1] == 255 and edge[1, 5, 2] == 255
    with Image.open(folder / "props_0_n.png") as opened:
        normal = np.array(opened).astype(int)
    assert normal[10, 1, 0] < 110 and normal[10, 10, 0] > 146                 # its sides face outward


def test_only_the_named_colour_is_light(made):
    folder, pictures = made
    with Image.open(folder / "hero_e.png") as light, Image.open(folder / "hero.png") as opened:
        shines, cells = np.array(light) > 0, np.array(opened)
    assert pictures["hero"]["glowCells"] == 9 == shines.sum() and (cells[shines][:, :3] == FIRE).all()


def test_every_drawing_of_a_set_stands_on_one_anchor(made):
    folder, pictures = made
    assert {n for n in pictures if n.startswith("boss_")} == {"boss_stand", "boss_jump", "boss_rest_0", "boss_rest_1"}
    assert {n for n in pictures if n.startswith("calm_")} == {"calm_rest_0", "calm_rest_1"}
    for name, x, y in (("stand", -10, 0), ("jump", -14, 9), ("rest_1", -11, 0)):
        with Image.open(folder / f"boss_{name}.png") as opened:
            solid = np.array(opened)[..., 3] > 0
        with Image.open(folder.parent / "boss" / f"{name}.png") as opened:
            source = np.array(opened)[..., 3] > 0
        record = pictures[f"boss_{name}"]
        first = np.nonzero(solid.any(0))[0][0] - record["foot"]               # its left cell, counted from the anchor
        assert first == x + np.nonzero(source.any(0))[0][0]
        assert record["ground"] - (np.nonzero(solid.any(1))[0][-1] + 1) == y  # its lowest cell above the ground
        assert record["set"] == "boss"


def test_stages_of_an_effect_share_a_window_or_stand_on_their_foot(made):
    folder, pictures = made
    burst, dust = [pictures[f"burst_{k}"] for k in range(4)], [pictures[f"dust_{k}"] for k in range(4)]
    assert len({tuple(b["size"]) for b in burst}) == 1 and len({tuple(b["middle"]) for b in burst}) == 1
    assert not (folder / "burst_0_n.png").exists() and (folder / "dust_0_n.png").is_file() and (folder / "dust_0_r.png").is_file()
    low = []
    for k in range(4):
        with Image.open(folder / f"dust_{k}.png") as opened:
            low.append(int(np.nonzero((np.array(opened)[..., 3] > 0).any(1))[0][-1]))
    assert len(set(low)) == 1
    assert [d["middle"] for d in dust] == [[3, 2], [5, 6], [5, 6], [5, 6]]


def hall(folder) -> dict:
    """A painted wall of 100 x 40 cells, 4 px each: one gate down to the ground, a small window, broken off at the upper right,
    a red banner. Returns its entry in the plan."""
    page = np.array(slabs(100, 40, 4))
    page[60:160, 160:240] = page[48:64, 300:316] = page[:40, 320:] = MAGENTA
    page[40:100, 40:80] = (160, 48, 62)
    Image.fromarray(page).save(folder / "hall.png")
    return {"input": "hall.png", "wide": 100, "colors": 16, "parts": [
        {"round": [[136, 80, 160, 160], [240, 80, 264, 160]], "out": 12}, {"round": [136, 60, 160, 80], "out": 16, "flare": 8},
        {"frame": 16, "from": 8, "out": 6, "above": 60, "in": [160, 60, 240, 160]}, {"block": [0, 0, 120, 12], "out": 20},
        {"colours": ["#a0303e"], "in": [0, 20, 130, 140], "out": 4}]}


def test_a_painted_wall_knows_its_openings_and_what_stands_out(tmp_path):
    (tmp_path / "plan.json").write_text(json.dumps({"walls": {"hall": hall(tmp_path)}}), encoding="utf-8")
    done = run_cli([SCRIPT, "--plan", tmp_path / "plan.json", "--output-dir", tmp_path / "pictures"])
    assert done.returncode == 0, done.stderr
    record = json.loads((tmp_path / "pictures" / "pictures.json").read_text(encoding="utf-8"))["pictures"]["hall"]
    assert record["size"] == [100, 40] and record["openings"] == [[40, 15, 60, 40]]    # the window is too small, the sky is none
    maps = {}
    for key in ("", "_h", "_n", "_o", "_d"):
        with Image.open(tmp_path / "pictures" / f"hall{key}.png") as opened:
            maps[key] = np.array(opened).astype(int)
    gone, out = maps["_o"] > 0, maps["_d"] / 4
    assert gone[20:, 40:60].all() and gone[:9, 82:].all() and not gone[12:16, 75:79].any() and gone.sum() == 20 * 25 + 10 * 20
    assert (maps[""][..., 1] > 40).all() or not ((maps[""][..., 0] > 200) & (maps[""][..., 1] < 60)).any()     # no magenta is left
    assert 2.7 < out[30, 37] <= 3 and 0 < out[30, 34] < 2 and out[30, 50] == out[30, 30] == 0    # half round, 12 px = 3 cells
    assert out[16, 33] > 0 and out[19, 33] == 0                                          # the capital is wider at its top
    assert out[12, 50] == 1.5 and out[14, 50] == 0 and out[12, 77] == 0                   # the frame begins 2 cells from the gate
    assert out[1, 10] == 5 and out[15, 15] == 1 and out[30, 15] == 0


def painted_maps(folder) -> dict:
    """The same wall with the two maps a painter gives back for it: its columns, its banner, and a lamp that shines."""
    entry = {key: value for key, value in hall(folder).items() if key != "parts"}
    with Image.open(folder / "hall.png") as opened:
        page = np.array(opened)
    page[100:124, 320:344] = (255, 200, 90)
    Image.fromarray(page).save(folder / "hall.png")
    depth, light = np.full(page.shape, 61, np.uint8), np.zeros(page.shape, np.uint8)
    depth[60:160, 136:160] = depth[60:160, 240:264] = 180
    depth[40:100, 40:80], depth[100:124, 320:344] = 99, 224
    depth[(page == MAGENTA).all(-1)] = light[(page == MAGENTA).all(-1)] = MAGENTA
    light[100:124, 320:344] = (255, 200, 90)
    Image.fromarray(depth).save(folder / "hall_depth.png")
    Image.fromarray(light).resize((402, 160)).save(folder / "hall_light.png")                 # a painter gives a map back a little larger
    return {**entry, "depth": "hall_depth.png", "light": "hall_light.png"}


def test_a_wall_takes_its_depth_and_its_lights_from_painted_maps(tmp_path):
    entry = painted_maps(tmp_path)
    (tmp_path / "plan.json").write_text(json.dumps({"walls": {"hall": entry, "flat": {**entry, "deep": .5}}}), encoding="utf-8")
    done = run_cli([SCRIPT, "--plan", tmp_path / "plan.json", "--output-dir", tmp_path / "pictures"])
    assert done.returncode == 0, done.stderr
    maps = {name: np.array(Image.open(tmp_path / "pictures" / f"{name}.png")).astype(int) for name in ("hall_d", "flat_d", "hall_o", "hall_e")}
    out = maps["hall_d"] / 4
    assert out[30, 37] == out[20, 63] == 23 and out[17, 15] == 9 and out[27, 83] == 34 and out[5, 5] == 5 and out[30, 50] == 0     # columns, banner, lamp, plain wall, gate
    assert maps["flat_d"][30, 37] / 4 == 11.5 and maps["hall_o"][30, 50] > 0
    assert maps["hall_e"][27, 83] == 255 and maps["hall_e"][:, :78].max() == 0


@pytest.mark.parametrize("more, said", [
    ({"parts": [{"round": [0, 0, 9, 9], "out": 3}]}, "hall: give a depth map or parts, not both"),
    ({"depth": "narrow.png"}, "hall: depth: the map is 100x160, its painting 400x160; the two must show the same"),
    ({"light": "lost.png"}, "lost.png")])
def test_a_wrong_map_of_a_wall_is_named(tmp_path, more, said):
    Image.new("RGB", (100, 160)).save(tmp_path / "narrow.png")
    (tmp_path / "plan.json").write_text(json.dumps({"walls": {"hall": {**painted_maps(tmp_path), **more}}}), encoding="utf-8")
    done = run_cli([SCRIPT, "--plan", tmp_path / "plan.json", "--output-dir", tmp_path / "x"])
    assert done.returncode == 1 and said in done.stderr and not (tmp_path / "x").exists()


@pytest.mark.parametrize("part, said", [
    ({"round": [0, 0, 9, 9]}, "part 1: give one of round"), ({"round": [9, 0, 0, 9], "out": 3}, "part 1: give one of round"),
    ({"block": [0, 0, 9], "out": 3}, "part 1"), ({"colours": ["#ffffff"], "out": 3}, "part 1"), ({"out": 3}, "part 1"),
    ({"round": [0, 0, 9, 9], "block": [0, 0, 9, 9], "out": 3}, "part 1")])
def test_a_wrong_part_of_a_wall_is_named(tmp_path, part, said):
    (tmp_path / "plan.json").write_text(json.dumps({"walls": {"hall": {**hall(tmp_path), "parts": [part]}}}), encoding="utf-8")
    done = run_cli([SCRIPT, "--plan", tmp_path / "plan.json", "--output-dir", tmp_path / "x"])
    assert done.returncode == 1 and "hall: " + said in done.stderr and not (tmp_path / "x").exists()


def test_a_wall_without_an_opening_or_with_too_many_cells_is_named(tmp_path):
    entry = hall(tmp_path)
    slabs(100, 40, 4).save(tmp_path / "hall.png")
    (tmp_path / "plan.json").write_text(json.dumps({"walls": {"hall": {**entry, "parts": []}}}), encoding="utf-8")
    done = run_cli([SCRIPT, "--plan", tmp_path / "plan.json", "--output-dir", tmp_path / "a"])
    assert done.returncode == 0 and "hall: no opening and no sky was found" in done.stderr
    (tmp_path / "plan.json").write_text(json.dumps({"walls": {"hall": {**entry, "wide": 300}}}), encoding="utf-8")
    done = run_cli([SCRIPT, "--plan", tmp_path / "plan.json", "--output-dir", tmp_path / "b"])
    assert done.returncode == 1 and "use at most 266" in done.stderr


@pytest.mark.parametrize("change, said", [
    ({"tile": {}}, "use an object with any of"), ({"tiles": {"a b": {"input": "slabs.png"}}}, "use letters"),
    ({"tiles": {"x": {"input": "none.png"}}}, "no file none.png"), ({"tiles": {"x": {}}}, 'needs an "input"'),
    ({"tiles": {"x": {"input": "slabs.png"}}, "far": {"x": {"input": "far.png"}}}, "two pictures have this name"),
    ({"sets": {"x": {"input": "boss/poses.json", "only": ["fly"]}}}, "names no pose"),
    ({"figures": {"x": {"input": "slabs.png"}}}, None),
])
def test_a_wrong_plan_says_what_is_wrong(plan, tmp_path, change, said):
    wrong = tmp_path / "wrong.json"
    wrong.write_text(json.dumps(change), encoding="utf-8")
    done = run_cli([SCRIPT, "--plan", wrong, "--output-dir", tmp_path / "x", "--workers", "1"])
    if said is None:
        assert done.returncode == 0                                           # a picture without alpha is one large block
        return
    assert done.returncode == 1 and said in done.stderr and not (tmp_path / "x").exists()

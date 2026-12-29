"""The side view of side_view.py: paintings with their maps cut into cells with real depth, a made-up light packed for the page, the
page put together, its example walked by rules (Node), with FORGE_BROWSER naming a Chrome or Edge executable the page itself, played and
filmed, and with FORGE_TEST_BLENDER=1 as well the light by the real program."""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import zlib
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

import side_sample
from forge_testutils import SKILLS_DIR, assert_cli_help, load_script, numbers_in_alpha, require_ffmpeg, require_node, run_cli, script_path

SKILL = "generate2dmap"
SIDE, PICTURES, PAGE = (load_script(SKILL, name) for name in ("side_view", "hd2d_pictures", "hd2d_page"))
SCRIPT = script_path(SKILL, "side_view")
ASSETS = SKILLS_DIR / SKILL / "assets" / "side-page"
WALK = ASSETS / "example-walk.js"


@pytest.fixture(scope="module")
def street(tmp_path_factory):
    """The street, cut and packed with a made-up light, and its page."""
    pytest.importorskip("scipy")
    root = tmp_path_factory.mktemp("street")
    side_sample.paint(root)
    level = side_sample.level(root)
    done = run_cli([SCRIPT, "cut", "--level", level, "--output-dir", root / "pieces"])
    assert done.returncode == 0, done.stderr
    side_sample.light(level, root / "pieces", root / "light", PICTURES.linear)
    packed = run_cli([SCRIPT, "pack", "--level", level, "--pieces", root / "pieces", "--light", root / "light", "--output-dir", root / "data"])
    assert packed.returncode == 0, packed.stderr
    built = run_cli([SCRIPT, "build", "--data", root / "data", "--title", "A <street>", "--output", root / "street.html"])
    assert built.returncode == 0, built.stderr
    (root / "said.json").write_text(json.dumps([json.loads(run.stdout) for run in (done, packed, built)]), encoding="utf-8")
    return root


def piece(root, name):
    with np.load(root / "pieces" / f"{name}.npz") as file:
        return {key: file[key] for key in file.files}


# ------------------------------------------------------------------ paintings -> cells with depth
def test_a_front_gets_the_depth_its_map_shows(street):
    front = piece(street, "front")
    assert front["colour"].shape == (90, 120, 3) and np.unique(front["deep"][~front["open"]]).tolist() == [0, 5, 23, 34]
    assert front["open"][62:, 52:68].all() and front["open"][:9, 102:].all() and not front["open"][12:58].any()
    assert (front["deep"][32:48, 12:32] == 0).all() and (front["deep"][12:20] == 34).all() and (front["deep"][55, :] == 5).all()
    assert front["glow"][40, 20] == front["glow"][36, 90] == 255 and front["glow"][55].max() == 0
    assert front["free"][71, 20] == SIDE.FREE_THICK and front["free"][36, 90] == SIDE.LAMP_THICK and front["free"][15, 50] == front["free"][55, 5] == 0
    (x, z, near, radius, *colour), = front["lamps"]                                                      # one lamp; the window shines but is none
    assert (x, z, near) == pytest.approx((91, 54, 34), abs=1) and 7 < radius < 10 and colour[0] > colour[1] > colour[2]


def test_a_window_gets_one_depth_and_its_bars_two_cells_more():
    deep, glow = np.full((40, 60), 5), np.zeros((40, 60))
    glow[8:32, 10:50] = 1
    deep[8:32, 10:50] = 0
    for x in (19, 29, 39):                                                                                      # thin bars, painted roughly: here on the pane, there far before it
        glow[8:32, x:x + 2] = 0
        deep[8:20, x:x + 2], deep[20:32, x:x + 2] = 9, 0
    glow[20:32, 42:50], deep[20:32, 42:50] = 0, 14                                                              # a jar stands before the light: no bar
    piece = {"glow": glow, "deep": deep, "open": np.zeros((40, 60), bool)}
    even = SIDE.even_panes(piece)["deep"]
    assert (even[8:32, 19:21] == 2).all() and (even[8:32, 39:41] == 2).all() and (even[8:32, 11:18] == 0).all()
    assert (even[22:32, 43:50] == 14).all() and (even[:8] == 5).all() and (piece["deep"][8:20, 19] == 9).all()


def test_the_faces_of_a_piece_cover_every_cell_once(street):
    front = piece(street, "front")
    corners = front["faces"].reshape(-1, 4, 6).astype(int)
    side = corners[:, 0, 5] // 256
    flat = corners[side == 0]
    area = (np.ptp(flat[..., 0], 1) * np.ptp(flat[..., 2], 1)).sum()
    assert area == (~front["open"]).sum() + ((front["free"] > 0) & ~front["open"]).sum()                  # behind what hangs free the wall goes on
    assert set(np.unique(side)) == {0, 1, 2, 3, 4} and (np.ptp(flat[..., 1], 1) == 0).all()
    under_the_eave = corners[(side == 4) & (corners[..., 2] == 90 - 22).all(1)]
    assert (under_the_eave[..., 1].max(1) == 34).all() and np.ptp(under_the_eave[..., 0], 1).sum() == 120  # its underside, the whole width


def test_things_on_one_painting_get_their_names(street):
    said = json.loads((street / "said.json").read_text(encoding="utf-8"))[0]
    assert said["status"] == "ok" and list(said["pieces"]) == ["front", "crate", "post"] and said["warnings"] == []
    assert piece(street, "crate")["colour"].shape == (24, 30, 3) and piece(street, "post")["colour"].shape == (44, 12, 3)
    assert (piece(street, "crate")["deep"] == 9).all() and (piece(street, "post")["deep"] == 14).all()
    record = json.loads((street / "pieces" / "pieces.json").read_text(encoding="utf-8"))
    assert record["qa"]["status"] == "pass" and record["pieces"]["front"]["lamps"] == 1 and (street / "pieces" / "overview.png").is_file()


@pytest.mark.parametrize("key,blade,broad", [("magenta", (230, 180, 90), (150, 70, 170)), ("green", (200, 120, 190), (90, 160, 70)), ("blue", (170, 165, 140), (70, 80, 150))])
def test_soft_edges_lose_the_ground_colour_but_broad_paint_like_it_stays(key, blade, broad):
    ground, on = PICTURES.KEYS[key], np.array(PICTURES.KEYS[key]) > 0
    page = np.tile(np.uint8(ground), (90, 160, 1))
    for x in range(20, 60, 7):
        page[10:80, x:x + 4] = blade                                                                   # blades close together
    page[20:70, 90:150] = broad
    soft = np.asarray(Image.fromarray(page).resize((80, 45), Image.Resampling.BOX).resize((160, 90), Image.Resampling.BICUBIC))
    before = PICTURES.is_ground(soft, key)
    after, gone = PICTURES.without_spill(soft, before, key)
    tinge = lambda pixels: (pixels[..., on].astype(int).min(-1) - pixels[..., ~on].astype(int).max(-1))[:, :80]  # noqa: E731
    assert (tinge(soft)[~before[:, :80]] > 20).sum() > 300 and (tinge(after)[~gone[:, :80]] > 20).sum() == 0
    assert np.array_equal(after[24:66, 94:146], soft[24:66, 94:146]) and not gone[24:66, 94:146].any()
    assert gone.mean() == pytest.approx((page == ground).all(-1).mean(), abs=.05)


def test_a_street_brings_no_look_of_its_own(street):
    """Without "light" and "look" it is a plain white day: no tint, no weather, nothing darkened."""
    assert SIDE.LIGHT["sky"][0] == SIDE.LIGHT["sun"]["colour"] == "#ffffff" and SIDE.LIGHT["flash"] is None
    assert all(len(set(SIDE.LOOK[part])) == 1 for part in ("ambient", "shadows", "lights")) and SIDE.LOOK["saturation"] == SIDE.LOOK["sky"] == 1
    assert not any(SIDE.LOOK[part] for part in ("rain", "wet", "corners", "grain", "flicker"))
    level = json.loads((street / "level.json").read_text(encoding="utf-8"))
    level.pop("light", None), level.pop("look", None)
    path = street / "plain.json"
    path.write_text(json.dumps(level), encoding="utf-8")
    read = SIDE.read_level(path)
    assert len(set(read["look"]["fog"])) == 1 and 0 < read["look"]["fog"][0] < .5                                                  # the air has the colour of its sky
    level["light"] = {"sky": ["#ff8000", .5]}
    path.write_text(json.dumps(level), encoding="utf-8")
    red, green, blue = SIDE.read_level(path)["look"]["fog"]
    assert red > green > blue == 0
    page = (ASSETS / "draw.js").read_text(encoding="utf-8")
    tints = [found for found in re.findall(r"vec3\(([\d.]+), ([\d.]+), ([\d.]+)\)", page) if len(set(found)) > 1 and not {"0", "0."} >= set(found) - {"1.", "1"}]
    assert set(tints) <= {("0.2126", ".7152", ".0722"), (".2126", ".7152", ".0722"), (".3", ".6", ".1"), ("6.", "2.4", ".5")}, tints               # weights of brightness, and embers


def test_a_map_beside_its_painting_is_noticed(street, tmp_path):
    side_sample.paint(tmp_path)
    with Image.open(tmp_path / "gen/front_depth.png") as opened:
        depth = np.asarray(opened)
    Image.fromarray(np.roll(depth, 4 * side_sample.PX, 1)).save(tmp_path / "gen/front_depth.png")
    Image.new("RGB", (300, 180), (97, 97, 97)).save(tmp_path / "gen/things_depth.png")
    done = run_cli([SCRIPT, "cut", "--level", side_sample.level(tmp_path, water=None), "--output-dir", tmp_path / "pieces", "--workers", "1"])
    said = json.loads(done.stdout)
    assert done.returncode == 0 and said["status"] == "warn" and len(said["warnings"]) == 4, said["warnings"]
    assert "front: its depth map lies about 4 cells too far right" in done.stderr
    assert "things: its depth map has only one grey" in done.stderr and "things: its depth map shows other openings than its painting" in done.stderr
    assert "nothing covers the lower edge of the picture: let a floor begin at y = -7.5" in done.stderr


# ------------------------------------------------------------------ the level file
def _changed(root, part, name, **more):
    told = json.loads((root / "level.json").read_text(encoding="utf-8"))
    return {part: {**told[part], name: {**told[part][name], **more}}}


@pytest.mark.parametrize("more, said", [
    (lambda r: {"florrs": {}}, "level.json does not know florrs"),
    (lambda r: {"pieces": {"front": {"depth": "x.png"}}}, "pieces 'front' needs painting"),
    (lambda r: _changed(r, "pieces", "front", depht="x"), "pieces 'front' does not know depht"),
    (lambda r: _changed(r, "pieces", "things", depth="gen/lost.png"), "pieces 'things': no file gen/lost.png"),
    (lambda r: _changed(r, "pieces", "things", names=["crate", "post", "cart"]), "pieces 'things': 3 names, but 2 things stand alone"),
    (lambda r: _changed(r, "pieces", "front", wide=300), "pieces 'front': 300 cells across are too many for 360 px of painting"),
    (lambda r: _changed(r, "pieces", "front", box=[0, 0, 9000, 9]), "pieces 'front': box is [left, top, right, bottom] in px of a painting of 360x270"),
    (lambda r: _changed(r, "pieces", "front", depth="gen/sky.png"), "the map is 288x162, its painting 360x270"),
    (lambda r: {"put": [{"name": "a", "piece": "tower", "x": 0, "y": 0, "z": 0}]}, "put 'a': no piece 'tower'; there are front, crate, post"),
    (lambda r: {"put": [{"name": "a", "piece": "post", "x": k, "y": 0, "z": 0} for k in (0, 1)]}, "put: 'a' is there twice"),
    (lambda r: {"put": [{"name": "a", "piece": "post", "x": 0, "y": 0, "z": 0, "like": "b"}]}, "\"like\" names another place of the same piece"),
    (lambda r: _changed(r, "floors", "pier", tile="stone"), "floors 'pier': no tile 'stone'"),
    (lambda r: {"light": {"moon": 1}}, "light does not know moon"),
    (lambda r: {"look": {"fogg": 1}}, "look does not know fogg"),
    (lambda r: {"sky": {"painting": "gen/sky.png", "hight": 9}}, "sky does not know hight"),
    (lambda r: {"hang": {"painting": "gen/ropes.png", "lines": [{"line": 0, "x": 5, "y": 2, "z": 6}, {"line": 0, "x": 5, "y": 2, "z": 6, "wnd": 1}]}}, "hang line 2 does not know wnd"),
    (lambda r: {"near": {"painting": "gen/near.png", "things": [{"thing": 0, "x": 12}]}}, "near thing 1 needs share"),
])
def test_a_wrong_level_says_what_is_wrong_before_any_work(street, tmp_path, more, said):
    side_sample.paint(tmp_path)
    side_sample.level(tmp_path)
    level = side_sample.level(tmp_path, **more(tmp_path))
    with pytest.raises(ValueError) as problem:
        read = SIDE.read_level(level)
        for name in read["pieces"]:
            SIDE.read_painting(read, name)
    assert said in str(problem.value)


def test_a_ground_painting_of_any_shape_repeats_without_a_joint(street, tmp_path):
    y, x = np.mgrid[:90, :90]
    wave = lambda a, b, by: np.sin((a * x + b * y) * 2 * np.pi / 90 + by)  # noqa: E731
    cells = np.uint8(np.stack([130 + 40 * wave(3, 5, k) + 30 * wave(7, -4, 2 * k) for k in range(3)], -1))
    cells = np.tile(cells, (2, 2, 1))[:140, :96]                                                                # repeats every 90 cells, both ways
    for painting in (cells, cells.transpose(1, 0, 2)):
        tile, shows = PICTURES.close_square(painting)
        assert tile.shape == (90, 90, 3) and np.array_equal(tile, painting[:90, :90]) and shows < .01
    side_sample.paint(tmp_path)
    Image.fromarray(np.repeat(np.repeat(cells, 3, 0), 3, 1)).save(tmp_path / "gen/planks.png")
    done = run_cli([SCRIPT, "cut", "--level", side_sample.level(tmp_path, tiles={"planks": {"painting": "gen/planks.png", "wide": 96}}), "--output-dir", tmp_path / "pieces"])
    assert "tile planks: its painting is 288x420; only a square of it is used" in done.stderr and "its joint shows" not in done.stderr


def test_the_ground_goes_on_beyond_the_last_step(street):
    level = SIDE.read_level(street / "level.json")
    assert SIDE.bare_end(level) == []
    level["floors"]["pier"]["x"][1] = 40
    assert "the ground ends at x = 40" in SIDE.bare_end(level)[0]
    level["floors"]["pier"]["x"][1] = 36                                                                        # a pier that ends in the water: meant so
    assert SIDE.bare_end(level) == []


def test_two_pictures_of_the_film_never_share_a_name():
    assert SIDE.moments(["00000_60", "00001_120"]) == ["1.0s", "2.0s"]
    names = SIDE.moments([f"{k:05d}_{k}" for k in range(60, 90)])
    assert names[:3] == ["1.00s", "1.02s", "1.03s"] and len(set(names)) == 30


def test_light_belongs_to_a_place(street, tmp_path):
    told = json.loads((street / "level.json").read_text(encoding="utf-8"))
    side_sample.light(street / "level.json", street / "pieces", tmp_path / "light", PICTURES.linear)
    (tmp_path / "light" / "light.json").write_text(json.dumps({"places": SIDE.places_of(SIDE.read_level(street / "level.json"))}), encoding="utf-8")
    try:
        for away, name in ((0, "same"), (3, "moved")):
            told["put"][2]["x"] += away
            done = run_cli([SCRIPT, "pack", "--level", side_sample.level(street, put=told["put"]), "--pieces", street / "pieces", "--light", tmp_path / "light", "--output-dir", tmp_path / name])
            said = json.loads(done.stdout)
            assert done.returncode == 0 and said["status"] == ("warn" if away else "ok") and len(said["warnings"]) == (1 if away else 0), done.stderr
        assert "crate 1: not where it stood when the light was made" in said["warnings"][0]
    finally:
        side_sample.level(street)


def test_the_command_line(street, tmp_path):
    assert_cli_help(SKILL, "side_view")
    done = run_cli([SCRIPT, "cut", "--level", side_sample.level(tmp_path), "--output-dir", tmp_path / "x"])
    assert done.returncode == 1 and "no file gen/" in done.stderr and not (tmp_path / "x").exists()
    asked = run_cli([SCRIPT, "ask", "--painting", street / "gen/front.png", "--part", "182=the two kilns", "--part", "182=the crane", "--shines", "the kiln's mouth", "--key", "green", "--output-dir", tmp_path / "ask"])
    told = json.loads((tmp_path / "ask" / "ask.json").read_text(encoding="utf-8"))
    assert asked.returncode == 0 and told["size"] == "360x270" and "--size 360x270" in told["next"]
    words = (tmp_path / "ask" / "depth.txt").read_text(encoding="utf-8")
    assert all(f"({grey}, {grey}, {grey})" in words for grey in PICTURES.GREYS) and "green (0, 255, 0)" in words                                # the greys the reader looks for
    assert "in this painting: the two kilns; the crane." in words and "keeps its colours: the kiln's mouth." in (tmp_path / "ask" / "light.txt").read_text(encoding="utf-8")
    unsaid = run_cli([SCRIPT, "ask", "--painting", street / "gen/front.png", "--output-dir", tmp_path / "ask-2"])
    assert unsaid.returncode == 0 and "the painter has to guess what stands out how far" in unsaid.stderr
    for verb, more, said in (("pack", ["--light", tmp_path], "no light.json in"), ("bake", [], "no pieces in")):
        failed = run_cli([SCRIPT, verb, "--level", street / "level.json", "--pieces", street / "pieces" if verb == "pack" else tmp_path, *more, "--output-dir", tmp_path / "y"])
        assert failed.returncode == 1 and said in failed.stderr


# ------------------------------------------------------------------ the data of the page
def test_the_light_is_what_arrives_not_what_is_seen(street):
    town = json.loads((street / "data" / "town.json").read_text(encoding="utf-8"))
    with Image.open(street / "data" / ("town_light." + PAGE.picture_format())) as opened:
        light = PAGE.decode(np.asarray(opened.convert("RGB"), np.float32) / 255)
    house, _, crate, second, _ = town["put"]
    x, y = house["light"]
    front = piece(street, "front")
    there = light[y:y + 90, x:x + 120][~front["open"] & (front["glow"] == 0)]
    assert np.allclose(there.mean(0), side_sample.LIGHT, rtol=.07) and np.abs(there - side_sample.LIGHT).max() < .1   # the painted colours are gone from it
    assert light[y:y + 90, x:x + 120][40, 20] == pytest.approx(side_sample.LIGHT, abs=.05)                          # a lit window borrows from beside it
    assert crate["light"] == second["light"] and town["put"][1]["turned"] == 1                                       # "like" shares the light
    x, y = town["floors"]["street"]["light"]
    wide, high = town["floors"]["street"]["size"]
    assert (wide, high) == (38 * 18, 6 * 18) and np.allclose(light[y + 5:y + high - 5, x + 5:x + wide - 5].mean((0, 1)), side_sample.LIGHT, rtol=.07)


def test_everything_the_page_needs_is_packed(street):
    town, cast = (json.loads((street / "data" / name).read_text(encoding="utf-8")) for name in ("town.json", "cast.json"))
    said = json.loads((street / "said.json").read_text(encoding="utf-8"))[1]
    raw = np.frombuffer(zlib.decompress((street / "data" / "town_faces.z").read_bytes()), "<i2").reshape(24, -1)
    planes = np.cumsum(raw, 1, dtype=np.int16).reshape(6, 4, -1).transpose(2, 1, 0)                              # as draw.js puts them together
    first, count = town["pieces"]["crate"]["first"], town["pieces"]["crate"]["count"]
    assert np.array_equal(planes[first:first + count].reshape(-1, 24), piece(street, "crate")["faces"]) and town["faces"] == said["faces"] == planes.shape[0]
    assert len(town["lamps"]) == 2 and town["lamps"][0][:3] == pytest.approx([2 + 91 / 36, 4 - 34 / 36, 1.5], abs=.05)
    assert town["lamps"][1][0] == pytest.approx(12 + (120 - 91) / 36, abs=.05)                                   # turned: from the other end
    lane = np.frombuffer(zlib.decompress((street / "data" / "lane.z").read_bytes()), "<f2").reshape(1, 3, 17, 50, 4)
    assert lane[0, :, 8, 20, 3] == pytest.approx([-.5, .5, .71], abs=.12) and lane[0, 1, 8, 20, 0] == pytest.approx(.6, abs=.1) and said["figureLightMiss"] < .05
    assert set(cast["at"]) == {f"hero.{name}" for name in [*(f"run{k}" for k in range(1, 9)), "stand_0", "stand_1", "rise", "top", "fall", "land"]}
    assert cast["at"]["hero.top"][2:] == [12, 24, 6, 24] and len(cast["effects"]) == 6 and cast["cells"] == {"hero": 36}
    assert town["stands"] == [[8, 9, 1.1, 0], [15, 17, 1, 1]] and town["water"] == -2.5 and town["look"]["rain"] == 1 and town["look"]["exposure"] == 1
    assert town["air"]["sky"] == [96, 54] and len(town["air"]["things"]) == 1 and len(town["air"]["lines"]) == 1 and town["air"]["far"][0]["cells"] == 12


def test_what_shines_is_a_picture_of_its_own(street):
    """In the alpha of the colours it made every house black on an iPhone (1.0.0 and 1.0.1)."""
    data = street / "data"
    with Image.open(data / "town_colour.webp") as colour, Image.open(data / "town_glow.webp") as glow:
        assert colour.mode == glow.mode == "RGB" and colour.size == glow.size
        colours, shines = np.asarray(colour), np.asarray(glow)[..., 0]
    for name, record in json.loads((data / "town.json").read_text(encoding="utf-8"))["pieces"].items():
        own, (x, y), (wide, high) = piece(street, name), record["at"], record["size"]
        there = (slice(y, y + high), slice(x, x + wide))
        assert np.array_equal(colours[there], own["colour"]) and np.array_equal(shines[there], own["glow"]), name
    assert shines.any() and not shines.all() and numbers_in_alpha(data) == []
    draw = (ASSETS / "draw.js").read_text(encoding="utf-8")
    assert "textureGrad(tGlow," in draw and "data.town_glow" in draw


def test_a_figure_may_come_from_several_files(tmp_path):
    for folder, names in (("run", ["run1", "run2"]), ("leap", ["top"])):
        (tmp_path / folder).mkdir()
        for name in names:
            Image.fromarray(np.full((20, 9, 4), 255, np.uint8)).save(tmp_path / folder / f"{name}.png")
        (tmp_path / folder / "poses.json").write_text(json.dumps({"poses": {name: {"file": f"{name}.png", "x": -4, "y": 0} for name in names}}), encoding="utf-8")
    level = {"base": tmp_path, "cells": 36, "effects": {}, "figures": {"hero": {"from": ["run/poses.json", "leap/poses.json"]}}}
    assert set(SIDE.pack_figures(level, tmp_path)["at"]) == {"hero.run1", "hero.run2", "hero.top"}
    level["figures"]["hero"]["from"].append("run/poses.json")
    with pytest.raises(ValueError, match="two of its files have a drawing called 'run1'"):
        SIDE.pack_figures(level, tmp_path)


def test_a_coarse_effect_gets_fine_cells_with_slanted_slants():
    spark = np.zeros((6, 6, 4), np.uint8)
    spark[2:4, 2:4] = (255, 200, 90, 255)
    fine = SIDE.twice(spark)
    assert fine.shape == (12, 12, 4) and {tuple(cell) for cell in fine.reshape(-1, 4)} == {(0, 0, 0, 0), (255, 200, 90, 255)}
    assert (fine[4:8, 4:8, 3] > 0).tolist() == [[False, True, True, False], [True] * 4, [True] * 4, [False, True, True, False]]
    assert (fine[..., 3] > 0).sum() == 12                                                                          # round now, and nothing outside


# ------------------------------------------------------------------ the page
def test_the_page_is_one_file_with_its_game_inside(street, tmp_path):
    page = (street / "street.html").read_text(encoding="utf-8")
    assert "{{" not in page.split("<script", 1)[0] and "<title>A &lt;street&gt;</title>" in page
    assert 'id="d-town.json"' in page and "const World" in page and "const Game" in page and "data-driven" not in page
    assert not [name for name in ("http://", "https://") if name in page.replace("http://www.w3.org", "")]
    again = run_cli([SCRIPT, "build", "--data", street / "data", "--output", street / "street.html"])
    assert again.returncode == 1 and "Refusing to replace" in again.stderr
    (tmp_path / "town.json").write_text("{}", encoding="utf-8")
    lost = run_cli([SCRIPT, "build", "--data", tmp_path, "--output", tmp_path / "x.html"])
    assert lost.returncode == 1 and "lack town_colour, town_glow, town_light, town_faces.z, lane.z, cast.json, figures, figures_maps (pack)" in lost.stderr
    driven = SIDE.with_pilot(page).decode("utf-8")
    assert 'data-driven="1"' in driven and driven.index("const Record") < driven.index("Who plays") < driven.index("</body>")
    with pytest.raises(ValueError, match="not a page of side_view.py build"):
        SIDE.with_pilot("<html><body></body></html>")


def test_how_it_is_played():
    assert SIDE.course(None) == SIDE.course("run") == {"player": "run"}
    assert SIDE.course('[[10, "right", 1], ["+20", "jump", 1], [">31.5", "right", 0]]')["keys"][2][0] == ">31.5"
    for wrong in ('[[10, "right"]]', '[["right", 1]]', '{"kees": []}'):
        with pytest.raises(ValueError):
            SIDE.course(wrong)


def walk(street, tmp_path, job, change=None, game=WALK, drawings=()):
    """The messages of the pilot, the game run by Node; drawings = more of the hero than the sample has."""
    town, cast = (json.loads((street / "data" / name).read_text(encoding="utf-8")) for name in ("town.json", "cast.json"))
    cast["at"].update({name: [0, 0, 12, 24, 6, 24] for name in drawings})
    if change:
        change(town)
    (tmp_path / "told.json").write_text(json.dumps({"town": town, "at": cast["at"], "job": {"size": [64, 36], "what": "play", "speed": False, **job}}), encoding="utf-8")
    done = subprocess.run([require_node(), str(SKILLS_DIR.parent / "tests" / "js" / "side-walk.cjs"), str(ASSETS), str(game), str(tmp_path / "told.json")],
                          capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert done.returncode == 0, done.stderr
    told = [json.loads(line) for line in done.stdout.splitlines()]
    assert not [line for line in told if line["kind"] in ("error", "failed")], told
    return {line["kind"]: line for line in told}, [line["name"] for line in told if line["kind"] == "frame"]


def test_the_runner_walks_the_whole_street(street, tmp_path):
    told, frames = walk(street, tmp_path, {"player": "run", "to": 900, "every": 3})
    assert told["played"]["hero"] == [pytest.approx(39.4, abs=.05), 1] and told["played"]["fell"] == 0 and "stuck" not in told["played"]     # over the crate and the gap, up to the pier's end
    assert told["played"]["missing"] == [] and {"jump", "land", "step.1", "step.2"} <= set(told["shown"]["heard"])
    assert {"hero.run1", "hero.rise", "hero.top", "hero.fall", "hero.stand_1"} <= set(told["shown"]["shown"])
    assert len(frames) == 300 and frames[0] == "00000_3"


def test_a_street_that_cannot_be_walked_is_reported(street, tmp_path):
    def wide_gap(town):
        town["floors"]["pier"]["box"][0] = 36
    told, _ = walk(street, tmp_path, {"player": "run", "to": 1500}, wide_gap)
    assert told["played"]["fell"] > 3 and 24 < told["played"]["stuck"] < 34 and "splash" in told["shown"]["heard"]
    assert len(told["played"]["falls"]) == told["played"]["fell"] and all(23 < x < 30 for x in told["played"]["falls"]) and told["played"]["short"] == [told["played"]["stuck"], pytest.approx(39.4, abs=.05)]

    def who_glides(town):
        wide_gap(town)
        town["game"] = {"hero": {"glide": 1.5, "lamp": [1, .6, .3]}}
    glided, _ = walk(street, tmp_path, {"player": "run", "to": 1500, "every": 5}, who_glides, drawings=("hero.glide_0", "hero.glide_1"))
    assert glided["played"]["fell"] == 0 and glided["played"]["hero"][0] > 38 and {"hero.glide_0", "hero.glide_1"} <= set(glided["shown"]["shown"])


def test_keys_come_when_they_are_due(street, tmp_path):
    keys = [[5, "right", 1], [">6", "right", 0], ["+30", "left", 1], ["+20", "left", 0]]
    told, frames = walk(street, tmp_path, {"keys": keys, "to": 200, "at": [100, 200]})
    assert 3 < told["played"]["hero"][0] < 5 and told["played"]["hero"][1] == 0 and frames == ["00000_100", "00001_200"]
    stopped, _ = walk(street, tmp_path, {"keys": [[5, "right", 1]], "to": 300})
    assert stopped["played"]["hero"] == [pytest.approx(7.7, abs=.01), 0]                                          # nobody walks through the crate
    hop, _ = walk(street, tmp_path, {"keys": [[5, "jump", 1], ["+25", "jump", 0]], "to": 120, "every": 1})
    assert {"hero.rise", "hero.top", "hero.fall", "hero.land"} <= set(hop["shown"]["shown"]) and hop["played"]["hero"] == [2, 0]


def test_what_falls_and_what_rises(street, tmp_path):
    """Bits in the air of a level: as many as it says, everywhere in the picture and through its depth, where the wind and the time have them."""
    def weather(town):
        town["weather"] = [{"colours": [[1, 1, 1], [.5, .5, .6]], "count": 80, "fall": 1.2, "drift": .6, "y": [-6, 20]}, {"smoke": [[5, 4, 6]], "colours": [[.3, .3, .3]], "count": 7}]
    told, _ = walk(street, tmp_path, {"player": "run", "to": 60, "every": 20}, weather)
    assert told["shown"]["bits"] >= 87
    source = (ASSETS / "world.js").read_text(encoding="utf-8")
    (tmp_path / "air.cjs").write_text(source + """
      World.start({ floors: { a: { box: [0, 60, 0, 4, 0] } }, stands: [], end: 60, water: null, air: {}, weather: [{ colours: [[1, 0, 0]], count: 200, fall: 2, drift: 0, swing: 0, y: [0, 10] }, { smoke: [[9, 4, 6]], colours: [[0, 1, 0]], high: 3 }] });
      const at = t => World.air({ camera: World.camera(12), time: t, drawn: [] }).drawn, a = at(3), b = at(3.1), c = World.camera(12), bits = a.filter(d => d.spark[0]), smoke = a.filter(d => d.spark[1]);
      console.log(JSON.stringify({ bits: bits.length, smoke: smoke.length, left: Math.min(...bits.map(d => d.x)), right: Math.max(...bits.map(d => d.x)), low: Math.min(...bits.map(d => d.z)), high: Math.max(...bits.map(d => d.z)),
        near: Math.min(...bits.map(d => d.y)), far: Math.max(...bits.map(d => d.y)), falls: bits.filter((d, i) => b[i].z < d.z).length, rises: Math.max(...smoke.map(d => d.z)), own: World.air({ camera: c, time: 1, drawn: [], air: false }).drawn.length }));""", encoding="utf-8")
    seen = json.loads(subprocess.run([require_node(), str(tmp_path / "air.cjs")], capture_output=True, text=True, encoding="utf-8", timeout=60, check=True).stdout)
    assert seen["bits"] == 200 and seen["smoke"] == 9 and seen["left"] < 2 and seen["right"] > 22 and seen["low"] < 0 and seen["high"] > 11 and 0 <= seen["near"] < 1 and 7 < seen["far"] <= 10
    assert seen["falls"] > 190 and 7 < seen["rises"] <= 9 and seen["own"] == 0


live = pytest.mark.skipif(not os.environ.get("FORGE_BROWSER"), reason="set FORGE_BROWSER to a Chrome or Edge executable to play the page itself")


@live
def test_the_page_plays_and_is_filmed(street, tmp_path):
    require_ffmpeg()
    done = run_cli([SCRIPT, "play", "--page", street / "street.html", "--output-dir", tmp_path / "play", "--seconds", "6", "--every", "1.5", "--timeout", "90"], timeout=120)
    said = json.loads(done.stdout)
    assert done.returncode == 0 and said["status"] == "pass" and said["pictures"] == 4 and said["fell"] == 0 and said["hero"][0] > 20, done.stderr
    seen = run_cli([SCRIPT, "play", "--page", street / "street.html", "--output-dir", tmp_path / "look", "--places", "6,16", "--size", "640x360", "--timeout", "90"], timeout=120)
    assert seen.returncode == 0, seen.stderr
    with Image.open(tmp_path / "look" / "x6.png") as opened:
        picture = np.asarray(opened.convert("RGB")).astype(float)
    assert picture.shape == (360, 640, 3) and picture[:60].mean() > 5 and picture.std() > 12
    filmed = run_cli([SCRIPT, "film", "--page", street / "street.html", "--output-dir", tmp_path / "film", "--seconds", "1.5", "--size", "320x180", "--timeout", "90"], timeout=120)
    assert filmed.returncode == 0 and json.loads(filmed.stdout)["filmSeconds"] == 1.5 and (tmp_path / "film" / "film.mp4").stat().st_size > 5000, filmed.stderr


@pytest.mark.skipif(os.environ.get("FORGE_TEST_BLENDER") != "1", reason="set FORGE_TEST_BLENDER=1 to run the real Blender")
def test_the_real_light(street, tmp_path):
    level = side_sample.level(street, light={"sky": ["#8090c0", .4], "sun": {"colour": "#ffd0a0", "power": 2, "from": [.6, -.7, .8]}, "flash": {"colour": "#c0d0ff", "power": 4}})
    try:
        done = run_cli([SCRIPT, "bake", "--level", level, "--pieces", street / "pieces", "--output-dir", tmp_path / "light", "--samples", "24", "--blenders", "2"], timeout=300)
        assert done.returncode == 0, done.stderr
        assert {file.stem for file in (tmp_path / "light").iterdir()} == {"light", "lane", "house", "house 2", "crate 1", "post", "floor_street", "floor_pier"}
        packed = run_cli([SCRIPT, "pack", "--level", level, "--pieces", street / "pieces", "--light", tmp_path / "light", "--output-dir", tmp_path / "data"])
        town = json.loads((tmp_path / "data" / "town.json").read_text(encoding="utf-8"))
        assert packed.returncode == 0 and town["flash"] == pytest.approx([.527, .631, 1], abs=.001) and town["lane"]["states"] == 2, packed.stderr
        with np.load(tmp_path / "light" / "house.npz") as seen:
            rest = seen["rest"].astype(float)
        assert rest[36:42, 14:30].mean() > rest[53:58].mean() * 3 and rest[23:26, 40:80].mean() < rest[53:58, 40:80].mean()      # the window shines, the eave throws a shadow
    finally:
        side_sample.level(street)


class LostGraphics:
    """A browser whose page lost its WebGL context: getParameter answers null, so the page names no graphics card."""

    def __init__(self, *_, **__):
        self.on_frame = None

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False

    def messages(self, timeout):
        yield {"kind": "error", "text": "the graphics card reports fault 37442"}
        yield {"kind": "played", "speed": [20, 20]}
        yield {"kind": "done", "graphics": None}


def test_a_page_without_its_graphics_card_is_reported_not_a_crash(street, tmp_path, monkeypatch):
    monkeypatch.setattr(SIDE.hd2d_page, "Running", LostGraphics)
    end = SIDE.play(street / "street.html", tmp_path / "play", browser=Path(sys.executable), timeout=5)
    assert end["status"] == "fail" and end["problems"] == ["the graphics card reports fault 37442"] and end["graphics"] == ""

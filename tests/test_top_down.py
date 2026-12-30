"""The maps of top_down.py: the plan and the words for the painter, painted sheets and pieces read to true cells, what stands where and who can
walk there, the light, the page put together, its example walked by rules (Node), the same map as engine data, and with FORGE_BROWSER naming a
Chrome or Edge executable the page itself, played and filmed."""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import zlib
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

import top_sample
from forge_testutils import SKILLS_DIR, assert_cli_help, load_script, numbers_in_alpha, require_ffmpeg, require_node, run_cli, script_path

SKILL = "generate2dmap"
TOP, PICTURES, PAGE = (load_script(SKILL, name) for name in ("top_down", "hd2d_pictures", "hd2d_page"))
SCRIPT = script_path(SKILL, "top_down")
ASSETS = SKILLS_DIR / SKILL / "assets" / "top-page"


def told(done):
    return json.loads(done.stdout)


@pytest.fixture(scope="module")
def shore(tmp_path_factory):
    """Two maps from the plan to the page; what every step said lies beside them."""
    pytest.importorskip("scipy")
    root, said = tmp_path_factory.mktemp("shore"), {}
    (root / "gen").mkdir()
    top_sample.paint_sheets(root), top_sample.figures(root)
    maps = [top_sample.level(root, name) for name in ("shore", "yard")]
    for number, (map_file, lighter) in enumerate([(maps[0], 0), (maps[0], 10), (maps[1], 0)], 1):
        TOP.plan(map_file, root / f"plan{number}")
        said[f"plan{number}"] = json.loads((root / f"plan{number}" / "todo.json").read_text(encoding="utf-8"))
        for entry in said[f"plan{number}"]["todo"]:
            top_sample.paint_ground(root, root / f"plan{number}", entry["name"], lighter)
    done = run_cli([SCRIPT, "things", "--map", maps[0], "--map", maps[1], "--output-dir", root / "things"])
    assert done.returncode == 0, done.stderr
    said["things"] = told(done)
    said["grounds"] = [TOP.ground(map_file, root / f"ground{number}") for number, map_file in enumerate(maps, 1)]
    packed = run_cli([SCRIPT, "pack", "--map", maps[0], "--ground", root / "ground1", "--map", maps[1], "--ground", root / "ground2", "--things", root / "things",
                      "--output-dir", root / "data"])
    assert packed.returncode == 0, packed.stderr
    said["pack"] = told(packed)
    built = run_cli([SCRIPT, "build", "--data", root / "data", "--title", "The <shore>", "--output", root / "shore.html"])
    assert built.returncode == 0, built.stderr
    (root / "said.json").write_text(json.dumps(said), encoding="utf-8")
    return root


def said(root):
    return json.loads((root / "said.json").read_text(encoding="utf-8"))


def packed(root, name):
    return json.loads((root / "data" / name).read_text(encoding="utf-8"))


def picture(path):
    with Image.open(path) as opened:
        return np.asarray(opened.convert("RGBA" if opened.mode == "RGBA" else "RGB")).copy()


# ------------------------------------------------------------------ the map file
@pytest.mark.parametrize("more, words", [
    ({"colour": 1}, "does not know colour"), ({"size": None}, "needs size"), ({"name": "The Shore"}, "small letters, digits"), ({"size": [380, 240]}, "at least 400 x 240"),
    ({"manner": {"words": "nice", "picture": "gen/manner.png"}}, "there is no ready look"), ({"base": "mud"}, "no kind 'mud'"),
    ({"land": [{"kind": "sand"}]}, "needs one of line, area, below"), ({"land": [{"kind": "lava", "area": [[1, 1], [9, 1], [9, 9]]}]}, "no kind 'lava'"),
    ({"kinds": {"dust": {"plan": "#d6be90", "words": "fine dust"}}}, "too much alike"), ({"kinds": {"dust": {"words": "fine dust"}}}, "needs plan"),
    ({"water": {"deep": ["#102030", "#405060"], "colour": 3}}, "does not know colour"), ({"put": [["house", 100, 100]]}, "no thing 'house'"),
    ({"things": {"tre": {"kind": "tree"}}}, "no sheet has a thing with this name"), ({"things": {"tree": {"kind": "bendy"}}}, "kind is one of still, tree"),
    ({"fields": [{"of": "reed*", "step": [9, 9]}]}, "no sheet has 'reed*'"), ({"places": {"far": [900, 20]}}, "lies outside the map"),
    ({"people": [["ghost", 10, 10]]}, "the figure one of"), ({"exits": [{"to": "yard", "box": [9, 9, 4, 4], "at": [1, 1]}]}, "box is [left, top, right, bottom]"),
    ({"sheets": {"more": {"what": "x", "names": "hut"}}}, "'hut' is there twice"), ({"light": {"moon": 1}}, "does not know moon"),
])
def test_a_wrong_map_says_what_is_wrong_before_any_work(tmp_path, more, words):
    with pytest.raises(ValueError, match=re.escape(words)):
        TOP.read_map(top_sample.level(tmp_path, **more))


def test_a_kit_has_what_maps_share_and_the_map_wins(tmp_path):
    data = TOP.read_map(top_sample.level(tmp_path, water={"deep": ["#400000", "#ff8000"], "what": "slow lava"}))
    assert data["water"]["deep"][0] == "#400000" and data["water"]["fall"] and data["kinds"]["turf"]["sways"] and data["view"] == 120
    assert data["exits"][0]["box"] == [606, 130, 619, 170]                                    # at the rim it comes as far in as a foot can go
    (tmp_path / "kit.json").write_text(json.dumps({"size": [400, 240]}), encoding="utf-8")
    with pytest.raises(ValueError, match="has only what several maps share"):
        TOP.read_map(tmp_path / "shore.json")


def test_smooth_water_is_opt_in(tmp_path):
    assert TOP.water_record(TOP.read_map(top_sample.level(tmp_path)))["smooth"] is False
    for enabled in (True, False):
        data = TOP.read_map(top_sample.level(tmp_path, water={"smooth": enabled}))
        assert TOP.water_record(data)["smooth"] is enabled
    with pytest.raises(ValueError, match="water smooth needs true or false"):
        TOP.read_map(top_sample.level(tmp_path, water={"smooth": "false"}))


def test_names_and_pieces():
    assert TOP.listed("oak reed0-2 -") == ["oak", "reed0", "reed1", "reed2", "-"] and TOP.matching("reed* oak", ["reed1", "ash", "oak"]) == ["reed1", "oak"]
    for size in ((400, 240), (620, 240), (960, 720), (1240, 700)):
        lies = TOP.spots(*size)
        covered = np.zeros(size[::-1], int)
        for x, y, _ in lies:
            covered[y:y + 240, x:x + 400] += 1
        assert covered.min() == 1 and max(x for x, _, _ in lies) == size[0] - 400 and len({entry[:2] for entry in lies}) == len(lies)
        assert all(abs(a[0] - b[0]) <= 300 for a in lies for b in lies if a[1] == b[1] and b[0] > a[0] and not any(a[0] < c[0] < b[0] for c in lies))


# ------------------------------------------------------------------ words for the painter
def test_the_first_piece_is_painted_alone_and_shows_the_way_to_the_others(shore):
    first, second, yard = (said(shore)[f"plan{number}"] for number in (1, 2, 3))
    assert [entry["name"] for entry in first["todo"]] == ["ground_shore_0_0"] and first["later"] == ["ground_shore_220_0"]
    assert [entry["name"] for entry in second["todo"]] == ["ground_shore_220_0"] and second["later"] == [] and [entry["name"] for entry in yard["todo"]] == ["ground_yard_0_0"]
    assert [len(entry["todo"][0]["references"]) for entry in (first, second)] == [2, 3] and second["todo"][0]["references"][2].endswith("gen/ground_shore_0_0/generated.png")
    words = (shore / "plan2" / "ground_shore_220_0.txt").read_text(encoding="utf-8")
    assert "- pure blue (0, 0, 255): it stays ONE single flat pure blue" in words and "brown (150, 110, 74): trodden earth" in words and top_sample.MANNER in words
    assert "already painted in the final manner" in words and picture(shore / "plan2" / "ground_shore_220_0_plan.png").shape == (960, 1600, 3)
    assert TOP.plan(shore / "shore.json", shore / "plan_done")["todo"] == []                   # nothing is asked for that is there


def test_every_sheet_gets_its_own_words(shore, tmp_path):
    (tmp_path / "gen").mkdir()
    Image.new("RGB", (64, 36), (200, 180, 140)).save(tmp_path / "gen/manner.png")
    done = TOP.plan(top_sample.level(tmp_path), tmp_path / "plan")
    assert set(done["todo"]) == {"ground_shore_0_0", "things", "tree", "tufts", "water", "fall"}
    words = {name: (tmp_path / "plan" / f"{name}.txt").read_text(encoding="utf-8") for name in done["todo"]}
    assert "pure blue (0, 0, 255), everywhere" in words["tree"] and "about 6 by 6 image pixels" in words["tree"] and "It is alone" in words["tree"]
    assert "6 single things in 2 straight rows" in words["tufts"] and "about 4 by 4" in words["tufts"] and "pure magenta (255, 0, 255)" in words["tufts"]
    assert "ONLY open water, seen by the camera" in words["water"] and "ONLY falling water, falling straight down" in words["fall"]
    assert all(top_sample.MANNER in text for text in words.values())
    (tmp_path / "gen/manner.png").unlink()
    with pytest.raises(ValueError, match="chosen by the user out of three or four manners"):
        TOP.plan(tmp_path / "shore.json", tmp_path / "plan2")


def test_the_tool_brings_no_look_of_its_own():
    """What the painter is told beyond the words of the map is about cells, camera and grounds, never about a world."""
    own = " ".join(value for name, value in vars(TOP).items() if name.endswith(("_WORDS", "_LIKE", "_JOINS")) and isinstance(value, str)).lower()
    for word in ("night", "day", "sunset", "rain", "snow", "lantern", "cosy", "warm", "cold", "soft edge", "outline", "village", "forest", "town", "classic", "retro", "bit", "fantasy", "refined"):
        assert not re.search(rf"\b{word}\b", own), word
    assert TOP.LIGHT["sun"]["colour"] == TOP.LIGHT["sky"]["colour"] == "#ffffff" and TOP.LOOK == {"corners": 0.0, "soft": .6, "saturation": 1.0, "contrast": 0.0, "round": 1.0, "foot": 1.0}


# ------------------------------------------------------------------ paintings -> cells
def test_things_come_back_cell_by_cell(shore):
    painted, read = top_sample.things(), json.loads((shore / "things" / "things.json").read_text(encoding="utf-8"))
    assert said(shore)["things"]["warnings"] == [] and set(read["things"]) == set(painted) and {name: sheet["cell"] for name, sheet in read["sheets"].items()} == {
        "things": pytest.approx(5, abs=.05), "tree": pytest.approx(6, abs=.05), "tufts": pytest.approx(4, abs=.05)}
    for name, cells in painted.items():
        there = ~((cells == top_sample.MAGENTA).all(-1) | (cells == top_sample.BLUE).all(-1))
        rows, columns = np.flatnonzero(there.any(1)), np.flatnonzero(there.any(0))
        cells, there = (part[rows[0]:rows[-1] + 1, columns[0]:columns[-1] + 1] for part in (cells, there))
        own = picture(shore / "things" / f"{name}.png")
        assert own.shape[:2] == there.shape and (own[..., 3] > 0).tolist() == there.tolist(), name
        assert np.abs(own[..., :3][there].astype(float) - cells[there]).mean() < 6, name        # few colours, but no other ones


def test_a_sheet_that_was_painted_otherwise_is_noticed(shore, tmp_path):
    job = {"name": "things", "file": str(shore / "gen/things/generated.png"), "names": ["hut", "crate", "bush"], "rows": 1, "px": 5., "key": "magenta", "colors": 40, "cell": None, "pitch": None, "high": {}}
    read = TOP.read_sheet(job)
    assert "3 names, but 4 things stand alone" in read["warnings"][0] and set(read["things"]) == {"hut", "crate", "bush", "things_more0"}
    with pytest.raises(ValueError, match="its ground is .* not green"):
        TOP.read_sheet({**job, "key": "green"})
    halved = TOP.read_sheet({**job, "names": ["hut", "crate", "bush", "pier"], "pitch": 10})
    assert halved["things"]["hut"].shape[:2] == (18, 20) and halved["cell"] == 10


def test_things_get_the_height_the_map_asks_for(shore, tmp_path):
    job = {"name": "things", "file": str(shore / "gen/things/generated.png"), "names": ["hut", "crate", "bush", "pier"], "rows": 1, "px": 5., "key": "magenta", "colors": 40, "cell": None,
           "pitch": None}
    read = TOP.read_sheet({**job, "high": {"hut": 24, "pier": 20}})                                  # painted 1.5 times as large
    assert read["cell"] == pytest.approx(7.5, abs=.1) and read["warnings"] == [] and [read["things"][name].shape[0] for name in ("hut", "crate", "bush", "pier")] == [24, 8, 9, 20]
    kept = TOP.read_sheet({**job, "high": {"hut": 34}})                                              # near enough: the painter's own squares are better than any other
    assert kept["cell"] == pytest.approx(5, abs=.05) and kept["things"]["hut"].shape[0] == 36
    small = TOP.read_sheet({**job, "high": {"hut": 60}})
    assert "1.7 times too small" in small["warnings"][0] and small["things"]["hut"].shape[0] == 36
    top_sample.paint_sheets(tmp_path)
    for more, words in (({"high": {"hat": 24}}, "high names hat"), ({"high": {"hut": 24}, "pitch": 7}, "either pitch")):
        sheets = {**top_sample.SHEETS, "things": {**top_sample.SHEETS["things"], **more}}
        with pytest.raises(ValueError, match=words):
            TOP.things([top_sample.level(tmp_path, sheets=sheets, figures=None)], tmp_path / "x", only=["things"])


def test_a_low_thing_beside_tall_ones_stays_in_their_row():
    sheet = np.zeros((100, 120, 4), np.uint8)
    for top, bottom, left, right in ((4, 66, 4, 24), (4, 66, 34, 54), (52, 66, 64, 76), (84, 94, 6, 18), (84, 94, 40, 52), (82, 95, 70, 80)):
        sheet[top:bottom, left:right] = (120, 90, 60, 255)
        sheet[top, left, 0] = 100 + left                                                               # to know it again
    order = [int(piece[1, 1, 0]) - 100 for piece in TOP.pictures.single_objects(sheet, 2, 12)]
    assert order == [4, 34, 64, 6, 40, 70]


def test_nothing_of_the_key_colour_stays():
    """A leaf on magenta as a painter leaves it: tinged tips and single tinged cells inside. A pink flower stays pink."""
    y, x = np.mgrid[:40, :40]
    leaf = ((x - 20) / 17) ** 2 + ((y - 20) / 12) ** 2 < 1
    drawing = np.zeros((40, 40, 4), np.uint8)
    drawing[leaf] = (90, 130, 60, 255)
    drawing[14:22, 22:30] = (224, 90, 190, 255)                                                        # the flower
    rim = leaf & ~TOP.grid.np.roll(leaf, 1, 0)
    drawing[rim] = (170, 100, 160, 255)
    drawing[24, 12], drawing[27, 20], drawing[18, 10] = (227, 80, 200, 255), (215, 60, 190, 255), (197, 44, 160, 255)
    clean = TOP.without_key(drawing, np.array((255, 0, 255))).astype(int)
    solid, pink = clean[..., 3] > 0, np.minimum(clean[..., 0], clean[..., 2]) - clean[..., 1] > 12
    flower = np.zeros((40, 40), bool)
    flower[14:22, 22:30] = True
    assert not (solid & pink & ~flower).any() and (pink & flower).sum() >= 56 and solid.sum() > .93 * leaf.sum()


def test_the_plans_own_colour_left_in_a_painting_is_told(shore, tmp_path):
    top_sample.paint_sheets(tmp_path)
    map_file, name = top_sample.level(tmp_path), "ground_shore_0_0"
    for number, (x, y, _) in enumerate(TOP.spots(620, 240)):
        TOP.plan(map_file, tmp_path / f"plan{number}")
        top_sample.paint_ground(tmp_path, tmp_path / f"plan{number}", TOP.piece_name({"name": "shore"}, x, y))
    file = tmp_path / "gen" / name / "generated.png"
    painted = picture(file).copy()
    painted[560:640, 600:760] = (150, 110, 74)                                                         # a corner of the way as flat as on the plan
    TOP.Image.fromarray(painted).save(file)
    assert TOP.ground(map_file, tmp_path / "good")["warnings"][0].startswith(f"{name}: round 170, 150 it still has the flat colour that stands for 'path'")


def test_pieces_become_one_ground_without_a_step(shore):
    ground, land = picture(shore / "ground1" / "ground.png"), TOP.Land(TOP.read_map(shore / "shore.json"))
    blue = (ground == top_sample.BLUE).all(-1)
    assert ground.shape == (240, 620, 3) and (blue == land.of("sea")).mean() > .995
    sand = land.of("sand") & ~blue
    left, right = (ground[:, part][sand[:, part]].astype(float).mean(0) for part in (slice(0, 200), slice(420, 620)))
    assert np.abs(left - right).max() < 3                                                       # the second piece was painted 10 lighter
    top_sample._save(np.zeros((200, 400, 3)), shore / "gen/ground_yard_0_0/other.png", 4)
    (shore / "gen/ground_yard_0_0/other.png").replace(shore / "gen/ground_yard_0_0/kept.png")
    data = json.loads((shore / "ground1" / "ground.json").read_text(encoding="utf-8"))
    assert data["qa"]["status"] == "pass" and len(data["pieces"]) == 2


def test_flat_ground_stays_flat(shore):
    """Ground painted in one colour a kind: what lies on it keeps its tone, the painter's grain stays unseen, and there is no step between two pieces."""
    land, rng, pieces = TOP.Land(TOP.read_map(shore / "shore.json")), np.random.default_rng(5), []
    colours = np.array([{"sand": (240, 226, 204), "path": (226, 200, 160), "turf": (150, 170, 120), "wall": (120, 110, 104), "sea": top_sample.BLUE}[name] for name in land.names], float)
    dry = land.of("sand")
    free = [(x, y) for y in range(20, 220, 10) for x in (*range(30, 200, 30), *range(430, 600, 30)) if dry[y - 3:y + 4, x - 3:x + 9].all()]
    dents = [spot for spot in free if spot[0] < 220][:2] + [spot for spot in free if spot[0] > 420][:2]                 # two on each piece, on sand
    assert len(dents) == 4
    for number, (x, y, _) in enumerate(TOP.spots(620, 240)):
        kind = land.kind[y:y + TOP.PIECE[1], x:x + TOP.PIECE[0]]
        cells = colours[kind] + (kind != land.names.index("sea"))[..., None] * (rng.normal(0, 1, (*kind.shape, 1)) + 4 * number)
        for right, down in dents:
            if x <= right < x + TOP.PIECE[0] and y <= down < y + TOP.PIECE[1]:
                cells[down - y, right - x:right - x + 5] = (190, 142, 112)
        if number:                                                                                                  # and a large dark patch: this piece has far more contrast
            cells[170:200, 300 - x:400 - x][kind[170:200, 300 - x:400 - x] == land.names.index("sand")] = (96, 70, 60)
        pieces.append((x, y, cells))
    ground = TOP.join(land, pieces).astype(float)
    sand = land.of("sand") & (ground.sum(-1) > 600)
    assert ground[sand].std(0).max() < 2.5 and np.abs(np.median(ground[:, :200][sand[:, :200]], 0) - np.median(ground[:, 420:][sand[:, 420:]], 0)).max() < 1.5
    for right, down in dents:
        assert np.abs(ground[down, right:right + 5] - (190, 142, 112)).max() < 9, (right, down, ground[down, right])


def test_a_piece_of_another_shape_is_refused(shore, tmp_path):
    top_sample.figures(tmp_path)
    yard = top_sample.level(tmp_path, "yard")
    with pytest.raises(ValueError, match="not painted yet: ground_yard_0_0"):
        TOP.ground(yard, tmp_path / "x")
    top_sample._save(np.zeros((240, 300, 3)), tmp_path / "gen/ground_yard_0_0/generated.png", 4)
    with pytest.raises(ValueError, match="must have the shape of its plan"):
        TOP.ground(yard, tmp_path / "x")
    assert not (tmp_path / "x").exists()


# ------------------------------------------------------------------ what stands where, and who can walk there
def test_everything_the_page_needs_is_packed(shore):
    names = {file.name for file in (shore / "data").iterdir()}
    assert numbers_in_alpha(shore / "data") == []
    assert {"atlas.webp", "atlas_n.webp", "atlas_m.webp", "sprites.json", "noise.webp", "maps.json", "pack.report"} <= names
    for name in ("shore", "yard"):
        assert {f"{name}-{part}" for part in ("ground.webp", "ground_n.webp", "ground_k.webp", "flow.webp", "water.webp", "shade.webp", "map.json", "walk.z", "kinds.z", "map.png", "walk.png")} <= names
    maps, sprites, land = packed(shore, "maps.json"), packed(shore, "sprites.json"), packed(shore, "shore-map.json")
    assert maps["first"] == "shore" and maps["maps"] == ["shore", "yard"] and maps["figures"]["hero"]["walk"]["side"] == {"ms": [125] * 4, "feet": [0, 2]}
    assert {thing["s"] for thing in land["things"]} <= set(sprites) and {"hut", "tree", "pier", "pier.front", "bush"} <= {thing["s"] for thing in land["things"]}
    assert sprites["tree"]["k"] == TOP.KINDS["tree"] and sprites["tree"]["bend"] > 0 and sprites["hut"]["bend"] == 0 and sprites["hero.walk_side.3"]["h"] == 24
    assert land["kinds"][1] == {"step": "earth", "dust": [pytest.approx(.784, abs=.001), pytest.approx(.659, abs=.001), pytest.approx(.471, abs=.001)]} and land["kinds"][0] == {"step": "sand"}
    assert next(thing for thing in land["things"] if thing["s"] == "pier.front")["y"] == 166 and packed(shore, "pack.report")["qa"]["status"] == "warn"
    assert [text for text in said(shore)["pack"]["warnings"] if "no light is chosen" not in text] == []


def test_what_moves_and_what_shines(shore):
    glow, moves, sprites = picture(shore / "data" / "atlas_n.webp")[..., 2], picture(shore / "data" / "atlas_m.webp")[..., 0] > 0, packed(shore, "sprites.json")

    def part(page, name):
        x, y = sprites[name]["at"]
        return page[y:y + sprites[name]["h"], x:x + sprites[name]["w"]]
    lit = part(glow, "hut") > 0
    assert lit[14:22, 8:16].all() and lit.sum() == 64                                             # the pane, not the wall round it
    tree = part(moves, "tree")
    assert tree[:30].mean() > .4 and not tree[44:].any() and not part(moves, "hut").any()               # the crown moves, the trunk and the hut do not


def test_a_fuller_or_barer_light(shore):
    data = TOP.read_map(shore / "shore.json")
    plain = TOP.light_record(data)
    assert np.allclose(np.add(plain["sun"], plain["sky"]), 1) and plain["glow"] == pytest.approx(.2) and plain["wind"] == [1.0, 1.0, 1]
    data["light"]["sky"] = {"colour": "#8090ff", "power": .4}
    data["light"]["sun"] = {"colour": "#ffffff", "power": 0, "shadow": [-.6, .2]}
    dark = TOP.light_record(data)
    assert dark["glow"] == 1 and dark["from"][0] > 0 > dark["from"][1] and dark["slope"] == [-.6, .2] and dark["sun"] == [0, 0, 0]
    data["light"]["sun"]["shadow"] = [0, -2]
    with pytest.raises(ValueError, match=r"shadow is \[right, down\]"):
        TOP.light_record(data)


def walkable(root, name):
    size = packed(root, f"{name}-map.json")["size"]
    bits = np.frombuffer(zlib.decompress((root / "data" / f"{name}-walk.z").read_bytes()), np.uint8)
    return np.unpackbits(bits.reshape(size[1] // 2, -1), axis=1)[:, :size[0] // 2].astype(bool)


def test_a_foot_stops_at_walls_things_and_people_but_not_on_the_pier(shore):
    free = walkable(shore, "shore")
    at = lambda x, y: bool(free[y // 2, x // 2])  # noqa: E731
    assert at(60, 150) and not at(120, 124) and at(120, 104) and not at(320, 89) and at(240, 149)              # path, hut, behind it, trunk; who stands there is the page's business: he may walk on
    assert not at(515, 200) and at(515, 150) and not at(515, 172) and not at(600, 60) and at(600, 90)          # water, pier, the water below it, rock, sand


def test_an_arch_lets_him_through_and_nobody_leaves_the_picture_at_the_top(shore):
    file = top_sample.level(shore, things={"hut": {"stops": [[-14, 0, 5, 4], [14, 2, 5, 4]]}, "pier": {"kind": "flat"}}, exits=[{"to": "yard", "box": [300, 0, 330, 8], "at": [20, 120]}])
    try:
        data = TOP.read_map(file)
        land, (stock, _) = TOP.Land(data), TOP.stock_of(data, shore / "things")
        hut, turned = [{"s": "hut", "x": 100, "y": 120}], [{"s": "hut", "x": 100, "y": 120, "f": 1}]
        ok, other, free = (TOP.standable(data, land, things, stock, 50, people=False) for things in (hut, turned, []))
        assert ok[112:122, 96:105].all() and not ok[118, 86] and not ok[120, 114] and free[118, 86] and TOP.posts({"stops": [4, 2]}, 1) == [(0, 0, 4, 2)] and TOP.posts({"stops": False}) == []
        assert not other[120, 86] and other[124, 114] and not ok[118, 111]                              # turned about, the lower post is on the left
        assert not free[:35, :270].any() and free[36, 100] and free[10, 310] and not free[:6].any()     # at an exit he may leave
    finally:
        top_sample.level(shore)


def test_what_cannot_be_reached_is_a_fault(shore, tmp_path):
    top_sample.figures(tmp_path)
    (tmp_path / "gen").mkdir()
    alone = top_sample.level(tmp_path, paintings=(shore / "gen").as_posix(), put=[["hut", 120, 130], ["crate", 180, 180]], places={"hut": [120, 146], "east": [600, 150]})
    done = run_cli([SCRIPT, "pack", "--map", alone, "--ground", shore / "ground1", "--things", shore / "things", "--output-dir", tmp_path / "data"])
    assert done.returncode == 4 and told(done)["problems"] == ["shore: place 'east' (600, 150) cannot be reached from the start", "shore: exit 1 to 'yard' cannot be reached from the start"]
    assert any("which is not packed with it" in text for text in told(done)["warnings"]) and any("cannot be reached (red in walk.png)" in text for text in told(done)["warnings"])
    drowned = TOP.read_map(top_sample.level(tmp_path, start=[515, 200], places={}, exits=[]))
    stock, _ = TOP.stock_of(drowned, shore / "things")
    land = TOP.Land(drowned)
    placed, _ = TOP.place(drowned, land, stock)
    assert "nobody can stand at the start" in TOP.faults(drowned, *TOP.reached(TOP.standable(drowned, land, placed, stock), drowned["start"]))[0][0]


def test_fields_fill_what_is_left_and_stay_where_they_belong(shore):
    data = TOP.read_map(shore / "shore.json")
    land, (stock, missing) = TOP.Land(data), TOP.stock_of(data, shore / "things")
    placed, warnings = TOP.place(data, land, stock)
    again, _ = TOP.place(data, land, stock)
    tufts, bushes = ([thing for thing in placed if thing["s"].startswith(name)] for name in ("tuft", "bush"))
    assert missing == [] == warnings and placed == again and 40 < len(tufts) and 8 <= len(bushes) <= 14           # the same every time
    assert all(land.of("turf")[int(thing["y"]), int(thing["x"])] for thing in tufts) and all(190 <= thing["y"] <= 236 and thing["x"] <= 420 for thing in bushes)
    crowd = TOP.read_map(top_sample.level(shore, fields=[{"of": "bush", "on": "sand", "outside": "sound", "step": [30, 20], "patches": .4, "away": 6, "seed": 5}]))
    try:
        thick, _ = TOP.place(crowd, land, stock)
        spots = np.array([(thing["x"], thing["y"]) for thing in thick if thing["s"] == "bush"])
        assert len(spots) > 10 and min(np.hypot(*((a - b) / (14, 7))) for k, a in enumerate(spots) for b in spots[:k]) > .9      # nobody stands in somebody's place
    finally:
        top_sample.level(shore)


def test_the_same_thing_in_two_maps_has_one_drawing_and_one_setting():
    stock, drawing = TOP.Stock(), np.zeros((4, 4, 4), np.uint8)
    stock.add("post", drawing, {"kind": "still"})
    stock.add("post", drawing.copy(), {"kind": "still"})
    with pytest.raises(ValueError, match="another drawing in another map"):
        stock.add("post", drawing + 1, {"kind": "still"})
    with pytest.raises(ValueError, match="other settings in another map"):
        stock.add("post", drawing, {"kind": "tree"})


# ------------------------------------------------------------------ the same map for an engine
def test_the_bundle_passes_the_checks_of_every_other_map(shore, tmp_path):
    done = run_cli([SCRIPT, "bundle", "--map", shore / "shore.json", "--ground", shore / "ground1", "--things", shore / "things", "--output-dir", tmp_path / "bundle"])
    assert done.returncode == 0, done.stderr
    valid = run_cli([script_path(SKILL, "map_bundle"), "validate", "--bundle", tmp_path / "bundle" / "map-bundle.json"])
    assert valid.returncode == 0 and told(valid)["errors"] == told(valid)["warnings"] == 0, valid.stderr
    walked = run_cli([script_path(SKILL, "map_nav"), "check", "--bundle", tmp_path / "bundle" / "map-bundle.json", "--output-dir", tmp_path / "nav"])
    assert walked.returncode == 0 and told(walked)["targets"] == 4 and told(walked)["unreachable"] == 0, walked.stderr      # three places and the exit


# ------------------------------------------------------------------ the page
def test_the_command_line(shore, tmp_path):
    assert_cli_help(SKILL, "top_down")
    lost = run_cli([SCRIPT, "pack", "--map", shore / "shore.json", "--ground", tmp_path, "--things", shore / "things", "--output-dir", tmp_path / "x"])
    assert lost.returncode == 1 and "ground: cannot read" in lost.stderr and not (tmp_path / "x").exists()
    odd = run_cli([SCRIPT, "pack", "--map", shore / "shore.json", "--map", shore / "yard.json", "--ground", shore / "ground1", "--things", shore / "things", "--output-dir", tmp_path / "x"])
    assert odd.returncode == 1 and "one --ground for every --map" in odd.stderr
    again = run_cli([SCRIPT, "build", "--data", shore / "data", "--output", shore / "shore.html"])
    assert again.returncode == 1 and "Refusing to replace" in again.stderr


def test_the_page_is_one_file_with_its_game_inside(shore):
    page = (shore / "shore.html").read_text(encoding="utf-8")
    assert "{{" not in page.split("<script", 1)[0] and "<title>The &lt;shore&gt;</title>" in page and "progress.style.width='80%'" in page
    assert 'id="d-maps.json"' in page and "const World" in page and "const Game" in page and "data-driven" not in page
    assert not [name for name in ("http://", "https://") if name in page.replace("http://www.w3.org", "")]
    driven = TOP.with_pilot(page).decode("utf-8")
    assert 'data-driven="1"' in driven and driven.index("const Record") < driven.index("Beside the page") < driven.index("</body>")
    with pytest.raises(ValueError, match="not a page of top_down.py build"):
        TOP.with_pilot("<html><body></body></html>")


def test_how_it_is_played():
    assert TOP.course(None) == {"tour": True} and TOP.course('["hut", [40, 50], ["wait", 1]]') == {"go": ["hut", [40, 50], ["wait", 1]]}
    assert TOP.course('{"map": "yard", "at": [20, 120], "keys": [[5, "right", 1], ["+20", "right", 0]]}')["place"] == [20, 120]
    assert TOP.course('["hut", ["look", "back"]]', {"hut"}) == {"go": ["hut", ["look", "back"]]}
    for wrong, says in (('{"keys": [["right", 1]]}', "is not [when, key"), ('{"walk": []}', "walk"), ('[["go", 40, 50]]', "is not a place's name"), ('[["wait", "long"]]', "is not a place's name"),
                        ('[["look", "north"]]', "is not a place's name"), ('["hat"]', "no place 'hat'; the maps have hut, shore")):
        with pytest.raises(ValueError, match=re.escape(says)):
            TOP.course(wrong, {"hut", "shore"})


def test_a_calm_painting_of_water_stays_calm():
    rng = np.random.default_rng(3)
    calm = np.full((800, 800, 3), (106, 150, 194), float) + rng.normal(0, 3, (800, 800, 1))                          # one tone with the grain a painter leaves
    calm[200:212, 100:400] = calm[560:572, 300:700] = (190, 214, 236)
    steps, shows = TOP.painted_steps(Image.fromarray(np.uint8(calm.clip(0, 255))), (.34, .62, .80, .915, .985))
    flat = np.bincount(steps.ravel(), minlength=6) / steps.size
    assert flat.max() > .93 and steps.max() >= 4 and shows < 2, flat
    lively = np.uint8((np.kron(rng.random((40, 40)), np.ones((20, 20)))[..., None] * 200 + 30).repeat(3, 2))
    shares = np.bincount(TOP.painted_steps(Image.fromarray(lively), (.34, .62, .80, .915, .985))[0].ravel(), minlength=6) / 65536
    assert np.abs(shares - np.diff([0, .34, .62, .80, .915, .985, 1])).max() < .04, shares                            # a lively one is shared out as before


def walk(shore, tmp_path, job, game=ASSETS / "example-walk.js"):
    """The messages of the pilot, the example (or another game) run by Node."""
    (tmp_path / "job.json").write_text(json.dumps({"size": [64, 36], "what": "play", "speed": False, **job}), encoding="utf-8")
    done = subprocess.run([require_node(), str(SKILLS_DIR.parent / "tests" / "js" / "top-walk.cjs"), str(ASSETS), str(game), str(shore / "data"), str(tmp_path / "job.json")],
                          capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert done.returncode == 0, done.stderr
    messages = [json.loads(line) for line in done.stdout.splitlines()]
    assert not [line for line in messages if line["kind"] in ("error", "failed")], messages
    return {line["kind"]: line for line in messages}, [line["name"] for line in messages if line["kind"] == "frame"]


def test_the_hero_gets_to_every_place_of_both_maps(shore, tmp_path):
    seen, frames = walk(shore, tmp_path, {"tour": True, "to": 9000, "every": 60})
    end = seen["played"]
    assert end["maps"][:2] == ["shore", "yard"] and end["visited"] == 5 and end["lost"] == [] == end["late"] == end["missing"] and "outside" not in end
    assert {"step.sand", "step.earth"} <= set(seen["shown"]["heard"]) and {"hero.walk_side.1", "hero.walk_back.2", "guard.stand_front.0"} <= set(seen["shown"]["shown"])
    assert frames[0] == "00000_60" and len(frames) > 20


def test_keys_come_when_they_are_due(shore, tmp_path):
    seen, frames = walk(shore, tmp_path, {"map": "yard", "place": [200, 120], "keys": [[10, "right", 1], ["+30", "right", 0]], "to": 120, "at": [60, 120]})
    assert seen["played"]["hero"] == ["yard", 260, 120] and frames == ["00000_60", "00001_120"]                                  # half a second at 120 cells a second
    seen, _ = walk(shore, tmp_path, {"place": [515, 150], "keys": [[1, "down", 1]], "to": 60})
    assert seen["played"]["hero"][:2] == ["shore", 515] and 156 < seen["played"]["hero"][2] < 165                                 # nobody walks off the pier into the water
    seen, _ = walk(shore, tmp_path, {"place": [180, 150], "keys": [[1, "right", 1]], "to": 90})
    assert seen["played"]["hero"][1] > 300                                                                                        # but round somebody who stands in the way
    seen, _ = walk(shore, tmp_path, {"place": [570, 150], "keys": [[1, "right", 1]], "to": 90})
    assert seen["played"]["hero"][0] == "yard" and seen["played"]["hero"][1] >= 20                                                # out at the east, in at the west


def eight_sided(folder, mirrored=True):
    """A folder as eight_ways.py join of generate2dsprite writes it: a block that stands (1 drawing) and walks (4), another colour for every side."""
    (folder / "frames").mkdir(parents=True)
    for number, side in enumerate(("s", "se", "e", "ne", "n", "nw", "w", "sw")):
        for move, count in (("stand", 1), ("walk", 4)):
            for k in range(count):
                drawing = np.zeros((28, 16, 4), np.uint8)
                drawing[2:24, 4:12] = (30 * number, 90 + 20 * k, 60, 255)
                Image.fromarray(drawing).save(folder / "frames" / f"{move}_{side}_{k}.png")
    moves = {"stand": {"columns": 1, "ticks": [60]}, "walk": {"columns": 4, "ticks": [6, 6, 6, 6], "step": 5, "events": {"step_l": 1, "step_r": 3}}}
    (folder / "set.json").write_text(json.dumps({"anchor": [8, 24], "mirrored": mirrored, "moves": moves}), encoding="utf-8")


def test_a_figure_of_eight_directions(shore, tmp_path):
    eight_sided(tmp_path / "kid"), eight_sided(tmp_path / "guard", mirrored=False)
    top_sample.paint_sheets(tmp_path), top_sample.figures(tmp_path)
    data = TOP.read_map(top_sample.level(tmp_path, figures={"hero": {"set": "kid"}, "guard": {"set": "guard", "speed": 60, "sideLooks": "right"}, "half": {"set": "hero"}}))
    drawings, hero = TOP.figure_drawings(data, "hero")
    assert set(hero["walk"]) == set(hero["stand"]) == set(TOP.FACES) and hero["speed"] == 50 and hero["walk"]["back_side"] == {"ms": [100] * 4, "feet": [1, 3]}
    assert len(drawings) == 25 and drawings["hero.walk_front_side.2"][1:] == (8., 4) and tuple(drawings["hero.walk_front_side.2"][0][9, 8]) == (30, 130, 60, 255)
    own, guard = TOP.figure_drawings(data, "guard")
    assert len(guard["walk"]) == 8 and guard["speed"] == 60 and guard["walk"]["side"]["ms"] == [83] * 4 and own["guard.stand_front_side_left.0"][0][9, 8, 0] == 210      # a figure that was painted from all eight sides is not mirrored
    with pytest.raises(ValueError, match="no folder of eight_ways.py join"):
        TOP.figure_drawings(data, "half")

    shutil.copytree(shore / "data", tmp_path / "data")
    for file, more in (("maps.json", {"hero": hero, "guard": guard}), ("sprites.json", dict.fromkeys([*drawings, *own], packed(shore, "sprites.json")["hero.walk_front.0"]))):
        known = packed(shore, file)
        (known["figures"] if "figures" in known else known).update(more)
        (tmp_path / "data" / file).write_text(json.dumps(known), encoding="utf-8")
    game = tmp_path / "tells.js"                                                                                                      # says in every step what is drawn of him, and whether it is mirrored
    game.write_text((ASSETS / "example-walk.js").read_text(encoding="utf-8") + """
{ const step = Game.step; Object.defineProperty(Game, 'step', { value: () => { step(); const me = Game.view().things[0]; Game.G.events.push(['sound', me.s.replace(/\\.\\d+$/, '') + (me.flip ? ' mirrored' : ''), 1, 0]); } }); }
""", encoding="utf-8")

    def shows(keys, **job):
        return {word for word in walk(tmp_path, tmp_path, {"map": "yard", "place": [200, 130], "to": 60, "keys": keys, **job}, game)[0]["shown"]["heard"] if word.startswith("hero.")}
    assert "hero.walk_front_side" in shows([[1, "right", 1], [1, "down", 1]]) and "hero.walk_back_side mirrored" in shows([[1, "left", 1], [1, "up", 1]])
    assert "hero.walk_side mirrored" in shows([[1, "left", 1]]) and "hero.walk_back" in shows([[1, "up", 1]])
    let_go = shows([[1, "right", 1], [1, "down", 1], [30, "right", 0], [33, "down", 0]])                                                  # two keys are never let go at once: he stays on the slant
    assert "hero.stand_front_side" in let_go and not let_go & {"hero.walk_front", "hero.stand_front mirrored", "hero.stand_front_side mirrored"}
    assert "hero.walk_front" in shows([[1, "right", 1], [1, "down", 1], [30, "right", 0]])                                               # but who goes on straight turns
    assert "hero.stand_back_side mirrored" in shows([], place=[200, 130], face="back_left")


def test_a_figure_of_three_sides_shows_its_side_on_a_slant(shore, tmp_path):
    seen, _ = walk(shore, tmp_path, {"map": "yard", "place": [200, 130], "to": 40, "every": 10, "keys": [[1, "right", 1], [1, "down", 1]]})
    assert "hero.walk_side.1" in seen["shown"]["shown"] and seen["played"]["missing"] == [] and TOP.course('{"go": [["look", "back_left"]]}')["go"]
    with pytest.raises(ValueError, match="front_right"):
        TOP.course('{"go": [["look", "up"]]}')


def test_who_goes_away_leaves_his_place_free(shore, tmp_path):
    game = tmp_path / "leaves.js"                                                                 # at step 10 the guard starts to walk, at 50 he stands again
    game.write_text((ASSETS / "example-walk.js").read_text(encoding="utf-8") + """
{ const step = Game.step; let t = 0, was; Object.defineProperty(Game, 'step', { value: () => { step(); t++; const p = World.people[0], hear = (what, x, y) => Game.G.events.push(['sound', what + (World.stand(x, y) ? ' free' : ' taken'), 1, 0]);
  if (t === 5) { was = [p.x, p.y]; hear('before', ...was); p.open = true; hear('open', ...was); p.open = false; } if (t >= 10 && t < 50) World.go(p, 0, -1); if (t === 50) World.go(p, 0, 0); if (t === 60) { hear('after', ...was); hear('there', p.x, p.y); } } }); }
""", encoding="utf-8")
    seen, _ = walk(shore, tmp_path, {"to": 80}, game)
    assert {"before taken", "open free", "after free", "there taken"} <= set(seen["shown"]["heard"])


def test_what_flies_is_there(shore, tmp_path):
    data = TOP.read_map(top_sample.level(shore, air=[{"colours": ["#ffffff", "#c0d0ff"], "frames": ["#", ["##", ".#"]], "count": 40, "fall": .4}, {"colours": ["#80ff80"], "around": ["tree"], "count": 3}]))
    try:
        assert TOP.air_record(data)[0]["frames"] == [[1, 1, 1], [2, 2, 0b1011]]
        land = packed(shore, "shore-map.json")
        (tmp_path / "data").mkdir()
        for file in (shore / "data").iterdir():
            if file.suffix in (".json", ".z"):
                (tmp_path / "data" / file.name).write_bytes(file.read_bytes())
        (tmp_path / "data" / "shore-map.json").write_text(json.dumps({**land, "air": TOP.air_record(data)}), encoding="utf-8")
        (tmp_path / "job.json").write_text(json.dumps({"size": [64, 36], "what": "play", "speed": False, "go": ["tree"], "to": 300, "every": 20}), encoding="utf-8")
        done = subprocess.run([require_node(), str(SKILLS_DIR.parent / "tests" / "js" / "top-walk.cjs"), str(ASSETS), str(ASSETS / "example-walk.js"), str(tmp_path / "data"), str(tmp_path / "job.json")],
                              capture_output=True, text=True, encoding="utf-8", timeout=60)
        shown = next(json.loads(line) for line in done.stdout.splitlines() if '"shown"' in line)
        assert shown["air"] == 43
        with pytest.raises(ValueError, match="24 cells are the most"):
            TOP.air_record({"air": [{"colours": ["#ffffff"], "frames": ["#" * 25]}]})
    finally:
        top_sample.level(shore)


live = pytest.mark.skipif(not os.environ.get("FORGE_BROWSER"), reason="set FORGE_BROWSER to a Chrome or Edge executable to play the page itself")


@live
def test_smooth_water_changes_the_surface_and_leaves_the_fall_alone(shore, tmp_path):
    import shutil

    data = shutil.copytree(shore / "data", tmp_path / "data")
    record = packed(shore, "shore-map.json")
    record["water"]["smooth"] = True
    (data / "shore-map.json").write_text(json.dumps(record), encoding="utf-8")
    page = tmp_path / "smooth.html"
    built = run_cli([SCRIPT, "build", "--data", data, "--output", page])
    assert built.returncode == 0, built.stderr
    for source in (shore / "shore.html", page):
        done = run_cli([SCRIPT, "play", "--page", source, "--whole", "--output-dir", tmp_path / source.stem], timeout=120)
        assert done.returncode == 0, done.stderr
    before, after = (picture(tmp_path / name / "shore.png").astype(float) for name in ("shore", "smooth"))
    difference = np.abs(after - before)
    assert difference[190:235, 490:540].mean() > 1
    assert difference[45:95, 505:525].mean() < 1


@live
def test_plain_light_shows_the_ground_as_it_was_painted(shore, tmp_path):
    done = run_cli([SCRIPT, "play", "--page", shore / "shore.html", "--whole", "--output-dir", tmp_path / "whole", "--timeout", "90"], timeout=120)
    assert done.returncode == 0 and told(done)["status"] == "pass", done.stderr
    seen, painted = picture(tmp_path / "whole" / "yard.png").astype(float), picture(shore / "data" / "yard-ground.webp")[..., :3].astype(float)
    assert seen.shape == painted.shape
    bare = np.ones(seen.shape[:2], bool)
    bare[40:80, 180:230] = False                                                                  # the crate and its shadow
    assert np.abs(seen - painted)[bare].mean() < 9 and np.abs(seen[bare].mean(0) - painted[bare].mean(0)).max() < 5
    sea = picture(tmp_path / "whole" / "shore.png").astype(float)[190:235, 490:540]
    assert sea[..., 2].mean() > sea[..., 0].mean() + 30 and sea.std() > 8                          # water with its pattern, no flat blue


@live
def test_what_flies_flies_at_its_height_and_the_camera_begins_at_the_hero(shore, tmp_path):
    (tmp_path / "data").mkdir()
    for file in (shore / "data").iterdir():
        (tmp_path / "data" / file.name).write_bytes(file.read_bytes())
    ring = {"air": [{"colours": ["#ff0000"], "frames": [["####", "####", "####", "####"]], "around": [[300, 120]], "count": 1, "wide": 0, "high": 14, "speed": 0}]}
    yard = json.loads((tmp_path / "data" / "yard-map.json").read_text(encoding="utf-8"))
    yard = {**yard, "air": TOP.air_record(ring), "look": {**yard["look"], "round": 0, "foot": 0}}
    (tmp_path / "data" / "yard-map.json").write_text(json.dumps(yard), encoding="utf-8")
    maps = json.loads((tmp_path / "data" / "maps.json").read_text(encoding="utf-8"))
    (tmp_path / "data" / "maps.json").write_text(json.dumps({**maps, "first": "yard"}), encoding="utf-8")
    built = run_cli([SCRIPT, "build", "--data", tmp_path / "data", "--title", "yard", "--output", tmp_path / "yard.html"])
    assert built.returncode == 0, built.stderr
    done = run_cli([SCRIPT, "play", "--page", tmp_path / "yard.html", "--go", '[["wait", 1]]', "--at", "0.6", "--size", "960x540", "--output-dir", tmp_path / "wide", "--timeout", "90"], timeout=120)
    assert done.returncode == 0, done.stderr
    seen = picture(next((tmp_path / "wide").glob("0*.png"))).astype(int)
    rows, columns = np.nonzero((seen[..., 0] > 180) & (seen[..., 1] < 90) & (seen[..., 2] < 90))
    view = yard["view"]
    cell, left, top = 540 / view, min(max(200, 960 / (540 / view) / 2), 400 - 960 / (540 / view) / 2) - 960 / (540 / view) / 2, min(max(100, view / 2), 240 - view / 2) - view / 2
    assert len(rows) > 8 * cell ** 2 and abs(columns.mean() / cell + left - 300) < 4 and 93 < rows.mean() / cell + top < 117, (len(rows), columns.mean() / cell + left, rows.mean() / cell + top)
    done = run_cli([SCRIPT, "play", "--page", tmp_path / "yard.html", "--go", '[["wait", 1]]', "--at", "0.6", "--size", "270x480", "--output-dir", tmp_path / "high", "--timeout", "90"], timeout=120)
    seen = picture(next((tmp_path / "high").glob("0*.png"))).astype(int)
    rows, columns = np.nonzero((np.abs(seen - (200, 90, 60)).max(-1) < 40))
    assert done.returncode == 0 and len(columns) > 40 and abs(columns.mean() - 135) < 12, (done.stderr, len(columns))                                          # an upright picture shows the hero at once


@live
def test_the_page_plays_and_is_filmed(shore, tmp_path):
    require_ffmpeg()
    done = run_cli([SCRIPT, "play", "--page", shore / "shore.html", "--output-dir", tmp_path / "play", "--every", "3", "--timeout", "90"], timeout=120)
    end = told(done)
    assert done.returncode == 0 and end["status"] == "pass" and end["visited"] == 5 and end["maps"][:2] == ["shore", "yard"] and end["pictures"] > 5, done.stderr
    filmed = run_cli([SCRIPT, "film", "--page", shore / "shore.html", "--output-dir", tmp_path / "film", "--seconds", "1.5", "--size", "320x180", "--timeout", "90"], timeout=120)
    assert filmed.returncode == 0 and told(filmed)["filmSeconds"] == 1.5 and (tmp_path / "film" / "film.mp4").stat().st_size > 5000, filmed.stderr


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
        yield {"kind": "played", "speed": 20}
        yield {"kind": "done", "graphics": None}


def test_a_page_without_its_graphics_card_is_reported_not_a_crash(shore, tmp_path, monkeypatch):
    monkeypatch.setattr(TOP.hd2d_page, "Running", LostGraphics)
    end = TOP.play(shore / "shore.html", tmp_path / "play", browser=Path(sys.executable), timeout=5)
    assert end["status"] == "fail" and end["problems"] == ["the graphics card reports fault 37442"] and end["graphics"] == ""


def _numbered_drawings(folder, names=("frame_100.png", "frame_999.png", "frame_1000.png")):
    """Drawings whose red says where they stand: 1, 2, 3 in the order of their numbers."""
    folder.mkdir(parents=True, exist_ok=True)
    for value, name in enumerate(names, 1):
        page = np.zeros((6, 4, 4), np.uint8)
        page[1:6, 1:3] = (value, 0, 0, 255)
        Image.fromarray(page, "RGBA").save(folder / name)


def test_a_figure_set_keeps_its_drawings_in_number_order_past_999(tmp_path):
    _numbered_drawings(tmp_path / "walk" / "clean")
    (tmp_path / "walk" / "motion.json").write_text(json.dumps({"anchor": [2, 6], "durationsMs": [100, 100, 100]}), encoding="utf-8")
    frames, ms = TOP._frames({"home": tmp_path}, "walk", "walk")
    assert [int(drawing[3, 1, 0]) for drawing, _, _ in frames] == [1, 2, 3] and ms == [100, 100, 100]

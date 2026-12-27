"""Tests for solid_forms.py: a form of plain solids, its painted skin read back onto it, and what comes out of it: sides, slices,
pieces, a page. What an image model would paint is made here by rule; with FORGE_BROWSER the page itself is turned and broken."""
from __future__ import annotations

import json
import os
import subprocess

import numpy as np
import pytest
from PIL import Image

from forge_testutils import SKILLS_DIR, assert_cli_help, load_script, require_node, run_cli, script_path
from made_once import made_once

SKILL = "generate2dsprite"
SOLID = load_script(SKILL, "solid_forms")
SCRIPT = script_path(SKILL, "solid_forms")
WALL, ROOF, DOOR, LAMP = (150, 120, 84), (168, 64, 56), (52, 40, 60), (250, 220, 110)
HUT = {"name": "hut", "size": [24, 20, 26], "look": "a small wooden hut with a lamp at its side", "views": ["front", "right", "top"], "glow": ["lamp"], "pieces": 6,
       "parts": [{"name": "wall", "color": "#967854", "box": [4, 4, 0, 20, 16, 14]},
                 {"name": "roof", "color": "#a84038", "prism": [[1, 13], [12, 24], [23, 13]], "along": "y", "from": 2, "to": 18},
                 {"name": "door", "color": "#34283c", "box": [9, 3, 0, 15, 5, 9], "mark": True},
                 {"name": "lamp", "color": "#fadc6e", "ball": [21, 6, 8], "radius": 2},
                 {"name": "arm", "color": "#34283c", "rod": [[19, 6, 10], [21, 6, 10]], "radius": .8}]}
OWN = {"wall": WALL, "roof": ROOF, "door": DOOR, "lamp": LAMP, "arm": DOOR}


def told(done):
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout)


def painted(folder, ask, forms, *, narrower=1.) -> Image.Image:
    """The painter: every view of the plan in the parts' own colours, boards on the wall, a soft hand, a little beside its place."""
    record = json.loads((ask / "ask.json").read_text(encoding="utf-8"))
    cell, page = record["cell"], Image.new("RGB", tuple(record["size"]), SOLID.kp.KEYS[record["key"]])
    for spot in record["views"]:
        form = SOLID.Form(forms[spot["form"]])
        first = SOLID.straight_views(form.v)[spot["view"]]
        seen = np.where(first[..., 0] >= 0, form.v[first[..., 0], first[..., 1], first[..., 2]], 0)
        dots = np.zeros((*seen.shape, 4), np.uint8)
        for name, colour in OWN.items():
            dots[seen == form.names.index(name)] = (*colour, 255)
        boards = (seen == form.names.index("wall")) & (np.arange(seen.shape[0])[:, None] % 4 == 0)
        dots[boards, :3] = (112, 86, 58)
        large = Image.fromarray(dots, "RGBA").resize((round(seen.shape[1] * cell * narrower), seen.shape[0] * cell), Image.Resampling.NEAREST)
        page.paste(large, (spot["at"][0] * cell + 2, spot["at"][1] * cell - 1), large)
    noise = np.random.default_rng(3).normal(0, 4, (page.height, page.width, 3))
    page = Image.fromarray((np.asarray(page) + noise).clip(0, 255).astype(np.uint8))
    page.save(folder)
    return page


@pytest.fixture(scope="module")
def hut(tmp_path_factory):
    """The hut from its form to the solid."""
    return made_once(tmp_path_factory, "solid-hut", make_hut)


def make_hut(root):
    (root / "hut.json").write_text(json.dumps(HUT), encoding="utf-8")
    said = told(run_cli([SCRIPT, "ask", "--form", root / "hut.json", "--output-dir", root / "ask"]))
    painted(root / "painting.png", root / "ask", {"hut": root / "hut.json"})
    (root / "ask.txt").write_text(json.dumps(said), encoding="utf-8")
    (root / "read.txt").write_text(json.dumps(told(run_cli([SCRIPT, "read", "--ask", root / "ask", "--painting", root / "painting.png", "--output-dir", root / "solids"]))), encoding="utf-8")


def form(tmp_path, *parts, size=(20, 20, 20), **more):
    path = tmp_path / "form.json"
    path.write_text(json.dumps({"name": "thing", "size": list(size), "look": "a thing", "views": ["front"], "parts": [{"name": f"p{i}", "color": "#808080", **part} for i, part in enumerate(parts)], **more}), encoding="utf-8")
    return SOLID.Form(path)


@pytest.mark.parametrize("part, dots, tolerance", [
    ({"box": [2, 2, 2, 8, 7, 5]}, 90, 0), ({"rod": [[10, 10, 0], [10, 10, 10]], "radius": 5}, 785, .06), ({"rod": [[10, 10, 0], [10, 10, 10]], "radius": 5, "hole": 3}, 503, .1),
    ({"ball": [10, 10, 10], "radius": 6}, 905, .05), ({"prism": [[4, 2], [16, 2], [10, 14]], "along": "y", "from": 5, "to": 9}, 288, .1),
    ({"turned": [[0, 4], [10, 4]], "at": [10, 10, 2]}, 503, .08), ({"turned": [[0, 4], [10, 4]], "at": [10, 10, 2], "deep": .5}, 251, .12)])
def test_every_shape_has_its_volume(tmp_path, part, dots, tolerance):
    assert abs(int((form(tmp_path, part).v > 0).sum()) - dots) <= tolerance * dots


def test_parts_cut_fill_mark_and_mirror(tmp_path):
    box = {"box": [2, 2, 0, 18, 18, 10]}
    assert (form(tmp_path, box, {"box": [2, 2, 0, 18, 18, 5], "cut": True}).v > 0).sum() == 16 * 16 * 5
    behind = form(tmp_path, box, {"box": [0, 0, 0, 20, 20, 12], "behind": True}).v
    assert (behind == 1).sum() == 2560 and (behind == 2).sum() == 4800 - 2560                             # fills only what was empty
    mark = form(tmp_path, box, {"box": [0, 0, 4, 20, 20, 6], "mark": True}).v
    assert (mark > 0).sum() == 2560 and (mark == 2).sum() == 512                                          # colours only what was there
    mirrored = form(tmp_path, {"box": [1, 5, 0, 4, 8, 9], "mirror": "x"}).v
    assert (mirrored > 0).sum() == 2 * 81 and (mirrored == mirrored[:, :, ::-1]).all()
    leaning = form(tmp_path, {"box": [8, 8, 0, 12, 12, 18], "turn": {"about": "y", "by": 20, "at": [10, 10, 0]}}).v
    assert np.nonzero(leaning[17:].any((0, 1)))[0].mean() > 13                                            # its top went to the right


@pytest.mark.parametrize("wrong, words", [({"parts": []}, "parts"), ({"size": [400, 10, 10]}, "size"), ({"name": "a b"}, "letters"), ({"views": ["below"]}, "views"), ({"glow": ["moon"]}, "glow")])
def test_a_wrong_form_says_what_is_wrong(tmp_path, wrong, words):
    path = tmp_path / "form.json"
    path.write_text(json.dumps({**HUT, **wrong}), encoding="utf-8")
    done = run_cli([SCRIPT, "show", "--form", path, "--output-dir", tmp_path / "show"])
    assert done.returncode == 1 and words in done.stderr and not (tmp_path / "show").exists()


def test_the_bare_form_is_shown_and_loose_dots_are_told(tmp_path):
    path = tmp_path / "form.json"
    parts = [{"name": "beam", "color": "#202020", "box": [8, 8, 2, 12, 12, 6]}, *HUT["parts"], {"name": "bird", "color": "#202020", "box": [0, 0, 22, 2, 2, 24]},
             {"name": "ring", "color": "#202020", "box": [0, 8, 0, 4, 10, 10]}, {"name": "ring", "box": [1, 8, 3, 3, 10, 8], "cut": True}]
    path.write_text(json.dumps({**HUT, "parts": parts}), encoding="utf-8")
    said = told(run_cli([SCRIPT, "show", "--form", path, "--output-dir", tmp_path / "show"]))
    words = " ".join(said["warnings"])
    assert "hang in the air" in words and "8 dots of bird round x 1, y 1, z 23" in words and "nothing of beam is left" in words and list((tmp_path / "show").glob("*.png"))
    assert said["openings"]["front"] == ["10 dots round x 2, z 6"] and "beam" not in said["parts"] and "bird" in said["parts"] and "one colour" not in words


def test_a_second_colour_in_one_part_is_told(tmp_path):
    path = tmp_path / "form.json"
    wall = HUT["parts"][0]
    more = [{**wall, "color": "#d8b040", "box": [2, 2, 1, 5, 5, 3]}, {"name": "sill", "color": "#d8b040", "box": [6, 2, 1, 9, 5, 3]}, {"name": "sill", "color": "#D8B040", "box": [9, 2, 1, 11, 5, 3]}]
    path.write_text(json.dumps({**HUT, "parts": [*HUT["parts"], *more]}), encoding="utf-8")
    words = " ".join(told(run_cli([SCRIPT, "show", "--form", path, "--output-dir", tmp_path / "show"]))["warnings"])
    assert f"{wall['name']}: a part has one colour in the plan" in words and "sill" not in words


def test_things_may_be_named_one_by_one_or_together(hut, tmp_path):
    second = json.loads((hut / "hut.json").read_text(encoding="utf-8")) | {"name": "shed"}
    (tmp_path / "shed.json").write_text(json.dumps(second), encoding="utf-8")
    counts = [told(run_cli([SCRIPT, "ask", *words, "--output-dir", tmp_path / f"ask-{n}"]))["views"]
              for n, words in enumerate((["--form", hut / "hut.json", "--form", tmp_path / "shed.json"], ["--form", hut / "hut.json", tmp_path / "shed.json"]))]
    assert counts[0] == counts[1] > told(run_cli([SCRIPT, "ask", "--form", hut / "hut.json", "--output-dir", tmp_path / "ask-one"]))["views"]


def test_the_order_names_every_view(hut):
    record, words = json.loads((hut / "ask" / "ask.json").read_text(encoding="utf-8")), (hut / "ask" / "prompt.txt").read_text(encoding="utf-8")
    assert [spot["view"] for spot in record["views"]] == ["front", "right", "top"] and HUT["look"] in words and f"{record['cell']} x {record['cell']}" in words
    assert Image.open(hut / "ask" / "plan.png").size == tuple(record["size"])


def test_the_order_says_where_what_shines_and_what_was_wrong(hut, tmp_path):
    """Every view has its own words for its place; light is spoken of only where something shines; an outline is the tool's own."""
    record, words = json.loads((hut / "ask" / "ask.json").read_text(encoding="utf-8")), (hut / "ask" / "prompt.txt").read_text(encoding="utf-8")
    places = [spot["at"] for spot in record["views"]]
    assert len({SOLID.spot_words(place, places) for place in places}) == len(places) and all(SOLID.spot_words(place, places) in words for place in places)
    assert "shine by themselves and are painted bright: lamp." in words and "An earlier painting" not in words
    four = [[0, 0], [30, 0], [0, 40], [30, 40]]
    assert [SOLID.spot_words(place, four) for place in four[1:3]] == ["upper row, second of 2 from the left", "lower row, first of 2 from the left"]
    dark = tmp_path / "dark.json"
    dark.write_text(json.dumps({key: value for key, value in HUT.items() if key != "glow"}), encoding="utf-8")
    again = told(run_cli([SCRIPT, "ask", "--form", dark, "--style", "bold black outlines round every part", "--wrong", "the tiles ran along the ridge", "the door was missing",
                          "--output-dir", tmp_path / "again"]))
    words = (tmp_path / "again" / "prompt.txt").read_text(encoding="utf-8")
    assert "shine by themselves" not in words and "- the tiles ran along the ridge.\n- the door was missing." in words and "teeth and dots" in " ".join(again["warnings"])
    assert f"{(tmp_path / 'again').as_posix()}/prompt.txt" in again["next"] and "--output-dir" in again["next"]
    for words, asked in (("flat colours, no black outlines round the views: the game adds the outline itself", False), ("a crisp pixel hut with bold dark outlines", True),
                         ("no dithering, thick contours round every part", True), ("a dark hut; its outline is round", False), ("every plank outlined", True)):
        assert SOLID.asks_for_outlines(words) is asked, words


def test_the_painting_comes_back_onto_the_form(hut):
    said = json.loads((hut / "read.txt").read_text(encoding="utf-8"))
    facts = said["solids"]["hut"]
    assert said["warnings"] == [] and min(facts["covers"].values()) > .93 and facts["taken"] < 60
    solid = SOLID.load_solid(hut / "solids" / "hut.npz")
    plan = SOLID.Form(hut / "hut.json")

    def tone(face, part):
        where = (solid.v == plan.names.index(part))
        colours = solid.palette[solid.skin[face][where & (np.pad(solid.v == 0, 1, constant_values=True)[tuple(slice(1 + d, 1 + d + n) for d, n in zip(SOLID.WAYS[face], solid.v.shape))])]]
        return np.median(colours, 0)
    assert np.abs(tone(4, "roof") - ROOF).max() < 14 and np.abs(tone(0, "door") - DOOR).max() < 14 and np.abs(tone(2, "wall") - WALL).max() < 16
    assert np.abs(tone(1, "wall") - WALL).max() < 16                                                      # the back was not painted: it has the front's colours
    front = SOLID.views_of(solid, 0., .62, *SOLID.frame_of(solid, .62))["flat"]
    boards = np.abs(front[..., :3].astype(int) - (112, 86, 58)).sum(-1) < 40
    assert boards.sum() > 20                                                                              # what the painter added is there


def test_a_painting_of_another_thing_is_told_or_refused(hut, tmp_path):
    painted(tmp_path / "narrow.png", hut / "ask", {"hut": hut / "hut.json"}, narrower=.7)
    said = told(run_cli([SCRIPT, "read", "--ask", hut / "ask", "--painting", tmp_path / "narrow.png", "--output-dir", tmp_path / "narrow"]))
    assert said["status"] == "warn" and "painted outline" in " ".join(said["warnings"])
    Image.new("RGB", (1024, 1024), (255, 0, 255)).save(tmp_path / "square.png")
    done = run_cli([SCRIPT, "read", "--ask", hut / "ask", "--painting", tmp_path / "square.png", "--output-dir", tmp_path / "square"])
    assert done.returncode == 1 and "another shape" in done.stderr


def test_thin_lines_survive_and_blots_do_not_grow():
    skin, ink = (250, 200, 160), (60, 20, 30)
    picture = np.empty((40, 48, 3), int)
    picture[:] = skin
    picture[17:19, 8:36] = ink                                                                            # half a square thick, seven squares long
    picture[29:31, 40:42] = ink                                                                           # a speck
    block = picture.reshape(10, 4, 12, 4, 3).transpose(0, 2, 1, 3, 4).reshape(10, 12, 16, 3)
    out = SOLID.with_thin_lines(block, "green")
    dark = np.abs(out.astype(int) - ink).sum(-1) < 30
    assert dark[4, 2:9].all() and dark.sum() == 7


def test_a_turning_thing_has_sides_normals_and_clips(hut, tmp_path):
    said = told(run_cli([SCRIPT, "turn", "--solid", hut / "solids" / "hut.npz", "--count", "8", "--output-dir", tmp_path / "turn"]))
    (wide, high), (ax, ay) = said["frameSize"], said["anchor"]
    frames = [np.array(Image.open(path)) for path in sorted((tmp_path / "turn" / "frames").glob("*.png"))]
    assert len(frames) == 8 and frames[0].shape == (high, wide, 4) and 0 < ax < wide and high * .6 < ay < high
    areas = [int((frame[..., 3] > 0).sum()) for frame in frames]
    assert max(areas) < 1.5 * min(areas) and not np.array_equal(frames[0], frames[2])
    clips = told(run_cli([script_path(SKILL, "build_animation_clips"), "--manifest", tmp_path / "turn" / "clips.json", "--output-dir", tmp_path / "clips"]))
    assert clips["clips"] and (tmp_path / "turn" / "normal.png").is_file()


def test_slices_stacked_again_are_the_thing(hut, tmp_path):
    said = told(run_cli([SCRIPT, "slices", "--solid", hut / "solids" / "hut.npz", "--output-dir", tmp_path / "slices"]))
    (wide, deep), count = said["slice"], said["count"]
    layers = np.array(Image.open(tmp_path / "slices" / "slices.png")).reshape(count, deep, wide, 4)
    v = SOLID.load_solid(hut / "solids" / "hut.npz").v
    assert count == v.shape[0] and ((layers[:, ::-1, :, 3] > 0) == (v > 0)).all()


def test_it_breaks_into_pieces_that_were_all_of_it(hut, tmp_path):
    said = told(run_cli([SCRIPT, "break", "--solid", hut / "solids" / "hut.npz", "--count", "4", "--output-dir", tmp_path / "break"]))
    solid = SOLID.load_solid(hut / "solids" / "hut.npz")
    record = json.loads((tmp_path / "break" / "pieces.json").read_text(encoding="utf-8"))
    assert 4 <= said["pieces"] == len(record["pieces"]) == solid.chunk.max() and ((solid.chunk > 0) == (solid.v > 0)).all()
    for piece in record["pieces"]:
        sheet = Image.open(tmp_path / "break" / piece["file"])
        assert sheet.size == (piece["frameSize"][0] * 4, piece["frameSize"][1]) and np.array(sheet)[..., 3].any()


@pytest.fixture(scope="module")
def page(hut, tmp_path_factory):
    def make(folder):
        said = told(run_cli([SCRIPT, "page", "--solid", hut / "solids" / "hut.npz", "--count", "16", "--title", "A <hut>", "--output-dir", folder / "page"]))
        assert said["warnings"] == []
    return made_once(tmp_path_factory, "solid-page", make) / "page" / "index.html"


def test_the_page_is_one_file(page):
    text = page.read_text(encoding="utf-8")
    assert not [word for word in ("{{", "/*THINGS*/[]", "http://", "https://") if word in text] and "<title>A &lt;hut&gt;</title>" in text


@pytest.mark.skipif(not os.environ.get("FORGE_BROWSER"), reason="FORGE_BROWSER names no Chrome or Edge")
def test_the_page_turns_and_breaks(page, tmp_path):
    done = subprocess.run([require_node(), str(SKILLS_DIR.parent / "tests" / "js" / "page-look.cjs"), os.environ["FORGE_BROWSER"], str(page), str(tmp_path / "shot.png"),
                           "[...document.querySelectorAll('button')].find(b => b.textContent === 'Break').click()"], capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert done.returncode == 0, done.stderr
    seen = json.loads(done.stdout)
    assert seen["errors"] == [] and seen["ready"] == "yes" and seen["wider"] <= 0


def test_the_command_line():
    assert_cli_help(SKILL, "solid_forms")

"""The words of a painting: what the tool writes itself is about camera, cells and grounds; how a world is drawn and what it shows has to
come from whoever makes the game, in the tool and in the guides."""
from __future__ import annotations

import json
import re

import numpy as np
import pytest
from PIL import Image

from forge_testutils import SKILLS_DIR, assert_cli_help, load_script, run_cli, script_path

SKILL = "generate2dmap"
WORDS, SIDE, TOP = (load_script(SKILL, name) for name in ("scene_words", "side_view", "top_down"))
SCRIPT = script_path(SKILL, "scene_words")
GUIDES = SKILLS_DIR / SKILL / "references"
MANNERS = {"cut": "paper cut with scissors, flat areas without outlines, four greys and one red", "glass": "leaded glass, thick dark seams between plain fields of strong colour",
           "chalk": "chalk on a slate, rough light strokes, nearly no filled areas, two colours"}
WORLD = ("night", "sunset", "dusk", "rain", "snow", "lantern", "cosy", "warm", "cold", "village", "forest", "town", "harbour", "castle", "library", "classic", "retro", "fantasy", "refined",
         "tea house", "arch", "roof", "tree", "window", "clean clusters", "dark outline", "light edge")


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value), encoding="utf-8")
    return path


def plan(folder, **more):
    (folder / "look").mkdir(parents=True, exist_ok=True)
    Image.new("RGB", (30, 20), "#334455").save(folder / "look" / "chalk.png")
    return write(folder / "paintings.json", {"manner": {"words": MANNERS["chalk"], "picture": "look/chalk.png"}, "paintings": {
        "gate": {"kind": "front", "shows": "a gate of ship's planks between two iron posts", "shines": "the bulb over the gate"},
        "crates": {"kind": "things", "shows": "three crates of different age and a coil of rope", "rows": 2, "like": ["gate"]}, **more}})


def test_the_tool_brings_no_look_of_its_own():
    own = " ".join([WORDS.PLACE, WORDS.SCALE, WORDS.PIXELS, WORDS.WITHOUT, WORDS.CHOSEN, WORDS.MIXED, WORDS.FRONT, WORDS.EVEN, WORDS.GRID, WORDS.FIRST, WORDS.LIKE, *WORDS.VIEWS.values(), *(kind[4] for kind in WORDS.KINDS.values()), SIDE.DEPTH_WORDS, SIDE.LIGHT_WORDS,
                    SIDE.SHINES, *SIDE.DEPTHS.values(), *(value for name, value in vars(TOP).items() if name.endswith("_WORDS") and isinstance(value, str))]).lower()
    for word in WORLD:
        assert not re.search(rf"\b{word}s?\b", own), word


def test_words_of_a_look_are_asked_for_and_never_filled_in(tmp_path):
    for entry, said in (({"kind": "front", "shows": "a house"}, "say it in your own words, for this world"), ({"kind": "front", "shows": "an old house with ... and some more words"}, "in your own words"),
                        ({"kind": "front"}, "needs shows"), ({"kind": "cottage", "shows": "a cottage with a crooked chimney"}, "kind is one of front, wall"),
                        ({"kind": "front", "shows": "a cottage with a crooked chimney", "key": "pink"}, "key is one of"), ({"kind": "front", "shows": "a cottage with a crooked chimney", "cells": 1400}, "3 to 8 are read well"),
                        ({"kind": "front", "shows": "a cottage with a crooked chimney", "like": ["barn"]}, "no file barn")):
        done = run_cli([SCRIPT, "ask", "--plan", plan(tmp_path, wrong=entry), "--output-dir", tmp_path / "x"])
        assert done.returncode == 1 and said in done.stderr and not (tmp_path / "x").exists(), done.stderr
    no_choice = json.loads(plan(tmp_path).read_text(encoding="utf-8"))
    no_choice["manner"]["picture"] = "look/other.png"
    done = run_cli([SCRIPT, "ask", "--plan", write(tmp_path / "paintings.json", no_choice), "--output-dir", tmp_path / "x"])
    assert done.returncode == 1 and "three or four manners" in done.stderr


def test_a_painting_gets_its_words_its_size_and_its_references(tmp_path):
    assert_cli_help(SKILL, "scene_words")
    done = run_cli([SCRIPT, "ask", "--plan", plan(tmp_path, reef={"kind": "far", "shows": "pink and orange corals, one row behind the other"}), "--output-dir", tmp_path / "ask-1"])
    told, todo = json.loads(done.stdout), json.loads((tmp_path / "ask-1" / "todo.json").read_text(encoding="utf-8"))
    assert done.returncode == 0 and told["todo"] == ["gate", "reef"] and told["later"] == ["crates"]                      # crates must match a gate that is not there yet
    assert told["status"] == "warn" and "reef: its words name pink, which the magenta ground would eat" in done.stderr
    gate = (tmp_path / "ask-1" / "gate.txt").read_text(encoding="utf-8")
    assert "Create exactly ONE image of 1536 x 1024 pixels." in gate and "640 of them wide and 427 high (about 2.4 image pixels each)" in gate
    assert "a gate of ship's planks" in gate and MANNERS["chalk"] in gate and "pure magenta (255, 0, 255)" in gate and "Only this is light itself and is painted bright, in flat colours: the bulb over the gate." in gate
    assert todo["todo"][0]["references"] == [(tmp_path / "look/chalk.png").as_posix()] and todo["todo"][0]["outDir"].endswith("gen/gate")
    (tmp_path / "gen" / "gate").mkdir(parents=True)
    Image.new("RGB", (30, 20)).save(tmp_path / "gen" / "gate" / "generated.png")
    done = run_cli([SCRIPT, "ask", "--plan", plan(tmp_path, reef={"kind": "far", "shows": "pink and orange corals, one row behind the other", "key": "green"}), "--output-dir", tmp_path / "ask-2"])
    told = json.loads(done.stdout)
    assert told["status"] == "ok" and told["todo"] == ["crates", "reef"] and told["there"] == ["gate"]
    crates = (tmp_path / "ask-2" / "crates.txt").read_text(encoding="utf-8")
    assert "They stand in 2 straight rows" in crates and "The first attached picture" in crates and "The other attached picture shows finished parts" in crates
    assert "pure green (0, 255, 0)" in (tmp_path / "ask-2" / "reef.txt").read_text(encoding="utf-8")


def test_lots_are_drawn_from_ideas_of_ones_own(tmp_path):
    ideas = [f"place number {number}, with a reason of its own" for number in range(12)]
    for wrong, said in ((ideas[:8], "write at least 9"), ([*ideas, ideas[3]], "the same words"), ({"a": ideas[0]}, "is a list of ideas"), ({}, "is a list of ideas"), ({"a": ideas, "b": ideas[:8]}, "b: 8 ideas are too few"), ([*ideas, "a mill"], "idea 13: say it in your own words")):
        done = run_cli([SCRIPT, "draw", "--ideas", write(tmp_path / "ideas.json", wrong), "--output", tmp_path / "x.json"])
        assert done.returncode == 1 and said in done.stderr and not (tmp_path / "x.json").exists(), done.stderr
    seen = set()
    for number in range(4):
        done = run_cli([SCRIPT, "draw", "--ideas", write(tmp_path / "ideas.json", ideas), "--output", tmp_path / f"drawn-{number}.json"])
        told, kept = json.loads(done.stdout), json.loads((tmp_path / f"drawn-{number}.json").read_text(encoding="utf-8"))
        assert done.returncode == 0 and told["drawn"] == kept["drawn"] and len(set(kept["drawn"])) == 3 and len(kept["ideas"]) == 12
        assert [kept["ideas"][lot - 1] for lot in kept["numbers"]] == kept["drawn"]
        seen.add(tuple(kept["numbers"]))
    assert len(seen) > 1                                                                                                       # four times the same three of twelve: one in two thousand million
    again = run_cli([SCRIPT, "draw", "--ideas", tmp_path / "ideas.json", "--output", tmp_path / "drawn-0.json"])
    assert again.returncode == 1 and "what was drawn is drawn" in again.stderr
    assert json.loads(run_cli([SCRIPT, "draw", "--ideas", tmp_path / "ideas.json", "--count", "4", "--output", tmp_path / "four.json"]).stdout)["drawn"][3]


def test_a_manner_that_shades_with_a_check_may_do_so():
    plain, check = (WORDS.words_of("front", "a mill of black timber", manner, size="1536x1024", cells=640)
                    for manner in ("Three flat tones for every material, and no line.", "Between two tones lies a chequer of both, two squares by two."))
    assert "no noise, no dithering, no smooth gradients" in plain
    assert "no noise, no smooth gradients" in check and "dithering" not in check


def test_words_that_name_what_must_not_be_there_are_told(tmp_path):
    look = {"view": "above", "place": "a yard of planks with a lantern over the only door", "manners": {**MANNERS, "all": "pink dots on leaf green, with an indigo seam round everything"},
            "without": "lanterns, stone walls, boxes, a rope on the hero, or any birds"}
    result = run_cli([SCRIPT, "manners", "--plan", write(tmp_path / "look.json", look), "--output-dir", tmp_path / "look"])
    assert result.returncode == 0, result.stderr
    said = json.loads(result.stdout)
    assert said["status"] == "warn" and "place names lanterns, which" in result.stderr and "stone walls" not in result.stderr
    assert "manner 'all' names colours that every ground colour would eat" in result.stderr
    assert said["grounds"]["all"] == [] and said["grounds"]["chalk"] == ["magenta", "blue", "green"]
    assert WORDS.forbidden("two boxes and the glasses", "boxes, glass, birds") == ["boxes", "glass"]


def test_a_lot_has_one_entry_of_every_list(tmp_path):
    lists = {"reason": [f"place number {number}, with a reason of its own" for number in range(12)], "matter": [f"material number {number} and its neighbour" for number in range(9)]}
    done = run_cli([SCRIPT, "draw", "--ideas", write(tmp_path / "lists.json", lists), "--output", tmp_path / "rows.json"])
    assert done.returncode == 0, done.stderr
    rows = json.loads((tmp_path / "rows.json").read_text(encoding="utf-8"))
    assert json.loads(done.stdout)["drawn"] == rows["drawn"] and [set(row) for row in rows["drawn"]] == [set(lists)] * 3
    for name in lists:
        assert [rows["ideas"][name][lot - 1] for lot in rows["numbers"][name]] == [row[name] for row in rows["drawn"]] and len(set(rows["numbers"][name])) == 3


def test_a_manner_is_ordered_on_whole_pixels_and_with_a_small_hero(tmp_path):
    look = {"view": "above", "place": "a rope works on a pier, the rope maker walks backwards along the rope", "manners": MANNERS, "without": "lamps, barrels, flags"}
    done = run_cli([SCRIPT, "manners", "--plan", write(tmp_path / "look.json", look), "--output-dir", tmp_path / "look"])
    told, todo = json.loads(done.stdout), json.loads((tmp_path / "look" / "todo.json").read_text(encoding="utf-8"))["todo"]
    assert done.returncode == 0 and (told["cells"], told["hero"], told["heroPx"]) == (384, 51, 204), done.stderr
    text = (tmp_path / "look" / "cut.txt").read_text(encoding="utf-8")
    assert "384 of them wide and 256 high (4 image pixels each)" in text and "36 of its 256 rows of pixels" in text and "so 7 heroes one on top of the other" in text      # less than wanted: painters enlarge
    assert text.index("Manner of drawing") < text.index("the picture is pixel art") and "with its light and its hero" in text                                                     # the grid has the last word
    assert "No horizon and no sky" in text and "Nowhere in the picture: lamps, barrels, flags." in text
    assert [(entry["outDir"], entry["references"]) for entry in todo] == [((tmp_path / "look" / name).as_posix(), []) for name in MANNERS]
    side = {**look, "view": "side", "cells": 768, "hero": 90}
    done = run_cli([SCRIPT, "manners", "--plan", write(tmp_path / "side.json", side), "--output-dir", tmp_path / "side"])
    text = (tmp_path / "side" / "cut.txt").read_text(encoding="utf-8")
    assert "768 of them wide and 512 high (2 image pixels each)" in text and "64 of its 512 rows of pixels" in text and "horizon" not in text
    for wrong, said in (({"cells": 100}, "15.4 px each"), ({"hero": 200}, "between 12 and half the picture"), ({"without": " "}, "or leave it out"), ({"manners": {**MANNERS, "a b": "drawn with a burnt stick on a white wall"}}, "a name has only letters")):
        done = run_cli([SCRIPT, "manners", "--plan", write(tmp_path / "wrong.json", {**look, **wrong}), "--output-dir", tmp_path / "x"])
        assert done.returncode == 1 and said in done.stderr, done.stderr


def test_a_mix_or_a_correction_is_painted_once_more(tmp_path):
    for name in ("cut", "chalk"):
        (tmp_path / "look" / name).mkdir(parents=True)
        Image.new("RGB", (30, 20)).save(tmp_path / "look" / name / "generated.png")
    mix = {"view": "side", "place": "a rope works on a pier, the rope maker walks backwards along the rope", "manners": {"cut2": "paper cut with scissors as before, but the ground is dark"}, "like": "look/cut/generated.png"}
    done = run_cli([SCRIPT, "manners", "--plan", write(tmp_path / "again.json", mix), "--output-dir", tmp_path / "again"])
    assert done.returncode == 0, done.stderr
    entry = json.loads((tmp_path / "again" / "todo.json").read_text(encoding="utf-8"))["todo"][0]
    assert entry["references"] == [(tmp_path / "look/cut/generated.png").as_posix()] and WORDS.CHOSEN in (tmp_path / "again" / "cut2.txt").read_text(encoding="utf-8")
    both = {**mix, "like": ["look/cut/generated.png", "look/chalk/generated.png"]}
    assert run_cli([SCRIPT, "manners", "--plan", write(tmp_path / "again.json", both), "--output-dir", tmp_path / "both"]).returncode == 0
    assert "The 2 attached pictures show this place in manners that were liked" in (tmp_path / "both" / "cut2.txt").read_text(encoding="utf-8")
    done = run_cli([SCRIPT, "manners", "--plan", write(tmp_path / "again.json", {**mix, "like": "look/no.png"}), "--output-dir", tmp_path / "x"])
    assert done.returncode == 1 and "like: no picture" in done.stderr


def test_what_must_not_be_there_goes_into_every_painting(tmp_path):
    paintings = json.loads(plan(tmp_path).read_text(encoding="utf-8"))
    paintings["manner"]["without"] = "lamps and barrels"
    done = run_cli([SCRIPT, "ask", "--plan", write(tmp_path / "paintings.json", paintings), "--output-dir", tmp_path / "ask"])
    assert done.returncode == 0 and "Nowhere in the picture: lamps and barrels." in (tmp_path / "ask" / "gate.txt").read_text(encoding="utf-8"), done.stderr


def test_a_ground_that_eats_the_colours_of_the_manner_is_told(tmp_path):
    paintings = json.loads(plan(tmp_path).read_text(encoding="utf-8"))
    paintings["manner"]["words"] = "a thin plum and rose contour round flat areas, no shade, few colours"
    done = run_cli([SCRIPT, "ask", "--plan", write(tmp_path / "paintings.json", paintings), "--output-dir", tmp_path / "ask"])
    told = json.loads(done.stdout)["warnings"]
    assert done.returncode == 0 and len([text for text in told if text.startswith("the manner names rose, which the magenta ground would eat")]) == 1, told


def test_manners_are_several_and_laid_side_by_side(tmp_path):
    look = {"view": "side", "place": "a rope works on a pier, the rope maker walks backwards along the rope", "manners": MANNERS}
    for change, said in (({"manners": {"cut": MANNERS["cut"]}}, "three to six of them"), ({"view": "front"}, "view is one of side, stage, above"), ({"manners": {**MANNERS, "cut": MANNERS["glass"]}}, "the same words")):
        done = run_cli([SCRIPT, "manners", "--plan", write(tmp_path / "look.json", {**look, **change}), "--output-dir", tmp_path / "x"])
        assert done.returncode == 1 and said in done.stderr
    done = run_cli([SCRIPT, "manners", "--plan", write(tmp_path / "look.json", look), "--output-dir", tmp_path / "look"])
    assert done.returncode == 0 and json.loads(done.stdout)["todo"] == list(MANNERS)
    words = {name: (tmp_path / "look" / f"{name}.txt").read_text(encoding="utf-8") for name in MANNERS}
    assert all(MANNERS[name] in text and look["place"] in text for name, text in words.items()) and len({text.replace(MANNERS[name], "") for name, text in words.items()}) == 1      # the same place, only the manner differs
    pictures = []
    for name, colour in zip(MANNERS, ("#ff0000", "#00ff00", "#0000ff")):
        Image.new("RGB", (100, 50), colour).save(tmp_path / f"{name}.png")
        pictures += ["--picture", f"{name}={tmp_path / name}.png"]
    done = run_cli([SCRIPT, "lay", *pictures, "--output", tmp_path / "side.png", "--wide", "200"])
    assert done.returncode == 0, done.stderr
    with Image.open(tmp_path / "side.png") as opened:
        page = np.asarray(opened.convert("RGB")).astype(int)
    assert [(page == colour).all(-1).sum() for colour in ((255, 0, 0), (0, 255, 0), (0, 0, 255))] == [200 * 100] * 3
    assert run_cli([SCRIPT, "lay", *pictures, "--output", tmp_path / "side.png"]).returncode == 1                          # never written over
    assert json.loads(run_cli([SCRIPT, "lay", *pictures, "--output", tmp_path / "own.png"]).stdout)["size"][0] == 3 * 100 + 4 * 8          # its own size, unless another is asked for
    assert run_cli([SCRIPT, "lay", *pictures, "--output", tmp_path / "bar.png", "--wide", "200", "--hero", "20"]).returncode == 0
    with Image.open(tmp_path / "bar.png") as opened:
        bars = np.asarray(opened.convert("RGB")).astype(int)
    light = (bars == 236).all(-1)[:8 + 100]                                                                                     # beside the pictures, above the names
    assert (light.any(1).sum(), len(np.unique(np.nonzero(light)[1]))) == (40, 3 * 4) and [(bars == colour).all(-1).sum() for colour in ((255, 0, 0), (0, 255, 0), (0, 0, 255))] == [200 * 100] * 3


def test_the_guides_give_decisions_and_no_passages_to_copy():
    """A guide of a scene names what somebody has to decide. A ready sentence for a painter, or a ready colour, ends up in everybody's game."""
    for name in ("own-look.md", "top-down.md", "side-view.md", "hd2d-battle.md", "hd2d-stage.md"):
        text = (GUIDES / name).read_text(encoding="utf-8")
        assert not re.findall(r"#[0-9a-fA-F]{6}\b", text), name                                                                 # "#rrggbb" is what it looks like
        quoted = [line for line in text.splitlines() if line.startswith("> ")]
        assert not quoted, (name, quoted)
        assert not re.search(r"Drawn as refined|clear clusters|light edge, a middle tone", text), name
    for name in ("top-down.md", "side-view.md", "hd2d-battle.md"):
        assert "own-look.md" in (GUIDES / name).read_text(encoding="utf-8"), name

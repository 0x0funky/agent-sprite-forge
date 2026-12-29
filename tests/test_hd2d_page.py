"""The playable page of an HD-2D fight: its light and drawings packed, its sounds, the page put together, the example fight played
by rules (Node), with FORGE_BROWSER naming a Chrome or Edge executable the page itself, played and filmed, and with
FORGE_TEST_BLENDER=1 as well a page from a stage script, beside a picture of the same stage."""
from __future__ import annotations

import ast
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

import hd2d_sample
from forge_testutils import REPO_ROOT, SKILLS_DIR, assert_cli_help, load_script, numbers_in_alpha, require_ffmpeg, require_node, run_cli, script_path

SKILL = "generate2dmap"
PAGE, STAGE, BOARDS = (load_script(SKILL, name) for name in ("hd2d_page", "hd2d_stage", "hd2d_boards"))
SCRIPT = script_path(SKILL, "hd2d_page")
ASSETS = SKILLS_DIR / SKILL / "assets" / "hd2d-page"
EXAMPLE = ASSETS / "example-fight.js"


@pytest.fixture(scope="module")
def data(tmp_path_factory):
    """The folders of a page: layers, figures, words, sounds."""
    pytest.importorskip("scipy")
    root = tmp_path_factory.mktemp("hd2d")
    stage = hd2d_sample.raw_stage(root / "raw")
    (root / "layers").mkdir()
    page = PAGE.pack(root / "raw", stage, {"exposure": 1.1}, root / "layers")
    (root / "layers" / "stage.json").write_text(json.dumps({"script": {"path": "C:/Users/somebody/stage.py"}, "stage": page}), encoding="utf-8")
    (root / "figures").mkdir()
    art = PAGE.pack_cast(hd2d_sample.pictures(root), hd2d_sample.CAST, root / "figures")
    (root / "figures" / "art.json").write_text(json.dumps(art), encoding="utf-8")
    return root


@pytest.fixture(scope="module")
def words(tmp_path_factory):
    folder = tmp_path_factory.mktemp("words")
    try:
        BOARDS.make(ASSETS / "example-words.json", folder)
    except ValueError as problem:
        if "no font" in str(problem):
            pytest.skip(str(problem))
        raise
    return folder


# ------------------------------------------------------------------ light and drawings
def test_light_survives_eight_bits():
    light = np.array([0, .001, .01, .1, .5, 1, 3, 8, 14.0])
    back = PAGE.decode(np.round(PAGE.encode(light) * 255) / 255)
    assert np.all(np.abs(back - light) <= .0006 + .11 * light)
    assert PAGE.encode(np.array([1e9]))[0] <= 1


def test_shelves_keep_boxes_apart():
    sizes = [(int(w), int(h)) for w, h in np.random.default_rng(2).integers(1, 90, (60, 2))]
    places, (wide, high) = PAGE.shelves(sizes, 256)
    page = np.zeros((high, wide), int)
    for (x, y), (w, h) in zip(places, sizes):
        assert x >= 1 and y >= 1 and x + w < wide and y + h < high
        page[y - 1:y + h + 1, x - 1:x + w + 1] += 1
    assert page.max() == 1
    assert PAGE.shelves([(5000, 4)])[1][0] >= 5004


def test_depth_reads_back(tmp_path):
    way = hd2d_sample.rays((64, 36))
    away = np.where(way[..., 2] < -.05, -5.9 / np.minimum(way[..., 2], -.05), 0)
    place = np.where(away[..., None] > 0, np.array(hd2d_sample.EYE) + way * away[..., None], 0)
    facts = PAGE.pack_depth(place, {"eye": hd2d_sample.EYE, "pitch": 11}, tmp_path / "depth.z")
    raw = np.frombuffer(zlib.decompress((tmp_path / "depth.z").read_bytes()), np.uint8).astype(np.int64)
    both = raw[:64 * 36] << 8 | raw[64 * 36:]
    steps = np.cumsum(np.cumsum(both.reshape(36, 64), 1) & 0xffff, 0) & 0xffff                    # as depthPicture in picture.js
    depth = 1 / (steps / 65535 * (facts["near"] - facts["far"]) + facts["far"])
    assert facts["size"] == [64, 36]
    assert np.allclose(depth[away > 0], away[away > 0], rtol=.01)                                 # a ray's length forward is 1
    assert np.allclose(depth[away == 0], max(100, away.max()), rtol=.01)                          # where nothing is: far away


def test_light_for_the_figures_is_found_again(data):
    stage = json.loads((data / "layers" / "stage.json").read_text(encoding="utf-8"))["stage"]
    light = stage["light"]
    assert light["lamps"] == ["others", "key", "sky"] and light["lanes"] == [-1.6, 1.6, 3] and light["miss"] < .05
    values = np.frombuffer((data / "layers" / "light.bin").read_bytes(), "<f2").reshape(3, 3, 3, light["rows"], light["columns"], 4)
    ambient, strength, behind = values[1, 0, 1, 5, 9], values[1, 1, 1, 5, 9], values[1, 2, 1, 5, 9]
    side = np.array([ambient[3], strength[3], behind[3]])
    assert np.allclose(side, np.array([.5, .3, .81]) / np.linalg.norm([.5, .3, .81]), atol=.08)
    assert np.allclose(strength[:3], [.9, .7, .5], rtol=.1) and np.allclose(behind[:3], [.36, .28, .2], rtol=.05)


def test_things_are_cut_out_with_their_light(data):
    stage = json.loads((data / "layers" / "stage.json").read_text(encoding="utf-8"))["stage"]
    thing = stage["things"][0]
    left, top, right, bottom = thing["box"]
    x, y = thing["at"]
    ending = "." + PAGE.picture_format()

    def sheet(name):
        with Image.open(data / "layers" / (name + ending)) as opened:
            return np.asarray(opened.convert("RGB"), np.float32)[y:y + bottom - top, x:x + right - left] / 255
    middle = (slice((bottom - top) // 3, 2 * (bottom - top) // 3), slice((right - left) // 3, 2 * (right - left) // 3))
    assert sheet("things_cover")[middle].min() > .95 and sheet("things_cover")[0].max() < .1
    assert np.allclose(PAGE.decode(sheet("things_light")[middle]).mean((0, 1)), np.array([.5, .42, .3]) * 1.1, rtol=.08)
    assert np.allclose(sheet("things_slope")[middle].mean((0, 1)), [.5, 0, .5], atol=.03)
    assert "rect" not in thing and stage["look"]["exposure"] == 1.1 and stage["look"]["corners"] == STAGE.LOOK_DEFAULT["corners"]
    assert stage["parts"] == ["key", "sky"] and stage["mirror"] == 0


def test_every_drawing_lies_on_a_sheet(data):
    art = json.loads((data / "figures" / "art.json").read_text(encoding="utf-8"))
    assert numbers_in_alpha(data / "figures") == []
    assert [own["name"] for own in art["sets"]] == ["hero", "guard", "spark", "dust"]
    assert "power" in art["sets"][2] and art["sets"][1]["light"]["glow_power"] == 3.0
    records = json.loads((data / "pictures" / "pictures.json").read_text(encoding="utf-8"))["pictures"]
    assert set(art["at"]) == set(records)
    with Image.open(data / "figures" / "figures.webp") as opened:
        sheet = np.asarray(opened.convert("RGBA"))
    page, x, y, wide, high, foot, ground, index = art["at"]["guard_raise"]
    with Image.open(data / "pictures" / "guard_raise.png") as opened:
        drawing = np.asarray(opened.convert("RGBA"))
    there = sheet[y:y + high, x:x + wide]
    assert page == 0 and index == 1 and [wide, high] == records["guard_raise"]["size"] and foot == records["guard_raise"]["foot"]
    solid = drawing[..., 3] > 0
    assert np.array_equal(there[..., 3], drawing[..., 3]) and np.abs(there[solid][:, :3].astype(int) - drawing[solid][:, :3]).max() <= 2
    assert art["at"]["spark_0"][0] == 1


def test_a_missing_set_is_named(data):
    with pytest.raises(ValueError, match="'dragon'.*guard, hero"):
        PAGE.pack_cast(data / "pictures", {"dragon": {"cells": 24}}, data)


# ------------------------------------------------------------------ sounds
def test_sounds_become_one_file(tmp_path):
    require_ffmpeg()
    folder = hd2d_sample.sounds(tmp_path / "in")
    (folder / "sounds.json").write_text(json.dumps({"loud": {"hit": .5}, "duck": {"hit": [.5, .3]}, "vary": {"hit": .05}, "instead": {"music.ready": "music.fight"}}), encoding="utf-8")
    result = run_cli([SCRIPT, "sounds", "--sounds", folder, "--output-dir", tmp_path / "pack"], timeout=60)
    assert result.returncode == 0, result.stderr
    record = json.loads((tmp_path / "pack" / "sounds.json").read_text(encoding="utf-8"))
    assert record["plan"] == {"loops": ["fight"], "duck": {"hit": [.5, .3]}, "vary": {"hit": .05}, "instead": {"ready": "fight"}} and len(record["at"]) == 5
    done = subprocess.run(["ffmpeg", "-v", "error", "-i", str(tmp_path / "pack" / "sound.mp3"), "-ac", "1", "-ar", "48000", "-f", "f32le", "-"], capture_output=True, check=True)
    heard = np.frombuffer(done.stdout, "<f4")
    lead = int(np.argmax(np.abs(heard) > .3)) / 48000 - record["click"]                          # what sound.js does with the click
    assert -.01 < lead < .08
    for number, name in enumerate(("hit", "swing", "dash", "music.fight", "air.wind")):
        start, long, loud = record["at"][name]
        part = heard[round((start + lead + .02) * 48000):round((start + lead + long - .02) * 48000)]
        pitch = np.fft.rfftfreq(len(part), 1 / 48000)[np.abs(np.fft.rfft(part)).argmax()]
        assert abs(pitch - 220 * (number + 1)) < 12, name
    assert record["at"]["hit"][2] == pytest.approx(.2 * 32000 / 32768 / .92 * .5, rel=.05)


@pytest.mark.parametrize("plan, words", [({"loops": ["music.none"]}, "music.none"), ({"instead": {"ready": "none"}}, "music.none"), ({"echo": 1}, "echo")])
def test_wrong_sound_plans_are_refused(tmp_path, plan, words):
    folder = hd2d_sample.sounds(tmp_path / "in", ("hit",))
    (folder / "sounds.json").write_text(json.dumps(plan), encoding="utf-8")
    result = run_cli([SCRIPT, "sounds", "--sounds", folder, "--output-dir", tmp_path / "pack"], timeout=60)
    assert result.returncode == 1 and words in result.stderr and not (tmp_path / "pack").exists()


# ------------------------------------------------------------------ the page
def built(data, words, target: Path, fight: Path = EXAMPLE, more=()) -> subprocess.CompletedProcess:
    return run_cli([SCRIPT, "build", "--data", data / "layers", "--data", data / "figures", "--data", words, *more, "--fight", fight, "--title", "Guard <1>", "--output", target], timeout=60)


def test_page_holds_everything_and_no_paths(data, words, tmp_path):
    result = built(data, words, tmp_path / "game.html")
    assert result.returncode == 0, result.stderr
    page = (tmp_path / "game.html").read_text(encoding="utf-8")
    assert "<title>Guard &lt;1&gt;</title>" in page and "{{" not in page.split("<script>")[0]
    assert set(PAGE.page_data(page, "stage.json")) == {"stage"} and "somebody" not in page
    assert "http://" not in page.replace("http://www.w3.org", "") and "https://" not in page
    assert page.index("const Rules") < page.index("A small whole fight") < page.index("const Main")
    driven = PAGE.with_pilot(page).decode()
    assert 'data-driven="1"' in driven and "data-driven" not in page.split("<script>")[0]
    again = built(data, words, tmp_path / "game.html")
    assert again.returncode != 0 and "--overwrite" in again.stderr


def test_page_says_what_is_missing(data, words, tmp_path):
    result = run_cli([SCRIPT, "build", "--data", data / "layers", "--data", words, "--fight", EXAMPLE, "--output", tmp_path / "game.html"], timeout=60)
    assert result.returncode == 1 and "figures.webp (figures)" in result.stderr and not (tmp_path / "game.html").exists()
    result = built(data, words, tmp_path / "game.html", more=("--data", data / "layers"))
    assert result.returncode == 1 and "is in two" in result.stderr
    bad = tmp_path / "fight.js"
    bad.write_text("/* </script> */", encoding="utf-8")
    result = built(data, words, tmp_path / "game.html", bad)
    assert result.returncode == 1 and "</script" in result.stderr


def test_help_and_wrong_calls(tmp_path):
    assert_cli_help(SKILL, "hd2d_page")
    result = run_cli([SCRIPT, "layers", "--script", tmp_path / "none.py", "--pictures", tmp_path, "--output-dir", tmp_path / "out"], timeout=60)
    assert result.returncode == 1 and "no stage script" in result.stderr


def test_places_shows_a_grid_and_names_what_is_there(data, tmp_path):
    result = run_cli([SCRIPT, "places", "--pictures", data / "pictures", "--names", "guard_idle,hero_hold", "--output", tmp_path / "places.png"], timeout=60)
    assert result.returncode == 0 and Image.open(tmp_path / "places.png").width > 300
    result = run_cli([SCRIPT, "places", "--pictures", data / "pictures", "--names", "guard_nose", "--output", tmp_path / "no.png"], timeout=60)
    assert result.returncode == 1 and "guard_raise" in result.stderr


# ------------------------------------------------------------------ what a run of the page says
RUN = {"states": [[.5, "title"], [40, "choose"], [900, "win"]], "time": 1000.0, "stats": {}, "hp": 50, "missing": [], "pictures": [], "quiet": [], "past": {}, "errors": [], "sounded": True}


def test_a_browser_that_may_not_start_says_what_to_do():
    """As in the sandbox of a coding agent: the program ends before it ever asks for the page. (Python stands for the browser.)"""
    with PAGE.Running(b"<!doctype html>", {}, Path(sys.executable)) as running:
        with pytest.raises(ValueError, match="before it opened the page; .* outside the sandbox"):
            list(running.messages(30))


def test_judgement():
    assert PAGE.judged("good", RUN) == ([], [])
    problems, warnings = PAGE.judged("good", {**RUN, "states": RUN["states"][:2], "missing": ["no camera burst"], "pictures": ["guard_x"], "errors": ["no camera burst", "Error: x"],
                                              "quiet": ["hit"], "past": {"howl": [.07, 412.5]}})
    assert problems == ["good: no camera burst", "good: no drawing guard_x", "good: Error: x", "good: after 33 s the fight is neither won nor lost, it stands in 'choose'"]
    assert warnings[0] == "good: no sound hit" and "'howl' sees past the plates at T 412.5 (7.0%" in warnings[1]
    assert PAGE.judged("good", {**RUN, "quiet": ["hit"], "sounded": False}) == ([], [])                       # a page without any sound is no mistake


def test_players(tmp_path):
    assert PAGE.player_of("late") == ("late", PAGE.PLAYERS["late"])
    (tmp_path / "mine.json").write_text('{"skill": 2}', encoding="utf-8")
    assert PAGE.player_of(str(tmp_path / "mine.json")) == ("mine", {"skill": 2}) and PAGE.player_of('{"miss": 4}') == ("own", {"miss": 4})
    for wrong in ("fast", '{"speed": 2}', "[1]"):
        with pytest.raises(ValueError):
            PAGE.player_of(wrong)


# ------------------------------------------------------------------ the example fight, played by rules
def fought(data, tmp_path, job, fight: Path = EXAMPLE) -> dict:
    stage = json.loads((data / "layers" / "stage.json").read_text(encoding="utf-8"))["stage"]
    art = json.loads((data / "figures" / "art.json").read_text(encoding="utf-8"))
    told = tmp_path / "told.json"
    told.write_text(json.dumps({"stage": stage, "art": art, "job": {"what": "play", "size": [640, 360], "log": True, **job}}), encoding="utf-8")
    done = subprocess.run([require_node(), str(REPO_ROOT / "tests" / "js" / "hd2d-fight.cjs"), str(ASSETS), str(fight), str(told)], capture_output=True, text=True, encoding="utf-8", timeout=100, check=False)
    assert done.returncode == 0, done.stderr[-1500:]
    messages = [json.loads(line) for line in done.stdout.splitlines()]
    assert messages[-1]["kind"] == "done", messages[-1]
    return {**next(one for one in messages if one["kind"] == "played"), "shown": next(one["shown"] for one in messages if one["kind"] == "shown"), "errors": [one["text"] for one in messages if one["kind"] == "error"]}


@pytest.mark.node
def test_example_is_won_by_a_good_player(data, tmp_path):
    run = fought(data, tmp_path, {"player": PAGE.PLAYERS["good"]})
    states = [state for _, state in run["states"]]
    assert PAGE.judged("good", {**run, "sounded": False}) == ([], [])
    assert states[:3] == ["title", "intro", "choose"] and states[-1] == "win" and "ready" in states and "lose" not in states
    assert run["stats"]["hurt"] == 0 and run["stats"]["perfect"] > 6 and run["stats"]["dodge"] and run["hp"] == 100
    shown = {name.rsplit("_", 1)[0] if name[-1].isdigit() else name for name in run["shown"]}
    assert {"hero_run", "hero_cut", "hero_hold", "hero_jump", "guard_raise", "guard_strike", "guard_struck", "guard_bare", "guard_dead", "spark", "dust"} <= shown
    assert {"hit.big", "dash", "swing", "break", "last", "block.big"} <= set(run["sounds"])


@pytest.mark.node
def test_the_same_keys_give_the_same_fight(data, tmp_path):
    one, two = (fought(data, tmp_path, {"player": PAGE.PLAYERS["late"]}) for _ in range(2))
    assert one["log"] == two["log"] and one["states"] == two["states"] and one["states"][-1][1] == "win"
    assert one["stats"]["hurt"] > 0


@pytest.mark.node
def test_who_presses_nothing_loses_and_goes_on(data, tmp_path):
    run = fought(data, tmp_path, {"player": PAGE.PLAYERS["asleep"], "most": 20000})
    states = [state for _, state in run["states"]]
    assert "lose" in states and states[-1] == "win" and run["stats"]["perfect"] == 0


@pytest.mark.node
def test_a_fight_with_a_wrong_name_says_so(data, tmp_path):
    fight = tmp_path / "fight.js"
    fight.write_text(EXAMPLE.read_text(encoding="utf-8").replace("cam('close', 40)", "cam('closer', 40)").replace("['raise', 20]", "['rise', 20]"), encoding="utf-8")
    run = fought(data, tmp_path, {"player": PAGE.PLAYERS["good"]}, fight)
    problems, _ = PAGE.judged("good", {**run, "sounded": False})
    assert "good: no camera closer" in problems and "good: no drawing guard_rise" in problems


# ------------------------------------------------------------------ the page in a browser
live = pytest.mark.skipif(not os.environ.get("FORGE_BROWSER"), reason="set FORGE_BROWSER to a Chrome or Edge executable to play the page itself")


@live
def test_page_plays_and_is_filmed(data, words, tmp_path):
    require_ffmpeg()
    folder = hd2d_sample.sounds(tmp_path / "in", ("hit", "hit.big", "swing", "dash", "break", "music.fight", "air.wind"))
    assert run_cli([SCRIPT, "sounds", "--sounds", folder, "--output-dir", tmp_path / "pack"], timeout=60).returncode == 0
    assert built(data, words, tmp_path / "game.html", more=("--data", tmp_path / "pack")).returncode == 0
    result = run_cli([SCRIPT, "play", "--page", tmp_path / "game.html", "--output-dir", tmp_path / "play", "--player", "good", "--every", "90"], timeout=200)
    report = json.loads((tmp_path / "play" / "play.json").read_text(encoding="utf-8"))
    assert result.returncode == 0 and report["qa"]["problems"] == [], (result.stderr, report["qa"])
    assert report["players"]["good"]["result"] == "win" and "charge" in report["players"]["good"]["missingSounds"]
    with Image.open(tmp_path / "play" / "good.png") as opened:
        sheet = np.asarray(opened.convert("RGB"), np.float32)
    assert sheet.std() > 20 and (sheet.max(-1) > 250).mean() < .2                                 # there is a picture, and it is not burnt out
    result = run_cli([SCRIPT, "film", "--page", tmp_path / "game.html", "--output-dir", tmp_path / "film", "--span", "2-4", "--size", "640x360", "--browsers", "1"], timeout=200)
    assert result.returncode == 0, result.stderr
    seen = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height,nb_frames", "-of", "json", str(tmp_path / "film" / "film.mp4")], capture_output=True, text=True, check=True)
    streams = {one["codec_type"]: one for one in json.loads(seen.stdout)["streams"]}
    assert streams["video"]["width"] == 640 and int(streams["video"]["nb_frames"]) == 120 and "audio" in streams


STAGE_SCRIPT = '''"""A floor, a wall, a post with a flame, a cloth in the wind, two figures."""
CAMERA = {"pitch": 11, "view": 28, "eye": (0, -19.6, 5.9)}
VIEWS = {"main": {"blur": 0}}
LOOK = {"grain": 0}
GAME = {"lamps": {"flames": ["flame*"]}, "sway": {"cloth": "hang"}, "hide": ["film*"], "wider": 1.2,
        "cast": {"spark": {"cells": 20, "power": 3}, "dust": {"cells": 20, "power": 1.2}}}


def build(stage):
    stage.floor("ground", (-24, 24), (-10, 8), "slabs", stage.material("slabs", "slabs"))
    stage.wall("back", (-24, 7), (24, 7), (-.4, 12), "slabs", stage.material("wall", "slabs", tint=(.8, .7, 1)))
    lit = dict(own_light=.07, sides=(.35, .9, .9), back=.9)
    stage.stand("post", "post", (-6.5, 2.5, 0), stage.figure_material("post", "post", **lit), cells=16)
    stage.stand("cloth", "cloth", (6.4, 3.4, 1.5), stage.figure_material("cloth", "cloth", **lit), cells=16)
    stage.box("flame", (-6.7, 2.2, 2.6), (-6.3, 2.4, 3.0), "slabs", stage.glow("flame glow", "ffa040", 8))
    stage.point("flame lamp", (-6.5, 1.6, 3.0), 60, "ffa040")
    stage.point("film flash", (0, -2, 2), 4000, "ffffff")
    stage.sun("sun", (-6, -8, 10), (0, 0, 0), 3.0, "ffd0a0")
    stage.panel("sky", (0, -9, 15), (0, 3, 1), 800, "7f8aff", 16, 10)
    stage.surroundings("8090b0", .3)
    stage.boss = stage.figure("boss", "guard", (-3.8, .6, 0), cells=24, own_light=.12, glow_power=3)
    stage.hero = stage.figure("hero", "hero", (4.2, -.6, 0), cells=24, own_light=.15)


def moment(stage, view):
    if view != "page":                                       # a picture of the empty stage; the flash is the film's
        stage.light("film flash", 0)
'''


@live
@pytest.mark.skipif(os.environ.get("FORGE_TEST_BLENDER") != "1", reason="set FORGE_TEST_BLENDER=1 to run the real Blender")
def test_a_stage_script_becomes_a_page_that_looks_like_it(words, tmp_path):
    from test_hd2d_pictures import GREEN, slabs
    (tmp_path / "source").mkdir()
    slabs(128, 96, 4).save(tmp_path / "source" / "slabs.png")
    for name, colour in (("post", (150, 120, 80)), ("cloth", GREEN)):
        block = np.zeros((48, 24, 4), np.uint8)
        block[2:, 6:18] = (*colour, 255)
        Image.fromarray(block, "RGBA").save(tmp_path / "source" / f"{name}.png")
    folder = hd2d_sample.pictures(tmp_path, {"tiles": {"slabs": {"input": "slabs.png", "size": [128, 96]}}, "figures": {name: {"input": f"{name}.png"} for name in ("post", "cloth")}})
    (tmp_path / "yard.py").write_text(STAGE_SCRIPT, encoding="utf-8")
    both = ["--script", tmp_path / "yard.py", "--pictures", folder]
    result = run_cli([SCRIPT, "layers", *both, "--output-dir", tmp_path / "layers", "--size", "640x360", "--samples", "16", "--blenders", "2"], timeout=600)
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout)["lamps"] == ["key", "sky", "flames"] and json.loads(result.stdout)["things"] == 2
    stage = json.loads((tmp_path / "layers" / "stage.json").read_text(encoding="utf-8"))["stage"]
    assert [(thing["name"], thing["wind"]) for thing in stage["things"]] == [("cloth", "hang"), ("flame", "")]          # the post and its flame are one layer
    assert stage["key"]["name"] == "sun"
    result = run_cli([SCRIPT, "figures", *both, "--output-dir", tmp_path / "figures"], timeout=300)
    assert result.returncode == 0 and set(json.loads(result.stdout)["sets"]) == {"guard", "hero", "spark", "dust"}, result.stderr
    fight = tmp_path / "fight.js"                                                                  # the same view, nobody there, nothing in the air
    fight.write_text(EXAMPLE.read_text(encoding="utf-8").replace("start: [1, -16, 5, 11]", "start: [0, -19.6, 5.9, 11]").replace("count: 18", "count: 0")
                     .replace("return {\n    looks", "return {\n    start() { hero.fade.set(0); boss.fade.set(0); lampOf('core').set(0); },\n    looks"), encoding="utf-8")
    result = run_cli([SCRIPT, "build", "--data", tmp_path / "layers", "--data", tmp_path / "figures", "--data", words, "--fight", fight, "--output", tmp_path / "game.html"], timeout=60)
    assert result.returncode == 0, result.stderr
    result = run_cli([SCRIPT, "play", "--page", tmp_path / "game.html", "--output-dir", tmp_path / "play", "--at", "3", "--player", '{"title": 400}'], timeout=200)
    assert result.returncode == 0, result.stderr
    result = run_cli([script_path(SKILL, "hd2d_stage"), "render", *both, "--output-dir", tmp_path / "look", "--size", "640x360", "--samples", "32"], timeout=300)
    assert result.returncode == 0, result.stderr
    page, still = (np.asarray(Image.open(file).convert("RGB"), np.float32) for file in (tmp_path / "play" / "own-0003.0.png", tmp_path / "look" / "main.png"))
    blocks = [picture[20:340].reshape(16, 20, 16, 40, 3).mean((1, 3)) for picture in (page, still)]
    free = np.ones((16, 16), bool)
    free[2:9, 3:13] = free[14:] = False                                                            # the title and the hint stand there
    assert np.abs(blocks[0] - blocks[1])[free].mean() < 6 and np.abs(blocks[0] - blocks[1])[free].max() < 30


# ------------------------------------------------------------------ what the guide says
def test_the_guide_names_what_there_is():
    guide = (SKILLS_DIR / SKILL / "references" / "hd2d-game.md").read_text(encoding="utf-8")
    game = next(node.value for node in ast.parse(re.search(r"```python\n(.*?)```", guide, re.S).group(1)).body if isinstance(node, ast.Assign))
    baker = script_path(SKILL, "hd2d_bake").read_text(encoding="utf-8")
    known = ast.literal_eval(re.search(r"unknown = set\(plan\) - (\{.*?\})", baker).group(1))
    assert set(ast.literal_eval(game)) <= known
    for verb, options in re.findall(r'hd2d_page\.py" (\w+) (.*)', guide):
        told = run_cli([SCRIPT, verb, "--help"]).stdout
        assert all(option in told for option in re.findall(r"--[a-z-]+", options)), verb
    rules = (ASSETS / "rules.js").read_text(encoding="utf-8")
    kit = set(re.findall(r"\w+", rules.split("const kit = {")[1].split("}")[0]))
    assert set(re.findall(r"`kit\.(\w+)", guide)) <= kit
    page_sounds = set(re.findall(r"sound\('([a-z.]+)'", rules)) - {"mark."} | {"hit", "hit.big", "block", "block.big", "cut", "cut.big"}
    named = set(re.search(r"The page itself calls `([^`]+)`", guide).group(1).split())
    assert page_sounds == named
    assert set(re.findall(r"sound\('([a-z.]+)'", EXAMPLE.read_text(encoding="utf-8"))) - page_sounds == set(re.search(r"the example adds `([^`]+)`", guide).group(1).split())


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
        yield {"kind": "played", "speed": {"2": [20, 20]}}
        yield {"kind": "done", "graphics": None}


def test_a_run_without_its_graphics_card_names_none(monkeypatch):
    monkeypatch.setattr(PAGE, "Running", LostGraphics)
    run = PAGE.played(b"", {}, Path(sys.executable), 5)
    assert run["graphics"] == "" and run["errors"] == ["the graphics card reports fault 37442"]

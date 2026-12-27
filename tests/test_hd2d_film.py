"""Tests for hd2d_stage.py (render, film, grade). Blender is a stand-in here that paints plain pictures; two live tests run
the real program when FORGE_TEST_BLENDER=1, one of them with the example of references/hd2d-stage.md."""
from __future__ import annotations

import ast
import json
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from forge_testutils import SKILLS_DIR, assert_cli_help, load_script, require_ffmpeg, run_cli, script_path

SKILL = "generate2dmap"
STAGE = load_script(SKILL, "hd2d_stage")
SCRIPT = script_path(SKILL, "hd2d_stage")

STAGE_SCRIPT = '''"""A stage script; the stand-in never runs it."""
LOOK = {"exposure": 1.0, "grain": 0.0}
VIEWS = {"main": {}, "close": {}}
FILM = {"seconds": 1.0, "fps": 20}
def build(stage): pass
def film(stage, second): return {}
'''
STAND_IN = '''
import json, sys
import numpy as np
job = json.loads(open(sys.argv[1], encoding="utf-8").read())
faults = json.loads(open(sys.argv[2], encoding="utf-8").read())
def say(**values): print("STAGE " + json.dumps(values), flush=True)
print("Blender 9.9 stand-in")
if faults.get("crash"): print("Traceback (most recent call last):\\nNameError: name 'stge' is not defined"); sys.exit(1)
say(device="CPU", built=0.1, things=3, figures=1, quads=9, lights={})
def picture(index, once):
    light = np.full((job["height"], job["width"], 3), .30, np.float16)
    light[:, :, 2] += .004 * index
    left = 4 + 2 * index
    light[20:44, left:left + 24] = (.9, .5, .2)
    if index in faults.get("flash", []): light[20:44, left:left + 24] = 3
    if once and index in faults.get("black", []): light[10:50, 10:70] = 0
    return light
if job.get("frames") is not None:
    again = job["out"].replace("\\\\", "/").rstrip("/").endswith("/again")
    for index in job["frames"]:
        np.save(f"{job['out']}/{index:06d}.npy", picture(index, not again)); say(frame=index, rendered=0.1, look=None)
else:
    say(holes=faults.get("holes", []), checked=0.1)
    for name in (job["views"] or ["main", "close"]) if job["render"] else []:
        np.save(f"{job['out']}/{name}.npy", picture(0, False)); say(view=name, rendered=0.1)
'''

LIVE_SCRIPT = '''"""The smallest stage with everything a film uses."""
from hd2d_kit import loop
FILM = {"seconds": 0.3, "fps": 20}
LOOK = {"keep_hue": .5}
def build(stage):
    stage.floor("ground", (-16, 16), (-8, 14), "slabs", stage.material("slabs", "slabs"))
    stage.distance("far", (0, 14, -1), 3.0)
    stage.surroundings("8090b0", .4)
    stage.sun("sun", (-6, -8, 10), (0, 0, 0), 3.0, "ffd0a0")
    stage.point("lamp", (1, -1, 1.5), 0, "60c0ff")
    stage.hero = stage.stand("hero", "hero", (0, 0, 0), stage.figure_material("hero", "hero"))
    stage.burst = stage.effect("burst", "burst", (2, 0, 1), 4.0)
def film(stage, second):
    stage.light("lamp", 200 if second > .1 else 0)
    if second > .1:
        stage.burst.show(int(second * 20) % 2, (2, 0, 1))
    else:
        stage.burst.hide()
    return {"move": (second, 0, 0)}
'''


@pytest.fixture
def stand_in(tmp_path, monkeypatch):
    """A stage script, a picture folder and a Blender that is a small Python script; faults = what goes wrong in it."""
    (tmp_path / "stage.py").write_text(STAGE_SCRIPT, encoding="utf-8")
    (tmp_path / "pictures").mkdir()
    (tmp_path / "pictures" / "pictures.json").write_text("{}", encoding="utf-8")
    (tmp_path / "blender.py").write_text(STAND_IN, encoding="utf-8")
    (tmp_path / "faults.json").write_text("{}", encoding="utf-8")

    def command(program, job, folder, name="job"):
        path = folder / f"{name}.json"
        path.write_text(json.dumps(job), encoding="utf-8")
        return [sys.executable, str(tmp_path / "blender.py"), str(path), str(tmp_path / "faults.json")]
    monkeypatch.setattr(STAGE, "blender_command", command)
    monkeypatch.setattr(STAGE.forge_core, "worker_pool", ThreadPoolExecutor)    # a test's module name is unknown to a new process
    monkeypatch.setattr(STAGE, "find_blender", lambda asked: (tmp_path / "blender.py", "Blender 9.9 stand-in"))
    return tmp_path


def film(folder, capsys, *extra, faults=None):
    (folder / "faults.json").write_text(json.dumps(faults or {}), encoding="utf-8")
    code = STAGE.main(["film", "--script", str(folder / "stage.py"), "--pictures", str(folder / "pictures"), "--output-dir",
                       str(folder / "film"), "--size", "96x64", "--blenders", "2", *extra])
    out = capsys.readouterr()
    return code, json.loads(out.out) if out.out.strip().startswith("{") else None, out.err


def test_the_film_has_every_frame_and_its_sound(stand_in, capsys):
    ffmpeg = require_ffmpeg()
    subprocess.run([ffmpeg, "-y", "-v", "error", "-f", "lavfi", "-i", "sine=440:d=1", str(stand_in / "tone.wav")], check=True)
    code, result, _ = film(stand_in, capsys, "--sound", str(stand_in / "tone.wav"))
    assert code == 0 and result["frames"] == 20 and result["oddPictures"] == result["renderedAgain"] == 0
    seen = subprocess.run(["ffprobe", "-v", "error", "-count_frames", "-show_entries", "stream=codec_type,nb_read_frames,color_space",
                           "-of", "json", str(stand_in / "film" / "film.mp4")], capture_output=True, text=True, check=True)
    streams = {s["codec_type"]: s for s in json.loads(seen.stdout)["streams"]}
    assert streams["video"]["nb_read_frames"] == "20" and streams["video"]["color_space"] == "bt709" and "audio" in streams
    record = json.loads((stand_in / "film" / "film.json").read_text(encoding="utf-8"))
    assert record["fps"] == 20 and record["qa"]["notProven"] and (stand_in / "film" / "sheet.png").is_file()


def test_a_drawing_that_failed_once_is_rendered_again_and_a_flash_stays(stand_in, capsys):
    require_ffmpeg()
    code, result, err = film(stand_in, capsys, faults={"black": [7], "flash": [13]})
    assert code == 0 and result["renderedAgain"] == 1 and result["oddPictures"] == 1
    qa = json.loads((stand_in / "film" / "film.json").read_text(encoding="utf-8"))["qa"]
    assert qa["renderedAgain"] == [.35] and [(o["second"], o["is"]) for o in qa["oddPictures"]] == [(.65, "brighter")]
    assert "0.65 s brighter" in err


def test_a_draft_names_the_failed_picture_but_leaves_it(stand_in, capsys):
    require_ffmpeg()
    code, result, err = film(stand_in, capsys, "--every", "2", faults={"black": [8]})
    assert code == 0 and result["frames"] == 10 and result["renderedAgain"] == 0 and "0.4 s darker" in err


def test_moments_and_spans(stand_in, capsys):
    code, result, _ = film(stand_in, capsys, "--moments", "0.5,0.25")
    assert code == 0 and result["moments"] == ["at-000.25.png", "at-000.50.png"]
    assert not (stand_in / "film" / "film.mp4").exists()
    with Image.open(stand_in / "film" / "at-000.50.png") as opened:
        assert opened.size == (96, 64)
    code, _, err = film(stand_in, capsys, "--moments", "0.5")
    assert code != 0 and "film" in err                                       # the folder is there already: nothing is replaced


def test_an_error_in_the_stage_script_is_shown_and_nothing_is_published(stand_in, capsys):
    code, _, err = film(stand_in, capsys, faults={"crash": True})
    assert code == 1 and "name 'stge' is not defined" in err and not (stand_in / "film").exists()


def test_render_grades_the_views_and_a_hole_exits_4(stand_in, capsys):
    argv = ["render", "--script", str(stand_in / "stage.py"), "--pictures", str(stand_in / "pictures"), "--size", "96x64"]
    assert STAGE.main([*argv, "--output-dir", str(stand_in / "a")]) == 0
    assert json.loads(capsys.readouterr().out)["views"] == ["close", "main"]
    assert {p.name for p in (stand_in / "a").iterdir()} == {"main.png", "main.npy", "close.png", "close.npy", "stage.json"}
    hole = {"move": [1, 0, 0], "sees": "nothing", "share": .02, "at": [.9, .2], "box": [.8, .1, 1, .3]}
    (stand_in / "faults.json").write_text(json.dumps({"holes": [hole]}), encoding="utf-8")
    assert STAGE.main([*argv, "--views", "main", "--output-dir", str(stand_in / "b")]) == 4
    out = capsys.readouterr()
    assert json.loads(out.out)["status"] == "fail" and "hole: at camera move [1, 0, 0]" in out.err
    done = run_cli([SCRIPT, "grade", "--input", stand_in / "a" / "main.npy", "--output", stand_in / "again.png"])
    assert done.returncode == 0 and (stand_in / "again.png").is_file()


def test_the_grade_keeps_a_hue_when_it_is_told_to():
    orange = np.zeros((64, 64, 3), np.float32) + np.float32([6.0, 2.4, .5])
    burnt, kept = (STAGE.grade(orange, {"grain": 0, "glow": 0, "keep_hue": k})[32, 32] for k in (0, 1))
    assert burnt[1] > .93 and kept[1] < .8 and kept[0] > .9
    assert STAGE.grade(np.zeros((36, 64, 3), np.float32), {"grain": 0}).max() < .2
    with pytest.raises(ValueError, match="LOOK has no hue"):
        STAGE.grade(orange, {"hue": 1})


def test_odd_pictures_finds_one_frame_spots_only():
    still = [np.full((36, 64, 3), .4, np.float32) for _ in range(9)]
    for index in (5, 6, 7, 8):
        still[index] = still[index] + .3                                     # a cut to another picture is not a spot
    still[2] = still[2].copy()
    still[2][5:20, 5:20] = 0
    assert [(o["picture"], o["is"]) for o in STAGE.odd_pictures(still)] == [(2, "darker")]


def test_no_blender_says_what_to_do(tmp_path):
    assert_cli_help(SKILL, "hd2d_stage")
    (tmp_path / "stage.py").write_text(STAGE_SCRIPT, encoding="utf-8")
    (tmp_path / "pictures").mkdir()
    (tmp_path / "pictures" / "pictures.json").write_text("{}", encoding="utf-8")
    done = run_cli([SCRIPT, "blender", "--blender", tmp_path / "none.exe"])
    assert done.returncode == 3 and "is not Blender 4.2 or newer" in done.stderr
    for command in ("render", "film", "check"):
        done = run_cli([SCRIPT, command, "--script", tmp_path / "stage.py", "--pictures", tmp_path / "pictures", "--output-dir",
                        tmp_path / "out", "--blender", tmp_path / "none.exe"])
        assert done.returncode == 3 and "is not Blender 4.2 or newer" in done.stderr and not (tmp_path / "out").exists()


@pytest.mark.skipif(os.environ.get("FORGE_TEST_BLENDER") != "1", reason="set FORGE_TEST_BLENDER=1 to run the real Blender")
def test_the_real_blender_builds_a_small_stage(tmp_path):
    from test_hd2d_pictures import on_magenta, pose, slabs, GREEN
    slabs(128, 96, 4).save(tmp_path / "slabs.png")
    Image.fromarray(pose(40, 8), "RGBA").save(tmp_path / "hero.png")
    on_magenta(240, 160, [(50, 60, 70, 76, GREEN), (160, 40, 200, 76, GREEN)]).save(tmp_path / "burst.png")
    Image.effect_noise((384, 128), 60).convert("RGB").save(tmp_path / "far.png")
    (tmp_path / "plan.json").write_text(json.dumps({
        "tiles": {"slabs": {"input": "slabs.png", "size": [128, 96]}}, "figures": {"hero": {"input": "hero.png"}},
        "effects": {"burst": {"input": "burst.png", "cell": 4, "rows": 1, "columns": 2}},
        "far": {"far": {"input": "far.png", "size": [384, 128]}}}), encoding="utf-8")
    done = run_cli([script_path(SKILL, "hd2d_pictures"), "--plan", tmp_path / "plan.json", "--output-dir", tmp_path / "pictures"])
    assert done.returncode == 0, done.stderr
    (tmp_path / "small.py").write_text(LIVE_SCRIPT, encoding="utf-8")
    done = run_cli([SCRIPT, "film", "--script", tmp_path / "small.py", "--pictures", tmp_path / "pictures", "--output-dir", tmp_path / "film",
                    "--size", "128x72", "--samples", "1", "--blenders", "1"], timeout=600)
    assert done.returncode == 0, done.stderr
    assert json.loads(done.stdout)["frames"] == 6


SHINING_WALL = """
CAMERA = {"pitch": 0, "view": 26, "eye": (0, -10, 1.4)}
VIEWS = {"lit": {}}


def build(stage):
    stage.wall("behind", (-9, 3), (9, 3), (-5, 8), "slabs", stage.material("slabs"))
    stage.painted_wall("wall", (-2, 2), (2, 2), 0, "hall", stage.material("hall", glow_power=GLOW))
    stage.panel("sky", (0, -9, 6), (0, 2, 1), 60, "ffffff", 6, 6)
"""


@pytest.mark.skipif(os.environ.get("FORGE_TEST_BLENDER") != "1", reason="set FORGE_TEST_BLENDER=1 to run the real Blender")
def test_the_lamp_of_a_painted_wall_shines(tmp_path):
    from test_hd2d_pictures import painted_maps, slabs
    slabs(128, 96, 4).save(tmp_path / "slabs.png")
    (tmp_path / "plan.json").write_text(json.dumps({"walls": {"hall": painted_maps(tmp_path)}, "tiles": {"slabs": {"input": "slabs.png", "size": [128, 96]}}}), encoding="utf-8")
    done = run_cli([script_path(SKILL, "hd2d_pictures"), "--plan", tmp_path / "plan.json", "--output-dir", tmp_path / "pictures"])
    assert done.returncode == 0, done.stderr
    seen = []
    for power in (0, 6):
        (tmp_path / f"wall{power}.py").write_text(SHINING_WALL.replace("GLOW", str(power)), encoding="utf-8")
        done = run_cli([SCRIPT, "render", "--script", tmp_path / f"wall{power}.py", "--pictures", tmp_path / "pictures", "--output-dir", tmp_path / f"seen{power}",
                        "--size", "320x180", "--samples", "16"], timeout=600)
        assert done.returncode == 0, done.stderr
        with Image.open(tmp_path / f"seen{power}" / "lit.png") as opened:
            seen.append(np.asarray(opened.convert("RGB")).astype(float))
    more = (seen[1] - seen[0]).max(-1)
    rows, columns = np.nonzero(more > .6 * more.max())
    assert more.max() > 40 and np.ptp(rows) < 60 and np.ptp(columns) < 60 and columns.mean() > 190              # only the lamp, right of the middle


def test_blender_says_which_program_and_device(monkeypatch, capsys):
    monkeypatch.setattr(STAGE, "find_blender", lambda asked: (Path("blender.exe"), "Blender 9.9"))
    monkeypatch.setattr(STAGE, "renders_on", lambda program: "CPU")
    assert STAGE.main(["blender"]) == 0
    out = capsys.readouterr()
    assert json.loads(out.out) == {"status": "ok", "blender": "blender.exe", "version": "Blender 9.9", "device": "CPU"}
    assert "a film many hours" in out.err


def blocks(language: str) -> list[str]:
    guide = (SKILLS_DIR / SKILL / "references" / "hd2d-stage.md").read_text(encoding="utf-8")
    return re.findall(rf"```{language}\n(.*?)```", guide, re.S)


def test_the_guide_shows_a_script_that_keeps_the_contract():
    (example,), plans = blocks("python"), [json.loads(plan) for plan in blocks("json")]
    tree = ast.parse(example)
    names = {node.name for node in tree.body if isinstance(node, ast.FunctionDef)} | {
        target.id for node in tree.body if isinstance(node, ast.Assign) for target in ast.walk(node) if isinstance(target, ast.Name)
        and isinstance(target.ctx, ast.Store)}
    assert {"CAMERA", "VIEWS", "MOVES", "FILM", "LOOK", "build", "film"} <= names
    assert [sorted(set(plan["walls"]["back"]) - {"input", "wide", "colors"}) for plan in plans] == [["deep", "depth", "light"], ["parts"]]
    kit = ast.parse(script_path(SKILL, "hd2d_kit").read_text(encoding="utf-8"))
    helpers = {node.name for node in ast.walk(kit) if isinstance(node, ast.FunctionDef)} | {"records"}
    used = {node.attr for node in ast.walk(tree) if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name)
            and node.value.id == "stage"} - {"boss", "hero", "burst"}
    imported = {alias.name for node in tree.body if isinstance(node, ast.ImportFrom) for alias in node.names}
    assert used | imported <= helpers


@pytest.mark.skipif(os.environ.get("FORGE_TEST_BLENDER") != "1", reason="set FORGE_TEST_BLENDER=1 to run the real Blender")
def test_the_real_blender_runs_the_example_of_the_guide(tmp_path):
    from test_hd2d_pictures import GREEN, hall, on_magenta, pose, slabs
    slabs(128, 96, 4).save(tmp_path / "slabs.png")
    wall = hall(tmp_path)
    on_magenta(240, 120, [(30, 40, 80, 100, GREEN), (150, 30, 200, 100, GREEN)]).save(tmp_path / "props.png")
    on_magenta(240, 160, [(50, 60, 70, 76, GREEN), (160, 40, 200, 76, GREEN)]).save(tmp_path / "burst.png")
    Image.effect_noise((384, 128), 60).convert("RGB").save(tmp_path / "far.png")
    for name, poses in (("boss", ("stand_0", "stand_1", "struck")), ("hero", ("wait", "draw", "cut"))):
        (tmp_path / name).mkdir()
        for number, key in enumerate(poses):
            drawing = pose(40, 8 + number)
            drawing[6:9, 9:12, :3] = (250, 191, 20)
            Image.fromarray(drawing, "RGBA").save(tmp_path / name / f"{key}.png")
        (tmp_path / name / "poses.json").write_text(json.dumps({"poses": {
            key: {"file": f"{key}.png", "size": list(Image.open(tmp_path / name / f"{key}.png").size), "x": -20, "y": -40} for key in poses}}),
            encoding="utf-8")
    tile = {"input": "slabs.png", "size": [128, 96]}
    (tmp_path / "plan.json").write_text(json.dumps({
        "tiles": {"ground": tile, "plain": tile}, "walls": {"back": wall},
        "sheets": {"props": {"input": "props.png", "cell": 4, "rows": 1}},
        "sets": {"boss": {"input": "boss/poses.json", "glow": ["#fabf14"]}, "hero": {"input": "hero/poses.json"}},
        "effects": {"burst": {"input": "burst.png", "cell": 4, "rows": 1, "columns": 2}},
        "far": {"far": {"input": "far.png", "size": [384, 128]}}}), encoding="utf-8")
    done = run_cli([script_path(SKILL, "hd2d_pictures"), "--plan", tmp_path / "plan.json", "--output-dir", tmp_path / "pictures"])
    assert done.returncode == 0, done.stderr
    (tmp_path / "yard.py").write_text(blocks("python")[0], encoding="utf-8")
    done = run_cli([SCRIPT, "film", "--script", tmp_path / "yard.py", "--pictures", tmp_path / "pictures", "--output-dir", tmp_path / "film",
                    "--size", "128x72", "--samples", "2", "--blenders", "1", "--moments", "0.5,2.02,3.2"], timeout=600)
    assert done.returncode == 0, done.stderr
    seen = [np.array(Image.open(tmp_path / "film" / f"at-00{second}.png").convert("RGB"), float) for second in ("0.50", "2.02", "3.20")]
    assert min(picture.std() for picture in seen) > 8 and np.abs(seen[1] - seen[0]).mean() > 1      # something is lit, something moved

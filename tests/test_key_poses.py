"""Tests for key_poses.py: a clip gives the poses, the paintings come back as true cells, held poses stay alive."""
from __future__ import annotations

import json
import subprocess

import numpy as np
import pytest
from PIL import Image

from forge_testutils import assert_cli_help, load_script, require_ffmpeg, run_cli, script_path

SKILL = "generate2dsprite"
KEY = load_script(SKILL, "key_poses")
SCRIPT = script_path(SKILL, "key_poses")
INK, FUR, PALE, RED, EYE = (24, 20, 30), (110, 116, 134), (196, 200, 214), (170, 44, 52), (240, 196, 60)
GREEN = (0, 255, 0)
PX = 4                                      # px of the clip for one cell


def animal(lean: int = 0) -> np.ndarray:
    """A small animal, 60 cells high: four legs, a body, a head with one eye, a red collar, a tail on the left."""
    cells = np.zeros((60, 92, 4), np.uint8)

    def block(left, top, right, bottom, colour):
        cells[top:bottom, left:right] = (*INK, 255)
        cells[top + 1:bottom - 1, left + 1:right - 1] = (*colour, 255)
    for left in (24, 34, 54, 64):
        block(left, 34, left + 9, 60, FUR)
    block(20, 16, 76, 40, FUR)
    cells[17:23, 21:75] = (*PALE, 255)
    block(62 + lean, 0, 92 + lean, 22, FUR)
    cells[8:12, 82 + lean:86 + lean] = (*EYE, 255)
    cells[24:30, 60:66] = (*RED, 255)
    block(0, 10, 22, 18, PALE)
    return cells[:, :92 + lean]


def on_green(cells: np.ndarray, size=(480, 320), at=(60, 40), px=PX) -> Image.Image:
    """The cells enlarged and soft, as a frame of a clip."""
    page = Image.new("RGB", size, GREEN)
    large = Image.fromarray(cells, "RGBA").resize((cells.shape[1] * px, cells.shape[0] * px), Image.Resampling.NEAREST)
    page.paste(large, at, large)
    return page


@pytest.fixture(scope="module")
def work(tmp_path_factory):
    """A design, a clip of 12 frames (the animal stands, then leans back) and a plan."""
    ffmpeg = require_ffmpeg()
    folder = tmp_path_factory.mktemp("poses")
    Image.fromarray(animal(), "RGBA").save(folder / "animal.png")
    for index in range(12):
        on_green(animal(-8 if index >= 6 else 0)).save(folder / f"f{index:02d}.png")
    subprocess.run([ffmpeg, "-y", "-v", "error", "-framerate", "24", "-i", str(folder / "f%02d.png"), "-c:v", "libx264", "-crf", "8",
                    "-pix_fmt", "yuv420p", str(folder / "lean.mp4")], check=True)
    plan = {"design": "animal.png", "rows": 60, "who": "a small grey animal with a red collar", "keep": "Four legs, one tail.",
            "clips": {"lean": "lean.mp4"},
            "poses": {"stand": {"clip": "lean", "frame": 0, "say": "it stands still"},
                      "back": {"clip": "lean", "frame": 8, "say": "it leans back"}},
            "repairs": {"back": [{"recolor": [60, 24, 66, 30], "map": {"#aa2c34": "#f0c43c"}, "note": "a gold collar"}]},
            "sway": {"stand": {"tail": {"area": [[0, 8], [20, 8], [20, 20], [0, 20]], "root": [21, 14], "swing": 4, "wave": 60},
                               "breath": {"swing": 1.4}}}}
    (folder / "plan.json").write_text(json.dumps(plan), encoding="utf-8")
    done = run_cli([SCRIPT, "ask", "--plan", folder / "plan.json", "--output-dir", folder / "ask"])
    assert done.returncode == 0, done.stderr
    ask = json.loads((folder / "ask" / "ask.json").read_text(encoding="utf-8"))
    for name, cells in (("stand", animal()), ("back", animal(-8))):          # the painter: right, but another picture size
        record = ask["poses"][name]
        cell, (columns, rows) = record["cell"], record["cells"]
        page = Image.new("RGB", tuple(record["picture"]), KEY.KEYS[ask["key"]])
        large = Image.fromarray(cells, "RGBA").resize((round(cells.shape[1] * cell), round(cells.shape[0] * cell)), Image.Resampling.NEAREST)
        page.paste(large, (round((columns - cells.shape[1]) / 2 * cell), round((rows - KEY.ROOM - cells.shape[0]) * cell)), large)
        noise = np.random.default_rng(1).normal(0, 5, (page.height, page.width, 3))
        page = Image.fromarray((np.asarray(page) + noise).clip(0, 255).astype(np.uint8))
        page = page.resize((round(page.width * 1.03), round(page.height * 1.03)), Image.Resampling.LANCZOS)
        wider = Image.new("RGB", (page.width + 48, page.height + 16), KEY.KEYS[ask["key"]])
        wider.paste(page, (30, 9))
        wider.save(folder / f"painted_{name}.png")
    return folder


def test_a_painted_design_becomes_a_sprite_of_true_cells(tmp_path):
    cells = animal()
    page = on_green(cells, size=(1000, 700), at=(90, 60), px=9)
    noise = np.random.default_rng(2).normal(0, 5, (page.height, page.width, 3))
    painting = Image.fromarray((np.asarray(page) + noise).clip(0, 255).astype(np.uint8))
    painting = painting.resize((937, 656), Image.Resampling.LANCZOS)                         # its blocks are 8.43 px now
    speck = Image.new("RGB", (14, 14), RED)
    painting.paste(speck, (700, 60))                                                         # a sheet of paper that floats beside it
    painting.save(tmp_path / "design.png")
    done = run_cli([SCRIPT, "design", "--painting", tmp_path / "design.png", "--rows", "60", "--colors", "12", "--output-dir", tmp_path / "out"])
    assert done.returncode == 0, done.stderr
    record = json.loads(done.stdout)
    sprite = np.array(Image.open(tmp_path / "out" / "sprite.png"))
    assert record["size"] == [92, 60] and sprite.shape == (60, 92, 4) and 8.3 < record["cellPx"] < 8.6
    solid = cells[..., 3] > 0
    assert ((sprite[..., 3] > 0) == solid).mean() > .99
    assert (np.abs(sprite[solid][:, :3].astype(int) - cells[solid][:, :3]).max(-1) < 40).mean() > .97
    assert (tmp_path / "out" / "look.png").is_file()
    loose = run_cli([SCRIPT, "design", "--painting", tmp_path / "design.png", "--rows", "60", "--loose", "--output-dir", tmp_path / "all"])
    assert loose.returncode == 0 and json.loads(loose.stdout)["size"][0] >= 92


def test_a_design_with_too_many_rows_is_refused(tmp_path):
    on_green(animal(), px=2, size=(300, 200), at=(20, 20)).save(tmp_path / "design.png")
    done = run_cli([SCRIPT, "design", "--painting", tmp_path / "design.png", "--rows", "100", "--output-dir", tmp_path / "out"])
    assert done.returncode == 1 and "60 rows" in done.stderr and not (tmp_path / "out").exists()
    Image.new("RGB", (200, 200), (120, 90, 60)).save(tmp_path / "scene.png")
    done = run_cli([SCRIPT, "design", "--painting", tmp_path / "scene.png", "--rows", "40", "--output-dir", tmp_path / "out"])
    assert done.returncode == 1 and "ground" in done.stderr


def test_sheet_numbers_the_frames_and_measures_the_figure(work, tmp_path):
    assert_cli_help(SKILL, "key_poses")
    done = run_cli([SCRIPT, "sheet", "--clip", work / "lean.mp4", "--every", "3", "--output-dir", tmp_path / "sheet"])
    assert done.returncode == 0, done.stderr
    record = json.loads((tmp_path / "sheet" / "sheet.json").read_text(encoding="utf-8"))
    assert [item["frame"] for item in record["shown"]] == [0, 3, 6, 9]
    assert all(.9 <= item["size"] <= 1.1 for item in record["shown"]) and (tmp_path / "sheet" / "sheet.png").is_file()


def test_ask_writes_what_the_painter_needs(work):
    ask = json.loads((work / "ask" / "ask.json").read_text(encoding="utf-8"))
    assert ask["key"] in KEY.KEYS and set(ask["poses"]) == {"stand", "back"}
    for name, record in ask["poses"].items():
        with Image.open(work / "ask" / name / "pose.png") as opened:
            assert list(opened.size) == record["picture"] and record["picture"][0] % 16 == record["picture"][1] % 16 == 0
        prompt = (work / "ask" / name / "prompt.txt").read_text(encoding="utf-8")
        assert "red collar" in prompt and "Four legs, one tail." in prompt and "Pose: it" in prompt
        assert (work / "ask" / name / "design.png").is_file()


def read(work, target, *extra):
    return run_cli([SCRIPT, "read", "--plan", work / "plan.json", "--ask", work / "ask", "--image", f"stand={work / 'painted_stand.png'}",
                    "--image", f"back={work / 'painted_back.png'}", "--output-dir", target, *extra])


def test_paintings_come_back_as_true_cells_on_their_feet(work, tmp_path):
    done = read(work, tmp_path / "set")
    assert done.returncode == 0, done.stderr
    record = json.loads((tmp_path / "set" / "poses.json").read_text(encoding="utf-8"))
    for name, truth in (("stand", animal()), ("back", animal(-8))):
        with Image.open(tmp_path / "set" / f"{name}.png") as opened:
            got = np.array(opened.convert("RGBA"))
        assert got.shape == truth.shape, name
        if name == "back":                                                   # the repair of the plan, and nothing else
            assert record["poses"][name]["repaired"] == 36 and tuple(got[26, 62, :3]) == EYE
            got[24:30, 60:66] = truth[24:30, 60:66]
        assert (got == truth).all(-1).mean() > .97, name
        assert record["poses"][name]["follows"] > .9 and abs(record["poses"][name]["y"]) <= 1
        assert max(abs(v) for v in record["poses"][name]["fromStill"]) <= 1    # its corner lies on the design's
    feet = record["poses"]["stand"]["feet"]
    assert len(feet) == 2 and abs(feet[0][0] + feet[-1][1]) <= 2             # x is counted from the middle of the feet


def test_a_picture_can_say_what_to_leave_out(work, tmp_path):
    plan = json.loads((work / "plan.json").read_text(encoding="utf-8"))
    gone = np.zeros((320, 480), np.uint8)
    gone[:, :60 + 20 * PX] = 255                                             # the tail
    Image.fromarray(gone).save(work / "gone.png")
    plan["poses"] = {"stand": {**plan["poses"]["stand"], "erase": "gone.png"}}
    (work / "erase.json").write_text(json.dumps(plan), encoding="utf-8")
    done = run_cli([SCRIPT, "ask", "--plan", work / "erase.json", "--output-dir", tmp_path / "ask"])
    assert done.returncode == 0, done.stderr
    cut = json.loads((tmp_path / "ask" / "ask.json").read_text(encoding="utf-8"))["poses"]["stand"]
    whole = json.loads((work / "ask" / "ask.json").read_text(encoding="utf-8"))["poses"]["stand"]
    assert abs(cut["left"] - whole["left"] - (whole["cells"][0] - cut["cells"][0]) / 2 - 10) < 2
    Image.new("L", (100, 100)).save(work / "gone.png")
    done = run_cli([SCRIPT, "ask", "--plan", work / "erase.json", "--output-dir", tmp_path / "other"])
    assert done.returncode == 1 and "100x100" in done.stderr and not (tmp_path / "other").exists()


def test_a_painting_on_another_ground_or_in_another_pose_is_named(work, tmp_path):
    key = json.loads((work / "ask" / "ask.json").read_text(encoding="utf-8"))["key"]
    wrong = "blue" if key != "blue" else "green"
    with Image.open(work / "painted_stand.png") as opened:
        cells = np.array(opened.convert("RGB"))
    other = cells.copy()
    other[KEY.lead(cells, KEY.KEYS[key]) > 60] = KEY.KEYS[wrong]
    Image.fromarray(other).save(tmp_path / "other.png")
    done = run_cli([SCRIPT, "read", "--plan", work / "plan.json", "--ask", work / "ask", "--image", f"stand={tmp_path / 'other.png'}",
                    "--output-dir", tmp_path / "a"])
    assert done.returncode == 1 and f"stands on {wrong}, not on {key}" in done.stderr and not (tmp_path / "a").exists()
    Image.fromarray(np.rot90(cells)).save(tmp_path / "turned.png")
    done = run_cli([SCRIPT, "read", "--plan", work / "plan.json", "--ask", work / "ask", "--image", f"stand={tmp_path / 'turned.png'}",
                    "--output-dir", tmp_path / "b"])
    assert done.returncode == 0 and "look whether it is the pose you asked for" in done.stderr
    assert json.loads(done.stdout)["status"] == "warn"


def test_a_held_pose_moves_only_where_it_should(work, tmp_path):
    done = read(work, tmp_path / "set")
    assert done.returncode == 0, done.stderr
    poses = json.loads((tmp_path / "set" / "poses.json").read_text(encoding="utf-8"))
    del poses["rows"]                                                        # a set that was put together by hand
    (tmp_path / "set" / "poses.json").write_text(json.dumps(poses), encoding="utf-8")
    done = run_cli([SCRIPT, "sway", "--plan", work / "plan.json", "--poses", tmp_path / "set", "--frames", "6", "--output-dir", tmp_path / "loop"])
    assert done.returncode == 0, done.stderr
    record = json.loads((tmp_path / "loop" / "poses.json").read_text(encoding="utf-8"))
    assert set(record["poses"]) == {"back", *(f"stand_{k}" for k in range(6))} and record["loops"] == {"stand": 6}
    assert record["rows"] == 60
    with Image.open(tmp_path / "set" / "stand.png") as opened:
        colours = {tuple(c) for c in np.array(opened.convert("RGBA")).reshape(-1, 4) if c[3]}
    drawings = []
    for step in range(6):
        with Image.open(tmp_path / "loop" / f"stand_{step}.png") as opened:
            drawings.append(np.array(opened.convert("RGBA")))
        assert {tuple(c) for c in drawings[-1].reshape(-1, 4) if c[3]} <= colours
    assert len({d.tobytes() for d in drawings}) == 6
    legs = [d[-20:, -68:] for d in drawings]                                 # the feet and legs never move
    assert all((leg == legs[0]).all() for leg in legs)


def test_a_sway_keeps_the_place_and_the_size_of_the_drawing(work, tmp_path):
    """A tail that swings to the left makes the drawing wider on that side: the animal must not go to the right for it."""
    assert read(work, tmp_path / "set").returncode == 0
    with Image.open(tmp_path / "set" / "stand.png") as opened:
        stands = np.array(opened.convert("RGBA"))
    parts = {"tail": {"area": [[0, 8], [21, 8], [21, 20], [0, 20]], "root": [21, 14], "swing": 6, "way": [1, .4]}}
    room = np.pad(stands, ((3, 3), (9, 5), (0, 0)))
    seen = KEY.swayed(room, {"tail": {**parts["tail"], "area": [[x + 9, y + 3] for x, y in parts["tail"]["area"]], "root": [30, 17]}}, 8)
    assert {one.shape for one in seen} == {room.shape}
    assert all((one[3:-3, 9 + 36:-5] == stands[:, 36:]).all() for one in seen) and len({one.tobytes() for one in seen}) > 4
    plan = json.loads((work / "plan.json").read_text(encoding="utf-8"))
    plan["poses"]["stand"]["sway"] = parts
    (tmp_path / "plan.json").write_text(json.dumps({**plan, "design": str(work / plan["design"]), "clips": {k: str(work / v) for k, v in plan["clips"].items()}}), encoding="utf-8")
    done = run_cli([SCRIPT, "sway", "--plan", tmp_path / "plan.json", "--poses", tmp_path / "set", "--frames", "8", "--output-dir", tmp_path / "loop"])
    assert done.returncode == 0, done.stderr
    before = json.loads((tmp_path / "set" / "poses.json").read_text(encoding="utf-8"))["poses"]["stand"]
    after = json.loads((tmp_path / "loop" / "poses.json").read_text(encoding="utf-8"))["poses"]
    heads = []
    for step in range(8):
        with Image.open(tmp_path / "loop" / f"stand_{step}.png") as opened:
            page = np.array(opened.convert("RGBA"))
        eye = np.nonzero((page[..., :3] == EYE).all(-1))[1]
        heads.append(int(eye.min()) - after[f"stand_{step}"]["x"])                                         # the eye, seen from where the feet stand
    eye = np.nonzero((stands[..., :3] == EYE).all(-1))[1]
    assert set(heads) == {int(eye.min()) - before["x"]}


def test_a_part_in_front_leaves_the_body_behind_it():
    cells = np.zeros((40, 40, 4), np.uint8)
    cells[4:36, 4:36] = (*FUR, 255)
    cells[14:26, 16:22] = (*EYE, 255)                                        # a lantern on the body
    parts = {"lantern": {"area": [[15, 13], [22, 13], [22, 26], [15, 26]], "root": [18, 13], "swing": 5, "front": True}}
    for drawing in KEY.swayed(cells, parts, 8):
        assert (drawing[4:36, 4:36, 3] == 255).all()                         # no hole where it swung away


@pytest.mark.parametrize("change, said", [
    ({"rows": None}, '"rows"'), ({"who": ""}, '"who"'), ({"poses": {}}, '"poses"'),
    ({"poses": {"stand": {"clip": "none", "frame": 0, "say": "it stands"}}}, 'needs "clip"'),
    ({"poses": {"two words": {"clip": "lean", "frame": 0, "say": "it stands"}}}, "plain word"),
    ({"poses": {"stand": {"clip": "lean", "frame": 99, "say": "it stands"}}}, "no frame 99"),
])
def test_a_wrong_plan_says_what_is_wrong(work, tmp_path, change, said):
    plan = {**json.loads((work / "plan.json").read_text(encoding="utf-8")), **change}
    path = work / f"wrong_{abs(hash(said))}.json"
    path.write_text(json.dumps(plan), encoding="utf-8")
    done = run_cli([SCRIPT, "ask", "--plan", path, "--output-dir", tmp_path / "ask"])
    assert done.returncode == 1 and said in done.stderr and not (tmp_path / "ask").exists()

"""Tests for eight_ways.py: a jointed body walks on its feet, its painted sheets come back as one figure, five painted sides make
eight. What an image model would paint is made here from the plan; with FORGE_BROWSER the figure is walked about in its page."""
from __future__ import annotations

import json
import os
import subprocess
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pytest
from PIL import Image

from forge_testutils import REPO_ROOT, assert_cli_help, load_script, require_node, run_cli, script_path
from made_once import made_once

SKILL = "generate2dsprite"
WAYS = load_script(SKILL, "eight_ways")
SCRIPT = script_path(SKILL, "eight_ways")
COAT, SKIN, HAT, BOOT, PACK, EYE = (72, 120, 92), (240, 190, 150), (196, 150, 70), (74, 50, 40), (150, 90, 60), (30, 24, 30)
HAWKER = {"name": "hawker", "size": [26, 22, 34], "look": "a small hawker with a straw hat and a pack on the back",
          "joints": {"body": {"at": [13, 11, 9]}, "head": {"at": [13, 11, 19]},
                     "arm": {"at": [17.4, 11, 17.6], "pair": True, "swings": 26}, "tassel": {"at": [13, 17, 12], "hangs": 10},
                     "leg": {"hip": [15.2, 11, 9], "ankle": [15.2, 11, 2.4], "pair": True}},
          "parts": [{"name": "coat", "color": "#48785c", "turned": [[0, 5.6], [10, 4.2]], "at": [13, 11, 8.4], "deep": .8, "of": "body"},
                    {"name": "pack", "color": "#965a3c", "box": [9, 14, 10, 17, 18, 18], "of": "body"},
                    {"name": "skin", "color": "#f0be96", "ball": [13, 10.4, 23.4], "radius": [5.6, 5.4, 5.4], "of": "head"},
                    {"name": "hat", "color": "#c49646", "turned": [[0, 9], [2, 8], [6, 1.4]], "at": [13, 11, 26], "of": "head"},
                    {"name": "eye", "color": "#1e181e", "box": [9.6, 0, 22, 11, 8, 25], "mirror": "x", "mark": True, "of": "head"},
                    {"name": "coat", "rod": [[17.4, 11, 17], [18.8, 11, 12.4]], "radius": 1.9, "of": "arm"},
                    {"name": "skin", "ball": [19.2, 10.8, 10.8], "radius": 1.8, "of": "arm"},
                    {"name": "pack", "rod": [[13, 18.4, 12], [13, 18.8, 7]], "radius": .9, "of": "tassel"},
                    {"name": "boot", "color": "#4a3228", "rod": [[15.2, 11, 9], [15.2, 11, 3]], "radius": 1.9, "of": "leg thigh"},
                    {"name": "boot", "box": [13.2, 7.4, 0, 17.2, 13, 3], "of": "leg foot"}],
          "moves": {"walk": {"step": 2, "drawings": 4, "beat": 6},
                    "bow": {"poses": [{"body": [16, 0, 0]}, {"body": [30, 0, 0], "head": [14, 0, 0]}], "ticks": [8, 20], "events": {"voice": 1}, "what": "a bow"}}}


def told(done):
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout)


def painted(ask, path, *, tint=(1., 1., 1.), blind=False):
    """The painter: the plan with light from the left, a soft hand and a little noise; `blind` forgets the eyes."""
    record = json.loads((ask / "ask.json").read_text(encoding="utf-8"))
    plan = np.array(Image.open(ask / "plan.png").convert("RGB")).astype(float)
    ground = np.abs(plan - WAYS.kp.KEYS[record["key"]]).sum(-1) < 6
    cell, (wide, high) = record["cell"], record["frame"]
    for x, y in record["places"] if blind else ():
        head = plan[y * cell:(y + high // 2) * cell, x * cell:(x + wide) * cell]
        rows, columns = np.nonzero(np.abs(head - SKIN).sum(-1) < 12)
        face = head[rows.min():rows.max(), columns.min():columns.max()]
        face[np.abs(face - EYE).sum(-1) < 12] = SKIN
    lit = 1 + .07 * np.where((np.arange(plan.shape[1]) // cell) % 5 < 2, 1, -1)[None, :, None]
    out = np.where(ground[..., None], plan, plan * lit * np.array(tint))
    out += np.random.default_rng(5).normal(0, 3, plan.shape)
    Image.fromarray(np.roll(out.clip(0, 255).astype(np.uint8), (1, 2), (0, 1))).save(path)
    return path


@pytest.fixture(scope="module")
def hawker(tmp_path_factory):
    """The figure from its body to the set: standing from five sides, walking toward us and to the right, and a bow."""
    return made_once(tmp_path_factory, "ways-hawker", make_hawker)


def make_hawker(root):
    body = root / "hawker.json"
    body.write_text(json.dumps(HAWKER), encoding="utf-8")
    told(run_cli([SCRIPT, "ask", "--body", body, "--output-dir", root / "ask-stand"]))
    painted(root / "ask-stand", root / "stand.png")
    said = {"stand": told(run_cli([SCRIPT, "read", "--ask", root / "ask-stand", "--painting", root / "stand.png", "--output-dir", root / "stand"]))}

    def sheet(job):
        name, move, side, how = job
        told(run_cli([SCRIPT, "ask", "--body", body, "--move", move, "--side", side, "--stand", root / "stand", "--output-dir", root / f"ask-{name}"]))
        painted(root / f"ask-{name}", root / f"{name}.png", **how)
        return name, told(run_cli([SCRIPT, "read", "--ask", root / f"ask-{name}", "--painting", root / f"{name}.png", "--stand", root / "stand", "--output-dir", root / name]))
    with ThreadPoolExecutor(3) as pool:
        said.update(pool.map(sheet, [("walk-s", "walk", "s", {"tint": (1.12, 1.0, .84), "blind": True}), ("walk-e", "walk", "e", {}), ("bow-e", "bow", "e", {})]))
    said["join"] = told(run_cli([SCRIPT, "join", "--drawings", root / "stand", root / "walk-s", root / "walk-e", root / "bow-e", "--title", "A & B", "--output-dir", root / "set"]))
    (root / "said.json").write_text(json.dumps(said), encoding="utf-8")


def said(root, name):
    return json.loads((root / "said.json").read_text(encoding="utf-8"))[name]


def rows_of(sheet, size):
    page = np.array(Image.open(sheet))
    wide, high = size
    return {side: [page[row * high:(row + 1) * high, x:x + wide] for x in range(0, page.shape[1], wide)] for row, side in enumerate(WAYS.SIDES)}


def body_of(tmp_path, **more):
    path = tmp_path / "body.json"
    path.write_text(json.dumps({**HAWKER, **more}), encoding="utf-8")
    return path


@pytest.mark.parametrize("drawings, step, knee", [(4, 2, False), (8, 2, False), (8, 2, True), (6, 2, True)])
def test_a_standing_foot_goes_back_by_the_same_dots(tmp_path, drawings, step, knee):
    joints = json.loads(json.dumps(HAWKER["joints"]))
    if knee:
        joints["leg"]["knee"] = [15.2, 11, 5.6]
    parts = HAWKER["parts"] + ([{"name": "boot", "ball": [15.2, 11, 5], "radius": 1.9, "of": "leg shin"}] if knee else [])
    body = WAYS.Body(body_of(tmp_path, joints=joints, parts=parts, moves={"walk": {"drawings": drawings, "step": step}}))
    placed = [WAYS.placed(body, WAYS.walk_pose(body, index)) for index in range(drawings)]
    for leg in ("left leg", "right leg"):
        ankles = np.array([p[f"{leg} foot"][1] for p in placed])
        hips = np.array([p[f"{leg} thigh"][1] for p in placed])
        phase = 0 if leg == "right leg" else drawings // 2
        stands = [(phase + i) % drawings for i in range(drawings // 2 + 1)]
        back = np.diff(ankles[stands][:, 1])
        assert np.allclose(back, step, atol=1e-6)                                                          # away from where it looks, whole dots
        assert (np.linalg.norm(ankles - hips, axis=1) < WAYS.leg_length(body.legs[0]) * 1.35).all()
    other = WAYS.placed(body, WAYS.walk_pose(body, drawings // 2))
    assert np.allclose(placed[0]["left leg foot"][1][1], other["right leg foot"][1][1])                    # half a round later the other leg does the same


@pytest.mark.parametrize("wrong, words", [
    ({"joints": {"head": {"at": [13, 11, 19]}}}, "\"body\""), ({"size": [26, 22]}, "size"), ({"look": ""}, "look"),
    ({"parts": [{"name": "a", "color": "#808080", "ball": [5, 5, 5], "radius": 2, "of": "wing"}]}, "wing"),
    ({"joints": {**HAWKER["joints"], "bell": {"at": [13, 11, 19], "on": "rope"}}}, "rope"), ({"moves": {"walk": {"drawings": 5}}}, "even"), ({"moves": {"walk": {"step": 30}}}, "too long")])
def test_a_wrong_body_says_what_is_wrong(tmp_path, wrong, words):
    move = ["--move", "walk"] if "moves" in wrong else []
    done = run_cli([SCRIPT, "ask", "--body", body_of(tmp_path, **wrong), *move, "--stand", tmp_path, "--output-dir", tmp_path / "ask"])
    assert done.returncode == 1 and words in done.stderr and not (tmp_path / "ask").exists()


def test_the_bare_body_is_shown(tmp_path):
    said = told(run_cli([SCRIPT, "show", "--body", body_of(tmp_path), "--output-dir", tmp_path / "show"]))
    assert said["warnings"] == [] and 30 < said["height"][0] <= said["height"][1] < 60 and {path.stem for path in (tmp_path / "show").glob("*.png")} == {"stand", "walk", "bow"}


def test_parts_nobody_will_see_are_told_by_name(tmp_path):
    """A part thinner than a dot, a mark beside the body, a thing inside another one: once they went without a word."""
    lost = [{"name": "strap", "color": "#402010", "box": [9.6, 6, 10, 9.9, 16, 11], "of": "body"}, {"name": "badge", "color": "#ffd040", "box": [0, 0, 0, 3, 3, 3], "mark": True, "of": "body"}]
    inside = [{"name": "heart", "color": "#d02020", "ball": [13, 11, 13], "radius": 1.5, "behind": True, "of": "body"}]
    said = told(run_cli([SCRIPT, "show", "--body", body_of(tmp_path, parts=HAWKER["parts"] + lost + inside), "--output-dir", tmp_path / "show"]))
    words = " ".join(said["warnings"])
    assert "(strap) has no dot" in words and "(badge) lies where nothing of body is" in words and "(heart) lies wholly inside" in words
    asked = told(run_cli([SCRIPT, "ask", "--body", tmp_path / "body.json", "--output-dir", tmp_path / "ask"]))
    assert "(strap) has no dot" in " ".join(asked["warnings"])


def test_the_order_names_sides_and_colours(hawker, tmp_path):
    record, words = json.loads((hawker / "ask-stand" / "ask.json").read_text(encoding="utf-8")), (hawker / "ask-stand" / "prompt.txt").read_text(encoding="utf-8")
    assert record["sides"] == ["s", "se", "e", "ne", "n"] and HAWKER["look"] in words and "#48785c" in words
    whole = told(run_cli([SCRIPT, "ask", "--body", body_of(tmp_path, mirror=False), "--output-dir", tmp_path / "ask"]))
    assert whole["sides"] == list(WAYS.SIDES)
    refused = run_cli([SCRIPT, "ask", "--body", hawker / "hawker.json", "--move", "walk", "--side", "w", "--stand", hawker / "stand", "--output-dir", tmp_path / "w"])
    assert refused.returncode == 1 and "mirrored" in refused.stderr
    again = told(run_cli([SCRIPT, "ask", "--body", hawker / "hawker.json", "--move", "walk", "--side", "e", "--stand", hawker / "stand", "--wrong", "the hat was red", "--output-dir", tmp_path / "again"]))
    assert "- the hat was red." in (tmp_path / "again" / "prompt.txt").read_text(encoding="utf-8")
    assert f"--stand {(hawker / 'stand').as_posix()} --output-dir" in again["next"] and f"{(tmp_path / 'again').as_posix()}/figure.png" in again["next"]
    refused = run_cli([SCRIPT, "ask", "--body", hawker / "hawker.json", "--move", "walk", "--stand", hawker / "stand", "--look", hawker / "stand.png", "--output-dir", tmp_path / "look"])
    assert refused.returncode == 1 and "--stand" in refused.stderr


def test_the_painting_comes_back_on_its_plan(hawker):
    for name in ("stand", "walk-s", "walk-e", "bow-e"):
        assert said(hawker, name)["warnings"] == [] and min(said(hawker, name)["covers"]) > .9, name
    assert said(hawker, "stand")["colors"] <= 40


def test_a_sheet_in_another_tint_becomes_the_standing_figure(hawker):
    """The walk toward us was painted warmer and without eyes: every part has the tone of the standing figure, the head is its head."""
    size = said(hawker, "join")["frameSize"]
    stand, walk = rows_of(hawker / "set" / "stand.png", size)["s"][0], rows_of(hawker / "set" / "walk.png", size)["s"]
    raw = np.array(Image.open(hawker / "walk-s.png").convert("RGB")).astype(int)
    coat = np.median(raw[(np.abs(raw - np.array(COAT) * (1.12, 1.0, .84)).sum(-1) < 24)], 0)
    assert coat[0] > coat[2] and np.median(stand[stand[..., 1] > stand[..., 0] + 14], 0)[0] < np.median(stand[stand[..., 1] > stand[..., 0] + 14], 0)[2]     # painted olive, not green
    own = {tuple(c) for c in stand[stand[..., 3] > 0][:, :3]}
    for frame in walk:
        there = frame[..., 3] > 0
        green = there & (frame[..., 1].astype(int) > frame[..., 0].astype(int) + 14)
        still = (stand[..., 3] > 0) & (stand[..., 1].astype(int) > stand[..., 0].astype(int) + 14)
        assert np.abs(frame[green][:, :3].mean(0) - stand[still][:, :3].mean(0)).max() < 6
        assert len({tuple(c) for c in frame[there][:, :3]} - own) <= 6
    top = [int(np.nonzero(frame[..., 3].any(1))[0][0]) for frame in (stand, *walk)]
    heads = [frame[row:row + 15] for frame, row in zip((stand, *walk), top)]                                # the straw hat and the face down to the eyes
    assert (np.abs(heads[0][9:, :, :3].astype(int) - EYE).sum(-1) < 40).sum() >= 4
    assert all(np.array_equal(heads[1], other) for other in heads[2:]) and (heads[0] != heads[1]).any(-1).sum() <= 3        # a gap in the outline may be closed
    assert max(top) - min(top) <= 2


def test_five_sides_make_eight(hawker):
    record = json.loads((hawker / "set" / "set.json").read_text(encoding="utf-8"))
    size = record["frameSize"]
    stand, walk = rows_of(hawker / "set" / "stand.png", size), rows_of(hawker / "set" / "walk.png", size)
    assert record["mirrored"] is True and all(frame[..., 3].any() for frames in stand.values() for frame in frames)
    assert np.array_equal(walk["w"][1], walk["e"][1][:, ::-1]) and not walk["n"][0].any()
    assert "nothing was painted from" in " ".join(said(hawker, "join")["warnings"])
    normal = rows_of(hawker / "set" / "walk_normal.png", size)
    there = normal["e"][0][..., 3] > 0
    assert np.abs(normal["e"][0][there][:, 0].astype(int) + normal["w"][0][:, ::-1][there][:, 0] - 255).max() <= 2       # what looked right looks left now
    assert record["moves"]["walk"]["advance"]["e"][0] == 2 and record["moves"]["bow"]["events"] == {"voice": 1}
    ax, ay = record["anchor"]
    feet = [int(np.nonzero(frame[..., 3].any(1))[0][-1]) for frame in walk["e"]]
    assert ax * 2 == size[0] and max(feet) - min(feet) <= 1 and abs(max(feet) - ay) <= 5


def test_the_set_becomes_clips(hawker, tmp_path):
    done = told(run_cli([script_path(SKILL, "build_animation_clips"), "--manifest", hawker / "set" / "clips.json", "--output-dir", tmp_path / "clips"]))
    assert done["clips"]
    clips = json.loads((hawker / "set" / "clips.json").read_text(encoding="utf-8"))["clips"]
    assert clips["bow_e"]["events"] == [{"at": 1, "name": "custom:voice"}] and clips["walk_e"]["stride_px_per_frame"] == 2 and "walk_n" not in clips


def test_folders_of_two_figures_do_not_join(hawker, tmp_path):
    painted(hawker / "ask-stand", tmp_path / "other.png", tint=(.7, .9, 1.2))
    told(run_cli([SCRIPT, "read", "--ask", hawker / "ask-stand", "--painting", tmp_path / "other.png", "--output-dir", tmp_path / "other"]))
    done = run_cli([SCRIPT, "join", "--drawings", tmp_path / "other", hawker / "walk-e", "--output-dir", tmp_path / "set"])
    assert done.returncode == 1 and "one figure" in done.stderr and "their paintings can stay" in done.stderr


def test_a_face_mended_once_is_mended_in_every_step(hawker, tmp_path):
    """Dots set by hand in the standing drawing; the walk's old painting is read again against it."""
    seen = np.array(Image.open(hawker / "stand" / "drawings" / "stand_e_0.png"))
    rows, columns = np.nonzero(np.abs(seen[..., :3].astype(int) - EYE).sum(-1) * (seen[..., 3] > 0) + 999 * (seen[..., 3] == 0) < 40)
    face = rows < np.nonzero(seen[..., 3].any(1))[0][0] + 24
    x, y = int(np.median(columns[face])), int(np.median(rows[face]))
    (tmp_path / "repairs.json").write_text(json.dumps({"stand_e_0": [{"put": ["g"], "at": [x, y], "colors": {"g": "#30ff90"}}]}), encoding="utf-8")
    told(run_cli([SCRIPT, "read", "--ask", hawker / "ask-stand", "--painting", hawker / "stand.png", "--repairs", tmp_path / "repairs.json", "--output-dir", tmp_path / "stand"]))
    assert tuple(np.array(Image.open(tmp_path / "stand" / "drawings" / "stand_e_0.png"))[y, x]) == (48, 255, 144, 255)
    told(run_cli([SCRIPT, "read", "--ask", hawker / "ask-walk-e", "--painting", hawker / "walk-e.png", "--stand", tmp_path / "stand", "--output-dir", tmp_path / "walk"]))
    done = told(run_cli([SCRIPT, "join", "--drawings", tmp_path / "stand", tmp_path / "walk", "--output-dir", tmp_path / "set"]))
    walk = rows_of(tmp_path / "set" / "walk.png", done["frameSize"])
    assert all(((frame[..., :3] == (48, 255, 144)).all(-1) & (frame[..., 3] > 0)).sum() == 1 for side in ("e", "w") for frame in walk[side])
    (tmp_path / "repairs.json").write_text(json.dumps({"stand_w_0": []}), encoding="utf-8")
    done = run_cli([SCRIPT, "read", "--ask", hawker / "ask-stand", "--painting", hawker / "stand.png", "--repairs", tmp_path / "repairs.json", "--output-dir", tmp_path / "no"])
    assert done.returncode == 1 and "stand_s_0, stand_se_0" in done.stderr


def test_the_page_is_one_file(hawker):
    text = (hawker / "set" / "index.html").read_text(encoding="utf-8")
    assert not [word for word in ("{{", "/*FIGURE*/{}", "http://", "https://") if word in text] and "<title>A &amp; B</title>" in text


@pytest.mark.skipif(not os.environ.get("FORGE_BROWSER"), reason="FORGE_BROWSER names no Chrome or Edge")
def test_the_figure_walks_in_its_page(hawker, tmp_path):
    done = subprocess.run([require_node(), str(REPO_ROOT / "tests" / "js" / "page-look.cjs"), os.environ["FORGE_BROWSER"], str(hawker / "set" / "index.html"), str(tmp_path / "shot.png"),
                           "dispatchEvent(new KeyboardEvent('keydown', {key: 'ArrowRight', code: 'ArrowRight'}))"], capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert done.returncode == 0, done.stderr
    seen = json.loads(done.stdout)
    assert seen["errors"] == [] and seen["ready"] == "yes" and seen["wider"] <= 0 and seen["changed"]


def test_a_face_is_asked_for_only_where_there_is_one(hawker):
    words = (hawker / "ask-stand" / "prompt.txt").read_text(encoding="utf-8")
    assert "A face is small: clear eyes" in words and "Behind a glass, a mask or a veil only that of it shows which the words above name" in words


def test_the_command_line():
    assert_cli_help(SKILL, "eight_ways")

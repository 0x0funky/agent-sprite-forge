"""Tests for painted_motion.py: the plan and its dyed parts, every kind of sheet from the order to the drawings, the order of a move with
its feet and times, the set, and the hands. What an image model would paint is drawn here: a small guard with a staff, 57 dots tall."""
from __future__ import annotations

import hashlib
import json
import re
import shlex
import shutil
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from forge_testutils import assert_cli_help, load_script, run_cli, script_path
from made_once import made_once

SKILL = "generate2dsprite"
MOTION = load_script(SKILL, "painted_motion")
SCRIPT = script_path(SKILL, "painted_motion")
INK, SKIN, SHADE, HAIR, EYE = (22, 16, 26), (246, 204, 164), (222, 160, 120), (92, 56, 34), (20, 60, 90)
COAT, FOLD, STEEL = (236, 226, 206), (196, 180, 152), (120, 126, 140)
BOOT, FAR_BOOT = (150, 104, 60), (112, 78, 48)
NEAR, NEAR_FOLD, FAR, FAR_FOLD = (176, 64, 60), (134, 42, 46), (92, 96, 112), (66, 68, 84)            # trousers: the nearer leg, the farther one


def guard(reach=0, *, steps=(-14, 4), lifts=(0, 0), staff=26, eye=True) -> MOTION.Drawing:
    """He looks to the right: head, coat, the farther leg and the nearer one at `steps`, the nearer arm at the chest or `reach` dots
    farther out, a hand and the staff in it."""
    page = np.zeros((57, 120, 4), np.uint8)
    middle = 50

    def block(left, top, right, bottom, light, dark=None):
        page[top:bottom, middle + left:middle + right] = (*INK, 255)
        page[top + 1:bottom - 1, middle + left + 1:middle + right - 1] = (*light, 255)
        if dark:
            page[(top + bottom) // 2 + 1:bottom - 1, middle + left + 1:middle + right - 1] = (*dark, 255)
    for (light, dark, boot), step, lift in zip(((FAR, FAR_FOLD, FAR_BOOT), (NEAR, NEAR_FOLD, BOOT)), steps, lifts):
        block(step, 34, step + 8, 53 - lift, light, dark)
        block(step - 1, 50 - lift, step + 11, 57 - lift, boot)
    block(-9, 15, 9, 38, COAT, FOLD)
    block(-8, 0, 10, 16, SKIN)
    page[1:6, middle - 7:middle + 9] = (*HAIR, 255)
    page[5:12, middle - 7:middle - 3] = (*HAIR, 255)
    if eye:
        page[8:11, middle + 5:middle + 7] = (*EYE, 255)
    block(2 + reach + 8, 24, 2 + reach + 8 + staff, 27, STEEL)
    page[25, middle + reach + 11:middle + reach + 9 + staff] = (*STEEL, 255)
    block(-4, 19, 5 + reach, 27, (110, 150, 90), (78, 112, 66))                                            # the sleeve
    block(3 + reach, 21, 12 + reach, 30, SKIN, SHADE)                                                      # the hand
    rgba, left, _ = MOTION.trimmed(page)
    return MOTION.Drawing("", rgba, left - middle, 0)


def of(drawing, name="", x=0, y=0):
    return drawing._replace(name=name, x=drawing.x + x, y=y)


SPRITE = guard()
LEFT, TOP = SPRITE.x, 0                                                                                    # a place in the file = dots from the middle minus LEFT


def place(left, top, right, bottom):
    return [left - LEFT, top, right - LEFT, bottom]


PLAN = {"sprite": "guard.png", "who": "a young guard in a pale coat with a grey staff", "view": "seen from the side, facing RIGHT",
        "limbs": "the nearer leg is red, the farther one grey", "keep": "one head, two legs, one staff", "measure": place(-8, 0, 10, 16),
        "marks": {"hand": {"area": place(3, 21, 12, 30), "colors": ["#f6cca4", "#dea078"], "hand": "a bare hand closed round the staff"},
                  "sleeve": {"area": place(-4, 19, 5, 27), "colors": ["#6e965a", "#4e7042"]}},
        "moves": {"thrust": {"what": "one thrust with the staff to the RIGHT", "events": {"hit": "a3"}, "order": "sprite:6 a1:6 a2:5 a3:2 a4:9 a5:5 a6:4",
                             "keys": [f"moment {n}: the {{hand}} holds the staff" for n in range(1, 7)]}},
        "sheets": {"k": {"keys": "thrust"}, "a": {"fit": "k"}, "b": {"between": [{"from": "a1", "to": "a3", "at": .5, "say": "the {sleeve} is half stretched"}, None,
                                                                              {"from": "a6", "to": "sprite", "say": "he comes to rest"}]},
                   "m": {"mend": ["a1", "a3", "a4"], "wrong": {"a3": "the staff is broken off"}}}}
REACHES = (0, -2, 16, 16, 9, 3)


def dyed(work, drawing):
    """The drawing in the colours its dyed parts have in every order."""
    out = drawing.rgba.copy()
    for mark in work.marks.values():
        for own, signal in mark["to"].items():
            if own not in {INK}:
                part = (drawing.rgba[..., :3] == np.uint8(own)).all(-1) & (drawing.rgba[..., 3] > 0)
                if own in {SKIN, SHADE}:                                                                   # the face keeps its skin
                    part[:17] = False
                elif own in {NEAR, NEAR_FOLD, FAR, FAR_FOLD}:                                              # the legs are trousers only
                    part[:33] = False
                out[part, :3] = signal
    return drawing._replace(rgba=out)


def noisy(picture, seed=1, size=None):
    page = np.asarray(picture).astype(float) + np.random.default_rng(seed).normal(0, 4, (picture.height, picture.width, 3))
    page = Image.fromarray(page.clip(0, 255).astype(np.uint8))
    return page.resize(size, Image.Resampling.LANCZOS) if size else page


def told(done, code=0):
    assert done.returncode == code, done.stderr
    return json.loads(done.stdout) if not code else done.stderr


def tool(*words, code=0):
    return told(run_cli([SCRIPT, *words]), code)


def plan_in(folder, **more):
    folder.mkdir(parents=True, exist_ok=True)
    Image.fromarray(SPRITE.rgba, "RGBA").save(folder / "guard.png")
    (folder / "plan.json").write_text(json.dumps({**PLAN, **more}), encoding="utf-8")
    return folder / "plan.json"


def work_of(plan, move="thrust"):
    work = MOTION.Work(Path(plan))
    work.use(move)
    return work


def sheet(plan, name, truth, *, seed=1):
    """One order and the painter's answer: `truth` gives the drawing for every place."""
    folder = plan.parent
    tool("ask", "--plan", plan, "--sheet", name, "--output-dir", folder / f"ask-{name}")
    record = json.loads((folder / f"ask-{name}" / "ask.json").read_text(encoding="utf-8"))
    work = work_of(plan)
    page = MOTION.Page(record["size"], record["cell"], record["key"])
    for item, drawing in zip(record["places"], truth):
        if drawing is not None:                                                                            # a free drawing is known by its box only
            page.lay(dyed(work, drawing._replace(x=item["box"][0]) if record["kind"] == "fit" else drawing), item["origin"])
    noisy(page.picture(), seed).save(folder / f"{name}.png")
    return record, tool("read", "--plan", plan, "--ask", folder / f"ask-{name}", "--painting", folder / f"{name}.png", "--output-dir", folder / name)


def free_sheet(plan, sizes, name="keys.png", body=1.):
    """The six moments as a painter gives them: on squares of its own size, not where they were expected; `body` makes everything
    below the head larger."""
    work = work_of(plan)
    page = Image.new("RGB", (1536, 1024), MOTION.KEYS[work.key])
    for index, (reach, cell) in enumerate(zip(REACHES, sizes)):
        rgba = dyed(work, guard(reach)).rgba
        if body != 1:
            low = Image.fromarray(rgba[16:], "RGBA").resize((round(rgba.shape[1] * body), round((rgba.shape[0] - 16) * body)), Image.Resampling.NEAREST)
            head = np.zeros((16, low.width, 4), np.uint8)
            head[:, (left := (low.width - rgba.shape[1]) // 2):left + rgba.shape[1]] = rgba[:16]
            rgba = np.vstack([head, np.array(low)])
        large = Image.fromarray(rgba, "RGBA").resize((round(rgba.shape[1] * cell), round(rgba.shape[0] * cell)), Image.Resampling.NEAREST)
        page.paste(large, (50 + 500 * (index % 3), 420 + 500 * (index // 3) - large.height), large)
    noisy(page).save(plan.parent / name)
    return plan.parent / name


@pytest.fixture(scope="module")
def thrust(tmp_path_factory):
    """The move from the plan to the set: keys, fit, between, mend, join."""
    return made_once(tmp_path_factory, "painted-thrust", make_thrust)


def make_thrust(folder):
    plan, said = plan_in(folder), {}
    tool("ask", "--plan", plan, "--sheet", "k", "--output-dir", folder / "ask-k")
    said["k"] = tool("read", "--plan", plan, "--ask", folder / "ask-k", "--painting", free_sheet(plan, [5.3] * 6), "--output-dir", folder / "k")
    _, said["a"] = sheet(plan, "a", [guard(REACHES[n], staff=18 if n == 2 else 26) for n in range(6)])       # in the third drawing the staff is broken off
    record, said["b"] = sheet(plan, "b", [guard(8), guard(1)])
    said["places"] = record["places"]
    _, said["m"] = sheet(plan, "m", [guard(0), guard(16), guard(16)])
    text = json.loads(plan.read_text(encoding="utf-8"))
    text["moves"]["thrust"] |= {"order": "sprite:6 a1:6 a2:5 b1:2 m1:2 a4:9 a5:5 a6:4 b2:3", "events": {"hit": "m1"}}
    plan.write_text(json.dumps(text), encoding="utf-8")
    said["join"] = tool("join", "--plan", plan, "--move", "thrust", "--output-dir", folder / "set")
    (folder / "said.json").write_text(json.dumps(said), encoding="utf-8")


def said(folder, name):
    return json.loads((folder / "said.json").read_text(encoding="utf-8"))[name]


def cells(path):
    return np.array(Image.open(path).convert("RGBA"))


# ------------------------------------------------------------------ the plan
@pytest.mark.parametrize("wrong, words", [
    ({"who": ""}, "\"who\""), ({"key": "orange"}, "\"key\""), ({"sheets": {"k": {"keys": "jump"}}}, "no move"), ({"sheets": {"k": {"keys": "thrust", "fit": "a"}}}, "needs one of"),
    ({"marks": {"hand": {}}}, "\"area\""), ({"marks": {"hand": {"area": [0, 0, 2, 2]}}}, "nothing of this part"),
    ({"moves": {"thrust": {**PLAN["moves"]["thrust"], "marks": ["tail"]}}}, "names marks of the plan"),
    ({"moves": {"thrust": {**PLAN["moves"]["thrust"], "keys": ["the {tail} hangs"] * 6}}}, "{tail}")])
def test_a_wrong_plan_says_what_is_wrong(tmp_path, wrong, words):
    assert words in tool("ask", "--plan", plan_in(tmp_path / "plan", **wrong), "--sheet", "k", "--output-dir", tmp_path / "ask", code=1)
    assert not (tmp_path / "ask").exists()


def test_the_ground_leaves_clear_colours_for_the_parts_that_are_dyed():
    """A yellow coat: magenta lies farthest from it, but would leave too few clear colours for four dyed parts."""
    own = np.array([[255, 190, 27], [205, 122, 16], [246, 184, 145], [38, 34, 54], [234, 60, 46]])
    marks = {name: {} for name in "abcd"}
    key = MOTION.ground_for({"marks": marks, "moves": {"x": {}}}, own)
    lab = MOTION.pg.to_oklab(own)

    def fourth(ground):
        return sorted((MOTION.apart(t[:3], lab) for t in MOTION.SIGNALS.values() if MOTION.kp.lead(np.array([t]), MOTION.KEYS[ground]).max() <= 24), reverse=True)[3]
    assert fourth(key) >= max(fourth(other) for other in MOTION.KEYS) * .8
    assert MOTION.ground_for({"moves": {"x": {}}}, own) == MOTION.kp.far_key(own)                          # nothing is dyed: only the figure counts


def test_stray_colours_get_no_tone_of_their_own():
    """A red sleeve with white blossoms; its area also took two dots of a golden bell, one of brown leather and three of hair."""
    own = [((255, 250, 245), 41), ((213, 186, 208), 3), ((226, 161, 100), 2), ((161, 73, 56), 1), ((226, 71, 67), 3), ((215, 40, 59), 93), ((157, 28, 55), 13), ((120, 21, 56), 9)]
    tones, counts = np.array([c for c, _ in own], np.uint8), np.array([n for _, n in own])
    strange = MOTION.strays(tones, counts)
    assert [own[i][0] for i in np.nonzero(strange)[0]] == [(213, 186, 208), (226, 161, 100), (161, 73, 56)]     # hair, bell, leather; the lighter red is a shade of the sleeve
    leg = np.array([(97, 87, 114), (93, 82, 112), (89, 78, 110), (76, 58, 102), (70, 51, 99), (66, 47, 95), (238, 212, 158)], np.uint8)
    assert MOTION.strays(leg, np.array([70, 6, 3, 4, 207, 14, 3])).tolist() == [False] * 6 + [True]              # rare shades between two common ones stay
    assert not MOTION.strays(tones[:1], counts[:1]).any()                                                        # a part in one flat colour


def test_a_part_of_mostly_one_light_tone_does_not_turn_pale(tmp_path):
    work = work_of(plan_in(tmp_path / "plan"))
    hand, sleeve = work.marks["hand"], work.marks["sleeve"]
    assert hand["name"] != sleeve["name"] and hand["to"][SKIN] == MOTION.SIGNALS[hand["name"]][1]           # not the palest tone of its colour
    face = work.dyed[2:15, 2 - LEFT:9 - LEFT]
    assert not MOTION.tones_mask(face, hand["signal"]).any() and MOTION.tones_mask(work.dyed, hand["signal"]).sum() == hand["cells"].sum()


# ------------------------------------------------------------------ the sheets
def test_the_first_order_says_moments_and_colours(thrust):
    words, record = (thrust / "ask-k" / "prompt.txt").read_text(encoding="utf-8"), json.loads((thrust / "ask-k" / "ask.json").read_text(encoding="utf-8"))
    colour = record["marks"]["hand"].upper()
    assert all(f"moment {n}: the {colour} hand" in words for n in range(1, 7)) and PLAN["who"] in words and "{" not in words
    assert len(record["references"]) == 2 and all((thrust / "ask-k" / name).is_file() for name in record["references"])


def test_free_drawings_get_their_size(thrust):
    assert said(thrust, "k")["warnings"] == [] and said(thrust, "k")["cell"] == pytest.approx(5.3, abs=.12)


def test_a_row_that_is_drawn_smaller_is_told(tmp_path):
    plan = plan_in(tmp_path / "plan")
    tool("ask", "--plan", plan, "--sheet", "k", "--output-dir", tmp_path / "ask")
    done = tool("read", "--plan", plan, "--ask", tmp_path / "ask", "--painting", free_sheet(plan, [5.4] * 3 + [4.9] * 3), "--output-dir", tmp_path / "k")
    row = next(w for w in done["warnings"] if w.startswith("row "))
    sizes = json.loads(row[row.index("\"each\": ") + 8:])
    assert done["status"] == "warn" and len(sizes) == 3 and np.array(list(sizes.values())) == pytest.approx([5.4 if "k1" in sizes else 4.9] * 3, rel=.04)


def test_a_figure_that_grew_against_its_head_is_told(tmp_path):
    plan = plan_in(tmp_path / "plan")
    tool("ask", "--plan", plan, "--sheet", "k", "--output-dir", tmp_path / "ask")
    done = tool("read", "--plan", plan, "--ask", tmp_path / "ask", "--painting", free_sheet(plan, [5.] * 6, body=1.3), "--output-dir", tmp_path / "k")
    assert done["cell"] == pytest.approx(5, abs=.15) and "proportions" in " ".join(done["warnings"])


def test_the_rough_has_whole_dots_in_the_figures_own_colours(thrust):
    """A painter keeps to squares that go evenly into the sheet, and only when every dot of the rough is one colour."""
    work, record = work_of(thrust / "plan.json"), json.loads((thrust / "ask-a" / "ask.json").read_text(encoding="utf-8"))
    cell = record["cell"]
    assert cell in (8, 4) and all(side % cell == 0 for side in record["size"])
    page = np.array(Image.open(thrust / "ask-a" / "1-rough.png").convert("RGB"))
    dots = page.reshape(page.shape[0] // cell, cell, page.shape[1] // cell, cell, 3).transpose(0, 2, 1, 3, 4)
    assert (dots == dots[:, :, :1, :1]).all()
    colours = {tuple(int(v) for v in c) for c in np.unique(dots[:, :, 0, 0].reshape(-1, 3), axis=0)}
    assert colours <= {tuple(int(v) for v in c) for c in work.palette} | {MOTION.KEYS[work.key]}


def test_what_is_wrong_in_the_rough_is_said_with_its_drawing(tmp_path, thrust):
    sheets = {"k": {**PLAN["sheets"]["k"], "drawings": (thrust / "k").as_posix()}, "a": {"fit": "k", "wrong": {"a2": "the {hand} is there twice"}}}
    tool("ask", "--plan", plan_in(tmp_path / "plan", sheets=sheets), "--sheet", "a", "--output-dir", tmp_path / "ask")
    lines = [line for line in (tmp_path / "ask" / "prompt.txt").read_text(encoding="utf-8").splitlines() if "WRONG" in line]
    assert len(lines) == 1 and "moment 2" in lines[0] and "hand is there twice" in lines[0] and "{" not in lines[0]
    sheets["a"]["wrong"] = {"a9": "what?"}
    assert "\"wrong\"" in tool("ask", "--plan", plan_in(tmp_path / "plan", sheets=sheets), "--sheet", "a", "--output-dir", tmp_path / "no", code=1)


def test_key_drawings_may_be_put_right_roughly_before_the_fit(tmp_path, thrust):
    """The staff of the third moment is cut off by hand in the painter's own large drawing, and made longer in the first: no picture is spent."""
    def widths(folder, **more):
        plan = plan_in(tmp_path / folder, sheets={"k": {**PLAN["sheets"]["k"], "drawings": (thrust / "k").as_posix()}, "a": {"fit": "k"}}, **more)
        work = work_of(plan)
        return {d.name: d.rgba.shape[1] for d in MOTION.free_drawings(work, "a", work.plan["sheets"]["a"])}
    wide, high = Image.open(thrust / "k" / "k3.png").size
    first, _ = Image.open(thrust / "k" / "k1.png").size
    before = widths("before")
    after = widths("after", repairs={"k3": [{"erase": [wide - 53, 0, wide, high]}],
                                     "k1": {"edits": [{"grow": [0, 0, 53, 0]}, *({"line": [[first - 4, y], [first + 52, y]], "color": "#787e8c"} for y in range(130, 142))]}})
    assert {n: after[n] - before[n] for n in before} == {**{n: 0 for n in before}, "k3": -10, "k1": 10}          # 53 points at 5.3 a dot
    assert "repairs of k3: " in tool("ask", "--plan", plan_in(tmp_path / "no", sheets={"k": {**PLAN["sheets"]["k"], "drawings": (thrust / "k").as_posix()}, "a": {"fit": "k"}},
                                                              repairs={"k3": [{"wipe": [0, 0, 1, 1]}]}), "--sheet", "a", "--output-dir", tmp_path / "out", code=1)


def test_a_drawing_that_is_moved_later_takes_its_neighbours_along(tmp_path, thrust):
    """The leap is made longer while the painter still works on what lies between."""
    sheets = {**PLAN["sheets"], **{n: {**PLAN["sheets"][n], "drawings": (thrust / n).as_posix()} for n in ("k", "a")}}
    plan = plan_in(tmp_path / "plan", sheets=sheets, put={"a1": 30})
    tool("read", "--plan", plan, "--ask", thrust / "ask-b", "--painting", thrust / "b.png", "--output-dir", tmp_path / "b")
    before, after = (json.loads((folder / "drawings.json").read_text(encoding="utf-8"))["drawings"] for folder in (thrust / "b", tmp_path / "b"))
    assert after["b1"]["link"] == "a1" and {n: d["dx"] for n, d in after.items()} == {n: d["dx"] for n, d in before.items()}


def test_once_more_lays_the_read_drawings_under_the_painting(tmp_path, thrust):
    sheets = {**PLAN["sheets"], "k": {**PLAN["sheets"]["k"], "drawings": (thrust / "k").as_posix()}, "a": {"fit": "k", "wrong": {"a2": "it is there twice"}, "drawings": (thrust / "a").as_posix()}}
    plan = plan_in(tmp_path / "plan", sheets=sheets)
    tool("ask", "--plan", plan, "--sheet", "a", "--again", "--output-dir", tmp_path / "ask")
    record, work = json.loads((tmp_path / "ask" / "ask.json").read_text(encoding="utf-8")), work_of(plan)
    page = np.array(Image.open(tmp_path / "ask" / "1-rough.png").convert("RGB"))[::record["cell"], ::record["cell"]]
    for item in record["places"]:
        drawing, (column, ground) = work.drawing(item["name"]), item["origin"]
        part = page[ground - drawing.top:ground - drawing.y, column + item["box"][0]:column + item["box"][1]]
        there = drawing.rgba[..., 3] > 0
        assert (part[there] == drawing.rgba[there][:, :3]).all(), item["name"]
    assert "WRONG" not in (tmp_path / "ask" / "prompt.txt").read_text(encoding="utf-8")
    assert "--again" in tool("ask", "--plan", plan, "--sheet", "k", "--again", "--output-dir", tmp_path / "no", code=1)


def test_squares_of_another_size_are_told(tmp_path, thrust):
    """The sheet comes back right, but painted on squares a third larger than those of the order."""
    record = json.loads((thrust / "ask-a" / "ask.json").read_text(encoding="utf-8"))
    work, page = work_of(thrust / "plan.json"), MOTION.Page(record["size"], record["cell"], record["key"])
    for item, reach in zip(record["places"], REACHES):
        page.lay(dyed(work, guard(reach)._replace(x=item["box"][0])), item["origin"])
    good = page.picture()
    coarse = record["cell"] * 4 / 3
    step = [np.minimum(((np.arange(side) // coarse + .5) * coarse).astype(int), side - 1) for side in (good.height, good.width)]
    noisy(Image.fromarray(np.array(good)[step[0]][:, step[1]])).save(tmp_path / "coarse.png")
    done = tool("read", "--plan", thrust / "plan.json", "--ask", thrust / "ask-a", "--painting", tmp_path / "coarse.png", "--output-dir", tmp_path / "a")
    assert "the painter used squares of about" in " ".join(done["warnings"])
    kept = json.loads((thrust / "a" / "drawings.json").read_text(encoding="utf-8"))["squares"]
    assert kept["asked"] == record["cell"] and "used squares" not in " ".join(said(thrust, "a")["warnings"])


def test_small_squares_that_were_left_get_the_advice_to_ask_for_two_drawings(tmp_path, thrust):
    sheets = {"k": {**PLAN["sheets"]["k"], "drawings": (thrust / "k").as_posix()}, "a": {"fit": "k"}}
    plan = plan_in(tmp_path / "plan", sheets=sheets)
    for only, wanted in ((None, True), (["k1", "k3"], False)):
        plan.write_text(json.dumps({**PLAN, "sheets": {**sheets, "a": {"fit": "k", **({"only": only} if only else {})}}}), encoding="utf-8")
        folder = tmp_path / f"ask{bool(only)}"
        tool("ask", "--plan", plan, "--sheet", "a", "--size", "1024x640" if not only else "768x512", "--output-dir", folder)
        record = json.loads((folder / "ask.json").read_text(encoding="utf-8"))
        assert record["cell"] == 4 and len(record["places"]) == (2 if only else 6)
        work, page = work_of(plan), MOTION.Page(record["size"], 4, record["key"])
        for item, reach in zip(record["places"], (0, 16) if only else REACHES):
            page.lay(dyed(work, guard(reach)._replace(x=item["box"][0])), item["origin"])
        good, coarse = page.picture(), 5.5
        step = [np.minimum(((np.arange(side) // coarse + .5) * coarse).astype(int), side - 1) for side in (good.height, good.width)]
        noisy(Image.fromarray(np.array(good)[step[0]][:, step[1]])).save(tmp_path / "coarse.png")
        done = tool("read", "--plan", plan, "--ask", folder, "--painting", tmp_path / "coarse.png", "--output-dir", tmp_path / f"a{bool(only)}")
        words = next(w for w in done["warnings"] if "the painter used squares of about" in w)
        assert ("two drawings a sheet (\"only\")" in words) is wanted


def test_a_violet_that_leans_to_magenta_is_still_violet():
    """Measured on real sheets: the violet of painters goes as far as (240, 72, 240), their pink begins near (252, 96, 228)."""
    tones = {name: [tuple(t) for t in MOTION.SIGNALS[name][:4]] for name in ("violet", "pink")}
    palette = np.array([INK, *tones["violet"], *tones["pink"]])
    shaded = [(colour, tones[name][min(3, step)]) for name in tones for colour, step in MOTION.SHADED[name]]
    seen = {"violet": ((204, 84, 252), (216, 72, 240), (240, 72, 240), (228, 72, 252), (168, 24, 216), (204, 24, 204)),
            "pink": ((252, 96, 228), (252, 84, 216), (252, 72, 180), (252, 72, 204), (216, 24, 108))}
    for name, colours in seen.items():
        for colour in colours:
            dots = np.full((5, 5, 3), colour, float)
            read = MOTION.in_own_colours(dots, np.ones((5, 5), bool), palette, shaded)[0]
            assert {tuple(int(v) for v in c) for c in read[..., :3].reshape(-1, 3)} <= set(tones[name]), (name, colour)


def test_a_yellow_that_is_shaded_with_brown_is_still_yellow():
    """Measured on real sheets: the darker a painter's yellow, the browner it is."""
    tones = [tuple(t) for t in MOTION.SIGNALS["yellow"]]
    palette, shaded = np.array([INK, *tones]), [(colour, tones[step]) for colour, step in MOTION.SHADED["yellow"]]
    for colour in ((201, 157, 5), (180, 136, 5), (150, 109, 4), (120, 87, 16), (95, 65, 18)):
        read = MOTION.in_own_colours(np.full((5, 5, 3), colour, float), np.ones((5, 5), bool), palette, shaded)[0]
        assert {tuple(int(v) for v in c) for c in read[..., :3].reshape(-1, 3)} <= set(tones), colour


def test_drawings_painted_over_the_rough_are_the_drawings(thrust):
    work = work_of(thrust / "plan.json")
    assert [w.split(":")[0] for w in said(thrust, "a")["warnings"]] == ["a3"]                               # -8 dots against its rough
    for index in (0, 1, 3, 4, 5):
        found, truth = work.drawing(f"a{index + 1}"), dyed(work, guard(REACHES[index]))                    # the third one is mended below
        assert found.rgba.shape == truth.rgba.shape and (found.rgba != truth.rgba).any(-1).mean() < .01, index
        assert found.x == truth.x and found.y == 0


def test_an_empty_place_stays_empty_and_a_move_may_end_in_the_sprite(thrust):
    assert [p["name"] for p in said(thrust, "places")] == ["b1", "b2"]
    work = work_of(thrust / "plan.json")
    for name, reach in (("b1", 8), ("b2", 1)):
        assert work.drawing(name).x == guard(reach).x and np.array_equal(work.drawing(name).rgba[..., 3], guard(reach).rgba[..., 3]), name


def test_mending_takes_only_what_was_wrong(thrust):
    work = work_of(thrust / "plan.json")
    before, after = work.drawing("a3"), work.drawing("m1")
    wide = before.rgba.shape[1]
    assert said(thrust, "m")["warnings"] == [] and after.x == before.x and after.rgba.shape[1] == guard(16).rgba.shape[1] == wide + 8
    changed = np.argwhere((before.rgba != after.rgba[:, :wide]).any(-1))
    assert not len(changed) or (22 <= changed[:, 0].min() and changed[:, 0].max() <= 29 and changed[:, 1].min() >= wide - 4)      # the staff and nothing else


def test_a_small_move_is_taken_only_where_the_plan_says(tmp_path, thrust):
    small = {**PLAN["sheets"], "k": {**PLAN["sheets"]["k"], "drawings": (thrust / "k").as_posix()}, "a": {**PLAN["sheets"]["a"], "drawings": (thrust / "a").as_posix()},
             "m": {"mend": ["a4", "a5"], "wrong": {"a5": "the staff is one dot too short"}}}
    plan = plan_in(tmp_path / "plan", sheets=small)
    longer = guard(9, staff=28)
    _, done = sheet(plan, "m", [guard(16), longer])
    assert "changed nothing clearly" in " ".join(done["warnings"])
    small["m"]["area"] = {"a5": [longer.rgba.shape[1] - 8, 22, longer.rgba.shape[1], 30]}
    plan.write_text(json.dumps({**PLAN, "sheets": small}), encoding="utf-8")
    again = tool("read", "--plan", plan, "--ask", plan.parent / "ask-m", "--painting", plan.parent / "m.png", "--output-dir", plan.parent / "m2")
    assert again["warnings"] == [] and again["drawings"]["m1"]["size"][0] == longer.rgba.shape[1] and again["drawings"]["m1"]["insteadOf"] == "a5"


def test_a_repair_may_go_beyond_the_edge_and_nothing_else_moves(tmp_path, thrust):
    """The staff gets six dots at its tip, the coat five at the back: the drawing grows, its feet and all that hang on it stay."""
    done = {letter: {**PLAN["sheets"][letter], "drawings": (thrust / letter).as_posix()} for letter in "kabm"}
    names = [f"a{n}" for n in range(1, 7)] + ["b1", "b2", "m1"]
    before = {n: (d := work_of(plan_in(tmp_path / "before", sheets=done))).drawing(n) for n in names}
    wide, high = before["a1"].rgba.shape[1], before["a1"].rgba.shape[0]
    repairs = {"a1": [{"grow": [5, 0, 6, 2]}, {"line": [[5 + wide - 1, 25], [5 + wide + 5, 25]], "color": "#787e8c"}, {"line": [[0, 20], [5, 20]], "color": "#ece2ce"},
                      {"line": [[30, high], [30, high + 1]], "color": "#787e8c"}]}
    work = work_of(plan_in(tmp_path / "after", sheets=done, repairs=repairs))
    new = work.drawing("a1")
    assert new.rgba.shape[1] == wide + 11 and new.x == before["a1"].x - 5 and new.y == before["a1"].y - 2       # two dots below the ground now
    assert np.array_equal(new.rgba[:high, 5:5 + wide][:19], before["a1"].rgba[:19])
    assert {n: work.drawing(n).x for n in names[1:]} == {n: before[n].x for n in names[1:]}
    for steps, words in (([{"erase": [0, 0, 2, 2]}, {"grow": [1, 0, 0, 0]}], "stands once, as the first repair"), ([{"grow": [1, 0, -1, 0]}], "\"grow\" is ["), ([{"grow": 4}], "\"grow\" is [")):
        assert words in tool("check", "--plan", plan_in(tmp_path / "no", sheets=done, repairs={"a1": steps}), "--move", "thrust", "--order", "a1:3 a2:3", "--output-dir", tmp_path / "out", code=1)


def test_what_is_painted_after_a_repair_hangs_on_the_drawing_not_on_its_new_edge(tmp_path, thrust):
    done = {letter: {**PLAN["sheets"][letter], "drawings": (thrust / letter).as_posix()} for letter in "ka"}
    repairs = {"a1": [{"grow": [7, 0, 0, 0]}, {"line": [[0, 20], [8, 20]], "color": "#ece2ce"}]}
    plan = plan_in(tmp_path / "plan", sheets={**done, "b": PLAN["sheets"]["b"]}, repairs=repairs)
    _, answer = sheet(plan, "b", [guard(8), guard(1)])
    assert answer["warnings"] == [] and work_of(plan).drawing("b1").x == guard(8).x
    plan.write_text(json.dumps({**json.loads(plan.read_text(encoding="utf-8")), "repairs": {}}), encoding="utf-8")
    assert work_of(plan).drawing("b1").x == guard(8).x                                                       # and the same without the repair


def test_a_drawing_in_the_air_keeps_its_height(tmp_path, thrust):
    done = {letter: {**PLAN["sheets"][letter], "drawings": (thrust / letter).as_posix()} for letter in "ka"}
    plan = plan_in(tmp_path / "plan", sheets={**done, "b": PLAN["sheets"]["b"]})
    _, answer = sheet(plan, "b", [guard(8)._replace(y=9), guard(1)])
    assert answer["drawings"]["b1"]["aboveGround"] == 9 and answer["drawings"]["b2"]["aboveGround"] == 0 and answer["warnings"] == []
    assert work_of(plan).drawing("b1").y == 9


def test_what_hangs_under_the_ground_is_told_at_once(tmp_path, thrust):
    done = {letter: {**PLAN["sheets"][letter], "drawings": (thrust / letter).as_posix()} for letter in "ka"}
    plan = plan_in(tmp_path / "plan", sheets={**done, "b": PLAN["sheets"]["b"]})
    _, answer = sheet(plan, "b", [guard(8)._replace(y=-4), guard(1)])
    assert answer["drawings"]["b1"]["aboveGround"] == -4 and [w[:3] for w in answer["warnings"]] == ["b1:"] and "4 dots under the ground" in answer["warnings"][0]


def test_an_order_says_how_far_once():
    assert MOTION.moment({"say": "the knee is up", "at": .5}) == "halfway: the knee is up"
    assert MOTION.moment({"say": "Halfway into the crouch the knee is up"}) == "Halfway into the crouch the knee is up"
    assert MOTION.moment({"say": "halfway up", "at": .25}).startswith("a quarter of the way, still closer to BEFORE: halfway up")       # that is something else


def test_sentences_that_speak_of_a_picture_are_told(tmp_path):
    """The same sentences go with other pictures on the next sheet."""
    keys = [*PLAN["moves"]["thrust"]["keys"][:5], "he stands again as in the first picture"]
    plan = plan_in(tmp_path / "plan", moves={"thrust": {**PLAN["moves"]["thrust"], "keys": keys}})
    done = tool("ask", "--plan", plan, "--sheet", "k", "--output-dir", tmp_path / "ask")
    assert done["status"] == "warn" and done["warnings"][0].startswith("sentence 6 ")
    text = json.loads(plan.read_text(encoding="utf-8"))
    del text["measure"]
    plan.write_text(json.dumps(text), encoding="utf-8")
    assert "\"measure\"" in tool("ask", "--plan", plan, "--sheet", "k", "--output-dir", tmp_path / "no", code=1)                # before the painting, not after it


def test_a_dye_the_figure_wears_itself_is_told(tmp_path):
    """The guard has red trousers: a red glove would be one of them for the painter."""
    marks = {**PLAN["marks"], "hand": {**PLAN["marks"]["hand"], "signal": "red"}}
    done = tool("ask", "--plan", plan_in(tmp_path / "red", marks=marks), "--sheet", "k", "--output-dir", tmp_path / "ask-red")
    assert done["status"] == "warn" and "the dye of 'hand' is RED" in done["warnings"][0]
    assert tool("ask", "--plan", plan_in(tmp_path / "own"), "--sheet", "k", "--output-dir", tmp_path / "ask-own")["status"] == "ok"


def test_a_part_as_dark_as_the_outline_is_told(tmp_path):
    """Half of the sleeve is nearly black: it would count as line and keep its colour."""
    marks = {"sleeve": {"area": PLAN["marks"]["sleeve"]["area"]}}
    moves = {"thrust": {**PLAN["moves"]["thrust"], "keys": ["the {sleeve} is stretched"] * 6}}
    said_of = {}
    for name, colours in (("plain", None), ("named", ["#6e965a", "#1e2c1a"])):
        plan = plan_in(tmp_path / name, marks={"sleeve": {**marks["sleeve"], **({"colors": colours} if colours else {})}}, moves=moves)
        dark = SPRITE.rgba.copy()
        dark[(dark[..., :3] == np.uint8((78, 112, 66))).all(-1), :3] = (30, 44, 26)
        dark[(dark[..., :3] == np.uint8((110, 150, 90))).all(-1) & (np.arange(len(dark))[:, None] == 23), :3] = (30, 44, 26)
        Image.fromarray(dark, "RGBA").save(plan.parent / "guard.png")
        said_of[name] = tool("ask", "--plan", plan, "--sheet", "k", "--output-dir", tmp_path / f"ask-{name}")["warnings"]
    assert len(said_of["plain"]) == 1 and "in the area of 'sleeve' are dyed" in said_of["plain"][0] and "\"colors\"" in said_of["plain"][0] and said_of["named"] == []


def test_a_glove_ends_at_the_wrist(tmp_path):
    hand, sleeve = PLAN["marks"]["hand"], PLAN["marks"]["sleeve"]
    for number, (marks, inside, outside) in enumerate((({"hand": hand}, "from the wrist on", "grows out of the body"), ({"sleeve": sleeve}, "from where it grows out of the body to its end", "wrist"),
                                                       ({"hand": hand, "sleeve": sleeve}, "to its end, a glove from the wrist on", "...."))):
        words = work_of(plan_in(tmp_path / str(number), marks=marks, moves={"thrust": {"what": "a thrust"}})).rules()
        assert inside in words and outside not in words


# ------------------------------------------------------------------ order, feet, set
def test_the_other_foot_is_not_the_foot_that_stood():
    """She comes down on the front foot; in the next drawing the back foot looks more like it, but then the body would leap ahead."""
    first, second = guard(steps=(-14, 4), lifts=(9, 0)), guard(steps=(-30, 12), lifts=(0, 9))
    for drawing in (first, second):                                                                        # both boots alike
        drawing.rgba[(drawing.rgba[..., :3] == np.uint8(FAR_BOOT)).all(-1), :3] = BOOT
    second.rgba[-4:, -30 - second.x + 3:-30 - second.x + 7, :3] = SKIN                                       # nearly the same foot
    shift, alike = MOTION.feet_shift(first, second)
    assert alike < .4, (shift, alike)
    second = guard(steps=(-8, 12), lifts=(0, 9))
    second.rgba[(second.rgba[..., :3] == np.uint8(FAR_BOOT)).all(-1), :3] = BOOT
    second.rgba[-4:, -8 - second.x + 3:-8 - second.x + 7, :3] = SKIN
    assert MOTION.feet_shift(first, second)[0] == 12 and MOTION.feet_shift(first, second)[1] >= .4           # a small step is one


def heavy(drawing, left):
    """The same guard with something heavy far out on one side: it moves the weight of the picture, not his feet. Both boots alike."""
    rows, columns = drawing.rgba.shape[:2]
    page = np.zeros((rows, columns + 80, 4), np.uint8)
    page[:, 40:-40] = drawing.rgba
    page[4:24, slice(4, 36) if left else slice(-36, -4)] = (*STEEL, 255)
    page[(page[..., :3] == np.uint8(FAR_BOOT)).all(-1), :3] = BOOT
    return drawing._replace(rgba=page, x=drawing.x - 40)


def test_a_swung_weight_does_not_put_the_feet_elsewhere():
    """The front boot lies just where the back one stood before, and both look the same; the drawings before and after say where he stands."""
    before, between, after = heavy(guard(), True), of(heavy(guard(), False), x=-18), heavy(guard(16), False)
    assert MOTION.feet_shift(before, between, 14)[0] != 18
    assert MOTION.held_stance(before, between, after) == 18 and MOTION.held_stance(before, of(between, x=18), after) == 0
    assert MOTION.held_stance(before, between, of(after, x=9)) is None                                       # he goes on: nothing is known
    assert MOTION.held_stance(before, heavy(guard(steps=(-24, 4)), False), after) is None                    # his feet are farther apart


def test_a_drawing_between_two_that_stand_stands_there_too(tmp_path, thrust):
    done = {letter: {**PLAN["sheets"][letter], "drawings": (thrust / letter).as_posix()} for letter in "ka"}
    plan = plan_in(tmp_path / "plan", sheets={**done, "b": PLAN["sheets"]["b"]})
    _, answer = sheet(plan, "b", [of(guard(8), x=18), guard(1)])                                             # painters shift a figure to make room for a long thing
    assert answer["drawings"]["b1"]["placedBy"] == "both feet" and answer["warnings"] == [] and work_of(plan).drawing("b1").x == guard(8).x


def with_drawings(tmp_path, drawings, order, dyes=PLAN["marks"], **move):
    """A plan whose sheet a was read already: the drawings lie there as `read` writes them."""
    plan = plan_in(tmp_path / "plan", marks=dyes, sheets={"k": {"keys": "thrust"}, "a": {"fit": "k"}}, moves={"thrust": {**PLAN["moves"]["thrust"], "order": order, "events": {}, **move}})
    work, folder = work_of(plan), plan.parent / "a"
    folder.mkdir()
    record = {}
    for number, drawing in enumerate(drawings, 1):
        Image.fromarray(dyed(work, drawing).rgba, "RGBA").save(folder / f"a{number}.png")
        record[f"a{number}"] = {"file": f"a{number}.png", "dx": drawing.x, "y": drawing.y}
    (folder / "drawings.json").write_text(json.dumps({"schema": MOTION.DRAWINGS_SCHEMA, "sheet": "a", "kind": "fit", "drawings": record}), encoding="utf-8")
    return plan


def test_check_tells_a_trembling_hand_and_a_sliding_foot(tmp_path):
    plan = with_drawings(tmp_path, [guard(0), guard(8), guard(0), of(guard(0), x=5)], "a1:3 a2:2 a3:3 a4:3")
    words = " ".join(tool("check", "--plan", plan, "--move", "thrust", "--output-dir", tmp_path / "check")["warnings"])
    assert "a2: the hand goes" in words and "a3 > a4: the standing foot slides by +5" in words and "\"put\": {\"a4\": -5}" in words
    assert (tmp_path / "check" / "all.png").is_file() and (tmp_path / "check" / "mark-1.png").is_file()


def test_check_brings_back_a_drawing_that_stands_elsewhere(tmp_path):
    plan = with_drawings(tmp_path, [guard(0), of(guard(2), x=-18), guard(0)], "a1:3 a2:3 a3:3")
    text = json.loads(plan.read_text(encoding="utf-8"))
    for put, wanted in (({}, "18"), ({"a2": -2}, "18")):                                                    # the number to write, whatever stands there now
        plan.write_text(json.dumps({**text, "put": put}), encoding="utf-8")
        words = [w for w in tool("check", "--plan", plan, "--move", "thrust", "--output-dir", tmp_path / f"check{len(put)}")["warnings"] if "both feet" in w]
        assert len(words) == 1 and f"{18 - put.get('a2', 0)} dots left of where they stand in a1 and a3" in words[0] and f"\"put\": {{\"a2\": {wanted}}}" in words[0]


def test_check_says_who_goes_along_when_a_drawing_is_moved(tmp_path):
    plan = with_drawings(tmp_path, [guard(0), of(guard(0), x=5), guard(0), guard(0)], "a1:3 a2:3 a3:3 a4:3")
    path = plan.parent / "a" / "drawings.json"
    record = json.loads(path.read_text(encoding="utf-8"))
    for name, before in (("a3", "a2"), ("a4", "a3")):
        record["drawings"][name] |= {"link": before, "dx": 0, "edge": 0}
    path.write_text(json.dumps(record), encoding="utf-8")
    words = [w for w in tool("check", "--plan", plan, "--move", "thrust", "--output-dir", tmp_path / "check")["warnings"] if w.startswith("a1 > a2")]
    assert len(words) == 1 and "\"put\": {\"a2\": -5}, with a3, a4 that hang on it," in words[0]
    drawn = json.loads((tmp_path / "check" / "check.json").read_text(encoding="utf-8"))["drawings"]
    assert [d["hangsOn"] for d in (drawn if isinstance(drawn, list) else drawn.values())] == ["sprite", "sprite", "a2", "a3"]


def test_a_slide_into_the_finished_sprite_moves_what_comes_before(tmp_path):
    """The sprite cannot give way."""
    plan = with_drawings(tmp_path, [guard(0), of(guard(0), x=5)], "a1:3 a2:3 sprite:3")
    words = [w for w in tool("check", "--plan", plan, "--move", "thrust", "--output-dir", tmp_path / "check")["warnings"] if w.startswith("a2 > sprite")]
    assert len(words) == 1 and "\"put\": {\"a2\": -5}" in words[0]


def test_a_step_with_one_foot_is_no_slide(tmp_path):
    plan = with_drawings(tmp_path, [guard(0), guard(0, steps=(-20, 4)), guard(0, steps=(-20, 4))], "a1:4 a2:4 a3:4")
    assert not [w for w in tool("check", "--plan", plan, "--move", "thrust", "--output-dir", tmp_path / "check")["warnings"] if "slides" in w]


def test_the_set_has_its_own_colours_times_and_events(thrust):
    done, motion = said(thrust, "join"), json.loads((thrust / "set" / "motion.json").read_text(encoding="utf-8"))
    assert done["warnings"] == [] and motion["drawings"][0] == "sprite" and motion["ticks"] == [6, 6, 5, 2, 2, 9, 5, 4, 3] and motion["events"] == {"hit": 4}
    assert {name: ref["sha256"] for name, ref in motion["paintings"].items()} == {name: hashlib.sha256((thrust / f"{name}.png").read_bytes()).hexdigest() for name in "abm"}
    work = work_of(thrust / "plan.json")
    signals = {tuple(tone) for mark in work.marks.values() for tone in mark["signal"]}
    frames = [cells(path) for path in sorted((thrust / "set" / "clean").glob("*.png"))]
    assert len(frames) == 9 and not [1 for frame in frames if signals & {tuple(int(v) for v in c) for c in np.unique(frame[frame[..., 3] > 0][:, :3], axis=0)}]
    ax, ay = motion["anchor"]
    assert all(frame[ay - 1, :, 3].any() and not frame[ay:, :, 3].any() for frame in frames)
    with Image.open(thrust / "set" / "look.webp") as look:                                                  # the move beside the standing sprite
        assert look.n_frames >= 8 and look.width > 3 * (frames[0].shape[1] + SPRITE.rgba.shape[1])


def test_the_accepted_sprite_stays_dot_by_dot(tmp_path):
    """Its sleeve has six tones; the dye has fewer. In the set the finished sprite is the finished sprite."""
    sprite = SPRITE.rgba.copy()
    left, top, right, bottom = place(-4, 19, 5, 27)
    for step in range(4):
        sprite[top + 2 + step, left + 2:right - 2, :3] = (100 + 14 * step, 140 + 14 * step, 80 + 14 * step)
    plan = plan_in(tmp_path / "plan", marks={"hand": PLAN["marks"]["hand"], "sleeve": {"area": PLAN["marks"]["sleeve"]["area"]}},
                   sheets={"k": {"keys": "thrust"}}, moves={"thrust": {**PLAN["moves"]["thrust"], "order": "sprite:4 sprite:4", "events": {}}})
    Image.fromarray(sprite, "RGBA").save(plan.parent / "guard.png")
    work = work_of(plan)
    assert (MOTION.undyed(work.dyed, work.marks, work.own) != sprite).any()                                  # what the way through the dye would do to it
    tool("join", "--plan", plan, "--move", "thrust", "--output-dir", tmp_path / "set")
    for path in (tmp_path / "set" / "clean").glob("*.png"):
        assert np.array_equal(MOTION.trimmed(cells(path))[0], sprite)
    assert "no hand was found" in tool("hands", "--plan", plan, "--set", tmp_path / "set", "--output-dir", tmp_path / "ask", code=1)      # and its hands are painted already


def test_a_dot_where_dye_and_outline_mixed_goes_a_real_one_stays(tmp_path):
    """The painter's edge between a dyed sleeve and its dark line is sometimes read as a third colour, one dot here and there."""
    work = work_of(plan_in(tmp_path))
    drawing, mark = dyed(work, SPRITE).rgba, work.marks["sleeve"]
    lab = MOTION.pg.to_oklab(np.array([mark["signal"][1]]))[0]
    turned = np.radians(45)                                                                                 # as brown beside a red leg
    a, b = lab[1] * np.cos(turned) - lab[2] * np.sin(turned), lab[1] * np.sin(turned) + lab[2] * np.cos(turned)
    mixed = MOTION.pg.from_oklab(np.array([[.55, a * .55, b * .55]]))[0].round().clip(0, 255).astype(np.uint8)
    left, top, right, bottom = place(-4, 19, 5, 27)
    drawing[top + 1, left + 3, :3] = mixed                                                                  # in the upper edge of the sleeve
    drawing[45, 4 - LEFT + 3, :3] = mixed                                                                   # on the trousers: whatever it is, not the dye of a sleeve
    out = MOTION.undyed(drawing, work.marks, work.own)
    assert tuple(out[top + 1, left + 3, :3]) in {(110, 150, 90), (78, 112, 66), INK}
    assert (out[45, 4 - LEFT + 3, :3] == mixed).all()
    assert (out != SPRITE.rgba).any(-1).sum() <= 2


def test_dye_far_from_its_part_becomes_a_colour_of_the_figure(tmp_path):
    """Painters give a boot the blue of the sleeve, or set one dot of it into the hair; a golden buckle beside a yellow sleeve is real."""
    marks = {**PLAN["marks"], "sleeve": {**PLAN["marks"]["sleeve"], "signal": "blue"}}
    work, navy = work_of(plan_in(tmp_path / "blue", marks=marks)), (52, 84, 170)
    drawing, signal = dyed(work, SPRITE).rgba, work.marks["sleeve"]["signal"]
    boot = (slice(52, 54), slice(place(6, 0, 0, 0)[0], place(11, 0, 0, 0)[0]))
    hair = (3, place(0, 0, 0, 0)[0])
    drawing[boot][..., :3] = signal[-1]
    drawing[(*hair, slice(0, 3))] = signal[0]
    out = MOTION.undyed(drawing, work.marks, np.concatenate([work.own, [navy]]))
    assert {tuple(c) for c in out[boot][..., :3].reshape(-1, 3).tolist()} == {navy}                         # its own dark blue, not the green of the sleeve
    assert tuple(out[hair][:3]) == HAIR                                                                     # nothing in the figure is like it: what lies round it
    assert MOTION.like_it(signal[-1], np.array([INK, SKIN, HAIR, NEAR])) is None and MOTION.like_it(signal[-1], np.array([SKIN, navy])) == navy

    marks = {**PLAN["marks"], "sleeve": {**PLAN["marks"]["sleeve"], "signal": "yellow"}}
    work, gold = work_of(plan_in(tmp_path / "yellow", marks=marks)), (226, 161, 60)
    drawing = dyed(work, SPRITE).rgba
    buckle = (slice(28, 30), slice(place(-2, 0, 0, 0)[0], place(1, 0, 0, 0)[0]))
    drawing[buckle][..., :3] = gold
    out = MOTION.undyed(drawing, work.marks, np.concatenate([work.own, [gold]]))
    assert (out[buckle][..., :3] == np.uint8(gold)).all()
    left, top, right, bottom = place(-4, 19, 5, 27)                                                         # beside the sleeve: two dots of its orange light, two of a wrist
    drawing[top + 2:top + 4, left, :3], drawing[bottom - 1, left + 2:left + 4, :3] = (214, 150, 62), SHADE
    out = MOTION.undyed(drawing, work.marks, np.concatenate([work.own, [gold]]))
    assert {tuple(c) for c in out[top + 2:top + 4, left, :3].tolist()} <= {(110, 150, 90), (78, 112, 66), INK}
    assert (out[bottom - 1, left + 2:left + 4, :3] == np.uint8(SHADE)).all()


def test_drawings_dyed_before_a_change_keep_their_meaning(thrust, tmp_path):
    """The "area" of a part is corrected, or this tool gives its tones other places: drawings of before are read as they were meant."""
    work = work_of(thrust / "plan.json")
    for folder in ("ask-b/ask.json", "b/drawings.json"):
        assert json.loads((thrust / folder).read_text(encoding="utf-8"))["dyes"] == work.dyes()
    now, mark = dyed(work, SPRITE).rgba, work.marks["sleeve"]
    before = {tuple(tone): list(own) for tone, own in zip(mark["signal"], reversed(mark["back"]))}          # as if light had stood for dark
    turned = now.copy()
    for tone, own in zip(mark["signal"], mark["back"]):
        other = next(t for t, o in before.items() if tuple(o) == own)
        turned[(now[..., :3] == np.uint8(tone)).all(-1) & (now[..., 3] > 0), :3] = other
    assert (turned != now).any() and mark["back"][0] != mark["back"][-1]
    back = work.as_now(turned, {"sleeve": [[list(t), o] for t, o in before.items()], "a part of another plan": [[[1, 2, 3], [4, 5, 6]]]})
    assert (MOTION.undyed(back, work.marks, work.own) == MOTION.undyed(now, work.marks, work.own)).all()
    assert (work.as_now(now, work.dyes()) == now).all() and (work.as_now(now, None) == now).all()


def test_the_set_goes_into_a_game(thrust, tmp_path):
    clips = told(run_cli([script_path(SKILL, "build_animation_clips"), "--manifest", thrust / "set" / "clips.json", "--output-dir", tmp_path / "clips"]))
    assert clips["clips"]
    told(run_cli([script_path("video2dsprite", "pixel_motion"), "poses", "--from", f"thrust={(thrust / 'set').as_posix()}", "--output-dir", tmp_path / "poses"]))
    assert list((tmp_path / "poses").rglob("*.png"))


def test_an_order_needs_known_drawings(thrust, tmp_path):
    text = json.loads((thrust / "plan.json").read_text(encoding="utf-8"))
    for order, words in (("a1:3 z4:2", "no sheet 'z'"), ("a1:3 a9:2", "has no drawing a9"), ("a1:x a2:2", "whole ticks"), ("a1:3", "at least two")):
        plan = thrust / "other.json"
        plan.write_text(json.dumps({**text, "moves": {"thrust": {**text["moves"]["thrust"], "order": order, "events": {}}}}), encoding="utf-8")
        assert words in tool("join", "--plan", plan, "--move", "thrust", "--output-dir", tmp_path / "no", code=1)


# ------------------------------------------------------------------ a loop with dyed legs
LEGS = {"farther leg": {"area": place(-15, 34, -3, 57), "colors": ["#5c6070", "#424454", "#704e30"]}, "nearer leg": {"area": place(3, 34, 15, 57), "colors": ["#b0403c", "#862a2e", "#96683c"]}}


def test_standing_legs_lean_until_the_feet_go_back_evenly(tmp_path):
    """Eight steps; a painter's feet are never quite even: some stand three dots too far in front or behind."""
    drawings, uneven = [], (0, 3, -2, 0, 1, -3, 2, 0)
    for index in range(8):
        steps, lifts = [], []
        for phase in (4, 0):
            at = (index + phase) % 8
            steps.append(12 - 6 * at + (uneven[index] if 0 < at < 4 else 0) if at <= 4 else -12 + 8 * (at - 4))
            lifts.append(0 if at <= 4 else 5)
        drawings.append(guard(0, steps=tuple(steps), lifts=tuple(lifts)))
    plan = with_drawings(tmp_path, drawings, " ".join(f"a{n}" for n in range(1, 9)), {**PLAN["marks"], **LEGS}, what="he walks", loop=True, beat=4,
                         legs=["farther leg", "nearer leg"], lean=.12, marks=list(LEGS))
    done = tool("join", "--plan", plan, "--move", "thrust", "--output-dir", tmp_path / "set")
    assert done["slip"] <= 1.5 and done["speed"] == pytest.approx(1.5, abs=.2) and all(2 <= t <= 5 for t in done["ticks"])
    motion = json.loads((tmp_path / "set" / "motion.json").read_text(encoding="utf-8"))
    assert motion["loop"] is True and motion["feet"]["leaned"]


# ------------------------------------------------------------------ hands
def test_painted_hands_stay_inside_the_glove(thrust, tmp_path):
    plan, folder = thrust / "plan.json", tmp_path
    asked = tool("hands", "--plan", plan, "--set", thrust / "set", "--output-dir", folder / "ask")
    assert "--set" in asked["next"] and "--output-dir" in asked["next"] and "1-hands.png" in asked["next"]
    ask = json.loads((folder / "ask" / "ask.json").read_text(encoding="utf-8"))
    page = np.array(Image.open(folder / "ask" / "1-hands.png").convert("RGB"))
    work, zoom, side = work_of(plan), ask["zoom"], ask["side"]
    clean = [cells(path) for path in sorted((thrust / "set" / "clean").glob("*.png"))]
    bare = [index for index, frame in enumerate(clean) if (frame != clean[0]).any()]                       # what is the finished sprite dot by dot has its hands
    assert len(bare) >= 7 and [spot["drawing"] for spot in ask["sheets"][0]] == bare
    assert "a bare hand closed round the staff" in (folder / "ask" / "prompt-1.txt").read_text(encoding="utf-8")
    glove = np.zeros(page.shape[:2], bool)
    for tone in work.marks["hand"]["signal"]:
        glove |= (page == np.uint8(tone)).all(-1)
    page[glove] = SKIN
    squares = np.arange(page.shape[0]) // zoom % 3 == 0
    page[glove & squares[:, None]] = SHADE                                                                 # fingers: darker lines
    page[:zoom * 2, :zoom * 2] = (255, 0, 0)                                                               # and a blot beside the hand
    shifted = np.roll(page, (4, -4), (0, 1))
    noisy(Image.fromarray(shifted), 3).save(folder / "hands.png")
    done = tool("read", "--plan", plan, "--ask", folder / "ask", "--set", thrust / "set", "--painting", folder / "hands.png", "--output-dir", folder / "set")
    assert done["hands"] == len(bare) and done["warnings"] == [] and done["changed"] > 40
    for index, (old, new, coloured) in enumerate(zip(*(sorted((base / kind).glob("*.png")) for base, kind in ((thrust / "set", "clean"), (folder / "set", "clean"), (thrust / "set", "dyed"))))):
        differs = (cells(old) != cells(new)).any(-1)
        assert differs.any() == (index in bare)
        assert not (differs & ~MOTION.tones_mask(cells(coloured), work.marks["hand"]["signal"])).any()
        assert {tuple(int(v) for v in c) for c in np.unique(cells(new)[differs][:, :3], axis=0)} <= {SKIN, SHADE}
    assert json.loads((folder / "set" / "motion.json").read_text(encoding="utf-8"))["handsPainted"] == len(bare) and side >= 13


def test_every_verb_says_what_comes_next(thrust, tmp_path):
    """`next` can be run as it stands: the scripts with their places, the files with theirs."""
    plan, own = thrust / "plan.json", f'python "{Path(SCRIPT).resolve().as_posix()}"'
    shutil.copytree(thrust, tmp_path / "work", ignore=shutil.ignore_patterns("set*"))
    begun = tmp_path / "work" / "plan.json"
    (spaced := tmp_path / "my game").mkdir()
    shutil.rmtree(begun.parent / "b")
    asked = tool("ask", "--plan", plan, "--sheet", "k", "--output-dir", tmp_path / "ask")["next"]
    media = re.match(r'python "(.+?route_media\.py)" image ', asked)
    assert media and Path(media[1]).is_file() and f"then {own} read --plan {plan.as_posix()}" in asked
    assert str(tmp_path) not in (tmp_path / "ask" / "ask.json").read_text(encoding="utf-8").split('"next"')[1]              # a file of the project names no folder of this computer
    keys = tool("read", "--plan", begun, "--ask", begun.parent / "ask-k", "--painting", begun.parent / "keys.png", "--output-dir", tmp_path / "k")["next"]
    assert "every hand up its own arm" in keys and f"{own} ask --plan {begun.as_posix()} --sheet b " in keys                # sheet a is read already
    last = tool("read", "--plan", plan, "--ask", thrust / "ask-m", "--painting", thrust / "m.png", "--output-dir", tmp_path / "m")["next"]
    assert f"{own} check --plan {plan.as_posix()} --move thrust --output-dir" in last
    checked = tool("check", "--plan", plan, "--move", "thrust", "--output-dir", tmp_path / "check")["next"]
    assert f"{own} join --plan {plan.as_posix()} --move thrust" in checked and "write this order" not in checked
    assert "write this order into the plan" in tool("check", "--plan", plan, "--move", "thrust", "--order", "a1:3 a2:3", "--output-dir", tmp_path / "check-2")["next"]
    shutil.copytree(thrust, spaced / "work")                                                                                 # and with a space in its path
    checked = tool("check", "--plan", spaced / "work" / "plan.json", "--move", "thrust", "--output-dir", spaced / "check")["next"]
    words = shlex.split(checked.split("then ")[-1].replace("<a new folder>", f'"{(spaced / "again").as_posix()}"'))
    assert words[0] == "python" and told(run_cli(words[1:]))["drawings"] == 9 and (spaced / "again" / "clips.json").is_file()
    joined = tool("join", "--plan", plan, "--move", "thrust", "--output-dir", tmp_path / "set")["next"]
    assert f"{own} hands --plan {plan.as_posix()} --set {(tmp_path / 'set').as_posix()} --output-dir" in joined


def test_a_plan_without_an_order_or_hands_gets_a_next_step_too(tmp_path):
    no_hand = {name: {k: v for k, v in mark.items() if k != "hand"} for name, mark in PLAN["marks"].items()}
    plan = with_drawings(tmp_path, [guard(), guard(4)], "a1:4 a2:4", no_hand)
    assert "hands --plan" not in tool("join", "--plan", plan, "--move", "thrust", "--output-dir", tmp_path / "set")["next"]
    wanted = json.loads(plan.read_text(encoding="utf-8"))
    del wanted["moves"]["thrust"]["order"]
    plan.write_text(json.dumps(wanted), encoding="utf-8")
    assert '--move thrust --order "a1 a2" --output-dir' in MOTION.after_read(work_of(plan), "a", plan, ["a1", "a2"])
    wanted["sheets"]["z"] = {"between": [{"from": "a1"}]}                                                                     # begun, not finished
    plan.write_text(json.dumps(wanted), encoding="utf-8")
    assert "check --plan" in MOTION.after_read(work_of(plan), "a", plan, ["a1", "a2"])


def test_a_figure_that_breathes_stays_in_the_stance_of_the_sprite(tmp_path):
    small = {**PLAN["moves"]["thrust"], "what": "he stands and breathes", "small": "the head sinks only by the distance from the eye to the chin."}
    plan = plan_in(tmp_path / "plan", moves={"thrust": small})
    tool("ask", "--plan", plan, "--sheet", "k", "--output-dir", tmp_path / "ask")
    said = (tmp_path / "ask" / "prompt.txt").read_text(encoding="utf-8")
    assert "And it is the stance" in said and "THE MOVEMENT IS SMALL: the head sinks only by the distance from the eye to the chin. But the whole body" in said
    assert "a pose of its own" not in said and "silhouettes" not in said
    tool("ask", "--plan", plan_in(tmp_path / "wide"), "--sheet", "k", "--output-dir", tmp_path / "ask-2")
    said = (tmp_path / "ask-2" / "prompt.txt").read_text(encoding="utf-8")
    assert "every drawing has a pose of its own" in said and "Clear strong silhouettes" in said and "SMALL" not in said
    for wrong in (True, "", 3):
        plan = plan_in(tmp_path / "plan", moves={"thrust": {**small, "small": wrong}})
        assert '"small" says how far the figure moves' in tool("ask", "--plan", plan, "--sheet", "k", "--output-dir", tmp_path / "no", code=1)


def tall(rows, wide):
    page = np.zeros((rows, wide, 4), np.uint8)
    page[:, :] = (*INK, 255)
    page[1:-1, 1:-1] = (*COAT, 255)
    page[1:rows // 6, 1:-1] = (*SKIN, 255)
    return page


@pytest.mark.parametrize("rows, wide, cell", [(100, 60, 4), (190, 170, 2), (140, 100, 3), (560, 300, 0)])
def test_a_tall_figure_gets_its_free_drawings_too(tmp_path, rows, wide, cell):
    plan = plan_in(tmp_path / "plan", marks={}, measure=[0, 0, wide, rows // 6], moves={"thrust": {**PLAN["moves"]["thrust"], "keys": ["he breathes"] * 6}})
    Image.fromarray(tall(rows, wide), "RGBA").save(plan.parent / "guard.png")
    if not cell:
        assert "do not fit on one sheet; say the move in fewer sentences" in tool("ask", "--plan", plan, "--sheet", "k", "--output-dir", tmp_path / "ask", code=1)
        return
    assert tool("ask", "--plan", plan, "--sheet", "k", "--output-dir", tmp_path / "ask")["cell"] == cell
    with Image.open(tmp_path / "ask" / "2-size.png") as opened:
        page = np.array(opened.convert("RGB")).astype(int)
    figure = np.abs(page - page[0, 0]).sum(-1) > 60
    assert np.nonzero(figure.any(1))[0].size == rows * cell and np.nonzero(figure.any(0))[0].size == wide * cell
    with Image.open(tmp_path / "ask" / "1-sprite.png") as opened:
        assert max(opened.size) <= 1024


def test_the_command_line():
    assert_cli_help(SKILL, "painted_motion")


def _numbered_drawings(folder, names=("frame_100.png", "frame_999.png", "frame_1000.png")):
    """Drawings whose red says where they stand: 1, 2, 3 in the order of their numbers."""
    folder.mkdir(parents=True, exist_ok=True)
    for value, name in enumerate(names, 1):
        page = np.zeros((6, 4, 4), np.uint8)
        page[1:6, 1:3] = (value, 0, 0, 255)
        Image.fromarray(page, "RGBA").save(folder / name)


def test_hands_reads_a_set_in_number_order_past_999(tmp_path):
    for part in ("clean", "dyed"):
        _numbered_drawings(tmp_path / "set" / part)
    (tmp_path / "set" / "motion.json").write_text(json.dumps({"schema": MOTION.SET_SCHEMA}), encoding="utf-8")
    _, clean, dyed = MOTION.load_set(tmp_path / "set")
    assert [int(frame[3, 1, 0]) for frame in clean] == [int(frame[3, 1, 0]) for frame in dyed] == [1, 2, 3]

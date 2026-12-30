"""Tests for living_idle.py: the parts of a sprite, the painted body under its own head and feet, loose ends, lids, figures of stiff
pieces, and how much of a set moves. What an image model would paint is drawn here: a small traveller of 60 rows and a golem of blocks."""
from __future__ import annotations

import json
import uuid

import numpy as np
import pytest
from PIL import Image

from forge_testutils import assert_cli_help, load_script, run_cli, script_path
from made_once import made_once

SKILL = "generate2dsprite"
IDLE = load_script(SKILL, "living_idle")
SCRIPT = script_path(SKILL, "living_idle")
INK, SKIN, SHADE, HAIR, EYE = (22, 16, 26), (246, 204, 164), (222, 160, 120), (176, 92, 34), (90, 150, 190)
COAT, FOLD, HOSE, BOOT, SCARF, SCARF_DEEP = (70, 84, 140), (48, 56, 104), (150, 130, 120), (132, 92, 60), (226, 60, 56), (150, 30, 40)
STONE, STONE_DEEP, MOSS = (150, 144, 140), (112, 104, 104), (120, 140, 60)
FEET, GROUND = 40, 62                                                        # the middle of his feet and the row under them, in the file


def block(page, left, top, right, bottom, light, dark=None):
    page[top:bottom, left:right] = (*INK, 255)
    page[top + 1:bottom - 1, left + 1:right - 1] = (*light, 255)
    if dark:
        page[(top + bottom) // 2 + 1:bottom - 1, left + 1:right - 1] = (*dark, 255)


def traveller(sink=0, *, scarf=True, painted=None, foot=0, lift=0) -> np.ndarray:
    """He looks to the left; trunk and head `sink` rows lower, the feet where they are. `painted`: as a painter gives him back, with a head
    of its own that sticks out a little; `foot` puts his right foot beside its place, `lift` raises it."""
    page, m, g = np.zeros((66, 90, 4), np.uint8), FEET, GROUND
    page[8 + sink:11 + sink, m - 34:m + 34] = (*INK, 255)                    # a rod behind his head, in a colour the eye has too
    page[9 + sink, m - 33:m + 33] = (*EYE, 255)
    if scarf:
        for x in range(26):
            y = 21 + sink + x // 6
            page[y - 1:y + 5, m + 6 + x] = (*INK, 255)
            page[y:y + 4, m + 6 + x] = (*(SCARF if x % 9 < 6 else SCARF_DEEP), 255)
        page[24 + sink:30 + sink, m + 32] = (*INK, 255)
    for left, aside, up in ((m - 12, 0, 0), (m + 3, foot, lift)):
        block(page, left + aside, 38 + sink, left + aside + 8, g - 5 - up, HOSE)
        block(page, left + aside - 1, g - 8 - up, left + aside + 10, g - up, BOOT)
    block(page, m - 9, 18 + sink, m + 9, 41 + sink, COAT, FOLD)
    block(page, m - 9, 2 + sink, m + 10, 20 + sink, SKIN, SHADE)
    page[3 + sink:8 + sink, m - 8:m + 9] = (*HAIR, 255)
    page[11 + sink:13 + sink, m - 6:m - 4] = (*EYE, 255)
    if painted is not None:                                                  # his face is another one every time, and his hair is wider
        page[11 + sink:13 + sink, m - 6:m - 3] = (*SKIN, 255)
        page[12 + sink:14 + sink, m - 7 + painted % 3:m - 5 + painted % 3] = (*EYE, 255)
        page[3 + sink:7 + sink, m + 9:m + 11] = (*HAIR, 255)
        page[3 + sink:7 + sink, m + 11] = (*INK, 255)
    return page


def write(path, page):
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(page, "RGBA").save(path)


def a_set(folder, frames, ticks, anchor=(FEET, GROUND), **more):
    for number, frame in enumerate(frames):
        write(folder / "clean" / f"frame_{number:03d}.png", frame)
    (folder / "motion.json").write_text(json.dumps({"anchor": list(anchor), "ticks": ticks, "drawings": [f"a{n}" for n in range(1, len(frames) + 1)], "events": {}, **more}), encoding="utf-8")
    return folder


HEAD = {"area": [31, 0, 50, 20]}
BOOTS = {"area": [0, 54, 90, 62], "still": True}
SCARF_PART = {"area": [40, 18, 90, 34], "colors": ["#e23c38", "#961e28"], "hangs": "head", "root": [47, 22], "late": 12, "behind": True}
SINKS = (0, 1, 3, 4, 3, 1)


def idle_file(folder, parts=None, **more):
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"idle-{uuid.uuid4().hex}.json"                         # the workers of a test run share this folder
    path.write_text(json.dumps({"sprite": "traveller.png", "sets": {"breath": "set-breath"}, "every": 2,
                                "parts": parts or {"scarf": SCARF_PART, "boots": BOOTS, "head": HEAD}, **more}), encoding="utf-8")
    return path


def told(done, code=0):
    assert done.returncode == code, done.stderr
    return json.loads(done.stdout)


def joined(path, out, *more):
    answer = told(run_cli([SCRIPT, "join", "--parts", path, "--output-dir", out, *more]))
    record = json.loads((out / "motion.json").read_text(encoding="utf-8"))
    return answer, record, [IDLE.pixel_edit.load_cells(file) for file in sorted((out / "clean").glob("*.png"))]


def at_ticks(record, frames):
    return [k for k, ticks in enumerate(record["ticks"]) for _ in range(ticks)], frames


def lies(page, piece):
    """Every place (dx, dy) at which all dots of a piece, cut out of the sprite's file, stand in a drawing, dot by dot."""
    rows, columns = np.nonzero(piece[..., 3])
    top, left = rows.min(), columns.min()
    found = []
    for y in range(-top, page.shape[0] - rows.max()):
        for x in range(-left, page.shape[1] - columns.max()):
            if (page[rows[0] + y, columns[0] + x] == piece[rows[0], columns[0]]).all() and (page[rows + y, columns + x] == piece[rows, columns]).all():
                found.append((x, y))
    return found


def cut(page, box):
    out = np.zeros_like(page)
    out[box[1]:box[3], box[0]:box[2]] = page[box[1]:box[3], box[0]:box[2]]
    return out


@pytest.fixture(scope="module")
def walk_in(tmp_path_factory):
    return made_once(tmp_path_factory, "living-idle", make)


def make(folder):
    write(folder / "traveller.png", traveller())
    a_set(folder / "set-breath", [traveller(s, scarf=False, painted=n, foot=3 if n == 2 else 0) for n, s in enumerate(SINKS)], [30, 10, 10, 30, 10, 10])
    a_set(folder / "set-act", [traveller(4, scarf=False, painted=1), traveller(2, scarf=False, painted=2, lift=6), traveller(4, scarf=False, painted=4)], [10, 14, 10])
    answer, _, _ = joined(idle_file(folder), folder / "set-idle")
    (folder / "answer.json").write_text(json.dumps(answer), encoding="utf-8")


def living(folder, name="set-idle"):
    record = json.loads((folder / name / "motion.json").read_text(encoding="utf-8"))
    return record, [IDLE.pixel_edit.load_cells(file) for file in sorted((folder / name / "clean").glob("*.png"))]


# ------------------------------------------------------------------ flesh and cloth
def test_the_accepted_head_is_on_every_drawing(walk_in):
    record, frames = living(walk_in)
    head = cut(traveller(), HEAD["area"])
    places = [lies(frame, head) for frame in frames]
    assert all(len(place) == 1 for place in places)                          # his face, dot by dot, once
    down = [place[0][1] for place in places]
    assert max(down) - min(down) == max(SINKS)                               # and it goes as far as the painter let it go
    assert max(abs(a - b) for a, b in zip(down, down[1:] + down[:1])) <= 1   # in small steps
    assert sum(record["ticks"]) == 100 and record["loop"] and record["alive"]["lower"] >= 20


def test_what_the_painter_drew_of_the_head_is_gone(walk_in):
    _, frames = living(walk_in)
    hair = np.array([*HAIR, 255])
    count = int((traveller() == hair).all(-1).sum())
    assert {int((frame == hair).all(-1).sum()) for frame in frames} == {count}


def test_a_rod_behind_the_head_is_no_remain_of_it(walk_in):
    _, frames = living(walk_in)
    for frame in frames:                                                     # it has a colour of the head and touches it on both sides
        row = np.nonzero((frame == np.array([*EYE, 255])).all(-1).sum(1) > 20)[0]
        assert len(row) == 1
        columns = np.nonzero((frame[row[0]] == np.array([*EYE, 255])).all(-1))[0]
        assert columns.max() - columns.min() == 65


def test_the_feet_stay_and_a_leg_beside_its_place_leans(walk_in):
    record, frames = living(walk_in)
    x, y = record["anchor"][0] - FEET, record["anchor"][1] - GROUND
    boots = traveller()[54:62]
    for frame in frames:
        assert (frame[54 + y:62 + y, x + 20:x + 60] == boots[:, 20:60]).all()
        label, count = IDLE_label(frame)
        assert count == 1                                                    # nothing came off, the leg meets its foot


def IDLE_label(frame):
    from scipy import ndimage
    return ndimage.label(frame[..., 3] > 0, np.ones((3, 3)))


def test_a_foot_far_from_its_place_is_told(tmp_path, walk_in):
    a_set(tmp_path / "set-breath", [traveller(0, scarf=False), traveller(2, scarf=False, foot=4)], [20, 20])
    write(tmp_path / "traveller.png", traveller())
    done = run_cli([SCRIPT, "join", "--parts", idle_file(tmp_path), "--output-dir", tmp_path / "out"])
    assert told(done)["status"] == "warn" and "breath, drawing 2: a foot stands 4 dots beside its place" in done.stderr


def test_a_loose_end_goes_along_at_its_root_and_follows_at_its_end(walk_in):
    record, frames = living(walk_in)
    red = [np.isin(frame[..., 0], (SCARF[0], SCARF_DEEP[0])) & (frame[..., 3] > 0) & (frame[..., 1] < 70) for frame in frames]
    head = cut(traveller(), HEAD["area"])
    order, _ = at_ticks(record, frames)
    x = record["anchor"][0] - FEET

    def height(mask, column):
        return float(np.nonzero(mask[:, x + column])[0].mean())
    down = np.array([lies(frames[k], head)[0][1] for k in range(len(frames))], float)[order]
    near, far = (np.array([height(mask, column) for mask in red])[order] for column in (51, 70))
    assert np.abs((near - near.mean()) - (down - down.mean())).max() <= 1.6
    late = [float(np.corrcoef(np.roll(down, k), far)[0, 1]) for k in range(-10, 30)]
    assert 5 <= int(np.argmax(late)) - 10 <= 20                              # about "late" ticks after the head
    assert all(mask.sum() >= .8 * red[0].sum() for mask in red)


def test_a_loose_end_is_taken_off_for_the_painter(tmp_path, walk_in):
    sway = {**SCARF_PART, "sway": {"swing": 2, "way": [.2, 1]}}
    answer = told(run_cli([SCRIPT, "parts", "--parts", idle_file(walk_in, {"scarf": sway, "boots": BOOTS, "head": HEAD}), "--output-dir", tmp_path / "parts"]))
    base = IDLE.pixel_edit.load_cells(tmp_path / "parts" / "base.png")
    assert answer["parts"]["scarf"] > 90 and not ((base[..., 0] == SCARF[0]) & (base[..., 3] > 0)).any()
    assert not IDLE.solid(base)[20:34, 52:].any()                            # nor a crumb of its dark line
    there = IDLE.solid(base) & ~IDLE.solid(cut(traveller(), [46, 18, 90, 34]))
    assert (base[there] == traveller()[there]).all()
    assert (tmp_path / "parts" / "ends.png").is_file() and "ends.png" in answer["next"] and "base.png" in answer["next"]
    with Image.open(tmp_path / "parts" / "parts.png") as opened:
        assert opened.width > 90 * 4


def test_the_cut_edge_gets_the_dark_line_again(tmp_path):
    page = np.zeros((40, 50, 4), np.uint8)
    block(page, 5, 5, 30, 38, COAT)
    block(page, 26, 10, 46, 18, SCARF)
    page[11:17, 26:30] = (*SCARF, 255)                                       # it grows out of the body: no line between them
    write(tmp_path / "sprite.png", page)
    path = tmp_path / "idle.json"
    path.write_text(json.dumps({"sprite": "sprite.png", "parts": {"body": {"area": [0, 0, 25, 40]}, "flag": {"area": [24, 9, 50, 19], "colors": ["#e23c38"], "hangs": "body", "root": [28, 14]}}}), encoding="utf-8")
    told(run_cli([SCRIPT, "parts", "--parts", path, "--output-dir", tmp_path / "parts"]))
    base = IDLE.pixel_edit.load_cells(tmp_path / "parts" / "base.png")
    edge = IDLE.pg.edge_mask(IDLE.solid(base))
    assert (base[edge][:, :3] == INK).all() and not (base[..., 0] == SCARF[0]).any()


def test_a_dot_of_the_neighbour_in_the_corner_of_an_area_is_no_part_of_it(walk_in):
    page = np.zeros((66, 90, 4), np.uint8)
    page[4:16, 34:46], page[17, 47:49] = (*SKIN, 255), (*INK, 255)                                           # a head, and two dots of what is beside it
    mask = IDLE.Idle(idle_file(walk_in, {"head": HEAD}), sets=False)._mask("head", HEAD, page)
    assert int(mask.sum()) == 144 and not mask[17].any()


def test_a_part_known_by_its_colours_says_who_took_its_dots(walk_in, tmp_path):
    wide = {"scarf": SCARF_PART, "boots": BOOTS, "head": {"area": [31, 0, 60, 26]}}
    done = run_cli([SCRIPT, "parts", "--parts", idle_file(walk_in, wide), "--output-dir", tmp_path / "parts"])
    assert told(done)["status"] == "warn" and "dots in the colours of scarf go to head" in done.stderr


def test_lids_fall_when_they_are_told_to(walk_in, tmp_path):
    shut = [{"put": ["ss", "kk"], "at": [34, 11], "colors": {"s": "#f6cca4", "k": "#16101a"}}]
    half = [{"put": ["kk"], "at": [34, 11], "colors": {"k": "#16101a"}}]
    path = idle_file(walk_in, lids={"half": half, "shut": shut, "at": [40]})
    _, record, frames = joined(path, tmp_path / "out")
    _, plain = living(walk_in)
    order, _ = at_ticks(record, frames)
    eye = np.array([*EYE, 255])
    head = cut(traveller(), HEAD["area"])
    closed = cut(traveller(), HEAD["area"])
    closed[11, 34:36], closed[12, 34:36] = (*SKIN, 255), (*INK, 255)
    seen = ["shut" if lies(frames[k], closed) else "open" if lies(frames[k], head) else "half" for k in order]
    assert seen[:40] == ["open"] * 40 and seen[40] == "half" and "shut" in seen[42:50] and seen[52:] == ["open"] * (len(seen) - 52)
    assert int((plain[0] == eye).all(-1).sum()) == int((frames[0] == eye).all(-1).sum())


def test_a_part_may_be_the_painters_own_in_one_set(walk_in, tmp_path):
    left, right = {"area": [0, 54, 40, 62], "still": True}, {"area": [40, 54, 90, 62], "still": True}
    parts = {"left boot": left, "right boot": {**right, "in": ["breath"]}, "head": HEAD}
    path = idle_file(walk_in, parts, sets={"breath": "set-breath", "act": "set-act"}, course="breath act")
    _, record, frames = joined(path, tmp_path / "out")
    assert record["course"] == ["breath", "act"] and sum(record["ticks"]) == 134
    x, y = record["anchor"][0] - FEET, record["anchor"][1] - GROUND
    lifted = [name for name, frame in zip(record["drawings"], frames) if not frame[61 + y, x + 44:x + 52, 3].any()]
    assert lifted and set(lifted) == {"act2"}
    assert all((frame[54 + y:62 + y, x + 20:x + 38] == traveller()[54:62, 20:38]).all() for frame in frames)


def test_a_loose_end_may_hang_on_a_place_that_is_only_looked_for(walk_in, tmp_path):
    parts = {"scarf": {**SCARF_PART, "hangs": "chest"}, "chest": {"area": [32, 20, 48, 40], "shown": False}, "boots": BOOTS, "head": HEAD}
    _, record, frames = joined(idle_file(walk_in, parts), tmp_path / "out")
    red = [int(np.nonzero(((frame[..., 0] == SCARF[0]) & (frame[..., 3] > 0)).any(1))[0].min()) for frame in frames]
    assert max(red) - min(red) >= max(SINKS) - 1


def test_what_is_not_looked_for_in_a_set_stays_where_it_was_last(walk_in, tmp_path):
    """The head is the painter's own in the act. When the breath goes on, his scarf must not come flying from somewhere else."""
    a_set(walk_in / "set-low", [traveller(4, scarf=False, painted=1)], [40])
    parts = {"scarf": {**SCARF_PART, "in": ["breath"]}, "boots": BOOTS, "head": {**HEAD, "in": ["breath"]}}
    _, record, frames = joined(idle_file(walk_in, parts, sets={"breath": "set-low", "act": "set-breath"}, course="breath act"), tmp_path / "out")
    assert len([name for name in record["drawings"] if name.startswith("breath")]) == 1


def test_a_loose_end_may_come_out_of_another_set(walk_in, tmp_path):
    waves = []
    for step in (0, 2, 4, 2):
        page = traveller(2)                                                  # there his head stands elsewhere
        flag = cut(page, [52, 18, 90, 40])
        page[18:40, 52:] = 0
        moved = np.roll(flag, step, 0)
        page[moved[..., 3] > 0] = moved[moved[..., 3] > 0]
        page[(page[..., 0] == SCARF[0]) & (page[..., 3] > 0)] = (230, 64, 60, 255)                         # and it has its own shade of red
        waves.append(page)
    a_set(walk_in / "set-waves", waves, [4, 14, 8, 6])
    part = {**{key: value for key, value in SCARF_PART.items() if key not in ("beat", "sway")}, "area": [40, 12, 90, 50], "from": "set-waves"}
    idle = IDLE.Idle(idle_file(walk_in, {"scarf": part, "boots": BOOTS, "head": HEAD}), sets=False)
    pages = idle.parts["scarf"].pages
    assert [int((page == (*SCARF, 255)).all(-1).sum()) for page in pages] == [int((traveller() == (*SCARF, 255)).all(-1).sum())] * 4
    tops = [int(np.nonzero(page[..., 3].any(1))[0].min()) for page in pages]
    assert tops[0] == int(np.nonzero(idle.parts["scarf"].mask.any(1))[0].min())                            # as if his head had not moved
    _, record, _ = joined(idle_file(walk_in, {"scarf": part, "boots": BOOTS, "head": HEAD}, course="breath", every=1), tmp_path / "out")
    scarf, length = idle.parts["scarf"], sum(record["ticks"])
    rounds = max(1, round(length / 32))                                                                    # as long as there: 32 ticks a round
    seen = [scarf.at(t * rounds % length, length) for t in range(length)]
    assert [round(32 * seen.count(k) / length) for k in range(4)] == [4, 14, 8, 6]                         # every drawing stands as long as it did there
    assert sum(a != b for a, b in zip(seen, seen[1:] + seen[:1])) == 4 * rounds and seen[0] == 0 and seen[-1] == 3
    narrow = {**part, "area": [40, 12, 70, 50]}
    done = run_cli([SCRIPT, "parts", "--parts", idle_file(walk_in, {"scarf": narrow, "boots": BOOTS, "head": HEAD}), "--output-dir", tmp_path / "parts"])
    assert told(done)["status"] == "warn" and "the area of scarf cuts through it" in done.stderr


# ------------------------------------------------------------------ stiff pieces
def golem(places=((0, 0), (0, 0), (0, 0)), seed=None) -> np.ndarray:
    """Two feet, a chest, an arm before it: stones that touch, each with cracks of its own. `seed`: as a painter gives it back, every crack a
    little different."""
    page = np.zeros((76, 80, 4), np.uint8)
    cracks = np.random.default_rng(3)
    stones = [((14, 52, 30, 72), (0, 0)), ((44, 52, 62, 72), (0, 0)), ((12, 14, 64, 54), places[0]), ((24, 0, 48, 17), places[1]), ((50, 20, 74, 60), places[2])]
    for (left, top, right, bottom), (dx, dy) in stones:
        stone = np.zeros((bottom - top, right - left, 4), np.uint8)
        block(stone, 0, 0, right - left, bottom - top, STONE)
        grain = cracks.random((bottom - top - 4, right - left - 4))
        stone[2:-2, 2:-2][grain < .22] = (*STONE_DEEP, 255)
        stone[2:-2, 2:-2][grain > .93] = (*MOSS, 255)
        page[top + dy:bottom + dy, left + dx:right + dx] = stone
    if seed is not None:
        wild = np.random.default_rng(seed).random(page.shape[:2])
        light = (page[..., :3] == STONE).all(-1)
        page[light & (wild < .06)] = (*STONE_DEEP, 255)
    return page


GOLEM_PARTS = {"feet": {"area": [[14, 54, 30, 72], [44, 54, 50, 72], [44, 60, 62, 72]], "still": True}, "chest": {"seeds": [[[20, 24], [44, 44]], [20, 48]]},
               "head": {"seeds": [[30, 8]]}, "arm": {"seeds": [[[60, 26], [60, 54]]]}}
WAYS = [((0, 0), (0, 0), (0, 0)), ((-2, 2), (0, 3), (1, 3)), ((-2, 4), (0, 6), (2, 5)), ((-1, 2), (0, 3), (1, 3))]


@pytest.fixture(scope="module")
def stones(tmp_path_factory):
    return made_once(tmp_path_factory, "living-golem", make_golem)


def make_golem(folder):
    write(folder / "golem.png", golem())
    a_set(folder / "set-breath", [golem(way, seed) for seed, way in enumerate(WAYS)], [30, 14, 30, 14], (38, 72))


def golem_file(folder, **more):
    path = folder / f"idle-{uuid.uuid4().hex}.json"                         # the workers of a test run share this folder
    path.write_text(json.dumps({"sprite": "golem.png", "sets": {"breath": "set-breath"}, "carry": ["breath"], "every": 2, "parts": GOLEM_PARTS, **more}), encoding="utf-8")
    return path


def test_seeds_find_the_stones(stones):
    idle = IDLE.Idle(golem_file(stones), sets=False)
    x, y = idle.corner
    whole = sum(part.mask.astype(int) for part in idle.parts.values())
    assert (whole == IDLE.solid(idle.page)).all()                            # every dot goes with exactly one stone
    arm = idle.parts["arm"].mask[y:y + 76, x:x + 80]
    assert arm[21:59, 51:73].all() and not arm[:, :49].any()
    assert idle.parts["head"].mask[y + 1:y + 16, x + 25:x + 47].all()


@pytest.mark.parametrize("arm", [[[60, 26], [60, 54]], [[40, 36], [70, 36]], [[56, 20], [56, 40]]])
def test_a_stroke_over_a_dark_line_does_not_run_along_all_the_lines(stones, arm):
    """The second stroke begins on the chest and crosses the arm's line; the third begins on that line."""
    idle = IDLE.Idle(golem_file(stones, parts={**GOLEM_PARTS, "chest": {"seeds": [[20, 24], [20, 48]]}, "arm": {"seeds": [arm]}}), sets=False)
    x, y = idle.corner
    mask = {name: part.mask[y:y + 76, x:x + 80] for name, part in idle.parts.items()}
    figure = golem()
    line = IDLE.solid(figure) & (IDLE.pixel_edit.brightness(figure) <= IDLE.dark_from(figure))
    assert mask["arm"][21:59, 51:73].all()
    if arm[0][0] > 50:
        assert not mask["arm"][:, :49].any() and not mask["arm"][:19].any()                # a dot of its line may go to the neighbour, none of theirs to it
    assert (mask["head"] & line)[0, 24:48].all() and (mask["chest"] & line)[14:54, 12].all() and (mask["arm"] & line)[20:60, 73].all()


def test_seeds_on_a_line_alone_are_refused(stones):
    with pytest.raises(ValueError, match='part arm: its "seeds" lie on a dark line'):
        IDLE.Idle(golem_file(stones, parts={**GOLEM_PARTS, "arm": {"seeds": [[50, 40]]}}), sets=False)


def test_stiff_pieces_keep_their_own_dots_and_go_where_the_painter_put_them(stones, tmp_path):
    _, record, frames = joined(golem_file(stones), tmp_path / "out")
    arm = cut(golem(), [51, 21, 73, 59])
    places = [lies(frame, arm) for frame in frames]
    assert all(len(place) == 1 for place in places)                          # no crack of it trembles
    down = [place[0][1] for place in places]
    aside = [place[0][0] for place in places]
    assert max(down) - min(down) == 5 and max(aside) - min(aside) == 2
    assert max(abs(a - b) for a, b in zip(down, down[1:] + down[:1])) <= 1
    x, y = record["anchor"][0] - 38, record["anchor"][1] - 72
    assert all((frame[66 + y:72 + y, x + 14:x + 62] == golem()[66:72, 14:62]).all() for frame in frames)
    colours = {tuple(c) for frame in frames for c in frame[frame[..., 3] > 0][:, :3].tolist()}
    assert colours <= {INK, STONE, STONE_DEEP, MOSS}


def test_the_way_may_be_smaller_and_the_farther_pieces_later(stones, tmp_path):
    parts = {**GOLEM_PARTS, "arm": {**GOLEM_PARTS["arm"], "late": 10}}
    _, record, frames = joined(golem_file(stones, amount=.5, parts=parts), tmp_path / "out")
    arm, head = cut(golem(), [51, 21, 73, 59]), cut(golem(), [25, 1, 47, 13])
    order, _ = at_ticks(record, frames)
    down, up = ([lies(frame, piece)[0][1] for frame in frames] for piece in (arm, head))
    assert max(down) - min(down) in (2, 3) and max(up) - min(up) == 3
    first = [next(t for t in range(20, 88) if row[order[t]] >= max(row)) for row in (down, up)]
    assert first[0] > first[1]


def test_light_shines_out_of_the_gaps_when_the_figure_is_full_of_breath(stones, tmp_path):
    glow = {"tones": ["#16101a", "#1f6fe6", "#4fd2ff"], "heart": [48, 34], "reach": 60}
    _, record, frames = joined(golem_file(stones, inside=glow), tmp_path / "out")
    bright = [int(((frame[..., 2] > 200) & (frame[..., 3] > 0)).sum()) for frame in frames]
    head = cut(golem(), [25, 1, 47, 13])
    height = [lies(frame, head)[0][1] for frame in frames]
    assert max(bright) > 5 and all(b == 0 for b, h in zip(bright, height) if h == max(height))             # dark when it has sunk
    assert bright[int(np.argmin(height))] > 0


# ------------------------------------------------------------------ how alive a set is
def test_measure_tells_a_cut_out_with_waving_cloth(walk_in, tmp_path):
    waving = []
    for step in range(4):
        page = traveller()
        page[20:36, 60 + step:] = 0
        waving.append(page)
    answer = told(run_cli([SCRIPT, "measure", "--set", a_set(tmp_path / "old", waving, [7] * 4), "--output-dir", tmp_path / "how"]))
    assert answer["lower"] == 0 and answer["status"] == "warn" and "hardly moves" in answer["warnings"][0]
    assert (tmp_path / "how" / "moves.png").is_file() and json.loads((tmp_path / "how" / "alive.json").read_text(encoding="utf-8"))["drawings"] == 4
    alive = told(run_cli([SCRIPT, "measure", "--set", walk_in / "set-idle"]))
    assert alive["status"] == "ok" and alive["lower"] >= 20 and alive["seconds"] == 1.67


def test_measure_reads_the_sets_of_a_clip_too(tmp_path):
    folder = a_set(tmp_path / "clip", [traveller(s) for s in (0, 1)], [1, 1])
    record = json.loads((folder / "motion.json").read_text(encoding="utf-8"))
    del record["ticks"]
    (folder / "motion.json").write_text(json.dumps({**record, "durationsMs": [620, 520]}), encoding="utf-8")
    assert told(run_cli([SCRIPT, "measure", "--set", folder]))["seconds"] == 1.13



def test_measure_counts_a_set_with_an_empty_drawing(tmp_path):
    figure = [traveller(s) for s in (0, 1, 3)]
    gone = told(run_cli([SCRIPT, "measure", "--set", a_set(tmp_path / "gone", [np.zeros_like(figure[0]), *figure], [2] * 4)]))
    assert gone["drawings"] == 4 and gone["rowsUpAndDown"] == 3
    done = run_cli([SCRIPT, "measure", "--set", a_set(tmp_path / "none", [np.zeros_like(figure[0])] * 2, [2, 2])])
    assert done.returncode == 1 and "every drawing is empty" in done.stderr and "internal error" not in done.stderr


@pytest.mark.parametrize("ticks", [[2, 0, 2], ["2", "2", "2"], [2, 2.5, 2]])
def test_measure_says_which_times_are_wrong(tmp_path, ticks):
    done = run_cli([SCRIPT, "measure", "--set", a_set(tmp_path / "set", [traveller(s) for s in (0, 1, 3)], ticks)])
    assert done.returncode == 1 and "a whole number of ticks, 1 or more" in done.stderr and "internal error" not in done.stderr

# ------------------------------------------------------------------ the file of parts, the set, the command line
@pytest.mark.parametrize("change, said", [
    ({"sets": None}, 'needs "sets"'), ({"sets": {"breath": "nowhere"}}, "no motion.json"), ({"course": "breath sleep"}, '"course" names sets'),
    ({"parts": {"head": {}}}, 'needs "area" or "seeds"'), ({"parts": {"head": {"area": [0, 60, 5, 66]}}}, "no dot of the sprite lies in it"),
    ({"parts": {"head": {"seeds": [[30, 8]]}}}, "stiff pieces"), ({"parts": {"scarf": {**SCARF_PART, "hangs": "neck"}, "head": HEAD}}, '"hangs" names another part'),
    ({"parts": {"scarf": {key: value for key, value in SCARF_PART.items() if key != "root"}, "head": HEAD}}, '"root"'),
    ({"parts": {"head": {**HEAD, "in": ["sleep"]}}}, '"in" names sets'), ({"parts": {"all": {"area": [0, 0, 90, 66]}, "head": {"area": [0, 0, 90, 66]}}}, "later parts claim all its dots"),
    ({"lids": {"at": [3]}}, '"shut"'), ({"every": 40}, '"every"'), ({"carry": ["breath"]}, "belong to no part"), ({"carry": ["sleep"], "parts": {"all": {"seeds": [[40, 30]]}}}, '"carry" names sets'),
])
def test_a_wrong_file_says_what_is_wrong(walk_in, tmp_path, change, said):
    done = run_cli([SCRIPT, "join", "--parts", idle_file(walk_in, **{**{"parts": None}, **change}), "--output-dir", tmp_path / "out"])
    assert done.returncode == 1 and said in done.stderr and not (tmp_path / "out").exists()


def test_the_living_set_goes_into_a_game(walk_in, tmp_path):
    clips = json.loads((walk_in / "set-idle" / "clips.json").read_text(encoding="utf-8"))
    assert next(iter(clips["clips"]))["name"] == "idle" if isinstance(clips["clips"], list) else "idle" in clips["clips"]
    done = run_cli([script_path("video2dsprite", "pixel_motion"), "poses", "--from", f"idle={walk_in / 'set-idle'}", "--output-dir", tmp_path / "poses"])
    assert done.returncode == 0, done.stderr
    assert len(json.loads((tmp_path / "poses" / "poses.json").read_text(encoding="utf-8"))["poses"]) == len(list((walk_in / "set-idle" / "clean").glob("*.png")))
    assert json.loads((walk_in / "answer.json").read_text(encoding="utf-8"))["atlas"].startswith("about")


def test_the_command_line():
    assert_cli_help(SKILL, "living_idle")
    done = run_cli([SCRIPT, "--help"])
    for word in ("parts", "join", "measure", '"hangs"', '"seeds"', '"shown"', '"from"', '"lids"', '"carry"'):
        assert word in done.stdout

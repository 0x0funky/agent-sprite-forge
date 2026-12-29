"""CLI tests for skills/video2dsprite/scripts/pixel_motion.py: a 1x pixel sprite's motion from an image-to-video clip.

The clip is synthetic (forge_pixel_fixtures): the job's own input picture with the sprite moved by whole cells, then
H.264, so the frames come back with compression noise on a known lattice. Tests that run ffmpeg carry the ffmpeg marker.
"""
from __future__ import annotations

import json
import shutil
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from forge_pixel_fixtures import (COLOURS, HEAD_ROWS, LINE, on_canvas, toy_sprite, video_frame, walk_frames, with_arm,
                                  with_blade)
from forge_testutils import assert_cli_help, load_script, require_ffmpeg, run_cli, script_path

TOOL = script_path("video2dsprite", "pixel_motion")
motion = load_script("video2dsprite", "pixel_motion")
av = load_script("video2dsprite", "forge_av")
CANVAS = (640, 360)
MINE = (4, 3)             # cells of room this test draws its poses in


def ok(*args) -> dict:
    result = run_cli([TOOL, *map(str, args)])
    assert result.returncode == 0, result.stderr
    lines = result.stdout.strip().splitlines()
    assert len(lines) == 1 and lines[0].isascii() and result.stderr == ""
    return json.loads(lines[0])


def fails(*args, code: int = 1) -> str:
    result = run_cli([TOOL, *map(str, args)])
    assert result.returncode == code, (result.stdout, result.stderr)
    assert result.stdout == ""
    return result.stderr.strip().splitlines()[-1]


def rgba(path) -> np.ndarray:
    return np.asarray(Image.open(path).convert("RGBA"))


def pose(number: int, size: tuple[int, int], at: tuple[int, int]) -> np.ndarray:
    """One of four poses of the toy sprite on a canvas: at rest, one cell up, and both with an arm held out."""
    sprite = toy_sprite()
    up = number in (1, 3)
    canvas = on_canvas(sprite, size, (at[0], at[1] - 1 if up else at[1]))
    return with_arm(canvas, (at[0] + 12, at[1] + (10 if up else 11))) if number >= 2 else canvas


def test_help_is_ascii():
    assert_cli_help("video2dsprite", "pixel_motion")


def test_fitting_scale_takes_the_largest_scale_whose_room_fits():
    job = {"referenceCanvas": [1280, 720], "margin": 20.0, "sourceSize": [24, 52], "sourceAnchor": [12.0, 52.0],
           "referenceRoot": [640.0, 620.0], "padding": [5, 9, 5, 3], "referenceScale": 10}
    assert motion.fitting_scale(job) == 9          # the 52 + 9 cells above the root must fit its 600 px
    assert motion.fitting_scale({**job, "padding": [0, 0, 0, 0]}) == 10


def test_action_room_leaves_half_the_height_above_with_the_feet_low():
    job = {"referenceCanvas": [1280, 720], "margin": 20.0, "sourceSize": [60, 57], "sourceAnchor": [27.5, 57.0],
           "referenceRoot": [640.5, 620.0], "padding": [13, 10, 13, 3], "referenceScale": 9}
    room = motion.action_room(job)                   # at 9 a raised blade left the picture: 11 cells were free above
    assert room["scale"] == 7 and room["above"] >= 0.5 * 57 and room["root"][1] > 620       # the feet go down
    assert room["padding"][3] == 3 and min(room["padding"][0], room["padding"][2]) >= 30      # all the canvas holds
    big = {**job, "sourceSize": [111, 108], "sourceAnchor": [55.5, 108.0], "padding": [24, 19, 24, 6], "referenceScale": 5}
    tall = motion.action_room(big)                   # half its height would need cells of 4 px: 5 px, with what fits
    assert tall["scale"] == motion.SMALL_CELL and 0.18 * 108 <= tall["above"] < 0.5 * 108
    assert motion.action_room({**job, "sourceSize": [600, 340], "sourceAnchor": [300.0, 340.0]}) is None


def test_loop_lengths_give_an_idle_one_second_at_least():
    assert motion.loop_lengths("idle", 24.0) == (24, 48) and motion.loop_lengths("idle_breathe", 30.0) == (30, 60)
    assert motion.loop_lengths("walk", 24.0) == (10, 46) and motion.loop_lengths(None, 24.0) == (10, 46)
    assert motion.loop_lengths("idle", 24.0, 12, None) == (12, 46) and motion.loop_lengths("idle", 24.0, None, 30) == (24, 30)


def test_steer_picks_leaves_cut_and_blurred_frames_and_ends_nearest_the_stance():
    sprite = toy_sprite()
    size, at = (24, 30), (4, 3)
    rest = on_canvas(sprite, size, at)
    held = with_arm(rest, (at[0] + 12, at[1] + 11))                       # the clip stops on the strike for a while
    frames = [rest] * 8 + [with_arm(rest, (at[0] + 12, at[1] + 6 + i % 6)) for i in range(14)] + [held] * 4 + [rest] * 4
    faults = {12: (True, 5), 13: (True, 5), 17: (False, 30), 18: (False, 2)}           # 12, 13 cut off; 17 blurred
    record = {"frames": [{"cells": 100, "notFlat": faults.get(i, (False, 5))[1], "touchesEdge": faults.get(i, (False, 5))[0]}
                         for i in range(len(frames))]}
    picks, moved = motion.steer_picks([7, 12, 17, 22], record, frames, keep_last=False)
    assert picks == [7, 11, 18, 26] and [m["why"] for m in moved] == ["cut off", "sharper", "nearer the stance"]
    assert motion.steer_picks([7, 12, 17, 22], record, frames, keep_last=True)[0] == [7, 11, 18, 22]   # a named end stays


def shimmering_idle(sprite: np.ndarray, size, at, count: int, every: int = 1) -> list[np.ndarray]:
    """An idle's drawings: an arm beside the body that swings, and a body whose colours shimmer from drawing to drawing."""
    drawings = []
    for n in range(count):
        drawing = with_arm(on_canvas(sprite, size, at), (at[0] + 14, at[1] + 10 + (n // every) % 2))
        inside = drawing[at[1] + 10:at[1] + 16, at[0] + 4:at[0] + 11]
        inside[(np.indices(inside.shape[:2]).sum(axis=0) + n) % 3 == 0, :3] = COLOURS[n % len(COLOURS)]
        drawings.append(drawing)
    return drawings


def test_body_lock_stills_an_idles_body_and_leaves_what_moves():
    sprite = toy_sprite()
    size, at = (24, 30), (4, 3)
    head = np.zeros(sprite.shape[:2], dtype=bool)
    head[:HEAD_ROWS] = sprite[:HEAD_ROWS, :, 3] > 0
    drawings = shimmering_idle(sprite, size, at, 8)
    body = motion.still_body(drawings, sprite, at, head)
    assert not body[:HEAD_ROWS].any() and body[10:16, 4:11].all() and not body[9:16, 12:14].any()   # not near the arm
    for drawing in drawings:
        arm = drawing[at[1] + 10:at[1] + 15, at[0] + 14:at[0] + 16].copy()
        assert motion.lock_body(drawing, sprite, at, body)["locked"]
        view = drawing[at[1]:at[1] + 24, at[0]:at[0] + 16]
        assert (view[body] == sprite[body]).all()                                  # the body stands still
        assert (drawing[at[1] + 10:at[1] + 15, at[0] + 14:at[0] + 16] == arm).all()  # the arm is as it was drawn
    bob = np.roll(shimmering_idle(sprite, size, at, 1)[0], -1, axis=0)             # the whole figure one cell up: a bob
    assert motion.figure_offset(bob, sprite, at) == (0, -1)
    assert motion.lock_body(bob, sprite, at, body)["offset"] == [0, -1]            # the lock goes up with it
    view = bob[at[1] - 1:at[1] + 23, at[0]:at[0] + 16]
    assert (view[body] == sprite[body]).all() and not bob[at[1] + 23, at[0]:at[0] + 16, 3].any()     # still one cell up
    assert motion.figure_offset(drawings[0], sprite, at) == (0, 0)                 # an arm that swings is no bob


def test_own_colours_only_says_when_the_residue_gate_counts_the_sprites_own_colours():
    purplish = toy_sprite()
    purplish[(purplish[..., :3] == np.asarray(LINE)).all(axis=2) & (purplish[..., 3] > 0), :3] = (123, 96, 118)
    drawing = on_canvas(purplish, (24, 30), (4, 3))
    mine = motion.own_colours_only([drawing], purplish, None, "magenta")
    assert mine == {"ownColoursOnly": True, "leaningColours": 1, "gateOverridden": False}
    stray = drawing.copy()
    stray[8, 9] = (250, 0, 250, 255)                                                # key left on the figure
    assert motion.own_colours_only([stray], purplish, None, "magenta")["ownColoursOnly"] is False


def test_default_room_is_the_actions_room_or_a_share_of_the_sprite_inside_the_canvas():
    job = {"referenceScale": 12, "referenceOffset": [478, 116], "sourceSize": [24, 42], "workRegion": [478, 116, 766, 620]}
    assert motion.room_limits(job, (1280, 720)) == (39, 9, 41, 7)
    assert motion.default_room(job, (1280, 720)) == (39, 9, 41, 6)        # the sprite's larger side, half its height (as
    wide = {**job, "workRegion": [100, 20, 1200, 700]}                     # far as the canvas goes), a little below
    assert motion.default_room(wide, (1280, 720)) == (39, 9, 41, 7)       # a larger work region wins where it is larger
    small = {**job, "sourceSize": [10, 12], "workRegion": [478, 116, 598, 260]}
    assert motion.default_room(small, (1280, 720)) == (12, 6, 12, 2)


@pytest.fixture(scope="module")
def clip(tmp_path_factory):
    """A prepared job, the clip a video model would give back for it, and the frames read from it."""
    require_ffmpeg()
    root = tmp_path_factory.mktemp("pixel-motion")
    sprite = toy_sprite()
    Image.fromarray(sprite, "RGBA").save(root / "hero.png")
    job_dir = root / "job"
    prepared = ok("prepare", "--sprite", root / "hero.png", "--action", "walk", "--canvas", "%d,%d" % CANVAS, "--subject",
                  "a toy knight", "--facing", "front", "--extra", "The legs step in turn.", "--output-dir", job_dir)
    job = json.loads((job_dir / "registration_job.json").read_text(encoding="utf-8"))
    scale, (ox, oy) = job["referenceScale"], job["referenceOffset"]
    size = (16 + 2 * MINE[0], 24 + 2 * MINE[1])
    corner = (ox - MINE[0] * scale, oy - MINE[1] * scale)
    key = tuple(int(v) for v in rgba(job_dir / "input.png")[0, 0, :3])
    order = [0] * 6 + [(i // 3) % 4 for i in range(60)] + [0] * 6
    frames = [video_frame(pose(n, size, MINE), scale, corner, CANVAS, key) for n in range(4)]
    assert (frames[0] == rgba(job_dir / "input.png")).all()                  # the clip starts on the job's own picture
    av.encode_h264_loop([frames[n] for n in order], root / "clip.mp4", "24/1", crf=10)
    read = ok("frames", "--clip", root / "clip.mp4", "--job", job_dir, "--output-dir", root / "frames")
    return {"root": root, "job": job, "prepared": prepared, "order": order, "read": read}


@pytest.mark.ffmpeg
def test_prepare_adds_the_pixel_paragraph_and_keeps_a_whole_scale(clip):
    job, prepared = clip["job"], clip["prepared"]
    assert job["pixelArt"] is True and isinstance(job["referenceScale"], int) and prepared["scale"] == job["referenceScale"]
    prompt = Path(prepared["prompt"]).read_text(encoding="utf-8")
    assert motion.PIXEL_PARAGRAPH + " The legs step in turn." in prompt and "a toy knight" in prompt
    assert prepared["scaleLowered"] is None and prepared["warnings"] == []
    assert "exists already" in fails("prepare", "--sprite", clip["root"] / "hero.png", "--action", "walk", "--output-dir",
                                     clip["root"] / "job")


def test_load_frames_keeps_video_indices_past_999(tmp_path):
    frames = tmp_path / "frames"
    frames.mkdir()
    record = {"schema": motion.FRAMES_SCHEMA, "clip": {"frames": 1001}, "sprite": {"path": "sprite.png"}}
    (tmp_path / motion.FRAMES_FILE).write_text(json.dumps(record), encoding="utf-8")
    Image.new("RGBA", (1, 1)).save(tmp_path / "sprite.png")
    for i in range(1001):
        Image.new("RGBA", (1, 1), (i // 256, i % 256, 0, 255)).save(frames / f"frame_{i:03d}.png")

    _, drawings, _ = motion.load_frames(tmp_path)
    assert [int(f[0, 0, 0]) * 256 + int(f[0, 0, 1]) for f in drawings] == list(range(1001))


def test_poses_picks_clean_drawings_in_number_order(tmp_path):
    clean = tmp_path / "clean"
    clean.mkdir()
    (tmp_path / "motion.json").write_text(json.dumps({"anchor": [0, 1]}), encoding="utf-8")
    for i, width in ((100, 1), (101, 2), (999, 3), (1000, 4)):
        Image.new("RGBA", (width, 1), "red").save(clean / f"frame_{i:03d}.png")

    result = ok("poses", "--from", f"jump={tmp_path}:1,3", "--output-dir", tmp_path / "out")
    assert result["poses"] == {"jump1": [2, 1], "jump2": [4, 1]}


@pytest.mark.ffmpeg
def test_frames_puts_every_frame_back_on_the_sprites_grid_and_palette(clip):
    read, root = clip["read"], clip["root"]
    assert read["frames"] == 72 and read["fps"] == "24/1" and read["firstFrameDiffers"] == 0 and read["warnings"] == []
    assert read["cycle"]["period"] == 12 and read["cycle"]["closure"] == 0
    record = json.loads((root / "frames" / "frames.json").read_text(encoding="utf-8"))
    assert record["schema"] == motion.FRAMES_SCHEMA and record["lattice"].startswith("the first frame")
    assert record["sprite"]["colours"] == 7 and record["framesTouchingEdge"] == [] and len(record["frames"]) == 72
    size, at = tuple(record["canvas"]), tuple(record["spriteAt"])
    assert (rgba(root / "frames" / "sprite.png") == toy_sprite()).all()
    for index, number in enumerate(clip["order"]):
        assert (rgba(root / "frames" / "frames" / f"frame_{index:03d}.png") == pose(number, size, at)).all(), index
    assert max(r["notFlat"] for r in record["frames"]) == 0 and (root / "frames" / "frames-sheet.png").is_file()


@pytest.mark.ffmpeg
def test_frames_reads_a_clip_whose_lattice_lies_a_little_before_the_jobs_where_the_sprite_is(tmp_path):
    require_ffmpeg()
    sprite = toy_sprite()
    Image.fromarray(sprite, "RGBA").save(tmp_path / "hero.png")
    ok("prepare", "--sprite", tmp_path / "hero.png", "--action", "walk", "--canvas", "%d,%d" % CANVAS, "--scale", 8, "--subject",
       "a toy knight", "--output-dir", tmp_path / "job")
    job = json.loads((tmp_path / "job" / "registration_job.json").read_text(encoding="utf-8"))
    scale, (ox, oy) = job["referenceScale"], job["referenceOffset"]
    size = (16 + 2 * MINE[0], 24 + 2 * MINE[1])
    key = tuple(int(v) for v in rgba(tmp_path / "job" / "input.png")[0, 0, :3])
    corner = (ox - MINE[0] * scale - 3, oy - MINE[1] * scale - 3)             # the model drew everything 3 px up and to the left
    frames = [video_frame(pose(n, size, MINE), scale, corner, CANVAS, key) for n in (0, 0, 0, 1, 1, 1, 2, 2, 2, 0, 0, 0)]
    av.encode_h264_loop(frames, tmp_path / "clip.mp4", "24/1", crf=10)
    read = ok("frames", "--clip", tmp_path / "clip.mp4", "--job", tmp_path / "job", "--output-dir", tmp_path / "frames")
    assert scale == 8 and read["firstFrameDiffers"] == 0 and read["warnings"] == []
    record = json.loads((tmp_path / "frames" / "frames.json").read_text(encoding="utf-8"))
    assert all(-8 < v < 0 for v in record["frames"][0]["shift"])                 # a shift backwards, not 5 px forward
    at = tuple(record["spriteAt"])
    assert (rgba(tmp_path / "frames" / "frames" / "frame_000.png") == pose(0, tuple(record["canvas"]), at)).all()
    assert (rgba(tmp_path / "frames" / "frames" / "frame_007.png") == pose(2, tuple(record["canvas"]), at)).all()


@pytest.mark.ffmpeg
def test_finish_picks_one_cycle_cleans_it_and_packages_it(clip):
    root = clip["root"]
    out = root / "walk"
    done = ok("finish", "--frames-dir", root / "frames", "--name", "toy_walk", "--count", 4, "--ms", 100, "--closed-outline",
              "--head-rows", HEAD_ROWS, "--output-dir", out)
    assert done["frames"] == 4 and done["loopPolicy"] == "cycle" and done["durationsMs"] == [100] * 4
    assert done["picked"]["mode"] == "cycle" and done["picked"]["period"] == 12 and done["headLocked"] == [True] * 4
    record = json.loads((root / "frames" / "frames.json").read_text(encoding="utf-8"))
    info = json.loads((out / "motion.json").read_text(encoding="utf-8"))
    x0, y0, x1, y1 = info["trimmedTo"]
    size, at = tuple(record["canvas"]), tuple(record["spriteAt"])
    assert info["frameSize"] == [x1 - x0, y1 - y0] == [16 + 2, 24 + 1 + 2]           # the drawings and one cell around them
    assert info["anchor"] == [record["anchor"][0] - x0, record["anchor"][1] - y0]
    drawn = [rgba(out / "clean" / f"frame_{n:03d}.png") for n in range(4)]
    for picture, index in zip(drawn, done["videoFrames"]):
        assert (picture == pose(clip["order"][index], size, at)[y0:y1, x0:x1]).all()
    assert len({picture.tobytes() for picture in drawn}) == 4                        # one drawing of each pose
    strip = rgba(out / "strip.png")
    assert strip.shape[:2] == (y1 - y0, 4 * (x1 - x0)) and (strip[:, :x1 - x0] == drawn[0]).all()
    selection = json.loads((out / "selection.json").read_text(encoding="utf-8"))
    assert selection["schema"] == "forge-frame-selection/v2" and selection["sourceIndices"] == [0, 1, 2, 3]
    assert selection["durations_ms"] == [100] * 4 and selection["loopPolicy"] == "cycle" and selection["events"] == []
    manifest = json.loads((out / "package" / "animation.json").read_text(encoding="utf-8"))
    assert manifest["frameCount"] == 4 and manifest["durationsMs"] == [100] * 4 and manifest["sourceSize"] == info["frameSize"]
    assert manifest["sourceAnchor"] == info["anchor"] and (out / "review.png").is_file()
    assert "exists already" in fails("finish", "--frames-dir", root / "frames", "--name", "toy_walk", "--output-dir", out)


@pytest.mark.ffmpeg
def test_finish_takes_named_frames_with_events_mirrored_and_untrimmed(clip):
    root = clip["root"]
    out = root / "hit"
    done = ok("finish", "--frames-dir", root / "frames", "--name", "toy_hit", "--pick", "6,9,12", "--ms-list", "60,90,150",
              "--event", "hit=60", "--loop", "oneshot", "--flip", "--no-trim", "--no-package", "--output-dir", out)
    record = json.loads((root / "frames" / "frames.json").read_text(encoding="utf-8"))
    size, at = tuple(record["canvas"]), tuple(record["spriteAt"])
    assert done["videoFrames"] == [6, 9, 12] and done["loopPolicy"] == "oneshot" and done["package"] is None
    assert done["frameSize"] == list(size) and done["anchor"] == [size[0] - record["anchor"][0], record["anchor"][1]]
    for n, index in enumerate(done["videoFrames"]):
        assert (rgba(out / "clean" / f"frame_{n:03d}.png") == pose(clip["order"][index], size, at)[:, ::-1]).all()
    selection = json.loads((out / "selection.json").read_text(encoding="utf-8"))
    assert selection["events"] == [{"name": "hit", "atMs": 60}] and selection["durations_ms"] == [60, 90, 150]
    assert not (out / "package").exists()
    action = ok("finish", "--frames-dir", root / "frames", "--name", "toy_step", "--mode", "action", "--from", 6, "--to", 18,
                "--count", 3, "--total-ms", 250, "--no-package", "--output-dir", root / "step")
    assert action["picked"]["mode"] == "action" and action["videoFrames"][0] == 6 and action["videoFrames"][-1] == 18
    assert action["durationsMs"] == [83, 84, 83] and action["loopPolicy"] == "cycle"       # walk is a loop action


@pytest.mark.ffmpeg
def test_finish_takes_a_neighbour_when_a_drawings_head_cannot_be_locked(clip, tmp_path):
    root = clip["root"]
    spoiled = tmp_path / "frames"
    shutil.copytree(root / "frames", spoiled)
    record = json.loads((spoiled / "frames.json").read_text(encoding="utf-8"))
    (x, y), bad = record["spriteAt"], 13                          # the cycle's second drawing: its face boils away
    frame = rgba(spoiled / "frames" / f"frame_{bad:03d}.png").copy()
    head = frame[y:y + HEAD_ROWS, x:x + 16]
    head[head[..., 3] > 0] = (238, 208, 96, 255)
    Image.fromarray(frame, "RGBA").save(spoiled / "frames" / f"frame_{bad:03d}.png")
    done = ok("finish", "--frames-dir", spoiled, "--name", "toy_walk", "--count", 4, "--closed-outline", "--head-rows", HEAD_ROWS,
              "--no-package", "--output-dir", tmp_path / "walk")
    assert done["videoFrames"] == [10, 14, 16, 19] and done["headLocked"] == [True] * 4
    info = json.loads((tmp_path / "walk" / "motion.json").read_text(encoding="utf-8"))
    assert info["clean"][1]["insteadOf"] == bad and "insteadOf" not in info["clean"][0]
    named = ok("finish", "--frames-dir", spoiled, "--name", "toy_named", "--pick", "10,13,16,19", "--head-rows", HEAD_ROWS,
               "--no-package", "--output-dir", tmp_path / "named")
    assert named["videoFrames"] == [10, 13, 16, 19] and named["headLocked"] == [True, False, True, True]


@pytest.mark.ffmpeg
def test_refusals(clip, tmp_path):
    root = clip["root"]
    frames_dir = root / "frames"
    assert "outside 0..71" in fails("finish", "--frames-dir", frames_dir, "--name", "x", "--pick", "3,99", "--output-dir", tmp_path / "f1")
    assert "NAME=MS" in fails("finish", "--frames-dir", frames_dir, "--name", "x", "--event", "hit", "--output-dir", tmp_path / "f2")
    assert "--head-rows" in fails("finish", "--frames-dir", frames_dir, "--name", "x", "--head-rows", 24, "--output-dir", tmp_path / "f3")
    assert "--head-box" in fails("finish", "--frames-dir", frames_dir, "--name", "x", "--head-box", "0,0,17,9", "--output-dir", tmp_path / "f6")
    boxed = ok("finish", "--frames-dir", frames_dir, "--name", "toy_box", "--count", 4, "--head-box", "0,0,16,9", "--no-package",
               "--output-dir", tmp_path / "boxed")
    assert boxed["headLocked"] == [True] * 4
    assert "holds no frames.json" in fails("finish", "--frames-dir", root / "job", "--name", "x", "--output-dir", tmp_path / "f4")
    fails("finish", "--frames-dir", frames_dir, "--name", "x", "--ms", 100, "--total-ms", 400, "--output-dir", tmp_path / "f5", code=2)
    assert not any((tmp_path / name).exists() for name in ("f1", "f2", "f3", "f4", "f5"))
    # a run that fails after its drawings were written (the package refuses the name) leaves nothing behind either
    assert "nothing was written" in fails("finish", "--frames-dir", frames_dir, "--name", "bad name", "--count", 4,
                                          "--output-dir", tmp_path / "f7")
    assert not (tmp_path / "f7").exists() and not list(tmp_path.glob(".f7*"))
    smooth = tmp_path / "smooth-job"
    shutil.copytree(root / "job", smooth)
    job = json.loads((smooth / "registration_job.json").read_text(encoding="utf-8"))
    (smooth / "registration_job.json").write_text(json.dumps({**job, "pixelArt": False}), encoding="utf-8")
    assert "--pixel-art" in fails("frames", "--clip", root / "clip.mp4", "--job", smooth, "--output-dir", tmp_path / "r1")
    assert "does not fit the video canvas" in fails("frames", "--clip", root / "clip.mp4", "--job", root / "job", "--room",
                                                    "90,3,3,3", "--output-dir", tmp_path / "r2")
    assert "does not exist" in fails("frames", "--clip", tmp_path / "none.mp4", "--job", root / "job", "--output-dir", tmp_path / "r3")
    assert not any((tmp_path / name).exists() for name in ("r1", "r2", "r3"))


# --------------------------------------------------------------------------- prepare: the root is the feet

def test_prepare_roots_the_sprite_at_its_feet_and_not_at_a_blade(tmp_path):
    armed = with_blade(toy_sprite(), 8)                         # 24 wide: the picture's middle is not the feet's
    Image.fromarray(armed, "RGBA").save(tmp_path / "armed.png")
    base = ("prepare", "--sprite", tmp_path / "armed.png", "--action", "attack", "--canvas", "%d,%d" % CANVAS)
    prepared = ok(*base, "--output-dir", tmp_path / "job")
    assert prepared["anchor"] == [8 + 8.0, 24.0]
    job = json.loads((tmp_path / "job" / "registration_job.json").read_text(encoding="utf-8"))
    assert job["anchorMode"] == "explicit" and job["sourceAnchor"] == [16.0, 24.0]
    named = ok(*base, "--anchor", "12,24", "--output-dir", tmp_path / "named")
    assert named["anchor"] == [12.0, 24.0]
    assert motion.PIXEL_PARAGRAPH in Path(named["prompt"]).read_text(encoding="utf-8")
    assert prepared["keyColor"] == "magenta" and motion.quiet_key(armed) == "magenta"
    purplish = armed.copy()                                    # a lit, purplish edge: on magenta the package would count it
    ring = (purplish[..., 3] > 0) & (purplish[..., :3] == np.asarray(LINE)).all(axis=2)
    purplish[ring, :3] = (123, 96, 118)
    green = (purplish[..., 3] > 0) & (purplish[..., :3] == np.asarray((92, 160, 84))).all(axis=2)
    purplish[green, :3] = (226, 178, 132)                      # no green of its own: green is a key it does not fight
    Image.fromarray(purplish, "RGBA").save(tmp_path / "purplish.png")
    quiet = ok("prepare", "--sprite", tmp_path / "purplish.png", "--action", "attack", "--canvas", "%d,%d" % CANVAS,
               "--output-dir", tmp_path / "quiet")
    assert quiet["keyColor"] == "green" and motion.quiet_key(purplish) == "green" and quiet["warnings"] == []
    leans = motion.key_leanings(purplish)
    assert leans["magenta"][0] > 0.9 and leans["green"] == (0.0, 0.0) and leans["blue"][1] > motion.OWN_MOST
    asked = ok("prepare", "--sprite", tmp_path / "purplish.png", "--action", "attack", "--canvas", "%d,%d" % CANVAS, "--key",
               "magenta", "--output-dir", tmp_path / "asked")
    assert asked["keyColor"] == "magenta" and "lean to the magenta key" in asked["warnings"][0]
    drawn = ok(*base, "--outline", "drawn", "--output-dir", tmp_path / "drawn")       # a look without an outline
    words = Path(drawn["prompt"]).read_text(encoding="utf-8")
    assert motion.PIXEL_PARAGRAPH_DRAWN in words and "the dark outline" not in words
    fails(*base, "--anchor", "left", "--output-dir", tmp_path / "bad", code=2)
    assert not (tmp_path / "bad").exists()


# --------------------------------------------------------------------------- measure: a walk before it is picked

def frames_folder(folder: Path, frames, sprite: np.ndarray, at) -> Path:
    """What pixel_motion.py frames writes, from frames that are on the grid already (no clip, no ffmpeg)."""
    (folder / "frames").mkdir(parents=True)
    for n, frame in enumerate(frames):
        Image.fromarray(frame, "RGBA").save(folder / "frames" / f"frame_{n:03d}.png")
    Image.fromarray(sprite, "RGBA").save(folder / "sprite.png")
    record = {"schema": motion.FRAMES_SCHEMA, "clip": {"frames": len(frames), "fps": "24/1"}, "sprite": {"path": "sprite.png"},
              "spriteAt": list(at), "anchor": [at[0] + 8.0, at[1] + 24.0], "canvas": [frames[0].shape[1], frames[0].shape[0]],
              "job": {"action": "walk", "actionKind": "loop"}, "keyColor": "magenta"}
    (folder / "frames.json").write_text(json.dumps(record), encoding="utf-8")
    return folder


def test_measure_finds_the_footfalls_the_step_the_speed_and_the_drawings_to_take(tmp_path):
    frames, sprite, at = walk_frames(steps=6, pairs=4, still=4)
    folder = frames_folder(tmp_path / "walk", frames, sprite, at)
    out = tmp_path / "measure"
    found = ok("measure", "--frames-dir", folder, "--output-dir", out)
    assert found["facing"] == "right" and found["footfalls"] == [4 + 6 * n for n in range(8)] and found["stepFrames"] == 6.0
    assert found["onTwos"] is False and found["repeatingFrames"] == 0 and found["warnings"] == []
    assert found["speedPxPerSecond"] == 24.0                    # the standing foot goes back one cell a frame, 24 frames a second
    assert [found["stepPair"][k] for k in ("from", "to", "cellsThatDiffer")] == [34, 46, 0]     # even steps, the latest pair
    assert found["marks"].startswith("footfalls") and found["stepByLags"] == [6, 12]
    assert found["pick"] == [34, 35, 37, 38, 40, 41, 43, 44] and found["msList"] == [42, 83] * 4
    assert found["finish"] == "--pick 34,35,37,38,40,41,43,44 --ms-list 42,83,42,83,42,83,42,83 --loop cycle"
    record = json.loads((out / "measure.json").read_text(encoding="utf-8"))
    assert record["schema"] == motion.WALK_SCHEMA and record["legsShow"] == found["pick"] and record["stepSeconds"] == 0.25
    assert Image.open(out / "legs.png").width > 4 * 16 and sorted(p.name for p in out.iterdir()) == ["legs.png", "measure.json"]
    three = ok("measure", "--frames-dir", folder, "--per-step", 3, "--show", "4,10,16", "--output-dir", tmp_path / "three")
    assert three["pick"] == [34, 36, 38, 40, 42, 44] and three["msList"] == [83] * 6
    done = ok("finish", "--frames-dir", folder, "--name", "toy_walk", *found["finish"].split(), "--no-package", "--output-dir",
              tmp_path / "set")
    assert done["videoFrames"] == found["pick"] and done["durationsMs"] == found["msList"] and done["loopPolicy"] == "cycle"


def test_measure_reads_a_walk_to_the_left_and_a_clip_on_twos(tmp_path):
    frames, sprite, at = walk_frames(steps=6, pairs=4, still=4, facing="left")
    left = ok("measure", "--frames-dir", frames_folder(tmp_path / "left", frames, sprite, at), "--output-dir", tmp_path / "m-left")
    assert left["facing"] == "left" and left["footfalls"] == [4 + 6 * n for n in range(8)] and left["speedPxPerSecond"] == 24.0
    single, sprite, at = walk_frames(steps=6, pairs=4, still=2)
    ones = ok("measure", "--frames-dir", frames_folder(tmp_path / "ones", single, sprite, at), "--output-dir", tmp_path / "m-ones")
    frames, sprite, at = walk_frames(steps=6, pairs=4, still=2, twice=True)
    twos = ok("measure", "--frames-dir", frames_folder(tmp_path / "twos", frames, sprite, at), "--output-dir", tmp_path / "m-twos")
    assert twos["onTwos"] is True and twos["stepFrames"] == 12.0 and twos["speedPxPerSecond"] == 12.0
    assert all(b - a >= 2 for a, b in zip(twos["pick"], twos["pick"][1:]))            # never a frame and its repeat
    assert [frames[k].tobytes() for k in twos["pick"]] == [single[k].tobytes() for k in ones["pick"]]    # the same drawings
    assert ones["msList"] == [42, 83] * 4 and twos["msList"] == [83, 167] * 4 and sum(twos["msList"]) == 1000
    still = [frames[0]] * 30
    none = ok("measure", "--frames-dir", frames_folder(tmp_path / "still", still, sprite, at), "--output-dir", tmp_path / "m-still")
    assert none["pick"] is None and none["finish"] is None and "no step was found" in none["warnings"][0]
    poled, sprite, at = walk_frames(steps=6, pairs=4, still=4, pole=True)           # a staff set on the ground in front
    staff = ok("measure", "--frames-dir", frames_folder(tmp_path / "pole", poled, sprite, at), "--output-dir", tmp_path / "m-pole")
    assert staff["footfalls"] == left["footfalls"] and staff["speedPxPerSecond"] == 24.0 and staff["warnings"] == []
    assert "--per-step" in fails("measure", "--frames-dir", tmp_path / "left", "--per-step", 1, "--output-dir", tmp_path / "m1")
    assert "outside 0.." in fails("measure", "--frames-dir", tmp_path / "left", "--show", "3,999", "--output-dir", tmp_path / "m2")
    assert "holds no frames.json" in fails("measure", "--frames-dir", tmp_path, "--output-dir", tmp_path / "m3")
    assert not any((tmp_path / name).exists() for name in ("m1", "m2", "m3"))


# --------------------------------------------------------------------------- a walk toward or away from the viewer

def lifted_step(sprite: np.ndarray, side: str, cells: int) -> np.ndarray:
    """The toy sprite with the foot on the viewer's left (L) or right (R) ``cells`` cells off the ground (its leg
    shorter by that, its new last row outlined)."""
    step = sprite.copy()
    h, w = sprite.shape[:2]
    cols = slice(0, w // 2) if side == "L" else slice(w // 2, w)
    if cells:
        step[h - cells:, cols] = 0
        last = step[h - cells - 1, cols]
        last[last[:, 3] > 0, :3] = LINE
    return step


def front_walk(stride: int = 16, strides: int = 4, still: int = 4, alternate: bool = True, size=(24, 30), at=(4, 3)):
    """Frames of a walk toward the viewer on a canvas: a frame with both feet down, the foot on the viewer's left
    lifted (one cell, then two, then one), both down, the right lifted; ``stride`` frames a pair. Without ``alternate``
    the legs only open and close: both feet stay on the ground."""
    sprite = toy_sprite()
    half = stride // 2
    run = [1] + [2] * (half - 3) + [1]
    if alternate:
        pattern = [lifted_step(sprite, "L", 0)] + [lifted_step(sprite, "L", c) for c in run] + \
                  [lifted_step(sprite, "R", 0)] + [lifted_step(sprite, "R", c) for c in run]
    else:
        spread = np.zeros_like(sprite)
        spread[:, 1:] = sprite[:, :-1]
        spread[:18] = sprite[:18]
        pattern = [sprite] * half + [spread] * half
    drawings = [sprite] * still + pattern * strides + [sprite] * still
    return [on_canvas(d, size, at) for d in drawings], sprite, at


def front_folder(folder: Path, frames, sprite, at, facing: str | None = "front") -> Path:
    frames_folder(folder, frames, sprite, at)
    record = json.loads((folder / "frames.json").read_text(encoding="utf-8"))
    record["job"]["facing"] = facing
    (folder / "frames.json").write_text(json.dumps(record), encoding="utf-8")
    return folder


def test_measure_reads_a_front_walks_stride_from_which_foot_is_lifted(tmp_path):
    frames, sprite, at = front_walk()
    folder = front_folder(tmp_path / "front", frames, sprite, at)
    found = ok("measure", "--frames-dir", folder, "--output-dir", tmp_path / "m")      # the job says front
    assert found["facing"] == "front" and found["warnings"] == [] and found["speedPxPerSecond"] is None
    assert found["lifted"][4:20] == "." + "L" * 7 + "." + "R" * 7
    pair = found["stepPair"]
    assert pair["to"] - pair["from"] == 16 and pair["cellsThatDiffer"] == 0
    assert found["pick"] == list(range(pair["from"], pair["to"], 2)) and found["msList"] == [83, 84, 83, 84, 83, 83, 84, 83]
    assert found["finish"].endswith("--loop cycle --facing front") and found["stepFrames"] == 8.0
    record = json.loads((tmp_path / "m" / "measure.json").read_text(encoding="utf-8"))
    assert record["series"]["liftedLeft"][4:12] == [0, 1, 2, 2, 2, 2, 2, 1] and "foot is lifted" in record["look"]
    side = ok("measure", "--frames-dir", folder, "--facing", "back", "--per-step", 2, "--output-dir", tmp_path / "back")
    assert side["facing"] == "back" and len(side["pick"]) == 4
    opened, sprite, at = front_walk(alternate=False)
    none = ok("measure", "--frames-dir", front_folder(tmp_path / "open", opened, sprite, at, facing="down"),
              "--output-dir", tmp_path / "m-open")
    assert none["pick"] is None and none["finish"] is None and "do not take turns" in none["warnings"][0]


def test_finish_picks_a_front_walks_stride_gives_even_times_and_locks_head_and_torso(tmp_path):
    frames, sprite, at = front_walk()
    folder = front_folder(tmp_path / "front", frames, sprite, at, facing=None)       # an older job: --facing says it
    done = ok("finish", "--frames-dir", folder, "--name", "toy_down", "--facing", "down", "--total-ms", 500, "--head-rows",
              HEAD_ROWS, "--closed-outline", "--output-dir", tmp_path / "set")
    assert done["walkView"] == "front" and done["picked"]["by"] == "lifted feet" and done["picked"]["period"] == 16
    assert len(done["videoFrames"]) == 8 and done["durationsMs"] == [63, 62] * 4 and done["warnings"] == []
    assert all(done["headLocked"]) and all(done["bodyLocked"])
    info = json.loads((tmp_path / "set" / "motion.json").read_text(encoding="utf-8"))
    assert info["walkView"] == "front" and info["bodyLock"]["from"].startswith("torso ") and info["picked"]["stride"]["frames"] == 16
    bare = ok("finish", "--frames-dir", folder, "--name", "toy_down", "--facing", "front", "--no-package",
              "--output-dir", tmp_path / "bare")
    assert bare["durationsMs"] == [83, 84, 83, 84, 83, 83, 84, 83] and "--head-rows" in bare["warnings"][0]
    named = ok("finish", "--frames-dir", folder, "--name", "toy_down", "--facing", "front", "--pick", "20,24,28,32",
               "--no-package", "--output-dir", tmp_path / "named")
    assert named["durationsMs"] == [167, 167, 166, 167]          # 16 frames at 24 fps shared evenly


def test_sets_become_the_drawings_a_game_reads_by_name(tmp_path):
    Image.fromarray(toy_sprite(), "RGBA").save(tmp_path / "toy.png")
    ok("breath", "--sprite", tmp_path / "toy.png", "--name", "toy", "--no-package", "--output-dir", tmp_path / "idle")
    # a jump: standing, two drawings with the feet off the ground, standing
    frames, folder = [on_canvas(toy_sprite(), (24, 40), (4, 14 - up)) for up in (0, 6, 9, 0)], tmp_path / "leap"
    (folder / "clean").mkdir(parents=True)
    for number, frame in enumerate(frames):
        Image.fromarray(frame, "RGBA").save(folder / "clean" / f"frame_{number:03d}.png")
    (folder / "motion.json").write_text(json.dumps({"anchor": [12.0, 38.0], "durationsMs": [80] * 4}), encoding="utf-8")
    done = ok("poses", "--from", f"stand={tmp_path / 'idle'}", "--from", f"top={folder}:1,2", "--from", f"leap={folder}:0,1", "--from", f"land={folder}:3", "--air", "top",
              "--output-dir", tmp_path / "set")
    assert set(done["poses"]) == {"stand1", "stand2", "top1", "top2", "leap1", "leap2", "land"} and done["poses"]["land"] == [16, 24]
    told = json.loads((tmp_path / "set" / "poses.json").read_text(encoding="utf-8"))["poses"]
    assert {name: (place["x"], place["y"]) for name, place in told.items()} == {"stand1": (-8, 0), "stand2": (-8, 0), "top1": (-8, 0), "top2": (-8, 0), "leap1": (-8, 0), "leap2": (-8, 6), "land": (-8, 0)}
    assert (rgba(tmp_path / "set" / told["top2"]["file"]) == toy_sprite()).all()
    for wrong, words in ((["--from", f"top={folder}:7"], "0 to 3"), (["--from", f"to p={folder}"], "NAME=FOLDER"), (["--from", f"top={tmp_path / 'none'}"], "no motion.json"),
                         (["--from", f"top={folder}", "--air", "fall"], "a name of its own"), (["--from", f"top={folder}:a"], "numbers of drawings")):
        assert words in fails("poses", *wrong, "--output-dir", tmp_path / "wrong")
    assert not (tmp_path / "wrong").exists()


def test_a_jump_can_be_asked_for(tmp_path):
    Image.fromarray(toy_sprite(), "RGBA").save(tmp_path / "toy.png")
    ok("prepare", "--sprite", tmp_path / "toy.png", "--action", "jump", "--facing", "right", "--output-dir", tmp_path / "job")
    words = (tmp_path / "job" / "prompt.txt").read_text(encoding="utf-8")
    assert "ONE jump straight up in place" in words and "keep the big square pixels" in words
    job = json.loads((tmp_path / "job" / "registration_job.json").read_text(encoding="utf-8"))
    assert job["referenceOffset"][1] >= .4 * 24 * job["referenceScale"]                                       # room for the way up


def test_walk4_makes_four_beats_from_one_step_mirrored_one_cell_lower(tmp_path):
    sprite = toy_sprite()
    Image.fromarray(sprite, "RGBA").save(tmp_path / "hero.png")
    step = lifted_step(sprite, "L", 2)
    Image.fromarray(step, "RGBA").save(tmp_path / "step.png")
    (tmp_path / "step.json").write_text(json.dumps({"masterAt": [0, 0]}), encoding="utf-8")
    out = tmp_path / "walk"
    done = ok("walk4", "--sprite", tmp_path / "hero.png", "--step", tmp_path / "step.png", "--name", "hero_down",
              "--head-rows", HEAD_ROWS, "--output-dir", out)
    assert done["frames"] == 4 and done["durationsMs"] == [125] * 4 and done["loopPolicy"] == "cycle"
    assert done["axis"] == 7.5 and done["hip"] == 17 and done["frameSize"] == [18, 26]      # the outline mirrors exactly;
    assert done["axisMiss"] == int((sprite[17:] != sprite[17:, ::-1]).any(axis=2).sum())    # the colours do not
    assert done["anchor"] == [8.0 + 1, 24 + 1] and done["cellsTaken"] > 0
    stand, a, again, b = (rgba(out / "clean" / f"frame_{n:03d}.png")[1:-1, 1:-1] for n in range(4))
    assert (stand == sprite).all() and (again == sprite).all()
    assert (a[1:1 + HEAD_ROWS] == sprite[:HEAD_ROWS]).all() and not a[0].any()          # one cell lower, the head kept
    assert (b[1:1 + HEAD_ROWS] == sprite[:HEAD_ROWS]).all()

    def lowest(drawing, cols):
        return int(np.where(drawing[:, cols, 3].any(axis=1))[0].max())

    left, right = slice(0, 8), slice(8, 16)
    assert lowest(a, left) < lowest(a, right) == 23              # step A: the foot on the viewer's left is lifted
    assert lowest(b, right) < lowest(b, left) == 23              # the mirrored step lifts the other foot
    assert lowest(a, left) == lowest(b, right)
    info = json.loads((out / "motion.json").read_text(encoding="utf-8"))
    assert info["picked"]["mode"] == "walk4" and info["picked"]["axisTwice"] == 15 and info["videoFrames"] == []
    assert info["madeFrom"]["stepAt"] == [0, 0] and (out / "package" / "animation.json").is_file()
    assert info["keyResidue"]["ownColoursOnly"] is True                 # the sprite's and the step's colours only
    flat = ok("walk4", "--sprite", tmp_path / "hero.png", "--step", tmp_path / "step.png", "--name", "hero_down",
              "--no-bob", "--ms-list", "150,100,150,100", "--no-package", "--output-dir", tmp_path / "flat")
    assert flat["durationsMs"] == [150, 100, 150, 100] and flat["rowTakenOut"] is None
    assert (rgba(tmp_path / "flat" / "clean" / "frame_001.png")[1:-1, 1:-1] == step).all()
    Image.fromarray(sprite, "RGBA").save(tmp_path / "same.png")
    assert "changes nothing" in fails("walk4", "--sprite", tmp_path / "hero.png", "--step", tmp_path / "same.png",
                                      "--name", "x", "--output-dir", tmp_path / "w1")
    other = sprite.copy()
    other[..., :3] = 255 - other[..., :3]
    Image.fromarray(other, "RGBA").save(tmp_path / "other.png")
    assert "no pose of this sprite" in fails("walk4", "--sprite", tmp_path / "hero.png", "--step", tmp_path / "other.png",
                                             "--name", "x", "--output-dir", tmp_path / "w2")
    assert "four whole durations" in fails("walk4", "--sprite", tmp_path / "hero.png", "--step", tmp_path / "step.png",
                                           "--name", "x", "--ms-list", "100,100", "--output-dir", tmp_path / "w3")
    assert not any((tmp_path / name).exists() for name in ("w1", "w2", "w3"))


# --------------------------------------------------------------------------- breath: an idle made from the sprite

def test_breath_lowers_the_upper_part_by_one_cell_and_keeps_the_feet(tmp_path):
    sprite = toy_sprite()
    Image.fromarray(sprite, "RGBA").save(tmp_path / "hero.png")
    out = tmp_path / "idle"
    done = ok("breath", "--sprite", tmp_path / "hero.png", "--name", "hero_idle", "--output-dir", out)
    assert done["frames"] == 2 and done["durationsMs"] == [620, 520] and done["loopPolicy"] == "cycle"
    assert done["frameSize"] == [16 + 2, 24 + 2] and done["anchor"] == [8.0 + 1, 24 + 1]        # one empty cell around
    row = done["rowTakenOut"]
    assert 17 <= row < 21                                       # a row of the lower legs
    still, down = rgba(out / "clean" / "frame_000.png"), rgba(out / "clean" / "frame_001.png")
    assert not still[0].any() and not still[-1].any() and not still[:, 0].any() and not still[:, -1].any()
    still, down = still[1:-1, 1:-1], down[1:-1, 1:-1]
    assert (still == sprite).all()
    assert (down[1:row + 1] == sprite[:row]).all() and not down[0, :, 3].any()        # what is above came down one cell
    assert (down[row + 1:] == sprite[row + 1:]).all()                                 # what is below stands
    info = json.loads((out / "motion.json").read_text(encoding="utf-8"))
    assert info["schema"] == motion.MOTION_SCHEMA and info["picked"]["mode"] == "breath" and info["anchor"] == [9.0, 25.0]
    assert info["videoFrames"] == [] and info["frames"] is None and info["totalMs"] == 1140
    selection = json.loads((out / "selection.json").read_text(encoding="utf-8"))
    assert selection["durations_ms"] == [620, 520] and selection["loopPolicy"] == "cycle"
    manifest = json.loads((out / "package" / "animation.json").read_text(encoding="utf-8"))
    assert manifest["frameCount"] == 2 and manifest["sourceAnchor"] == [9.0, 25.0] and (out / "review.png").is_file()
    qa = json.loads((out / "package" / "animation-qa.json").read_text(encoding="utf-8"))
    assert [c["status"] for c in qa["checks"] if c["id"] == "edge_touch_frames"] == ["pass"]     # no drawing touches its frame


def test_breath_brings_a_hanging_blade_down_whole_and_takes_its_options(tmp_path):
    armed = with_blade(toy_sprite(), 8)
    Image.fromarray(armed, "RGBA").save(tmp_path / "armed.png")
    (tmp_path / "armed.json").write_text(json.dumps({"key": "green"}), encoding="utf-8")
    out = tmp_path / "idle"
    done = ok("breath", "--sprite", tmp_path / "armed.png", "--name", "armed_idle", "--ms-list", "500,400", "--rows", "18,20",
              "--no-package", "--output-dir", out)
    assert done["anchor"] == [17.0, 25] and done["durationsMs"] == [500, 400] and done["rowTakenOut"] in (18, 19)
    down = rgba(out / "clean" / "frame_001.png")[1:-1, 1:-1]
    row = done["rowTakenOut"]
    blade, moved = armed[:, :8], down[:, :8]                    # the blade's columns left of the body
    assert (moved[1:] == blade[:-1]).all() and not moved[0, :, 3].any()     # the whole blade one cell lower; its tip's last
    assert (down[row + 1:, 8:] == armed[row + 1:, 8:]).all()                # row is cut at the ground; the feet stand
    assert LINE == tuple(int(v) for v in moved[-1, 1, :3])                  # the blade is still drawn in its own colour
    assert not (out / "package").exists()
    assert "two whole durations" in fails("breath", "--sprite", tmp_path / "armed.png", "--name", "x", "--ms-list", "500",
                                          "--output-dir", tmp_path / "b1")
    assert "--rows is A,B" in fails("breath", "--sprite", tmp_path / "armed.png", "--name", "x", "--rows", "18", "--output-dir",
                                    tmp_path / "b2")
    assert "no row to take out" in fails("breath", "--sprite", tmp_path / "armed.png", "--name", "x", "--rows", "30,40",
                                         "--output-dir", tmp_path / "b3")
    assert "does not exist" in fails("breath", "--sprite", tmp_path / "none.png", "--name", "x", "--output-dir", tmp_path / "b4")
    assert not any((tmp_path / name).exists() for name in ("b1", "b2", "b3", "b4"))


# --------------------------------------------------------------------------- finish: an idle

def test_finish_gives_an_idle_one_second_at_least_and_a_still_body(tmp_path):
    sprite = toy_sprite()
    size, at = (24, 30), (4, 3)
    frames = shimmering_idle(sprite, size, at, 72, every=6)            # 3 s at 24 fps: the arm swings every quarter second
    folder = frames_folder(tmp_path / "frames", frames, sprite, at)
    record = json.loads((folder / "frames.json").read_text(encoding="utf-8"))
    record["job"] = {"action": "idle", "actionKind": "loop"}
    (folder / "frames.json").write_text(json.dumps(record), encoding="utf-8")
    done = ok("finish", "--frames-dir", folder, "--name", "toy_idle", "--count", 6, "--head-rows", HEAD_ROWS, "--no-package",
              "--output-dir", tmp_path / "idle")
    assert done["picked"]["mode"] == "cycle" and done["picked"]["shortest"] == 24 and done["picked"]["period"] >= 24
    assert done["bodyLocked"] == [True] * 6 and done["headLocked"] == [True] * 6
    info = json.loads((tmp_path / "idle" / "motion.json").read_text(encoding="utf-8"))
    assert info["bodyLock"]["from"] == "auto" and info["bodyLock"]["cells"] > 0
    x0, y0 = info["trimmedTo"][:2]
    assert done["breathed"] == [False] * 3 + [True] * 3 and done["picked"]["breath"]["lowered"] == [3, 4, 5]
    for n in range(6):                         # the shimmer is gone from the body; the loop's second half breathes out
        drawn = rgba(tmp_path / "idle" / "clean" / f"frame_{n:03d}.png")
        down = 1 if n >= 3 else 0
        body = drawn[at[1] - y0 + 10 + down:at[1] - y0 + 16 + down, at[0] - x0 + 4:at[0] - x0 + 11]
        assert (body == sprite[10:16, 4:11]).all(), n
    assert done["warnings"] == [] and done["drift"]["worst"] < motion.IDLE_DRIFT          # a shimmer is no redraw
    still = ok("finish", "--frames-dir", folder, "--name", "toy_idle", "--count", 6, "--breathe", "off", "--no-package",
               "--output-dir", tmp_path / "still")
    assert still["breathed"] is None and "breath" not in still["picked"]
    assert "--breathe on is for a loop" in fails("finish", "--frames-dir", folder, "--name", "x", "--pick", "0,1,2",
                                                 "--breathe", "on", "--output-dir", tmp_path / "f2")
    off = ok("finish", "--frames-dir", folder, "--name", "toy_idle", "--count", 6, "--body-lock", "off", "--no-package",
             "--output-dir", tmp_path / "off")
    assert off["bodyLocked"] is None
    boxed = ok("finish", "--frames-dir", folder, "--name", "toy_idle", "--pick", "0,1,2", "--body-box", "4,10,11,16",
               "--no-package", "--output-dir", tmp_path / "boxed")
    assert boxed["bodyLocked"] == [True] * 3
    assert "--body-box" in fails("finish", "--frames-dir", folder, "--name", "x", "--body-box", "0,0,17,9", "--output-dir",
                                 tmp_path / "f1")


# --------------------------------------------------------------------------- torn drawings, painted again

def test_torn_frames_have_a_bare_outline_or_colours_the_sprite_does_not_have():
    records = [{"index": n, "bareEdge": 0.01 * (n % 3), "foreignShare": 0.02} for n in range(20)]
    assert motion.torn_frames(records) == []
    records[7]["bareEdge"], records[12]["foreignShare"] = 0.2, 0.3
    assert motion.torn_frames(records) == [7, 12]
    assert motion.torn_frames([{"index": 0, "cells": 5}] * 3) == []                 # read by an older version


def test_added_shapes_are_thin_white_ones_without_a_line_and_not_a_sleeve():
    key = np.array([255.0, 0.0, 255.0])
    seen = np.zeros((30, 60, 3), np.float32)
    opaque = np.zeros((30, 60), bool)
    opaque[4:26, 4:26] = True                                                         # a dark body with a white sleeve in its lines
    seen[4:26, 4:26] = 30
    seen[8:14, 8:20] = 250
    opaque[5:25, 40:42] = True                                                        # the arc: white, half of it key shining through
    seen[5:25, 40], seen[5:25, 41] = (255, 255, 255), (255, 150, 255)
    opaque[2:4, 50:53] = True                                                         # crumbs
    seen[2:4, 50:53] = 255
    white = motion.white_cells(opaque, seen, key)
    assert white[8:14, 8:20].all() and white[5:25, 40:42].all()
    assert not motion.white_cells(opaque, np.full_like(seen, (250, 200, 40)), key).any()          # a yellow coat
    found = motion.added_shapes(opaque, white)
    assert found[5:25, 40:42].all() and found.sum() == 40


@pytest.mark.ffmpeg
def test_a_torn_drawing_is_marked_painted_again_and_put_in_its_place(tmp_path):
    require_ffmpeg()
    poses = script_path("generate2dsprite", "key_poses")
    room = load_script("generate2dsprite", "key_poses").ROOM
    Image.fromarray(toy_sprite(), "RGBA").save(tmp_path / "hero.png")
    ok("prepare", "--sprite", tmp_path / "hero.png", "--action", "attack", "--canvas", "%d,%d" % CANVAS, "--scale", 8, "--subject",
       "a toy  knight", "--key", "magenta", "--output-dir", tmp_path / "job")
    job = json.loads((tmp_path / "job" / "registration_job.json").read_text(encoding="utf-8"))
    assert job["subject"] == "a toy knight"
    scale, (ox, oy) = job["referenceScale"], job["referenceOffset"]
    at = (6, 4)
    size = (16 + 2 * at[0], 24 + 2 * at[1])
    torn = pose(2, size, at)
    torn[at[1] + 2:at[1] + 20, at[0] + 16:at[0] + 18] = 255                           # a white arc beside the body
    drawn = [pose(0, size, at), pose(2, size, at), torn]
    frames = [video_frame(cells, scale, (ox - at[0] * scale, oy - at[1] * scale), CANVAS) for cells in drawn]
    av.encode_h264_loop([frames[n] for n in [0] * 5 + [1] * 5 + [2] * 3 + [0] * 5], tmp_path / "clip.mp4", "24/1", crf=10)
    read = ok("frames", "--clip", tmp_path / "clip.mp4", "--job", tmp_path / "job", "--output-dir", tmp_path / "frames")
    assert read["torn"] == [10, 11, 12]
    pick = ("finish", "--frames-dir", tmp_path / "frames", "--name", "toy_hit", "--pick", "0,8,11", "--no-package")
    draft = ok(*pick, "--output-dir", tmp_path / "draft")
    assert draft["torn"] == [11] and "again.json" in draft["warnings"][0]
    plan = json.loads(Path(draft["again"]).read_text(encoding="utf-8"))
    assert plan["rows"] == 24 and plan["who"] == "a toy knight" and list(plan["poses"]) == ["f011"]
    assert plan["poses"]["f011"] == {"clip": "clip", "frame": 11, "say": "", "erase": "f011-added.png"}
    refused = run_cli([poses, "ask", "--plan", draft["again"], "--output-dir", str(tmp_path / "ask")])
    assert refused.returncode == 1 and '"say"' in refused.stderr                      # somebody has to look at the frame
    plan["poses"]["f011"]["say"] = "it holds an arm out"
    Path(draft["again"]).write_text(json.dumps(plan), encoding="utf-8")
    asked = run_cli([poses, "ask", "--plan", draft["again"], "--output-dir", str(tmp_path / "ask")])
    assert asked.returncode == 0, asked.stderr
    record = json.loads((tmp_path / "ask" / "ask.json").read_text(encoding="utf-8"))
    cell, (columns, rows) = record["poses"]["f011"]["cell"], record["poses"]["f011"]["cells"]
    assert abs(columns - 2 * room - 16) < 2.1                                         # the arc is not part of the pose
    key = {"green": (0, 255, 0), "magenta": (255, 0, 255), "blue": (0, 0, 255)}[record["key"]]
    page = Image.new("RGB", tuple(record["poses"]["f011"]["picture"]), key)            # the painter
    cells = Image.fromarray(pose(2, (16, 24), (0, 0)), "RGBA").resize((round(16 * cell), round(24 * cell)), Image.Resampling.NEAREST)
    page.paste(cells, (round((columns - 16) / 2 * cell), round((rows - room - 24) * cell)), cells)
    page.save(tmp_path / "painted.png")
    done = run_cli([poses, "read", "--plan", draft["again"], "--ask", str(tmp_path / "ask"), "--image",
                    f"f011={tmp_path / 'painted.png'}", "--output-dir", str(tmp_path / "set")])
    assert done.returncode == 0, done.stderr
    final = ok(*pick, "--again", tmp_path / "set", "--output-dir", tmp_path / "final")
    assert final["torn"] == [] and final["paintedAgain"] == [11] and final["again"] is None
    clean, painted = (rgba(tmp_path / "final" / "clean" / f"frame_00{n}.png") for n in (1, 2))
    assert clean.shape == painted.shape and (clean == painted).all(-1).mean() > .95    # the same pose from a frame that was not torn
    info = json.loads((tmp_path / "final" / "motion.json").read_text(encoding="utf-8"))
    assert info["paintedAgain"]["frames"] == [11] and info["anchor"][1] == info["frameSize"][1] - 1
    assert "frame 11 is not among the picked" in fails("finish", "--frames-dir", tmp_path / "frames", "--name", "toy_hit", "--pick", "0,8",
                                                       "--again", tmp_path / "set", "--output-dir", tmp_path / "none")


def test_drift_of_counts_what_a_model_redrew_and_not_a_bob():
    sprite = toy_sprite()
    size, at = (24, 30), (4, 3)
    rest = on_canvas(sprite, size, at)
    assert motion.drift_of(rest, sprite, at) == 0.0
    assert motion.drift_of(np.roll(rest, -1, axis=0), sprite, at) == 0.0                 # the figure one cell up
    redrawn = rest.copy()
    body = redrawn[at[1] + 8:at[1] + 18, at[0] + 2:at[0] + 14]
    body[(body[..., 3] > 0) & ~(body[..., :3] == np.asarray(LINE)).all(axis=2), :3] = (60, 200, 220)   # a new colour
    cells = int((sprite[..., 3] > 0).sum())
    changed = int(((sprite[8:18, 2:14, 3] > 0) & ~(sprite[8:18, 2:14, :3] == np.asarray(LINE)).all(axis=2)).sum())
    assert motion.drift_of(redrawn, sprite, at) == round(changed / cells, 4) > motion.IDLE_DRIFT
    lost = rest.copy()
    lost[at[1] + 20:at[1] + 24, at[0]:at[0] + 16] = 0                                    # the feet are gone
    assert 0 < motion.drift_of(lost, sprite, at) < motion.IDLE_DRIFT


def test_finish_says_when_an_idle_clip_redrew_the_figure(tmp_path):
    sprite = toy_sprite()
    size, at = (30, 30), (10, 3)
    frames = []
    for i in range(48):
        frame = on_canvas(sprite, size, at)
        if i % 12:                                   # between two rests the model swings the cloth out: shapes the lock
            frame[at[1] + 8:at[1] + 22, at[0] - 6:at[0], :3] = COLOURS[i % len(COLOURS)]       # cannot give back
            frame[at[1] + 8:at[1] + 22, at[0] - 6:at[0], 3] = 255
        frames.append(frame)
    folder = frames_folder(tmp_path / "frames", frames, sprite, at)
    record = json.loads((folder / "frames.json").read_text(encoding="utf-8"))
    record["job"] = {"action": "idle", "actionKind": "loop"}
    (folder / "frames.json").write_text(json.dumps(record), encoding="utf-8")
    done = ok("finish", "--frames-dir", folder, "--name", "toy_idle", "--count", 6, "--no-package", "--output-dir",
              tmp_path / "idle")
    assert done["drift"]["mean"] > motion.IDLE_DRIFT and "the clip redrew the figure" in done["warnings"][0]
    info = json.loads((tmp_path / "idle" / "motion.json").read_text(encoding="utf-8"))
    assert info["warnings"] == done["warnings"] and len(info["drift"]) == len(info["clipDrift"]) == 6
    shimmer = shimmering_idle(sprite, size, at, 48, every=6)            # colours only: the lock gives them back
    calm = frames_folder(tmp_path / "calm", shimmer, sprite, at)
    (calm / "frames.json").write_text(json.dumps({**record, "job": record["job"]}), encoding="utf-8")
    quiet = ok("finish", "--frames-dir", calm, "--name", "toy_idle", "--count", 6, "--no-package", "--output-dir",
               tmp_path / "quiet")
    assert quiet["warnings"] == [] and quiet["drift"]["mean"] < quiet["drift"]["clipMean"]


def test_prepare_asks_a_pixel_idle_for_the_figure_as_it_is(tmp_path):
    Image.fromarray(toy_sprite(), "RGBA").save(tmp_path / "hero.png")
    done = ok("prepare", "--sprite", tmp_path / "hero.png", "--action", "idle", "--canvas", "%d,%d" % CANVAS, "--output-dir",
              tmp_path / "job")
    words = Path(done["prompt"]).read_text(encoding="utf-8")
    assert "The figure stays exactly as in the first frame" in words and "the clothes keep their shape" in words
    assert "two slow sways of the loose ends" in words and "breathing is clearly visible" not in words
    assert "nothing is added" in words and "scarf" not in words       # named, a scarf was given to a robot
    assert done["room"] is None                                       # an idle does not reach out
    assert not any("weak-amplitude" in w for w in done["warnings"])   # nearly still on purpose: the breath comes later


def test_breathe_drawing_gives_a_clips_drawing_the_sprites_breath():
    sprite = toy_sprite()
    size, at = (30, 30), (4, 3)
    down, info = motion.breath_drawing(sprite)
    drawing = with_arm(on_canvas(sprite, size, at), (at[0] + 17, at[1] + 10))       # a swaying end beside the sprite
    motion.breathe_drawing(drawing, sprite, at, info["rowTakenOut"])
    assert (drawing[at[1]:at[1] + 24, at[0]:at[0] + 16] == down).all()               # the sprite's own breath ...
    arm = with_arm(np.zeros((30, 30, 4), np.uint8), (at[0] + 17, at[1] + 10))       # ... and what sways comes down too
    assert (drawing[at[1] + 11:at[1] + 15, at[0] + 17:at[0] + 21] == arm[at[1] + 10:at[1] + 14, at[0] + 17:at[0] + 21]).all()


def test_finish_keeps_a_held_action_on_its_pose_and_ends_a_oneshot_at_the_stance(tmp_path):
    sprite = toy_sprite()
    size, at = (24, 30), (4, 3)
    rest = on_canvas(sprite, size, at)
    held = with_arm(rest, (at[0] + 12, at[1] + 11))
    cells = [(y, x) for y in range(at[1] + 11, at[1] + 15) for x in range(at[0] + 12, at[0] + 16)
             if (held[y, x] != rest[y, x]).any()]
    drift = []                                    # after the pose the clip drifts back by two cells a frame: no motion
    for k in range(1, 7):
        frame = held.copy()
        for y, x in cells[:2 * k]:
            frame[y, x] = rest[y, x]
        drift.append(frame)
    frames = [rest] * 8 + [with_arm(rest, (at[0] + 12, at[1] + 6 + i % 6)) for i in range(14)] + [held] * 6 + drift
    for kind, action, to_stance in (("oneshot", "attack", True), ("hold", "victory", False)):
        folder = frames_folder(tmp_path / f"frames-{kind}", frames, sprite, at)
        record = json.loads((folder / "frames.json").read_text(encoding="utf-8"))
        record["job"] = {"action": action, "actionKind": kind}
        (folder / "frames.json").write_text(json.dumps(record), encoding="utf-8")
        done = ok("finish", "--frames-dir", folder, "--name", "toy", "--mode", "action", "--count", 5, "--no-package",
                  "--output-dir", tmp_path / f"set-{kind}")
        ended = any(m["why"] == "nearer the stance" for m in done["picked"].get("moved", []))
        assert ended is to_stance, kind                                  # a victory keeps its pose at the end

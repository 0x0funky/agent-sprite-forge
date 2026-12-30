#!/usr/bin/env python3
"""Motion for a 1x pixel sprite: the frames of an image-to-video clip put back on the sprite's own grid and palette.

  prepare  The sprite on the provider canvas for one action: prepare_i2v_input.py --pixel-art (the sprite enlarged by
           a whole number on a flat key colour, so every sprite pixel is a known square of the video) with one more
           paragraph in the prompt that tells the video model to keep the pixels. Without --scale the largest whole
           scale is taken at which the action's room still lies inside the canvas. The root is the middle of the
           sprite's feet (a weapon held to one side does not move it); --anchor names another. Writes a new job
           folder; give its prompt.txt and input.png to generate2dmedia/scripts/route_media.py video (this script
           calls no provider).
  frames   The clip -> every frame as a 1x picture: the lattice is the job's (the first frame's shift is found once
           and kept for the whole clip, so what stands still stays on its cells; a model gives the picture back a
           few px beside the job's place, to either side, and the first frame shows the sprite: the lattice is the
           one on which the sprite lies where the job put it), every cell gives the median of its
           inner part, a cell that is mostly key colour is empty, the key colour that compression blends into the
           figure's edge is unmixed, and every colour goes to the nearest colour of the sprite. Writes a new --output-dir: frames/frame_000.png ..., frames.json (per frame: cells, cells that
           were not flat, whether the figure touches the edge; the loop found in the clip) and frames-sheet.png
           (every frame with its number, cut to what the figure uses, for the host agent to LOOK at before it picks).
  finish   Pick the drawings (one cycle found in the clip, an action at equal steps of movement, or named frames),
           clean them (the sprite's own head put back where it fits, and a drawing whose head cannot be put back
           gives way to a neighbouring frame; islands off, single holes filled, the closed outline of a look that
           has one), trim them to what they use and write a new --output-dir: clean/frame_000.png ..., strip.png,
           selection.json (forge-frame-selection/v2), motion.json, review.png, and package/ (engine_export.py
           package: animation.json 3.0 with nearest sampling). A video model tears the fastest moments of a strike
           (white arcs, a lost face, a missing weapon). frames marks those ("torn"); when finish takes one, it also
           writes again.json, the plan with which generate2dsprite/scripts/key_poses.py has just those drawings painted
           again, and finish --again <the set key_poses.py read wrote> puts them in their places.
  measure  A walk or a run read BEFORE its drawings are picked: the footfalls (the frames at which the feet's front
           edge is farthest forward; a pole set on the ground is no foot, and when a blade's tip drags in front the
           toe-offs at the back edge are taken), the length of a step (checked against the lags at which the clip is
           like itself, and read from those alone when a robe hides the feet), the frames that only repeat the one
           before (a clip drawn "on twos"), the ground speed in game pixels a second (how fast the standing foot
           travels back), the pair of steps that closes best, and the drawings and durations to give to finish. Writes measure.json and
           legs.png (the legs of those drawings, enlarged, on the ground line). LOOK at legs.png: the leg in front
           at one footfall is the leg behind at the next. A move across the screen is made from a side view
           (pixel_look.py ask-view); a walk toward or away from the viewer is read from which foot is lifted
           (below).
  breath   An idle without a clip: the sprite and the sprite with its upper part one cell lower (one row of the
           lower legs is taken out, what hangs from the hand comes down whole), with one empty cell around them. A video model's breath is smaller
           than one sprite pixel, and where its clip does move it redraws the pose and the face; this idle keeps
           every cell of the sprite. Writes the same set as finish.
  walk4    A walk toward or away from the viewer without a clip: the classic four beats from the sprite and ONE step
           pose (pixel_look.py pose: one foot lifted, the arms swung): the sprite, the step, the sprite, the step
           mirrored about the feet's own axis (found by itself), each step one cell lower as breath lowers the upper
           part, 125 ms each by default. Only what the step changed in the legs and the arms is taken: the head rows
           (--head-rows) and the body over the hip (the middle half of the figure's width, or --body-box) stay the
           sprite's own cells. Writes the same set as finish. (A walk across the screen has no mirrored step: four
           drawings are the standing figure, a stride, the standing figure, the other stride, both strides painted
           with pixel_look.py ask-pose; more life comes from a clip of the side view.)
  poses    Finished sets as the drawings a game reads by name (poses.json: the figures of side_view.py and of the
           HD-2D stage): --from run=<set> makes run1, run2 ..., --from top=<set>:4,5 takes only these of its drawings
           (counted from 0). The lowest foot of a set stands on the ground; in a jump the game itself lifts the body,
           so the drawings named with --air are each set down on the ground.

A walk toward or away from the viewer (down and up on a top-down map; prepare --facing front|back): measure reads its
stride from which foot is lifted (no footfalls, no ground speed: the feet do not travel back), and finish picks such a
stride by itself, gives every drawing the same time and locks the body that stands still (give --head-rows too).

Frame numbers are 0-based video frames everywhere. Durations are whole milliseconds. Success prints one ASCII JSON
line; errors print "error: ..." and exit 1 and leave nothing behind; usage errors exit 2. Nothing is ever replaced.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any, Sequence

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import forge_av  # noqa: E402  (this skill's vendored copies)
import forge_core  # noqa: E402
import forge_pixelgrid as pg  # noqa: E402
import gait_loop  # noqa: E402

TOOL_NAME = "pixel_motion"
TOOL_VERSION = forge_core.FORGE_PACKAGE_VERSION
JOB_SCHEMA = "video2dsprite.registration_job.v1"
FRAMES_SCHEMA = "video2dsprite.pixel_frames.v1"
MOTION_SCHEMA = "video2dsprite.pixel_motion.v1"
WALK_SCHEMA = "video2dsprite.pixel_walk.v1"
SELECTION_SCHEMA = "forge-frame-selection/v2"
POSES_SCHEMA = "video2dsprite.pixel_poses.v1"
JOB_FILE, FRAMES_FILE, AGAIN_FILE = "registration_job.json", "frames.json", "again.json"
GREY = (90, 90, 102)
SMALL_CELL = 5            # px: cells under this are small for a video model
ONESHOT_MS = 80           # a drawing of an action when no duration is given
SHEET_COLUMNS = 12        # frames a row of frames-sheet.png
REVIEW_COLUMNS = 6        # pictures a row of review.png (the sprite first)
LOOPS = ("cycle", "oneshot", "pingpong")
FACINGS = ("left", "right", "front", "back", "down", "up")
IDLE_LOOP_S = 1.0         # s: an idle's loop lasts at least this long (a clip offered one of 0.42 s: it looks like a shiver)
SHORTEST, LONGEST = 10, 46  # video frames: the loops tried for any other action (two steps of a walk take about 0.5 s)
ROOM_ABOVE = 0.5          # of the sprite's height: room above the head for an action (a raised blade left the picture
                          # with 0.19 of it at a scale of 9; with 0.52, at 7, two cells touched the edge)
ROOM_ABOVE_LEAST = 0.2    # ... and the least kept when half the height would bring the scale under SMALL_CELL (a
                          # figure 108 cells tall gets 22 cells at a scale of 5 with its feet low, twice what it had)
ROOM_SIDE = 0.5           # of the sprite's width: room on each side for a thrust or a swing
PICK_NEAR = 2             # video frames either side of an action's picked frame among which a better one is looked for
SHARPER = 0.02            # a frame is taken instead when this share fewer of its cells are blurred (not flat)
LOCK_REACH = 2            # cells: an idle's body lock keeps this far off where an outline moves (hair, a tail, a cape)
TORN_EDGE = 0.05          # a frame is torn when this much more of its outline is light than in the clip's usual frames
                          # (white arcs, dust, a blade the blur bends; on five strikes every one of these lay above it) ...
TORN_COLOUR = 0.10        # ... or when this share of its inner cells, and twice the usual one, has colours of no cell of
                          # the sprite (blur)
LIGHT = 0.62              # OKLab lightness of a cell that is no dark line, at least LIGHTER above the sprite's own line
LIGHTER = 0.3
WHITE = 50.0              # RGB distance from white, or from white with key colour shining through: an arc the model added
ARC_DEEP = 4              # cells: such a shape is thin; a white sleeve it touches is not followed further
VISIBLE_COLOUR = 0.1      # OKLab distance: a cell whose colour differs from the sprite's by more shows (palette
                          # neighbours that compression swaps are nearer)
IDLE_DRIFT = 0.15         # an idle drawing that differs from the sprite on more than this share of its cells (lost,
                          # added or visibly recoloured) was redrawn by the model (idle clips measured 35-57 percent)

PIXEL_PARAGRAPH = ("This is low-resolution pixel art shown enlarged: in every frame keep the big square pixels, the flat "
                   "colours, the dark outline and the hard edges exactly as in the first frame; no smoothing, no blur, no "
                   "anti-aliasing, no new detail, no change of light.")
PIXEL_PARAGRAPH_DRAWN = ("This is low-resolution pixel art shown enlarged: in every frame keep the big square pixels, the flat "
                         "colours and the hard edges exactly as in the first frame, with no outline added around the figure; "
                         "no smoothing, no blur, no anti-aliasing, no new detail, no change of light.")


class MotionError(ValueError):
    """A refused input: printed as one "error: ..." line."""


def _hex(colour: Sequence[int]) -> str:
    return "#%02x%02x%02x" % (int(colour[0]), int(colour[1]), int(colour[2]))


def _rgb(text: str) -> tuple[int, int, int]:
    return tuple(int(text[i:i + 2], 16) for i in (1, 3, 5))


def _new_dir(path: str) -> Path:
    out = Path(path)
    if out.exists() and any(out.iterdir()):
        raise MotionError(f"{out} exists already; name a new folder (nothing is ever replaced)")
    out.mkdir(parents=True, exist_ok=True)
    return out


def _write_json(path: Path, data: Any) -> None:
    path.write_text(json.dumps(data, indent=1), encoding="utf-8", newline="\n")


def _run_json(argv: Sequence[str]) -> dict:
    """Run one of this skill's scripts; its last stdout line is its JSON result."""
    done = subprocess.run(list(argv), capture_output=True, text=True, encoding="utf-8", errors="replace")
    if done.returncode != 0:
        lines = [line for line in (done.stderr or done.stdout or "").strip().splitlines() if line.strip()]
        raise MotionError(f"{Path(argv[1]).name} failed: " + (lines[-1].removeprefix("error: ") if lines else f"exit {done.returncode}"))
    lines = [line for line in done.stdout.strip().splitlines() if line.strip()]
    try:
        return json.loads(lines[-1])
    except (IndexError, ValueError):
        raise MotionError(f"{Path(argv[1]).name} printed no JSON result") from None


# --------------------------------------------------------------------------- prepare

KEYS = (("magenta", (255, 0, 255)), ("green", (0, 255, 0)), ("blue", (0, 0, 255)))
LEANS = 40.0              # a cell whose key channels lead the others by this much is a colour of that key's family ...
OWN_MOST = 0.005          # ... and a sprite with more than this share of such cells fights that key (prepare_i2v_input)
RING_MOST = 0.01          # the share of edge cells that may lean to the key before the package counts key residue


def key_leanings(sprite: np.ndarray) -> dict:
    """Per key colour: the share of the sprite's edge cells that lean to it by the package gate's measure, and the
    share of all its cells that are a colour of that key's family."""
    opaque = sprite[..., 3] > 0
    ring = opaque & pg.edge_mask(opaque)
    if not ring.any():
        return {name: (0.0, 0.0) for name, _ in KEYS}
    edge, cells = sprite[ring][:, :3], sprite[opaque][:, :3]
    return {name: (round(float((pg.key_lead(edge, rgb) > pg.SPILL).mean()), 4),
                   round(float((pg.key_lead(cells, rgb) >= LEANS).mean()), 4)) for name, rgb in KEYS}


def quiet_key(sprite: np.ndarray) -> str | None:
    """The key colour for a sprite's clips: of the keys the sprite's own colours do not fight, the one its edge
    cells lean to least (a purplish edge on a magenta ground is counted as key residue in every frame), then
    magenta, green, blue in that order. None when it fights all three: the preparation then says so."""
    leans = key_leanings(sprite)
    free = [name for name, _ in KEYS if leans[name][1] <= OWN_MOST]
    return min(free, key=lambda name: leans[name][0]) if free else None


def fitting_scale(job: dict) -> int:
    """The largest whole scale, at most the job's, at which the action's padded room lies inside the canvas margin."""
    width, height = job["referenceCanvas"]
    margin = float(job["margin"])
    w, h = job["sourceSize"]
    ax, ay = job["sourceAnchor"]
    rx, ry = job["referenceRoot"]
    left, top, right, bottom = job["padding"]
    for scale in range(int(job["referenceScale"]), 1, -1):
        ox, oy = forge_core.round_half_up(rx - scale * ax), forge_core.round_half_up(ry - scale * ay)
        if (ox - scale * left >= margin and oy - scale * top >= margin and ox + scale * (w + right) <= width - margin
                and oy + scale * (h + bottom) <= height - margin):
            return scale
    return 1


def action_room(job: dict) -> dict | None:
    """Room for an action that reaches out (one whose template pads the figure: attack, cast, guard, hurt ...): the
    largest whole scale, at most the job's, at which the figure with ROOM_ABOVE of its height above it and ROOM_SIDE
    of its width on each side fits the canvas inside the margin, the feet as low as the template's room below them
    allows. When that scale is under SMALL_CELL and SMALL_CELL fits with ROOM_ABOVE_LEAST above, SMALL_CELL (video
    models blur smaller cells). The room is then all the canvas holds at that scale: the prompt's work region.
    Returns {"scale", "root": [x, y], "padding": [l, t, r, b] (cells), "above": t} or None when nothing fits."""
    width, height = (float(v) for v in job["referenceCanvas"])
    margin = float(job["margin"])
    w, h = (int(v) for v in job["sourceSize"])
    ax, ay = (float(v) for v in job["sourceAnchor"])
    rx, ry = (float(v) for v in job["referenceRoot"])
    left, top, right, bottom = (int(v) for v in job["padding"])
    side = max(left, right, math.ceil(ROOM_SIDE * w))

    def fit(scale: int, above: int) -> dict | None:
        root_y = max(ry, float(math.floor(height - margin - scale * (h - ay + bottom))))
        if (rx - scale * (ax + side) < margin or rx + scale * (w - ax + side) > width - margin
                or root_y - scale * (ay + above) < margin or root_y + scale * (h - ay + bottom) > height - margin):
            return None
        pad = [math.floor((rx - margin - 1) / scale - ax), math.floor((root_y - margin - 1) / scale - ay),
               math.floor((width - margin - 1 - rx) / scale - (w - ax)), bottom]
        return {"scale": scale, "root": [rx, root_y], "padding": pad, "above": pad[1]}

    most = int(job["referenceScale"])
    found = next((r for r in (fit(s, max(top, math.ceil(ROOM_ABOVE * h))) for s in range(most, 1, -1)) if r), None)
    if (found is None or found["scale"] < SMALL_CELL) and most >= SMALL_CELL:
        found = fit(SMALL_CELL, max(top, math.ceil(ROOM_ABOVE_LEAST * h))) or found
    return found


def cmd_prepare(o: argparse.Namespace) -> dict:
    sprite = Path(o.sprite)
    if not sprite.is_file():
        raise MotionError(f"{sprite} does not exist")
    if Path(o.output_dir).exists():
        raise MotionError(f"{o.output_dir} exists already; name a new folder (nothing is ever replaced)")
    extra = (PIXEL_PARAGRAPH_DRAWN if o.outline == "drawn" else PIXEL_PARAGRAPH) + (" " + o.extra.strip() if o.extra else "")
    try:
        cells = np.asarray(Image.open(sprite).convert("RGBA"))
    except (OSError, ValueError) as error:
        raise MotionError(f"cannot read {sprite.name}: {error}") from None
    anchor = o.anchor
    if anchor is None:       # the middle of the feet, not of the picture: a sword held to one side is no part of the root
        middle, row = pg.boots(cells)
        anchor = f"{middle + 0.5:g},{row + 1}"
    key = o.key if o.key not in (None, "auto") else quiet_key(cells)
    leaning = key_leanings(cells).get(key or "", (0.0, 0.0))[0]
    base = [sys.executable, str(HERE / "prepare_i2v_input.py"), "prepare", "--master", str(sprite), "--action", o.action,
            "--pixel-art", "--anchor", anchor, "--extra", extra]
    for flag, value in (("--subject", o.subject), ("--facing", o.facing), ("--key", key), ("--duration", o.duration),
                        ("--subject-height", o.subject_height), ("--canvas", o.canvas)):
        if value is not None:
            base += [flag, str(value)]
    scale, lowered, room, placed, notes = o.scale, None, None, [], []
    if scale is None:
        with tempfile.TemporaryDirectory() as scratch:
            _run_json(base + ["--output-dir", str(Path(scratch) / "job")])
            job = forge_core.read_json(Path(scratch) / "job" / JOB_FILE)
        reaches = any(int(v) for v in job["padding"])      # the template pads the figure: an action that reaches out
        room = action_room(job) if reaches else None
        scale = room["scale"] if room else fitting_scale(job)
        if scale != job["referenceScale"]:
            lowered = [int(job["referenceScale"]), scale]
        if room:
            placed = ["--root", "%g,%g" % tuple(room["root"]), "--action-padding", ",".join(str(v) for v in room["padding"])]
            h = int(job["sourceSize"][1])
            if room["above"] < math.ceil(ROOM_ABOVE * h):
                notes.append(f"only {room['above']} cells ({round(100 * room['above'] / h)} percent of the sprite's height) "
                             f"are free above the head at a scale of {scale}: a raised weapon may leave the picture "
                             f"(--scale {scale - 1} gives more room, with smaller cells)")
        elif reaches:
            notes.append("no scale leaves half the sprite's height free above it: a raised weapon may leave the picture")
    result = _run_json(base + ["--scale", str(scale), *placed, "--output-dir", o.output_dir])
    job = forge_core.read_json(Path(result["metadata"]))
    warnings = [str(w) for w in job.get("warnings") or []] + notes
    if scale < SMALL_CELL:
        warnings.append(f"a sprite pixel is only {scale} px of the video: video models blur cells this small; use a "
                        "smaller sprite or a larger canvas if the frames do not come back on the grid")
    if leaning > RING_MOST:
        warnings.append(f"{round(100 * leaning, 1)} percent of the sprite's edge cells lean to the {key} key: the package "
                        "counts them as key residue in every drawing; another --key, if the sprite's colours allow one")
    if any(v > 0 for v in job["workRegionClipped"]):
        warnings.append("the action's room does not fit the canvas even at this scale; a wide motion may leave the picture")
    return {"status": "ok", "output": result["output"], "metadata": result["metadata"], "input": result["input"],
            "prompt": result["prompt"], "action": o.action, "scale": int(scale), "scaleLowered": lowered,
            "room": ({"left": room["padding"][0], "above": room["padding"][1], "right": room["padding"][2],
                      "below": room["padding"][3], "root": room["root"]} if room else None),
            "anchor": job["sourceAnchor"], "workRegion": job["workRegion"], "keyColor": job["keyColor"], "warnings": warnings,
            "next": "route_media.py video --prompt-file <prompt> --reference <input> --duration 6 --resolution 720p; then "
                    "pixel_motion.py frames --clip <generated.mp4> --job <output>"}


# --------------------------------------------------------------------------- the job and the lattice

def read_job(path: str | Path) -> tuple[dict, np.ndarray, Path]:
    """The registration job of a pixel-art sprite, its 1x sprite (RGBA) and the job's folder."""
    job_path = Path(path)
    if job_path.is_dir():
        job_path = job_path / JOB_FILE
    if not job_path.is_file():
        raise MotionError(f"{job_path} does not exist (the job folder of pixel_motion.py prepare)")
    job = forge_core.read_json(job_path)
    if not isinstance(job, dict) or job.get("schema") != JOB_SCHEMA:
        raise MotionError(f"{job_path.name} is not a {JOB_SCHEMA}")
    if not job.get("pixelArt"):
        raise MotionError("the job was not prepared with --pixel-art: its sprite is not on a whole-number grid")
    if "viewBox" in job.get("master", {}):
        raise MotionError("the job is one view of a sheet; prepare the single sprite instead")
    scale = job.get("referenceScale")
    if not isinstance(scale, int) or scale < 2:
        raise MotionError(f"the job's scale is {scale!r}; a sprite pixel must be a whole number of at least 2 video px")
    sprite_path = job_path.parent / job["master"]["path"]
    if not sprite_path.is_file():
        raise MotionError(f"the job's sprite {sprite_path.name} is missing")
    sprite = np.asarray(Image.open(sprite_path).convert("RGBA"))
    if [sprite.shape[1], sprite.shape[0]] != list(job["sourceSize"]):
        raise MotionError("the job's sprite does not have the job's size")
    return job, sprite, job_path.parent


def room_limits(job: dict, frame_size: Sequence[int]) -> tuple[int, int, int, int]:
    """The most cells of room (left, top, right, bottom) around the sprite that the video canvas can hold; one cell
    stays free on the right and at the bottom for the lattice's shift."""
    scale = int(job["referenceScale"])
    ox, oy = (int(v) for v in job["referenceOffset"])
    w, h = job["sourceSize"]
    return (ox // scale, oy // scale, (frame_size[0] - ox) // scale - w - 1, (frame_size[1] - oy) // scale - h - 1)


def default_room(job: dict, frame_size: Sequence[int]) -> tuple[int, int, int, int]:
    """Room for the motion: the job's work region, or the sprite's larger side to the left and to the right (a
    narrow side view swings a long weapon as far as a wide front view), half its height above and a little below,
    whatever is larger, as far as the video canvas goes. A wide room costs nothing: finish trims the drawings."""
    scale = int(job["referenceScale"])
    ox, oy = (int(v) for v in job["referenceOffset"])
    w, h = job["sourceSize"]
    x0, y0, x1, y1 = job["workRegion"]
    region = (math.ceil((ox - x0) / scale), math.ceil((oy - y0) / scale), math.ceil((x1 - ox - w * scale) / scale),
              math.ceil((y1 - oy - h * scale) / scale))
    share = (max(w, h), math.ceil(0.5 * h), max(w, h), forge_core.round_half_up(0.15 * h))
    return tuple(max(0, min(limit, max(a, b))) for a, b, limit in zip(region, share, room_limits(job, frame_size)))


def contact_sheet(frames: Sequence[np.ndarray], numbers: Sequence[int], zoom: int, columns: int,
                  marked: Sequence[int] = ()) -> Image.Image:
    """Frames in rows on flat grey, each with its number above it (the marked ones: orange, "torn")."""
    height, width = frames[0].shape[:2]
    cell_w, cell_h, label = width * zoom + 6, height * zoom + 16, 12
    rows = math.ceil(len(frames) / columns)
    sheet = Image.new("RGB", (columns * cell_w + 6, rows * cell_h + 6), GREY)
    draw = ImageDraw.Draw(sheet)
    for n, (frame, number) in enumerate(zip(frames, numbers)):
        x, y = 6 + (n % columns) * cell_w, 6 + (n // columns) * cell_h
        draw.text((x, y), f"{number} torn" if number in marked else str(number),
                  fill=(255, 176, 64) if number in marked else (235, 235, 240))
        big = Image.fromarray(frame, "RGBA").resize((width * zoom, height * zoom), Image.NEAREST)
        sheet.paste(big, (x, y + label), big)
    return sheet


# --------------------------------------------------------------------------- frames

def light_over(sprite: np.ndarray) -> float:
    """The OKLab lightness from which an edge cell is no part of the sprite's dark line."""
    line = pg.outline_colour(sprite)
    return max(LIGHT, float(pg.to_oklab(np.array([line], np.float32))[0, 0]) + LIGHTER) if line else LIGHT


def light_cells(frame: np.ndarray, light: float) -> np.ndarray:
    return (frame[..., 3] > 0) & (pg.to_oklab(frame[..., :3].astype(np.float32))[..., 0] > light)


def white_cells(opaque: np.ndarray, seen: np.ndarray, key: Sequence[float]) -> np.ndarray:
    """Cells that are white as the clip shows them (before the palette, which may hold no white), or white with less than
    two thirds of the key colour shining through."""
    way = np.asarray(key, np.float32) - 255.0
    share = np.clip(((seen - 255.0) @ way) / float(way @ way), 0.0, 1.0)
    return opaque & (share < 0.67) & (np.sqrt(((seen - 255.0 - share[..., None] * way) ** 2).sum(axis=-1)) < WHITE)


def added_shapes(opaque: np.ndarray, white: np.ndarray) -> np.ndarray:
    """The thin white shapes with no dark line round them (the arc of a blow, dust): from the white cells of the outline
    inward over the white cells that touch, no deeper than ARC_DEEP."""
    found = white & pg.edge_mask(opaque)
    for _ in range(ARC_DEEP - 1):
        found = _grow(found, 1) & white
    shapes = np.zeros((*found.shape, 4), np.uint8)
    shapes[found] = 255
    pg.remove_islands(shapes, 8)                     # a few cells are a rim that lost its line, no arc
    return shapes[..., 3] > 0 if int((shapes[..., 3] > 0).sum()) >= 8 else np.zeros_like(found)


def torn_frames(records: Sequence[dict]) -> list[int]:
    """The frames the video model tore: much more of the outline is light than in the clip's usual frames, or many inner
    cells have colours the sprite does not have. A sign, no proof: a face that is lost keeps its dark line."""
    if not all("bareEdge" in r and "foreignShare" in r for r in records):
        return []                                    # read by an older version
    bare, foreign = ([float(r[key]) for r in records] for key in ("bareEdge", "foreignShare"))
    most_bare, most_foreign = float(np.median(bare)) + TORN_EDGE, max(TORN_COLOUR, 2 * float(np.median(foreign)))
    return [int(r["index"]) for r, b, f in zip(records, bare, foreign) if b > most_bare or f > most_foreign]


def cmd_frames(o: argparse.Namespace) -> dict:
    clip = Path(o.clip)
    if not clip.is_file():
        raise MotionError(f"{clip} does not exist")
    job, sprite, job_dir = read_job(o.job)
    scale = int(job["referenceScale"])
    ox, oy = (int(v) for v in job["referenceOffset"])
    w, h = job["sourceSize"]
    try:
        info = forge_av.probe(clip)
    except (forge_av.ForgeAVError, OSError, ValueError) as error:
        raise MotionError(f"cannot read {clip.name}: {error}") from None
    size = (info["width"], info["height"])
    if list(size) != list(job["referenceCanvas"]):
        raise MotionError(f"the clip is {size[0]}x{size[1]}, the job's canvas is {job['referenceCanvas'][0]}x"
                          f"{job['referenceCanvas'][1]}: the sprite's pixels are not where the job says")
    limits = room_limits(job, size)
    if min(limits) < 0:
        raise MotionError("the sprite fills the video canvas: there is no room for the lattice; prepare at a smaller --scale")
    if o.room:
        room = tuple(int(v) for v in o.room.split(","))
        if len(room) != 4 or min(room) < 0:
            raise MotionError("--room is L,T,R,B in sprite pixels")
        if any(r > limit for r, limit in zip(room, limits)):
            raise MotionError(f"--room {list(room)} does not fit the video canvas; the most is {list(limits)}")
    else:
        room = default_room(job, size)
    left, top, right, bottom = room
    cols, rows = w + left + right, h + top + bottom
    x0, y0 = ox - left * scale, oy - top * scale
    out = _new_dir(o.output_dir)
    (out / "frames").mkdir()
    frames, records, key, shift, palette, tinted, added = [], [], None, (0, 0), None, 0, {}
    try:
        stream = forge_av.iter_rgba(clip, alpha="off")
        for index, picture in enumerate(stream):
            rgb = picture[..., :3]
            if index == 0:
                key = pg.measure_key(rgb)
                if not o.raw_edges:       # a rare edge colour that is another colour of the sprite plus key is no colour
                    sprite = sprite.copy()
                    tinted = pg.drop_key_tinted(sprite, key)
                palette, light = pg.palette_of(sprite), light_over(sprite)
                Image.fromarray(sprite, "RGBA").save(out / "sprite.png")
                body = sprite[..., 3] > 0            # a white blade of its own: which light is added, only the eye can say
                own_white = bool(added_shapes(body, white_cells(body, sprite[..., :3].astype(np.float32), key)).any())
            pad = 2 * scale                                      # two cells of key around: room for a lattice that lies
            padded = np.empty((rgb.shape[0] + 2 * pad, rgb.shape[1] + 2 * pad, 3), dtype=rgb.dtype)     # before the job's
            padded[...] = np.round(key).astype(rgb.dtype)
            padded[pad:-pad, pad:-pad] = rgb

            def read(at: Sequence[int]) -> tuple[np.ndarray, dict]:
                return pg.snap_frame(padded, x0 + pad + at[0], y0 + pad + at[1], cols, rows, scale, key, palette,
                                     key_mixed=not o.raw_edges)

            if index == 0:
                # The lattice is known to a cell's phase only, and the first frame shows the sprite: of the lattices
                # one cell either way, the one on which the sprite lies where the job put it.
                phase = pg.lattice_shift(rgb, x0, y0, cols, rows, scale, key)
                tries = []
                for dy in (0, -1, 1):
                    for dx in (0, -1, 1):
                        at = (phase[0] + dx * scale, phase[1] + dy * scale)
                        there = read(at)[0][top:top + h, left:left + w]
                        tries.append((int((there != sprite).any(axis=2).sum()), abs(dx) + abs(dy), at))
                shift = min(tries)[2]
            elif o.refit:                # the cells stay the first frame's: of this frame's phases, the one nearest the last
                phase = pg.lattice_shift(rgb, x0, y0, cols, rows, scale, key)
                shift = tuple(p + scale * forge_core.round_half_up((s - p) / float(scale)) for p, s in zip(phase, shift))
            frame, cells = read(shift)
            opaque = frame[..., 3] > 0
            touches = bool(opaque[0].any() or opaque[-1].any() or opaque[:, 0].any() or opaque[:, -1].any())
            edge = pg.edge_mask(opaque)
            inner, white = int(opaque.sum()) - int(edge.sum()), white_cells(opaque, cells["seen"], key)
            if not own_white:
                added[index] = added_shapes(opaque, white)
            Image.fromarray(frame, "RGBA").save(out / "frames" / f"frame_{index:03d}.png")
            frames.append(frame)
            records.append({"index": index, "shift": [int(shift[0]), int(shift[1])], "cells": cells["cells"],
                            "notFlat": cells["notFlat"], "keyMixed": cells["keyMixed"], "touchesEdge": touches,
                            "bareEdge": round(float((edge & (light_cells(frame, light) | white)).sum()) / max(1, int(edge.sum())), 4),
                            "foreignShare": round(cells["foreign"] / max(1, inner), 4),
                            "drift": drift_of(frame, sprite, (left, top))})
    except (forge_av.ForgeAVError, OSError, ValueError) as error:
        raise MotionError(f"cannot decode {clip.name}: {error}") from None
    if len(frames) < 2:
        raise MotionError(f"{clip.name} has {len(frames)} frame(s)")
    first = frames[0][top:top + h, left:left + w]
    differs = int((first != sprite).any(axis=2).sum())
    fps = info.get("fps_rational") or "24/1"
    cycle = pg.find_cycle(frames, *loop_lengths(job.get("action"), _fps(fps)))
    span = pg.moving_span(frames)
    not_flat = [r["notFlat"] / max(1, r["cells"]) for r in records]
    touching = [r["index"] for r in records if r["touchesEdge"]]
    torn = torn_frames(records)
    if any(added[index].any() for index in torn if index in added):
        (out / "added").mkdir()
        for index in torn:
            if added[index].any():
                Image.fromarray(np.uint8(added[index] * 255)).save(out / "added" / f"frame_{index:03d}.png")
    ax, ay = job["sourceAnchor"]
    warnings = []
    if differs > 0.1 * w * h and records[0]["drift"] > IDLE_DRIFT:      # cells that only took a colour next to theirs are no fault
        warnings.append(f"the clip's first frame is not the sprite ({records[0]['drift']:.0%} of its cells are gone, new or of "
                        "another colour): the model did not start on the reference, or the clip was resized")
    if touching:
        warnings.append(f"the figure touches the edge of the room in {len(touching)} frame(s) (first: {touching[0]}); "
                        "give more --room if those frames are wanted, or prepare at a smaller --scale")
    drifts = [r["drift"] for r in records]
    drift = {"start": drifts[0], "mean": round(float(np.mean(drifts)), 4), "worst": max(drifts),
             "worstFrame": int(np.argmax(drifts))}
    if is_idle(job.get("action")) and drift["mean"] > IDLE_DRIFT:
        warnings.append(f"the clip redraws the figure: its frames differ from the sprite on {round(100 * drift['mean'])} "
                        f"percent of its cells on average (lost, added or visibly recoloured; worst frame "
                        f"{drift['worstFrame']}); breath keeps every cell, or make a new take")
    record = {"schema": FRAMES_SCHEMA, "tool": {"name": TOOL_NAME, "version": TOOL_VERSION},
              "clip": {"path": str(clip), "sha256": forge_core.sha256_file(clip), "size": list(size), "fps": fps,
                       "frames": len(frames)},
              "job": {"path": str(job_dir / JOB_FILE), "sha256": forge_core.sha256_file(job_dir / JOB_FILE),
                      "action": job.get("action"), "actionKind": job.get("actionKind"), "facing": job.get("facing"),
                      "motionTemplate": job.get("motionTemplate"), "subject": job.get("subject")},
              "sprite": {"path": "sprite.png", "size": [w, h], "colours": int(len(palette)), "keyTintedCells": int(tinted),
                         "sha256": forge_core.sha256_file(out / "sprite.png")},
              "scale": scale, "canvas": [cols, rows], "latticeAt": [x0, y0], "spriteAt": [left, top],
              "anchor": [ax + left, ay + top],
              "key": [int(round(float(v))) for v in key], "keyColor": job.get("keyColor"),
              "lattice": "fitted per frame" if o.refit else "the first frame's for every frame",
              "keyMixedEdgeCells": "kept" if o.raw_edges else "dropped",
              "firstFrameDiffers": differs, "movingSpan": [int(span[0]), int(span[1])], "cycle": cycle, "drift": drift,
              "notFlatShare": {"mean": round(float(np.mean(not_flat)), 4), "worst": round(float(max(not_flat)), 4),
                               "worstFrame": int(np.argmax(not_flat))},
              "framesTouchingEdge": touching, "torn": torn, "ownWhiteEdge": own_white, "warnings": warnings, "frames": records}
    _write_json(out / FRAMES_FILE, record)
    ys, xs = np.where(np.any([frame[..., 3] > 0 for frame in frames], axis=0))     # the sheet shows what the figure uses
    used = [frame[max(0, ys.min() - 1):ys.max() + 2, max(0, xs.min() - 1):xs.max() + 2] for frame in frames]
    zoom = max(1, min(6, 2000 // (SHEET_COLUMNS * used[0].shape[1])))
    contact_sheet(used, range(len(frames)), zoom, SHEET_COLUMNS, marked=torn).save(out / "frames-sheet.png")
    return {"status": "ok", "output": str(out), "metadata": str(out / FRAMES_FILE), "frames": len(frames), "fps": fps,
            "canvas": [cols, rows], "spriteAt": [left, top], "scale": scale, "firstFrameDiffers": differs,
            "cycle": {key_: cycle[key_] for key_ in ("period", "start", "closure")}, "movingSpan": record["movingSpan"],
            "drift": drift, "torn": torn, "sheet": str(out / "frames-sheet.png"), "warnings": warnings}


# --------------------------------------------------------------------------- finish

def load_frames(folder: Path) -> tuple[dict, list[np.ndarray], np.ndarray]:
    record_path = folder / FRAMES_FILE
    if not record_path.is_file():
        raise MotionError(f"{folder} holds no {FRAMES_FILE} (the output folder of pixel_motion.py frames)")
    record = forge_core.read_json(record_path)
    if not isinstance(record, dict) or record.get("schema") != FRAMES_SCHEMA:
        raise MotionError(f"{record_path.name} is not a {FRAMES_SCHEMA}")
    files = sorted((folder / "frames").glob("frame_*.png"), key=gait_loop.natural_key)
    if len(files) != record["clip"]["frames"]:
        raise MotionError(f"{folder / 'frames'} holds {len(files)} frames, the record says {record['clip']['frames']}")
    frames = [np.array(Image.open(f).convert("RGBA")) for f in files]
    sprite = np.array(Image.open(folder / record["sprite"]["path"]).convert("RGBA"))
    return record, frames, sprite


def _fps(text: str) -> float:
    num, _, den = str(text).partition("/")
    return float(num) / float(den or 1)


def is_idle(action: Any) -> bool:
    """An idle (idle, idle_breathe ...): its loop lasts at least IDLE_LOOP_S and its body is locked."""
    return str(action or "").strip().lower().startswith("idle")


def loop_lengths(action: Any, fps: float, shortest: int | None = None, longest: int | None = None) -> tuple[int, int]:
    """The shortest and the longest loop tried, in video frames: SHORTEST and LONGEST, an idle's at least
    IDLE_LOOP_S seconds (and the longest at least twice the shortest)."""
    lo = shortest if shortest is not None else (max(SHORTEST, math.ceil(IDLE_LOOP_S * fps - 1e-9)) if is_idle(action)
                                                 else SHORTEST)
    return lo, (longest if longest is not None else max(LONGEST, 2 * lo))


def frame_faults(record: dict) -> list[float]:
    """Per video frame, how bad a drawing it makes: 1 when the figure touches the edge of the room (a weapon cut
    off), plus the share of its cells that are not flat (blur)."""
    return [(1.0 if r.get("touchesEdge") else 0.0) + float(r.get("notFlat", 0)) / max(1, int(r.get("cells", 1)))
            for r in record.get("frames") or []]


def steer_picks(indices: Sequence[int], record: dict, frames: Sequence[np.ndarray], *, keep_last: bool) -> tuple[list[int], list[dict]]:
    """An action's picked frames moved to better ones nearby: each inner frame to the frame within PICK_NEAR (between
    its neighbours) that does not touch the room's edge and is sharpest, when that is clearly better (the timing
    stays: a fast strike is blurred in every frame and keeps its frames); and, unless the end was named, the last to
    the frame after the motion that is most like the first (the stance), so the action ends where the idle begins.
    Returns the frames and what was moved."""
    out, moved = [int(i) for i in indices], []
    faults = frame_faults(record)
    if len(faults) != len(frames):           # a record without its frames' faults: only the end is steered
        faults = [0.0] * len(frames)
    if len(out) < 2:
        return out, moved
    for k in range(1, len(out) - 1):
        here = out[k]
        span = range(max(out[k - 1] + 1, here - PICK_NEAR), min(out[k + 1] - 1, here + PICK_NEAR) + 1)
        best = min(span, key=lambda i: (faults[i], abs(i - here)), default=here)
        if faults[best] < faults[here] - SHARPER:
            moved.append({"from": here, "to": best, "why": "cut off" if faults[here] >= 1.0 > faults[best] else "sharper"})
            out[k] = best
    if not keep_last:
        stance, end = frames[out[0]], out[-1]
        after = [i for i in range(end, len(frames)) if faults[i] < 1.0] or [end]
        best = min(after, key=lambda i: (pg.frame_distance(frames[i], stance), i))
        if pg.frame_distance(frames[best], stance) < pg.frame_distance(frames[end], stance):
            moved.append({"from": end, "to": best, "why": "nearer the stance"})
            out[-1] = best
    return out, moved


def _grow(mask: np.ndarray, reach: int) -> np.ndarray:
    """``mask`` grown by ``reach`` cells (8-neighbourhood)."""
    out = mask.copy()
    for _ in range(max(0, reach)):
        padded = np.pad(out, 1)
        out = np.any([padded[dy:dy + mask.shape[0], dx:dx + mask.shape[1]] for dy in range(3) for dx in range(3)], axis=0)
    return out


def figure_offset(frame: np.ndarray, sprite: np.ndarray, at: Sequence[int]) -> tuple[int, int]:
    """The whole-cell offset (dx, dy, each -1, 0 or 1) at which the sprite's outline best fits a drawing's around the
    sprite's place: (0, 0) unless the figure moved as a whole (a bob). A tie keeps (0, 0)."""
    h, w = sprite.shape[:2]
    x, y = (int(v) for v in at)
    opaque = sprite[..., 3] > 0
    alpha = np.pad(frame[..., 3] > 0, 1)                         # one transparent cell around: the region never leaves it
    region = alpha[y:y + h + 2, x:x + w + 2]
    if region.shape != (h + 2, w + 2):
        return 0, 0
    best, offset = None, (0, 0)
    for dy, dx in ((0, 0), (-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (-1, 1), (1, -1), (1, 1)):
        placed = np.zeros_like(region)
        placed[1 + dy:1 + dy + h, 1 + dx:1 + dx + w] = opaque
        miss = int((placed != region).sum())
        if best is None or miss < best:
            best, offset = miss, (dx, dy)
    return offset


def _view(frame: np.ndarray, sprite: np.ndarray, at: Sequence[int], offset: Sequence[int]) -> np.ndarray | None:
    """The drawing's cells over the sprite placed at ``at`` + ``offset`` (a view: writing it writes the drawing), or
    None where that place leaves the drawing."""
    h, w = sprite.shape[:2]
    x, y = int(at[0]) + int(offset[0]), int(at[1]) + int(offset[1])
    if x < 0 or y < 0:
        return None
    view = frame[y:y + h, x:x + w]
    return view if view.shape[:2] == (h, w) else None


def still_body(drawings: Sequence[np.ndarray], sprite: np.ndarray, at: Sequence[int], head: np.ndarray | None) -> np.ndarray:
    """An idle's body, found from its drawings: the sprite's cells farther than LOCK_REACH from every place where a
    drawing's outline differs from the sprite's (hair, a tail, a cape, a swaying weapon keep moving), not the head
    (the head lock's own). Each drawing is compared where its figure stands (figure_offset), so a bob is no motion."""
    opaque = sprite[..., 3] > 0
    moved = np.zeros(opaque.shape, dtype=bool)
    for drawing in drawings:
        view = _view(drawing, sprite, at, figure_offset(drawing, sprite, at))
        if view is not None:
            moved |= (view[..., 3] > 0) != opaque
    body = opaque & ~_grow(moved, LOCK_REACH)
    return body & ~head if head is not None else body


def lock_body(frame: np.ndarray, sprite: np.ndarray, at: Sequence[int], body: np.ndarray) -> dict:
    """The body lock (in place): inside ``body`` (sprite cells), where the drawing and the sprite are both opaque, the
    drawing takes the sprite's colour, so a body that stands still does not shimmer. The sprite is put where the
    drawing's figure stands (figure_offset): a bob of one cell keeps its bob."""
    offset = figure_offset(frame, sprite, at)
    view = _view(frame, sprite, at, offset)
    if view is None:
        return {"locked": False, "cellsChanged": 0, "offset": [int(offset[0]), int(offset[1])]}
    opaque = sprite[..., 3] > 0
    both = body & opaque & (view[..., 3] > 0)
    changed = both & (view != sprite).any(axis=2)
    view[both] = sprite[both]
    return {"locked": True, "cellsChanged": int(changed.sum()), "offset": [int(offset[0]), int(offset[1])]}


def drift_of(frame: np.ndarray, sprite: np.ndarray, at: Sequence[int]) -> float:
    """How far a drawing is from the sprite: where its figure stands (figure_offset), the sprite's cells it lost, every
    cell of the drawing outside the sprite's outline (anywhere in it: a hem swung out past the sprite's box counts)
    and the cells both have whose colour differs visibly (VISIBLE_COLOUR), as a share of the sprite's cells. 0 for the
    sprite itself; a model that redraws the figure gives a large share."""
    opaque = sprite[..., 3] > 0
    offset = figure_offset(frame, sprite, at)
    view = _view(frame, sprite, at, offset)
    if view is None or not opaque.any():
        return 1.0
    x, y = int(at[0]) + int(offset[0]), int(at[1]) + int(offset[1])
    placed = np.zeros(frame.shape[:2], dtype=bool)
    placed[y:y + opaque.shape[0], x:x + opaque.shape[1]] = opaque
    drawn = view[..., 3] > 0
    both = opaque & drawn
    near = np.sqrt(((pg.to_oklab(sprite[..., :3][both]) - pg.to_oklab(view[..., :3][both])) ** 2).sum(axis=1))
    differ = (int((opaque & ~drawn).sum()) + int(((frame[..., 3] > 0) & ~placed).sum())
              + int((near > VISIBLE_COLOUR).sum()))
    return round(differ / float(opaque.sum()), 4)


def own_colours_only(drawings: Sequence[np.ndarray], sprite: np.ndarray, line: Sequence[int] | None, key: str) -> dict:
    """Whether the drawings hold nothing but the sprite's own colours (and the line), none of them near the key, and
    how many of those lean to the key: then an edge cell the package's residue gate counts is the sprite's own colour,
    not key left on the edge, and a package the gate refuses is made again with its recorded override
    (``gateOverridden`` says whether that happened; write_set sets it)."""
    own = {tuple(int(v) for v in c) for c in pg.palette_of(sprite)}
    if line is not None:
        own.add(tuple(int(v) for v in line))
    used = set()
    for drawing in drawings:
        used |= {tuple(c) for c in drawing[drawing[..., 3] > 0][:, :3].tolist()}
    rgb = np.asarray(dict(KEYS).get(key, (255, 0, 255)), np.float64)
    colours = np.asarray(sorted(used), np.float64).reshape(-1, 3)
    far = bool(len(colours) == 0 or np.sqrt(((colours - rgb) ** 2).sum(axis=1)).min() > pg.KEY_DISTANCE)
    leaning = int((pg.key_lead(colours, rgb) > pg.SPILL).sum()) if len(colours) else 0
    only = bool(used <= own and far)
    return {"ownColoursOnly": only, "leaningColours": leaning, "gateOverridden": False}


def walk_view_of(o: argparse.Namespace, record: dict) -> str | None:
    """'front' or 'back' when the drawings are a walk toward or away from the viewer: --facing front|back (down|up),
    or a walk whose job was prepared facing that way."""
    if getattr(o, "facing", None):
        return view_of(o.facing)
    return view_of(record["job"].get("facing")) if str(record["job"].get("action") or "") == "walk" else None


def choose_frames(o: argparse.Namespace, record: dict, frames: Sequence[np.ndarray],
                  sprite: np.ndarray | None = None) -> tuple[list[int], dict]:
    """The video frames of the drawings and how they were chosen."""
    count = len(frames)
    if o.pick:
        indices = [int(v) for v in o.pick.split(",")]
        if any(not 0 <= i < count for i in indices):
            raise MotionError(f"--pick names a frame outside 0..{count - 1}")
        return indices, {"mode": "named"}
    kind = record["job"].get("actionKind")
    mode = o.mode if o.mode != "auto" else ("action" if (o.first is not None or o.last is not None or kind != "loop") else "cycle")
    view, fallback = walk_view_of(o, record), []
    if mode == "cycle" and view and sprite is not None and o.period is None and o.start is None:
        # a walk toward or away from the viewer: one stride from which foot is lifted (measure_front_walk), each
        # drawing for the same time; a clip whose feet do not take turns falls back to the loop found in the clip
        height, width = sprite.shape[:2]
        found = front_walk_stride(frames, lifted_feet(frames, _feet_of(record, sprite), width, height),
                                  _fps(record["clip"]["fps"]), o.count or 8)
        if found["pick"]:
            stride = found["stride"]
            return list(found["pick"]), {"mode": "cycle", "by": "lifted feet", "period": stride["frames"],
                                         "start": stride["from"], "closure": stride["cellsThatDiffer"],
                                         "cycleSeconds": stride["seconds"], "stride": stride, "lifted": found["lifted"],
                                         "warnings": found["warnings"]}
        fallback = found["warnings"]
    if mode == "cycle":
        shortest, longest = loop_lengths(record["job"].get("action"), _fps(record["clip"]["fps"]), o.shortest, o.longest)
        cycle = pg.find_cycle(frames, shortest, longest) if (o.period is None or o.start is None) else None
        period = o.period if o.period is not None else cycle["period"]
        if not period:
            raise MotionError("no loop was found in the clip; name the frames with --pick, or use --mode action")
        if o.start is not None:
            start = o.start
        elif o.period is not None:       # the given period's best closure
            first, last = pg.moving_span(frames)
            starts = [(pg.frame_distance(frames[i], frames[i + period]), i) for i in range(first, max(first + 1, last - period))
                      if i + period < count]
            if not starts:
                raise MotionError(f"a period of {period} frames does not fit the clip's moving part")
            start = min(starts)[1]
        else:
            start = cycle["start"]
        n = o.count or 8
        if n > period:
            raise MotionError(f"--count {n} is more than the cycle's {period} video frames")
        indices = pg.pick_cycle(start, period, n)
        if indices[-1] >= count:
            raise MotionError(f"a cycle of {period} frames from frame {start} runs past the clip's end")
        how = {"mode": "cycle", "period": int(period), "start": int(start),
               "closure": int(pg.frame_distance(frames[start], frames[min(count - 1, start + period)])),
               "cycleSeconds": round(period / _fps(record["clip"]["fps"]), 3), "shortest": int(shortest)}
        if fallback:
            how["warnings"] = list(fallback)
        return indices, how
    if (o.first is not None and not 0 <= o.first < count) or (o.last is not None and not 0 <= o.last < count):
        raise MotionError(f"--from and --to are frames 0..{count - 1}")
    indices, moved = steer_picks(pg.pick_motion(frames, o.count or 6, o.first, o.last), record, frames,
                                 keep_last=o.last is not None or kind == "hold")    # a victory ends on its pose
    how = {"mode": "action", "from": indices[0], "to": indices[-1]}
    if moved:
        how["moved"] = moved
    return indices, how


def durations_of(o: argparse.Namespace, n: int, how: dict, fps: float) -> list[int]:
    if o.ms_list:
        values = [int(v) for v in o.ms_list.split(",")]
        if len(values) != n or min(values) < 1:
            raise MotionError(f"--ms-list needs {n} whole durations of at least 1 ms")
        return values
    if o.total_ms is not None:
        try:
            return forge_core.frame_durations(o.total_ms, n)
        except ValueError as error:
            raise MotionError(str(error)) from None
    if o.ms is not None:
        if o.ms < 1:
            raise MotionError("--ms is at least 1")
        return [o.ms] * n
    if how["mode"] == "cycle":
        return forge_core.frame_durations(max(n, forge_core.round_half_up(1000.0 * how["period"] / fps)), n)
    return [ONESHOT_MS] * n


def events_of(o: argparse.Namespace, total_ms: int) -> list[dict]:
    events = []
    for item in o.event or ():
        name, sep, at = item.partition("=")
        if not sep or not name or not at.isdigit():
            raise MotionError(f"--event is NAME=MS (whole ms), not {item!r}")
        if int(at) > total_ms:
            raise MotionError(f"the event {name} at {at} ms lies after the clip's {total_ms} ms")
        events.append({"name": name, "atMs": int(at)})
    return events


def clean_frame(frame: np.ndarray, sprite: np.ndarray, at: Sequence[int], *, head: np.ndarray | None,
                line: Sequence[int] | None, closed: bool, body: np.ndarray | None = None) -> dict:
    """One picked frame made ready (in place): the body lock, the head lock, islands, single holes, the closed
    outline."""
    report: dict[str, Any] = {}
    if body is not None and body.any():
        report["body"] = lock_body(frame, sprite, at, body)
    if head is not None and head.any():
        report["head"] = pg.head_lock(frame, sprite, head, at, line=line)
    report["islandCellsRemoved"] = pg.remove_islands(frame, 8)
    report["holesFilled"] = pg.fill_single_holes(frame)
    report["edgeCellsMadeLine"] = pg.close_outline(frame, line) if closed and line is not None else 0
    report["cells"] = int((frame[..., 3] > 0).sum())
    return report


# --------------------------------------------------------------------------- torn drawings, painted again

AGAIN_SCHEMA = "generate2dsprite.key_poses.v1"       # the set key_poses.py read writes


def pose_name(index: int) -> str:
    return f"f{index:03d}"


def write_again(out: Path, folder: Path, record: dict, sprite: np.ndarray, torn: Sequence[int]) -> Path:
    """again.json in ``out``: the plan of generate2dsprite/scripts/key_poses.py for the torn drawings. The white shapes the
    model added are masked in NAME-added.png; the pose in words is left for the host agent, which has to look."""
    def near(path: Path) -> str:
        try:
            return Path(os.path.relpath(path, out)).as_posix()
        except ValueError:                           # another drive
            return path.resolve().as_posix()
    clip, size, scale = Path(record["clip"]["path"]), record["clip"]["size"], int(record["scale"])
    x0, y0 = record["latticeAt"]
    ys, own = np.nonzero((sprite[..., 3] > 0).any(axis=1))[0], bool(record.get("ownWhiteEdge"))
    poses = {}
    for index in torn:
        pose = {"clip": "clip", "frame": int(index), "say": ""}
        if (folder / "added" / f"frame_{index:03d}.png").is_file():
            added = _grow(np.array(Image.open(folder / "added" / f"frame_{index:03d}.png").convert("L")) > 0, 1)
            sx, sy = record["frames"][index]["shift"]
            page = Image.new("L", tuple(size))
            page.paste(Image.fromarray(np.uint8(added * 255)).resize((added.shape[1] * scale, added.shape[0] * scale),
                                                                     Image.NEAREST), (x0 + sx, y0 + sy))
            page.save(out / f"{pose_name(index)}-added.png")
            pose["erase"] = f"{pose_name(index)}-added.png"
        poses[pose_name(index)] = pose
    _write_json(out / AGAIN_FILE, {
        "todo": "Look at every frame in review.png. Fill in say: the pose in words (which leg bears the weight, where both hands "
                "and the weapon are, where the face looks) and who, if it is empty. "
                + ("The figure has white edges of its own (a blade?), so nothing is masked: where the video model added an arc, "
                   "give erase, a list of polygons in the clip's pixels." if own else
                   "erase masks the white shapes the video model added: look at the pose pictures key_poses.py ask makes, and "
                   "take it out where it hides a part of the figure."),
        "design": near(folder / record["sprite"]["path"]), "rows": int(ys[-1] - ys[0] + 1),
        "palette": [near(folder / record["sprite"]["path"])], "who": record["job"].get("subject") or "",
        "keep": "Exactly the arms, hands, legs and things that the finished sprite has, and no more.",
        "clips": {"clip": near(clip)}, "poses": poses})
    return out / AGAIN_FILE


def read_again(folder: Path, sprite: np.ndarray, record: dict) -> tuple[dict[int, tuple[np.ndarray, int, int]], dict]:
    """The drawings of a key_poses.py set by video frame, each with its corner on the frames' canvas, and their record."""
    path = folder / "poses.json"
    if not path.is_file():
        raise MotionError(f"{folder} holds no poses.json (the output folder of key_poses.py read)")
    found = forge_core.read_json(path)
    if not isinstance(found, dict) or found.get("schema") != AGAIN_SCHEMA:
        raise MotionError(f"{path} is not a {AGAIN_SCHEMA}")
    ys, xs = np.nonzero(sprite[..., 3] > 0)
    left, top = record["spriteAt"][0] + int(xs.min()), record["spriteAt"][1] + int(ys.min())
    if found.get("rows") != int(ys.max() - ys.min() + 1):
        raise MotionError(f"{folder.name} was painted at {found.get('rows')} rows, the sprite has {int(ys.max() - ys.min() + 1)}")
    drawings = {}
    for name, place in found["poses"].items():
        if not (name[:1] == "f" and name[1:].isdigit()):
            continue
        if "fromStill" not in place:
            raise MotionError(f"{path.name} does not say where {name} lies beside the still; read the paintings again with this "
                              "version of key_poses.py")
        drawing = np.array(Image.open(folder / place["file"]).convert("RGBA"))
        dx, dy = (forge_core.round_half_up(float(v)) for v in place["fromStill"])
        drawings[int(name[1:])] = (drawing, left + dx, top + dy)
    if not drawings:
        raise MotionError(f"{folder.name} holds no drawing named after its video frame ({pose_name(53)} is frame 53)")
    return drawings, {"path": str(folder), "sha256": forge_core.sha256_file(path)}


def cmd_finish(o: argparse.Namespace) -> dict:
    folder = Path(o.frames_dir)
    record, frames, sprite = load_frames(folder)
    fps = _fps(record["clip"]["fps"])
    view = walk_view_of(o, record)
    indices, how = choose_frames(o, record, frames, sprite)
    durations = durations_of(o, len(indices), how, fps)
    if view and how["mode"] == "named" and not (o.ms or o.ms_list or o.total_ms):
        # named drawings of a walk toward or away from the viewer: the time from the first to the last, plus one
        # gap, shared evenly (every drawing for the same time)
        gaps = [b - a for a, b in zip(indices, indices[1:])]
        span = (indices[-1] - indices[0]) + (int(np.median(gaps)) if gaps else 1)
        durations = forge_core.frame_durations(max(len(indices), forge_core.round_half_up(1000.0 * span / fps)), len(indices))
    events = events_of(o, sum(durations))
    kind = record["job"].get("actionKind")
    loop = o.loop or ("cycle" if (how["mode"] == "cycle" or kind == "loop") else "oneshot")
    line = _rgb(o.line) if o.line else None
    if o.closed_outline and line is None:
        line = pg.outline_colour(sprite)
    head = None
    if o.head_rows:
        if not 0 < o.head_rows < sprite.shape[0]:
            raise MotionError(f"--head-rows is 1..{sprite.shape[0] - 1} rows of the sprite")
        head = np.zeros(sprite.shape[:2], dtype=bool)
        head[:o.head_rows] = sprite[:o.head_rows, :, 3] > 0
    elif o.head_box:
        try:
            bx0, by0, bx1, by1 = (int(v) for v in o.head_box.split(","))
        except ValueError:
            raise MotionError("--head-box is X0,Y0,X1,Y1 in sprite pixels") from None
        if not (0 <= bx0 < bx1 <= sprite.shape[1] and 0 <= by0 < by1 <= sprite.shape[0]):
            raise MotionError(f"--head-box lies outside the {sprite.shape[1]}x{sprite.shape[0]} sprite")
        head = np.zeros(sprite.shape[:2], dtype=bool)
        head[by0:by1, bx0:bx1] = sprite[by0:by1, bx0:bx1, 3] > 0
    at = record["spriteAt"]
    painted, again = read_again(Path(o.again), sprite, record) if o.again else ({}, None)
    if painted:
        strangers = sorted(set(painted) - set(indices))
        if strangers:
            raise MotionError(f"{pose_name(strangers[0])} was painted again, but frame {strangers[0]} is not among the picked "
                              f"ones ({', '.join(str(i) for i in indices)})")
        cols, rows = record["canvas"]
        room = (max(0, *(-x for _, x, _ in painted.values())), max(0, *(-y for _, _, y in painted.values())),
                max(0, *(x + d.shape[1] - cols for d, x, _ in painted.values())),
                max(0, *(y + d.shape[0] - rows for d, _, y in painted.values())))
        frames = [np.pad(frame, ((room[1], room[3]), (room[0], room[2]), (0, 0))) for frame in frames]
        at = [at[0] + room[0], at[1] + room[1]]
        record = {**record, "canvas": [cols + room[0] + room[2], rows + room[1] + room[3]],
                  "anchor": [record["anchor"][0] + room[0], record["anchor"][1] + room[1]]}
        for index, (drawing, x, y) in painted.items():
            frames[index] = np.zeros_like(frames[index])
            frames[index][y + room[1]:y + room[1] + drawing.shape[0], x + room[0]:x + room[0] + drawing.shape[1]] = drawing
        again["frames"] = sorted(painted)
    torn = [i for i in dict.fromkeys(indices) if i in (record.get("torn") or []) and i not in painted]
    body, body_from = None, None
    if o.body_box:
        try:
            bx0, by0, bx1, by1 = (int(v) for v in o.body_box.split(","))
        except ValueError:
            raise MotionError("--body-box is X0,Y0,X1,Y1 in sprite pixels") from None
        if not (0 <= bx0 < bx1 <= sprite.shape[1] and 0 <= by0 < by1 <= sprite.shape[0]):
            raise MotionError(f"--body-box lies outside the {sprite.shape[1]}x{sprite.shape[0]} sprite")
        body = np.zeros(sprite.shape[:2], dtype=bool)
        body[by0:by1, bx0:bx1] = sprite[by0:by1, bx0:bx1, 3] > 0
        body_from = "box"
    elif o.body_lock == "auto" and how["mode"] == "cycle" and is_idle(record["job"].get("action")):
        body, body_from = still_body([frames[i] for i in indices], sprite, at, head), "auto"
    elif o.body_lock == "auto" and view:
        # a walk toward or away from the viewer: the body over the hip, between the arms, keeps the sprite's colours
        # (walk4's box; the cells that merely stood still let the sash shimmer on two clips)
        _, feet_row = pg.feet_runs(sprite)
        below_head = int(np.where(head.any(axis=1))[0].max()) + 1 if head is not None and head.any() else 0
        body_box = torso_core(sprite, below_head, int(round(LOWER_LEGS[0] * (feet_row + 1))))   # the head lock has the head
        body = np.zeros(sprite.shape[:2], dtype=bool)
        body[body_box[1]:body_box[3], body_box[0]:body_box[2]] = sprite[body_box[1]:body_box[3], body_box[0]:body_box[2], 3] > 0
        body_from = "torso " + ",".join(str(v) for v in body_box)
    picked, reports = [], []
    closed = bool(o.closed_outline or o.line)
    for n, index in enumerate(indices):
        # a drawing whose head cannot be locked is a boiled face: the nearest video frame whose head can be takes
        # its place (not among named frames: those are the caller's choice)
        near = [index + step for step in (1, -1, 2, -2)] if head is not None and not o.pick and index not in painted else []
        for candidate in [index] + [i for i in near if 0 <= i < len(frames) and i not in indices]:
            frame = frames[candidate].copy()
            report = clean_frame(frame, sprite, at, head=head, line=line, closed=closed, body=body)
            if "head" not in report or report["head"]["locked"]:
                break
        else:
            candidate, frame = index, frames[index].copy()
            report = clean_frame(frame, sprite, at, head=head, line=line, closed=closed, body=body)
        report["videoFrame"] = int(candidate)
        if candidate != index:
            report["insteadOf"] = int(index)
            indices[n] = candidate
        picked.append(frame)
        reports.append(report)
    raw = [drift_of(frames[i], sprite, at) for i in indices]              # as the clip drew them
    drifts = [drift_of(frame, sprite, at) for frame in picked]            # as they ship: after the locks, before
    breathed = None                                                       # the breath, the flip and the trim
    if o.breathe == "on" and how["mode"] != "cycle":
        raise MotionError("--breathe on is for a loop (an idle): it lowers the upper part in the loop's second half")
    if o.breathe == "on" or (o.breathe == "auto" and how["mode"] == "cycle" and is_idle(record["job"].get("action"))):
        row = breath_drawing(sprite)[1]["rowTakenOut"]
        breathed = [n >= (len(picked) + 1) // 2 for n in range(len(picked))]
        for frame, lower in zip(picked, breathed):
            if lower:
                breathe_drawing(frame, sprite, at, row)
        how["breath"] = {"rowTakenOut": int(row), "lowered": [n for n, lower in enumerate(breathed) if lower]}
    ax, ay = (float(v) for v in record["anchor"])
    cols, rows = record["canvas"]
    if o.flip:
        picked = [np.ascontiguousarray(frame[:, ::-1]) for frame in picked]
        ax = cols - ax
    rest = np.zeros((rows, cols, 4), dtype=np.uint8)            # the sprite where it stands, for the review picture
    rest[at[1]:at[1] + sprite.shape[0], at[0]:at[0] + sprite.shape[1]] = sprite
    if o.flip:
        rest = np.ascontiguousarray(rest[:, ::-1])
    trimmed = None
    if not o.no_trim:
        opaque = np.any([frame[..., 3] > 0 for frame in picked], axis=0)
        ys, xs = np.where(opaque)
        if len(xs) == 0:
            raise MotionError("the picked frames are empty")
        x0 = max(0, min(int(xs.min()) - 1, math.floor(ax)))
        y0 = max(0, min(int(ys.min()) - 1, math.floor(ay)))
        x1 = min(cols, max(int(xs.max()) + 2, math.ceil(ax)))
        y1 = min(rows, max(int(ys.max()) + 2, math.ceil(ay)))
        picked = [np.ascontiguousarray(frame[y0:y1, x0:x1]) for frame in picked]
        rest = np.ascontiguousarray(rest[y0:y1, x0:x1])
        ax, ay, cols, rows = ax - x0, ay - y0, x1 - x0, y1 - y0
        trimmed = [x0, y0, x1, y1]
    warnings = [str(w) for w in how.get("warnings") or []]
    if view and head is None:
        warnings.append("a walk toward or away from the viewer without --head-rows or --head-box: name the rows of the "
                        "head, so that the sprite's own head is in every drawing (the body lock keeps only the cells that "
                        "stand still)")
    if is_idle(record["job"].get("action")) and float(np.mean(drifts)) > IDLE_DRIFT:
        warnings.append(f"the drawings differ from the sprite on {round(100 * float(np.mean(drifts)))} percent of its "
                        f"cells on average, after the locks (lost, added or visibly recoloured; up to "
                        f"{round(100 * max(drifts))}): the clip redrew the figure; breath keeps every cell, or make a "
                        "new take")
    out = _new_dir(o.output_dir)
    if torn:
        plan = write_again(out, folder, record, sprite, torn)
        warnings.append(f"the video model tore {len(torn)} of the {len(indices)} drawings (video frames "
                        f"{', '.join(str(i) for i in torn)}): look at review.png; have them painted again with the plan "
                        f"{plan.name} (generate2dsprite/scripts/key_poses.py ask, read), then finish --again")
    locks = [r["head"] for r in reports if "head" in r]
    bodies = [r["body"] for r in reports if "body" in r]
    residue = own_colours_only(picked, sprite, line, record.get("keyColor") or "magenta")
    fields = {"frames": {"path": str(folder), "sha256": forge_core.sha256_file(folder / FRAMES_FILE)},
              "picked": how, "videoFrames": [int(i) for i in indices], "flipped": bool(o.flip), "trimmedTo": trimmed,
              "headRows": o.head_rows or None, "headBox": o.head_box or None, "line": _hex(line) if line is not None else None,
              "closedOutline": bool(o.closed_outline or o.line),
              "bodyLock": {"from": body_from, "cells": int(body.sum())} if body is not None else None,
              "walkView": view, "keyResidue": residue, "drift": drifts, "clipDrift": raw, "torn": torn,
              "paintedAgain": again, "warnings": warnings,
              "clean": reports}
    package = write_set(out, o.name, picked, durations, loop, events, (ax, ay), rest=rest,
                        labels=[f"{i}: {d} ms{' torn' if i in torn else ' painted' if i in painted else ''}"
                                for i, d in zip(indices, durations)],
                        method=f"pixel_motion {how['mode']}: video frames {','.join(str(i) for i in indices)}"
                               + (f"; painted again: {','.join(str(i) for i in sorted(painted))}" if painted else ""),
                        key=record.get("keyColor") or "magenta", art_source="video", package=not o.no_package, fields=fields,
                        allow_residue=residue["ownColoursOnly"] and residue["leaningColours"] > 0)
    return {"status": "ok", "output": str(out), "metadata": str(out / "motion.json"), "name": o.name, "frames": len(picked),
            "videoFrames": [int(i) for i in indices], "durationsMs": durations, "loopPolicy": loop,
            "frameSize": [int(cols), int(rows)], "anchor": [ax, ay], "picked": how, "walkView": view,
            "headLocked": [bool(lock["locked"]) for lock in locks] if locks else None,
            "bodyLocked": [bool(lock["locked"]) for lock in bodies] if bodies else None, "keyResidue": residue,
            "drift": {"mean": round(float(np.mean(drifts)), 4), "worst": max(drifts),
                      "clipMean": round(float(np.mean(raw)), 4)}, "breathed": breathed, "torn": torn,
            "again": str(out / AGAIN_FILE) if torn else None, "paintedAgain": sorted(painted), "warnings": warnings,
            "review": str(out / "review.png"), "package": str(out / "package") if package else None}


def write_set(out: Path, name: str, drawings: Sequence[np.ndarray], durations: Sequence[int], loop: str,
              events: Sequence[dict], anchor: Sequence[float], *, rest: np.ndarray, labels: Sequence[str], method: str,
              key: str, art_source: str, package: bool, fields: dict, allow_residue: bool = False) -> dict | None:
    """A motion set written into the new folder ``out``: clean/frame_000.png ..., strip.png, selection.json
    (forge-frame-selection/v2), review.png (``rest``, the sprite where it stands, then every drawing with its
    label), package/ (engine_export.py package, unless ``package`` is false) and motion.json (``fields`` and what
    every set has: the durations, the loop policy, the events, the frame size and the anchor, which is the point
    of the feet in every drawing). Returns the package's result or None."""
    rows, cols = drawings[0].shape[:2]
    ax, ay = (float(v) for v in anchor)
    durations = [int(d) for d in durations]
    (out / "clean").mkdir()
    for n, frame in enumerate(drawings):
        Image.fromarray(frame, "RGBA").save(out / "clean" / f"frame_{n:03d}.png")
    strip = Image.new("RGBA", (cols * len(drawings), rows), (0, 0, 0, 0))
    for n, frame in enumerate(drawings):
        strip.paste(Image.fromarray(frame, "RGBA"), (n * cols, 0))
    strip.save(out / "strip.png")
    hashes = [forge_core.sha256_file(out / "clean" / f"frame_{n:03d}.png") for n in range(len(drawings))]
    selection = {"schema": SELECTION_SCHEMA, "sourceDirectory": "clean", "sourceHashes": hashes, "start": 0,
                 "endExclusive": len(drawings), "sourceIndices": list(range(len(drawings))), "durations_ms": durations,
                 "loopPolicy": loop, "events": list(events), "status": "selected", "method": method}
    _write_json(out / "selection.json", selection)
    per_row = min(len(drawings) + 1, REVIEW_COLUMNS)
    zoom = max(1, min(8, 1800 // (cols * per_row), 480 // rows))
    contact_sheet([rest] + list(drawings), ["sprite"] + list(labels), zoom, per_row).save(out / "review.png")
    motion = {"schema": MOTION_SCHEMA, "tool": {"name": TOOL_NAME, "version": TOOL_VERSION}, "name": name}
    motion.update(fields)
    motion.update({"durationsMs": durations, "totalMs": int(sum(durations)), "loopPolicy": loop, "events": list(events),
                   "frameSize": [int(cols), int(rows)], "anchor": [ax, ay], "strip": "strip.png",
                   "differenceToNext": [pg.frame_distance(drawings[i], drawings[(i + 1) % len(drawings)])
                                        for i in range(len(drawings))]})
    result = None
    if package:
        argv = [sys.executable, str(HERE / "engine_export.py"), "package", "--clean-dir", str(out / "clean"),
                "--output-dir", str(out / "package"), "--name", name, "--selection", str(out / "selection.json"),
                "--source-size", f"{cols},{rows}", "--source-anchor", f"{ax:g},{ay:g}", "--pixel-art", "--sampling", "nearest",
                "--resampler", "nearest", "--formats", "png", "--art-source", art_source, "--key", str(key)]
        overridden = False
        try:
            try:
                result = _run_json(argv)
            except MotionError as error:
                # the edge colours the residue gate counts are the sprite's own (own_colours_only): the package is
                # made again with the gate's recorded override; any other refusal stands
                if not (allow_residue and "key residue" in str(error)):
                    raise
                result, overridden = _run_json(argv + ["--allow-key-residue"]), True
        except MotionError as error:
            raise MotionError(f"{error} (nothing was written; pass --no-package to get the cleaned drawings without a "
                              "package and look at them)") from None
        if isinstance(fields.get("keyResidue"), dict):
            fields["keyResidue"]["gateOverridden"] = overridden
            motion["keyResidue"] = fields["keyResidue"]
        motion["package"] = {"path": "package", "manifest": "package/animation.json", "qa": result.get("status"),
                             "residueOverridden": overridden}
    _write_json(out / "motion.json", motion)
    return result


# --------------------------------------------------------------------------- measure (a walk, before it is picked)

NEARLY_SAME = 0.3         # a frame that changes less than this share of a typical step only repeats the frame before
ON_TWOS = 0.35            # this share of repeating frames says the clip is drawn on twos
BODY_REACH = 0.12         # of the sprite's width: the columns over the feet that are the body (a staff beside it is not)
FEET_REACH = 0.6          # of the sprite's width: how far from the feet's middle a foot is looked for
PINNED = 0.4              # an edge of the feet that stands at one place for this share of the drawings is no foot


def _feet_of(record: dict, sprite: np.ndarray) -> tuple[float, int]:
    """The feet's middle (a column) and their row on the frames' canvas, from the sprite's own feet."""
    middle, row = pg.boots(sprite)
    return record["spriteAt"][0] + middle, int(record["spriteAt"][1] + row)


def _ground_runs(opaque: np.ndarray, y: int, x0: int, x1: int) -> list[tuple[int, int]]:
    """The runs of columns (first, last) between x0 and x1 that hold a cell in the ground rows: the two rows above
    the feet's row, that row and the one below."""
    band = opaque[max(0, y - 2):y + 2, x0:x1 + 1].any(axis=0)
    runs, start = [], None
    for i, on in enumerate(list(band) + [False]):
        if on and start is None:
            start = i
        elif not on and start is not None:
            runs.append((x0 + start, x0 + i - 1))
            start = None
    return runs


def _is_pole(opaque: np.ndarray, run: Sequence[int], y: int, need: int) -> bool:
    """Is a run of the ground rows the foot of a pole (a staff, a spear set on the ground)? It is at most four
    cells wide and stays thin for ``need`` rows above the ground rows; a leg joins the body or a robe sooner."""
    a, b = run
    if b - a + 1 > 4:
        return False
    rows, width = 0, opaque.shape[1]
    for r in range(max(0, y - 2) - 1, -1, -1):
        if not opaque[r, a:b + 1].any():
            break
        lo, hi = a, b
        while lo > 0 and opaque[r, lo - 1]:
            lo -= 1
        while hi < width - 1 and opaque[r, hi + 1]:
            hi += 1
        if hi - lo + 1 > 5:
            break
        rows += 1
    return rows >= need


def feet_series(frames: Sequence[np.ndarray], feet: Sequence[float], width: int, height: int | None = None) -> np.ndarray:
    """Per frame: the body's height over the feet's row, and the left and the right edge of what stands on the
    ground (cells from the feet's middle), read in the two rows above the feet's row, that row and the one below.
    A pole that is set on the ground (a staff) is no foot and is left out, unless nothing else stands there."""
    x, y = int(round(feet[0])), int(feet[1])
    body, reach = max(2, int(round(BODY_REACH * width))), max(8, int(round(FEET_REACH * width)))
    need = max(6, int(round(0.12 * (height or 50))))
    out = np.zeros((len(frames), 3), dtype=np.int32)
    for n, frame in enumerate(frames):
        opaque = frame[..., 3] > 0
        rows = np.where(opaque[:, max(0, x - body):x + body + 1].any(axis=1))[0]
        out[n, 0] = int(y - rows.min() + 1) if len(rows) else 0
        runs = _ground_runs(opaque, y, max(0, x - reach), min(opaque.shape[1] - 1, x + reach))
        stands = [run for run in runs if not _is_pole(opaque, run, y, need)] or runs
        if stands:
            out[n, 1], out[n, 2] = stands[0][0] - x, stands[-1][1] - x
    return out


def facing_of(series: np.ndarray) -> str:
    """Which way a walk in place faces: the standing foot travels back slowly and the front edge jumps forward at
    a footfall, so the many small steps of the feet's edges point away from the facing."""
    small = np.concatenate([np.diff(series[:, 1]), np.diff(series[:, 2])])
    small = small[(small != 0) & (np.abs(small) <= 3)]
    return "right" if (small < 0).sum() >= (small > 0).sum() else "left"


def _pinned(edge: np.ndarray) -> bool:
    """Does an edge of the feet stand still most of the time (a blade's tip that drags on the ground)?"""
    if not len(edge):
        return True
    values, counts = np.unique(np.round(edge), return_counts=True)
    most = values[counts.argmax()]
    return float((np.abs(edge - most) <= 1).mean()) > PINNED


def steps_by_lags(frames: Sequence[np.ndarray], first: int, last: int, shortest: int = 6, longest: int = 16) -> tuple[int, int]:
    """(video frames a step, video frames a pair of steps) from the lags at which the moving part of a clip is most
    like itself; (0, 0) when the clip is too short."""
    lo, hi = first + 4, last - 4

    def cost(lag: int) -> float:
        pairs = [pg.frame_distance(frames[k], frames[k + lag]) for k in range(lo, hi - lag)]
        return float(np.mean(pairs)) if pairs else float("inf")

    costs = {lag: cost(lag) for lag in range(shortest, longest + 1)}
    if not costs or min(costs.values()) == float("inf"):
        return 0, 0
    step = min(costs, key=lambda lag: (costs[lag], lag))
    wide = {lag: cost(lag) for lag in range(int(round(1.6 * step)), int(round(2.4 * step)) + 1)}
    pair = min(wide, key=lambda lag: (wide[lag], abs(lag - 2 * step)))
    if wide[pair] == float("inf"):
        return step, 0
    return step, pair


def measure_walk(frames: Sequence[np.ndarray], feet: Sequence[float], width: int, fps: float, *, facing: str | None = None,
                 per_step: int = 4, height: int | None = None) -> dict:
    """What a walk clip's frames say before any is picked (see the module's text)."""
    count = len(frames)
    series = feet_series(frames, feet, width, height)
    facing = facing or facing_of(series)
    front = (series[:, 2] if facing == "right" else -series[:, 1]).astype(np.float64)
    back = (series[:, 1] if facing == "right" else -series[:, 2]).astype(np.float64)
    steps = [pg.frame_distance(frames[i], frames[i + 1]) for i in range(count - 1)]
    first, last = pg.moving_span(frames)
    typical = float(np.percentile(steps[first:last], 75)) if last > first else 0.0
    repeats = {i + 1 for i in range(first, last) if steps[i] < NEARLY_SAME * typical}
    kept = [k for k in range(first, last + 1) if k not in repeats]          # the drawings: a clip on twos shows each twice
    lag_step, lag_pair = steps_by_lags(frames, first, last) if typical > 0 else (0, 0)      # a clip that stands still has no step
    # the footfalls: where the front edge of the feet is farthest forward. When something pins that edge (a blade's
    # tip that drags in front), the toe-offs: where the back edge is farthest back
    if not _pinned(front[kept]):
        marks, edge, sign = "footfalls (the front edge of the feet)", front[kept], 1.0
    elif not _pinned(back[kept]):
        marks, edge, sign = "toe-offs (the back edge of the feet)", back[kept], -1.0
    else:
        marks, edge, sign = "none (both edges of the feet stand still)", front[kept], 1.0
    peak = sign * edge
    high = float(np.percentile(peak, 75)) if len(kept) > 1 else 0.0
    falls = [k for j, k in enumerate(kept[:-1])
             if peak[j] >= peak[max(0, j - 1)] and peak[j] > peak[j + 1] and peak[j] >= high
             and peak[j] >= peak[max(0, j - 4):j + 5].max()] if typical > 0 and not marks.startswith("none") else []
    gaps = [b - a for a, b in zip(falls, falls[1:])]
    stride = float(np.median([front[k] - back[k] for k in falls])) if falls else 0.0
    # how fast the standing foot travels back: that edge over two drawings, where it falls steadily (a footfall
    # throws it forward and a foot that rolls makes it stand still for a drawing; the median leaves both out)
    moving = front if sign > 0 else back
    travel = [(moving[a] - moving[b]) / float(b - a) for a, b in zip(kept, kept[2:])
              if 0 < moving[a] - moving[b] <= max(8.0, 0.5 * stride)]
    per_frame = float(np.median(travel)) if travel else 0.0
    even = bool(len(gaps) >= 2 and float(np.std(gaps)) <= 0.2 * float(np.mean(gaps))
                and (not lag_step or abs(float(np.median(gaps)) - lag_step) <= 0.25 * lag_step))
    step = float(np.median(gaps)) if even else (float(lag_step) if lag_step else None)
    result = {"facing": facing, "frames": count, "fps": round(fps, 3), "movingSpan": [int(first), int(last)],
              "marks": marks, "footfalls": [int(k) for k in falls], "framesBetweenFootfalls": [int(g) for g in gaps],
              "evenSteps": even, "stepByLags": [int(lag_step), int(lag_pair)],
              "stepFrames": step, "stepSeconds": round(step / fps, 3) if step else None,
              "strideCells": round(stride, 1), "repeatingFrames": len(repeats),
              "onTwos": bool(len(repeats) > ON_TWOS * max(1, last - first)),
              "cellsBackPerFrame": round(per_frame, 2), "speedPxPerSecond": round(per_frame * fps, 1),
              "series": {"bodyHeight": [int(v) for v in series[:, 0]], "back": [int(v) for v in back],
                         "front": [int(v) for v in front]},
              "stepPair": None, "pick": None, "msList": None, "warnings": []}
    pairs = [(pg.frame_distance(frames[a], frames[b]), a, b) for a, b in zip(falls, falls[2:])] if even else []
    if pairs:
        # of the pairs that close about as well as the best one: the pair whose two steps are most alike in length
        # (an even rhythm), and of those the latest (a walk has settled by then)
        least = min(pair[0] for pair in pairs)
        middle = {a: b for a, b in zip(falls, falls[1:])}
        closure, start, end = min((pair for pair in pairs if pair[0] <= 1.15 * least),
                                  key=lambda pair: (abs((middle[pair[1]] - pair[1]) - (pair[2] - middle[pair[1]])), -pair[1]))
        how = "from a footfall to the footfall after the next"
    elif lag_pair:
        # no steady marks: the stretch of a pair of steps' length (as the lags say) that closes best, at its start and
        # one frame on; the latest of those that are as good
        tried = [((pg.frame_distance(frames[s], frames[s + p]) + pg.frame_distance(frames[s + 1], frames[s + p + 1])) / 2.0, -s, s, s + p)
                 for p in (lag_pair - 1, lag_pair, lag_pair + 1) for s in range(first + 2, last - p - 2)]
        if not tried:
            tried = [(float(pg.frame_distance(frames[first], frames[min(count - 1, first + lag_pair)])), -first, first,
                      min(count - 1, first + lag_pair))]
        closure, _, start, end = min(tried)
        how = "the stretch of two steps' length that closes best (the feet's edges give no steady marks)"
        result["warnings"].append("the feet's edges give no steady footfalls (a robe, a pole or a blade on the ground hides "
                                  "them): the step is read from the lags at which the clip is like itself; look at legs.png")
    else:
        result["warnings"].append("no step was found: this is no steady walk in place; look at the frames sheet and name the "
                                  "frames yourself")
        return result
    distinct = [k for k in kept if start <= k < end]
    want = 2 * per_step
    if len(distinct) < want:
        result["warnings"].append(f"the pair of steps holds only {len(distinct)} different drawings, fewer than {want}: "
                                  "all of them are taken")
        picks = distinct
    else:
        picks = [distinct[int(k * len(distinct) / want)] for k in range(want)]
    holds = [b - a for a, b in zip(picks, picks[1:] + [end])]
    result.update({"stepPair": {"from": int(start), "to": int(end), "cellsThatDiffer": int(round(closure)), "how": how},
                   "pick": [int(k) for k in picks],
                   "msList": [max(1, forge_core.round_half_up(1000.0 * hold / fps)) for hold in holds]})
    heights = series[picks, 0]
    if int(heights.max() - heights.min()) > 3:
        result["warnings"].append(f"the body's height changes by {int(heights.max() - heights.min())} cells within the "
                                  "pair of steps: a hop, not a walk; look at legs.png")
    return result


# A walk toward or away from the viewer (down and up on a top-down map): the feet do not travel back, a foot is lifted
# and set down under its hip in turn. Which foot is off the ground is read per frame; on two clips of 28-row figures
# made with the front walk words it gave runs of one foot, then the other, about 16 and 14 frames a pair (2026-12-08).
LIFT_LEGS = 0.3           # of the sprite's height: the rows over the feet in which a foot is looked for
LIFT_REACH = 0.45         # of the sprite's width: how far to each side of the feet's middle
EVEN_STRIDES = 0.2        # strides whose lengths differ by more than this share of their median are no steady walk


def view_of(facing: Any) -> str | None:
    """'front' or 'back' for a facing toward or away from the viewer (front, down; back, up), else None."""
    return {"front": "front", "down": "front", "back": "back", "up": "back"}.get(str(facing or "").strip().lower())


def lifted_feet(frames: Sequence[np.ndarray], feet: Sequence[float], width: int, height: int) -> np.ndarray:
    """Per frame: how many cells the foot on the viewer's left of the feet's middle and the foot on its right stand
    above the feet's row (0: on the ground). A foot is the lowest cell among the LIFT_LEGS rows over the row."""
    x, y = float(feet[0]), int(feet[1])
    middle = int(math.floor(x + 0.5))                          # columns before it are the left foot
    legs, reach = max(3, int(round(LIFT_LEGS * height))), max(3, int(round(LIFT_REACH * width)))
    out = np.zeros((len(frames), 2), dtype=np.int32)
    for n, frame in enumerate(frames):
        opaque = frame[..., 3] > 0
        top = max(0, y - legs)
        for side, (c0, c1) in enumerate(((max(0, middle - reach), middle), (middle, min(opaque.shape[1], middle + reach)))):
            rows = np.where(opaque[top:y + 3, c0:c1].any(axis=1))[0]
            out[n, side] = max(0, y - (top + int(rows.max()))) if len(rows) else legs
    return out


def lifted_marks(lifts: np.ndarray) -> str:
    """One letter a frame: L (the foot on the viewer's left is higher), R, or . (level)."""
    return "".join("L" if a > b else ("R" if b > a else ".") for a, b in lifts)


def front_walk_stride(frames: Sequence[np.ndarray], lifts: np.ndarray, fps: float, count: int = 8) -> dict:
    """One clean stride of a walk toward or away from the viewer: from the frame where one foot leaves the ground to
    the frame where it leaves it again (the other foot was lifted between), of the length most strides have, closing
    best, the latest of those (a walk has settled by then). ``count`` drawings at even steps through it, every one
    for the same time. Returns the marks, the strides, the stride taken, the picks and their durations, or warnings."""
    marks = lifted_marks(lifts)
    first, last = pg.moving_span(frames)
    runs, start = [], None                      # (foot, first frame) of every run of one foot lifted
    for k in range(first, last + 1):
        if marks[k] in "LR" and (k == first or marks[k] != marks[k - 1]):
            runs.append((marks[k], k))
    strides = []
    for n, (foot, at) in enumerate(runs):
        nxt = next((j for j in range(n + 1, len(runs)) if runs[j][0] == foot), None)
        if nxt is not None and any(runs[j][0] != foot for j in range(n + 1, nxt)):
            strides.append((at, runs[nxt][1], foot))
    result = {"marks": "lifted feet: which foot is off the ground (L: the foot on the viewer's left)", "lifted": marks,
              "strides": [[int(a), int(b)] for a, b, _ in strides], "stride": None, "pick": None, "msList": None,
              "warnings": []}
    if len(strides) < 2:
        result["warnings"].append("the feet do not take turns: one foot is not lifted after the other (legs that only "
                                  "open and close, or no walk). Make a new take with the front or back walk words "
                                  "(prepare --facing front|back), or make the walk from one step pose (walk4)")
        return result
    lengths = np.array([b - a for a, b, _ in strides], dtype=np.float64)
    median = float(np.median(lengths))
    if float(lengths.std()) > EVEN_STRIDES * median:
        result["warnings"].append(f"the strides are uneven ({', '.join(str(int(v)) for v in lengths)} frames): look at the "
                                  "frames sheet; the stride taken is one of the most common length")
    near = [s for s in strides if abs((s[1] - s[0]) - median) <= max(1.0, 0.1 * median)] or strides
    closure = {s: pg.frame_distance(frames[s[0]], frames[min(len(frames) - 1, s[1])]) for s in near}
    least = min(closure.values())
    a, b, foot = max((s for s in near if closure[s] <= 1.15 * least + 1), key=lambda s: s[0])
    period = b - a
    n = max(2, min(int(count), period))
    picks = sorted({a + int(round(k * period / float(n))) for k in range(n)})
    total = max(len(picks), forge_core.round_half_up(1000.0 * period / fps))
    result.update({"stride": {"from": int(a), "to": int(b), "frames": int(period), "seconds": round(period / fps, 3),
                              "startsWith": foot, "cellsThatDiffer": int(round(closure[(a, b, foot)]))},
                   "pick": [int(k) for k in picks], "msList": forge_core.frame_durations(total, len(picks))})
    return result


def measure_front_walk(frames: Sequence[np.ndarray], feet: Sequence[float], width: int, height: int, fps: float,
                       view: str, per_step: int = 4) -> dict:
    """measure for a walk toward (front) or away from (back) the viewer: the stride from which foot is lifted
    (front_walk_stride) in the shape of measure_walk's result. The ground speed cannot be read from feet that do not
    travel back: set the map speed by eye."""
    first, last = pg.moving_span(frames)
    steps = [pg.frame_distance(frames[i], frames[i + 1]) for i in range(len(frames) - 1)]
    typical = float(np.percentile(steps[first:last], 75)) if last > first else 0.0
    repeats = {i + 1 for i in range(first, last) if steps[i] < NEARLY_SAME * typical}
    lifts = lifted_feet(frames, feet, width, height)
    found = front_walk_stride(frames, lifts, fps, 2 * per_step)
    stride = found["stride"]
    result = {"facing": view, "frames": len(frames), "fps": round(fps, 3), "movingSpan": [int(first), int(last)],
              "marks": found["marks"], "lifted": found["lifted"], "strides": found["strides"], "footfalls": [],
              "framesBetweenFootfalls": [], "evenSteps": not any("uneven" in w for w in found["warnings"]) and bool(stride),
              "stepByLags": [0, 0], "stepFrames": (stride["frames"] / 2.0) if stride else None,
              "stepSeconds": round(stride["seconds"] / 2.0, 3) if stride else None, "strideCells": None,
              "repeatingFrames": len(repeats), "onTwos": bool(len(repeats) > ON_TWOS * max(1, last - first)),
              "cellsBackPerFrame": None, "speedPxPerSecond": None,
              "series": {"liftedLeft": [int(v) for v in lifts[:, 0]], "liftedRight": [int(v) for v in lifts[:, 1]]},
              "stepPair": ({"from": stride["from"], "to": stride["to"], "cellsThatDiffer": stride["cellsThatDiffer"],
                            "how": "from the frame where one foot leaves the ground to the frame where it leaves it again"}
                           if stride else None),
              "pick": found["pick"], "msList": found["msList"], "warnings": list(found["warnings"])}
    if found["pick"]:
        heights = feet_series(frames, feet, width, height)[found["pick"], 0]
        if int(heights.max() - heights.min()) > 3:
            result["warnings"].append(f"the body's height changes by {int(heights.max() - heights.min())} cells within the "
                                      "stride: a hop, not a walk; look at legs.png")
    return result


def legs_picture(frames: Sequence[np.ndarray], numbers: Sequence[int], feet: Sequence[float], width: int, height: int,
                 per_row: int = 4) -> Image.Image:
    """The lower body of the named frames, enlarged, each with its number and the ground line."""
    x, y = int(round(feet[0])), int(feet[1])
    reach = max(8, int(round(FEET_REACH * width))) + 2
    above = max(8, int(round(0.55 * height)))
    cw, ch = 2 * reach + 1, above + 3
    per_row = max(1, min(per_row, len(numbers)))
    zoom = max(2, min(12, 2000 // (per_row * cw)))
    rows = math.ceil(len(numbers) / per_row)
    page = Image.new("RGB", (per_row * cw * zoom, rows * (ch * zoom + 16)), (128, 128, 136))
    draw = ImageDraw.Draw(page)
    for n, number in enumerate(numbers):
        frame = frames[number]
        part = np.zeros((ch, cw, 4), dtype=np.uint8)
        x0, y0 = x - reach, y - above
        sx0, sy0 = max(0, x0), max(0, y0)
        sx1, sy1 = min(frame.shape[1], x0 + cw), min(frame.shape[0], y0 + ch)
        if sx1 > sx0 and sy1 > sy0:
            part[sy0 - y0:sy1 - y0, sx0 - x0:sx1 - x0] = frame[sy0:sy1, sx0:sx1]
        big = Image.fromarray(part, "RGBA").resize((cw * zoom, ch * zoom), Image.NEAREST)
        px, py = (n % per_row) * cw * zoom, (n // per_row) * (ch * zoom + 16)
        page.paste(big, (px, py + 16), big)
        draw.text((px + 4, py + 2), f"frame {number}", fill=(255, 255, 255))
        ground = py + 16 + (above + 1) * zoom
        draw.line([(px, ground), (px + cw * zoom - 1, ground)], fill=(255, 255, 255))
    return page


def cmd_measure(o: argparse.Namespace) -> dict:
    folder = Path(o.frames_dir)
    record, frames, sprite = load_frames(folder)
    fps = _fps(record["clip"]["fps"])
    feet = _feet_of(record, sprite)
    height, width = sprite.shape[:2]
    if o.per_step < 2:
        raise MotionError("--per-step is at least 2 drawings a step")
    view = view_of(o.facing) if o.facing else view_of(record["job"].get("facing"))
    if view:
        found = measure_front_walk(frames, feet, width, height, fps, view, per_step=o.per_step)
    else:
        found = measure_walk(frames, feet, width, fps, facing=o.facing, per_step=o.per_step, height=height)
    if o.show:
        try:
            shown = [int(v) for v in o.show.split(",")]
        except ValueError:
            raise MotionError("--show is video frames by number, a,b,c,...") from None
        if any(not 0 <= k < len(frames) for k in shown):
            raise MotionError(f"--show names a frame outside 0..{len(frames) - 1}")
    else:
        shown = found["pick"] or found["footfalls"] or list(range(0, len(frames), max(1, len(frames) // 8)))[:8]
    out = _new_dir(o.output_dir)
    legs_picture(frames, shown, feet, width, height).save(out / "legs.png")
    finish = None
    if found["pick"]:
        finish = (f"--pick {','.join(str(k) for k in found['pick'])} --ms-list {','.join(str(v) for v in found['msList'])} "
                  "--loop cycle" + (f" --facing {view}" if view else ""))
    look = ("legs.png: the leg in front at one footfall must be the leg behind at the next. Legs that only open and close, "
            "or a hop, cannot be mended by picking: make a walk across the screen from a side view.")
    if view:
        look = ("legs.png: one foot is lifted and set down under its hip, then the other. Feet that never leave the ground "
                "and legs that only open and close cannot be mended by picking: make a new take with the front or back "
                "walk words, or make the walk from one step pose (walk4).")
    report = {"schema": WALK_SCHEMA, "tool": {"name": TOOL_NAME, "version": TOOL_VERSION},
              "frames": {"path": str(folder), "sha256": forge_core.sha256_file(folder / FRAMES_FILE)},
              "feet": {"middle": feet[0], "row": feet[1]}, "drawingsAStep": o.per_step, "legs": "legs.png",
              "legsShow": [int(k) for k in shown], "finish": finish, "look": look}
    report.update(found)
    _write_json(out / "measure.json", report)
    return {"status": "ok", "output": str(out), "metadata": str(out / "measure.json"), "legs": str(out / "legs.png"),
            "facing": found["facing"], "marks": found["marks"], "footfalls": found["footfalls"], "stepFrames": found["stepFrames"],
            "stepByLags": found["stepByLags"],
            "onTwos": found["onTwos"], "repeatingFrames": found["repeatingFrames"],
            "speedPxPerSecond": found["speedPxPerSecond"], "stepPair": found["stepPair"], "pick": found["pick"],
            "msList": found["msList"], "finish": finish, "lifted": found.get("lifted"), "warnings": found["warnings"]}


# --------------------------------------------------------------------------- breath (an idle made from the sprite)

LOWER_LEGS = (0.72, 0.88)     # of the height over the feet: the rows among which one is taken out
BREATH_MS = (620, 520)        # how long the sprite stands, and how long it is one cell lower


def breath_drawing(sprite: np.ndarray, rows: Sequence[int] | None = None) -> tuple[np.ndarray, dict]:
    """The sprite with its upper part one cell lower. One row of the lower legs is taken out of what stands on the
    feet (the row most like the row under it, so that taking it out shows least); everything above it comes down
    one cell; a part that reaches below that row without standing on the feet (a blade that hangs from the hand)
    comes down whole, and what would leave the sprite's last row is cut. Returns the drawing (the sprite's size)
    and {"rowTakenOut", "cost", "cellsThatChange"}."""
    sprite = np.asarray(sprite, np.uint8)
    opaque = sprite[..., 3] > 0
    runs, base = pg.feet_runs(sprite)
    lo, hi = rows if rows else (int(round(LOWER_LEGS[0] * (base + 1))), int(round(LOWER_LEGS[1] * (base + 1))))
    lo, hi = max(1, lo), min(base, hi)
    if lo >= hi:
        raise MotionError(f"there is no row to take out between rows {lo} and {hi}: the sprite is too small for a "
                          "breath of one cell, or --rows names no row above the feet")
    best = None
    for row in range(lo, hi):
        stands = _standing(opaque, row, base, runs)
        if not stands[row].any():
            continue
        cost = int((stands[row] & (sprite[row] != sprite[row + 1]).any(axis=1)).sum())
        if best is None or cost < best[0]:
            best = (cost, row, stands)
    if best is None:
        raise MotionError("no row of the lower legs stands on the feet: name the rows with --rows")
    cost, row, stands = best
    down = _lower(sprite, row, stands)
    return down, {"rowTakenOut": int(row), "cost": cost, "cellsThatChange": int((down != sprite).any(axis=2).sum())}


def _standing(opaque: np.ndarray, row: int, base: int, runs: Sequence[Sequence[int]]) -> np.ndarray:
    """The cells from ``row`` down that stand on the feet: the groups below the row that touch the feet's runs on the
    ground rows (``base`` and the row over it)."""
    feet = np.zeros_like(opaque)
    for x0, x1 in runs:
        feet[max(0, base - 1):base + 1, x0:x1 + 1] = opaque[max(0, base - 1):base + 1, x0:x1 + 1]
    below = opaque.copy()
    below[:row] = False
    stands = np.zeros_like(opaque)
    for group in pg.components(below):
        cells = np.asarray(group)
        if feet[cells[:, 0], cells[:, 1]].any():
            stands[cells[:, 0], cells[:, 1]] = True
    return stands


def _lower(image: np.ndarray, row: int, stands: np.ndarray) -> np.ndarray:
    """``image`` with ``row`` taken out of what stands on the feet: everything above it, and every part below it that
    does not stand on the feet, one cell lower; nothing goes under the last row."""
    opaque = image[..., 3] > 0
    down = np.zeros_like(image)
    stays = stands.copy()
    stays[:row + 1] = False
    down[stays] = image[stays]
    moves = opaque & ~stands
    moves[:row] = opaque[:row]
    moves[image.shape[0] - 1] = False
    ys, xs = np.where(moves)
    down[ys + 1, xs] = image[ys, xs]
    return down


def breathe_drawing(frame: np.ndarray, sprite: np.ndarray, at: Sequence[int], row: int) -> np.ndarray:
    """A drawing of a clip with the sprite's breath (in place): the row ``row`` of the sprite's lower legs (sprite rows,
    breath_drawing's choice) taken out where the sprite stands at ``at`` in the drawing, so the upper part, with the
    clip's swaying hair, tail or cloth, is one cell lower and the feet stay."""
    runs, base = pg.feet_runs(sprite)
    x, y = (int(v) for v in at)
    canvas_runs = [(x0 + x, x1 + x) for x0, x1 in runs]
    stands = _standing(frame[..., 3] > 0, row + y, base + y, canvas_runs)
    frame[...] = _lower(frame, row + y, stands)
    return frame


def cmd_breath(o: argparse.Namespace) -> dict:
    path = Path(o.sprite)
    if not path.is_file():
        raise MotionError(f"{path} does not exist")
    try:
        sprite = np.asarray(Image.open(path).convert("RGBA")).copy()
    except OSError as error:
        raise MotionError(f"cannot read {path.name}: {error}") from None
    sprite[..., 3] = np.where(sprite[..., 3] > 127, 255, 0)
    if not (sprite[..., 3] > 0).any():
        raise MotionError(f"{path.name} is empty")
    sprite = np.ascontiguousarray(pg.crop_to_figure(sprite))
    rows = None
    if o.rows:
        try:
            rows = tuple(int(v) for v in o.rows.split(","))
        except ValueError:
            rows = ()
        if len(rows) != 2:
            raise MotionError("--rows is A,B: the sprite's rows among which one is taken out (A up to, not including, B)")
    if o.ms_list:
        try:
            durations = [int(v) for v in o.ms_list.split(",")]
        except ValueError:
            durations = []
        if len(durations) != 2 or min(durations) < 1:
            raise MotionError("--ms-list is two whole durations in ms: the sprite, then the breath")
    else:
        durations = list(BREATH_MS)
    down, report = breath_drawing(sprite, rows)
    middle, base = pg.boots(sprite)
    drawings = [np.pad(drawing, ((1, 1), (1, 1), (0, 0))) for drawing in (sprite, down)]     # one empty cell around, as finish leaves
    anchor = (middle + 0.5 + 1, base + 1 + 1)
    key = o.key
    if key is None:                                 # the record pixel_look.py wrote beside the sprite names its key colour
        beside = path.with_suffix(".json")
        try:
            key = str(json.loads(beside.read_text(encoding="utf-8")).get("key") or "auto") if beside.is_file() else "auto"
        except (ValueError, OSError, AttributeError):
            key = "auto"
    out = _new_dir(o.output_dir)
    fields = {"frames": None, "picked": dict({"mode": "breath"}, **report), "videoFrames": [], "flipped": False, "trimmedTo": None,
              "madeFrom": {"sprite": str(path), "sha256": forge_core.sha256_file(path)}}
    package = write_set(out, o.name, drawings, durations, "cycle", [], anchor, rest=drawings[0],
                        labels=[f"sprite: {durations[0]} ms", f"breath: {durations[1]} ms"],
                        method=f"pixel_motion breath: row {report['rowTakenOut']} taken out", key=key, art_source="mixed",
                        package=not o.no_package, fields=fields)
    return {"status": "ok", "output": str(out), "metadata": str(out / "motion.json"), "name": o.name, "frames": 2,
            "durationsMs": durations, "loopPolicy": "cycle", "frameSize": [int(sprite.shape[1]) + 2, int(sprite.shape[0]) + 2],
            "anchor": [anchor[0], anchor[1]], "rowTakenOut": report["rowTakenOut"], "cellsThatChange": report["cellsThatChange"],
            "review": str(out / "review.png"), "package": str(out / "package") if package else None}


# --------------------------------------------------------------------------- walk4 (a classic four-beat walk from one step pose)

WALK4_MS = 125            # each of the four drawings: a cycle of 0.5 s, two steps of 0.25 s
CORE_SHARE = 0.5          # of the figure's width over its torso rows: the middle columns that are the body, not the arms


def _sprite_key(path: Path, given: str | None) -> str:
    """The key colour a sprite was made on: --key, else the record pixel_look.py wrote beside it, else auto."""
    if given is not None:
        return given
    beside = path.with_suffix(".json")
    try:
        return str(json.loads(beside.read_text(encoding="utf-8")).get("key") or "auto") if beside.is_file() else "auto"
    except (ValueError, OSError, AttributeError):
        return "auto"


def _read_sprite(path: Path) -> np.ndarray:
    if not path.is_file():
        raise MotionError(f"{path} does not exist")
    try:
        cells = np.asarray(Image.open(path).convert("RGBA")).copy()
    except OSError as error:
        raise MotionError(f"cannot read {path.name}: {error}") from None
    cells[..., 3] = np.where(cells[..., 3] > 127, 255, 0)
    if not (cells[..., 3] > 0).any():
        raise MotionError(f"{path.name} is empty")
    return cells


def mirror_axis(sprite: np.ndarray, rows: Sequence[int]) -> tuple[int, int]:
    """Twice the column about which the sprite's rows ``rows`` (its legs) best mirror onto themselves: the axis is
    on a cell's middle or between two cells. Returns (twice the axis, cells that miss)."""
    opaque = sprite[..., 3] > 0
    part = np.zeros_like(opaque)
    part[rows[0]:rows[1]] = opaque[rows[0]:rows[1]]
    ys, xs = np.where(part)
    if not len(xs):
        raise MotionError("the sprite has no cells in its leg rows")
    best = None
    for twice in range(2 * int(xs.min()), 2 * int(xs.max()) + 1):
        mirrored = twice - xs
        inside = (mirrored >= 0) & (mirrored < opaque.shape[1])
        shape = int((~inside).sum()) + int((~part[ys[inside], mirrored[inside]]).sum())
        colour = int((sprite[ys[inside], mirrored[inside]] != sprite[ys[inside], xs[inside]]).any(axis=1).sum())
        if best is None or (shape, colour) < best[1:]:
            best = (twice, shape, colour)
    return best[0], best[1] + best[2]


def torso_core(sprite: np.ndarray, top: int, hip: int) -> tuple[int, int, int, int]:
    """The body's box over the hip, as X0,Y0,X1,Y1: the middle CORE_SHARE of the figure's width over the rows from
    ``top`` to ``hip`` (the arms hang at the sides of it)."""
    opaque = sprite[..., 3] > 0
    lefts, rights = [], []
    for row in range(max(0, top), max(top + 1, hip)):
        xs = np.where(opaque[row])[0]
        if len(xs):
            lefts.append(int(xs.min()))
            rights.append(int(xs.max()) + 1)
    if not lefts:
        raise MotionError("the sprite has no cells over its hip")
    left, right = float(np.median(lefts)), float(np.median(rights))
    side = (right - left) * (1.0 - CORE_SHARE) / 2.0
    return int(round(left + side)), int(top), int(round(right - side)), int(hip)


def cmd_walk4(o: argparse.Namespace) -> dict:
    """A classic four-beat walk toward or away from the viewer from the sprite and ONE step pose (pixel_look.py pose):
    the sprite, the step one cell lower, the sprite, the step mirrored one cell lower. Only what the step changed in
    the legs and the arms is taken; the head rows and the body over the hip stay the sprite's own cells."""
    sprite_path, step_path = Path(o.sprite), Path(o.step)
    sprite, step = _read_sprite(sprite_path), _read_sprite(step_path)
    h, w = sprite.shape[:2]
    if o.step_at:
        try:
            at = [int(v) for v in o.step_at.split(",")]
        except ValueError:
            at = []
        if len(at) != 2:
            raise MotionError("--step-at is X,Y: the sprite's cell (0, 0) in the step's picture")
    else:
        beside = step_path.with_suffix(".json")
        try:
            at = list(json.loads(beside.read_text(encoding="utf-8")).get("masterAt") or [0, 0]) if beside.is_file() else [0, 0]
        except (ValueError, OSError):
            at = [0, 0]
    pad = max(2, int(at[0]), int(at[1]), step.shape[1] - w + 2, step.shape[0] - h + 2)
    rows, cols = h + 2 * pad, w + 2 * pad
    base = np.zeros((rows, cols, 4), dtype=np.uint8)
    base[pad:pad + h, pad:pad + w] = sprite
    pose = np.zeros_like(base)
    sx, sy = pad - int(at[0]), pad - int(at[1])
    if sx < 0 or sy < 0 or sy + step.shape[0] > rows or sx + step.shape[1] > cols:
        raise MotionError("the step does not fit around the sprite: check --step-at")
    pose[sy:sy + step.shape[0], sx:sx + step.shape[1]] = step
    _, feet_row = pg.feet_runs(sprite)
    hip = o.hip if o.hip is not None else int(round(LOWER_LEGS[0] * (feet_row + 1)))
    if not 0 < hip < h:
        raise MotionError(f"--hip is a row of the sprite, 1..{h - 1}")
    head_rows = o.head_rows or 0
    if not 0 <= head_rows < hip:
        raise MotionError("--head-rows is under --hip")
    if o.body_box:
        try:
            box = tuple(int(v) for v in o.body_box.split(","))
        except ValueError:
            box = ()
        if len(box) != 4 or not (0 <= box[0] < box[2] <= w and 0 <= box[1] < box[3] <= h):
            raise MotionError(f"--body-box is X0,Y0,X1,Y1 inside the {w}x{h} sprite")
    else:
        box = torso_core(sprite, 0, hip)
    keep = np.zeros((rows, cols), dtype=bool)                  # the sprite's own cells, whatever the step did there
    keep[pad:pad + head_rows, :] = True
    keep[pad + box[1]:pad + box[3], pad + box[0]:pad + box[2]] = True
    changed = (pose != base).any(axis=2)
    limbs = changed & ~keep
    equal = int(((base[..., 3] > 0) & ~changed).sum())
    if equal < 0.6 * int((sprite[..., 3] > 0).sum()):
        raise MotionError(f"the step keeps only {equal} of the sprite's {int((sprite[..., 3] > 0).sum())} cells: it is no "
                          "pose of this sprite (or --step-at is wrong)")
    if not limbs.any():
        raise MotionError("the step changes nothing in the legs or the arms: make the step pose again (pixel_look.py pose "
                          "takes the changes inside the silhouette)")
    twice, miss = mirror_axis(base, (pad + hip, pad + h))
    step_a = base.copy()
    step_a[limbs] = pose[limbs]
    step_b = base.copy()
    ys, xs = np.where(limbs)
    xb = twice - xs
    fits = (xb >= 0) & (xb < cols)
    step_b[ys[fits], xb[fits]] = pose[ys[fits], xs[fits]]
    lowered = []
    if not o.no_bob:
        downs = []
        legs = (pad + int(round(LOWER_LEGS[0] * (feet_row + 1))), pad + int(round(LOWER_LEGS[1] * (feet_row + 1))))
        for drawing in (step_a, step_b):
            down, report = breath_drawing(drawing, legs)
            pg.remove_islands(down, 4)               # a cell or two of the step that the mirrored side leaves alone
            downs.append(down)
            lowered.append(int(report["rowTakenOut"]) - pad)
        step_a, step_b = downs
    drawings = [base, step_a, base.copy(), step_b]
    if o.ms_list:
        try:
            durations = [int(v) for v in o.ms_list.split(",")]
        except ValueError:
            durations = []
        if len(durations) != 4 or min(durations) < 1:
            raise MotionError("--ms-list is four whole durations in ms: stand, step, stand, step")
    else:
        if o.ms < 1:
            raise MotionError("--ms is at least 1")
        durations = [int(o.ms)] * 4
    used = np.any([d[..., 3] > 0 for d in drawings], axis=0)
    yy, xx = np.where(used)
    x0, y0 = max(0, int(xx.min()) - 1), max(0, int(yy.min()) - 1)
    x1, y1 = min(cols, int(xx.max()) + 2), min(rows, int(yy.max()) + 2)
    drawings = [np.ascontiguousarray(d[y0:y1, x0:x1]) for d in drawings]
    middle, feet = pg.boots(sprite)
    anchor = (pad + middle + 0.5 - x0, pad + feet + 1 - y0)
    events = events_of(o, sum(durations))
    out = _new_dir(o.output_dir)
    picked = {"mode": "walk4", "axisTwice": int(twice - 2 * pad), "axisMiss": int(miss), "hip": int(hip),
              "headRows": int(head_rows), "bodyBox": [int(v) for v in box], "cellsTaken": int(limbs.sum()),
              "cellsKeptFromSprite": int((changed & keep).sum()), "rowTakenOut": lowered or None,
              "order": ["sprite", "step", "sprite", "step mirrored"]}
    fields = {"frames": None, "picked": picked, "videoFrames": [], "flipped": False, "trimmedTo": None,
              "madeFrom": {"sprite": str(sprite_path), "sha256": forge_core.sha256_file(sprite_path),
                           "step": str(step_path), "stepSha256": forge_core.sha256_file(step_path), "stepAt": [int(v) for v in at]}}
    key = _sprite_key(sprite_path, o.key)
    # as finish: drawings of nothing but the sprite's and the step's own colours (pose may add a few) whose edge the
    # residue gate counts (a reddish outline on the magenta it measures by) are packaged with its recorded override
    residue = own_colours_only(drawings, np.concatenate([base, pose], axis=1), None, key if key in dict(KEYS) else "magenta")
    fields["keyResidue"] = residue
    package = write_set(out, o.name, drawings, durations, "cycle", events, anchor, rest=drawings[0],
                        labels=[f"sprite: {durations[0]} ms", f"step: {durations[1]} ms", f"sprite: {durations[2]} ms",
                                f"step mirrored: {durations[3]} ms"],
                        method=f"pixel_motion walk4: the sprite and one step pose, mirrored about column {twice / 2.0 - pad:g}",
                        key=key, art_source="mixed", package=not o.no_package, fields=fields,
                        allow_residue=residue["ownColoursOnly"] and residue["leaningColours"] > 0)
    return {"status": "ok", "output": str(out), "metadata": str(out / "motion.json"), "name": o.name, "frames": 4,
            "durationsMs": durations, "loopPolicy": "cycle", "frameSize": [int(x1 - x0), int(y1 - y0)],
            "anchor": [anchor[0], anchor[1]], "axis": twice / 2.0 - pad, "axisMiss": int(miss), "hip": int(hip),
            "bodyBox": [int(v) for v in box], "cellsTaken": int(limbs.sum()), "rowTakenOut": lowered or None,
            "review": str(out / "review.png"), "package": str(out / "package") if package else None}


# --------------------------------------------------------------------------- poses (sets -> drawings by name)
def cmd_poses(o: argparse.Namespace) -> dict:
    """The drawings of finished sets under the names a game asks for, each with its place beside the root."""
    wanted, air = [], set((o.air or "").split(",")) - {""}
    for text in o.source:
        name, _, rest = text.partition("=")
        folder, picks = Path(rest), None
        if not folder.is_dir() and ":" in rest and not set(rest.rpartition(":")[2]) & set("/\\"):          # not the colon of a drive
            before, _, last = rest.rpartition(":")
            folder = Path(before)
            try:
                picks = [int(value) for value in last.split(",")]
            except ValueError:
                raise MotionError(f"--from {text}: after the colon stand numbers of drawings, for example 0,2,5") from None
        if not name or not all(c.isalnum() or c in "_-" for c in name):
            raise MotionError(f"--from {text}: write NAME=FOLDER, the name of letters, digits, - and _")
        if not (folder / "motion.json").is_file():
            raise MotionError(f"--from {text}: no motion.json in {folder} (finish, breath and walk4 write such a folder)")
        record = json.loads((folder / "motion.json").read_text(encoding="utf-8"))
        files = sorted((folder / "clean").glob("*.png"), key=gait_loop.natural_key)
        if picks is not None and not all(0 <= pick < len(files) for pick in picks):
            raise MotionError(f"--from {text}: the set has the drawings 0 to {len(files) - 1}")
        wanted.append((name, record["anchor"], [files[pick] for pick in (picks if picks is not None else range(len(files)))]))
    names = [name for name, *_ in wanted]
    if len(set(names)) < len(names) or air - set(names):
        raise MotionError("every --from needs a name of its own, and --air takes names given there")
    out, poses = _new_dir(o.output_dir), {}
    for name, anchor, files in wanted:
        placed = []
        for file in files:
            drawing = _read_sprite(file)
            rows, columns = np.nonzero(drawing[..., 3])
            box = (int(rows.min()), int(rows.max()) + 1, int(columns.min()), int(columns.max()) + 1)
            placed.append((drawing[box[0]:box[1], box[2]:box[3]], int(round(box[2] - anchor[0])), int(round(anchor[1] - box[1]))))
        low = min(y for *_, y in placed)
        for number, (drawing, x, y) in enumerate(placed, 1):
            pose = name if len(placed) == 1 else f"{name}{number}"
            if pose in poses:
                raise MotionError(f"two drawings would be called {pose!r}")
            Image.fromarray(np.ascontiguousarray(drawing), "RGBA").save(out / f"{pose}.png")
            poses[pose] = {"file": f"{pose}.png", "x": x, "y": 0 if name in air else y - low, "size": [drawing.shape[1], drawing.shape[0]]}
    forge_core.write_json(out / "poses.json", {
        "schema": POSES_SCHEMA, "tool": {"name": TOOL_NAME, "version": TOOL_VERSION}, "poses": poses,
        "place": "x = cells from the root to the drawing's left edge, y = cells from the ground up to its lowest row"})
    return {"status": "ok", "output": str(out), "metadata": str(out / "poses.json"), "poses": {name: record["size"] for name, record in poses.items()}}


# --------------------------------------------------------------------------- command line

def _staged(handler, options: argparse.Namespace) -> dict:
    """Run a command into a staging folder beside its --output-dir and publish that folder on a clean exit
    (forge_core.staged_output): a run that fails leaves nothing behind. The result names the published folder."""
    final = Path(options.output_dir)
    if os.path.lexists(final):
        raise MotionError(f"{final} exists already; name a new folder (nothing is ever replaced)")
    try:
        with forge_core.staged_output(final) as stage:
            options.output_dir = str(stage)
            result = handler(options)
    except FileExistsError:
        raise MotionError(f"{final} exists already; name a new folder (nothing is ever replaced)") from None
    published = str(final.parent.resolve() / final.name)
    return json.loads(json.dumps(result).replace(json.dumps(str(stage))[1:-1], json.dumps(published)[1:-1]))


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("prepare", help="the sprite on the provider canvas for one action, with the pixel paragraph")
    p.add_argument("--sprite", required=True, help="the 1x sprite (RGBA PNG, transparent around the figure)")
    p.add_argument("--action", required=True, help="the timeline template of prepare_i2v_input.py: idle, walk, attack ...")
    p.add_argument("--output-dir", "--out-dir", required=True, help="new job folder")
    p.add_argument("--subject", help="who the sprite shows, in a few words (goes into the prompt)")
    p.add_argument("--facing", help="facing direction: left, right, front (down), back (up) or free text; a walk facing "
                                    "front or back is asked with the front or back walk words")
    p.add_argument("--extra", help="what the action is, in words; added after the pixel paragraph")
    p.add_argument("--scale", type=int, help="video px a sprite pixel (default: the largest at which the action's room fits)")
    p.add_argument("--anchor", help="the root X,Y in sprite pixels (default: the middle of the feet, on the ground line)")
    p.add_argument("--outline", default="rule", choices=("rule", "drawn"),
                   help="drawn: the sprite's look has no outline, and the prompt does not speak of one (default rule)")
    p.add_argument("--subject-height", type=float, help="the sprite's height as a share of the canvas height")
    p.add_argument("--canvas", help="provider canvas W,H (default 1280,720)")
    p.add_argument("--key", help="key colour: auto, magenta, green or blue (default auto: the one the sprite's own edge "
                                 "and colours lean to least)")
    p.add_argument("--duration", type=float, help="the take's length in seconds (default 6)")
    f = sub.add_parser("frames", help="every frame of the clip on the sprite's grid and palette")
    f.add_argument("--clip", required=True, help="the image-to-video clip made from the job's input.png")
    f.add_argument("--job", required=True, help="the job folder of prepare (or its registration_job.json)")
    f.add_argument("--output-dir", "--out-dir", required=True, help="new folder for the frames")
    f.add_argument("--room", help="L,T,R,B: sprite pixels of room around the sprite (default: the action's room)")
    f.add_argument("--refit", action="store_true", help="fit the lattice's shift on every frame (default: the first "
                                                         "frame's shift for the whole clip)")
    f.add_argument("--raw-edges", action="store_true", help="read the edge cells as they are (default: the key colour "
                                                             "that compression blends into them is unmixed)")
    e = sub.add_parser("finish", help="pick the drawings, clean them and write the clip")
    e.add_argument("--frames-dir", required=True, help="the output folder of frames")
    e.add_argument("--name", required=True, help="the clip's name: letters, digits, - and _")
    e.add_argument("--output-dir", "--out-dir", required=True, help="new folder for the clip")
    e.add_argument("--mode", default="auto", choices=("auto", "cycle", "action"),
                   help="cycle: one loop found in the clip; action: equal steps of movement between two frames "
                        "(default: cycle for a loop action, else action)")
    e.add_argument("--pick", help="video frames by number, a,b,c,...: overrides --mode")
    e.add_argument("--count", type=int, help="how many drawings (default 8 for a cycle, 6 for an action)")
    e.add_argument("--period", type=int, help="cycle: its length in video frames (default: found)")
    e.add_argument("--start", type=int, help="cycle: its first video frame (default: where it closes best)")
    e.add_argument("--shortest", type=int, help="cycle: the shortest period tried in video frames (default 10; an idle: "
                                                "one second)")
    e.add_argument("--longest", type=int, help="cycle: the longest period tried (default 46, at least twice the shortest)")
    e.add_argument("--from", dest="first", type=int, help="action: its first video frame (default: where the motion starts)")
    e.add_argument("--to", dest="last", type=int, help="action: its last video frame (default: where the motion ends)")
    e.add_argument("--ms", type=int, help="every drawing's duration in ms")
    e.add_argument("--ms-list", help="the drawings' durations in ms, a,b,c,...")
    e.add_argument("--total-ms", type=int, help="the clip's length in ms, split evenly")
    e.add_argument("--loop", choices=LOOPS, help="loop policy (default: cycle for a loop action, else oneshot)")
    e.add_argument("--event", action="append", help="NAME=MS: a gameplay event (hit, step_l, ...); repeat")
    e.add_argument("--head-rows", type=int, help="the sprite's first rows that are its head: the sprite's own head is put "
                                                 "back where at least 45 percent of it is already there (walks, idles)")
    e.add_argument("--head-box", help="X0,Y0,X1,Y1 (sprite pixels, half-open): the head as a box, when a weapon or a "
                                      "wing stands beside it in the same rows; instead of --head-rows")
    e.add_argument("--breathe", default="auto", choices=("auto", "on", "off"),
                   help="the sprite's breath on a loop's drawings: in the loop's second half the upper part, with the "
                        "clip's swaying hair, tail or cloth, is one cell lower and the feet stay (auto, the default: an "
                        "idle cycle; on: any loop; off)")
    e.add_argument("--body-box", help="X0,Y0,X1,Y1 (sprite pixels, half-open): the body as a box: where a drawing and the "
                                      "sprite are both opaque inside it, the drawing takes the sprite's colour (no shimmer)")
    e.add_argument("--body-lock", default="auto", choices=("auto", "off"),
                   help="an idle cycle's body lock: auto (default: the part that stands still in its drawings, not the "
                        "head) or off")
    e.add_argument("--closed-outline", action="store_true", help="every cell that touches the outside becomes the line "
                                                                 "colour (a look with a closed outline)")
    e.add_argument("--line", help="the line colour #rrggbb (default: the sprite's own); implies --closed-outline")
    e.add_argument("--facing", choices=FACINGS, help="the walk's facing when its job does not say it: front or back (down "
                                                     "or up) picks one stride from which foot is lifted, gives every "
                                                     "drawing the same time and locks the body that stands still")
    e.add_argument("--again", help="drawings of this clip that were painted again: the folder key_poses.py read wrote for "
                                   "again.json; each takes the place of the video frame it is named after")
    e.add_argument("--flip", action="store_true", help="mirror every drawing (a view that faces the other way)")
    e.add_argument("--no-trim", action="store_true", help="keep the whole room around the sprite (default: trim to the drawings)")
    e.add_argument("--no-package", action="store_true", help="do not run engine_export.py package")
    m = sub.add_parser("measure", help="a walk read before it is picked: footfalls, step, speed, the drawings to take")
    m.add_argument("--frames-dir", required=True, help="the output folder of frames")
    m.add_argument("--output-dir", "--out-dir", required=True, help="new folder for measure.json and legs.png")
    m.add_argument("--facing", choices=FACINGS, help="which way the figure walks: left or right (default: read from the "
                                                     "feet), front or back (down or up: the stride is read from which "
                                                     "foot is lifted; default: the job's facing)")
    m.add_argument("--per-step", type=int, default=4, help="drawings a step (default 4: eight for a pair of steps)")
    m.add_argument("--show", help="video frames a,b,c,... for legs.png (default: the drawings it would take)")
    b = sub.add_parser("breath", help="an idle made from the sprite itself: its upper part one cell lower")
    b.add_argument("--sprite", required=True, help="the 1x sprite (RGBA PNG)")
    b.add_argument("--name", required=True, help="the clip's name: letters, digits, - and _")
    b.add_argument("--output-dir", "--out-dir", required=True, help="new folder for the clip")
    b.add_argument("--rows", help="A,B: the sprite's rows among which one is taken out (default: the lower legs)")
    b.add_argument("--ms-list", help=f"two durations in ms, the sprite then the breath (default {BREATH_MS[0]},{BREATH_MS[1]})")
    b.add_argument("--key", help="the key colour the sprite was made on, for the package's residue gate: magenta, green, "
                                 "blue, #rrggbb or none (default: the record beside the sprite, else auto)")
    b.add_argument("--no-package", action="store_true", help="do not run engine_export.py package")
    k = sub.add_parser("walk4", help="a classic four-beat walk toward or away from the viewer from the sprite and one "
                                     "step pose: no clip")
    k.add_argument("--sprite", required=True, help="the 1x sprite (RGBA PNG): the front or the back view")
    k.add_argument("--step", required=True, help="the step pose of that sprite (pixel_look.py pose: one foot lifted, the "
                                                 "arms swung); its record beside it says where the sprite lies in it")
    k.add_argument("--step-at", help="X,Y: the sprite's cell (0, 0) in the step's picture (default: masterAt in the "
                                     "step's record, else 0,0)")
    k.add_argument("--name", required=True, help="the clip's name: letters, digits, - and _")
    k.add_argument("--output-dir", "--out-dir", required=True, help="new folder for the clip")
    k.add_argument("--ms", type=int, default=WALK4_MS, help=f"every drawing's duration in ms (default {WALK4_MS}: a 0.5 s "
                                                            "cycle, two steps of 0.25 s)")
    k.add_argument("--ms-list", help="four durations in ms: stand, step, stand, step")
    k.add_argument("--hip", type=int, help="the sprite's first row of the legs (default: 0.72 of the height over the feet)")
    k.add_argument("--head-rows", type=int, help="the sprite's first rows that stay its own whatever the step did there "
                                                 "(default 0: only the body box)")
    k.add_argument("--body-box", help="X0,Y0,X1,Y1 (sprite pixels, half-open): the body that stays the sprite's own "
                                      "(default: the middle half of the figure's width, from its top to the hip)")
    k.add_argument("--no-bob", action="store_true", help="keep the steps at the sprite's height (default: one cell lower, "
                                                         "as breath lowers the upper part)")
    k.add_argument("--event", action="append", help="NAME=MS: a gameplay event (a footstep at 125 ms ...); repeat")
    k.add_argument("--key", help="the key colour the sprite was made on (default: the record beside the sprite, else auto)")
    k.add_argument("--no-package", action="store_true", help="do not run engine_export.py package")
    d = sub.add_parser("poses", help="finished sets as the drawings a game reads by name (poses.json)")
    d.add_argument("--from", dest="source", action="append", required=True, metavar="NAME=FOLDER[:N,N]",
                   help="a set that finish, breath or walk4 wrote; its drawings become NAME1, NAME2 ... (only these numbers, "
                        "counted from 0); repeat")
    d.add_argument("--air", help="names whose drawings are in the air (rise,top,fall): each is set down on the ground, the game "
                                 "lifts it")
    d.add_argument("--output-dir", "--out-dir", required=True, help="new folder: poses.json and a PNG for every drawing")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    options = parser.parse_args(argv)
    if getattr(options, "line", None) and not (len(options.line) == 7 and options.line.startswith("#")):
        parser.error("--line must be #rrggbb")
    if options.command == "finish" and sum(v is not None for v in (options.ms, options.ms_list, options.total_ms)) > 1:
        parser.error("give one of --ms, --ms-list and --total-ms")
    if options.command == "finish" and options.head_rows and options.head_box:
        parser.error("give one of --head-rows and --head-box")
    if options.command == "prepare" and options.anchor is not None:
        try:
            if len([float(v) for v in options.anchor.split(",")]) != 2:
                raise ValueError(options.anchor)
        except ValueError:
            parser.error("--anchor is X,Y in sprite pixels")
    try:
        handler = {"prepare": cmd_prepare, "frames": cmd_frames, "finish": cmd_finish, "measure": cmd_measure,
                   "breath": cmd_breath, "walk4": cmd_walk4, "poses": cmd_poses}[options.command]
        result = handler(options) if options.command == "prepare" else _staged(handler, options)   # prepare stages itself
    except MotionError as error:
        print(f"error: {forge_core.ascii_text(str(error))}", file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

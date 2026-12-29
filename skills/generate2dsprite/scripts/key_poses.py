#!/usr/bin/env python3
"""Key poses for a detailed pixel figure: a body that really moves, and every drawing painted with full care.

A video model moves the approved design, one clip an action. Its frames are soft and off the pixel grid, but the body in
them is right: weight, balance, which leg carries. The few frames that hold the movement are chosen by eye, an image
model paints each of them again as the finished sprite with the design beside it, and all paintings are read at one
scale, in one palette, each where it stands.

  design the approved painting as a sprite of true cells, at the height you plan: the base for broken parts, and a pose
  sheet  number the frames of a clip to choose the poses from; prints how large the figure is in each
  ask    the poses of a plan -> NAME/pose.png and NAME/prompt.txt for the painter
  read   the paintings -> one set: NAME.png (one pixel a cell), poses.json (where each drawing stands), overview.png
  sway   the same set with the held poses alive: hair, tails, cloth or flames bend from a still root, and it breathes

Plan (paths relative to it; "size", "turn", "above", "erase", "shift", "palette", "repairs", "sway" and a pose's own
"design" and "who" are optional):
  {"design": "wolf.png", "rows": 180, "palette": ["wolf-sprite.png"],
   "who": "a grey wolf with a torn ear and a bronze collar", "keep": "Four legs, one tail.",
   "light": "Cool light from the upper left.",
   "clips": {"leap": "clips/leap.mp4"},
   "poses": {"crouch": {"clip": "leap", "frame": 41, "say": "it gathers its hind legs under it, the chest low"},
             "air":    {"clip": "leap", "frame": 66, "size": 1.3, "say": "in the air, long and stretched"}},
   "repairs": {"air": [{"erase": [12, 40, 18, 52]}]},
   "sway":  {"crouch": {"tail": {"area": [[90, 20], [140, 10], [140, 80], [95, 60]], "root": [92, 50], "swing": 6}}}}
"rows" is the height of the design in cells. "size" is how much larger than in the clip's first frame the figure has
become (the camera of a video model drifts; sheet prints a hint). "erase" lists polygons of the frame to leave out, or names
a picture of the frame's size, white where the frame is left out (pixel_motion.py writes one for arcs and dust).
"shift" [x, y] moves a drawing by cells after it was read: poses.json lists the feet of every drawing, and feet that stay
must stay. "repairs" are edits of pixel_edit.py, done to a drawing after it was read (look at it with pixel_edit.py show).

Every verb writes a new --output-dir and prints one ASCII JSON line; errors print "error: ..." and exit 1.
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
from pathlib import Path
from typing import Any, Sequence

import numpy as np
from PIL import Image, ImageDraw

_HERE = str(Path(__file__).resolve().parent)
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)
import forge_av  # noqa: E402  (this skill's vendored copies)
import forge_core  # noqa: E402
import forge_pixelgrid as pg  # noqa: E402
import pixel_edit  # noqa: E402

ASK_SCHEMA = "generate2dsprite.key_poses_ask.v1"
SET_SCHEMA = "generate2dsprite.key_poses.v1"
DESIGN_SCHEMA = "generate2dsprite.key_poses_design.v1"
TOOL = {"name": "key_poses", "version": forge_core.FORGE_PACKAGE_VERSION}
KEYS = {"green": (0, 255, 0), "magenta": (255, 0, 255), "blue": (0, 0, 255)}
PIXELS = 1_560_000              # what an image model paints well in one picture
SMALLEST_CELL = 2.0             # px a cell in the painting; below it the drawing is only a blur
LARGEST_CELL = 8.0
ROOM = 9                        # empty cells round a pose
FOLLOWS = .72                   # overlap of a painting with the pose it was asked for, below it is another pose
PADDING = 60                    # px of ground laid round a painting: dark lines at its border are not figure
NOT_PROVEN = [
    "That the drawings are one character: look at overview.png, first the faces, then the hands and feet.",
    "That the movement reads: play the drawings in order at the game's size and speed.",
    "That a count is right (tails, legs, fingers): count them.",
]


# ------------------------------------------------------------------ figure and ground
def lead(picture: np.ndarray, key: Sequence[int]) -> np.ndarray:
    """How much the key's channels lead the others, per pixel."""
    high = [c for c in range(3) if key[c]]
    low = [c for c in range(3) if not key[c]]
    pixels = picture[..., :3].astype(int)
    return pixels[..., high].min(-1) - pixels[..., low].max(-1)


def call(script: str) -> str:
    """How a script of the skills is called from any folder: what a tool prints under `next` can then be run as it stands."""
    here = Path(__file__).resolve().parent
    path = here / script if (here / script).is_file() else here.parents[1] / "generate2dmedia" / "scripts" / script
    return f'python "{path.as_posix()}"'


def place(path: Path | str) -> str:
    """A path in such a command, between quotes when a shell would stop inside it."""
    text = path.as_posix() if isinstance(path, Path) else path
    return text if text.startswith("<") or re.fullmatch(r"[\w./:~+=-]+", text) else f'"{text}"'


def ground_key(picture: np.ndarray) -> str:
    """The flat colour a picture stands on, named; raises when there is none."""
    border = np.concatenate([picture[:6].reshape(-1, 3), picture[-6:].reshape(-1, 3),
                             picture[:, :6].reshape(-1, 3), picture[:, -6:].reshape(-1, 3)])
    share = {name: float((lead(border[None], key) > 60).mean()) for name, key in KEYS.items()}
    name = max(share, key=share.get)
    if share[name] < .7:
        raise ValueError("no flat green, magenta or blue ground round the figure")
    return name


def without_spill(picture: np.ndarray, key: Sequence[int]) -> np.ndarray:
    """No light of the ground on the figure: the key's channels lead by nothing."""
    out = picture.astype(int).copy()
    high = [c for c in range(3) if key[c]]
    low = [c for c in range(3) if not key[c]]
    limit = out[..., low].max(-1) + 3
    for channel in high:
        out[..., channel] = np.minimum(out[..., channel], limit) if len(high) == 1 else \
            np.where(lead(picture, key) > 24, np.minimum(out[..., channel], limit), out[..., channel])
    return out.clip(0, 255).astype(np.uint8)


def figure_mask(picture: np.ndarray, key: Sequence[int], smallest: float = .01) -> np.ndarray:
    """The figure on a key ground: what is not key, without crumbs."""
    from scipy import ndimage
    mask = ndimage.binary_opening(lead(picture, key) < 30, iterations=1)
    label, count = ndimage.label(ndimage.binary_dilation(mask, iterations=2))
    if not count:
        raise ValueError("there is no figure in the picture")
    size = np.bincount(label[mask], minlength=count + 1)
    size[0] = 0
    return mask & (size >= smallest * size.max())[label]


def box_of(mask: np.ndarray) -> tuple[int, int, int, int]:
    rows, columns = np.nonzero(mask.any(1))[0], np.nonzero(mask.any(0))[0]
    return int(columns[0]), int(rows[0]), int(columns[-1]) + 1, int(rows[-1]) + 1


def foot_middle(mask: np.ndarray) -> float:
    """The middle of what stands on the ground: the lowest twelfth of the figure."""
    left, top, _, bottom = box_of(mask)
    low = mask[bottom - max(2, (bottom - top) // 12):bottom].any(0)
    columns = np.nonzero(low)[0]
    return float((columns[0] + columns[-1] + 1) / 2) if len(columns) else float(left)


def load_figure(path: Path) -> tuple[np.ndarray, np.ndarray, str | None]:
    """An approved design: its colours, its mask and the ground it was painted on (None = it has its own alpha)."""
    with Image.open(path) as opened:
        rgba = np.array(opened.convert("RGBA"))
    solid = rgba[..., 3] > 127
    if not solid.all():
        return rgba[..., :3], solid, None
    name = ground_key(rgba[..., :3])
    return without_spill(rgba[..., :3], KEYS[name]), figure_mask(rgba[..., :3], KEYS[name]), name


def far_key(colours: np.ndarray) -> str:
    values = pg.to_oklab(colours.reshape(-1, 3))
    return max(KEYS, key=lambda name: float(np.sqrt(((values - pg.to_oklab(np.array([KEYS[name]]))) ** 2).sum(-1)).min()))


# ------------------------------------------------------------------ clips
def clip_frames(clip: Path, wanted: Sequence[int] | None = None) -> dict[int, np.ndarray]:
    """Frames of a clip by number (all of them without `wanted`)."""
    if not clip.is_file():
        raise ValueError(f"no clip at {clip}")
    need = None if wanted is None else set(wanted)
    found = {}
    for number, frame in enumerate(forge_av.iter_rgba(clip, alpha="off")):
        if need is None or number in need:
            found[number] = np.array(frame[..., :3])
        if need is not None and len(found) == len(need):
            break
    missing = sorted((need or set()) - set(found))
    if missing:
        raise ValueError(f"{clip.name} has no frame {missing[0]}")
    return found


def cmd_sheet(o: argparse.Namespace) -> dict:
    frames = clip_frames(o.clip)
    key = KEYS[ground_key(frames[0])]
    masks = {n: figure_mask(f, key) for n, f in frames.items() if n % o.every == 0 or n == 0}
    first = float(masks[0].sum())
    boxes = [box_of(m) for m in masks.values()]
    left, top = min(b[0] for b in boxes), min(b[1] for b in boxes)
    right, bottom = max(b[2] for b in boxes), max(b[3] for b in boxes)
    wide, high = right - left, bottom - top
    zoom = min(1.0, 2000 / (o.columns * wide))
    w, h = round(wide * zoom), round(high * zoom)
    sheet = Image.new("RGB", (o.columns * w, -(-len(masks) // o.columns) * (h + 14)), (58, 62, 72))
    draw = ImageDraw.Draw(sheet)
    listed = []
    for index, (number, mask) in enumerate(masks.items()):
        size = round(math.sqrt(mask.sum() / first), 2)
        x, y = index % o.columns * w, index // o.columns * (h + 14)
        picture = Image.fromarray(without_spill(frames[number], key)[top:bottom, left:right]).resize((w, h), Image.Resampling.LANCZOS)
        shape = Image.fromarray(np.uint8(mask[top:bottom, left:right] * 255)).resize((w, h))
        sheet.paste(picture, (x, y + 13), shape)
        draw.text((x + 3, y + 1), f"{number}   size {size}", fill=(240, 220, 130))
        listed.append({"frame": number, "size": size})
    with forge_core.staged_output(o.output_dir, prefix=".key-poses-") as folder:
        sheet.save(folder / "sheet.png")
        forge_core.write_json(folder / "sheet.json", {"tool": TOOL, "clip": forge_core.file_ref(o.clip, o.output_dir.parent),
                                                      "frames": len(frames), "shown": listed})
    return {"status": "ok", "outputDir": o.output_dir.as_posix(), "frames": len(frames), "shown": len(listed),
            "sizes": [min(s["size"] for s in listed), max(s["size"] for s in listed)]}


# ------------------------------------------------------------------ ask
def read_plan(path: Path) -> dict:
    plan = forge_core.read_json(path, strict=True)
    if not isinstance(plan, dict) or not isinstance(plan.get("poses"), dict) or not plan["poses"]:
        raise ValueError(f"{path.name}: needs \"design\", \"rows\", \"who\", \"clips\" and \"poses\"")
    for field in ("design", "who"):
        if not isinstance(plan.get(field), str) or not plan[field].strip():
            raise ValueError(f"{path.name}: needs \"{field}\"")
    if not isinstance(plan.get("rows"), int) or not 24 <= plan["rows"] <= 480:
        raise ValueError(f"{path.name}: \"rows\" is the design's height in cells, 24 to 480")
    for name, pose in plan["poses"].items():
        if not name.isidentifier() or not name.isascii():
            raise ValueError(f"pose {name!r}: use a plain word as its name")
        if pose.get("clip") not in plan.get("clips", {}) or not isinstance(pose.get("frame"), int) or not str(pose.get("say", "")).strip():
            raise ValueError(f"pose {name}: needs \"clip\" (one of clips), \"frame\" (a number) and \"say\" (the pose in words)")
    return plan


def words(plan: dict, pose: dict, picture: Sequence[int], cells: Sequence[float], key: str) -> str:
    say, who = pose["say"].strip().rstrip("."), pose.get("who", plan["who"]).strip().rstrip(".")
    keep, light = plan.get("keep", "").strip(), plan.get("light", "").strip()
    return "\n\n".join(part for part in [
        f"Create exactly ONE image of {picture[0]} x {picture[1]} pixels.",
        "Two images are attached.",
        "The FIRST image is a still of a figure in motion, enlarged, soft and blurred. It fixes the pose: the size of the "
        "body, its place in the picture, the side it faces, where the head and every limb are. Where it is blurred or torn "
        "by the movement, draw the part whole and clean.",
        f"The SECOND image is the finished battle sprite of this very figure in another pose, by the same artist, already "
        f"accepted: {who}. The new picture is the same figure by the same hand, with the same amount of detail, the same "
        "shapes, materials, markings and colours.",
        "Paint the pose of the FIRST image as the finished sprite, exactly as large, in exactly the same place.",
        f"Pose: {say}. {keep}".strip(),
        f"Pixel art in exactly the manner of the SECOND image: the same kind of outline or none, the same number of tones to a "
        f"material, clusters of the same size, light from the same side. Square pixels on one regular grid, about {round(cells[0])} "
        f"by {round(cells[1])} pixels for the whole picture. No blur, no motion blur, no grain, no soft glow, no half-transparent "
        "pixels, no loose single pixels. " + light,
        f"The background is one flat colour, pure {key} {KEYS[key]}, everywhere, also between the limbs. No {key} on the "
        "figure. No ground, no shadow, no smoke, no sparks away from the body, no white arc of a blow, no text, nothing else. "
        "Nothing is cut off "
        "by the edge of the picture."] if part) + "\n"


def cut_pose(frame: np.ndarray, key: Sequence[int], pose: dict, base: Path) -> Image.Image:
    """The figure of one frame on a clear ground, turned and with the erased places gone."""
    mask = figure_mask(frame, key)
    erase = pose.get("erase", [])
    if isinstance(erase, str):                                                           # a picture of the frame's size, white = out
        with Image.open(base / erase) as opened:
            gone = np.array(opened.convert("L"))
        if gone.shape != mask.shape:
            raise ValueError(f"{erase} is {gone.shape[1]}x{gone.shape[0]}, the clip's frames are {mask.shape[1]}x{mask.shape[0]}")
        mask &= gone < 128
        erase = []
    for polygon in erase:
        gone = Image.new("L", (frame.shape[1], frame.shape[0]))
        ImageDraw.Draw(gone).polygon([tuple(point) for point in polygon], fill=1)
        mask &= np.array(gone) == 0
    rgba = np.dstack([without_spill(frame, key), np.uint8(mask * 255)])
    picture = Image.fromarray(rgba, "RGBA")
    if pose.get("turn"):
        picture = picture.rotate(float(pose["turn"]), Image.Resampling.BICUBIC, expand=True)
    return picture


def cmd_ask(o: argparse.Namespace) -> dict:
    plan = read_plan(o.plan)
    base = o.plan.parent
    names = o.pose or list(plan["poses"])
    unknown = set(names) - set(plan["poses"])
    if unknown:
        raise ValueError(f"no pose {sorted(unknown)[0]} in the plan")
    designs = {}
    for name in names:
        source = plan["poses"][name].get("design", plan["design"])
        if source not in designs:
            colours, mask, own = load_figure(base / source)
            box = box_of(mask)
            designs[source] = {"colours": colours, "mask": mask, "key": own, "height": box[3] - box[1]}
    main = load_figure(base / plan["design"]) if plan["design"] not in designs else None
    first = designs.get(plan["design"]) or {"colours": main[0], "mask": main[1], "key": main[2]}
    key = o.key or first["key"] or far_key(np.unique(first["colours"][first["mask"]], axis=0))
    frames, starts = {}, {}
    for clip in {plan["poses"][n]["clip"] for n in names}:
        got = clip_frames(base / plan["clips"][clip], [0] + [plan["poses"][n]["frame"] for n in names if plan["poses"][n]["clip"] == clip])
        ground = KEYS[ground_key(got[0])]
        mask = figure_mask(got[0], ground)
        frames[clip], starts[clip] = got, {"key": ground, "box": box_of(mask), "foot": foot_middle(mask)}
    asked = {}
    with forge_core.staged_output(o.output_dir, prefix=".key-poses-") as folder:
        for name in names:
            pose, start = plan["poses"][name], starts[plan["poses"][name]["clip"]]
            design = designs[pose.get("design", plan["design"])]
            left, top, right, bottom = start["box"]
            scale = plan["rows"] / ((bottom - top) * float(pose.get("size", 1)))        # cells for one px of the clip
            picture = cut_pose(frames[pose["clip"]][pose["frame"]], start["key"], pose, base)
            box = picture.getchannel("A").point(lambda v: 255 * (v > 127)).getbbox()
            if box is None:
                raise ValueError(f"{name}: nothing is left of the figure")
            grown = ((picture.width - frames[pose["clip"]][0].shape[1]) / 2, (picture.height - frames[pose["clip"]][0].shape[0]) / 2)
            picture = picture.crop(box)
            wide, high = picture.width * scale, picture.height * scale
            columns, rows = wide + 2 * ROOM, high + 2 * ROOM + float(pose.get("above", 0))
            finest = design["height"] / plan["rows"] if design["key"] else LARGEST_CELL   # as large as in the design
            cell = min(LARGEST_CELL, max(finest, SMALLEST_CELL), math.sqrt(PIXELS / (columns * rows)))
            if cell < SMALLEST_CELL:
                raise ValueError(f"{name}: {round(columns)}x{round(rows)} cells are too many for one painting; fewer rows")
            size = [max(1, round(v * cell / 16)) * 16 for v in (columns, rows)]
            cell = min(size[0] / columns, size[1] / rows)
            columns, rows = size[0] / cell, size[1] / cell
            x, y = (columns - wide) / 2, rows - ROOM - high
            page = Image.new("RGB", size, KEYS[key])
            large = picture.resize((round(wide * cell), round(high * cell)), Image.Resampling.LANCZOS)
            page.paste(large, (round(x * cell), round(y * cell)), large.getchannel("A").point(lambda v: 255 * (v > 127)))
            (folder / name).mkdir()
            page.save(folder / name / "pose.png")
            ground = np.empty((*design["mask"].shape, 3), np.uint8)
            ground[...] = KEYS[key]
            ground[design["mask"]] = design["colours"][design["mask"]]
            shown = Image.fromarray(ground)
            if not design["key"] and shown.height < 700:                                 # a sprite is shown enlarged
                times = max(1, 1000 // max(shown.size))
                shown = shown.resize((shown.width * times, shown.height * times), Image.Resampling.NEAREST)
            shown.save(folder / name / "design.png")
            (folder / name / "prompt.txt").write_text(words(plan, pose, size, (columns, rows), key), encoding="utf-8", newline="\n")
            asked[name] = {"picture": size, "cell": round(cell, 4), "cells": [round(columns, 2), round(rows, 2)],
                           "left": round((box[0] - grown[0] - start["foot"]) * scale - x, 2),
                           "low": round((bottom - (box[3] - grown[1])) * scale - ROOM, 2),
                           "still": round((left - start["foot"]) * plan["rows"] / (bottom - top), 2)}
        palette = plan.get("palette") or [plan["design"]]
        forge_core.write_json(folder / "ask.json", {
            "schema": ASK_SCHEMA, "tool": TOOL, "rows": plan["rows"], "key": key, "poses": asked,
            "palette": [forge_core.file_ref(base / p, o.output_dir.parent) for p in palette],
            "next": "for every pose: route_media.py image --prompt-file NAME/prompt.txt --reference NAME/pose.png --reference "
                    "NAME/design.png --size WxH (the pose's picture) --out-dir NEW; then key_poses.py read --plan PLAN --ask "
                    "<this folder> --image NAME=NEW/generated.png"})
    return {"status": "ok", "outputDir": o.output_dir.as_posix(), "key": key,
            "poses": {name: "{}x{}".format(*pose["picture"]) for name, pose in asked.items()}}


# ------------------------------------------------------------------ read
def nearest(values: np.ndarray, palette: np.ndarray) -> np.ndarray:
    from scipy.spatial import cKDTree
    return cKDTree(pg.to_oklab(palette)).query(pg.to_oklab(values.reshape(-1, 3)))[1].reshape(values.shape[:-1])


def measured_palette(pixels: np.ndarray, count: int, seed: int = 3) -> np.ndarray:
    """`count` colours of a painting: k-means in OKLab in which strong and very light colours weigh more, so that an eye
    or a highlight keeps its own colour."""
    random = np.random.default_rng(seed)
    pixels = pixels[random.choice(len(pixels), min(120_000, len(pixels)), replace=False)].astype(float)
    lab = pg.to_oklab(pixels).astype(float)
    weight = 1 + 2. * (np.hypot(lab[:, 1], lab[:, 2]) > .09) + 2. * (lab[:, 0] > .85)
    centres = lab[random.choice(len(lab), 1, p=weight / weight.sum())]
    gap = ((lab - centres[0]) ** 2).sum(-1)
    for _ in range(count - 1):
        centres = np.vstack([centres, lab[random.choice(len(lab), p=gap * weight / (gap * weight).sum())]])
        gap = np.minimum(gap, ((lab - centres[-1]) ** 2).sum(-1))
    from scipy.spatial import cKDTree
    for _ in range(20):
        near = cKDTree(centres).query(lab)[1]
        total = np.bincount(near, weight, count)
        centres = np.stack([np.bincount(near, weight * lab[:, c], count) / np.maximum(total, 1e-9) for c in range(3)], -1)
        centres[total < 1e-6] = lab[random.choice(len(lab), int((total < 1e-6).sum()))]
    near = cKDTree(centres).query(lab)[1]
    total = np.maximum(np.bincount(near, minlength=count), 1)
    colours = np.stack([np.bincount(near, pixels[:, c], count) / total for c in range(3)], -1).round().astype(int)
    return np.unique(colours[np.bincount(near, minlength=count) > 0], axis=0)


def set_palette(paths: Sequence[Path], count: int) -> np.ndarray:
    """The colours of all drawings: those of finished sprites as they are; of a painting `count` measured ones."""
    found = []
    for path in paths:
        colours, mask, own = load_figure(path)
        unique = np.unique(colours[mask], axis=0)
        found.append(unique.astype(int) if own is None and len(unique) <= 128 else measured_palette(colours[mask], count))
    return np.unique(np.concatenate(found), axis=0)


def lies_over(pose: np.ndarray, painting: Image.Image, key: Sequence[int]) -> tuple[float, float, tuple[float, float]]:
    """Where a painting lies over the pose it was asked for. A painter returns a picture of about the size asked for, often
    of another shape. Returns the overlap of the two figures (0..1), px of the painting for one px of the pose, and the
    pose's upper left corner in the painting (px)."""
    high, wide = pose.shape[:2]
    clear = Image.fromarray(np.uint8(lead(pose, key) > 40) * 255)
    ground = Image.fromarray(np.uint8(lead(np.array(painting), key) > 40) * 255)

    def look(width: int, zooms) -> tuple[float, float, tuple[float, float]]:
        small = width / wide
        target = np.array(clear.resize((width, round(high * small)), Image.Resampling.BOX)) < 128
        best = (0., 1., (0., 0.))
        for zoom in zooms:
            size = max(8, round(painting.width * small / zoom)), max(8, round(painting.height * small / zoom))
            mask = np.array(ground.resize(size, Image.Resampling.BOX)) < 128
            mask[:2] = mask[-2:] = mask[:, :2] = mask[:, -2:] = False                    # dark lines at the border
            shape = target.shape[0] + mask.shape[0], target.shape[1] + mask.shape[1]     # every shift at once
            both = np.fft.irfft2(np.fft.rfft2(mask, shape) * np.conj(np.fft.rfft2(target, shape)), shape)
            share = both / (target.sum() + mask.sum() - both)
            row, column = np.unravel_index(int(share.argmax()), shape)
            if share[row, column] > best[0]:
                dy, dx = (v if v < m.shape[k] else v - shape[k] for k, (v, m) in enumerate(((row, mask), (column, mask))))
                best = float(share[row, column]), float(zoom), (dx * zoom / small, dy * zoom / small)
        return best

    middle = math.sqrt(painting.width * painting.height / (wide * high))
    near = look(240, middle * np.arange(.86, 1.1401, .02))
    return look(720, near[1] * np.arange(.984, 1.0161, .004))


def read_cells(picture: np.ndarray, key: Sequence[int], palette: np.ndarray, cell: float, start: Sequence[float],
               shape: Sequence[int], line: float) -> np.ndarray:
    """Every cell takes the colour most of its pixels carry; the darkest colours, the outline, win from a share of `line`
    on. -1 = empty."""
    count = len(palette)
    index = np.where(lead(picture, key) > 40, count, nearest(without_spill(picture, key), palette))
    row = np.floor((np.arange(picture.shape[0]) + .5 - start[1]) / cell).astype(int)
    column = np.floor((np.arange(picture.shape[1]) + .5 - start[0]) / cell).astype(int)
    ys, xs = np.nonzero((row >= 0) & (row < shape[0]))[0], np.nonzero((column >= 0) & (column < shape[1]))[0]
    slot = (row[ys][:, None] * shape[1] + column[xs][None]) * (count + 1) + index[ys[0]:ys[-1] + 1, xs[0]:xs[-1] + 1]
    votes = np.bincount(slot.ravel(), minlength=shape[0] * shape[1] * (count + 1)).reshape(*shape, count + 1)
    votes = votes / np.maximum(votes.sum(-1, keepdims=True), 1)
    chosen = votes[..., :count].argmax(-1)
    ink = np.nonzero(palette.sum(-1) < 190)[0]
    if len(ink):
        chosen = np.where(votes[..., ink].sum(-1) >= line, ink[votes[..., ink].argmax(-1)], chosen)
    empty = (votes[..., count] > .5) | (votes.sum(-1) == 0)
    return np.where(empty, -1, chosen)


def tidy(cells: np.ndarray, palette: np.ndarray, smallest: int = 7) -> np.ndarray:
    """A cell alone in its colour joins the neighbour nearest to it (unless it stands out clearly, as an eye does); loose
    bits smaller than `smallest` go."""
    from scipy import ndimage
    lab = pg.to_oklab(palette)
    wide = np.pad(cells, 1, constant_values=-1)
    rows, columns = cells.shape
    around = np.stack([wide[1 + dy:1 + dy + rows, 1 + dx:1 + dx + columns] for dy in (-1, 0, 1) for dx in (-1, 0, 1) if dy or dx], -1)
    alone = (cells >= 0) & ~(around == cells[..., None]).any(-1) & ((around >= 0).sum(-1) >= 3)
    out = cells.copy()
    ys, xs = np.nonzero(alone)
    if len(ys):
        near = around[ys, xs]
        gap = ((lab[np.maximum(near, 0)] - lab[cells[ys, xs]][:, None]) ** 2).sum(-1)
        gap[near < 0] = 9
        best = gap.argmin(1)
        joins = gap[np.arange(len(best)), best] <= .02
        out[ys[joins], xs[joins]] = near[np.arange(len(best)), best][joins]
    label, count = ndimage.label(out >= 0, structure=np.ones((3, 3)))
    size = np.bincount(label.ravel(), minlength=count + 1)
    out[(size < smallest)[label]] = -1
    return out


def feet_of(mask: np.ndarray) -> list[list[int]]:
    """Columns of what stands on the ground: the lowest sixteenth of the drawing, one pair [first, last] a foot."""
    columns = np.nonzero(mask[-max(3, mask.shape[0] // 16):].any(0))[0]
    parts = np.split(columns, np.nonzero(np.diff(columns) > 3)[0] + 1)
    return [[int(part[0]), int(part[-1])] for part in parts if len(part) > max(2, mask.shape[1] // 50)]


def drawing_of(job: tuple) -> tuple[str, np.ndarray, dict]:
    """One painting -> its true cells (RGBA, trimmed) and where they stand."""
    name, record, pose_file, image_file, palette, key_name, line = job
    key = KEYS[key_name]
    with Image.open(pose_file) as opened:
        pose = np.array(opened.convert("RGB"))
    with Image.open(image_file) as opened:
        painting = opened.convert("RGB")
    painted = ground_key(np.array(painting))
    if painted != key_name:
        raise ValueError(f"{name}: the painting stands on {painted}, not on {key_name}; paint it again")
    overlap, zoom, corner = lies_over(pose, painting, key)
    cell = record["cell"] * zoom
    start = corner[0] + PADDING, corner[1] + PADDING
    page = np.empty((painting.height + 2 * PADDING, painting.width + 2 * PADDING, 3), np.uint8)
    page[...] = key
    page[PADDING:-PADDING, PADDING:-PADDING] = np.array(painting)
    shape = (round(record["cells"][1]), round(record["cells"][0]))
    cells = tidy(read_cells(page, key, palette, cell, start, shape, line), palette)
    if not (cells >= 0).any():
        raise ValueError(f"{name}: no figure was found in the painting")
    left, top, right, bottom = box_of(cells >= 0)
    rgba = np.zeros((bottom - top, right - left, 4), np.uint8)
    part = cells[top:bottom, left:right]
    rgba[part >= 0, :3], rgba[part >= 0, 3] = palette[part[part >= 0]], 255
    return name, rgba, {"file": f"{name}.png", "size": [right - left, bottom - top], "x": round(record["left"] + left, 2),
                        "y": round(record["low"] + shape[0] - bottom, 2), "feet": feet_of(part >= 0), "follows": round(overlap, 3), "cellPx": round(cell, 2), "touches": bool(left == 0 or top == 0 or right == shape[1])}


def overview(drawings: dict[str, np.ndarray], places: dict[str, dict]) -> Image.Image:
    """All drawings at one scale, each on the same ground line."""
    up = max(1, math.ceil(max(d.shape[0] + max(0, places[n]["y"]) for n, d in drawings.items())))
    down = math.ceil(max([0] + [-places[n]["y"] for n in drawings]))
    rows, line, wide = [[]], 0, 1900 // (2 if up < 260 else 1)
    for name, drawing in drawings.items():
        if line + drawing.shape[1] + 12 > wide and rows[-1]:
            rows.append([])
            line = 0
        rows[-1].append((name, line))
        line += drawing.shape[1] + 12
    page = Image.new("RGB", (wide, len(rows) * (up + down + 18)), (62, 68, 80))
    draw = ImageDraw.Draw(page)
    for index, row in enumerate(rows):
        ground = index * (up + down + 18) + 14 + up
        draw.line([(0, ground), (wide, ground)], fill=(96, 104, 118))
        for name, x in row:
            picture = Image.fromarray(drawings[name], "RGBA")
            page.paste(picture, (x + 6, round(ground - places[name]["y"] - picture.height)), picture)
            draw.text((x + 6, ground - up - 13), f"{name} {places[name].get('follows', '')}", fill=(240, 220, 130))
    zoom = 2 if up < 260 else 1
    return page.resize((page.width * zoom, page.height * zoom), Image.Resampling.NEAREST)


def cmd_read(o: argparse.Namespace) -> dict:
    ask = forge_core.read_json(o.ask / "ask.json", strict=True)
    if ask.get("schema") != ASK_SCHEMA:
        raise ValueError(f"{o.ask} is not a folder of key_poses.py ask")
    images = dict(item.split("=", 1) for item in o.image)
    unknown = set(images) - set(ask["poses"])
    if unknown or not images:
        raise ValueError(f"--image NAME=FILE names one of: {', '.join(ask['poses'])}")
    plan = read_plan(o.plan)
    palette = set_palette([o.plan.parent / p for p in plan.get("palette") or [plan["design"]]], o.colors)
    jobs = [(name, ask["poses"][name], str(o.ask / name / "pose.png"), file, palette, ask["key"], o.line)
            for name, file in images.items()]
    with forge_core.worker_pool(min(8, len(jobs))) as pool:
        done = list(pool.map(drawing_of, jobs))
    drawings, places = {name: d for name, d, _ in done}, {name: p for name, _, p in done}
    for name, file in dict(item.split("=", 1) for item in o.sprite).items():
        colours, mask, _ = load_figure(Path(file))
        left, top, right, bottom = box_of(mask)
        drawings[name] = np.dstack([colours, np.uint8(mask * 255)])[top:bottom, left:right]
        drawings[name][drawings[name][..., 3] == 0] = 0
        places[name] = {"file": f"{name}.png", "size": [right - left, bottom - top], "x": round(left - foot_middle(mask), 2),
                        "y": 0.0, "feet": feet_of(mask[top:bottom, left:right])}
    for name, place in places.items():
        dx, dy = plan["poses"].get(name, {}).get("shift", (0, 0))
        place["x"], place["y"] = round(place["x"] + dx, 2), round(place["y"] + dy, 2)
        place["feet"] = [[round(place["x"] + column) for column in foot] for foot in place["feet"]]       # from the anchor
    warnings = []
    for name, edits in (plan.get("repairs") or {}).items():
        if name not in drawings:
            continue
        try:
            drawings[name], facts = pixel_edit.edited(drawings[name], edits)
        except ValueError as error:
            raise ValueError(f"repairs of {name}: {error}") from None
        places[name]["repaired"] = facts["changed"]
    for name, place in places.items():
        if place.get("follows", 1) < FOLLOWS:
            warnings.append(f"{name}: the painting covers only {place['follows']:.0%} of its pose; look whether it is the pose you asked for")
        if place.pop("touches", False):
            warnings.append(f"{name}: the drawing reaches the edge of its picture and may be cut; give it more room (\"above\")")
        if "still" in ask["poses"].get(name, {}):
            place["fromStill"] = [round(place["x"] - ask["poses"][name]["still"], 2), round(ask["rows"] - place["y"] - place["size"][1], 2)]
    with forge_core.staged_output(o.output_dir, prefix=".key-poses-") as folder:
        for name, drawing in drawings.items():
            Image.fromarray(drawing, "RGBA").save(folder / f"{name}.png")
        overview(drawings, places).save(folder / "overview.png")
        forge_core.write_json(folder / "poses.json", {
            "schema": SET_SCHEMA, "tool": TOOL, "rows": ask["rows"], "colors": len(palette), "poses": places,
            "place": "x = cells from the middle of the design's feet to the drawing's left edge, y = cells from the ground up to its "
                     "lowest row, fromStill = the drawing's upper left corner beside the design's (right, down)",
            "qa": {"status": "warn" if warnings else "pass", "warnings": warnings, "notProven": NOT_PROVEN}})
    return {"status": "warn" if warnings else "ok", "outputDir": o.output_dir.as_posix(), "colors": len(palette),
            "poses": {name: [*place["size"], place.get("follows")] for name, place in places.items()}, "warnings": warnings}


# ------------------------------------------------------------------ design
def cmd_design(o: argparse.Namespace) -> dict:
    if not 24 <= o.rows <= 480:
        raise ValueError("--rows is the height of the figure in cells, 24 to 480")
    with Image.open(o.painting) as opened:
        picture = np.array(opened.convert("RGB"))
    name = ground_key(picture)
    key = KEYS[name]
    mask = figure_mask(picture, key, 0 if o.loose else .01)
    left, top, right, bottom = box_of(mask)
    cell = (bottom - top) / o.rows
    if cell < SMALLEST_CELL:
        raise ValueError(f"the figure is {bottom - top} px high in the painting: {int((bottom - top) / SMALLEST_CELL)} rows are the most it can give; "
                         "fewer rows, or a larger painting")
    clean = without_spill(picture, key)
    palette = measured_palette(clean[mask], o.colors)
    page = picture.copy()
    page[~mask] = key
    shape = o.rows, math.ceil((right - left) / cell)
    cells = tidy(read_cells(page, key, palette, cell, (left, top), shape, o.line), palette, 1 if o.loose else 7)
    if not (cells >= 0).any():
        raise ValueError("no figure was found in the painting")
    x0, y0, x1, y1 = box_of(cells >= 0)
    cells = cells[y0:y1, x0:x1]
    sprite = np.zeros((*cells.shape, 4), np.uint8)
    sprite[cells >= 0, :3], sprite[cells >= 0, 3] = palette[cells[cells >= 0]], 255
    used = len(np.unique(cells[cells >= 0]))
    warnings = [f"a cell is only {cell:.1f} px of the painting: small shapes blur below 3 px; look at eyes and hands, or paint it larger"] if cell < 3 else []
    zoom = max(1, min(6, 900 // sprite.shape[0]))
    small = Image.fromarray(sprite, "RGBA")
    look = Image.new("RGB", (2 * (sprite.shape[1] * zoom + 16), sprite.shape[0] * zoom + 16), (62, 68, 80))
    size = sprite.shape[1] * zoom, sprite.shape[0] * zoom
    solid = np.dstack([clean, np.uint8(mask * 255)])[top:bottom, left:right]
    before, after = Image.fromarray(solid, "RGBA").resize(size, Image.Resampling.LANCZOS), small.resize(size, Image.Resampling.NEAREST)
    look.paste(before, (8, 8), before)
    look.paste(after, (size[0] + 24, 8), after)
    with forge_core.staged_output(o.output_dir, prefix=".key-poses-") as folder:
        small.save(folder / "sprite.png")
        look.save(folder / "look.png")
        forge_core.write_json(folder / "design.json", {
            "schema": DESIGN_SCHEMA, "tool": TOOL, "painting": forge_core.file_ref(o.painting, o.output_dir.parent), "sprite": "sprite.png",
            "size": [sprite.shape[1], sprite.shape[0]], "cellPx": round(cell, 3), "colors": used, "key": name,
            "qa": {"status": "warn" if warnings else "pass", "warnings": warnings, "notProven": [
                "That the face, hands and small parts read at this size: look at look.png (left the painting, right the sprite) and at the "
                "sprite at the game's own size."]}})
    return {"status": "warn" if warnings else "ok", "outputDir": o.output_dir.as_posix(), "sprite": (o.output_dir / "sprite.png").as_posix(),
            "size": [sprite.shape[1], sprite.shape[0]], "cellPx": round(cell, 3), "colors": used, "warnings": warnings}


# ------------------------------------------------------------------ sway
def ease(value: np.ndarray) -> np.ndarray:
    value = np.clip(value, 0, 1)
    return value * value * (3 - 2 * value)


def part_area(shape: Sequence[int], polygon: Sequence[Sequence[float]]) -> np.ndarray:
    page = Image.new("L", (shape[1], shape[0]))
    ImageDraw.Draw(page).polygon([(float(x), float(y)) for x, y in polygon], fill=1)
    return np.array(page) > 0


def moved(rgba: np.ndarray, dx: np.ndarray, dy: np.ndarray) -> np.ndarray:
    """Every cell looks up the cell it came from; whole cells only, so no new colours."""
    rows, columns = rgba.shape[:2]
    y, x = np.mgrid[:rows, :columns]
    sx, sy = np.rint(x - dx).astype(int), np.rint(y - dy).astype(int)
    inside = (sx >= 0) & (sx < columns) & (sy >= 0) & (sy < rows)
    out = np.zeros_like(rgba)
    out[inside] = rgba[sy[inside], sx[inside]]
    return out


def behind_parts(rgba: np.ndarray, free: np.ndarray, taken: np.ndarray, reach: int = 40) -> np.ndarray:
    """What shows where a part in front of the body swings away: the nearest cells of the body, but only where the body
    goes on behind it (body on three of its four sides), so that a strip over open air leaves nothing."""
    from scipy import ndimage
    sides = np.zeros(free.shape, int)
    for axis, sign in ((0, 1), (0, -1), (1, 1), (1, -1)):
        seen, open_way = np.zeros(free.shape, bool), np.ones(free.shape, bool)
        for step in range(1, reach + 1):
            there = np.zeros((2, *free.shape), bool)
            cut = [slice(None), slice(None)]
            back = [slice(None), slice(None)]
            cut[axis], back[axis] = (slice(step, None), slice(None, -step)) if sign > 0 else (slice(None, -step), slice(step, None))
            if step < free.shape[axis]:
                there[0][tuple(back)], there[1][tuple(back)] = free[tuple(cut)], taken[tuple(cut)]
            seen |= open_way & there[0]
            open_way &= there[1]
        sides += seen
    page = np.zeros_like(rgba)
    fill = taken & (sides >= 3)
    near = ndimage.distance_transform_edt(~free, return_distances=False, return_indices=True)
    page[fill] = rgba[near[0][fill], near[1][fill]]
    return page


def laid_back(drawing: np.ndarray, offset: Sequence[int], shape: Sequence[int]) -> np.ndarray:
    """A drawing that a rule cropped to its figure, at its place on the page it came from (``offset`` = where that page's
    cell (0, 0) lies in the drawing)."""
    page = np.zeros(shape, np.uint8)
    rows, columns = np.nonzero(drawing[..., 3])
    y, x = rows - offset[1], columns - offset[0]
    there = (y >= 0) & (y < shape[0]) & (x >= 0) & (x < shape[1])
    page[y[there], x[there]] = drawing[rows[there], columns[there]]
    return page


def swayed(rgba: np.ndarray, parts: dict[str, dict], count: int) -> list[np.ndarray]:
    """`count` drawings of a held pose, a loop. Each part bends round its root: a wave runs outward along it and grows
    with the distance. A part lies behind the body (tail, hair) or, with "front", before it (a lantern, a ribbon). What is
    not a part stays, cell for cell; "breath" lets everything above a height rise and sink. Every drawing has the size of
    ``rgba``."""
    from scipy import ndimage
    rows, columns = rgba.shape[:2]
    solid = rgba[..., 3] > 0
    y, x = np.mgrid[:rows, :columns].astype(float)
    free, layers = solid.copy(), []
    line = pg.outline_colour(rgba)
    for name, part in parts.items():
        if name == "breath":
            continue
        for field in ("area", "root"):
            if field not in part:
                raise ValueError(f"part {name}: needs \"{field}\"")
        area = part_area(solid.shape, part["area"]) & free
        if not area.any():
            raise ValueError(f"part {name}: its area holds no cell that another part has not taken")
        free &= ~area
        root = part["root"]
        away = np.hypot(x - root[0], y - root[1])
        reach = float(part.get("over", max(8., away[area].max() - float(part.get("from", 0)))))
        grow = ease((away - float(part.get("from", 0))) / reach)
        angle = np.arctan2(y - root[1], x - root[0])
        layers.append({"area": area, "away": away, "grow": grow, "angle": angle, **{k: part[k] for k in part if k not in ("area", "root")}})
    drawings = []
    fronts = np.any([layer["area"] for layer in layers if layer.get("front")] or [np.zeros_like(solid)], 0)
    under_fronts = behind_parts(rgba, free, fronts) if fronts.any() else np.zeros_like(rgba)
    for step in range(count):
        turn = 2 * math.pi * step / count
        page, front = under_fronts.copy(), []
        for layer in layers:
            swing = float(layer.get("swing", 3)) * layer["grow"] * np.sin(
                turn - 2 * math.pi * (layer["away"] / float(layer.get("wave", 90)) + float(layer.get("phase", 0))))
            if "way" in layer:                                                           # a fixed direction, as cloth in the wind
                way = np.array(layer["way"], float) / np.hypot(*layer["way"])
                dx, dy = swing * way[0], swing * way[1]
            else:                                                                        # round the root, as a tail or a lantern
                dx, dy = -np.sin(layer["angle"]) * swing, np.cos(layer["angle"]) * swing
            if layer.get("lick"):                                                        # flames run outward, twice as fast
                lick = float(layer["lick"]) * ease((layer["grow"] - .55) / .45) * (
                    np.sin(2 * turn - layer["away"] * .15 + 5 * layer["angle"]) + .5 * np.sin(3 * turn + layer["away"] * .19 + 9 * layer["angle"]))
                dx, dy = dx + np.cos(layer["angle"]) * lick, dy + np.sin(layer["angle"]) * lick
            piece = np.where(layer["area"][..., None], rgba, 0)
            if not layer.get("front"):                                                   # it goes on a little under the body
                gap, near = ndimage.distance_transform_edt(~layer["area"], return_indices=True)
                under = free & (gap < 1.5 * abs(float(layer.get("swing", 3))) + 2)
                piece[under] = rgba[near[0][under], near[1][under]]
            piece = moved(piece, dx, dy)
            if layer.get("front"):
                front.append(piece)
            else:
                page[piece[..., 3] > 0] = piece[piece[..., 3] > 0]
        page[free] = rgba[free]
        for piece in front:
            page[piece[..., 3] > 0] = piece[piece[..., 3] > 0]
        breath = parts.get("breath")
        if breath:
            height = rows - 1 - y
            lift = float(breath.get("swing", 1.4)) * ease((height - float(breath.get("from", rows * .2))) / float(breath.get("over", rows * .4)))
            page = moved(page, np.zeros_like(lift), -lift * (math.sin(turn) * .5 + .5) + lift * .5)
        label, found = ndimage.label(page[..., 3] > 0, structure=np.ones((3, 3)))
        size = np.bincount(label.ravel(), minlength=found + 1)
        page[(size < 7)[label]] = 0
        if line is not None and layers:                                                  # a bent edge keeps its dark line
            stirred = ndimage.binary_dilation((page != rgba).any(-1), iterations=1)
            if _has_line(rgba, line):
                lined, how = pg.rule_outline(page, line, only=stirred)
                page = laid_back(lined, how["offset"], page.shape)
        drawings.append(page)
    return drawings


def _has_line(rgba: np.ndarray, line: Sequence[int]) -> bool:
    """Does the sprite have a dark outline all round (most of its edge cells are about as dark as its line colour)?"""
    edge = pg.edge_mask(rgba[..., 3] > 0)
    tone = pg.lightness(rgba[..., :3])[edge]
    return bool((tone < float(pg.lightness(np.array([line]))[0]) + 30).mean() > .8)


def cmd_sway(o: argparse.Namespace) -> dict:
    plan = forge_core.read_json(o.plan, strict=True)
    record = forge_core.read_json(o.poses / "poses.json", strict=True)
    todo = plan.get("sway")
    if not isinstance(todo, dict) or not todo:
        raise ValueError(f"{o.plan.name}: needs \"sway\"")
    places, made = {}, {}
    with forge_core.staged_output(o.output_dir, prefix=".key-poses-") as folder:
        for name in [name for name in record["poses"] if name not in todo]:
            places[name] = record["poses"][name]
            with Image.open(o.poses / places[name]["file"]) as opened:
                made[name] = np.array(opened.convert("RGBA"))
            Image.fromarray(made[name], "RGBA").save(folder / places[name]["file"])
        for name, parts in todo.items():
            if name not in record["poses"]:
                raise ValueError(f"no drawing {name} in {o.poses}")
            with Image.open(o.poses / record["poses"][name]["file"]) as opened:
                sprite = np.array(opened.convert("RGBA"))
            room = math.ceil(max([4.] + [abs(float(p.get("swing", 3))) + abs(float(p.get("lick", 0))) * 1.5 + 2 for p in parts.values()]))
            wide = np.pad(sprite, ((room, 0), (room, room), (0, 0)))
            shifted = {key: ({**part, "area": [[x + room, y + room] for x, y in part["area"]], "root": [part["root"][0] + room, part["root"][1] + room]}
                             if key != "breath" else part) for key, part in parts.items()}
            for step, drawing in enumerate(swayed(wide, shifted, o.frames)):
                left, top, right, bottom = box_of(drawing[..., 3] > 0)
                made[f"{name}_{step}"] = drawing[top:bottom, left:right]
                places[f"{name}_{step}"] = {"file": f"{name}_{step}.png", "size": [right - left, bottom - top],
                                            "x": round(record["poses"][name]["x"] - room + left, 2),
                                            "y": round(record["poses"][name]["y"] + drawing.shape[0] - bottom, 2)}
                Image.fromarray(made[f"{name}_{step}"], "RGBA").save(folder / f"{name}_{step}.png")
        overview(made, places).save(folder / "overview.png")
        forge_core.write_json(folder / "poses.json", {"schema": SET_SCHEMA, "tool": TOOL, "rows": record.get("rows", plan.get("rows")), "poses": places,
                                                      "loops": {name: o.frames for name in todo}, "place": record.get("place")})
    return {"status": "ok", "outputDir": o.output_dir.as_posix(), "loops": {name: o.frames for name in todo}}


def _cli(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    sub = commands.add_parser("design", help="the approved painting as a sprite of true cells")
    sub.add_argument("--painting", type=Path, required=True, help="the figure on flat green, magenta or blue")
    sub.add_argument("--rows", type=int, required=True, help="height of the figure in cells")
    sub.add_argument("--colors", type=int, default=64, help="colours measured on the painting (default 64)")
    sub.add_argument("--line", type=float, default=.52, help="share of a cell from which the dark line wins (default .52)")
    sub.add_argument("--loose", action="store_true", help="keep small things that float beside the figure (sheets, sparks)")
    sub.set_defaults(run=cmd_design)
    sub = commands.add_parser("sheet", help="number the frames of a clip")
    sub.add_argument("--clip", type=Path, required=True)
    sub.add_argument("--every", type=int, default=4, help="show every n-th frame (default 4)")
    sub.add_argument("--columns", type=int, default=6)
    sub.set_defaults(run=cmd_sheet)
    sub = commands.add_parser("ask", help="pose pictures and prompts for the painter")
    sub.add_argument("--plan", type=Path, required=True)
    sub.add_argument("--pose", action="append", metavar="NAME", help="only these poses")
    sub.add_argument("--key", choices=sorted(KEYS), help="ground of the paintings (default: the design's own)")
    sub.set_defaults(run=cmd_ask)
    sub = commands.add_parser("read", help="the paintings as one set of true cells")
    sub.add_argument("--plan", type=Path, required=True)
    sub.add_argument("--ask", type=Path, required=True, help="the folder ask wrote")
    sub.add_argument("--image", action="append", default=[], metavar="NAME=FILE")
    sub.add_argument("--sprite", action="append", default=[], metavar="NAME=FILE",
                     help="a finished sprite that joins the set as it is, standing on the middle of its feet")
    sub.add_argument("--colors", type=int, default=56, help="colours measured on a painted design (default 56)")
    sub.add_argument("--line", type=float, default=.52, help="share of a cell from which the dark line wins (default .52)")
    sub.set_defaults(run=cmd_read)
    sub = commands.add_parser("sway", help="living drawings of the poses that are held")
    sub.add_argument("--plan", type=Path, required=True)
    sub.add_argument("--poses", type=Path, required=True, help="the folder read wrote")
    sub.add_argument("--frames", type=int, default=8, help="drawings of a loop (default 8)")
    sub.set_defaults(run=cmd_sway)
    for sub in commands.choices.values():
        sub.add_argument("--output-dir", type=Path, required=True, help="a new folder")
    args = parser.parse_args(argv)
    forge_core.require_modules(["scipy"])
    result = args.run(args)
    for warning in result.get("warnings", []):
        print("warning: " + forge_core.ascii_text(warning), file=sys.stderr)
    print(json.dumps(result, ensure_ascii=True))
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    return forge_core.run_cli(_cli, argv)


if __name__ == "__main__":
    raise SystemExit(main())

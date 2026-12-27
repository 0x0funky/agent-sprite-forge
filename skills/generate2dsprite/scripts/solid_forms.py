#!/usr/bin/env python3
"""Hard things that turn, break and take light from any side: the form built from plain solids, its skin painted once.

A cart, a gate, a statue, a crate: seen from many sides a painter would draw a slightly different thing every time. Here
the agent builds the form from boxes, rods, balls, prisms and turned shapes, one dot a voxel. An image model then paints
its straight views on one sheet, and the painted dots go back onto the form. From then on every side is the same thing:
turned pictures with normals, slices for engines that stack them, pieces that fly apart.

  show   the bare form from eight sides and its straight views: look here before anything is painted
  ask    straight views of one or more forms on one sheet -> prompt.txt and plan.png for the painter
  read   the painting -> solid.npz of every form (colours of all faces, normals, pieces) and pictures to look at
  turn   a solid seen from N sides -> one PNG a side, sheets, a normal map, clips.json, look.webp
  slices a solid as horizontal slices from the ground up, for engines that stack them
  break  the pieces of a solid from a few sides each, with their places
  page   one HTML file: turn it by dragging, move the light, break it

Form (JSON; numbers are dots: x to the right, y away from us, z up; so front is seen from y = 0, back from the largest y,
right from the largest x, left from x = 0, top from above):
  {"name": "well", "size": [44, 44, 60], "look": "an old village well of mossy field stones with a small shingle roof",
   "parts": [
     {"name": "stones", "color": "#8d8f8a", "rod": [[22, 22, 0], [22, 22, 18]], "radius": 17, "hole": 11},
     {"name": "post", "color": "#7a5233", "box": [5, 20, 14, 9, 24, 48], "mirror": "x"},
     {"name": "roof", "color": "#a3483a", "prism": [[2, 44], [22, 60], [42, 44], [42, 41], [22, 57], [2, 41]], "along": "y", "from": 6, "to": 38},
     {"name": "bucket", "color": "#9a6b3f", "turned": [[0, 3], [8, 4.5]], "at": [22, 22, 24]},
     {"name": "bucket", "ball": [22, 22, 33], "radius": [4, 4, 2], "cut": true}],
   "views": ["front", "right", "top"], "glow": [], "shell": 0, "pieces": 16}

Shapes: "box" [x0, y0, z0, x1, y1, z1]; "rod" two ends, "radius" one number or one an end, "hole" its inner radius; "ball"
its middle, "radius" one number or three; "prism" a polygon pulled "along" an axis "from" - "to" (along y its points are
x, z; along x they are y, z; along z they are x, y); "turned" pairs of height and radius, standing "at" ("deep": .7 makes it less deep than wide); "mask" a .npy of
the form's size (z, y, x). The parts are built in their order: "cut" takes its shape away from everything before it, of
whatever name; what comes later stays whole. "behind" fills only what is still empty, "mark" only what is already there (an
eye, a stripe, a patch), "mirror" "x" or "y" adds the mirrored copy, "turn": {"about": "y", "by": 20, "at": [x, y, z]} tilts a
shape. Parts with one name are one part, with the colour of the first.
"views" are the sides the painter gets: a round thing needs front and top; a thing whose right and left side look alike front,
right, top; a view that is not painted is taken from the opposite side. "glow" names parts that shine by themselves, "shell"
makes a thing hollow with walls that thick, "pieces" is into about how many it breaks (they follow the parts).

Every verb writes a new --output-dir and prints one ASCII JSON line; errors print "error: ..." and exit 1.
"""
from __future__ import annotations

import argparse
import base64
import io
import html
import json
import math
import re
import sys
from pathlib import Path
from typing import Any, NamedTuple, Sequence

import numpy as np
from PIL import Image, ImageDraw

_HERE = str(Path(__file__).resolve().parent)
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)
import forge_core  # noqa: E402  (this skill's vendored copies)
import forge_pixelgrid as pg  # noqa: E402
import key_poses as kp  # noqa: E402
import pixel_edit  # noqa: E402

ASK_SCHEMA = "generate2dsprite.solid_ask.v1"
SOLID_SCHEMA = "generate2dsprite.solid.v1"
TURN_SCHEMA = "generate2dsprite.solid_turn.v1"
SLICES_SCHEMA = "generate2dsprite.solid_slices.v1"
PIECES_SCHEMA = "generate2dsprite.solid_pieces.v1"
CLIPS_SCHEMA = "generate2dsprite.animation_clips.v2"
TOOL = {"name": "solid_forms", "version": forge_core.FORGE_PACKAGE_VERSION}
SHEET = (1536, 1024)
CELLS = (8, 7, 6, 5, 4)
GROUND = 60                     # lead of the key's channels from which a painted dot is ground
LARGEST = 220                   # dots a side: more is slow and no longer pixel art
SHAPES = ("box", "rod", "ball", "prism", "turned", "mask")
VIEWS = ("front", "right", "back", "left", "top")
FACES = ("front", "back", "left", "right", "top", "bottom")
WAYS = np.array([(0, -1, 0), (0, 1, 0), (0, 0, -1), (0, 0, 1), (1, 0, 0), (-1, 0, 0)])     # (z, y, x) each face looks to
LAMP = np.array([-.45, -.55, .78])                                                          # x, y, z: from the upper left, in front
LEVELS = np.array([(.54, .52, .64), (.76, .75, .84), (1, 1, 1), (1.12, 1.1, 1.04)])         # deep shade, shade, plain, light
PAPER = (62, 68, 80)
NOT_PROVEN = ["That it looks like the thing: turn it (page, look.webp) and look at every side, at the seams between two painted views above all.",
              "That it fits beside the drawn figures of the game: compare outline, size of the dots and number of tones on one ground."]


# ------------------------------------------------------------------ the form
class Form:
    """A volume of parts: v[z, y, x] = number of the part, 0 = empty."""

    def __init__(self, path: Path, plan: dict | None = None):
        plan = forge_core.read_json(path, strict=True) if plan is None else plan
        if not isinstance(plan, dict):
            raise ValueError(f"{path.name}: not a form")
        self.path, self.plan = path, plan
        self.name = str(plan.get("name") or path.stem)
        if not all(c.isalnum() or c in "-_" for c in self.name):
            raise ValueError(f"{path.name}: \"name\" has letters, digits, - and _")
        size = plan.get("size")
        if not isinstance(size, list) or len(size) != 3 or not all(isinstance(v, int) and 2 <= v <= LARGEST for v in size):
            raise ValueError(f"{path.name}: \"size\" is [x, y, z] in dots, 2 to {LARGEST} each")
        wide, deep, high = size
        self.v = np.zeros((high, deep, wide), np.uint8)
        self.names, self.colours, self.twice = [""], [(0, 0, 0)], []
        z, y, x = np.mgrid[:high, :deep, :wide] + .5
        parts = plan.get("parts")
        if not isinstance(parts, list) or not parts:
            raise ValueError(f"{path.name}: needs \"parts\"")
        for number, part in enumerate(parts, 1):
            try:
                self._add(part, x, y, z)
            except (KeyError, TypeError, IndexError) as error:
                raise ValueError(f"{path.name}, part {number} ({part.get('name') if isinstance(part, dict) else part}): {type(error).__name__} {error}") from None
        if not self.v.any():
            raise ValueError(f"{path.name}: nothing is left of the form")
        self.views = plan.get("views") or ["front", "right", "back", "top"]
        if set(self.views) - set(VIEWS) or "front" not in self.views:
            raise ValueError(f"{path.name}: \"views\" are some of {', '.join(VIEWS)}, front among them")
        self.glow = plan.get("glow") or []
        if set(self.glow) - set(self.names):
            raise ValueError(f"{path.name}: \"glow\" names parts")

    def _add(self, part: dict, x: np.ndarray, y: np.ndarray, z: np.ndarray) -> None:
        shapes = [s for s in SHAPES if s in part]
        if len(shapes) != 1:
            raise ValueError(f"{self.path.name}: a part has one of {', '.join(SHAPES)}, not {sorted(part)}")
        name = str(part.get("name") or shapes[0])
        if name not in self.names:
            if not part.get("cut"):
                self.names.append(name)
                self.colours.append(pixel_edit.colour_of(part["color"]))
        elif part.get("color") and not part.get("cut") and name not in self.twice and tuple(pixel_edit.colour_of(part["color"])) != tuple(self.colours[self.names.index(name)]):
            self.twice.append(name)
        mask = self._shape(shapes[0], part, x, y, z)
        side = part.get("mirror")
        if side:
            if side not in ("x", "y"):
                raise ValueError(f"{self.path.name}: \"mirror\" is x or y")
            mask = mask | (mask[:, :, ::-1] if side == "x" else mask[:, ::-1])
        if part.get("cut"):
            self.v[mask] = 0
        else:
            self.v[filled(self.v, mask, part)] = self.names.index(name)

    def _shape(self, shape: str, part: dict, x: np.ndarray, y: np.ndarray, z: np.ndarray) -> np.ndarray:
        if shape == "mask":
            mask = np.load(self.path.parent / part["mask"], allow_pickle=False)
            if mask.shape != self.v.shape:
                raise ValueError(f"{part['mask']} is {mask.shape}, the form {self.v.shape} (z, y, x)")
            return mask.astype(bool)
        tilt = part.get("turn")
        if tilt:
            at, angle = [float(v) for v in tilt["at"]], math.radians(float(tilt["by"]))
            places = [x - at[0], y - at[1], z - at[2]]
            a, b = {"x": (1, 2), "y": (2, 0), "z": (0, 1)}[tilt["about"]]
            p, q = places[a], places[b]
            places[a], places[b] = p * math.cos(angle) + q * math.sin(angle), -p * math.sin(angle) + q * math.cos(angle)
            x, y, z = (value + origin for value, origin in zip(places, at))
        what = part[shape]
        if shape == "box":
            x0, y0, z0, x1, y1, z1 = (float(v) for v in what)
            return (x > x0) & (x < x1) & (y > y0) & (y < y1) & (z > z0) & (z < z1)
        if shape == "ball":
            radius = part["radius"]
            rx, ry, rz = [float(radius)] * 3 if isinstance(radius, (int, float)) else (float(v) for v in radius)
            return ((x - what[0]) / rx) ** 2 + ((y - what[1]) / ry) ** 2 + ((z - what[2]) / rz) ** 2 < 1
        if shape == "rod":
            a, b = (np.array(end, float) for end in what)
            length = float(np.linalg.norm(b - a))
            if length < 1e-6:
                raise ValueError(f"{self.path.name}: a rod has two different ends")
            way = (b - a) / length
            along = (x - a[0]) * way[0] + (y - a[1]) * way[1] + (z - a[2]) * way[2]
            off = np.sqrt(np.maximum((x - a[0]) ** 2 + (y - a[1]) ** 2 + (z - a[2]) ** 2 - along ** 2, 0))
            radius = part["radius"]
            r0, r1 = (float(radius),) * 2 if isinstance(radius, (int, float)) else (float(v) for v in radius)
            return (along > 0) & (along < length) & (off < r0 + (r1 - r0) * along / length) & (off >= float(part.get("hole") or 0))
        if shape == "turned":
            cx, cy, cz = (float(v) for v in part["at"])
            heights, radii = zip(*sorted((float(h), float(r)) for h, r in what))
            up = z - cz
            return (up > heights[0]) & (up < heights[-1]) & (np.hypot(x - cx, (y - cy) / float(part.get("deep") or 1)) < np.interp(up, heights, radii))
        axis = part.get("along", "y")
        u, w, t = {"x": (y, z, x), "y": (x, z, y), "z": (x, y, z)}[axis]
        inside = np.zeros(u.shape, bool)
        points = [(float(a), float(b)) for a, b in what]
        for (a0, b0), (a1, b1) in zip(points, points[1:] + points[:1]):                       # even-odd rule
            crosses = (b0 > w) != (b1 > w)
            with np.errstate(divide="ignore", invalid="ignore"):
                inside ^= crosses & (u < (a1 - a0) * (w - b0) / (b1 - b0) + a0)
        return inside & (t > float(part["from"])) & (t < float(part["to"]))


def filled(v: np.ndarray, mask: np.ndarray, part: dict) -> np.ndarray:
    """Which dots a part takes: all of its shape, "behind" only the empty ones, as a "mark" only those that are something."""
    return mask & (v == 0) if part.get("behind") else mask & (v > 0) if part.get("mark") else mask


def straight_views(v: np.ndarray) -> dict[str, np.ndarray]:
    """For every straight view a picture of the voxels seen first: (z, y, x), or -1 where nothing is."""
    high, deep, wide = v.shape
    full, out = v > 0, {}
    rows, away, across = np.arange(high), np.arange(deep), np.arange(wide)

    def picture(seen: np.ndarray, z: Any, y: Any, x: Any) -> np.ndarray:
        found = np.stack([np.broadcast_to(z, seen.shape), np.broadcast_to(y, seen.shape), np.broadcast_to(x, seen.shape)], -1).astype(int).copy()
        found[~seen] = -1
        return found
    out["front"] = picture(full.any(1), rows[:, None], full.argmax(1), across[None])[::-1]
    out["back"] = picture(full.any(1), rows[:, None], deep - 1 - full[:, ::-1].argmax(1), across[None])[::-1, ::-1]
    out["right"] = picture(full.any(2), rows[:, None], away[None], wide - 1 - full[:, :, ::-1].argmax(2))[::-1]
    out["left"] = picture(full.any(2), rows[:, None], away[None], full.argmax(2))[::-1, ::-1]
    out["top"] = picture(full.any(0), high - 1 - full[::-1].argmax(0), away[:, None], across[None])[::-1]
    return out


def leaning(depth: np.ndarray, part: np.ndarray) -> np.ndarray:
    """How a straight view's surfaces lean: above 0 up and to the left, below 0 down and to the right."""
    from scipy import ndimage
    slopes = []
    for axis, sign in ((0, -1), (1, 1)):                                                 # away from us toward the top; away toward the right
        step = np.diff(depth, axis=axis)
        inside = (np.abs(step) <= 3) & (np.diff(part.astype(int), axis=axis) == 0) & (np.delete(part, -1, axis) > 0)
        shape = [(0, 1), (0, 0)] if axis == 0 else [(0, 0), (0, 1)]
        step, inside = np.pad(np.where(inside, step, 0).astype(float), shape), np.pad(inside.astype(float), shape)
        count = ndimage.uniform_filter(inside, 7)
        slope = sign * ndimage.uniform_filter(step, 7) / np.maximum(count, 1e-6)
        slopes.append(np.where(count > .15, slope / np.sqrt(1 + slope ** 2), 0))
    return .8 * slopes[0] - .6 * slopes[1]


def plan_view(form: Form, view: str, seen: np.ndarray, leans: bool = False) -> np.ndarray:
    """A straight view in flat colours: a darker line where one thing lies in front of another, and with `leans` a lighter
    or a darker tone where a surface leans, so that the painter sees a ridge and what is round."""
    there = seen[..., 0] >= 0
    part = np.where(there, form.v[seen[..., 0], seen[..., 1], seen[..., 2]], 0)
    axis, sign = {"front": (1, 1), "back": (1, -1), "right": (2, -1), "left": (2, 1), "top": (0, -1)}[view]
    depth = np.where(there, seen[..., axis] * sign, 10 ** 6)
    colour = np.array(form.colours, float)[part]
    line = np.zeros(part.shape, bool)
    for shift in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        beside = np.roll(depth, shift, (0, 1))
        line |= there & (depth - beside >= 2) & (beside < 10 ** 5)
    if leans:
        lean = leaning(depth, part)
        colour *= np.where(lean > .22, 1.14, np.where(lean < -.22, .86, 1))[..., None]
    colour[line] *= .72
    return np.dstack([np.clip(colour, 0, 255), there * 255.]).astype(np.uint8)


def loose_parts(v: np.ndarray, names: Sequence[str]) -> list[str]:
    """What hangs in the air beside the largest connected thing, the largest first."""
    from scipy import ndimage
    label, count = ndimage.label(v > 0, np.ones((3, 3, 3)))
    size = np.bincount(label.ravel(), minlength=count + 1)[1:]
    out = []
    for number in np.argsort(-size, kind="stable")[1:]:
        own = label == number + 1
        z, y, x = np.argwhere(own).mean(0) + .5
        out.append(f"{size[number]} dots of {names[np.bincount(v[own]).argmax()]} round x {x:.0f}, y {y:.0f}, z {z:.0f}")
    return out


def openings(seen: dict[str, np.ndarray]) -> dict[str, list[str]]:
    """Where one looks through the thing: view -> its holes, the largest first, each with its dots and its place."""
    from scipy import ndimage
    out = {}
    for view, across, up in (("front", "x", "z"), ("right", "y", "z"), ("top", "x", "y")):
        there = seen[view][..., 0] >= 0
        label, count = ndimage.label(ndimage.binary_fill_holes(there) & ~there)
        size = np.bincount(label.ravel(), minlength=count + 1)[1:]
        for number in np.argsort(-size, kind="stable")[:4]:
            row, column = np.argwhere(label == number + 1).mean(0) + .5
            out.setdefault(view, []).append(f"{size[number]} dots round {across} {column:.0f}, {up} {len(there) - row:.0f}")
        if count > 4:
            out[view].append(f"{count - 4} more")
    return out


# ------------------------------------------------------------------ looking at solids from any side
class Piece(NamedTuple):
    """A volume somewhere in the world: `pivot` (x, y, z in its own dots) lies at `at`, turned by the matrix `turn`."""
    v: np.ndarray
    turn: np.ndarray
    at: np.ndarray
    pivot: np.ndarray


def turned_about_z(angle: float) -> np.ndarray:
    c, s = math.cos(angle), math.sin(angle)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.]])


def cast(pieces: Sequence[Piece], size: Sequence[int], foot: Sequence[float], angle: float, ground: float, over: int) -> dict[str, np.ndarray]:
    """What every sample of a picture sees. The world is turned by `angle` about its upright axis; one dot of height is one
    dot of the picture, one dot of depth is `ground` dots. foot = the picture's place of the world's origin. Returns per
    sample the piece (-1 = nothing), the voxel (z, y, x), the face and the distance."""
    wide, high = size
    rows, columns = np.mgrid[:high * over, :wide * over]
    right = (columns.ravel() + .5) / over - foot[0]
    up = foot[1] - (rows.ravel() + .5) / over
    count = len(right)
    out = {"piece": np.full(count, -1), "cell": np.zeros((count, 3), int), "face": np.zeros(count, int), "far": np.full(count, np.inf)}
    world = turned_about_z(angle)
    start = 400.                                                                       # so far in front of everything
    for number, piece in enumerate(pieces):
        full = piece.v > 0
        if not full.any():
            continue
        place = world @ piece.turn                                                     # piece -> picture axes (right, away, up)
        origin = world @ piece.at
        limits = np.array(piece.v.shape[::-1], float)
        corners = np.array([[x, y, z] for x in (0, limits[0]) for y in (0, limits[1]) for z in (0, limits[2])]) - piece.pivot
        corners = corners @ place.T + origin
        lift = corners[:, 2] + ground * corners[:, 1]
        near = np.nonzero((right > corners[:, 0].min() - 1) & (right < corners[:, 0].max() + 1) & (up > lift.min() - 1) & (up < lift.max() + 1))[0]
        if not len(near):
            continue
        first = np.stack([right[near], np.full(len(near), -start), up[near] + ground * start], -1)
        way = place.T @ np.array([0, 1, -ground])
        first = (first - origin) @ place + piece.pivot
        way = np.where(np.abs(way) < 1e-7, 1e-7, way)
        low, top = -first / way, (limits - first) / way
        enter, leave = np.minimum(low, top), np.maximum(low, top)
        begin, end = np.maximum(enter.max(1), 0), leave.min(1)
        live = np.nonzero(end > begin)[0]
        if not len(live):
            continue
        step = np.sign(way).astype(int)
        gone = begin[live] + 1e-5
        cell = np.floor(first[live] + way * gone[:, None]).astype(int)
        cell = np.clip(cell, 0, limits.astype(int) - 1)
        following = (cell + (step > 0) - first[live]) / way
        jump, side = np.abs(1 / way), enter[live].argmax(1)
        volume = piece.v
        for _ in range(int(limits.sum()) + 6):
            hit = volume[cell[:, 2], cell[:, 1], cell[:, 0]] > 0
            if hit.any():
                who = near[live[hit]]
                closer = gone[hit] < out["far"][who]
                who = who[closer]
                out["piece"][who], out["far"][who] = number, gone[hit][closer]
                out["cell"][who] = cell[hit][closer][:, ::-1]
                axis = side[hit][closer]
                out["face"][who] = np.where(axis == 2, np.where(step[2] < 0, 4, 5), np.where(axis == 1, np.where(step[1] > 0, 0, 1), np.where(step[0] > 0, 2, 3)))
            keep = ~hit
            if not keep.any():
                break
            live, cell, following, side = live[keep], cell[keep], following[keep], following[keep].argmin(1)
            line = np.arange(len(live))
            gone = following[line, side]
            cell[line, side] += step[side]
            following[line, side] += jump[side]
            inside = ((cell >= 0) & (cell < limits)).all(1)
            if not inside.all():
                live, cell, following, side, gone = live[inside], cell[inside], following[inside], side[inside], gone[inside]
            if not len(live):
                break
    return out


def commonest(codes: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Of the samples of every dot the code most of them have, and whether at least half of them hit something."""
    order = np.sort(codes, -1)
    run, longest = np.ones(order.shape[:-1], int), np.zeros(order.shape[:-1], int)
    winner = np.zeros(order.shape[:-1], order.dtype)
    for i in range(order.shape[-1]):
        run = np.where(i and order[..., i] == order[..., i - 1], run + 1, 1) if i else run
        better = (order[..., i] > 0) & (run > longest)
        longest, winner = np.where(better, run, longest), np.where(better, order[..., i], winner)
    return winner, (codes > 0).mean(-1) >= .5


def form_normals(v: np.ndarray, soft: int = 3) -> np.ndarray:
    """A direction (x, y, z) for every voxel: away from where the form is thick."""
    from scipy import ndimage
    room = soft + 2
    blurred = ndimage.gaussian_filter(np.pad((v > 0).astype(np.float32), room), soft * .7, truncate=2.5)
    slope = np.stack(np.gradient(blurred), -1)[room:-room, room:-room, room:-room]
    out = -slope[..., ::-1]
    return (out / (np.linalg.norm(out, axis=-1, keepdims=True) + 1e-9)).astype(np.float32)


def level_faces(v: np.ndarray) -> np.ndarray:
    """For every voxel six bits: which of its faces belong to a level wall. The steps of a slope or of a round thing are none."""
    from scipy import ndimage
    empty = np.pad(v == 0, 1, constant_values=True)
    high, deep, wide = v.shape
    bits = np.zeros(v.shape, np.uint8)
    for face, (dz, dy, dx) in enumerate(WAYS):
        axis = int(np.argmax(np.abs((dz, dy, dx))))
        outside = (v > 0) & empty[1 + dz:1 + dz + high, 1 + dy:1 + dy + deep, 1 + dx:1 + dx + wide]
        window = [1 if k == axis else 7 for k in range(3)]
        wall = outside & (ndimage.uniform_filter(outside.astype(np.float32), window, mode="constant") > .54)
        wall = ndimage.binary_dilation(wall, np.ones([1 if k == axis else 7 for k in range(3)], bool)) & outside
        bits |= (wall << face).astype(np.uint8)
    return bits


class Solid(NamedTuple):
    """A painted form: v = parts, skin[face, z, y, x] = colour number, palette, normal (x, y, z), level = its level faces,
    chunk = number of the piece."""
    name: str
    v: np.ndarray
    skin: np.ndarray
    palette: np.ndarray
    normal: np.ndarray
    level: np.ndarray
    chunk: np.ndarray
    glow: np.ndarray
    look: str


def frame_of(solid: Solid, ground: float) -> tuple[tuple[int, int], tuple[float, float]]:
    """Size of a picture that holds the solid from every side, and the place of its middle on the ground."""
    high, deep, wide = solid.v.shape
    reach = math.hypot(wide, deep) / 2
    size = 2 * math.ceil(reach) + 4, math.ceil(high + 2 * reach * ground) + 4
    return size, (size[0] / 2, size[1] - 2 - reach * ground)


def views_of(solid: Solid, angle: float, ground: float, size: Sequence[int], foot: Sequence[float], v: np.ndarray | None = None,
             middle: Sequence[float] | None = None, line: bool = True, over: int = 3) -> dict[str, np.ndarray]:
    """A solid from one side in true pixels: flat (its own colours), lit (a lamp from the upper left) and normal."""
    volume = solid.v if v is None else v
    high, deep, wide = volume.shape
    pivot = np.array([wide / 2, deep / 2, 0.] if middle is None else middle)
    seen = cast([Piece(volume, np.eye(3), np.zeros(3), pivot)], size, foot, angle, ground, over)
    hit = np.nonzero(seen["piece"] >= 0)[0]
    z, y, x = seen["cell"][hit].T
    colour = solid.skin[seen["face"][hit], z, y, x].astype(int)
    way = WAYS[seen["face"][hit]][:, ::-1].astype(float)
    normal, walls = (solid.normal, solid.level) if v is None else (form_normals(volume), level_faces(volume))      # a piece has torn faces
    normal = normal[z, y, x].astype(float)
    wall = (walls[z, y, x] >> seen["face"][hit]) & 1                                     # a level wall keeps one tone, a round thing turns softly
    normal = np.where(wall[:, None] == 1, way, normal)
    normal = normal @ turned_about_z(angle).T
    lamp = LAMP / np.linalg.norm(LAMP)
    light = normal @ lamp
    toward = turned_about_z(angle).T @ lamp
    shaded = np.zeros(len(hit), bool)
    from_here = np.stack([x, y, z], -1) + .5 + way * .6
    limits = np.array([wide, deep, high])
    for far in range(1, 40):                                                             # what stands between this dot and the lamp
        at = np.floor(from_here + toward * far * 1.1).astype(int)
        inside = ((at >= 0) & (at < limits)).all(1)
        if not inside.any():
            break
        shaded[inside] |= volume[at[inside, 2], at[inside, 1], at[inside, 0]] > 0
    level = np.where(light > .74, 3, np.where(light > .3, 2, 1))
    level = np.where(shaded, np.minimum(level, 1), level)
    level = np.where(light < -.25, 0, level)
    level = np.where(solid.glow[volume[z, y, x]], 2, level)
    code = np.zeros(len(seen["piece"]), int)
    # colour, tone and direction are chosen together: the direction in 64 steps, so that equal dots stay equal
    table = _directions()
    code[hit] = 1 + colour + 256 * (level + 4 * np.concatenate([(normal[i:i + 20000] @ table.T).argmax(1) for i in range(0, max(1, len(hit)), 20000)]))
    grid = code.reshape(size[1], over, size[0], over).transpose(0, 2, 1, 3).reshape(size[1], size[0], -1)
    winner, there = commonest(grid)
    number = np.where(there, winner - 1, 0)
    own, tone, way_ = number % 256, number // 256 % 4, number // 1024
    out = {"flat": np.zeros((size[1], size[0], 4), np.uint8), "lit": np.zeros((size[1], size[0], 4), np.uint8), "normal": np.zeros((size[1], size[0], 4), np.uint8)}
    base = solid.palette[own].astype(float)
    out["flat"][there, :3], out["flat"][there, 3] = base[there], 255
    out["lit"][there, :3], out["lit"][there, 3] = np.clip(base * LEVELS[tone], 0, 255)[there], 255
    n = table[way_]
    out["normal"][there, :3] = np.round((np.stack([n[..., 0], n[..., 2], -n[..., 1]], -1)[there] * .5 + .5) * 255)
    out["normal"][there, 3] = 255
    if line:
        for name in ("flat", "lit"):
            out[name] = outlined(out[name])
        rim = (out["flat"][..., 3] > 0) & ~there
        out["normal"][rim] = (128, 128, 255, 255)
    return out


_TABLE: dict[int, np.ndarray] = {}


def _directions(count: int = 240) -> np.ndarray:
    """Directions spread evenly over the ball."""
    if count not in _TABLE:
        k = np.arange(count) + .5
        height, turn = 1 - 2 * k / count, math.pi * (3 - math.sqrt(5)) * k
        round_ = np.sqrt(1 - height ** 2)
        _TABLE[count] = np.stack([np.cos(turn) * round_, np.sin(turn) * round_, height], -1)
    return _TABLE[count]


def outlined(rgba: np.ndarray) -> np.ndarray:
    """A dark line one dot wide round the picture, in the hue of what it runs round."""
    there = rgba[..., 3] > 0
    total, count = np.zeros((*there.shape, 3)), np.zeros(there.shape)
    padded, mask = np.pad(rgba[..., :3].astype(float), ((1, 1), (1, 1), (0, 0))), np.pad(there, 1)
    for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        window = slice(1 + dy, 1 + dy + there.shape[0]), slice(1 + dx, 1 + dx + there.shape[1])
        total += padded[window] * mask[window][..., None]
        count += mask[window]
    rim = ~there & (count > 0)
    out = rgba.copy()
    out[rim, :3] = total[rim] / count[rim][:, None] * .28 + np.array([8, 6, 14])
    out[rim, 3] = 255
    return out


# ------------------------------------------------------------------ show, ask
def bare(form: Form) -> Solid:
    """The form in its flat plan colours."""
    skin = np.broadcast_to(form.v, (6, *form.v.shape))
    palette = np.array(form.colours, np.uint8)
    return Solid(form.name, form.v, skin, palette, form_normals(form.v), level_faces(form.v), np.zeros(form.v.shape, np.uint8), np.zeros(256, bool), "")


def paper(rgba: np.ndarray, zoom: int, colour: Sequence[int] = PAPER) -> Image.Image:
    picture = Image.fromarray(rgba, "RGBA").resize((rgba.shape[1] * zoom, rgba.shape[0] * zoom), Image.Resampling.NEAREST)
    page = Image.new("RGB", picture.size, tuple(colour))
    page.paste(picture, (0, 0), picture)
    return page


def in_rows(pictures: Sequence[Image.Image], columns: int, gap: int = 6, back: Sequence[int] = (24, 24, 28), names: Sequence[str] = ()) -> Image.Image:
    """Pictures in rows, each with its name above it."""
    head = 14 if names else 0
    wide, high = max(p.width for p in pictures) + gap, max(p.height for p in pictures) + gap + head
    page = Image.new("RGB", (columns * wide + gap, -(-len(pictures) // columns) * high + gap), tuple(back))
    pen = ImageDraw.Draw(page)
    for index, picture in enumerate(pictures):
        at = gap + index % columns * wide, gap + index // columns * high
        page.paste(picture, (at[0], at[1] + head))
        if names:
            pen.text((at[0] + 2, at[1] + 1), names[index], fill=(240, 220, 130))
    return page


def _one_side(job: tuple) -> dict[str, np.ndarray]:
    solid, angle, ground, size, foot, line = job
    return views_of(solid, angle, ground, size, foot, line=line)


def sides(solid: Solid, count: int, ground: float, line: bool = True) -> tuple[list[dict[str, np.ndarray]], tuple[int, int], tuple[float, float]]:
    size, foot = frame_of(solid, ground)
    jobs = [(solid, 2 * math.pi * i / count, ground, size, foot, line) for i in range(count)]
    if count <= 2:
        return [_one_side(job) for job in jobs], size, foot
    with forge_core.worker_pool(min(8, count)) as pool:
        return list(pool.map(_one_side, jobs)), size, foot


def cmd_show(o: argparse.Namespace) -> dict:
    form = Form(o.form[0])
    solid = bare(form)
    pictures, size, _ = sides(solid, 8, o.ground)
    zoom = max(1, min(5, 460 // max(size)))
    loose = loose_parts(form.v, form.names)
    more = f" and {len(loose) - 4} more" if len(loose) > 4 else ""
    warnings = [f"these hang in the air beside the thing: {'; '.join(loose[:4])}{more}. Is a part missing between, or at the wrong place?"] if loose else []
    gone = [name for number, name in enumerate(form.names) if number and not (form.v == number).any()]
    if gone:
        warnings.append(f"nothing of {', '.join(gone)} is left in the form: smaller than a dot, or a later part lies over it or cuts it away")
    if form.twice:
        warnings.append(f"{', '.join(form.twice)}: a part has one colour in the plan, that of its first shape; say the others in \"look\", or give such a shape a name of its own (then it is a piece of its own as well)")
    seen = straight_views(form.v)
    with forge_core.staged_output(o.output_dir, prefix=".solid-") as folder:
        in_rows([paper(p["lit"], zoom) for p in pictures], 4, names=[f"turned by {45 * i}" for i in range(8)]).save(folder / "sides.png")
        in_rows([paper(plan_view(form, view, seen[view], True), max(1, min(6, 420 // max(seen[view].shape[:2])))) for view in form.views], len(form.views),
                names=form.views).save(folder / "views.png")
    return {"status": "warn" if warnings else "ok", "outputDir": o.output_dir.as_posix(), "name": form.name, "size": list(form.v.shape[::-1]),
            "voxels": int((form.v > 0).sum()), "parts": [name for name in form.names[1:] if name not in gone], "views": form.views, "openings": openings(seen),
            "sidesZoom": zoom, "warnings": warnings}


def shelves(boxes: Sequence[tuple[int, int]], wide: int, high: int, gap: int) -> list[tuple[int, int]] | None:
    """Boxes on shelves, the tall ones first; None when they do not fit."""
    order = sorted(range(len(boxes)), key=lambda i: -boxes[i][1])
    places: list = [None] * len(boxes)
    x, y, shelf = gap, gap, 0
    for i in order:
        w, h = boxes[i]
        if x + w + gap > wide:
            x, y, shelf = gap, y + shelf + gap, 0
        if x + w + gap > wide or y + h + gap > high:
            return None
        places[i] = (x, y)
        x, shelf = x + w + gap, max(shelf, h)
    return places


def cmd_ask(o: argparse.Namespace) -> dict:
    forms = [Form(path) for path in o.form]
    if len({form.name for form in forms}) != len(forms):
        raise ValueError("two forms have one name")
    for form in forms:
        if not str(form.plan.get("look") or "").strip():
            raise ValueError(f"{form.path.name}: needs \"look\", what the thing is and what it is made of")
    colours = np.array([c for form in forms for c in form.colours[1:]])
    key = o.key or kp.far_key(colours)
    items = []
    for form in forms:
        seen = straight_views(form.v)
        items += [(form, view, plan_view(form, view, seen[view], True)) for view in form.views]
    boxes = [(plan.shape[1], plan.shape[0]) for *_, plan in items]
    for cell in CELLS:
        columns, rows = o.size[0] // cell, o.size[1] // cell
        places = shelves(boxes, columns, rows, 6)
        if places:
            break
    else:
        raise ValueError("these views do not fit on one sheet: give fewer forms at once, or build them smaller")
    warnings = []
    if any(asks_for_outlines(str(words)) for words in [o.style or "", *(form.plan["look"] for form in forms)]):
        warnings.append("the words speak of outlines. turn draws the line round the thing itself, on every side anew; a line painted round a view lies on the form "
                        "and becomes teeth and dots when it turns. Leave it out, or say: no line round the views")
    page = np.empty((rows, columns, 3), np.uint8)
    page[...] = kp.KEYS[key]
    for (form, view, plan), (x, y) in zip(items, places):
        part = page[y:y + plan.shape[0], x:x + plan.shape[1]]
        part[plan[..., 3] > 0] = plan[plan[..., 3] > 0][:, :3]
    picture = Image.new("RGB", tuple(o.size), kp.KEYS[key])
    picture.paste(Image.fromarray(page).resize((columns * cell, rows * cell), Image.Resampling.NEAREST))
    lines = []
    for form in forms:
        where = []
        for (other, view, plan), (x, y) in zip(items, places):
            if other is form:
                side = {"front": "from the front", "right": "from its right side", "back": "from behind", "left": "from its left side", "top": "from straight above"}[view]
                where.append(f"{side} ({spot_words((x, y), places)})")
        parts = ", ".join(f"{name} ({pixel_edit.hex_of(colour)})" for name, colour in zip(form.names[1:], form.colours[1:]))
        lines.append(f"- {str(form.plan['look']).strip().rstrip('.')}. Seen {'; '.join(where)}. Its parts in the plan: {parts}.")
    style = f"\n\nThe style: {o.style.strip().rstrip('.')}." if o.style else ""
    if o.wrong:
        style += "\n\nAn earlier painting of this sheet had these faults. Paint it right this time:\n" + "\n".join(f"- {text.strip().rstrip('.')}." for text in o.wrong)
    shines = [name for form in forms for name in form.glow]
    glow = f" These parts shine by themselves and are painted bright: {', '.join(dict.fromkeys(shines))}." if shines else ""
    extra = f"\n\nThe SECOND attached picture shows the look to paint in: its hand, its materials, its outline, its number of tones. Take the look from it, not its things." if o.look else ""
    text = f"""The FIRST attached picture is a plan sheet for pixel art of a game: {len(items)} straight views of {len(forms)} hard thing{'s' if len(forms) > 1 else ''}, each view by itself on flat {key}. They are built from plain solids: every outline, size and place is right, but all surfaces are still empty, one flat colour a part. A darker line shows where one part stands in front of another; a lighter and a darker tone of one part meet at a ridge or an edge and show which way each side leans. That is no light.

Paint the finished sheet over this plan:
{chr(10).join(lines)}{style}{extra}

Each view stays exactly at its place, in its size and inside its outline: nothing is moved, turned, made larger or smaller, nothing is added outside an outline. Inside it, every part becomes its material: boards with their joints and grain, stone with its cracks and chipped edges, metal with its rivets, cloth with its folds, whatever this thing is made of. The views show ONE thing: the same boards, the same damage, the same marks meet at its edges from view to view.

These are straight views without any perspective. The light is even: no cast shadows, no light from one side, only darker joints, seams and undersides, because the game lights the thing itself.{glow}

Crisp pixel art: four to six clear tones to a material, clear clusters, darker lines where parts meet, no line round a whole view: the game draws that one itself. No blur, no soft gradients, no grain, no dithering, no single stray pixels. The finished picture is {o.size[0]} x {o.size[1]} points large, and every square pixel in it is exactly {cell} x {cell} points: {columns} squares across, {rows} down, on the same squares as in the plan. The ground stays flat pure {key} {kp.KEYS[key]}, also in openings one can see through. No {key} on the things. No text, no numbers, no frames, no lines between the views.
"""
    references = ["plan.png"] + (["look.png"] if o.look else [])

    def step(folder: str, media: str = "generate2dmedia/scripts/route_media.py", own: str = "solid_forms.py") -> str:
        return (f"{media} image --prompt-file {kp.place(folder + '/prompt.txt')} " + " ".join(f"--reference {kp.place(f'{folder}/{r}')}" for r in references)
                + f" --size {o.size[0]}x{o.size[1]} --out-dir NEW, then {own} read --ask {kp.place(folder)} --painting NEW/generated.png --output-dir <a new folder>")
    with forge_core.staged_output(o.output_dir, prefix=".solid-") as folder:
        picture.save(folder / "plan.png")
        if o.look:
            with Image.open(o.look) as opened:
                opened.convert("RGB").save(folder / "look.png")
        (folder / "prompt.txt").write_text(text, encoding="utf-8", newline="\n")
        forge_core.write_json(folder / "ask.json", {
            "schema": ASK_SCHEMA, "tool": TOOL, "key": key, "size": list(o.size), "cell": cell, "references": references,
            "forms": {form.name: forge_core.file_ref(form.path, o.output_dir.parent) for form in forms},
            "views": [{"form": form.name, "view": view, "at": list(place), "size": [plan.shape[1], plan.shape[0]]} for (form, view, plan), place in zip(items, places)],
            "next": step("<this folder>"), "qa": {"status": "warn" if warnings else "pass", "warnings": warnings}})
    return {"status": "warn" if warnings else "ok", "outputDir": o.output_dir.as_posix(), "cell": cell, "views": len(items), "key": key, "references": references,
            "warnings": warnings, "next": step(o.output_dir.as_posix(), kp.call("route_media.py"), kp.call("solid_forms.py"))}


def asks_for_outlines(words: str) -> bool:
    """"bold dark outlines" does; "no black outline" and "the game adds the outline itself" do not."""
    asked = r"\b(black|dark|bold|thick|thin|strong|heavy|hard|clear|crisp|inked)\b[^.;:,]*\b(outlines?|contours?)\b|\boutlined\b|\bwith (an? )?(outlines?|contours?)\b"
    return any(re.search(asked, clause, re.I) and not re.search(r"\b(no|not|without|never|none)\b", clause, re.I) for clause in re.split(r"[.;:,]", words))


def spot_words(place: Sequence[int], places: Sequence[Sequence[int]]) -> str:
    """Where a view lies on the sheet: its row, and which one it is there."""
    rows = sorted({y for _, y in places})
    row = sorted(x for x, y in places if y == place[1])
    words = "only row" if len(rows) == 1 else ("upper row", "lower row")[rows.index(place[1])] if len(rows) == 2 else \
        ("upper row", "middle row", "lower row")[rows.index(place[1])] if len(rows) == 3 else f"row {rows.index(place[1]) + 1} of {len(rows)}"
    if len(row) == 1:
        return f"{words}, alone there"
    number, told = row.index(place[0]), ("first", "second", "third", "fourth", "fifth", "sixth", "seventh", "eighth")
    return f"{words}, {told[number] if number < len(told) else f'number {number + 1}'} of {len(row)} from the left"


# ------------------------------------------------------------------ read
def painted_view(pixels: np.ndarray, spot: dict, cell: int, key: str, plan: np.ndarray) -> tuple[np.ndarray, float]:
    """One painted view as dots: the lattice is moved until it covers its plan best (painters shift a view a little)."""
    x, y = spot["at"]
    wide, high = spot["size"]
    there = plan[..., 3] > 0
    ground = kp.lead(pixels, kp.KEYS[key]) >= GROUND
    inner = [(k + .5) * cell / 4 for k in range(4)]

    def samples(dx: float, dy: float) -> tuple[np.ndarray, np.ndarray]:
        rows = np.clip([int((y + j) * cell + dy + k) for j in range(high) for k in inner], 0, pixels.shape[0] - 1)
        columns = np.clip([int((x + i) * cell + dx + k) for i in range(wide) for k in inner], 0, pixels.shape[1] - 1)
        return rows, columns
    best = None
    reach = 1.75 * cell
    for wideness in (1., .25):
        steps = np.arange(-reach, reach + .01, wideness * 2) if best is None else np.arange(-2, 2.01, .5)
        centre = (0., 0.) if best is None else best[1:]
        for dy in centre[1] + steps:
            for dx in centre[0] + steps:
                rows, columns = samples(dx, dy)
                solid = ~ground[np.ix_(rows[1::4], columns[1::4])]
                share = (solid & there).sum() / max(1, (solid | there).sum()) - 1e-4 * (abs(dx) + abs(dy))
                if best is None or share > best[0]:
                    best = share, dx, dy
    rows, columns = samples(best[1], best[2])
    block = pixels[np.ix_(rows, columns)].reshape(high, 4, wide, 4, 3).transpose(0, 2, 1, 3, 4).reshape(high, wide, 16, 3).astype(int)
    colours = with_thin_lines(block, key)
    solid = kp.lead(colours, kp.KEYS[key]) < GROUND
    rgba = np.dstack([colours, np.uint8(solid * 255)])
    rgba[~solid] = 0
    return without_rim(rgba, key), float(best[0])


def with_thin_lines(block: np.ndarray, key: str) -> np.ndarray:
    """One colour a square (block: rows, columns, 4 x 4 samples, RGB): the one that most of it has. A line that is thinner than
    a square, such as a mouth or a seam, would be lost that way. It stays where the same colour lies on both of its sides
    and it goes on in the next square; a line that lies half in one square and half in the next goes to one of them."""
    same = np.abs(block[:, :, :, None] - block[:, :, None]).sum(-1) < 26
    first = same.sum(-1).argmax(-1)[..., None]
    main = np.take_along_axis(block, first[..., None], 2)[:, :, 0]
    other = ~np.take_along_axis(same, first[..., None], 2)[:, :, 0]                                 # samples of another colour, and the main one among them
    second = np.where(other, (same & other[:, :, None]).sum(-1), 0).argmax(-1)[..., None]
    line = np.take_along_axis(block, second[..., None], 2)[:, :, 0]
    part = np.abs(block - line[:, :, None]).sum(-1) < np.abs(block - main[:, :, None]).sum(-1)     # its soft edge belongs to it as far as it is nearer to it
    clear = (np.abs(line - main).sum(-1) > 90) & (kp.lead(main.astype(np.uint8), kp.KEYS[key]) < GROUND) & (kp.lead(line.astype(np.uint8), kp.KEYS[key]) < GROUND)
    out = main.copy()
    for across in (True, False):                                                                    # lines that go across, then lines that go down
        turn = (lambda a: a) if across else (lambda a: a.swapaxes(0, 1))
        m, n, ok = turn(main), turn(line), turn(clear)
        grid = turn(part).reshape(*m.shape[:2], 4, 4)
        grid = grid if across else grid.swapaxes(2, 3)                                              # now every line goes along the second axis
        high = m.shape[0]
        alone, first_of_two = np.zeros(m.shape[:2], bool), np.zeros(m.shape[:2], bool)
        near = lambda a, b, most: np.abs(a - b).sum(-1) < most                                      # noqa: E731
        over, under = np.zeros_like(alone), np.zeros_like(alone)                                    # the main colour lies above the line, and below it: in this square or in the next
        over[1:], under[:-1] = near(m[:-1], m[1:], 60), near(m[1:], m[:-1], 60)
        over |= ~grid[:, :, 0].any(-1)
        under |= ~grid[:, :, 3].any(-1)
        alone[1:-1] = (ok & (grid.sum((2, 3)) >= 5) & (grid.any(2).sum(-1) >= 3) & over & under)[1:-1]
        both = grid[1:-2, :, 2:].any(2) | grid[2:-1, :, :2].any(2)
        amount = grid[1:-2, :, 2:].sum((2, 3)) + grid[2:-1, :, :2].sum((2, 3))
        first_of_two[1:-2] = ok[1:-2] & ok[2:-1] & near(n[1:-2], n[2:-1], 70) & (amount >= 5) & (both.sum(-1) >= 3) & over[1:-2] & under[2:-1] \
            & near(m[1:-2], m[2:-1], 60) & ~alone[1:-2] & ~alone[2:-1]
        chosen = alone.copy()
        for row, column in zip(*np.nonzero(first_of_two)):
            more = grid[row, column].sum() >= grid[row + 1, column].sum()
            chosen[row if more else row + 1, column] = True
        beside = np.zeros_like(chosen)
        for step in (-1, 1):                                                                        # it goes on: in the next square, or one up or down there
            for up in (-1, 0, 1):
                there = np.roll(chosen, (up, step), (0, 1)) & near(np.roll(n, (up, step), (0, 1)), n, 90)
                there |= near(np.roll(m, (up, step), (0, 1)), n, 60)
                there[:, 0 if step > 0 else -1] = False
                there[0 if up > 0 else high - 1] &= up == 0
                beside |= there
        chosen &= beside
        turn(out)[chosen] = n[chosen]
    return out.astype(np.uint8)


def without_rim(rgba: np.ndarray, key: str) -> np.ndarray:
    """Dots of the rim that hold light of the ground take the colour of the dot inside them."""
    from scipy import ndimage
    there = rgba[..., 3] > 0
    tinted = there & (kp.lead(rgba[..., :3], kp.KEYS[key]) > 14) & ~ndimage.binary_erosion(there)
    good = there & ~tinted
    if tinted.any() and good.any():
        near = ndimage.distance_transform_edt(~good, return_distances=False, return_indices=True)
        rgba = rgba.copy()
        rgba[tinted] = rgba[near[0][tinted], near[1][tinted]]
    return rgba


def follow(form: Form, painted: dict[str, np.ndarray]) -> dict[str, int]:
    """The form follows the painter: what every straight view shows as ground goes, what is painted beside the plan of the
    front view stays as a thin piece at the depth of its neighbour."""
    v = form.v
    high, deep, wide = v.shape
    before = int((v > 0).sum())
    seen = straight_views(v)["front"]
    added = 0
    there = seen[..., 0] >= 0
    extra = (painted["front"][..., 3] > 0) & ~there
    if extra.any():
        from scipy import ndimage
        near = ndimage.distance_transform_edt(~there, return_indices=True)
        for row, column in zip(*np.nonzero(extra & (near[0] <= 6))):
            z, y, x = seen[near[1][0][row, column], near[1][1][row, column]]
            v[high - 1 - row, y:min(deep, y + 2), column] = v[z, y, x]
            added += 1
    keep = np.ones(v.shape, bool)
    for view, picture in painted.items():
        on = picture[..., 3] > 0
        if view == "front":
            keep &= on[::-1][:, None, :]
        elif view == "right":
            keep &= on[::-1][:, :, None] | (np.arange(wide) < wide // 2 if "left" in painted else False)
        elif view == "top":
            keep &= on[::-1][None]
    gone = (v > 0) & ~keep
    v[gone] = 0
    return {"added": added, "taken": int(gone.sum()), "of": before}


def skin_of(form: Form, painted: dict[str, np.ndarray], count: int) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """A colour for every face of every voxel: from the painted view that looks at it straightest, along the surface from its
    neighbours where no view sees it, and the darker material of its part inside. Returns skin, palette, normals."""
    from scipy import ndimage
    v = form.v
    full = v > 0
    normal = form_normals(v)
    pictures = dict(painted)
    if "right" not in pictures:                                                           # a thing painted from the front alone is alike all round
        side = pictures["front"]
        deep, wide = v.shape[1], side.shape[1]
        columns = np.clip(np.round((np.arange(deep) + .5) * wide / deep - .5).astype(int), 0, wide - 1)
        pictures["right"] = side[:, columns]
    for view, other in (("back", "front"), ("left", "right")):
        pictures.setdefault(view, pictures[other][:, ::-1])
    seen = straight_views(v)
    names = [n for n in FACES if n in pictures]
    colour = np.zeros((len(names), *v.shape, 3), np.uint8)
    known = np.zeros((len(names), *v.shape), bool)
    for i, name in enumerate(names):
        hit = (seen[name][..., 0] >= 0) & (pictures[name][..., 3] > 0)
        z, y, x = seen[name][hit].T
        colour[i][z, y, x], known[i][z, y, x] = pictures[name][hit][:, :3], True
    ways = np.stack([WAYS[FACES.index(n)][::-1] for n in names]).astype(np.float32)
    straight = np.where(known, np.moveaxis(normal @ ways.T, -1, 0), -9)
    best, how = straight.argmax(0), straight.max(0)
    skin = np.zeros((6, *v.shape, 3), np.uint8)
    done = np.zeros((6, *v.shape), bool)
    empty = np.pad(~full, 1, constant_values=True)
    high, deep, wide = v.shape
    base = np.zeros((*v.shape, 3), np.uint8)
    got = known.any(0)
    index = np.nonzero(got)
    base[index] = colour[(best[index], *index)]
    middles = {}
    for part in np.unique(v[full]):
        own = got & (v == part)
        middles[int(part)] = np.median(base[own], 0) if own.any() else np.array(form.colours[part], float)
        todo = (v == part) & ~got                                                         # the colour creeps along inside its own part
        if own.any() and todo.any():
            near = ndimage.distance_transform_edt(~own, return_distances=False, return_indices=True)
            base[todo] = base[near[0][todo], near[1][todo], near[2][todo]]
        elif todo.any():
            base[todo] = middles[int(part)]
    for face in range(6):
        dz, dy, dx = WAYS[face]
        outside = full & empty[1 + dz:1 + dz + high, 1 + dy:1 + dy + deep, 1 + dx:1 + dx + wide]
        place = np.nonzero(outside & (how > .74))                                         # round places follow their own direction
        skin[face][place], done[face][place] = colour[(best[place], *place)], True
        if FACES[face] in names:
            i = names.index(FACES[face])
            place = np.nonzero(outside & ~done[face] & known[i])
            skin[face][place], done[face][place] = colour[(i, *place)], True
        rest = outside & ~done[face]
        skin[face][rest] = base[rest] * (.62 if face == 5 else .86)
        inside = full & ~outside                                                          # seen only when it breaks
        torn = np.zeros((v.max() + 1, 3))
        for part, middle in middles.items():
            torn[part] = middle * .7
        skin[face][inside] = torn[v[inside]]
    every = skin[:, full].reshape(-1, 3)
    chosen = every[np.random.default_rng(2).choice(len(every), min(len(every), 9000), replace=False)]
    palette = kp.measured_palette(chosen, count) if len(np.unique(chosen, axis=0)) > count else np.unique(chosen, axis=0)
    palette = np.unique(np.round(palette).astype(np.uint8), axis=0)
    codes, back = np.unique(every, axis=0, return_inverse=True)
    lab, own = pg.to_oklab(codes), pg.to_oklab(palette)
    near = np.concatenate([((lab[i:i + 4000, None] - own[None]) ** 2).sum(-1).argmin(1) for i in range(0, len(lab), 4000)])
    numbers = np.zeros((6, *v.shape), np.uint8)
    numbers[:, full] = near[back.reshape(-1)].reshape(6, -1)
    return numbers, palette, normal


def chunks_of(v: np.ndarray, count: int, seed: int = 4) -> np.ndarray:
    """Into which piece every voxel breaks: near a seed, and rather within one part than across two."""
    places = np.argwhere(v > 0)
    parts = v[tuple(places.T)]
    rng = np.random.default_rng(seed)
    seeds, seed_parts = [], []
    share = {int(p): int((parts == p).sum()) for p in np.unique(parts)}
    total = sum(share.values())
    for part, size in sorted(share.items(), key=lambda item: -item[1]):
        own = places[parts == part]
        want = max(1 if size > 60 else 0, round(count * size / total))
        first = own[rng.integers(len(own))] if want else None
        chosen = [] if first is None else [first]
        while len(chosen) < want:                                                        # each next one far from those before
            gap = np.min([((own - c) ** 2).sum(1) for c in chosen], 0).astype(float)
            chosen.append(own[rng.choice(len(own), p=gap ** 1.2 / (gap ** 1.2).sum())])
        seeds += chosen
        seed_parts += [part] * len(chosen)
    if not seeds:
        seeds, seed_parts = [places.mean(0)], [int(parts[0])]
    size = float(max(v.shape))
    cost = np.stack([((places - s) ** 2 * np.array([.6, 1, 1])).sum(1) + (parts != p) * (.25 * size) ** 2 for s, p in zip(np.array(seeds, float), seed_parts)])
    out = np.zeros(v.shape, np.uint8)
    out[tuple(places.T)] = cost.argmin(0) + 1
    return joined(out)


def joined(chunk: np.ndarray, least: int = 40) -> np.ndarray:
    """No piece in two places: what hangs apart from its piece goes to the piece it touches most, or is one of its own."""
    from scipy import ndimage
    out, last = chunk.copy(), int(chunk.max())
    for number in range(1, last + 1):
        label, count = ndimage.label(out == number, np.ones((3, 3, 3)))
        if count < 2:
            continue
        size = np.bincount(label.ravel())
        for part in np.argsort(-size[1:])[1:] + 1:
            own = label == part
            beside = out[ndimage.binary_dilation(own, np.ones((3, 3, 3))) & ~own]
            beside = beside[(beside > 0) & (beside != number)]
            if len(beside):
                out[own] = np.bincount(beside).argmax()
            elif size[part] >= least and last < 255:
                last += 1
                out[own] = last
    return out


def cmd_read(o: argparse.Namespace) -> dict:
    from scipy import ndimage
    ask = forge_core.read_json(o.ask / "ask.json", strict=True)
    if ask.get("schema") != ASK_SCHEMA:
        raise ValueError(f"{o.ask} is not a folder of solid_forms.py ask")
    with Image.open(o.painting) as opened:
        picture = opened.convert("RGB")
    size = tuple(ask["size"])
    if abs(picture.width / picture.height - size[0] / size[1]) > .02 * size[0] / size[1]:
        raise ValueError(f"the painting is {picture.width} x {picture.height}, another shape than the {size[0]} x {size[1]} asked for; paint it again")
    if picture.size != size:
        picture = picture.resize(size, Image.Resampling.NEAREST)
    pixels = np.array(picture)
    if kp.ground_key(pixels) != ask["key"]:
        raise ValueError(f"the painting does not stand on {ask['key']}; paint it again")
    given = {form.name: form for form in (Form(path) for path in o.form)} if o.form else {}
    warnings, facts, solids = [], {}, []
    for name, reference in ask["forms"].items():
        form = given.get(name) or Form((o.ask.parent / reference["path"]).resolve())
        if form.name not in given and forge_core.sha256_file(form.path) != reference["sha256"]:
            raise ValueError(f"{form.path.name} has changed since it was asked for; ask again")
        seen = straight_views(form.v)
        painted, covers = {}, {}
        for spot in ask["views"]:
            if spot["form"] == name:
                plan = plan_view(form, spot["view"], seen[spot["view"]])
                painted[spot["view"]], covers[spot["view"]] = painted_view(pixels, spot, ask["cell"], ask["key"], plan)
        for view, share in covers.items():
            if share < .86:
                warnings.append(f"{name}, {view}: only {share:.0%} of the painted outline lies on the plan; look whether the painter moved or changed it")
        changed = follow(form, painted)
        if changed["taken"] > .12 * changed["of"]:
            warnings.append(f"{name}: the painting takes {changed['taken'] / changed['of']:.0%} of the form away; the views do not agree with each other")
        if not form.v.any():
            raise ValueError(f"{name}: nothing is left of the form; the painting shows something else")
        hollow = int(form.plan.get("shell") or 0)
        if hollow:
            core = ndimage.binary_erosion(np.pad(form.v > 0, 1), iterations=hollow)[1:-1, 1:-1, 1:-1]
            form.v[core] = 0
        skin, palette, normal = skin_of(form, painted, o.colors)
        glow = np.zeros(256, bool)
        for part in form.glow:
            glow[form.names.index(part)] = True
        solid = Solid(name, form.v, skin, palette, normal, level_faces(form.v), chunks_of(form.v, int(form.plan.get("pieces") or 12)), glow, str(form.plan["look"]))
        solids.append(solid)
        facts[name] = {"covers": {k: round(c, 3) for k, c in covers.items()}, "colors": len(palette), "pieces": int(solid.chunk.max()), **changed}
    with forge_core.staged_output(o.output_dir, prefix=".solid-") as folder:
        for solid in solids:
            save_solid(solid, folder / f"{solid.name}.npz")
            pictures, extent, _ = sides(solid, 8, o.ground)
            in_rows([paper(p["lit"], max(1, min(5, 460 // max(extent)))) for p in pictures], 4).save(folder / f"{solid.name}.png")
        forge_core.write_json(folder / "solids.json", {
            "schema": SOLID_SCHEMA, "tool": TOOL, "painting": forge_core.file_ref(o.painting, o.output_dir.parent), "solids": facts,
            "qa": {"status": "warn" if warnings else "pass", "warnings": warnings, "notProven": NOT_PROVEN}})
    names = " ".join(kp.place(o.output_dir / f"{solid.name}.npz") for solid in solids)
    return {"status": "warn" if warnings else "ok", "outputDir": o.output_dir.as_posix(), "solids": facts, "warnings": warnings,
            "next": f"look at {', '.join(solid.name + '.png' for solid in solids)}; then {kp.call('solid_forms.py')} page --solid {names} --output-dir <a new folder>, or turn, slices, break for one of them"}


def save_solid(solid: Solid, path: Path) -> None:
    np.savez_compressed(path, name=np.array(solid.name), v=solid.v, skin=solid.skin, palette=solid.palette, normal=np.round(solid.normal * 127).astype(np.int8),
                        chunk=solid.chunk, glow=solid.glow, look=np.array(solid.look))


def load_solid(path: Path) -> Solid:
    try:
        with np.load(path, allow_pickle=False) as data:
            normal = data["normal"].astype(np.float32)
            normal /= np.linalg.norm(normal, axis=-1, keepdims=True) + 1e-9
            return Solid(str(data["name"]), data["v"], data["skin"], data["palette"], normal, level_faces(data["v"]), data["chunk"], data["glow"], str(data["look"]))
    except (KeyError, ValueError, OSError) as error:
        raise ValueError(f"{path} is no solid of solid_forms.py read ({error})") from None


# ------------------------------------------------------------------ turn, slices, break
def cmd_turn(o: argparse.Namespace) -> dict:
    solid = load_solid(o.solid)
    pictures, size, foot = sides(solid, o.count, o.ground, not o.no_outline)
    anchor = [round(foot[0]), round(foot[1])]
    columns = min(o.count, max(1, 4096 // size[0]), 8)
    rows = -(-o.count // columns)
    with forge_core.staged_output(o.output_dir, prefix=".solid-") as folder:
        (folder / "frames").mkdir()
        files = []
        for index, picture in enumerate(pictures):
            files.append(f"frames/{solid.name}_{index:03d}.png")
            Image.fromarray(picture[o.light], "RGBA").save(folder / files[-1])
        for name in ("flat", "lit", "normal"):
            sheet = np.zeros((rows * size[1], columns * size[0], 4), np.uint8)
            for index, picture in enumerate(pictures):
                y, x = index // columns * size[1], index % columns * size[0]
                sheet[y:y + size[1], x:x + size[0]] = picture[name]
            Image.fromarray(sheet, "RGBA").save(folder / f"{name}.png")
        zoom = max(1, min(5, 480 // max(size)))
        shown = [paper(p["lit"], zoom) for p in pictures]
        shown[0].save(folder / "look.webp", save_all=True, append_images=shown[1:], duration=round(4000 / o.count), loop=0, lossless=True)
        forge_core.write_json(folder / "turn.json", {
            "schema": TURN_SCHEMA, "tool": TOOL, "name": solid.name, "count": o.count, "frameSize": list(size), "columns": columns, "rows": rows,
            "anchor": anchor, "degreesPerFrame": round(360 / o.count, 4), "ground": o.ground, "sheets": {"flat": "flat.png", "lit": "lit.png", "normal": "normal.png"},
            "turns": "frame i shows the thing turned by i x degreesPerFrame about its upright axis, seen from above against the clock",
            "normals": "red = right, green = up, blue = toward the viewer", "qa": {"status": "pass", "warnings": [], "notProven": NOT_PROVEN}})
        forge_core.write_json(folder / "clips.json", {
            "schema": CLIPS_SCHEMA, "frames": files, "anchor_px": anchor, "sampling": "nearest", "pixel_art": True, "art_source": "mixed",
            "clips": {"turn": {"frames": list(range(o.count)), "ticks": max(1, round(240 / o.count)), "loop_policy": "cycle"}}})
    return {"status": "ok", "outputDir": o.output_dir.as_posix(), "name": solid.name, "count": o.count, "frameSize": list(size), "anchor": anchor, "warnings": []}


def cmd_slices(o: argparse.Namespace) -> dict:
    """Every layer of the solid seen from above; what stands at its edge has the colour of the wall there."""
    solid = load_solid(o.solid)
    v = solid.v
    high, deep, wide = v.shape
    empty = np.pad(v == 0, 1, constant_values=True)
    layers = np.zeros((high, deep, wide, 4), np.uint8)
    score = np.full(v.shape, -9.)
    for face in (4, 0, 1, 2, 3):
        dz, dy, dx = WAYS[face]
        outside = (v > 0) & empty[1 + dz:1 + dz + high, 1 + dy:1 + dy + deep, 1 + dx:1 + dx + wide]
        fits = np.where(outside, solid.normal @ WAYS[face][::-1].astype(np.float32) + (.5 if face == 4 else 0), -9)
        better = outside & (fits > score)
        layers[better, :3], layers[better, 3] = solid.palette[solid.skin[face][better]], 255
        score = np.where(better, fits, score)
    inner = (v > 0) & (layers[..., 3] == 0)
    layers[inner, :3], layers[inner, 3] = solid.palette[solid.skin[4][inner]], 255
    layers = layers[:, ::-1]                                                              # away from us is up in the picture
    with forge_core.staged_output(o.output_dir, prefix=".solid-") as folder:
        Image.fromarray(layers.reshape(high * deep, wide, 4), "RGBA").save(folder / "slices.png")
        forge_core.write_json(folder / "slices.json", {
            "schema": SLICES_SCHEMA, "tool": TOOL, "name": solid.name, "slice": [wide, deep], "count": high, "file": "slices.png",
            "order": "one slice under the other, the lowest layer of the thing first", "dotsPerSlice": 1})
    return {"status": "ok", "outputDir": o.output_dir.as_posix(), "name": solid.name, "slice": [wide, deep], "count": high, "warnings": []}


def _one_piece(job: tuple) -> tuple[list[dict[str, np.ndarray]], list[float], int]:
    """A piece from `count` sides, the place of its middle in the whole thing, and the size of its frame."""
    solid, number, count, ground = job
    own = solid.chunk == number
    where = np.argwhere(own)
    low, top = where.min(0), where.max(0) + 1
    cut = tuple(slice(a, b) for a, b in zip(low, top))
    v = np.where(own[cut], solid.v[cut], 0).astype(np.uint8)
    part = solid._replace(v=v, skin=solid.skin[(slice(None), *cut)], normal=solid.normal[cut], level=solid.level[cut], chunk=solid.chunk[cut])
    middle = (np.array(v.shape[::-1])) / 2
    reach = math.ceil(np.linalg.norm(np.array(v.shape)) / 2) + 2
    size = 2 * reach, 2 * reach
    seen = [views_of(part, 2 * math.pi * i / count, ground, size, (reach, reach), v=v, middle=middle, line=False) for i in range(count)]
    high, deep, wide = solid.v.shape
    place = [float(low[2] + middle[0] - wide / 2), float(low[1] + middle[1] - deep / 2), float(low[0] + middle[2])]
    return seen, place, 2 * reach


def broken(solid: Solid, count: int, ground: float) -> list[tuple]:
    numbers = [int(n) for n in np.unique(solid.chunk[solid.chunk > 0]) if (solid.chunk == n).sum() >= 12]
    with forge_core.worker_pool(min(8, len(numbers))) as pool:
        return list(pool.map(_one_piece, [(solid, n, count, ground) for n in numbers]))


def cmd_break(o: argparse.Namespace) -> dict:
    solid = load_solid(o.solid)
    pieces = broken(solid, o.count, o.ground)
    records = []
    with forge_core.staged_output(o.output_dir, prefix=".solid-") as folder:
        for index, (seen, place, size) in enumerate(pieces):
            for name, what in (("", o.light), ("_normal", "normal")):
                Image.fromarray(np.concatenate([picture[what] for picture in seen], 1), "RGBA").save(folder / f"piece_{index:02d}{name}.png")
            records.append({"file": f"piece_{index:02d}.png", "normal": f"piece_{index:02d}_normal.png", "frameSize": [size, size], "place": [round(v, 1) for v in place]})
        forge_core.write_json(folder / "pieces.json", {
            "schema": PIECES_SCHEMA, "tool": TOOL, "name": solid.name, "turns": o.count, "ground": o.ground, "pieces": records,
            "place": "x right, y away, z up in dots from the thing's middle on the ground to the middle of the piece, when the thing is not turned; "
                     "every file shows the piece from `turns` sides, its middle in the middle of the frame"})
        in_rows([paper(np.concatenate([picture["lit"] for picture in seen], 1), 2) for seen, *_ in pieces], 2).save(folder / "look.png")
    return {"status": "ok", "outputDir": o.output_dir.as_posix(), "name": solid.name, "pieces": len(records), "turns": o.count, "warnings": []}


# ------------------------------------------------------------------ page
def _data(array: np.ndarray) -> str:
    memory = io.BytesIO()
    Image.fromarray(array, "RGBA").save(memory, "PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(memory.getvalue()).decode("ascii")


def _sheet(pictures: Sequence[dict[str, np.ndarray]], columns: int) -> dict:
    """The same sides as flat colours and as normals; not one long strip, because phones refuse very wide pictures."""
    high, wide = pictures[0]["flat"].shape[:2]
    out = {}
    for what in ("flat", "normal"):
        sheet = np.zeros((-(-len(pictures) // columns) * high, columns * wide, 4), np.uint8)
        for index, picture in enumerate(pictures):
            y, x = index // columns * high, index % columns * wide
            sheet[y:y + high, x:x + wide] = picture[what]
        out[what] = _data(sheet)
    return {**out, "columns": columns, "count": len(pictures)}


def cmd_page(o: argparse.Namespace) -> dict:
    things = []
    for path in o.solid:
        solid = load_solid(path)
        pictures, size, foot = sides(solid, o.count, o.ground)
        stands = np.argwhere(solid.v[:max(3, len(solid.v) // 6)].any(0)) + .5 - np.array(solid.v.shape[1:]) / 2
        things.append({
            "name": solid.name, "size": list(size), "foot": [round(foot[0]), round(foot[1])], "ground": o.ground, "tall": len(solid.v),
            "round": round(float(np.hypot(*stands.T).max()) + 3), **_sheet(pictures, max(1, min(8, 2048 // size[0]))),
            "pieces": [{"size": [frame, frame], "place": [round(v, 1) for v in place], **_sheet(seen, 8)} for seen, place, frame in broken(solid, 8, o.ground)]})
    template = (Path(__file__).resolve().parent.parent / "assets" / "solid-page.html").read_text(encoding="utf-8")
    title = html.escape(o.title or ", ".join(t["name"] for t in things), quote=False)
    page = template.replace("{{title}}", title).replace("/*THINGS*/[]", json.dumps(things).replace("</", "<\\/"))
    with forge_core.staged_output(o.output_dir, prefix=".solid-") as folder:
        (folder / "index.html").write_text(page, encoding="utf-8", newline="\n")
    return {"status": "ok", "outputDir": o.output_dir.as_posix(), "things": [t["name"] for t in things], "bytes": len(page), "warnings": []}


# ------------------------------------------------------------------ command line
def _size(text: str) -> tuple[int, int]:
    wide, _, high = text.partition("x")
    if not (wide.isdigit() and high.isdigit() and 256 <= int(wide) <= 4096 and 256 <= int(high) <= 4096):
        raise argparse.ArgumentTypeError("a size is WIDTHxHEIGHT, as 1536x1024")
    return int(wide), int(high)


def _share(text: str) -> float:
    value = float(text)
    if not .2 <= value <= 1:
        raise argparse.ArgumentTypeError("--ground is .2 (nearly from the side) to 1 (nearly from above)")
    return value


def _cli(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="solid_forms.py", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    sub = commands.add_parser("show", help="the bare form from eight sides")
    sub.add_argument("--form", type=Path, nargs=1, required=True)
    sub.set_defaults(run=cmd_show)
    sub = commands.add_parser("ask", help="straight views of the forms for the painter")
    sub.add_argument("--form", type=Path, nargs="+", action="extend", required=True)
    sub.add_argument("--style", help="one or two sentences on the look of the game")
    sub.add_argument("--look", type=Path, help="a picture whose look the painter follows, as a finished sprite of the game")
    sub.add_argument("--wrong", nargs="+", action="extend", help="when it is painted once more: what was wrong, and how it has to be; one text a fault")
    sub.add_argument("--key", choices=list(kp.KEYS))
    sub.add_argument("--size", type=_size, default=SHEET, help="points of the painting (default 1536x1024)")
    sub.set_defaults(run=cmd_ask)
    sub = commands.add_parser("read", help="the painting back onto the forms")
    sub.add_argument("--ask", type=Path, required=True)
    sub.add_argument("--painting", type=Path, required=True)
    sub.add_argument("--form", type=Path, nargs="+", action="extend", help="the forms, when they are no longer where they were asked from")
    sub.add_argument("--colors", type=int, default=40, help="colours of a thing at most (default 40)")
    sub.set_defaults(run=cmd_read)
    sub = commands.add_parser("turn", help="a solid from N sides")
    sub.add_argument("--solid", type=Path, required=True)
    sub.add_argument("--count", type=int, default=32, help="sides (default 32)")
    sub.add_argument("--light", choices=["lit", "flat"], default="lit", help="what frames/ holds: lit by a lamp, or flat for an engine with its own lights")
    sub.add_argument("--no-outline", action="store_true")
    sub.set_defaults(run=cmd_turn)
    sub = commands.add_parser("slices", help="a solid as horizontal slices")
    sub.add_argument("--solid", type=Path, required=True)
    sub.set_defaults(run=cmd_slices)
    sub = commands.add_parser("break", help="the pieces of a solid")
    sub.add_argument("--solid", type=Path, required=True)
    sub.add_argument("--count", type=int, default=8, help="sides of every piece (default 8)")
    sub.add_argument("--light", choices=["lit", "flat"], default="lit", help="lit by a lamp, or flat for an engine with its own lights")
    sub.set_defaults(run=cmd_break)
    sub = commands.add_parser("page", help="one HTML file to turn, light and break the things")
    sub.add_argument("--solid", type=Path, nargs="+", action="extend", required=True)
    sub.add_argument("--count", type=int, default=32, help="sides (default 32)")
    sub.add_argument("--title", help="title of the page (default: the names of the things)")
    sub.set_defaults(run=cmd_page)
    for name, sub in commands.choices.items():
        if name not in ("ask", "slices"):
            sub.add_argument("--ground", type=_share, default=.62, help="dots of the picture for one dot of depth (default .62)")
        sub.add_argument("--output-dir", type=Path, required=True, help="a new folder")
    args = parser.parse_args(argv)
    if getattr(args, "count", 8) not in range(1, 129) or getattr(args, "colors", 40) not in range(4, 257):
        parser.error("--count is 1 to 128, --colors 4 to 256")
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

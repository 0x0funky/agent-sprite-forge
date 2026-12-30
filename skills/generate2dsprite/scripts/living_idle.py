#!/usr/bin/env python3
"""An idle in which the whole body breathes: painted drawings, and on them the parts of the finished sprite that must stay as they are.

A painter draws a breath well: knees, hips, chest, shoulders and arms together. What no painter does is to draw one face, or one
crack in a stone, twice the same: it flickers. So the body comes from the painted drawings of a move (painted_motion.py), and what
has to stay itself, the head, the feet that stand, is laid on from the finished sprite, dot by dot, where the painter has put it.
Loose ends follow later and swing in a time of their own; lids fall. A figure of stiff pieces (stone, armour, a machine) keeps all
its own dots: there the painted drawings only say where every piece goes, and it travels there one dot at a time.

  parts    the parts of the file as they are understood, each in a colour, with a ruler (parts.png); base.png: the sprite
           without its loose ends, for the painter; ends.png: what swings, in all its drawings
  join     painted sets and parts -> one living set: clean/, motion.json, clips.json, look.webp
  measure  how much of a set moves, from top to bottom (any folder with motion.json and clean/)

The file of parts (paths relative to it; everything counts in dots from the upper left corner of the sprite's file):
  {"sprite": "hero.png",
   "sets": {"breath": "set-breath", "act": "set-act"},
   "course": "breath breath breath act",
   "parts": {
     "scarf": {"area": [[31, 40], [60, 36], [60, 60], [31, 56]], "hangs": "head", "root": [33, 42], "late": 14,
               "beat": 112, "sway": {"swing": 2, "way": [0.2, 1]}, "behind": true},
     "boots": {"area": [[6, 93, 28, 101], [36, 93, 60, 101]], "still": true},
     "head":  {"area": [8, 0, 50, 39], "beat": 128, "sway": {"tips": {"area": [[33, 18], [47, 18], [47, 40]], "root": [30, 28], "swing": 1.5}}}},
   "lids": {"half": [{"put": ...}], "shut": [{"put": ...}], "at": [100, 268, 281]}}

"sets" are folders painted_motion.py join (or hands) wrote; "course" is the order in which they are played, the loop. "parts" stand
from back to front; a dot that two of them claim belongs to the later one. "area" is a box, a polygon, or a list of them; "colors"
takes only these colours of it and the dark line round them, "without" leaves an area out.

  found    is the usual part: join looks for its dots in every painted drawing and lays them there. What the painter drew in its
           place goes.
  "still"  it stays where it is in the sprite: feet that stand. The leg above each of them leans until it meets it.
  "shown": false  it is only looked for and the painter's drawing is shown: a hip, so that a tail has something to hang on.
  "hangs"  a loose end that is no longer in the painted drawings (the painter worked from base.png): it hangs by its "root" on the
           part named here; "late" is how many ticks its far end needs to follow.
  "sway"   parts as key_poses.py sway takes them ("area", "root", "swing", "wave", "way", "lick" ...), or only "swing" and the
           rest for the whole part round its "root"; "beat" is about how many ticks one swing lasts (join rounds it so that it
           closes with the loop).
  "from"   instead of "sway": a set (of painted_motion.py or of a clip) in which this loose end moves; it is cut out of every
           drawing there by the same "area" and "colors". One round lasts as long as there, or "beat" ticks.
  "in"     ["breath"]: the sets in which it is laid on; in the others the painter's drawing is shown (a paw that is lifted there,
           or that another one passes). Without it: all sets; a piece with "seeds" that does not stay: the sets of "carry".
  "behind" it lies behind the painted body.  "rests": [x, y] this end stays on the ground, the rest of the part turns about it.
"lids" are edits as pixel_edit.py takes them, made on the finished sprite; "at" are the ticks at which they fall.

For a figure of stiff pieces: "carry": ["breath"] names the sets of which only the places are taken. Then every dot belongs to a
piece: "seeds" instead of "area" are points [x, y] and strokes [[x, y], [x, y]] typed on it, and it spreads from there up to the
dark lines. "amount": 0.6 makes the painter's movement smaller, "inside": {"tones": ["#17121c", "#1f6fe6", "#4fd2ff"], "heart":
[93, 89], "reach": 70} is what shows through the gaps when the figure is full of breath, brightest at the heart, "of" names the
parts beside whose gaps it shines. A gap is filled only where a piece lay before. A drawing with more than 20 ticks is held.

"every" is how many ticks a drawing of the new set lasts, 3 if nothing is said; drawings that are alike become one. Every verb
writes a new --output-dir (measure only if you give one) and prints one ASCII JSON line; errors print "error: ..." and exit 1.
"""
from __future__ import annotations

import argparse
import colorsys
import json
import math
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
import painted_motion as pm  # noqa: E402
import pixel_edit  # noqa: E402

TOOL = {"name": "living_idle", "version": forge_core.FORGE_PACKAGE_VERSION}
EIGHT = np.ones((3, 3))
PHASES = 16                     # drawings of one swing of a loose end
HELD = 20                       # a drawing with more ticks is held: a carried figure stands still in it
FAR = 90.                       # two dots that differ by more count as simply different
NOT_PROVEN = [
    "That it looks alive: play look.webp at the game's size and speed, beside the sprite as it stood before.",
    "That nothing is torn: look at every distinct drawing enlarged, the neck, the wrists and the ankles first.",
    "That the figure stays itself: the face, the hands and what it holds, from the first drawing to the last.",
]


def solid(rgba: np.ndarray) -> np.ndarray:
    return rgba[..., 3] > 0


def grown(mask: np.ndarray, by: int = 1) -> np.ndarray:
    from scipy import ndimage
    return ndimage.binary_dilation(mask, EIGHT, iterations=by) if by > 0 else mask


def shifted(page: np.ndarray, dx: int, dy: int) -> np.ndarray:
    """A picture or a mask moved by whole dots; what leaves the canvas is gone."""
    out = np.zeros_like(page)
    high, wide = page.shape[:2]
    if abs(dx) < wide and abs(dy) < high:
        out[max(0, dy):high + min(0, dy), max(0, dx):wide + min(0, dx)] = page[max(0, -dy):high + min(0, -dy), max(0, -dx):wide + min(0, -dx)]
    return out


def lay(page: np.ndarray, piece: np.ndarray) -> None:
    there = solid(piece)
    page[there] = piece[there]


def areas_of(given: Any) -> list:
    """A box, a polygon, or a list of them."""
    if isinstance(given, (list, tuple)) and given and all(isinstance(a, (list, tuple)) and a and (isinstance(a[0], (list, tuple)) or len(a) == 4) for a in given):
        return list(given)
    return [given]


def dark_from(sprite: np.ndarray) -> float:
    """Up to which brightness a dot of this sprite belongs to its dark line."""
    line = pg.outline_colour(sprite)
    return float(np.clip(pixel_edit.brightness(np.array([line]))[0] + 26, 40, 72)) if line is not None else 48.


# ------------------------------------------------------------------ the pieces between the dark lines
NEXT_TO_A_LINE = 4                                                                       # so many dots from a light dot a dark one is still the line round it


def flooded(sprite: np.ndarray, seeds: dict[int, list], taken: np.ndarray, names: list[str]) -> np.ndarray:
    """Every dot's piece: each one spreads from the points typed on it over its light dots; a dot of a dark line goes with the light dot
    next to it, so that neighbours meet on the line. The dots of a stroke that lie on a line do not count: from there a piece would run
    along all the lines of the figure. What is `taken` by an area stays what it is, and no piece spreads from it."""
    from scipy import ndimage
    there, light, free = solid(sprite), pixel_edit.brightness(sprite), taken == 0
    dark = there & free & (light <= dark_from(sprite))
    face = there & free & ~dark
    most = max(max(seeds), int(taken.max())) + 1
    marks = np.where(there & free, 0, most).astype(np.int32)
    for number, strokes in seeds.items():
        page = Image.new("L", (sprite.shape[1], sprite.shape[0]), 0)
        pen = ImageDraw.Draw(page)
        for stroke in strokes:
            points = [tuple(float(v) for v in point) for point in (stroke if isinstance(stroke[0], (list, tuple)) else [stroke])]
            pen.line(points, fill=1, width=1) if len(points) > 1 else pen.point(points, fill=1)
        own = (np.array(page) > 0) & face
        if not own.any():
            raise ValueError(f"part {names[number - 1]}: its \"seeds\" lie on a dark line, on another part's area or beside the sprite; type them on the light dots of the piece, or name the \"area\" of a piece that is dark all over")
        marks[own] = number
    height = np.clip(255 - light * 1.4, 0, 254)
    height[~face] = 255
    lab = ndimage.watershed_ift(height.astype(np.uint8), marks, EIGHT)
    lab[~there | (lab >= most) | (lab < 0)] = 0
    far, (row, column) = ndimage.distance_transform_edt(~face, return_indices=True)
    line = dark & (far <= NEXT_TO_A_LINE)
    lab[line] = lab[row, column][line]
    crumbs = np.zeros(there.shape, bool)                                                 # light specks shut in by lines, which the flood reached along a line
    for number in seeds:
        islands, _ = ndimage.label(lab == number, EIGHT)
        crumbs |= (islands > 0) & ~np.isin(islands, np.unique(islands[marks == number]))
    lab[crumbs] = 0
    lab[taken > 0] = taken[taken > 0]
    lost = there & (lab == 0)
    if lost.any():
        near = ndimage.distance_transform_edt(lab == 0, return_distances=False, return_indices=True)
        lab[lost] = lab[near[0], near[1]][lost]
    return lab


def coloured(sprite: np.ndarray, lab: np.ndarray, names: dict[int, str], zoom: int) -> Image.Image:
    """The sprite with every piece in a colour of its own and its name on it."""
    grey = pixel_edit.brightness(sprite)[..., None] / 255
    tones = np.array([[54, 60, 74]] + [[int(255 * v) for v in colorsys.hsv_to_rgb(k * .381966 % 1, .5 + .3 * (k % 2), 1.)] for k in range(1, int(lab.max()) + 1)])
    page = np.where(solid(sprite)[..., None], tones[lab] * (.3 + .7 * grey), tones[0]).astype(np.uint8)
    picture = Image.fromarray(page).resize((page.shape[1] * zoom, page.shape[0] * zoom), Image.Resampling.NEAREST)
    pen = ImageDraw.Draw(picture)
    for number, name in names.items():
        rows, columns = np.nonzero(lab == number)
        if len(rows):
            inner = int(((rows - rows.mean()) ** 2 + (columns - columns.mean()) ** 2).argmin())             # on the piece itself, also when it is bent
            pen.text((columns[inner] * zoom + zoom / 2, rows[inner] * zoom + zoom / 2), name, fill=(255, 255, 255), stroke_width=2, stroke_fill=(0, 0, 0), anchor="mm")
    room, (high, wide) = 28, page.shape[:2]
    ruled = Image.new("RGB", (picture.width + room, picture.height + 14), (24, 24, 28))
    ruled.paste(picture, (room, 14))
    pen = ImageDraw.Draw(ruled)
    for x in range(0, wide, 10):
        pen.line([(room + x * zoom, 10), (room + x * zoom, 14 + (picture.height if x % 50 == 0 else 6))], fill=(150, 158, 174))
        pen.text((room + x * zoom + 2, 0), str(x), fill=(255, 255, 255))
    for y in range(0, high, 10):
        pen.line([(room - 6, 14 + y * zoom), (room + (picture.width if y % 50 == 0 else 6), 14 + y * zoom)], fill=(150, 158, 174))
        pen.text((2, 14 + y * zoom - 5), str(y), fill=(255, 255, 255))
    return ruled


def ends_of(swinging: dict[str, list[np.ndarray]]) -> Image.Image:
    """What swings, a row for every part, all its drawings side by side."""
    strips = []
    for name, pages in swinging.items():
        left, top, right, bottom = kp.box_of(np.any([solid(page) for page in pages], 0))
        strips.append((name, [page[max(0, top - 1):bottom + 1, max(0, left - 1):right + 1] for page in pages]))
    zoom = max(2, min(8, 1600 // max(sum(p.shape[1] + 2 for p in pages) for _, pages in strips)))
    picture = Image.new("RGB", (max(sum((p.shape[1] + 2) * zoom for p in pages) for _, pages in strips), sum(pages[0].shape[0] * zoom + 18 for _, pages in strips)), pm.PAPER)
    pen, y = ImageDraw.Draw(picture), 0
    for name, pages in strips:
        pen.text((4, y + 3), name, fill=pm.NOTE)
        for k, page in enumerate(pages):
            large = Image.fromarray(np.ascontiguousarray(page), "RGBA").resize((page.shape[1] * zoom, page.shape[0] * zoom), Image.Resampling.NEAREST)
            picture.paste(large, (k * (page.shape[1] + 2) * zoom, y + 18), large)
        y += pages[0].shape[0] * zoom + 18
    return picture


# ------------------------------------------------------------------ where a part lies in a painted drawing
def features(rgba: np.ndarray, dark: float) -> np.ndarray:
    """What a dot looks like, a little softened, because a painter draws every crack a little different: hue, light, dark line, figure."""
    from scipy import ndimage
    there = solid(rgba).astype(float)
    colour, light = rgba[..., :3].astype(float), pixel_edit.brightness(rgba)
    weight = ndimage.gaussian_filter(there, .8) + 1e-3

    def soft(values: np.ndarray) -> np.ndarray:
        return ndimage.gaussian_filter(values * there, .8) / weight
    line = ndimage.gaussian_filter(((light <= dark) & (there > 0)).astype(float), .8)
    return np.stack([soft(colour[..., 0] - colour[..., 1]), soft(colour[..., 2] - colour[..., 1]), .8 * soft(light), 140 * line, 160 * there], -1).astype(np.float32)


def slide(looks: np.ndarray, mask: np.ndarray, field: np.ndarray, across: Sequence[int], down: Sequence[int], most: int = 600) -> np.ndarray:
    """How badly the dots of a part fit a painted drawing at every offset: one row for every dy of `down`, one column for every dx."""
    rows, columns = np.nonzero(mask)
    if len(rows) > most:
        some = np.linspace(0, len(rows) - 1, most).astype(int)
        rows, columns = rows[some], columns[some]
    values, high, wide = looks[rows, columns][:, None], field.shape[0], field.shape[1]
    room = np.pad(field, ((1, 1), (1, 1), (0, 0)))
    x = np.clip(columns[:, None] + np.asarray(across) + 1, 0, wide + 1)
    out = np.empty((len(down), len(across)), np.float32)
    for index, dy in enumerate(down):
        y = np.clip(rows + dy + 1, 0, high + 1)
        out[index] = np.minimum(np.abs(room[y[:, None], x] - values), FAR).mean((0, 2))
    return out


def widely(looks: np.ndarray, mask: np.ndarray, field: np.ndarray, reach: Sequence[int]) -> tuple[int, int, float, float]:
    """The place of one part, looked for far round: first every second dot, then closely round the best few. Returns dx, dy, how badly
    it fits there and how much worse the best other place is."""
    across, down = np.arange(-reach[0], reach[0] + 1, 2), np.arange(-reach[1], reach[1] + 1, 2)
    rough = slide(looks, mask, field, across, down, 300)
    best: dict[tuple[int, int], float] = {}
    for at in np.argsort(rough, None)[:6]:
        i, j = np.unravel_index(at, rough.shape)
        fine_x, fine_y = across[j] + np.arange(-2, 3), down[i] + np.arange(-2, 3)
        fine = slide(looks, mask, field, fine_x, fine_y)
        best |= {(int(x), int(y)): float(fine[b, a]) for b, y in enumerate(fine_y) for a, x in enumerate(fine_x)}
    (dx, dy), cost = min(best.items(), key=lambda item: (item[1], abs(item[0][0]) + abs(item[0][1])))
    apart = np.maximum(np.abs(across[None] - dx), np.abs(down[:, None] - dy)) > 5
    return dx, dy, cost, float(rough[apart].min() - cost) if apart.any() else 0.


def together(costs: np.ndarray, sides: np.ndarray, reach: Sequence[int], pull: float, rounds: int = 12) -> np.ndarray:
    """The places of all pieces of one drawing: each where it fits, but not away from the pieces it touches. A piece that turned or is
    half hidden goes with its neighbours. costs = [piece][dy][dx], sides = how much of a piece's border is shared with each other one."""
    count, high, wide = costs.shape
    dy, dx = np.arange(high) - reach[1], np.arange(wide) - reach[0]
    place = np.array([np.unravel_index(costs[k].argmin(), (high, wide)) for k in range(count)]) - [reach[1], reach[0]]
    for turn in range(rounds):
        before = place.copy()
        for k in range(count):
            strain = sum(sides[k, other] * (np.abs(dy - place[other, 0])[:, None] + np.abs(dx - place[other, 1])[None]) for other in np.nonzero(sides[k])[0])
            place[k] = np.unravel_index((costs[k] + pull * strain).argmin(), (high, wide)) - np.array([reach[1], reach[0]])
        if (before == place).all():
            break
    return place[:, ::-1]


# ------------------------------------------------------------------ the file of parts
class Part(NamedTuple):
    name: str
    mask: np.ndarray            # its dots in the finished sprite, on the canvas
    pages: list                 # the part itself, one picture for every phase of its swing
    root: tuple[int, int] | None
    given: dict
    into: list | None = None    # the sets in which it is laid on, None = all
    ends: list | None = None    # after which share of a round every picture ends, None = all last the same
    round: float = 96.          # ticks of one round, if "beat" does not say it

    def says(self, field: str, usual: Any = None) -> Any:
        return self.given.get(field, usual)

    def laid(self, name: str) -> bool:
        """Is it laid on the drawings of this set, or does the painter's own show?"""
        return self.says("shown", True) and (self.into is None or name in self.into)

    def at(self, step: int, length: int) -> int:
        """Which of its pictures stands `step` of `length` into a round."""
        return step * len(self.pages) // length if self.ends is None else int(np.searchsorted(self.ends[:-1], step / length + 1e-9, "right"))


class Painted(NamedTuple):
    """A set: its drawings on the canvas, which stands when."""
    name: str
    pages: list                 # the distinct drawings
    order: list                 # which of them, one after the other
    ticks: list
    events: dict

    @property
    def length(self) -> int:
        return sum(self.ticks)


def read_set(folder: Path) -> tuple[dict, list[np.ndarray], list[int]]:
    """Any set of this skill or of pixel_motion.py: its record, its drawings, their ticks."""
    path = folder / "motion.json"
    if not path.is_file():
        raise ValueError(f"no motion.json in {folder.as_posix()}: a set is a folder that painted_motion.py join or hands wrote")
    record = forge_core.read_json(path, strict=True)
    frames = [pixel_edit.load_cells(file) for file in sorted((folder / "clean").glob("*.png"))]
    if not frames or not isinstance(record.get("anchor"), list):
        raise ValueError(f"{folder.as_posix()}: no drawings in clean/, or no \"anchor\" in motion.json")
    ticks = record.get("ticks")
    if not ticks:
        edges = np.rint(np.cumsum([0] + list(record.get("durationsMs") or [])) / pm.TICK_MS).astype(int)
        ticks = np.diff(edges).tolist()
    if len(ticks) != len(frames):
        raise ValueError(f"{folder.as_posix()}: {len(frames)} drawings, but times for {len(ticks)}")
    if not all(isinstance(t, (int, float)) and not isinstance(t, bool) and float(t).is_integer() and t >= 1 for t in ticks):
        raise ValueError(f"{folder.as_posix()}: every drawing lasts a whole number of ticks, 1 or more: {ticks}")
    return record, frames, [int(t) for t in ticks]


class Idle:
    """The finished sprite on a canvas with room, its parts, and the painted sets on the same canvas."""

    def __init__(self, path: Path, sets: bool = True):
        self.path, self.base = path, path.parent
        plan = forge_core.read_json(path, strict=True)
        if not isinstance(plan, dict) or not isinstance(plan.get("sprite"), str) or not isinstance(plan.get("parts"), dict) or not plan["parts"]:
            raise ValueError(f"{path.name}: needs \"sprite\" and \"parts\"")
        self.plan, self.file = plan, pixel_edit.load_cells(self.base / plan["sprite"])
        if not solid(self.file).any():
            raise ValueError(f"{plan['sprite']} is empty")
        left, top, right, bottom = kp.box_of(solid(self.file))
        self.rows, self.wide, self.dark = bottom - top, right - left, dark_from(self.file)
        middle = left + int(round(kp.foot_middle(solid(self.file[top:bottom, left:right]))))
        read = {}
        if sets:
            named = plan.get("sets")
            if not isinstance(named, dict) or not named:
                raise ValueError(f"{path.name}: needs \"sets\", the painted moves: {{\"breath\": \"set-breath\"}}")
            read = {name: read_set(self.base / str(folder)) for name, folder in named.items()}
        room = max(12, round(.14 * self.rows))
        west = [middle] + [math.ceil(r["anchor"][0]) for r, _, _ in read.values()]
        east = [self.file.shape[1] - middle] + [f[0].shape[1] - int(r["anchor"][0]) for r, f, _ in read.values()]
        north = [bottom] + [math.ceil(r["anchor"][1]) for r, _, _ in read.values()]
        south = [self.file.shape[0] - bottom] + [f[0].shape[0] - int(r["anchor"][1]) for r, f, _ in read.values()]
        self.anchor = [max(west) + room, max(north) + room]                              # the middle of the feet, and the first row under them
        self.size = (self.anchor[1] + max(max(south), 0) + 4, self.anchor[0] + max(east) + room)
        self.corner = (self.anchor[0] - middle, self.anchor[1] - bottom)                 # where the file's own upper left corner lies
        self.page = self.placed(self.file, *self.corner)
        self.labels = np.zeros(self.size, int)
        self.parts = self._parts()
        self.sets = {name: self._painted(name, *what) for name, what in read.items()}
        self.carry = list(plan.get("carry") or [])
        if set(self.carry) - set(self.sets) and sets:
            raise ValueError(f"\"carry\" names sets: {', '.join(self.sets)}")
        self.looks = features(self.page, self.dark)

    def placed(self, rgba: np.ndarray, x: int, y: int) -> np.ndarray:
        page = np.zeros((*self.size, 4), np.uint8)
        rows, columns = np.nonzero(solid(rgba))
        inside = (rows + y >= 0) & (rows + y < self.size[0]) & (columns + x >= 0) & (columns + x < self.size[1])
        page[rows[inside] + y, columns[inside] + x] = rgba[rows[inside], columns[inside]]
        return page

    def _painted(self, name: str, record: dict, frames: list, ticks: list) -> Painted:
        x, y = self.anchor[0] - int(round(record["anchor"][0])), self.anchor[1] - int(round(record["anchor"][1]))
        pages, order, known = [], [], {}
        for frame in frames:
            key = frame.tobytes()
            if key not in known:
                known[key] = len(pages)
                pages.append(self.placed(frame, x, y))
            order.append(known[key])
        return Painted(name, pages, order, ticks, dict(record.get("events") or {}))

    def on_canvas(self, area: Any) -> Any:
        return pm.moved(area, *self.corner)

    def _mask(self, name: str, given: dict, picture: np.ndarray | None = None) -> np.ndarray:
        """The dots of a part, in the sprite's file or in another picture of the same size."""
        picture = self.file if picture is None else picture
        shape, mask = picture.shape, np.zeros(picture.shape[:2], bool)
        for area in areas_of(given["area"]):
            mask |= pixel_edit.inside(shape, area)
        mask &= solid(picture)
        if given.get("colors"):
            chosen = mask & pixel_edit.of_colours(picture, given["colors"])
            mask = chosen | (mask & grown(chosen) & (pixel_edit.brightness(picture) <= self.dark))
        for area in areas_of(given["without"]) if "without" in given else []:
            mask &= ~pixel_edit.inside(shape, area)
        if mask.any() and (given.get("colors") or given.get("hangs")):                   # crumbs of dark line that nothing else holds go with it
            from scipy import ndimage
            rest = solid(picture) & ~mask
            label, count = ndimage.label(rest, EIGHT)
            size = np.bincount(label.ravel(), minlength=count + 1)
            light = np.bincount(label.ravel(), (pixel_edit.brightness(picture) > self.dark).ravel(), minlength=count + 1)
            crumbs = [k for k in np.unique(label[grown(mask) & rest]) if size[k] < 5 or (not light[k] and size[k] <= .1 * mask.sum() + 9)]
            mask |= np.isin(label, crumbs)
        elif mask.any():                                                                 # and a dot or two of something else in the corner of an area do not
            from scipy import ndimage
            label, count = ndimage.label(mask, EIGHT)
            size = np.bincount(label.ravel(), minlength=count + 1)
            mask &= (size >= min(4, size[1:].max()))[label]
        if not mask.any():
            raise ValueError(f"part {name}: no dot of the sprite lies in it")
        return mask

    def _parts(self) -> dict[str, Part]:
        given, x, y = self.plan["parts"], *self.corner
        whole, seeds, own = np.zeros(self.file.shape[:2], int), {}, {}
        for number, (name, part) in enumerate(given.items(), 1):
            if not isinstance(part, dict) or ("area" in part) == ("seeds" in part):
                raise ValueError(f"part {name}: needs \"area\" or \"seeds\", one of them")
            if "seeds" in part:
                if not isinstance(part["seeds"], list) or not part["seeds"]:
                    raise ValueError(f"part {name}: \"seeds\" is a list of points [x, y] and strokes [[x, y], [x, y]] on this piece")
                seeds[number] = part["seeds"]
            else:
                own[number] = self._mask(name, part)
                whole[own[number]] = number
        self.notes = []
        for number, name in enumerate(given, 1):
            if number in own and given[name].get("colors"):
                taken = own[number] & (whole != number)
                for other in np.unique(whole[taken]):
                    count = int((whole[taken] == other).sum())
                    if count > 3:
                        self.notes.append(f"{count} dots in the colours of {name} go to {list(given)[other - 1]}, which stands later: draw its area closer, or give it \"without\"")
        if seeds and not self.plan.get("carry"):
            raise ValueError("\"seeds\" part a whole figure into stiff pieces, for sets that are carried (\"carry\"); name the \"area\" of single parts")
        if self.plan.get("carry"):                                                       # every dot goes with a piece
            missing = solid(self.file) & (whole == 0)
            if missing.any() and not seeds:
                raise ValueError(f"{int(missing.sum())} dots of the sprite belong to no part, and a figure that is carried has nothing else: give its pieces \"seeds\"")
            whole = flooded(self.file, seeds, whole, list(given)) if seeds else whole
        rows, columns = np.nonzero(whole)
        self.labels[rows + y, columns + x] = whole[rows, columns]
        parts = {}
        for number, (name, part) in enumerate(given.items(), 1):
            mask = self.labels == number
            if not mask.any():
                raise ValueError(f"part {name}: later parts claim all its dots")
            if set(part.get("in") or []) - set(self.plan.get("sets") or part.get("in") or []):
                raise ValueError(f"part {name}: \"in\" names sets: {', '.join(self.plan['sets'])}")
            holder = part.get("hangs")
            if holder is not None and (holder not in given or holder == name or given[holder].get("hangs")):
                raise ValueError(f"part {name}: \"hangs\" names another part, one that does not hang itself")
            if part.get("hangs") is not None and not part.get("root"):
                raise ValueError(f"part {name}: what hangs needs its \"root\" [x, y]")
            root = (part["root"][0] + x, part["root"][1] + y) if part.get("root") else None
            stiff = "seeds" in part or "seeds" in given.get(holder or name, {})
            into = part.get("in") or (self.plan["carry"] if stiff and not part.get("still") else None)
            if part.get("from"):
                pages, times = self._cut_out(name, part)
                parts[name] = Part(name, mask, pages, root, part, into, (np.cumsum(times) / sum(times)).tolist(), sum(times))
            else:
                parts[name] = Part(name, mask, self._swing(name, part, np.where(mask[..., None], self.page, 0).astype(np.uint8), mask, root), root, part, into)
        return parts

    def _swing(self, name: str, given: dict, own: np.ndarray, mask: np.ndarray, root: Any) -> list[np.ndarray]:
        """The part in every phase of its swing (one picture if it has none)."""
        sway = given.get("sway")
        if not sway:
            return [own]
        if "swing" in sway or "lick" in sway:
            if root is None:
                raise ValueError(f"part {name}: \"sway\" of the whole part needs its \"root\"")
            rows, columns = np.nonzero(mask)
            box = [[columns.min() - 1, rows.min() - 1], [columns.max() + 1, rows.min() - 1], [columns.max() + 1, rows.max() + 1], [columns.min() - 1, rows.max() + 1]]
            inner = {"all": {**sway, "area": box, "root": list(root)}}
        else:
            inner = {key: {**part, "area": self.on_canvas(part["area"]), "root": self.on_canvas([part["root"], part["root"]])[0]} for key, part in sway.items()}
        return kp.swayed(own, inner, PHASES)

    def _cut_out(self, name: str, given: dict) -> tuple[list[np.ndarray], list[int]]:
        """A loose end as it moves in another set: cut out of every drawing there, laid back as if what holds it had not moved. And how
        many ticks each of them stands there."""
        if not given.get("hangs"):
            raise ValueError(f"part {name}: \"from\" is for a loose end; it needs \"hangs\" and \"root\"")
        record, frames, ticks = read_set(self.base / str(given["from"]))
        holder, area = self.plan["parts"][given["hangs"]], {**given, "area": [self.on_canvas(a) for a in areas_of(given["area"])]}
        if given.get("without"):
            area["without"] = [self.on_canvas(a) for a in areas_of(given["without"])]
        held = np.zeros(self.size, bool)
        rows, columns = np.nonzero(self._mask(given["hangs"], holder))
        held[rows + self.corner[1], columns + self.corner[0]] = True
        whole, own = np.unique(self.file[solid(self.file)][:, :3], axis=0), np.unique(self.file[self._mask(name, given)][:, :3], axis=0)
        pages: list[np.ndarray] = []
        times: list[int] = []
        for frame, lasts in zip(frames, ticks):
            page = self.placed(frame, self.anchor[0] - int(round(record["anchor"][0])), self.anchor[1] - int(round(record["anchor"][1])))
            dx, dy, _, _ = widely(features(self.page, self.dark), held, features(page, self.dark), self.reach(False))
            page = pg.lock_palette(shifted(page, -dx, -dy), whole)[0]                    # the other set may have its own shades
            mask = self._mask(name, area, page)
            cut = pg.lock_palette(np.where(mask[..., None], page, 0).astype(np.uint8), own)[0]
            within = np.any([pixel_edit.inside(page.shape, a) for a in area["area"]], 0)
            crossed = int((grown(mask) & ~within & pixel_edit.of_colours(page, given["colors"])).sum()) if given.get("colors") else 0
            if crossed > 2:
                self.notes.append(f"the area of {name} cuts through it in a drawing of {given['from']} ({crossed} dots go on beyond it): make it larger")
            if pages and np.array_equal(pages[-1], cut):
                times[-1] += lasts
            else:
                pages.append(cut)
                times.append(lasts)
        return pages, times

    # ---- the painted drawings
    def reach(self, near: bool) -> tuple[int, int]:
        return (max(4, round(.075 * self.rows)), max(5, round(.13 * self.rows))) if near else (max(8, round(.3 * self.rows)), max(10, round(.45 * self.rows)))

    def find(self, name: str, page: np.ndarray, reach: Sequence[int] | None = None) -> tuple[int, int, float, float]:
        return widely(self.looks, self.parts[name].mask, features(page, self.dark), reach or self.reach(False))

    def pieces_in(self, page: np.ndarray, pull: float = 1.2) -> dict[str, tuple[int, int]]:
        """Where every piece of a stiff figure lies in a painted drawing."""
        reach, field, names = self.reach(True), features(page, self.dark), [n for n, p in self.parts.items() if not p.says("still") and not p.says("hangs")]
        across, down = np.arange(-reach[0], reach[0] + 1), np.arange(-reach[1], reach[1] + 1)
        costs = np.stack([slide(self.looks, self.parts[n].mask, field, across, down) for n in names])
        found = together(costs, self.borders()[np.ix_([list(self.parts).index(n) for n in names], [list(self.parts).index(n) for n in names])], reach, pull)
        return {name: (int(dx), int(dy)) for name, (dx, dy) in zip(names, found)}

    def borders(self) -> np.ndarray:
        """How much of a part's border with other parts is shared with each of them (every row adds up to 1)."""
        table = np.zeros((len(self.parts) + 1,) * 2)
        for a, b in ((self.labels[:, 1:], self.labels[:, :-1]), (self.labels[1:], self.labels[:-1])):
            meet = (a != b) & (a > 0) & (b > 0)
            np.add.at(table, (a[meet], b[meet]), 1)
            np.add.at(table, (b[meet], a[meet]), 1)
        table = table[1:, 1:]
        return table / np.maximum(table.sum(1, keepdims=True), 1)

    # ---- a painted drawing without what the parts replace
    def feet(self, part: Part) -> list[np.ndarray]:
        """What stands apart from each other in a part that stays: foot by foot."""
        from scipy import ndimage
        label, count = ndimage.label(part.mask, EIGHT)
        return [label == k for k in range(1, count + 1) if (label == k).sum() >= 9]

    def lean(self, page: np.ndarray, foot: np.ndarray, dx: int) -> None:
        """The painter put this foot dx dots beside its place: the leg above it leans until it meets the foot of the sprite."""
        from scipy import ndimage
        rows, columns = np.nonzero(foot)
        top, high = int(rows.min()), max(5, round(.13 * self.rows))
        run = np.zeros(self.size[1], bool)
        run[max(0, columns[rows == top].min() + dx):columns[rows == top].max() + dx + 1] = True
        usual = 0
        for step in range(1, high + 1):
            y = top - step
            label, _ = ndimage.label(solid(page[y]))
            touched = np.setdiff1d(np.unique(label[grown(run[None], 1)[0]]), [0])
            by = -int(round(dx * (1 - step / (high + 1))))
            if not len(touched) or not by:
                break
            run = np.isin(label, touched)
            usual = usual or int(run.sum())
            if run.sum() > 2.2 * usual:                                                  # here the two legs meet
                break
            line = page[y].copy()
            page[y][run] = 0
            there = np.nonzero(run)[0]
            page[y][np.clip(there + by, 0, self.size[1] - 1)] = line[there]

    def bare(self, painted: np.ndarray, laid: dict[str, tuple[int, int]], stood: np.ndarray) -> tuple[np.ndarray, int]:
        """The painted drawing with room for the parts that are laid on it: what the painter drew in their place goes, and so do the
        thin remains that stick out round them where the sprite has nothing. `stood`: where the painter's own feet stand, which go too.
        Returns the drawing and how much was left that is no thin remain."""
        from scipy import ndimage
        out, on, kept = painted.copy(), solid(self.page), np.zeros(self.size, bool)
        cover = np.zeros(self.size, bool)
        for name, (dx, dy) in laid.items():
            cover |= shifted(self.parts[name].mask, dx, dy)
        code = lambda rgba: rgba[..., 0].astype(int) * 65536 + rgba[..., 1].astype(int) * 256 + rgba[..., 2]      # noqa: E731
        reach = max(3, round(.05 * self.rows))
        for name, (dx, dy) in laid.items():
            part = self.parts[name]
            own, mask = shifted(self.page, dx, dy), shifted(part.mask, dx, dy)
            was, lit = shifted(on, dx, dy), pixel_edit.brightness(out) > self.dark
            ring = (grown(mask, reach) | (stood & bool(part.says("still")))) & solid(out) & ~cover
            if part.says("still"):                                                       # beside a foot: whatever the painter's foot leaves over
                mine = np.arange(self.size[0])[:, None] >= np.nonzero(mask)[0].min()
            else:                                                                        # beside a head: what has the colours of the head
                tones = np.unique(code(self.page[part.mask & (pixel_edit.brightness(self.page) > self.dark)]))
                mine = np.isin(code(out), tones) & lit
                chin = grown(mask, 2) & ring & was & mine
                around = np.zeros(self.size, bool)
                for y in (-1, 0, 1):
                    for x in (-1, 0, 1):
                        around |= code(shifted(own, x, y)) == code(out)
                out[chin & ~around] = own[chin & ~around]
            loose = solid(out) & ~cover & ~was & mine
            label, _ = ndimage.label(loose, EIGHT)                                       # what goes on beyond the ring (a rod, a collar, another leg) is a thing of its own
            loose &= ring & (~np.isin(label, np.unique(label[loose & ~ring])) | (stood & bool(part.says("still"))))
            thick = grown(ndimage.binary_opening(loose, np.ones((3, 3)))) & loose & ~stood                         # and so is a fist beside the cheek
            kept |= thick
            out[loose & ~thick] = 0
            for _ in range(2):                                                           # and the dark line that ran round it
                there = solid(out) & ~cover
                bright = there & (pixel_edit.brightness(out) > self.dark)
                out[ring & there & ~was & ~bright & ~grown(bright)] = 0
        there = solid(out) & ~cover
        label, count = ndimage.label(there, EIGHT)
        size = np.bincount(label.ravel(), minlength=count + 1)
        near = grown(cover, reach) | stood
        touching, beyond = set(np.unique(label[grown(cover) & there])), set(np.unique(label[there & ~near]))
        gone = np.isin(label, [k for k in np.unique(label[near & there]) if k and k not in beyond and (k in touching or size[k] < 4)])
        there &= ~gone                                                                   # an island beside what is laid on hangs on nothing: it is left over from it
        gap, near = ndimage.distance_transform_edt(~there, return_indices=True)
        inner = ndimage.distance_transform_edt(there | cover) >= 3
        under = cover & (gap <= 4) & inner                                               # the body goes on a little under what is laid on it
        page = np.where(there[..., None], out, 0).astype(np.uint8)
        page[under] = out[near[0][under], near[1][under]]
        return page, int((kept & there).sum())

    def closed(self, page: np.ndarray, was: np.ndarray) -> np.ndarray:
        """Pin holes where two layers meet get the dark line; an opening that was meant (`was` is empty there) stays open."""
        from scipy import ndimage
        label, count = ndimage.label(~solid(page))
        size = np.bincount(label.ravel(), minlength=count + 1)
        filled = np.bincount(label.ravel(), was.ravel().astype(float), minlength=count + 1)
        small = (size <= max(6, .0012 * self.rows ** 2)) & (filled > .5 * size)
        small[0] = False
        hole = small[label]
        page[hole, :3] = self.line()
        page[hole, 3] = 255
        return page

    def line(self) -> tuple[int, int, int]:
        inside = (self.plan.get("inside") or {}).get("tones")
        return pixel_edit.colour_of(inside[0]) if inside else pg.outline_colour(self.file)

    # ---- a figure of stiff pieces
    def carried(self, places: dict[str, tuple[int, int]], phase: dict[str, int], full: float) -> np.ndarray:
        """Every piece with its own dots at its place, the later ones in front; the gaps between them dark, or lit from inside."""
        from scipy import ndimage
        page, whose, names = np.zeros((*self.size, 4), np.uint8), np.zeros(self.size, int), list(self.parts)
        for number, (name, part) in enumerate(self.parts.items(), 1):
            own, (dx, dy) = part.pages[phase[name]], places[name]
            rows, columns = np.nonzero(solid(own))
            y, x = rows + dy, columns + dx
            if part.says("rests"):                                                       # it leans on one end: that end stays, the other goes along
                foot = self.on_canvas([part.says("rests")] * 2)[0]
                long = np.ptp(columns) >= np.ptp(rows)
                away = np.abs(columns - foot[0]) if long else np.abs(rows - foot[1])
                share = away / max(1, away.max())
                y, x = (rows + np.rint(dy * share).astype(int), columns) if long else (rows, columns + np.rint(dx * share).astype(int))
            inside = (y >= 0) & (y < self.size[0]) & (x >= 0) & (x < self.size[1])
            page[y[inside], x[inside]] = own[rows[inside], columns[inside]]
            whose[y[inside], x[inside]] = number
        there = solid(page)
        shut = ndimage.binary_closing(np.pad(there, 6), ndimage.iterate_structure(ndimage.generate_binary_structure(2, 1), 3))[6:-6, 6:-6]
        rows, columns = np.nonzero(shut & ~there)
        if not len(rows):
            return page
        near = ndimage.distance_transform_edt(~there, return_distances=False, return_indices=True)
        body, by = solid(self.page), np.array([(0, 0)] + [places[n] for n in names])
        covered = np.zeros(len(rows), bool)                                              # only what a piece covered in the sprite, seen from the pieces beside the gap
        for number in [whose[near[0][rows, columns], near[1][rows, columns]]] + [
                whose[np.clip(rows + y, 0, self.size[0] - 1), np.clip(columns + x, 0, self.size[1] - 1)] for y in (-3, 0, 3) for x in (-3, 0, 3)]:
            y, x = np.clip(rows - by[number][:, 1], 0, self.size[0] - 1), np.clip(columns - by[number][:, 0], 0, self.size[1] - 1)
            covered |= (number > 0) & body[y, x]
        rows, columns = rows[covered], columns[covered]
        page[rows, columns] = (*self.line(), 255)
        light = self.plan.get("inside")
        if light and len(rows):
            tones = np.array([pixel_edit.colour_of(tone) for tone in light["tones"]])
            heart = self.on_canvas([light["heart"]] * 2)[0]
            shines = np.isin(whose, [names.index(n) + 1 for n in light.get("of") or names])
            beside = ndimage.maximum_filter(shines.astype(np.uint8), 7)[rows, columns] > 0
            far = np.hypot(columns - heart[0], rows - heart[1]) / float(light.get("reach", .5 * self.rows))
            step = np.clip(np.floor((len(tones) + .4) * (full - far)), 0, len(tones) - 1).astype(int)
            page[rows[beside], columns[beside], :3] = tones[step[beside]]
        return page

    def curves(self, painted: Painted, found: dict[int, dict[str, tuple[int, int]]]) -> dict[str, Any]:
        """The way of every piece through a carried set, as functions of the tick. A drawing stands at the middle of its time; one with more
        than HELD ticks is held. The middle of the way is the piece's place in the sprite."""
        from scipy.interpolate import PchipInterpolator
        amount, times, which, start, length = self.plan.get("amount", 1), [], [], 0, painted.length
        amount = np.array(amount if isinstance(amount, list) else [amount, amount], float)
        for k, ticks in zip(painted.order, painted.ticks):
            for at in ([start + HELD / 2, start + ticks - HELD / 2] if ticks > HELD else [start + ticks / 2]):
                times.append(at)
                which.append(k)
            start += ticks
        times = np.array(times)
        if len(times) == 1:
            return {name: (lambda t: np.zeros((np.size(t), 2))) for name in self.parts}
        out = {}
        for name in self.parts:
            way = np.array([found[k].get(name, (0, 0)) for k in which], float)
            way = way * amount - np.rint((way.max(0) + way.min(0)) / 2 * amount)
            out[name] = PchipInterpolator(np.concatenate([times - length, times, times + length]), np.concatenate([way] * 3), axis=0)
        return out

    # ---- the course
    def course(self) -> list[str]:
        course = self.plan.get("course") or list(self.sets)
        course = course.split() if isinstance(course, str) else list(course)
        if not course or set(course) - set(self.sets):
            raise ValueError(f"\"course\" names sets, one after the other: {', '.join(self.sets)}")
        return course

    def lids(self) -> dict[str, tuple[np.ndarray, np.ndarray]]:
        given = self.plan.get("lids")
        if not given:
            return {}
        if not given.get("shut") or not isinstance(given.get("at"), list) or not given["at"]:
            raise ValueError("\"lids\" needs \"shut\", the edits that close the eyes, and \"at\", the ticks at which they fall")
        made = {}
        for kind in ("half", "shut"):
            if given.get(kind):
                page = self.placed(pixel_edit.edited(self.file, given[kind])[0], *self.corner)
                made[kind] = ((page != self.page).any(-1), page)
        return made

    def live(self, every: int) -> dict:
        """All drawings of the new set."""
        course, warnings = self.course(), list(self.notes)
        parts = self.parts
        at, start = [], 0                                                               # for every tick: set, drawing, tick in the set
        for name in course:
            painted, inside = self.sets[name], 0
            for k, ticks in zip(painted.order, painted.ticks):
                at += [(name, k, inside + i) for i in range(ticks)]
                inside += ticks
        length = len(at)
        found: dict[str, dict[int, dict]] = {name: {} for name in self.sets}
        ground: dict[tuple[str, int], tuple[np.ndarray, np.ndarray]] = {}
        unsure = {}
        for name in dict.fromkeys(course):
            for k, page in enumerate(self.sets[name].pages):
                if name in self.carry:
                    found[name][k] = self.pieces_in(page)
                    continue
                places, holding = {}, {part.says("hangs") for part in parts.values() if part.laid(name)}
                for key, part in parts.items():
                    if part.says("hangs") or not (part.laid(name) or key in holding):
                        continue
                    if part.says("still"):
                        places[key] = (0, 0)
                        continue
                    dx, dy, cost, apart = self.find(key, page)
                    places[key] = (dx, dy)
                    if cost > 30 or apart < 1.5:
                        unsure.setdefault(key, []).append(f"{name} {k + 1}")
                found[name][k] = places
                own, field, far, stood = page.copy(), None, 0, np.zeros(self.size, bool)
                for key, part in parts.items():
                    if part.says("still") and part.laid(name):
                        field = features(page, self.dark) if field is None else field
                        for foot in self.feet(part):
                            dx = widely(self.looks, foot, field, (max(4, round(.07 * self.rows)), 2))[0]
                            self.lean(own, foot, dx)
                            far, stood = max(far, abs(dx)), stood | grown(shifted(foot, dx, 0))
                if far > max(3, .035 * self.rows):
                    warnings.append(f"{name}, drawing {k + 1}: a foot stands {far} dots beside its place in the sprite, and its leg leans that far; look at it, or have it mended")
                own, left = self.bare(own, {key: place for key, place in places.items() if parts[key].laid(name)}, stood)
                if left > 6:
                    warnings.append(f"{name}, drawing {k + 1}: {left} dots beside a laid on part look like it and are no thin remain; look at it, and erase them in \"repairs\" of the painted plan if they are the painter's")
                was = solid(page)
                for key, place in places.items():
                    if parts[key].laid(name):
                        was = was | shifted(parts[key].mask, *place)
                ground[name, k] = (own, was)
        for key, where in unsure.items():
            warnings.append(f"{key} was not found for sure in {', '.join(where[:6])}: look at these drawings")
        ways = {name: self.curves(self.sets[name], found[name]) for name in set(course) & set(self.carry)}
        tracks = {}
        for key, part in parts.items():
            if part.says("hangs"):
                continue
            late, track = float(part.says("late", 0)), np.zeros((length, 2))
            fit = np.array([found[name][k].get(key, (0, 0)) if name not in self.carry else (0, 0) for name, k, _ in at], float)
            known = np.array([name in self.carry or key in found[name][k] for name, k, _ in at])
            for t, (name, k, inside) in enumerate(at):
                if part.says("still") or not known[t]:
                    continue
                if name in self.carry:
                    track[t] = ways[name][key]((inside - late) % self.sets[name].length).reshape(-1)
                else:                                                                    # it goes a little before and after the body, never far from its place
                    seen = np.arange(t - 3 - round(late), t + 2) % length
                    seen = seen[[at[i][0] not in self.carry and known[i] for i in seen]]
                    slack = 1 + late // 3
                    track[t] = np.clip(fit[seen].mean(0), fit[t] - slack, fit[t] + slack)
            if known.any() and not known.all():                                          # where nobody looked for it, it is taken to be where it was last
                last = np.flatnonzero(known)
                track = track[last[np.searchsorted(last, np.arange(length), "right") - 1]]
            tracks[key] = np.rint(track).astype(int)
        full = np.zeros(length)
        light = self.plan.get("inside")
        if light and self.carry:
            for field in ("tones", "heart"):
                if not light.get(field):
                    raise ValueError(f"\"inside\" needs \"{field}\"")
            heart = self.on_canvas([light["heart"]] * 2)[0]
            moving = [n for n, p in parts.items() if n in tracks and not p.says("still")]
            mid = min(moving, key=lambda n: np.hypot(np.nonzero(parts[n].mask)[1] - heart[0], np.nonzero(parts[n].mask)[0] - heart[1]).min())
            for name in ways:
                height = ways[name][mid](np.arange(self.sets[name].length))[:, 1]
                share = (height.max() - height) / max(1e-6, np.ptp(height))
                for t, (which, _, inside) in enumerate(at):
                    if which == name:
                        full[t] = share[inside]
        lids, falls = self.lids(), [int(v) for v in (self.plan.get("lids") or {}).get("at", [])]
        turns = {key: max(1, round(length / float(part.says("beat", part.round)))) for key, part in parts.items()}
        frames, ticks, names, first = [], [], [], {}
        for t in range(0, length, every):
            name, k, inside = at[t]
            phase = {key: part.at(t * turns[key] % length, length) for key, part in parts.items()}
            kind = None
            for fall in falls:
                since = (t - fall) % length
                if since < 2 * max(2, every) + max(5, every + 1):
                    kind = "shut" if max(2, every) <= since < max(2, every) + max(5, every + 1) or "half" not in lids else "half"
            own = {}
            for key, part in parts.items():
                own[key] = part.pages[phase[key]]
                if kind and (lids[kind][0] & part.mask).any():
                    own[key] = own[key].copy()
                    there = lids[kind][0] & part.mask & solid(own[key])
                    own[key][there] = lids[kind][1][there]
            if name in self.carry:
                saved, places = dict(parts), {key: tuple(tracks[key][t]) if key in tracks else tuple(tracks[parts[key].says("hangs")][t]) for key in parts}
                self.parts = {key: part._replace(pages=[own[key]]) for key, part in parts.items()}
                page = self.carried(places, dict.fromkeys(parts, 0), float(full[t]))
                self.parts = saved
            else:
                bare, was = ground[name, k]
                page = np.zeros((*self.size, 4), np.uint8)
                for behind in (True, False):
                    for key, part in parts.items():
                        if bool(part.says("behind")) == behind and part.laid(name):
                            lay(page, self.hung(part, own[key], tracks[part.says("hangs")], t) if part.says("hangs") else shifted(own[key], *tracks[key][t]))
                    if behind:
                        lay(page, bare)
                page = self.closed(page, was)
            first.setdefault((name, k), len(frames) if not (frames and np.array_equal(frames[-1], page)) else len(frames) - 1)
            if frames and np.array_equal(frames[-1], page):
                ticks[-1] += min(every, length - t)
                continue
            frames.append(page)
            ticks.append(min(every, length - t))
            names.append(f"{name}{k + 1}")
        events = {}
        for name in dict.fromkeys(course):
            for event, index in self.sets[name].events.items():
                spot = (name, self.sets[name].order[int(index)])
                if spot in first:
                    events[event] = first[spot]
        return {"frames": frames, "ticks": ticks, "drawings": names, "events": events, "length": length, "course": course, "warnings": warnings}

    def hung(self, part: Part, own: np.ndarray, track: np.ndarray, t: int) -> np.ndarray:
        """A loose end on the part that holds it: its root goes along at once, its far end later. What streams to the side follows up and
        down, what hangs follows sideways, in whole dots, and two neighbouring lines are never more than one dot apart."""
        rows, columns = np.nonzero(solid(own))
        page = np.zeros_like(own)
        if not len(rows):
            return page
        flat = np.abs(columns - part.root[0]).max() >= np.abs(rows - part.root[1]).max()
        lines, origin, axis = (columns, part.root[0], 1) if flat else (rows, part.root[1], 0)
        far, late, root = max(1., float(np.abs(lines - origin).max())), float(part.says("late", 10)), track[t]
        by = np.zeros(self.size[1] if flat else self.size[0], int)
        middle = int(np.clip(round(origin), lines.min(), lines.max()))
        for way in (1, -1):
            last = int(root[axis])
            for number in range(middle, (lines.max() + 1) if way > 0 else (lines.min() - 1), way):
                share = min(1., abs(number - origin) / far)
                half = int(round(1 + .8 * late * share))
                then = track[np.arange(int(round(t - late * share)) - half, int(round(t - late * share)) + half + 1) % len(track), axis].mean()
                want = root[axis] + np.clip((then - root[axis]) * (1 + .25 * share), -7, 7)
                by[number] = last = int(np.clip(round(float(want)), last - 1, last + 1))
        y, x = (rows + by[columns], columns + root[0]) if flat else (rows + root[1], columns + by[rows])
        inside = (y >= 0) & (y < self.size[0]) & (x >= 0) & (x < self.size[1])
        page[y[inside], x[inside]] = own[rows[inside], columns[inside]]
        return page


# ------------------------------------------------------------------ how alive a set is
BANDS = (("upper", 0., .4), ("middle", .4, .65), ("lower", .65, 1.))


def alive(frames: Sequence[np.ndarray], ticks: Sequence[int]) -> tuple[dict, np.ndarray]:
    """Of a figure's dots, how many ever change, in its upper, middle and lower part; how many change from one drawing to the next; by
    how many rows its highest dot goes up and down. And a map of how often every dot changes."""
    pages = np.stack(frames)
    there = solid(pages)
    shown = [one for one in there if one.any()]                                      # a drawing may be empty: the figure has left it
    if not shown:
        raise ValueError("every drawing is empty")
    rows = np.nonzero(shown[0].any(1))[0]
    top, ground = int(rows.min()), int(rows.max()) + 1
    changes = (pages != np.roll(pages, -1, 0)).any(-1)
    ever, figure = changes.any(0), there.any(0)
    level = (np.arange(pages.shape[1]) - top) / max(1, ground - top)
    share = {}
    for name, low, high in BANDS:
        band = figure & ((level >= low) | (low == 0))[:, None] & ((level < high) | (high == 1))[:, None]
        share[name] = round(100 * float((ever & band).sum()) / max(1, int(band.sum())))
    peak = [int(np.nonzero(one.any(1))[0].min()) for one in shown]
    step = [100 * float(change.sum()) / max(1, int(one.sum())) for change, one in zip(changes, there)]
    return {"drawings": len(frames), "seconds": round(sum(ticks) / 60, 2), "everMoves": round(100 * float(ever.sum()) / max(1, int(figure.sum()))), **share,
            "fromOneToTheNext": round(float(np.median(step))) if len(step) > 1 else 0, "rowsUpAndDown": max(peak) - min(peak)}, changes.mean(0)


def heat(frames: Sequence[np.ndarray], often: np.ndarray) -> Image.Image:
    """The first drawing in grey, and over it, from dark red to white, how often every dot changes."""
    first = frames[0]
    zoom = max(2, min(8, 900 // max(first.shape[:2])))
    page = np.zeros((*first.shape[:2], 3))
    page[...] = pm.PAPER
    page[solid(first)] = (.25 * pixel_edit.brightness(first) + 20)[solid(first)][:, None]
    share = np.clip(often / max(.02, float(np.quantile(often[often > 0], .9)) if (often > 0).any() else 1), 0, 1)[..., None]
    glow = np.concatenate([np.clip(share * 2.2, 0, 1), np.clip(share * 2.2 - .7, 0, 1), np.clip(share * 2.2 - 1.4, 0, 1)], -1) * 255
    page = np.where(often[..., None] > 0, .3 * page + .7 * glow + 12, page)
    still = Image.new("RGB", (page.shape[1], page.shape[0]), pm.PAPER)
    picture = Image.fromarray(first, "RGBA")
    still.paste(picture, (0, 0), picture)
    both = np.concatenate([np.array(still), np.clip(page, 0, 255).astype(np.uint8)], 1)
    return Image.fromarray(both).resize((both.shape[1] * zoom, both.shape[0] * zoom), Image.Resampling.NEAREST)


def stiff_below(facts: dict) -> list[str]:
    return [f"the lower part of the figure hardly moves ({facts['lower']} of 100 dots ever change): a body that stands still while its cloth moves looks "
            "like a cut-out"] if facts["lower"] < 20 else []


# ------------------------------------------------------------------ the verbs
def cmd_parts(o: argparse.Namespace) -> dict:
    idle = Idle(o.parts, sets=False)
    left, top = idle.corner
    high, wide = idle.file.shape[:2]
    lab = idle.labels[top:top + high, left:left + wide]
    off = [part.says("hangs") is not None and (part.into is None or bool(set(part.into) - set(idle.carry))) for part in idle.parts.values()]
    hung = np.isin(lab, [number for number, one in enumerate(off, 1) if one])            # in a set that is carried the painter's loose ends are not shown
    base = np.where(hung[..., None], 0, idle.file).astype(np.uint8)
    line = pg.outline_colour(idle.file)
    if hung.any() and line is not None and kp._has_line(idle.file, line):                # the body gets its dark line where something was cut off
        lined, how = pg.rule_outline(base, line, only=grown(hung, 1) & solid(base))
        base = kp.laid_back(lined, how["offset"], base.shape)
    warnings = list(idle.notes)
    for number, (name, part) in enumerate(idle.parts.items(), 1):
        if off[number - 1]:                                                              # what it covered nobody knows: only what hangs beside the body can be cut off
            mine = lab == number
            edge = grown(mine) & ~mine
            share = float(solid(idle.file)[edge].mean()) if edge.any() else 0.
            if share > .45:
                warnings.append(f"{name} lies on the body with {round(100 * share)} of 100 dots of its edge; only what hangs free beside it can be taken off, so make its area smaller")
    free = int((solid(idle.file) & (lab == 0)).sum())
    swinging = {name: part.pages for name, part in idle.parts.items() if len(part.pages) > 1}
    with forge_core.staged_output(o.output_dir, prefix=".living-idle-") as folder:
        if swinging:
            ends_of(swinging).save(folder / "ends.png")
        coloured(idle.file, lab, {number: name for number, name in enumerate(idle.parts, 1)}, max(4, min(12, 1500 // max(high, wide)))).save(folder / "parts.png")
        Image.fromarray(base, "RGBA").save(folder / "base.png")
    return {"status": "warn" if warnings else "ok", "outputDir": o.output_dir.as_posix(), "parts": {name: int(part.mask.sum()) for name, part in idle.parts.items()},
            "painted": free, "warnings": warnings, "next": "look at parts.png" + (" and at ends.png, what swings in all its drawings" if swinging else "")
            + ("; base.png is the \"sprite\" of the painted plan" if hung.any() else "")}


def cmd_join(o: argparse.Namespace) -> dict:
    idle = Idle(o.parts)
    every = int(o.every or idle.plan.get("every") or 3)
    if not 1 <= every <= 12:
        raise ValueError("\"every\" is how many ticks a drawing lasts, 1 to 12")
    made = idle.live(every)
    frames, warnings = made["frames"], made["warnings"]
    there = np.any([solid(frame) for frame in frames], 0)
    left, top, right, bottom = kp.box_of(there)
    left, top, right, bottom = max(0, left - 1), max(0, top - 1), min(there.shape[1], right + 1), min(there.shape[0], max(bottom, idle.anchor[1]) + 1)
    frames = [frame[top:bottom, left:right] for frame in frames]
    facts, often = alive(frames, made["ticks"])
    warnings += stiff_below(facts)
    record = {"tool": TOOL, "drawings": made["drawings"], "ticks": made["ticks"], "loop": True, "events": made["events"], "advance": 0, "course": made["course"],
              "sets": {name: str(folder) for name, folder in idle.plan["sets"].items()}, "parts": list(idle.parts), "alive": facts,
              "qa": {"status": "warn" if warnings else "pass", "warnings": warnings, "notProven": NOT_PROVEN}}
    name = o.name or "idle"
    with forge_core.staged_output(o.output_dir, prefix=".living-idle-") as folder:
        pm.write_set(folder, name, frames, [idle.anchor[0] - left, idle.anchor[1] - top], record, idle.file[slice(*kp.box_of(solid(idle.file))[1::2]), slice(*kp.box_of(solid(idle.file))[0::2])])
        heat(frames, often).save(folder / "moves.png")
    side = math.ceil(math.sqrt(len(frames) * frames[0].shape[0] * frames[0].shape[1]))
    return {"status": "warn" if warnings else "ok", "outputDir": o.output_dir.as_posix(), **facts, "atlas": f"about {side} x {side} dots", "warnings": warnings,
            "next": "look at look.webp at the size of the game, then at the distinct drawings enlarged; moves.png shows what moves"}


def cmd_measure(o: argparse.Namespace) -> dict:
    record, frames, ticks = read_set(o.set)
    facts, often = alive(frames, ticks)
    warnings = stiff_below(facts)
    if o.output_dir:
        with forge_core.staged_output(o.output_dir, prefix=".living-idle-") as folder:
            heat(frames, often).save(folder / "moves.png")
            forge_core.write_json(folder / "alive.json", facts)
    return {"status": "warn" if warnings else "ok", "set": o.set.as_posix(), **({"outputDir": o.output_dir.as_posix()} if o.output_dir else {}), **facts, "warnings": warnings}


def _cli(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="living_idle.py", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    sub = commands.add_parser("parts", help="the parts as they are understood, and the sprite without its loose ends")
    sub.add_argument("--parts", type=Path, required=True, help="the file of parts")
    sub.add_argument("--output-dir", type=Path, required=True, help="a new folder")
    sub.set_defaults(run=cmd_parts)
    sub = commands.add_parser("join", help="painted sets and parts -> the living set")
    sub.add_argument("--parts", type=Path, required=True, help="the file of parts")
    sub.add_argument("--every", type=int, help="ticks a drawing (default: \"every\" of the file, else 3)")
    sub.add_argument("--name", help="the name of the clip (default idle)")
    sub.add_argument("--output-dir", type=Path, required=True, help="a new folder")
    sub.set_defaults(run=cmd_join)
    sub = commands.add_parser("measure", help="how much of a set moves")
    sub.add_argument("--set", type=Path, required=True)
    sub.add_argument("--output-dir", type=Path, help="a new folder for moves.png and alive.json")
    sub.set_defaults(run=cmd_measure)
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

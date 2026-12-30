#!/usr/bin/env python3
"""A whole move out of one finished sprite and words: an image model draws the key moments, then what lies between them.

Nobody types an angle and no clip is needed. The painter gets the finished sprite and one sentence a drawing, and draws
six moments of the move on one sheet. A painter never keeps a size exactly, so its own six drawings are scaled to the
sprite and painted clean over that rough; after that every sheet lies on known squares, and each new sheet shows the
painter the finished drawings before and after the ones that are missing. This script writes the orders, reads the
paintings back into dots of the sprite's own colours, looks for what is wrong, and puts the drawings in order.

  ask    one sheet of the plan -> prompt.txt and the numbered reference pictures for the painter
  read   the painting of an order -> its drawings (NAME1.png ...), one pixel a dot, each with its place
  check  drawings side by side, heads, dyed parts and feet enlarged, their paths from drawing to drawing, what looks odd
  join   the drawings of a move in their order, with times -> a set (clean/, motion.json, clips.json, look.webp)
  hands  the hands of a set, much enlarged on one sheet, for the painter; read puts the painted hands into the set

Plan (paths relative to it; "sprite", "who", "moves" and "sheets" have to be there, "measure" too where there are "keys"):
  {"sprite": "wolf.png", "who": "a lean grey wolf with a bronze collar", "view": "seen exactly from the side, facing RIGHT",
   "limbs": "four legs: the two nearer ones are light, the two farther ones dark", "keep": "one head, one tail, one collar",
   "measure": [58, 2, 90, 26],
   "marks": {"hand of the nearer arm": {"area": [12, 40, 20, 48], "hand": "a bare hand that grips the handle"}},
   "moves": {"leap": {"what": "one leap to the RIGHT", "keys": ["it stands ...", "it crouches ...", ...],
                      "order": "a1:4 b1:3 b2:2 a2:6 ...", "events": {"hit": "a5"}},
             "run": {"what": "one gallop, after the sixth the first follows again", "loop": true, "keys": [...],
                     "order": "c1 d1 c2 ..."}},
   "sheets": {"k": {"keys": "leap"},
              "a": {"fit": "k", "wrong": {"a2": "what is wrong in the rough of this drawing, and how it has to be"}},
              "b": {"between": [{"from": "a1", "to": "a2", "at": 0.5, "say": "..."}, null, ...]},
              "e": {"even": ["a6", "a1"], "say": ["...", "...", "...", "..."]},
              "s": {"swap": ["c1", "c2", "c3"], "say": "the two hind legs change places, the two front legs change places"},
              "m": {"mend": ["b2", "a3", "b3"], "wrong": {"a3": "what is wrong, and how it has to be"}}},
   "put": {"a5": 60}, "air": {"a4": 9}, "repairs": {"a3": [{"erase": [12, 40, 18, 52]}]}}

"sprite" is a finished sprite, one pixel a dot, standing on its lowest row. A box is [left, top, right, bottom] in dots,
counted from the upper left corner of the file it speaks of (the sprite; in "repairs" and in the "area" of a "mend" sheet that
drawing), right and bottom not included. "measure" is a box round something that keeps its size and shape, the head or the
face: by it the size of a free drawing is found. "marks" dye a part of the sprite in a signal colour while everything is
painted, so that painter and script know one hand (sleeve, leg, tip of a weapon) from the other; join gives it its own
colours back. All of "area" is dyed but its dark line; "colors" takes only these colours in it, "without" leaves some out.
The picture of the sprite in every order shows what is dyed. {nearer hind leg} in a sentence becomes the colour and the name
of that mark; a move may name the "marks" it works with.

A sheet is named with letters, its drawings are a1, a2 ...; its folder is the one "read" wrote, named like the sheet beside
the plan ("drawings" names another). The word sprite is a drawing too, the finished sprite itself: in "order", "from", "to"
and "even". A "fit" sheet says the sentences of its "keys" once more, and may correct the size that was found: "cell" for
all drawings, "each": {"k4": 4.35} for one, in points a dot; "only" takes some of them. "at" is how far a drawing lies from
"from" to "to"; the order says that by itself, "say" tells what is seen. The drawings that "wrong" names in a "mend" sheet
come back as m1, m2 ... in their order: write m1 into "order" where the wrong one stood.

"repairs" are edits as pixel_edit.py takes them (put, erase, recolor, fill, line, move; its --help shows each); {"grow": [left,
top, right, bottom]} as the first of them lays empty dots round the drawing, for a thing that has to become longer, and the
boxes after it count in the larger drawing. Repairs of a drawing of a "keys" sheet count in the points of its file and are made
before the "fit" sheet: rough ones will do, the painter paints over them.

"put" moves a drawing by dots to the right, and all that hang on it: on a "fit" sheet every drawing hangs on the one before it,
on the other sheets on the drawing it was made from ("from", the first of an "even" row, the one that was mended). So enter only
what is still missing, the earliest drawing first, and run check again. "air" is how high above the ground the lowest dot of a
drawing hangs. "order" lists drawings with their ticks (1/60 s); a loop without ticks gets them from the feet that stand.
"legs" of a loop names the marks of its dyed legs, the farthest first: then every standing leg leans by a few dots until its
foot goes back as evenly as the ground. The "anchor" of a set is [column, row] on its canvas: the middle of the feet, and the
first row under them.

"small" in a move is for a figure that stays in its stance, breathing or waiting: how far it goes between its highest and its
lowest drawing, in its own measures ("the head sinks only by the distance from the eye to the chin"). The order then keeps the
painter to the stance of the sprite; without it painters let a figure that breathes stand up straight and squat.

Seldom needed. In the plan: "key" (green, magenta or blue, the ground everything is painted on; else the tool picks the one
farthest from the sprite's colours), "loose": true (keeps bits of three to seven dots that float beside the figure, sparks or
petals). In a mark: "signal", its dye. In a move: "room": [w, h], the dots kept free for each drawing of the "keys" sheet, for a
long weapon; "advance", how many dots the figure has gone forward when a move is over; for a loop "speed" (dots a tick the
ground runs back), "beat" (ticks a drawing to begin from), "ticks": [2, 5] (the fewest and the most a drawing may get) and
"lean" (how far a standing leg may lean, as a part of the height). In a "between" or "even" sheet: "what", other words for the
move; in every sheet "move", if its drawings do not say it.

Every verb writes a new --output-dir and prints one ASCII JSON line, with what comes after it under "next"; errors print
"error: ..." and exit 1.
"""
from __future__ import annotations

import argparse
import json
import math
import re
import shutil
import sys
from collections import Counter
from itertools import combinations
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

ASK_SCHEMA = "generate2dsprite.painted_motion_ask.v1"
DRAWINGS_SCHEMA = "generate2dsprite.painted_drawings.v1"
CHECK_SCHEMA = "generate2dsprite.painted_motion_check.v1"
SET_SCHEMA = "generate2dsprite.painted_motion.v1"
CLIPS_SCHEMA = "generate2dsprite.animation_clips.v2"
TOOL = {"name": "painted_motion", "version": forge_core.FORGE_PACKAGE_VERSION}
KEYS = kp.KEYS
SHEET = (1536, 1024)            # points of a sheet; every painter tried gives this shape
CELLS = (8, 4)                  # points a dot, the larger one that fits: a painter keeps to squares that go evenly into the sheet,
                                # and leaves those of 5, 6 or 7 points for squares of its own
SMALL = (3, 2)                  # for the free key drawings of a tall figure, which are not read as dots
GAP = 5                         # dots of empty ground between two drawings, at least
GROUND = 60                     # lead of the key's channels from which a pixel is ground, at least
KINDS = ("keys", "fit", "between", "even", "swap", "mend")
WORDS = ("no", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine")
TICK_MS = 1000 / 60
PAPER, NOTE = (62, 68, 80), (240, 220, 130)
# signal colours for parts that must not be mixed up, from light to deep; the script takes those farthest from the sprite
SIGNALS = {"cyan": ((140, 251, 255), (31, 224, 255), (10, 155, 224), (6, 110, 172), (4, 72, 122)),
           "pink": ((255, 156, 242), (255, 63, 216), (194, 21, 158), (138, 13, 114), (86, 6, 72)),
           "red": ((255, 138, 128), (255, 42, 42), (181, 14, 30), (125, 8, 20), (76, 4, 12)),
           "blue": ((143, 192, 255), (63, 139, 255), (47, 111, 232), (31, 79, 192), (22, 58, 144)),
           "violet": ((217, 166, 255), (166, 77, 255), (138, 54, 224), (106, 34, 176), (74, 21, 128)),
           "yellow": ((255, 247, 150), (255, 230, 0), (208, 174, 0), (154, 124, 0), (102, 82, 0)),
           "lime": ((214, 255, 140), (160, 240, 20), (112, 184, 8), (76, 130, 4), (46, 84, 2))}
# what painters make of three of them, and the tone it is read as: they shade pink with crimson and yellow with brown, and their violet leans toward magenta
SHADED = {"pink": (((231, 47, 97), 2), ((214, 29, 79), 3), ((160, 24, 66), 4)),
          "yellow": (((178, 132, 4), 3), ((150, 108, 4), 3), ((118, 84, 14), 4), ((92, 62, 16), 4)),
          "violet": (((215, 74, 249), 1), ((236, 72, 242), 1), ((173, 36, 210), 2), ((198, 26, 200), 2), ((122, 18, 152), 3))}
NOT_PROVEN = [
    "That every drawing is right: look at each one enlarged. Follow every hand up its own arm to its shoulder and every "
    "foot up its own leg to the hip; count them.",
    "That the move reads: play look.webp at the game's size and speed, then the drawings one by one.",
    "That things keep their size: compare the length of a weapon and the size of the head in every drawing.",
]


class Drawing(NamedTuple):
    """One drawing in dots: x = dots from the figure's anchor to its left edge, y = dots from the ground up to its lowest row."""
    name: str
    rgba: np.ndarray
    x: int
    y: int

    @property
    def right(self) -> int:
        return self.x + self.rgba.shape[1]

    @property
    def top(self) -> int:
        return self.y + self.rgba.shape[0]


# ------------------------------------------------------------------ small helpers
def solid(rgba: np.ndarray) -> np.ndarray:
    return rgba[..., 3] > 0


def trimmed(rgba: np.ndarray) -> tuple[np.ndarray, int, int]:
    """The drawing without empty edges, and how many columns and lower rows went."""
    left, top, right, bottom = kp.box_of(solid(rgba))
    return rgba[top:bottom, left:right].copy(), left, rgba.shape[0] - bottom


def ground_from(palette: np.ndarray, key: str) -> tuple[int, int]:
    """From which lead of the key's channels a pixel is ground, and how far the figure's own colours go: a violet sleeve on a
    magenta ground must not be taken for the ground."""
    own = max(0, int(kp.lead(palette[None], KEYS[key]).max()))
    return min(200, max(GROUND, own + 40)), own


def tones_mask(rgba: np.ndarray, tones: Sequence[Sequence[int]]) -> np.ndarray:
    found = np.zeros(rgba.shape[:2], bool)
    for tone in tones:
        found |= (rgba[..., :3] == np.uint8(tone)).all(-1)
    return found & solid(rgba)


def blobs(mask: np.ndarray, least: int = 3) -> list[tuple[int, float, float, np.ndarray]]:
    """Connected places, the largest first: (dots, middle column, middle row, mask)."""
    from scipy import ndimage
    label, count = ndimage.label(mask, np.ones((3, 3)))
    found = []
    for number in range(1, count + 1):
        part = label == number
        rows, columns = np.nonzero(part)
        if len(rows) >= least:
            found.append((len(rows), float(columns.mean()), float(rows.mean()), part))
    return sorted(found, key=lambda blob: -blob[0])


def numbered(name: str) -> tuple[str, int]:
    match = re.fullmatch(r"([a-z]+)([1-9][0-9]*)", str(name))
    if not match:
        raise ValueError(f"{name!r} is no drawing: write the sheet's letters and a number, as a3")
    return match[1], int(match[2])


def grid_of(count: int) -> tuple[int, int]:
    """Columns and rows of a sheet."""
    return {1: (1, 1), 2: (2, 1), 3: (3, 1), 4: (2, 2), 5: (3, 2), 6: (3, 2), 7: (4, 2), 8: (4, 2)}[count]


def grid_words(count: int) -> str:
    columns, rows = grid_of(count)
    if rows == 1:
        return "in one row, read from left to right" if columns > 1 else "alone on the sheet"
    return f"{WORDS[rows]} rows of {WORDS[columns]}, read from left to right, then the next row"


def apart(colours: Sequence[Sequence[int]], others: np.ndarray) -> float:
    """How far these colours lie from the others (OKLab)."""
    gap = np.sqrt(((pg.to_oklab(np.array(colours))[:, None] - others[None]) ** 2).sum(-1))
    return float(gap.min(1).mean() + gap.min())


def twins(signal: Sequence[Sequence[int]], rgba: np.ndarray, part: np.ndarray) -> int:
    """How many dots of the figure, outside the dyed part, have a strong colour of the same hue as this signal colour: a lamp, an eye, a buckle."""
    def hue(lab: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        return np.degrees(np.arctan2(lab[:, 2], lab[:, 1])), np.hypot(lab[:, 1], lab[:, 2])
    tones, counts = np.unique(rgba[solid(rgba) & ~part][:, :3], axis=0, return_counts=True)
    (dye, strong), (own, strength) = hue(pg.to_oklab(np.array(signal[:3]))), hue(pg.to_oklab(tones))
    return int(counts[(strength > .6 * strong.max()) & (np.abs((dye[:, None] - own + 180) % 360 - 180).min(0) < 16)].sum())


def moved(area: Any, dx: float, dy: float) -> list:
    """An area of the plan ([left, top, right, bottom] or points) seen from another corner."""
    if len(area) == 4 and all(isinstance(v, (int, float)) for v in area):
        return [area[0] + dx, area[1] + dy, area[2] + dx, area[3] + dy]
    return [[x + dx, y + dy] for x, y in area]


def grouped(lab: np.ndarray, weight: np.ndarray, most: int, least: float = 0.) -> list[list[int]]:
    """Colours in at most `most` groups of like ones, none lighter than `least`: the two whose joining changes least go together first."""
    groups = [[i] for i in range(len(lab))]
    while len(groups) > 1:
        sizes = np.array([weight[g].sum() for g in groups], float)
        middles = np.array([(lab[g] * weight[g][:, None]).sum(0) for g in groups]) / sizes[:, None]
        gap = ((middles[:, None] - middles[None]) ** 2).sum(-1)
        np.fill_diagonal(gap, np.inf)
        one = int(sizes.argmin())
        if sizes[one] < least:
            other = int(gap[one].argmin())
        elif len(groups) > most:
            one, other = divmod(int((gap * sizes[:, None] * sizes[None] / (sizes[:, None] + sizes[None])).argmin()), len(groups))
        else:
            break
        groups = [g for i, g in enumerate(groups) if i not in (one, other)] + [groups[one] + groups[other]]
    return groups


def strays(tones: np.ndarray, counts: np.ndarray, most: int = 5) -> np.ndarray:
    """Which tones do not belong to a part: a few dots of another colour in its area (the edge of a neighbour, a buckle), neither a
    shade of a main tone nor in line with two that are shades of one another. With a signal tone of their own they would come back as patches."""
    lab = pg.to_oklab(tones)
    main = lab[[max(g, key=lambda i: counts[i]) for g in grouped(lab, counts, most, max(2, .05 * counts.sum()))]]
    near = np.sqrt(((lab[:, None] - main[None]) ** 2).sum(-1)).min(1) < .07
    for a, b in combinations(main, 2):
        if ((b - a) ** 2).sum() > .3 ** 2:                                               # white and red: what lies between them is something else
            continue
        along = ((lab - a) @ (b - a) / max(1e-9, ((b - a) ** 2).sum())).clip(-.5, 1.5)                 # a little lighter or darker still, too
        near |= np.sqrt(((lab - a - along[:, None] * (b - a)) ** 2).sum(-1)) < .045
    return ~near


def ramp(signal: str, first: int = 0, last: int = 3) -> list[tuple[int, int, int]]:
    """The tones of a signal colour and what painters make of their shade."""
    return [*SIGNALS[signal][first:last], *(colour for colour, _ in SHADED.get(signal, ())[:2])]


def ground_for(plan: dict, own: np.ndarray) -> str:
    """The flat ground: far from the figure's colours, and one that leaves clear signal colours for the parts that are dyed at the same time."""
    marks, moves = plan.get("marks") or {}, [m for m in plan["moves"].values() if isinstance(m, dict)]
    count = min(5, max((len(m["marks"] if isinstance(m.get("marks"), list) else marks) for m in moves), default=0))
    if not count:
        return kp.far_key(own)
    lab = pg.to_oklab(own)

    def worth(key: str) -> float:
        clear = sorted((apart(ramp(name), lab) for name, tones in SIGNALS.items() if kp.lead(np.array([tones]), KEYS[key]).max() <= 24), reverse=True)
        return min(clear[count - 1] if len(clear) >= count else 0., apart([KEYS[key]], lab))
    return max(KEYS, key=worth)


# ------------------------------------------------------------------ the plan
class Work:
    """The plan and what was made so far."""

    def __init__(self, path: Path):
        self.path, self.base = path, path.parent
        plan = forge_core.read_json(path, strict=True)
        if not isinstance(plan, dict):
            raise ValueError(f"{path.name}: not a plan")
        for field in ("sprite", "who"):
            if not isinstance(plan.get(field), str) or not plan[field].strip():
                raise ValueError(f"{path.name}: needs \"{field}\"")
        for field in ("moves", "sheets"):
            if not isinstance(plan.get(field), dict) or not plan[field]:
                raise ValueError(f"{path.name}: needs \"{field}\"")
        self.plan = plan
        sprite = pixel_edit.load_cells(self.base / plan["sprite"])
        self.sprite, self.cut_left, _ = trimmed(sprite)
        self.cut_top = kp.box_of(solid(sprite))[1]
        self.anchor = int(round(kp.foot_middle(solid(self.sprite))))
        own = np.unique(self.sprite[solid(self.sprite)][:, :3], axis=0)
        if len(own) > 160:
            raise ValueError(f"{plan['sprite']} has {len(own)} colours: it is no finished pixel sprite (master_still.py, "
                             "pixel_look.py and key_poses.py design make one)")
        self.key = plan.get("key") or ground_for(plan, own)
        if self.key not in KEYS:
            raise ValueError(f"\"key\" is one of {', '.join(KEYS)}")
        self.own = own
        self.marks, self.now = self._marks(), {}
        self._colours()
        self._read: dict[str, dict] = {}
        self._made: dict[str, Drawing] = {}
        self._edge: dict[str, int] = {}
        self.dyed = self._dyed()

    def _colours(self) -> None:
        """The colours a painting is read with: the sprite's own ones and those of the dyed parts."""
        marks = self.marks.values()
        self.palette = np.unique(np.concatenate([self.own] + [np.array(m["signal"]) for m in marks]), axis=0)
        self.shaded = []
        for mark in marks:
            first, last = SIGNALS[mark["name"]].index(mark["signal"][0]), len(mark["signal"]) - 1
            self.shaded += [(colour, mark["signal"][min(last, max(0, step - first))]) for colour, step in SHADED.get(mark["name"], ())]

    def use(self, move: str) -> None:
        """Only the marks this move works with ("marks" of the move, else all) are dyed and spoken of."""
        self.now = self.move(move)
        named = self.now.get("marks")
        if named is not None:
            if set(named) - set(self.marks):
                raise ValueError(f"move {move}: \"marks\" names marks of the plan: {', '.join(self.marks) or 'there are none'}")
            self.marks = {name: mark for name, mark in self.marks.items() if name in named}
            self._colours()
            self.dyed = self._dyed()
            self._made.pop("sprite", None)

    def say(self, text: Any) -> str:
        """A sentence of the plan: {name of a mark} becomes its colour and its name."""
        def named(match: re.Match) -> str:
            if match[1] not in self.marks:
                raise ValueError(f"{match[0]} names no mark of this move (it has {', '.join(self.marks) or 'none'})")
            return f"{self.marks[match[1]]['name'].upper()} {match[1]}"
        return re.sub(r"\{([^{}]+)\}", named, str(text)).strip().rstrip(".")

    # ---- parts that are dyed while everything is painted
    def _marks(self) -> dict[str, dict]:
        marks, taken = {}, [np.array([KEYS[self.key]])]
        for name, given in (self.plan.get("marks") or {}).items():
            if "area" not in given:
                raise ValueError(f"mark {name!r}: needs \"area\", the place of this part in the sprite")
            area = pixel_edit.inside(self.sprite.shape, self._in_sprite(given["area"]))
            chosen = area & pixel_edit.of_colours(self.sprite, given.get("colors"))
            if given.get("without"):                                                  # a buckle, a pattern that keeps its colours
                chosen &= ~pixel_edit.of_colours(self.sprite, given["without"])
            if not given.get("colors"):                                               # not the dark line round it
                chosen &= pixel_edit.brightness(self.sprite) > 52
            if chosen.sum() < 4:
                raise ValueError(f"mark {name!r}: nothing of this part lies in its area")
            tones, counts = np.unique(self.sprite[chosen][:, :3], axis=0, return_counts=True)
            order = np.argsort(-pixel_edit.brightness(tones), kind="stable")
            tones, counts = tones[order], counts[order]
            strange, lab = strays(tones, counts), pg.to_oklab(tones)
            ramp_of = np.nonzero(~strange)[0]                                         # its own tones, light to dark
            pale = int(counts.argmax() == ramp_of[0])                                 # a part that is mostly its lightest tone would become pale: leave the palest signal tone out
            groups = [ramp_of[g] for g in grouped(lab[ramp_of], np.sqrt(counts[ramp_of]), 5 - pale)]
            best = sorted((g[counts[g].argmax()] for g in groups))                    # the commonest of each group, light to dark
            groups = sorted(groups, key=lambda g: g[counts[g].argmax()])
            steps = min(5 - pale, max(3, len(groups)))
            slot = np.zeros(len(tones), int)
            for number, group in enumerate(groups):
                slot[group] = round(number * (steps - 1) / max(1, len(groups) - 1))
            slot[strange] = slot[ramp_of[((lab[strange][:, None] - lab[ramp_of][None]) ** 2).sum(-1).argmin(1)]]
            back = [tuple(int(v) for v in tones[best[round(step * (len(best) - 1) / (steps - 1))]]) for step in range(steps)]
            others = pg.to_oklab(np.concatenate([self.own] + taken))
            free = {}
            for signal, colours in SIGNALS.items():
                if signal not in {m["name"] for m in marks.values()} and kp.lead(np.array([colours]), KEYS[self.key]).max() <= 24:
                    free[signal] = apart(ramp(signal, pale, pale + steps), others)
            if not free and not given.get("signal"):
                raise ValueError(f"mark {name!r}: no signal colour is left; let every move name the \"marks\" it needs, five at most")
            signal = given.get("signal") or max(free, key=free.get)
            if signal not in SIGNALS or signal in {m["name"] for m in marks.values()}:
                raise ValueError(f"mark {name!r}: \"signal\" is one of {', '.join(SIGNALS)}, a different one for every mark")
            colours = SIGNALS[signal][pale:pale + steps]
            taken.append(np.array(colours))
            marks[name] = {"name": signal, "signal": [tuple(c) for c in colours], "back": back, "cells": chosen,
                           "to": {tuple(int(v) for v in tone): colours[slot[i]] for i, tone in enumerate(tones)},
                           "beside": np.unique(self.sprite[area & ~chosen & solid(self.sprite)][:, :3], axis=0),
                           "tones": [tuple(int(v) for v in t) for t in tones], "twins": twins(colours, self.sprite, chosen), "hand": str(given.get("hand") or "").strip(),
                           "of": 0 if given.get("colors") else int((area & solid(self.sprite)).sum())}
        return marks

    def _in_sprite(self, area: Any) -> Any:
        """Areas of the plan count from the corner of the sprite's file; here the sprite is trimmed."""
        return moved(area, -self.cut_left, -self.cut_top)

    def _dyed(self) -> np.ndarray:
        out = self.sprite.copy()
        for mark in self.marks.values():
            for own, signal in mark["to"].items():
                out[mark["cells"] & (self.sprite[..., :3] == np.uint8(own)).all(-1), :3] = signal
        return out

    def dyes(self) -> dict[str, list]:
        """What every signal tone stands for now; an order and its drawings take it along."""
        return {name: [[list(tone), list(own)] for tone, own in zip(mark["signal"], mark["back"])] for name, mark in self.marks.items()}

    def as_now(self, rgba: np.ndarray, dyes: dict | None) -> np.ndarray:
        """Dots dyed when a part had other tones (its "area" or this tool has changed since), in the signal tones of now."""
        out, now = rgba.copy(), self.dyes()
        for name, pairs in (dyes or {}).items():
            if name in now and pairs != now[name]:
                back = pg.to_oklab(np.array(self.marks[name]["back"]))
                for tone, own in pairs:
                    there = solid(rgba) & (rgba[..., :3] == np.uint8(tone)).all(-1)
                    out[there, :3] = self.marks[name]["signal"][int(((back - pg.to_oklab(np.array([own]))) ** 2).sum(-1).argmin())]
        return out

    # ---- sheets and drawings
    def sheet(self, name: str) -> tuple[str, dict]:
        entry = self.plan["sheets"].get(name)
        if not isinstance(entry, dict):
            raise ValueError(f"the plan has no sheet {name!r}")
        if not re.fullmatch(r"[a-z]+", name):
            raise ValueError(f"sheet {name!r}: name a sheet with small letters")
        kinds = [kind for kind in KINDS if kind in entry]
        if len(kinds) != 1:
            raise ValueError(f"sheet {name}: needs one of {', '.join(KINDS)}")
        return kinds[0], entry

    def folder(self, sheet: str) -> Path:
        return self.base / str(self.plan["sheets"].get(sheet, {}).get("drawings") or sheet)

    def record(self, sheet: str) -> dict:
        if sheet not in self._read:
            self.sheet(sheet)
            path = self.folder(sheet) / "drawings.json"
            if not path.is_file():
                raise ValueError(f"the drawings of sheet {sheet} are not there yet ({path.as_posix()}); read its painting first")
            record = forge_core.read_json(path, strict=True)
            if record.get("schema") != DRAWINGS_SCHEMA:
                raise ValueError(f"{path.as_posix()} was not written by painted_motion.py read")
            self._read[sheet] = record
        other = {name: colour for name, colour in (self._read[sheet].get("marks") or {}).items() if name in self.marks and self.marks[name]["name"] != colour}
        if other:
            raise ValueError(f"the drawings of sheet {sheet} are dyed in other signal colours ({other}) than the plan gives now; write them into its marks (\"signal\")")
        return self._read[sheet]

    def move_of(self, sheet: str) -> str:
        """The move a sheet belongs to."""
        kind, entry = self.sheet(sheet)
        if kind == "keys":
            name = entry["keys"]
        elif "move" in entry:
            name = entry["move"]
        elif kind == "fit":
            name = self.move_of(entry["fit"])
        else:
            named = [v for b in entry[kind] if b for v in ((b["from"], b["to"]) if kind == "between" else (b,)) if v != "sprite"]
            if not named:
                raise ValueError(f"sheet {sheet}: it names only the finished sprite; say the \"move\" it belongs to")
            name = self.move_of(numbered(named[0])[0])
        if name not in self.plan["moves"]:
            raise ValueError(f"sheet {sheet}: the plan has no move {name!r}")
        return name

    def move(self, name: str) -> dict:
        move = self.plan["moves"][name]
        if not isinstance(move, dict) or not str(move.get("what") or "").strip():
            raise ValueError(f"move {name}: needs \"what\", the move in one sentence")
        return move

    def repaired(self, name: str, rgba: np.ndarray) -> tuple[np.ndarray, int, int]:
        """A drawing with the "repairs" of the plan, and how many columns and rows it grew to the left and downwards."""
        edits = (self.plan.get("repairs") or {}).get(name)
        if not edits:
            return rgba, 0, 0
        steps, left, low = edits["edits"] if isinstance(edits, dict) and isinstance(edits.get("edits"), list) else edits, 0, 0
        try:
            if isinstance(steps, list) and any(isinstance(step, dict) and "grow" in step for step in steps):
                sides = steps[0].get("grow") if isinstance(steps[0], dict) and len(steps[0]) == 1 else None
                if not isinstance(sides, list) or len(sides) != 4 or not all(type(v) is int and 0 <= v <= 512 for v in sides) or any("grow" in step for step in steps[1:]):
                    raise ValueError("\"grow\" is [left, top, right, bottom], the dots to lay round the drawing, and stands once, as the first repair")
                left, low = sides[0], sides[3]
                rgba = np.pad(rgba, ((sides[1], sides[3]), (sides[0], sides[2]), (0, 0)))
                steps = steps[1:]
                edits = {**edits, "edits": steps} if isinstance(edits, dict) else steps
            if steps:
                rgba, _ = pixel_edit.edited(rgba, edits)
        except ValueError as error:
            raise ValueError(f"repairs of {name}: {error}") from None
        return rgba, left, low

    def edge(self, name: str) -> int:
        """How many columns the left edge of a drawing went to the right by its repairs: what hangs on it does not follow them."""
        return self._edge.get(self.drawing(name).name, 0)

    def hangs_on(self, name: str) -> list[str]:
        """The drawings by which a drawing was placed, the nearest first: it goes along when one of them is moved."""
        chain = []
        while name != "sprite":
            name = self.record(numbered(name)[0])["drawings"][name].get("link") or "sprite"
            chain.append(name)
        return chain

    def drawing(self, name: str) -> Drawing:
        if name not in self._made:
            if name == "sprite":
                self._made[name] = Drawing(name, self.dyed, -self.anchor, 0)
                return self._made[name]
            sheet, _ = numbered(name)
            record = self.record(sheet)
            if record["kind"] == "keys":
                raise ValueError(f"{name}: the drawings of a \"keys\" sheet have no size yet; paint a \"fit\" sheet over them")
            place = record["drawings"].get(name)
            if place is None:
                raise ValueError(f"sheet {sheet} has no drawing {name} (it has {', '.join(record['drawings'])})")
            rgba = self.as_now(pixel_edit.load_cells(self.folder(sheet) / place["file"]), record.get("dyes"))
            rgba, more, under = self.repaired(name, rgba)
            x = place["dx"] + int((self.plan.get("put") or {}).get(name, 0))
            if place.get("link"):
                x += self.drawing(place["link"]).x + (place["edge"] - self.edge(place["link"]) if "edge" in place else 0)
            y = int((self.plan.get("air") or {}).get(name, place["y"]))
            rgba, left, low = trimmed(rgba)
            self._made[name], self._edge[name] = Drawing(name, rgba, int(x + left - more), int(y + low - under)), int(left - more)
        return self._made[name]

    # ---- words every order shares
    def sentence(self, field: str) -> str:
        """A sentence of the plan; a move may have its own "limbs" or "keep"."""
        return self.say(self.now.get(field) or self.plan.get(field) or "")

    def what(self, name: str) -> str:
        return self.say(self.move(name)["what"])

    def rules(self) -> str:
        """Which limb is which, what is dyed, what every drawing has."""
        parts = []
        if self.sentence("limbs"):
            parts.append(f"Which limb is which: {self.sentence('limbs')}. No limb is missing, none is there twice, none changes its colour.")
        if self.marks:
            named = "; ".join(f"the {name} is {mark['name'].upper()}" + (", a flat glove without any drawing in it" if mark["hand"] else "")
                              for name, mark in self.marks.items())
            gloves = sum(bool(mark["hand"]) for mark in self.marks.values())
            whole = "from where it grows out of the body to its end" if gloves < len(self.marks) else "from the wrist on"
            whole += ", a glove from the wrist on" if 0 < gloves < len(self.marks) else ""
            parts.append(f"Some parts are DYED, only so that nobody mixes them up: {named}. In every drawing the whole part keeps its colour, "
                         f"{whole}, with the same few tones as in the finished sprite, and nothing else has "
                         "that colour. No drawing has the same dyed part twice; what lies behind the body is hidden there.")
        if self.sentence("keep"):
            parts.append(f"In every drawing: {self.sentence('keep')}.")
        return "\n\n".join(parts)


# ------------------------------------------------------------------ the pictures an order sends along
def on_ground(rgba: np.ndarray, key: str) -> np.ndarray:
    page = np.empty((*rgba.shape[:2], 3), np.uint8)
    page[...] = KEYS[key]
    page[solid(rgba)] = rgba[solid(rgba)][:, :3]
    return page


def portrait(work: Work) -> Image.Image:
    """The finished sprite, enlarged."""
    high, wide = work.dyed.shape[:2]
    side = max(high, wide)
    zoom = min(16, 880 // side) if side <= 293 else max(1, 944 // side)
    page = Image.new("RGB", (1024, 1024), KEYS[work.key])
    large = Image.fromarray(work.dyed, "RGBA").resize((wide * zoom, high * zoom), Image.Resampling.NEAREST)
    page.paste(large, ((1024 - large.width) // 2, 952 - large.height), large)
    return page


class Page:
    """A sheet on its lattice of dots. Every place has an origin: the column of the figure's anchor and the ground row."""

    def __init__(self, size: Sequence[int], cell: int, key: str):
        self.size, self.cell, self.key = tuple(size), cell, key
        self.columns, self.rows = size[0] // cell, size[1] // cell
        self.dots = np.empty((self.rows, self.columns, 3), np.uint8)
        self.dots[...] = KEYS[key]

    def lay(self, drawing: Drawing, origin: Sequence[int]) -> None:
        high, wide = drawing.rgba.shape[:2]
        left, bottom = origin[0] + drawing.x, origin[1] - drawing.y
        part = self.dots[bottom - high:bottom, left:left + wide]
        part[solid(drawing.rgba)] = drawing.rgba[solid(drawing.rgba)][:, :3]

    def picture(self) -> Image.Image:
        page = Image.new("RGB", self.size, KEYS[self.key])
        page.paste(Image.fromarray(self.dots).resize((self.columns * self.cell, self.rows * self.cell), Image.Resampling.NEAREST))
        return page


def layout(boxes: Sequence[Sequence[int] | None], size: Sequence[int], columns: int, gap: int = GAP) -> tuple[int, list]:
    """boxes: (left, right, low, high) of every place in dots round its anchor on the ground, None = the place stays empty.
    Returns the largest cell at which all fit, and every place's origin (anchor column, ground row) on the sheet."""
    rows = [list(range(start, min(start + columns, len(boxes)))) for start in range(0, len(boxes), columns)]
    known = [box for box in boxes if box]
    usual = [round(float(np.median([box[k] for box in known]))) for k in range(4)]
    for cell in CELLS:
        wide, high = size[0] // cell, size[1] // cell
        full = [boxes[i] or usual for i in range(len(boxes))]
        above = [max(max(full[i][3], 1) for i in row) for row in rows]
        below = [max(max(-full[i][2], 0) for i in row) for row in rows]
        room = (high - sum(above) - sum(below)) // (len(rows) + 1)
        gaps = [(wide - sum(full[i][1] - full[i][0] for i in row)) // (len(row) + 1) for row in rows]
        if room < 3 or min(gaps) < gap:
            continue
        origins: list = []
        ground = 0
        for number, row in enumerate(rows):
            ground += room + above[number]
            x = gaps[number]
            for i in row:
                origins.append((x - full[i][0], ground))
                x += full[i][1] - full[i][0] + gaps[number]
            ground += below[number]
        return cell, origins
    widest = max(sum((boxes[i] or usual)[1] - (boxes[i] or usual)[0] for i in row) for row in rows)
    raise ValueError(f"these drawings do not fit on one sheet ({widest} dots in one row, {size[0] // CELLS[-1]} are there): "
                     "put fewer on it")


def box_round(*drawings: Drawing) -> tuple[int, int, int, int]:
    return (min(d.x for d in drawings), max(d.right for d in drawings), min(d.y for d in drawings), max(d.top for d in drawings))


# ------------------------------------------------------------------ the words of an order
def manner(work: Work, page: Page | None, what: str = "first") -> str:
    """The end of every order: how it is drawn, and the ground."""
    size = page.size if page else SHEET
    grid = ("" if page is None else
            f" The finished picture is {size[0]} x {size[1]} points large, as the {what} picture is, and every square pixel in it is exactly "
            f"{page.cell} x {page.cell} points: {page.columns} squares across, {page.rows} down, on the same squares as there.")
    return ("Crisp pixel art in exactly the manner of the finished sprite: the same number of clear tones to a material, clusters of the same "
            "size, the same kind of outline, strong contrast. No blur, no motion blur, no soft gradients, no glow, no grain, no dithering, no "
            f"single stray pixels.{grid} The ground is one flat colour, pure {work.key} {KEYS[work.key]}, everywhere, also between the limbs. No "
            f"{work.key} on the figure. No shadow, no dust, no sparks, no arc of a blow, no text, no numbers, no frames, no lines between the "
            "drawings.")


def listed(work: Work, texts: Sequence[str | None]) -> str:
    return "\n".join(f"{number}. {work.say(text)}." for number, text in enumerate(texts, 1) if text)


def how_far(at: Any) -> str:
    """Where between its two neighbours a drawing lies, in words."""
    if not isinstance(at, (int, float)) or not 0 <= at < 1:
        raise ValueError(f"\"at\" is how far the drawing lies from \"from\" to \"to\", from 0 to 1, not {at!r}")
    if at == 0:
        return "the same pose a moment later"
    if .45 <= at <= .55:
        return "halfway"
    share = {.25: "a quarter", .33: "one third", .67: "two thirds", .75: "three quarters"}
    near = share[min(share, key=lambda value: abs(value - at))]
    return f"{near} of the way, " + ("still closer to BEFORE" if at < .5 else "already closer to AFTER")


def moment(item: dict) -> str:
    """How far a drawing lies between its neighbours, then what it shows; a sentence that begins with that itself stays as it is."""
    far, say = how_far(item.get("at", .5)), str(item["say"]).strip()
    return say if say.lower().startswith(far.split(" of the way")[0]) else f"{far}: {say}"


def view_of(work: Work) -> str:
    return work.sentence("view") or "seen exactly from the side, facing RIGHT"


def ask_keys(work: Work, name: str, entry: dict, size: Sequence[int]) -> tuple[str, list, dict]:
    move = work.move(entry["keys"])
    texts = move.get("keys")
    if not isinstance(texts, list) or not 2 <= len(texts) <= 8 or not all(isinstance(t, str) and t.strip() for t in texts):
        raise ValueError(f"move {entry['keys']}: \"keys\" are two to eight sentences, one a drawing; six are usual")
    measure_box(work)                                                                      # read will need it: say so before anything is painted
    count, (columns, rows) = len(texts), grid_of(len(texts))
    high, wide = work.dyed.shape[:2]
    room = move.get("room") or [round(max(1.3 * wide, .95 * high)), round(1.15 * high)]

    def fits(cell: int, across: int, up: int) -> bool:
        return columns * (across + GAP) <= size[0] // cell and rows * (up + 4) <= size[1] // cell
    cell = next((c for c in CELLS if fits(c, *room)), CELLS[-1] if fits(CELLS[-1], wide, high) else next((c for c in SMALL if fits(c, *room)), 0))
    if not cell:
        raise ValueError(f"move {entry['keys']}: {WORDS[count]} drawings of a figure of {wide} x {high} dots do not fit on one sheet; say the move in fewer sentences")
    small = move.get("small")
    if small is not None and not (isinstance(small, str) and small.strip()):
        raise ValueError(f"move {entry['keys']}: \"small\" says how far the figure moves, in its own measures: \"the head sinks only by the distance from the eye to the chin\"")
    measure = Page(size, cell, work.key)
    measure.lay(work.drawing("sprite"), (measure.columns // 2, round(measure.rows * .7)))
    text = "\n\n".join(part for part in [
        f"Create exactly ONE image of {size[0]} x {size[1]} points: a sheet with {WORDS[count]} drawings of one figure, {grid_words(count)}.",
        f"The FIRST attached picture is the finished sprite of this figure, enlarged, already accepted: {work.sentence('who')}. All "
        f"{WORDS[count]} drawings are this same figure by the same hand, {view_of(work)}, with the same shapes, materials, markings and "
        "colours, the same outline, the same face and the same amount of detail.",
        f"The SECOND attached picture is exactly as large as your sheet and shows the same figure once, at the size it must have in your "
        f"sheet, on square pixels of {cell} x {cell} points. " + (
            "It is a measure: head, body, limbs and held things of all drawings are exactly as large as there. And it is the stance: in ALL "
            "drawings the figure stays in it, on the same feet at the same places, its legs as long and as bent as there. It never stands up "
            "straighter and never squats." if small else
            "It is only a measure: head, body, limbs and held things of all drawings are "
            "exactly as large as there. Do not repeat its stance: every drawing has a pose of its own."),
        f"The sheet shows {work.what(entry['keys'])}:\n{listed(work, texts)}",
        small and f"THE MOVEMENT IS SMALL: {work.say(small.strip().rstrip('.'))}. But the whole body takes part: legs, hips, back, chest, "
        "shoulders, every limb and the head are a little different in every drawing.",
        work.rules(),
        "What stands on the ground stands on one invisible line in each row; what is in the air hangs above that line. There is empty "
        "ground between the drawings: none touches its neighbour or the edge, nothing is cut off. " + (
            "Quiet drawings with true weight, as a careful animator draws a figure that breathes: the trunk leads, limbs and head follow a "
            "moment later, what hangs loose comes last." if small else
            "Clear strong silhouettes and true "
            "weight, like the key drawings of a master animator: the hips lead, loose cloth, hair and tails follow a moment later."),
        manner(work, None)] if part)
    return text, [("sprite", portrait(work)), ("size", measure.picture())], {"count": count, "cell": cell}


def balanced(widths: Sequence[int], columns: int) -> list[int]:
    """In which order the drawings are laid on two rows: as they come, or, when one row would be too long, the split whose
    longer row is the shortest."""
    count = len(widths)
    if count <= columns:
        return list(range(count))
    first = tuple(range(columns))

    def longest(row: Sequence[int]) -> int:
        return max(sum(widths[i] for i in row), sum(widths[i] for i in range(count) if i not in row))
    best = min(combinations(range(count), columns), key=lambda row: (longest(row), row != first))
    if longest(first) <= 1.08 * longest(best):
        best = first
    return [*best, *(i for i in range(count) if i not in best)]


def scaled(rgba: np.ndarray, factor: float) -> np.ndarray:
    """A painted drawing made smaller by areas; the colours of its rim come from inside it."""
    from scipy import ndimage
    mask = solid(rgba)
    inner = ndimage.binary_erosion(mask, iterations=1)
    near = ndimage.distance_transform_edt(~(inner if inner.any() else mask), return_distances=False, return_indices=True)
    size = max(1, round(rgba.shape[1] * factor)), max(1, round(rgba.shape[0] * factor))
    colours = Image.fromarray(rgba[near[0], near[1], :3]).resize(size, Image.Resampling.BOX)
    shape = np.array(Image.fromarray(np.uint8(mask * 255)).resize(size, Image.Resampling.BOX)) > 110
    return np.dstack([np.array(colours), np.uint8(shape * 255)])


def as_dots(rgba: np.ndarray, factor: float, work: Work) -> np.ndarray:
    """A free drawing on the dots of the sprite and in its colours: every dot takes the middle colour of its points, not a
    mixture. On a rough with mixed dots a painter settles on larger squares of its own."""
    from scipy import ndimage
    there = solid(rgba)
    inner = ndimage.binary_erosion(there, iterations=1)
    near = ndimage.distance_transform_edt(~(inner if inner.any() else there), return_distances=False, return_indices=True)
    high, wide, fine = max(1, round(rgba.shape[0] * factor)), max(1, round(rgba.shape[1] * factor)), 6
    rows, columns = (np.minimum((np.arange(count * fine) + .5) / fine / factor, side - 1).astype(int) for count, side in ((high, rgba.shape[0]), (wide, rgba.shape[1])))
    points = rgba[near[0], near[1], :3][rows][:, columns].reshape(high, fine, wide, fine, 3).transpose(0, 2, 1, 3, 4).reshape(high, wide, fine * fine, 3)
    shape = there[rows][:, columns].reshape(high, fine, wide, fine).mean((1, 3)) > .43
    colours = np.median(points, 2)
    return in_own_colours(colours, shape, work.palette, work.shaded)[0]


def free_drawings(work: Work, name: str, entry: dict) -> list[Drawing]:
    """The drawings of a "keys" sheet, brought to the size and the dots of the sprite."""
    source = entry["fit"]
    record = work.record(source)
    if record["kind"] != "keys":
        raise ValueError(f"sheet {name}: \"fit\" names a sheet of \"keys\"")
    usual = float(entry.get("cell") or record["cell"])
    each, only = entry.get("each") or {}, entry.get("only") or list(record["drawings"])
    if not set(only) <= set(record["drawings"]):
        raise ValueError(f"sheet {name}: \"only\" names drawings of sheet {source}: {', '.join(record['drawings'])}")
    drawings = []
    for key, value in record["drawings"].items():
        if key not in only:
            continue
        with Image.open(work.folder(source) / value["file"]) as opened:
            rgba, _, under = work.repaired(key, np.array(opened.convert("RGBA")))              # in points, before it is made small
        factor = 1 / float(each.get(key, usual))
        small, left, low = trimmed(as_dots(rgba, factor, work))
        drawings.append(Drawing(key, small, -round(small.shape[1] / 2), round((value["up"] - under) * factor) + low))
    return drawings


def ask_fit(work: Work, name: str, entry: dict, size: Sequence[int], again: bool = False) -> tuple[str, list, dict]:
    """again: over the drawings this sheet had when it was read last."""
    move_name = work.move_of(name)
    move = work.move(move_name)
    drawings = [Drawing(key, d.rgba, -round(d.rgba.shape[1] / 2), d.y) for key in work.record(name)["drawings"] for d in (work.drawing(key),)] if again else free_drawings(work, name, entry)
    columns, _ = grid_of(len(drawings))
    order = balanced([d.rgba.shape[1] for d in drawings], columns)
    cell, origins = layout([box_round(drawings[i]) for i in order], size, columns)
    page = Page(size, cell, work.key)
    for i, origin in zip(order, origins):
        page.lay(drawings[i], origin)
    count = len(drawings)
    wrong = {} if again else entry.get("wrong") or {}                                    # the second time it is already right
    places = [f"{name}{numbered(drawings[i].name)[1]}" for i in order]
    if not isinstance(wrong, dict) or set(wrong) - set(places):
        raise ValueError(f"sheet {name}: \"wrong\" says what is wrong in the rough of a drawing: {{\"{places[0]}\": \"...\"}}; it has {', '.join(sorted(places))}")
    sentences = [move["keys"][numbered(drawings[i].name)[1] - 1] for i in order]
    sentences = [f"{say.strip().rstrip('.')}. HERE THE ROUGH IS WRONG, paint it right: {wrong[place]}" if wrong.get(place) else say for say, place in zip(sentences, places)]
    text = "\n\n".join(part for part in [
        f"The FIRST attached picture is the rough of a sprite sheet: one figure, {WORDS[count]} drawings, {grid_words(count)}, moments of "
        f"{work.what(move_name)}. Every pose, size, place, lean and overlap in it is right{', but for what is said below,' if wrong else ','} and it stands on the right squares of {cell} x "
        f"{cell} points, but a machine brought it there: lines are thick here and thin there, edges have wrong steps, small things are "
        f"smudged. The SECOND attached picture shows the finished sprite of the same figure, enlarged: {work.sentence('who')}.",
        "Paint the FIRST picture as the finished sheet, in the hand of the SECOND picture: the same figure in every drawing, the same face, "
        "the same materials and markings, the same colours, the same outline, the same amount of detail. Keep in every drawing exactly the "
        "size, the place, the pose, the lean of the body, each limb and each held thing of the first picture.",
        f"The drawings:\n{listed(work, sentences)}",
        work.rules(),
        "The face is clean and easy to read in every drawing: what belongs to it, eyes above all, has the shape, the size and the place it has in the second picture.",
        manner(work, page)] if part)
    places = [{"name": place, "origin": list(origins[at]), "box": list(box_round(drawings[i]))} for at, (place, i) in enumerate(zip(places, order))]
    return text, [("rough", page.picture()), ("sprite", portrait(work))], {"cell": cell, "places": places}


def between_entry(name: str, item: Any) -> dict:
    if not isinstance(item, dict) or not {"from", "to", "say"} <= set(item) or not str(item["say"]).strip():
        raise ValueError(f"sheet {name}: every place of \"between\" is {{\"from\": \"a1\", \"to\": \"a2\", \"at\": 0.5, \"say\": \"...\"}} or null")
    return item


def ask_between(work: Work, name: str, entry: dict, size: Sequence[int]) -> tuple[str, list, dict]:
    items = entry["between"]
    if not isinstance(items, list) or not 1 <= len(items) <= 8 or not any(items):
        raise ValueError(f"sheet {name}: \"between\" lists one to eight places")
    pairs = [(work.drawing(i["from"]), beside(work, i["from"], i["to"])) if i and between_entry(name, i) else None for i in items]
    columns, _ = grid_of(len(items))
    cell, origins = layout([box_round(*pair) if pair else None for pair in pairs], size, columns)
    before, after = Page(size, cell, work.key), Page(size, cell, work.key)
    for pair, origin in zip(pairs, origins):
        if pair:
            before.lay(pair[0], origin)
            after.lay(pair[1], origin)
    count = sum(1 for item in items if item)
    what = work.say(entry["what"]) if entry.get("what") else work.what(work.move_of(name))
    drawings = f"{WORDS[count]} drawing{'s' if count > 1 else ''}"
    text = "\n\n".join(part for part in [
        f"Three pictures are attached. The FIRST shows {WORDS[count]} finished sprite drawing{'s' if count > 1 else ''} of one figure, "
        f"{grid_words(len(items))}: moments BEFORE. The SECOND shows, place by place in the same order, the moments that come right AFTER them. "
        f"The THIRD shows the finished sprite of the same figure, enlarged: {work.sentence('who')}. All belong to {what}.",
        f"From each BEFORE to its AFTER the figure still jumps. Paint the {drawings} missing between them, as a careful animator does it: one "
        f"new sheet of the same size, each new drawing at the place of its BEFORE" + ("; a place that is empty there stays empty ground" if count < len(items) else "")
        + ":\n" + listed(work, [moment(item) if item else None for item in items]),
        "Every new drawing is a true in-between: the line of the back, the height of hips, shoulders and head, each single limb and each held "
        "thing lie between BEFORE and AFTER. A foot that stands on the same spot in both pictures stands on that spot in the new drawing too. "
        "Do not repeat BEFORE or AFTER. The figure is exactly as large as in the first two pictures: the same hand, the same face, the same "
        "materials, the same colours, the same outline, the same amount of detail.",
        work.rules(),
        "Before you finish, look at every drawing once more: is every limb there, once, and does it grow from the right place? If not, paint "
        "that drawing again.",
        manner(work, before)] if part)
    places, number = [], 0
    for item, origin, pair in zip(items, origins, pairs):
        if item:
            number += 1
            places.append({"name": f"{name}{number}", "origin": list(origin), "box": list(box_round(*pair)), "link": item["from"], "at": pair[0].x - work.edge(item["from"]), "next": pair[1].x})
    return text, [("before", before.picture()), ("after", after.picture()), ("sprite", portrait(work))], {"cell": cell, "places": places}


def beside(work: Work, first: str, second: str) -> Drawing:
    """The drawing `second` where it stands seen from `first`: at the end of a move the next round starts farther on."""
    a, b = work.drawing(first), work.drawing(second)
    if work.now.get("loop"):
        return b
    shift, share = feet_shift(a, b)
    if share >= .5 and abs(shift) > 24 and abs((a.x + a.right) / 2 - (b.x + b.right) / 2) > 24:
        return b._replace(x=b.x + shift)
    return b


def ask_even(work: Work, name: str, entry: dict, size: Sequence[int]) -> tuple[str, list, dict]:
    ends, texts = entry["even"], entry.get("say")
    if not isinstance(ends, list) or len(ends) != 2 or not isinstance(texts, list) or not 1 <= len(texts) <= 6 or not all(str(t).strip() for t in texts):
        raise ValueError(f"sheet {name}: \"even\" names the first and the last drawing, \"say\" one to six sentences for those between")
    first, last = work.drawing(ends[0]), beside(work, *ends)
    count = len(texts) + 2
    columns, _ = grid_of(count)
    cell, origins = layout([box_round(first, last)] * count, size, columns)
    page = Page(size, cell, work.key)
    page.lay(first, origins[0])
    page.lay(last, origins[-1])
    high = [first.top, last.top]
    heights = [round(high[0] + (high[1] - high[0]) * step / (count - 1)) for step in range(1, count - 1)]
    what = work.say(entry["what"]) if entry.get("what") else work.what(work.move_of(name))
    text = "\n\n".join(part for part in [
        f"The FIRST attached picture is an unfinished sprite sheet of one figure: {WORDS[count]} places, {grid_words(count)}. The first place "
        f"and the last place are finished; the {WORDS[count - 2]} between them are still empty. The SECOND attached picture shows the finished "
        f"sprite of the same figure, enlarged: {work.sentence('who')}.",
        f"The sheet is one movement in {WORDS[count]} drawings: {what}. Paint the complete sheet: the first and the last drawing as they are, "
        f"and the {WORDS[count - 2]} that are missing between them, as a careful animator does it.",
        "The movement is EVEN: from each drawing to the next the head, the hips, the hands and the feet go on by the same amount, always the "
        f"same way. The figure is {high[0]} squares high in the first place and {high[1]} in the last, so it is about "
        f"{', '.join(map(str, heights))} squares high in the places between. None of these looks like the first or like the last.\n"
        + "\n".join(f"{number}. {work.say(t)}." for number, t in enumerate(texts, 2)),
        "A foot that stands on the same spot in the first and in the last drawing stands on that spot in all of them. There is empty ground "
        "between the drawings: none touches its neighbour. The figure is exactly as large as in the first picture: the same hand, the same "
        "face, the same materials, the same colours, the same outline, the same amount of detail.",
        work.rules(),
        manner(work, page)] if part)
    places = [{"name": f"{name}{number}" if 0 < number < count - 1 else None, "origin": list(origin), "box": list(box_round(first, last)),
               "link": ends[0], "at": first.x - work.edge(ends[0]), "next": last.x} for number, origin in enumerate(origins)]
    return text, [("ends", page.picture()), ("sprite", portrait(work))], {"cell": cell, "places": places}


def ask_swap(work: Work, name: str, entry: dict, size: Sequence[int]) -> tuple[str, list, dict]:
    """The other half of a stride: the same drawings with the near and the far limbs exchanged."""
    names, say = entry["swap"], work.say(entry.get("say") or "")
    if not isinstance(names, list) or not 1 <= len(names) <= 6 or not say:
        raise ValueError(f"sheet {name}: \"swap\" lists up to six drawings of one half of a stride, \"say\" which limbs change places")
    drawings = [work.drawing(n) for n in names]
    count, (columns, _) = len(names), grid_of(len(names))
    cell, origins = layout([box_round(d) for d in drawings], size, columns)
    page = Page(size, cell, work.key)
    for drawing, origin in zip(drawings, origins):
        page.lay(drawing, origin)
    several = count > 1
    text = "\n\n".join(part for part in [
        f"The FIRST attached picture is a finished sprite sheet: {WORDS[count]} drawing{'s' if several else ''} of one figure, {grid_words(count)}, "
        f"one half of a stride of {work.what(work.move_of(name))}. The SECOND attached picture shows the finished sprite of "
        f"the same figure, enlarged: {work.sentence('who')}.",
        "Now comes the other half of the stride. It is the same movement with the near and the far limbs exchanged. Paint the same sheet once "
        "more: the same size, every drawing at the same place; head, body and everything that is carried stay exactly as they are, square pixel by "
        f"square pixel. Only this changes, in {'every drawing' if several else 'the drawing'}: {say}. Where a FARTHER limb is now, there is then the "
        "NEARER limb of the same pair in exactly that position, and where the NEARER one is now, there is then the FARTHER one in exactly that "
        "position: its bend, its height above the ground, the place of its foot. A whole limb changes places, from its root at the body down to "
        "its end, in its own colours. A nearer limb lies in front of the body and hides what is behind it; a farther limb lies behind the body "
        "and behind the nearer limb.",
        work.rules(),
        "Before you finish, count the limbs of every drawing and follow each from the body down to its end: does it keep one colour, is it at the "
        "place where the other one of its pair was? If not, paint that drawing again.",
        manner(work, page)] if part)
    places = [{"name": f"{name}{i}", "of": n, "origin": list(origin), "box": list(box_round(d)), "link": n, "at": d.x - work.edge(n)}
              for i, (n, d, origin) in enumerate(zip(names, drawings, origins), 1)]
    return text, [("half", page.picture()), ("sprite", portrait(work))], {"cell": cell, "places": places}


def ask_mend(work: Work, name: str, entry: dict, size: Sequence[int]) -> tuple[str, list, dict]:
    names, wrong = entry["mend"], entry.get("wrong")
    if not isinstance(names, list) or not 1 <= len(names) <= 6 or not isinstance(wrong, dict) or not wrong or set(wrong) - set(names):
        raise ValueError(f"sheet {name}: \"mend\" lists up to six neighbouring drawings, \"wrong\" says for some of them what has to change")
    drawings = [work.drawing(n) for n in names]
    columns, _ = grid_of(len(names))
    cell, origins = layout([box_round(d) for d in drawings], size, columns)
    page = Page(size, cell, work.key)
    for drawing, origin in zip(drawings, origins):
        page.lay(drawing, origin)
    count, bad = len(names), [i for i, n in enumerate(names, 1) if n in wrong]
    one = "in this one drawing" if count == 1 else f"only in drawing{'s' if len(bad) > 1 else ''} {', '.join(map(str, bad))}"
    text = "\n\n".join(part for part in [
        f"The FIRST attached picture is a sprite sheet: {WORDS[count]} drawing{'s of neighbouring moments' if count > 1 else ''} of one figure, "
        f"{grid_words(count)}. The SECOND attached picture shows the finished sprite of the same figure, enlarged: {work.sentence('who')}.",
        f"Paint the same sheet once more: the same size, every drawing at the same place and in the same pose, every square pixel as it is, the "
        f"faces above all. Something is wrong {one}, and this one thing is all that changes:\n"
        + "\n".join(f"{i}. {work.say(wrong[names[i - 1]])}." for i in bad),
        "The other drawings are right; take from them how that part looks." if count > len(bad) else "",
        work.rules(),
        manner(work, page)] if part)
    places = [{"name": f"{name}{bad.index(i) + 1}" if i in bad else None, "of": names[i - 1], "origin": list(origin), "box": list(box_round(d)),
               "link": names[i - 1], "at": d.x - work.edge(names[i - 1])} for i, (d, origin) in enumerate(zip(drawings, origins), 1)]
    return text, [("sheet", page.picture()), ("sprite", portrait(work))], {"cell": cell, "places": places}


def scripts(called: bool) -> tuple[str, str]:
    """The media route and this tool: by name in a file of the project, as a command in what is printed."""
    return (kp.call("route_media.py"), kp.call("painted_motion.py")) if called else ("generate2dmedia/scripts/route_media.py", "painted_motion.py")


def next_step(folder: str, references: Sequence[str], size: Sequence[int], plan: str, drawings: str, called: bool = False) -> str:
    media, own = scripts(called)
    return (f"{media} image --prompt-file {kp.place(folder + '/prompt.txt')} " + " ".join(f"--reference {kp.place(f'{folder}/{r}')}" for r in references)
            + f" --size {size[0]}x{size[1]} --out-dir NEW, then {own} read --plan {kp.place(plan)} --ask {kp.place(folder)} --painting NEW/generated.png "
              f"--output-dir {kp.place(drawings)}")


def after_read(work: Work, sheet: str, plan: Path, names: Sequence[str]) -> str:
    """What comes after a sheet that was read: the next one of its move, or the look at the whole move."""
    move, own, kind = work.move_of(sheet), scripts(True)[1], work.sheet(sheet)[0]
    look = "look at the painting: heads, arms, legs, and every hand up its own arm; then " if kind == "keys" else "look at look.png and at the painting, enlarged; then "
    sheets = list(work.plan["sheets"])
    for later in sheets[sheets.index(sheet) + 1:]:
        try:
            if work.move_of(later) == move and not (work.folder(later) / "drawings.json").is_file():
                return f"{look}{own} ask --plan {kp.place(plan)} --sheet {later} --output-dir <a new folder>"
        except (ValueError, KeyError, TypeError):                                         # a sheet that is not written to its end yet
            continue
    if kind == "keys":
        return f"{look}write a \"fit\" sheet of {sheet} into the plan and ask for it"
    order = "" if work.move(move).get("order") else f" --order \"{' '.join(names)}\""
    return f"{look}{own} check --plan {kp.place(plan)} --move {move}{order} --output-dir <a new folder>"


def cmd_ask(o: argparse.Namespace) -> dict:
    work = Work(o.plan)
    kind, entry = work.sheet(o.sheet)
    work.use(work.move_of(o.sheet))
    if o.again and kind != "fit":
        raise ValueError(f"--again belongs to a \"fit\" sheet; {o.sheet} is \"{kind}\": have the same order painted once more, or mend one drawing")
    if o.again:
        text, pictures, facts = ask_fit(work, o.sheet, entry, o.size, True)
    else:
        text, pictures, facts = {"keys": ask_keys, "fit": ask_fit, "between": ask_between, "even": ask_even, "swap": ask_swap, "mend": ask_mend}[kind](
            work, o.sheet, entry, o.size)
    if o.take:                                                                          # two equal orders at once may be refused
        text += f"\n\n(Take {o.take}.)"
    files = [f"{number}-{name}.png" for number, (name, _) in enumerate(pictures, 1)]
    warnings = []
    if kind in ("keys", "fit"):
        texts = work.move(work.move_of(o.sheet))["keys"]
        about = [str(number) for number, say in enumerate(texts, 1) if re.search(r"\b(first|second|attached|other) picture", say, re.I)]
        if about:
            warnings.append(f"sentence {', '.join(about)} of \"keys\" speaks of a picture; the same sentences stand in the order of the \"fit\" sheet, where other "
                            "pictures are attached: say what is seen instead")
    if kind == "keys":
        warnings += [f"the dye of {name!r} is {mark['name'].upper()}, and {mark['twins']} dots of the figure have nearly that colour themselves: the painter may take "
                     "one for the other. Dye fewer parts, or give this mark another \"signal\"" for name, mark in work.marks.items() if mark["twins"] >= 4]
        warnings += [f"only {int(mark['cells'].sum())} of the {mark['of']} dots in the area of {name!r} are dyed: what is as dark as the outline stays as it is. If the part "
                     "itself has such tones (a black boot, a grey hose), name its colours in \"colors\"" for name, mark in work.marks.items() if mark["cells"].sum() < .6 * mark["of"]]
    with forge_core.staged_output(o.output_dir, prefix=".painted-motion-") as folder:
        for file, (_, picture) in zip(files, pictures):
            picture.save(folder / file)
        (folder / "prompt.txt").write_text(text + "\n", encoding="utf-8", newline="\n")
        forge_core.write_json(folder / "ask.json", {
            "schema": ASK_SCHEMA, "tool": TOOL, "sheet": o.sheet, "kind": kind, "key": work.key, "size": list(o.size), "references": files,
            "marks": {name: mark["name"] for name, mark in work.marks.items()}, "dyes": work.dyes(), **facts,
            "next": next_step("<this folder>", files, o.size, "<the plan>", f"<beside the plan>/{o.sheet}"), "qa": {"status": "warn" if warnings else "pass", "warnings": warnings}})
    result = {"status": "warn" if warnings else "ok", "outputDir": o.output_dir.as_posix(), "sheet": o.sheet, "kind": kind, "cell": facts["cell"], "references": files}
    result |= {"drawings": [p["name"] for p in facts["places"] if p["name"]]} if "places" in facts else {"drawings": facts["count"]}
    return result | {"warnings": warnings, "next": next_step(o.output_dir.as_posix(), files, o.size, o.plan.as_posix(), work.folder(o.sheet).as_posix(), True)}


# ------------------------------------------------------------------ reading a painted sheet
def load_painting(path: Path, size: Sequence[int], key: str) -> np.ndarray:
    """The painting at the size it was asked for."""
    with Image.open(path) as opened:
        picture = opened.convert("RGB")
    if abs(picture.width / picture.height - size[0] / size[1]) > .02 * size[0] / size[1]:
        raise ValueError(f"the painting is {picture.width} x {picture.height}, another shape than the {size[0]} x {size[1]} asked for; paint it again")
    if picture.size != tuple(size):
        picture = picture.resize(tuple(size), Image.Resampling.NEAREST)
    pixels = np.array(picture)
    painted = kp.ground_key(pixels)
    if painted != key:
        raise ValueError(f"the painting stands on {painted}, not on {key}; paint it again")
    return pixels


def figures_on(pixels: np.ndarray, key: str, count: int, middles: Sequence[Sequence[float]] | None = None, ground: int = GROUND) -> list[np.ndarray]:
    """The drawings of a painted sheet as masks: in reading order, or, with the places they were asked at, in that order.
    Small loose things belong to the nearest drawing."""
    from scipy import ndimage
    painted = kp.lead(pixels, KEYS[key]) < ground
    label, found = ndimage.label(painted, np.ones((3, 3)))
    size = np.bincount(label.ravel(), minlength=found + 1)
    size[0] = 0
    if found < count:
        raise ValueError(f"{found} drawings are on the painting, {count} were asked for; paint it again")
    usual = float(np.median(np.sort(size)[-count:]))
    large = [int(i) for i in np.nonzero(size > .3 * usual)[0]]
    if len(large) != count:
        raise ValueError(f"{len(large)} drawings are on the painting, {count} were asked for (two that touch count as one); paint it again")
    centre = {i: c for i, c in zip(large, ndimage.center_of_mass(painted, label, large))}
    if middles is None:
        columns, rows = grid_of(count)
        row = {i: min(rows - 1, int(centre[i][0] / (pixels.shape[0] / rows))) for i in large}
        order = sorted(large, key=lambda i: (row[i], centre[i][1]))
    else:
        from scipy.optimize import linear_sum_assignment
        gap = np.array([[math.hypot(centre[i][1] - x, centre[i][0] - y) for i in large] for x, y in middles])
        order = [large[i] for i in linear_sum_assignment(gap)[1]]
    masks = [label == i for i in order]
    loose = [int(i) for i in np.nonzero((size > 12) & (size <= .3 * usual))[0]]
    if loose:
        away = np.stack([ndimage.distance_transform_edt(~mask) for mask in masks])
        for i in loose:
            part = label == i
            masks[int(away[:, part].min(1).argmin())] |= part
    return masks


def middle_colours(pixels: np.ndarray, box: Sequence[int], cell: int) -> tuple[np.ndarray, int, int, float]:
    """The colour of every square of a drawing: the lattice may lie up to half a square beside the one asked for; the one
    on which the squares are calmest is taken. box in dots. Returns colours, the first column and row, and the unrest."""
    left, top, right, bottom = box[0] - 3, box[1] - 3, box[2] + 3, box[3] + 3
    best = None
    padded = np.pad(pixels, ((cell * 4, cell * 4), (cell * 4, cell * 4), (0, 0)), mode="edge").astype(float)
    wide, high, edge = right - left, bottom - top, max(1, cell // 4)
    for dy in range(-(cell // 2), (cell + 1) // 2):
        for dx in range(-(cell // 2), (cell + 1) // 2):
            y, x = (top + 4) * cell + dy, (left + 4) * cell + dx
            part = padded[max(y, 0):y + high * cell, max(x, 0):x + wide * cell]
            if part.shape[:2] != (high * cell, wide * cell):
                continue
            squares = part.reshape(high, cell, wide, cell, 3).transpose(0, 2, 1, 3, 4)
            flat = squares.reshape(high, wide, cell * cell, 3)
            unrest = float(np.abs(flat - np.median(flat, 2, keepdims=True)).sum(-1).mean())
            if best is None or unrest < best[0] - 1e-9:
                best = unrest, squares
    if best is None:
        raise ValueError("a drawing lies too close to the edge of the painting; paint it again")
    inner = best[1][:, :, edge:cell - edge, edge:cell - edge].reshape(high, wide, -1, 3)
    return np.median(inner, 2), left, top, best[0]


def settled(distance: np.ndarray, shape: np.ndarray, calm: float = .0022) -> np.ndarray:
    """For every dot the palette colour that is near to it and to which its neighbours agree: a little calmer than each dot alone."""
    rows, columns = shape.shape
    count = distance.shape[1]
    cost = np.zeros((rows, columns, count), np.float32)
    cost[shape] = distance
    chosen = np.where(shape, cost.argmin(2), -1)
    y, x = np.mgrid[:rows, :columns]
    around = ((0, 1, 1.), (0, -1, 1.), (1, 0, 1.), (-1, 0, 1.), (1, 1, .5), (1, -1, .5), (-1, 1, .5), (-1, -1, .5))
    for turn in range(8):
        wide = np.pad(chosen, 1, constant_values=-1)
        votes = np.zeros_like(cost)
        for dy, dx, weight in around:
            beside_ = wide[1 + dy:1 + dy + rows, 1 + dx:1 + dx + columns]
            there = beside_ >= 0
            votes[y[there], x[there], beside_[there]] += weight
        better = (cost - calm * votes / 6).argmin(2)
        now = shape & ((y + x) % 2 == turn % 2)
        chosen = np.where(now, better, chosen)
    return chosen[shape]


def painted_squares(pixels: np.ndarray) -> list[float]:
    """How large the squares of a painting really are, in points, across and down."""
    page = pixels.astype(float)
    return pg.find_cells(pg.change_profile(page, 1, 0, page.shape[0]), pg.change_profile(page, 0, 0, page.shape[1]), 2.5, 12)["cell"]


def in_own_colours(colours: np.ndarray, shape: np.ndarray, palette: np.ndarray, shaded: Sequence[tuple] = ()) -> tuple[np.ndarray, np.ndarray]:
    """Dots in the sprite's own colours: RGBA, and how far each painted colour was from them.
    shaded: (colour as painters make it, the tone it stands for)."""
    seen = np.concatenate([palette, np.array([a for a, _ in shaded], palette.dtype).reshape(-1, 3)])
    tones = np.concatenate([palette, np.array([b for _, b in shaded], palette.dtype).reshape(-1, 3)])
    lab, own = pg.to_oklab(colours[shape]), pg.to_oklab(seen)
    distance = ((lab[:, None] - own[None]) ** 2 * np.array([1, 2.2, 2.2])).sum(-1)
    rgba = np.zeros((*shape.shape, 4), np.uint8)
    rgba[shape, :3], rgba[shape, 3] = tones[settled(distance, shape)], 255
    return rgba, np.sqrt(distance.min(1))


def dots_of(pixels: np.ndarray, mask: np.ndarray, cell: int, key: str, palette: np.ndarray, loose: bool,
            shaded: Sequence[tuple] = ()) -> tuple[np.ndarray, int, int, dict]:
    """One painted drawing as dots of the sprite's own colours: RGBA, the column and row of its corner on the sheet, measures."""
    from scipy import ndimage
    ground, own_lead = ground_from(palette, key)
    rows, columns = np.nonzero(mask)
    box = columns.min() // cell, rows.min() // cell, -(-(columns.max() + 1) // cell), -(-(rows.max() + 1) // cell)
    others = (kp.lead(pixels, KEYS[key]) < ground) & ~mask
    page = pixels.copy()
    page[others] = KEYS[key]                                                            # a neighbour that comes near is not part of it
    colours, left, top, unrest = middle_colours(page, box, cell)
    shape = kp.lead(colours, KEYS[key]) < ground
    label, found = ndimage.label(shape, np.ones((3, 3)))
    size = np.bincount(label.ravel(), minlength=found + 1)
    size[0] = 0
    if not size.any():
        raise ValueError("a drawing of the painting holds nothing")
    shape &= (size >= (3 if loose else 8))[label] | (label == size.argmax())
    lead, inner = kp.lead(colours, KEYS[key]), ndimage.binary_erosion(shape)
    alike = ndimage.binary_dilation(inner & (lead > 24), np.ones((3, 3)))                # beside a part of the figure in the hue of the ground
    rim = shape & ~inner & (lead > np.where(alike, own_lead, min(own_lead, 12)) + 6)
    clean = kp.without_spill(colours, KEYS[key])                                        # light of the ground on the rim
    colours = np.where(rim[..., None], clean, colours)
    rgba, off = in_own_colours(colours, shape, palette, shaded)
    a, b, c, d = (int(v) for v in kp.box_of(shape))
    return rgba[b:d, a:c], int(left) + a, int(top) + b, {"unrest": round(unrest, 1), "off": round(float(off.mean()), 3)}


# ------------------------------------------------------------------ how large a free drawing is
def _features(rgba: np.ndarray) -> np.ndarray:
    """What is compared: lightness, two colours, and where something is at all."""
    lab = pg.to_oklab(rgba[..., :3]).astype(np.float32) * np.array([1, 2, 2], np.float32)
    shape = solid(rgba)
    out = np.zeros((*rgba.shape[:2], 4), np.float32)
    out[shape, :3] = lab[shape]
    out[..., 3] = shape * .7
    return out


class _Field:
    """A picture in which many patches are looked for: what does not depend on the patch is made once."""

    def __init__(self, image: np.ndarray, largest: Sequence[int]):
        from scipy import fft
        room = [max(0, need - have) for need, have in zip(largest, image.shape)]
        self.fft, image = fft, np.pad(image, ((0, room[0]), (0, room[1]), (0, 0))).astype(float)
        self.size = image.shape[:2]
        self.shape = tuple(fft.next_fast_len(have + need, real=True) for have, need in zip(self.size, largest))
        self.waves = [fft.rfft2(image[..., n], self.shape) for n in range(image.shape[2])]
        self.sums = [[np.pad(v.cumsum(0).cumsum(1), ((1, 0), (1, 0))) for v in (image[..., n] ** 2, image[..., n])] for n in range(image.shape[2])]

    def best(self, patch: np.ndarray) -> tuple[float, int, int]:
        """The best normalized correlation of a patch with any place, over all features at once, and the place (x, y)."""
        high, wide = patch.shape[:2]
        zero = (patch - patch.mean((0, 1))).astype(float)
        rows, columns = self.size[0] - high + 1, self.size[1] - wide + 1
        wave = sum(w * np.conj(self.fft.rfft2(zero[..., n], self.shape)) for n, w in enumerate(self.waves))
        top, spread = self.fft.irfft2(wave, self.shape)[:rows, :columns], np.zeros((rows, columns))
        for squares, plain in self.sums:
            part = [s[high:, wide:] - s[:-high, wide:] - s[high:, :-wide] + s[:-high, :-wide] for s in (squares, plain)]
            spread += part[0] - part[1] ** 2 / (high * wide)
        score = top / np.sqrt(np.maximum(spread, 1e-6) * max(float((zero ** 2).sum()), 1e-9))
        y, x = np.unravel_index(int(score.argmax()), score.shape)
        return float(score[y, x]), int(x), int(y)


def _patch(rgba: np.ndarray, factor: float, turn: float) -> np.ndarray:
    picture = Image.fromarray(rgba, "RGBA")
    if turn:
        picture = picture.rotate(turn, Image.Resampling.NEAREST)
    size = max(4, int(picture.width * factor)), max(4, int(picture.height * factor))         # exactly this factor: a size rounded to whole points is too coarse
    return np.array(picture.transform(size, Image.Transform.AFFINE, (1 / factor, 0, 0, 0, 1 / factor, 0), Image.Resampling.NEAREST))


def measured_cell(job: tuple[np.ndarray, np.ndarray, float]) -> tuple[float, float]:
    """Points a dot of one free drawing: the head (or whatever "measure" holds) is looked for in it at many sizes and a
    few turns. Returns the size and how well it fits (1 = the same)."""
    rgba, patch, asked = job
    best = (-1., 1., 0.)
    ratios, turns = np.exp(np.arange(math.log(.6), math.log(2.05), .05)), (0, 14, -14, 28, -28)
    for fine, step in ((1.6, .015), (3.2, 0)):                                            # points a dot while searching: first everywhere, then near the best place
        largest = [int(side * fine * max(ratios)) + 1 for side in patch.shape[:2]]
        field, best = _Field(_features(scaled(rgba, fine / asked)), largest), (-1., *best[1:])
        for ratio in ratios:
            for turn in turns:
                best = max(best, (field.best(_features(_patch(patch, fine * ratio, turn)))[0], float(ratio), float(turn)))
        ratios, turns = best[1] * np.exp(np.arange(-.06, .0601, step or 1)), (best[2] - 7, best[2], best[2] + 7)
    return asked * best[1], best[0]


def measure_box(work: Work) -> tuple[int, int, int, int]:
    box = work.plan.get("measure")
    if not isinstance(box, list) or len(box) != 4:
        raise ValueError(f"{work.path.name}: needs \"measure\": [left, top, right, bottom], a box in the sprite round something that keeps its "
                         "size and shape (the head, the face)")
    left, top, right, bottom = (int(round(v)) for v in work._in_sprite(box))
    left, top = max(0, left), max(0, top)
    right, bottom = min(work.sprite.shape[1], right), min(work.sprite.shape[0], bottom)
    if right - left < 5 or bottom - top < 5:
        raise ValueError("\"measure\" is too small or lies beside the sprite")
    return left, top, right, bottom


def measure_patch(work: Work) -> np.ndarray:
    left, top, right, bottom = measure_box(work)
    return work.dyed[top:bottom, left:right]


# ------------------------------------------------------------------ where a drawing stands
def ground_band(drawing: Drawing) -> int:
    return max(4, round(drawing.rgba.shape[0] / 11))


def feet_shift(first: Drawing, second: Drawing, reach: int = 90) -> tuple[int, float]:
    """How far `second` has to go sideways so that a foot that stands in both stands on one spot. Every place as wide as one
    foot is compared by itself, because the other foot may have moved. Feet may look the same: then the one counts that
    leaves the body nearer to where it was, and of two the lighter one, which is mostly the nearer; a foot that would throw
    the body aside by a third of its width counts only if it is the same dot for dot. Returns the shift and the share of
    that foot that is alike."""
    if first.y > 1 or second.y > 1:
        return 0, 0.
    band = max(ground_band(first), ground_band(second))
    left = min(first.x, second.x) - reach
    wide = max(first.right, second.right) + reach - left

    def strip(drawing: Drawing) -> tuple[np.ndarray, np.ndarray]:
        colours, there = np.zeros((band, wide, 3)), np.zeros((band, wide), bool)
        rows = drawing.rgba.shape[0] + min(drawing.y, 0)                                 # without what hangs under the ground line
        rgba = drawing.rgba[max(0, rows - band):rows]
        at = drawing.x - left
        colours[band - len(rgba):, at:at + rgba.shape[1]] = pg.to_oklab(rgba[..., :3])
        there[band - len(rgba):, at:at + rgba.shape[1]] = solid(rgba)
        return colours, there
    a, on_a = strip(first)
    b, on_b = strip(second)
    widths = [q - p + 1 for d in (first, second) for p, q, _ in contacts(d)]
    if not widths:
        return 0, 0.
    foot = max(5, min(widths))

    def runs(values: np.ndarray) -> np.ndarray:
        total = np.concatenate([[0.], values.sum(0, dtype=float).cumsum()])
        return total[foot:] - total[:-foot]
    dots, light = runs(on_a), runs(on_a * a[..., 0])
    body, half = body_middle(first) - body_middle(second), max(first.rgba.shape[1], second.rgba.shape[1]) / 2
    best = (-1e9, 0, 0.)
    for shift in range(-reach, reach + 1):
        moved, there = np.zeros((band + 2, wide, 3)), np.zeros((band + 2, wide), bool)
        source, target = (slice(None, wide - shift), slice(shift, None)) if shift >= 0 else (slice(-shift, None), slice(None, wide + shift))
        moved[1:-1, target], there[1:-1, target] = b[:, source], on_b[:, source]
        alike = np.zeros_like(on_a)
        for row in range(3):                                                             # a painted foot may differ by one row
            alike |= on_a & there[row:row + band] & (((a - moved[row:row + band]) ** 2).sum(-1) < .0036)
        share = np.where(dots >= 2.5 * foot, (runs(alike) - .3 * runs((on_a | there[1:-1]) & ~alike)) / np.maximum(dots, 1), -1)
        score = np.where(share > .45, share + .9 * light / np.maximum(dots, 1), share)
        at = int(score.argmax())
        if abs(shift - body) > .7 * half and share[at] < .9:
            continue
        if score[at] - .5 * abs(shift - body) / half > best[0]:
            best = float(score[at] - .5 * abs(shift - body) / half), shift, float(share[at])
    return best[1], max(0., best[2])


def body_shift(first: Drawing, second: Drawing, reach: int = 60) -> tuple[int, float]:
    """How far `second` has to go to the right until its head, chest and back lie on those of `first`, and how alike they then
    are (1 = the same). The legs do not count."""
    low, high = round(.45 * min(first.top, second.top)), max(first.top, second.top)
    left, right = min(first.x, second.x) - reach, max(first.right, second.right) + reach
    pages = []
    for drawing in (first, second):
        page = np.zeros((high - low, right - left, 4), np.uint8)
        rows, columns = drawing.rgba.shape[:2]
        shown = min(rows, max(0, drawing.top - low))
        page[high - drawing.top:high - drawing.top + shown, drawing.x - left:drawing.x - left + columns] = drawing.rgba[:shown]
        pages.append(page)
    a, b = pages
    on_a, on_b = solid(a), solid(b)
    lab_a, lab_b = pg.to_oklab(a[..., :3]), pg.to_oklab(b[..., :3])

    def alike(shift: int, lift: int) -> float:
        there, colours = np.roll(on_b, (lift, shift), (0, 1)), np.roll(lab_b, (lift, shift), (0, 1))
        both = on_a & there
        return float(np.maximum(0, 1 - np.sqrt(((lab_a[both] - colours[both]) ** 2).sum(-1)) / .2).sum() / max(1, (on_a | there).sum()))
    near = max(range(-reach, reach + 1), key=lambda shift: alike(shift, 0))
    share, shift = max((alike(near + dx, lift), near + dx) for dx in (-2, -1, 0, 1, 2) for lift in (-3, -2, -1, 0, 1, 2, 3))
    return shift, share


def body_middle(drawing: Drawing) -> float:
    """The column of the body's weight, seen from the anchor."""
    return drawing.x + float(np.nonzero(solid(drawing.rgba))[1].mean())


def contacts(drawing: Drawing) -> list[tuple[int, int, np.ndarray]]:
    """What stands on the ground: first and last column (seen from the anchor) and the colour of the foot above it."""
    if drawing.y > 1:
        return []
    from scipy import ndimage
    shape = solid(drawing.rgba)
    low = shape[-2:].any(0)
    label, count = ndimage.label(np.convolve(low, [1, 1, 1], "same") > 0)
    found = []
    for number in range(1, count + 1):
        columns = np.nonzero((label == number) & low)[0]
        if len(columns) < 3:
            continue
        part = drawing.rgba[-ground_band(drawing):, columns[0]:columns[-1] + 1]
        tones = part[solid(part)][:, :3]
        tones = tones[pixel_edit.brightness(tones) > 52] if (pixel_edit.brightness(tones) > 52).any() else tones
        found.append((int(drawing.x + columns[0]), int(drawing.x + columns[-1]), pg.to_oklab(tones).mean(0)))
    return found


def stance_shift(first: Drawing, second: Drawing, reach: int = 60) -> int | None:
    """How far `second` has to go sideways so that two feet stand where two feet of `first` stand; None where no two of them are
    as far apart as there."""
    here, there, best = contacts(first), contacts(second), None
    for a in here:
        for b in there:
            shift = round((a[0] + a[1] - b[0] - b[1]) / 2)
            gaps = [math.dist(p[2], q[2]) for p in here for q in there if abs(p[0] - q[0] - shift) <= 3 and abs(p[1] - q[1] - shift) <= 3]
            if abs(shift) <= reach and len(gaps) >= 2 and (best is None or (-len(gaps), sum(gaps)) < best[0]):
                best = (-len(gaps), sum(gaps)), shift
    return best[1] if best else None


def held_stance(before: Drawing, drawing: Drawing, after: Drawing) -> int | None:
    """The same for a drawing between two that stand on the same spots: there it has to stand, too. A swung weapon moves the
    weight of the picture far from the feet, and `feet_shift` may then take one foot for the other."""
    still = stance_shift(before, after)
    if still is None or abs(still) > 3:
        return None
    shift = stance_shift(before, drawing)
    if shift is None:
        return None
    nearer, share = feet_shift(before, drawing._replace(x=drawing.x + shift), 3)
    return shift + (nearer if share >= .55 else 0)


# ------------------------------------------------------------------ read
def neighbours(entry: dict, kind: str, name: str) -> tuple[str, str] | None:
    """The drawings before and after a drawing of a sheet."""
    if kind == "even":
        return entry["even"][0], entry["even"][1]
    if kind == "between":
        item = [i for i in entry["between"] if i][numbered(name)[1] - 1]
        return item["from"], item["to"]
    return None


def changed_only(old: Drawing, new: Drawing, area: Any = None) -> tuple[np.ndarray, int]:
    """The old drawing with only those places of the new one that clearly differ: clusters, not scattered dots."""
    from scipy import ndimage
    left, right = min(old.x, new.x), max(old.right, new.right)
    low, high = min(old.y, new.y), max(old.top, new.top)
    pages = []
    for drawing in (old, new):
        page = np.zeros((high - low, right - left, 4), np.uint8)
        rows, columns = drawing.rgba.shape[:2]
        page[high - drawing.top:high - drawing.top + rows, drawing.x - left:drawing.x - left + columns] = drawing.rgba
        pages.append(page)
    before, after = pages
    gap = np.sqrt(((pg.to_oklab(before[..., :3]) - pg.to_oklab(after[..., :3])) ** 2).sum(-1))
    differs = (solid(before) != solid(after)) | (solid(before) & solid(after) & (gap > .07))
    if area is not None:
        zone = pixel_edit.inside(before.shape, moved(area, old.x - left, high - old.top))        # it may reach beyond the old drawing
        take = ndimage.binary_dilation(zone, np.ones((3, 3)), 1)
    else:
        near = ndimage.uniform_filter(differs.astype(float), 5)
        core = differs & (near > .4)
        label, count = ndimage.label(ndimage.binary_dilation(core, np.ones((3, 3))), np.ones((3, 3)))
        size = np.bincount(label.ravel(), core.ravel(), count + 1)
        take = (size >= 12)[label] & (label > 0)
    out = before.copy()
    out[take] = after[take]
    return out, int((out != before).any(-1).sum())


def cmd_read(o: argparse.Namespace) -> dict:
    ask = forge_core.read_json(o.ask / "ask.json", strict=True)
    if ask.get("schema") != ASK_SCHEMA:
        raise ValueError(f"{o.ask} is not a folder of painted_motion.py ask or hands")
    if ask["kind"] == "hands":
        return read_hands(o, ask)
    work = Work(o.plan)
    if len(o.painting) != 1:
        raise ValueError("one --painting belongs to this order")
    pixels = load_painting(o.painting[0], ask["size"], ask["key"])
    kind, entry = work.sheet(ask["sheet"])
    work.use(work.move_of(ask["sheet"]))
    dyed = {name: mark["name"] for name, mark in work.marks.items()}
    if ask.get("marks", dyed) != dyed:
        raise ValueError(f"the order was painted with other signal colours ({ask['marks']}) than the plan has now; write them into the plan (\"signal\"), or ask again")
    if kind == "keys":
        return read_keys(o, work, ask, pixels)
    cell, places = ask["cell"], ask["places"]
    middles = [((p["origin"][0] + (p["box"][0] + p["box"][1]) / 2) * cell, (p["origin"][1] - (p["box"][2] + p["box"][3]) / 2) * cell) for p in places]
    masks = figures_on(pixels, ask["key"], len(places), middles, ground_from(work.palette, ask["key"])[0])
    palette, warnings, said = work.palette, [], {}
    then = [tone for pairs in (ask.get("dyes") or {}).values() for tone, _ in pairs]
    if then:
        palette = np.unique(np.concatenate([palette, np.array(then)]), axis=0)
    drawings: dict[str, tuple[np.ndarray, dict]] = {}
    before = None
    loop = bool(work.move(work.move_of(ask["sheet"])).get("loop"))
    todo = list(zip(places, masks))
    if kind == "fit":                                                                    # in the order of the move
        todo.sort(key=lambda item: numbered(item[0]["name"])[1])
    for place, mask in todo:
        if not place["name"]:
            continue
        name = place["name"]
        rgba, left, top, facts = dots_of(pixels, mask, cell, ask["key"], palette, bool(work.plan.get("loose")), work.shaded)
        rgba = work.as_now(rgba, ask.get("dyes"))
        y = place["origin"][1] - top - rgba.shape[0]
        y = int((work.plan.get("air") or {}).get(name, 0 if abs(y) <= 2 else y))
        new = Drawing(name, rgba, left - place["origin"][0], y)
        record = {"file": f"{name}.png", **facts}
        if kind == "fit":
            asked = place["box"]
            record["against"] = [rgba.shape[1] - (asked[1] - asked[0]), rgba.shape[0] - (asked[3] - asked[2])]
            if max(map(abs, record["against"])) > max(5, .07 * work.sprite.shape[0]):
                warnings.append(f"{name}: is {record['against'][0]:+d} x {record['against'][1]:+d} dots against its rough; look whether the painter kept the size")
            link, shift, how = None, 0., "body"
            if loop or before is None:
                near = work.drawing("sprite")
                shift = round(body_middle(near) - body_middle(new))
                by_body, alike = body_shift(near, new)
                if alike >= .45:
                    shift = by_body
                if not loop:
                    by_feet, share = feet_shift(near, new)
                    if share >= .4:
                        shift, how = by_feet, "feet"
            else:
                by_feet, share = feet_shift(before, new)
                link = before.name
                shift, how = (by_feet, "feet") if share >= .4 else (round(body_middle(before) - body_middle(new)), "body")
            new = new._replace(x=new.x + int(shift))
            record |= {"link": link, "dx": new.x - (before.x if link else 0), **({"edge": 0} if link else {}), "y": y, "placed": how}
            before = new
        else:
            origin = work.drawing(place["link"])
            edge = work.edge(origin.name)
            since = origin.x - edge - place.get("at", origin.x - edge)                       # "put" may have moved that drawing since the order was written
            new, how = new._replace(x=new.x + since), "sheet"
            if kind in ("mend", "swap"):
                merged, changed = changed_only(origin, new, (entry.get("area") or {}).get(place["of"]))
                low, right = min(origin.y, new.y), min(origin.x, new.x)
                part, cut, under = trimmed(merged)
                new = Drawing(name, part, right + cut, low + under)
                record |= {"of": place["of"], "changed": changed}
                if not changed:
                    warnings.append(f"{name}: the painter changed nothing clearly in {place['of']}; if a small move was meant, name its place (\"area\": {{\"{place['of']}\": [left, top, right, bottom]}})")
                if kind == "mend" and changed > .5 * solid(origin.rgba).sum():
                    warnings.append(f"{name}: more than half of {place['of']} was painted anew; look whether the rest is still the same, or name an \"area\"")
            elif not loop and new.y <= 1:                                                     # a foot that stands stays on its dot
                sides = [origin] + ([beside(work, *item)] if (item := neighbours(entry, kind, name)) else [])
                if "next" in place:
                    sides[1] = sides[1]._replace(x=place["next"] + since)
                by_feet, share = max((feet_shift(side, new, 14) for side in sides), key=lambda found: found[1])
                held = held_stance(sides[0], new, sides[1]) if len(sides) == 2 else None
                if held is not None:
                    new, how = new._replace(x=new.x + held), "both feet"
                elif share >= .55 and by_feet:
                    new, how = new._replace(x=new.x + by_feet), "feet"
            elif loop and (item := neighbours(entry, kind, name)):                            # in a loop the body stays where it is
                ends = [work.drawing(end) for end in item]
                (first, alike), (second, also) = body_shift(ends[0], new), body_shift(ends[1], new)
                if min(alike, also) >= .45:
                    new, how = new._replace(x=new.x + round((first + second) / 2)), "body"
            record |= {"link": origin.name, "dx": new.x - origin.x, "edge": edge, "y": new.y, "placed": how}
        record["size"] = [new.rgba.shape[1], new.rgba.shape[0]]
        drawings[name] = new.rgba, record
        said[name] = {"size": record["size"], "aboveGround": record["y"], "placedBy": record["placed"], **({"insteadOf": record["of"]} if kind == "mend" else {})}
        if record["y"] < 0:
            warnings.append(f"{name}: something of it hangs {-record['y']} dots under the ground line. Is that the tip of a thing, or cloth? Look at the feet in look.png. "
                            f"Where they stand right, move that thing up or erase what hangs there (\"repairs\"); where they do not, lift the drawing (\"air\": {{\"{name}\": 0}})")
        if facts["unrest"] > 26:
            warnings.append(f"{name}: its squares are not calm ({facts['unrest']}); the painter left the {cell} x {cell} squares, look whether small things survived")
    squares = painted_squares(pixels)
    if not any(abs(found / size - 1) < .03 for found in squares for size in (cell, cell / 2)):
        once_more = f"ask --sheet {ask['sheet']} --again has it painted once more over these drawings" if kind == "fit" else "have the same order painted once more"
        if kind == "fit" and cell == CELLS[-1] and len(places) > 2:
            once_more += "; two drawings a sheet (\"only\") get larger squares, which painters keep to better"
        warnings.append(f"the painter used squares of about {squares[0]:.1f} x {squares[1]:.1f} points instead of {cell}: thin lines are uneven then. Look at faces, "
                        f"hands and edges enlarged; if it shows, {once_more}")
    with forge_core.staged_output(o.output_dir, prefix=".painted-motion-") as folder:
        for name, (rgba, record) in drawings.items():
            Image.fromarray(rgba, "RGBA").save(folder / record["file"])
        forge_core.write_json(folder / "drawings.json", {
            "schema": DRAWINGS_SCHEMA, "tool": TOOL, "sheet": ask["sheet"], "kind": kind, "marks": dyed, "dyes": work.dyes(), "painting": forge_core.file_ref(o.painting[0], o.output_dir.parent),
            "squares": {"asked": cell, "painted": squares}, "drawings": {name: record for name, (_, record) in drawings.items()},
            "place": "dx = dots from the left edge of the drawing named by link (or from the anchor) to its own left edge, y = dots from the "
                     "ground up to its lowest row", "qa": {"status": "warn" if warnings else "pass", "warnings": warnings, "notProven": NOT_PROVEN}})
        side_by_side([Drawing(n, rgba, 0, record["y"]) for n, (rgba, record) in drawings.items()]).save(folder / "look.png")
    return {"status": "warn" if warnings else "ok", "outputDir": o.output_dir.as_posix(), "kind": kind, "drawings": said, "warnings": warnings,
            "next": after_read(work, ask["sheet"], o.plan, list(drawings))}


def read_keys(o: argparse.Namespace, work: Work, ask: dict, pixels: np.ndarray) -> dict:
    """The free drawings, cut out as they were painted, with the size each one has."""
    from scipy import ndimage
    ground_lead, own_lead = ground_from(work.palette, ask["key"])
    masks = figures_on(pixels, ask["key"], ask["count"], None, ground_lead)
    columns, rows = grid_of(ask["count"])
    lows = [int(np.nonzero(m)[0].max()) for m in masks]
    ground = [max(lows[row * columns:(row + 1) * columns]) for row in range(rows)]
    patch = measure_patch(work)
    cut, jobs = [], []
    clean = kp.without_spill(pixels, KEYS[ask["key"]])
    for index, mask in enumerate(masks):
        left, top, right, bottom = kp.box_of(mask)
        rim = mask & ~ndimage.binary_erosion(mask, np.ones((3, 3)), 2) & (kp.lead(pixels, KEYS[ask["key"]]) > own_lead + 6)     # there the ground shines through
        rgba = np.dstack([np.where(rim[..., None], clean, pixels), np.uint8(mask * 255)])[top:bottom, left:right].astype(np.uint8)
        rgba[rgba[..., 3] == 0] = 0
        cut.append((rgba, ground[index // columns] + 1 - bottom))
        jobs.append((rgba, patch, float(ask["cell"])))
    with forge_core.worker_pool(min(8, len(jobs))) as pool:
        sizes = list(pool.map(measured_cell, jobs))
    bulk = np.sqrt([float(solid(rgba).sum()) for rgba, _ in cut])                          # a turned head looks smaller, the whole figure does not
    bulk = bulk / np.median(bulk)
    first = float(np.median([size for size, _ in sizes]))
    sure = [size for (size, fits), whole in zip(sizes, bulk) if fits >= .6 and abs(size / first - whole) < .13]
    usual = float(np.median(sure or [size for size, _ in sizes]))
    warnings = []
    if not sure or max(fits for _, fits in sizes) < .5:
        warnings.append("the part named by \"measure\" was hardly found in any drawing; look at the size in the rough of the fit sheet, or name \"cell\" there")
    body = float(np.median([math.sqrt(solid(rgba).sum() / solid(work.dyed).sum()) for rgba, _ in cut])) / usual
    if not .87 <= body <= 1.1:                                                              # painters like to give a small figure longer legs
        warnings.append(f"with its head as large as in the sprite the figure is {body - 1:+.0%} in height and width: the painter changed its proportions, and it would "
                        "grow or shrink when the move begins. Unless something large opens or folds here, say in \"keep\" how many heads tall it is and how long "
                        "its legs are against the head, and have the sheet painted once more")
    smaller: set[int] = set()                                                               # painters like to draw one row a little smaller than the other
    by_row = {row: {i: sizes[i][0] for i in range(row * columns, min(len(sizes), (row + 1) * columns)) if sizes[i][1] >= .7} for row in range(rows)}
    of_row = {row: float(np.median(list(found.values()))) for row, found in by_row.items() if len(found) >= 2}
    main = min(of_row, key=lambda row: (round(abs(of_row[row] / usual - 1), 2), row)) if of_row else 0
    for row, middle in of_row.items():
        off = [size / of_row[main] - 1 for size in by_row[row].values()]
        if row != main and min(abs(v) for v in off) > .045 and len({v > 0 for v in off}) == 1:
            numbers = range(row * columns, min(len(sizes), (row + 1) * columns))
            smaller |= set(numbers)
            own = {f"{ask['sheet']}{i + 1}": round(by_row[row].get(i, middle), 2) for i in numbers}
            warnings.append(f"row {row + 1} is drawn {float(np.median(off)):+.0%} against row {main + 1}; if it looks so, give it its own size on the fit sheet: "
                            f"\"each\": {json.dumps(own)}")
            usual = of_row[main]
    for number, ((size, fits), whole) in enumerate(zip(sizes, bulk), 1):
        off = size / usual - 1
        if number - 1 in smaller:
            continue
        if fits >= .5 and abs(off) > .09 and off * (whole - 1) > 0 and abs(whole - 1) > .5 * abs(off):
            warnings.append(f"{ask['sheet']}{number}: is drawn {off:+.0%} against the others; if it looks so, put its own size on the fit sheet: "
                            f"\"each\": {{\"{ask['sheet']}{number}\": {size:.2f}}}")
    records = {}
    with forge_core.staged_output(o.output_dir, prefix=".painted-motion-") as folder:
        for number, ((rgba, up), (size, fits)) in enumerate(zip(cut, sizes), 1):
            name = f"{ask['sheet']}{number}"
            Image.fromarray(rgba, "RGBA").save(folder / f"{name}.png")
            records[name] = {"file": f"{name}.png", "cell": round(size, 3), "fits": round(fits, 3), "bulk": round(float(bulk[number - 1]), 3), "up": int(up)}
        forge_core.write_json(folder / "drawings.json", {
            "schema": DRAWINGS_SCHEMA, "tool": TOOL, "sheet": ask["sheet"], "kind": "keys", "cell": round(usual, 3), "drawings": records,
            "painting": forge_core.file_ref(o.painting[0], o.output_dir.parent),
            "qa": {"status": "warn" if warnings else "pass", "warnings": warnings, "notProven": NOT_PROVEN}})
    return {"status": "warn" if warnings else "ok", "outputDir": o.output_dir.as_posix(), "kind": "keys", "cell": round(usual, 2), "asked": ask["cell"],
            "drawings": {name: r["cell"] if r["fits"] >= .5 and abs(r["cell"] / usual - 1) < .3 else None for name, r in records.items()},
            "note": "points a dot: cell is taken for every drawing on the fit sheet; drawings = what each one shows by itself, null where the measured part was "
                    "not found (a turned or covered head)", "warnings": warnings, "next": after_read(work, ask["sheet"], o.plan, list(records))}


# ------------------------------------------------------------------ pictures to look at
def side_by_side(drawings: Sequence[Drawing], zoom: int = 0, wide: int = 1900) -> Image.Image:
    """Drawings in their order on ground lines, with their names."""
    up, down = max(d.top for d in drawings), max([0] + [-d.y for d in drawings])
    zoom = zoom or (3 if up <= 110 else 2 if up <= 200 else 1)
    lines, x = [[]], 0
    for drawing in drawings:
        if lines[-1] and (x + drawing.rgba.shape[1] + 8) * zoom > wide:
            lines.append([])
            x = 0
        lines[-1].append((drawing, x + 4))
        x += drawing.rgba.shape[1] + 8
    page = Image.new("RGB", (wide, len(lines) * ((up + down) * zoom + 22)), PAPER)
    pen = ImageDraw.Draw(page)
    for number, line in enumerate(lines):
        ground = number * ((up + down) * zoom + 22) + 18 + up * zoom
        pen.line([(0, ground), (wide, ground)], fill=(96, 104, 118))
        for drawing, at in line:
            picture = Image.fromarray(drawing.rgba, "RGBA")
            picture = picture.resize((picture.width * zoom, picture.height * zoom), Image.Resampling.NEAREST)
            page.paste(picture, (at * zoom, ground - drawing.y * zoom - picture.height), picture)
            pen.text((at * zoom, ground - up * zoom - 14), drawing.name, fill=NOTE)
    return page


def cut_round(rgba: np.ndarray, column: float, row: float, size: Sequence[int]) -> np.ndarray:
    """A window of a drawing round a place, empty where the drawing ends."""
    out = np.zeros((size[1], size[0], 4), np.uint8)
    left, top = round(column) - size[0] // 2, round(row) - size[1] // 2
    a, b = max(left, 0), max(top, 0)
    c, d = min(left + size[0], rgba.shape[1]), min(top + size[1], rgba.shape[0])
    if c > a and d > b:
        out[b - top:d - top, a - left:c - left] = rgba[b:d, a:c]
    return out


def tiles(parts: Sequence[tuple[str, np.ndarray]], zoom: int, wide: int = 1900) -> Image.Image:
    """Small windows, enlarged, with their names."""
    w, h = parts[0][1].shape[1] * zoom + 6, parts[0][1].shape[0] * zoom + 18
    columns = max(1, wide // w)
    page = Image.new("RGB", (columns * w, -(-len(parts) // columns) * h), (24, 24, 28))
    pen = ImageDraw.Draw(page)
    for index, (name, part) in enumerate(parts):
        x, y = index % columns * w, index // columns * h
        picture = Image.fromarray(part, "RGBA").resize((part.shape[1] * zoom, part.shape[0] * zoom), Image.Resampling.NEAREST)
        page.paste(Image.new("RGB", picture.size, (106, 110, 125)), (x + 3, y + 15))
        page.paste(picture, (x + 3, y + 15), picture)
        pen.text((x + 4, y + 2), name, fill=NOTE)
    return page


def head_place(job: tuple[np.ndarray, np.ndarray]) -> tuple[float, float, float]:
    """Where the measured part (the head) is in a drawing: its middle column and row, and how well it fits."""
    rgba, patch = job
    field = _Field(np.pad(_features(rgba), ((6, 6), (6, 6), (0, 0))), patch.shape)
    best = (-1., 0., 0.)
    for turn in (0, 12, -12, 25, -25):
        score, x, y = field.best(_features(_patch(patch, 1, turn)))
        best = max(best, (score, x - 6 + patch.shape[1] / 2, y - 6 + patch.shape[0] / 2))
    return best[1], best[2], best[0]


def parse_order(work: Work, text: str) -> tuple[list[str], list[int | None]]:
    """"a1:3 b1 a2:2" -> the names and their ticks."""
    names, ticks = [], []
    for item in str(text).split():
        name, _, tick = item.partition(":")
        if name != "sprite":                                                                # the finished sprite itself may stand in an order
            numbered(name)
        if tick and not (tick.isdigit() and 1 <= int(tick) <= 600):
            raise ValueError(f"order: {item!r} needs whole ticks (1/60 s), as a1:3")
        names.append(name)
        ticks.append(int(tick) if tick else None)
    if len(names) < 2:
        raise ValueError("an order has at least two drawings, as \"a1:3 b1:2 a2:4\"")
    return names, ticks


def put_words(work: Work, name: str, by: int, names: Sequence[str]) -> str:
    """What "put" has to say to move a drawing by so many dots more, and which others of the order go along."""
    along = [other for other in dict.fromkeys(names) if name in work.hangs_on(other)]
    return (f"\"put\": {{\"{name}\": {int((work.plan.get('put') or {}).get(name, 0)) + by}}}"
            + (f", with {', '.join(along)} that hang{'s' if len(along) == 1 else ''} on it," if along else ""))


def cmd_check(o: argparse.Namespace) -> dict:
    work = Work(o.plan)
    move = work.move(o.move) if o.move in work.plan["moves"] else None
    if move is None:
        raise ValueError(f"the plan has no move {o.move!r}")
    work.use(o.move)
    names, ticks = parse_order(work, o.order or move.get("order") or "")
    drawings = [work.drawing(name) for name in names]
    loop = bool(move.get("loop"))
    patch = measure_patch(work)
    with forge_core.worker_pool(min(8, len(drawings))) as pool:
        heads = list(pool.map(head_place, [(d.rgba, patch) for d in drawings], chunksize=2))
    paths: dict[str, list] = {"head": [(d.x + h[0], d.top - h[1]) if h[2] > .35 else None for d, h in zip(drawings, heads)]}
    odd, table = [], []
    seen = {}
    for mark, facts in work.marks.items():
        places = []
        for drawing in drawings:
            found = blobs(tones_mask(drawing.rgba, facts["signal"]))
            seen.setdefault(mark, []).append((drawing, found))
            places.append((drawing.x + found[0][1], drawing.top - found[0][2]) if found else None)
            if len(found) > 1 and found[1][0] >= max(6, .45 * found[0][0]):
                odd.append(f"{drawing.name}: the {mark} ({facts['name']}) is there twice")
        paths[mark] = places
    count = len(drawings)
    for part, places in paths.items():
        for i in range(count):
            a, b, c = places[i - 1], places[i], places[(i + 1) % count]
            if (not loop and i in (0, count - 1)) or None in (a, b, c):
                continue
            first, second = (b[0] - a[0], b[1] - a[1]), (c[0] - b[0], c[1] - b[1])
            back = first[0] * second[0] + first[1] * second[1]
            quick = not ticks[i] or ticks[i] <= 3                                            # a drawing that is held is the end of a swing
            if back < 0 and quick and min(math.hypot(*first), math.hypot(*second)) > 3.5 and math.hypot(first[0] + second[0], first[1] + second[1]) < 5:
                odd.append(f"{names[i]}: the {part} goes {math.hypot(*first):.0f} dots away and comes back in the next drawing: a drawing at the wrong place, or trembling")
    slips = []
    if not loop:
        for a, b in zip(drawings, drawings[1:]):
            shift, share = feet_shift(a, b, 8)
            stays = any(abs(p[0] - q[0]) <= 2 and abs(p[1] - q[1]) <= 3 for p in contacts(a) for q in contacts(b))       # it stands on this foot, the other one steps
            if share >= .6 and abs(shift) > 1 and not stays:
                slips.append([a.name, b.name, shift])
                if b.name == "sprite":                                                    # the finished sprite stays where it is, the drawing before it can move
                    odd.append(f"{a.name} > {b.name}: the standing foot slides by {-shift:+d} dots ({put_words(work, a.name, -shift, names)} would hold it; so many dots are better shared "
                               "with the drawings before)")
                else:
                    odd.append(f"{a.name} > {b.name}: the standing foot slides by {-shift:+d} dots ({put_words(work, b.name, shift, names)} would hold it)")
        for a, b, c in zip(drawings, drawings[1:], drawings[2:]):
            held = held_stance(a, b, c)
            if held is not None and abs(held) > 3 and b.name != "sprite":
                slips.append([a.name, b.name, held])
                odd.append(f"{b.name}: both feet stand {abs(held)} dots {'left' if held > 0 else 'right'} of where they stand in {a.name} and {c.name} ({put_words(work, b.name, held, names)} would bring it back)")
    for index, drawing in enumerate(drawings):
        table.append({"name": drawing.name, "high": drawing.top, "air": drawing.y, "head": paths["head"][index] and [round(v, 1) for v in paths["head"][index]],
                      "stands": [[a, b] for a, b, _ in contacts(drawing)], "hangsOn": next(iter(work.hangs_on(drawing.name)), None),
                      **{mark: paths[mark][index] and [round(v, 1) for v in paths[mark][index]] for mark in work.marks}})
    box = measure_box(work)
    window = box[2] - box[0] + 10, box[3] - box[1] + 10
    with forge_core.staged_output(o.output_dir, prefix=".painted-motion-") as folder:
        side_by_side(drawings).save(folder / "all.png")
        tiles([(d.name, cut_round(d.rgba, h[0], h[1], window)) for d, h in zip(drawings, heads)], max(3, min(9, 260 // max(window)))).save(folder / "heads.png")
        for number, (mark, found) in enumerate(seen.items(), 1):
            size = 2 * max(8, max([round(math.sqrt(f[0][0]) * 1.4) for _, f in found if f] or [8])) + 1
            tiles([(d.name, cut_round(d.rgba, f[0][1], f[0][2], (size, size)) if f else np.zeros((size, size, 4), np.uint8)) for d, f in found],
                  max(4, 150 // size)).save(folder / f"mark-{number}.png")
        deep = max(16, round(max(d.top for d in drawings) * .3))
        lowest = max(d.rgba.shape[1] for d in drawings)
        tiles([(d.name, cut_round(d.rgba, lowest / 2, d.rgba.shape[0] + min(d.y, 0) + min(max(d.y, 0), deep // 2) - deep / 2 + 1, (lowest, deep))) for d in drawings],
              3).save(folder / "feet.png")
        forge_core.write_json(folder / "check.json", {
            "schema": CHECK_SCHEMA, "tool": TOOL, "move": o.move, "order": names, "drawings": table, "slips": slips,
            "marks": {mark: f"mark-{number}.png" for number, mark in enumerate(work.marks, 1)},
            "qa": {"status": "warn" if odd else "pass", "warnings": odd, "notProven": NOT_PROVEN}})
    ordered = f"write this order into the plan (\"order\" of {o.move}); " if o.order else ""
    return {"status": "warn" if odd else "ok", "outputDir": o.output_dir.as_posix(), "drawings": len(drawings), "heights": [d.top for d in drawings],
            "warnings": odd, "next": f"look at all.png, heads.png and feet.png, enlarged; {ordered}then {scripts(True)[1]} join --plan {kp.place(o.plan)} --move {o.move} "
                                     "--output-dir <a new folder>"}


# ------------------------------------------------------------------ times from the feet
def pairs_of_feet(drawings: Sequence[Drawing], speed: float, usual: float) -> list[tuple[int, int, float]]:
    """(drawing, next drawing, how far a standing foot goes) for feet that stand in both."""
    count, found = len(drawings), []
    standing = [contacts(d) for d in drawings]
    reach = max(1.6 * speed * usual + 3, .2 * float(np.median([d.rgba.shape[1] for d in drawings])))
    for i in range(count):
        j = (i + 1) % count
        free = list(standing[j])
        for a in standing[i]:
            best = None
            for b in free:
                goes = (b[0] + b[1]) / 2 - (a[0] + a[1]) / 2
                unlike = float(np.sqrt(((a[2] - b[2]) ** 2).sum()))
                miss = abs(goes + speed * usual)
                if unlike < .1 and miss < reach and (best is None or miss + 60 * unlike < best[0]):
                    best = miss + 60 * unlike, goes, b
            if best:
                found.append((i, j, best[1]))
                free = [b for b in free if b is not best[2]]
    return found


def ground_speed(drawings: Sequence[Drawing], usual: float) -> float:
    """Dots a tick at which the ground runs back under a loop: the speed at which the feet that are taken for one another go,
    on the average, just as fast. Where there are several, the one with the most feet."""
    best = None
    for speed in np.concatenate([np.arange(.2, 2, .05), np.arange(2, 12.01, .2)]):
        goes = [-g for *_, g in pairs_of_feet(drawings, float(speed), usual)]
        if len(goes) < 3:
            continue
        found = float(np.mean(goes)) / usual
        if found > .1 and abs(found - speed) < .12 * speed + .03:
            rank = len(goes) - 2 * float(np.std(goes)) / (found * usual), -abs(found - speed)
            if best is None or rank > best[0]:
                best = rank, found
    if best is None:
        raise ValueError("no foot could be followed from drawing to drawing; write the ticks into the order (a1:3 b1:3 ...)")
    return best[1]


def feet_times(drawings: Sequence[Drawing], speed: float | None, usual: float = 3., least: int = 2, most: int = 5) -> dict:
    """Ticks for every drawing of a loop on the spot, so that a foot on the ground goes back as fast as the ground does. The
    drawings may move by up to two dots."""
    count = len(drawings)

    def solve(v: float) -> tuple[list[int], list[int], list[tuple[int, int, float]]]:
        feet = pairs_of_feet(drawings, v, usual)
        ticks, shifts = [round(usual)] * count, [0] * count

        def cost() -> float:
            return (sum((goes + shifts[j] - shifts[i] + v * ticks[i]) ** 2 for i, j, goes in feet) + 2.5 * sum(s * s for s in shifts)
                    + 3 * sum((t - usual) ** 2 for t in ticks) + 1.5 * (sum(ticks) - usual * count) ** 2 / count)
        best, better = cost(), True
        while better:
            better = False
            for i in range(count):
                for values, options in ((ticks, range(least, most + 1)), (shifts, range(-2, 3))):
                    keep = values[i]
                    for option in options:
                        values[i] = option
                        now = cost()
                        if now < best - 1e-9:
                            best, keep, better = now, option, True
                    values[i] = keep
        return ticks, shifts, [(i, j, round(goes + shifts[j] - shifts[i] + v * ticks[i], 1)) for i, j, goes in feet]
    taken = float(speed) if speed else ground_speed(drawings, usual)
    ticks, shifts, slips = solve(taken)
    return {"speed": round(taken, 2), "ticks": ticks, "shifts": shifts, "feet": len(slips), "slip": max([abs(s) for *_, s in slips] or [0.]),
            "worst": sorted(slips, key=lambda item: -abs(item[2]))[:4]}


def feet_of(drawings: Sequence[Drawing], legs: Sequence[dict]) -> list[list[float | None]]:
    """For every dyed leg the front edge of its foot in each drawing in which it stands; None where it is in the air."""
    out = []
    for leg in legs:
        places: list[float | None] = []
        for drawing in drawings:
            rows, columns = np.nonzero(tones_mask(drawing.rgba, leg["signal"]))
            low = len(drawing.rgba) - 1 - rows.max() + drawing.y if len(rows) else 99
            foot = columns[rows > rows.max() - max(4, ground_band(drawing) // 2)] if len(rows) else columns
            places.append(float(drawing.x + foot.max()) if low <= 2 and len(foot) >= 6 else None)
        out.append(places)
    return out


def leg_times(drawings: Sequence[Drawing], legs: Sequence[dict], usual: float, least: int, most: int, speed: float | None = None) -> dict:
    """Ticks and speed of a loop from its dyed legs: every foot, as long as it stands, goes back evenly. Returns for every leg
    and drawing how far the foot lies from its even place (above 0: too far in front)."""
    count, feet = len(drawings), feet_of(drawings, legs)
    runs = []
    for number, places in enumerate(feet):
        if None not in places:
            raise ValueError("a leg stands on the ground in every drawing: it cannot walk; look at the dyed drawings (check)")
        for start in range(count):
            if places[start] is not None and places[start - 1] is None:
                run = [start]
                while places[(run[-1] + 1) % count] is not None:
                    run.append((run[-1] + 1) % count)
                if len(run) > 1:
                    runs.append((number, run))
    if not runs:
        raise ValueError("no foot of \"legs\" stands in two drawings that follow each other: their marks have to hold each leg down to its foot; "
                         "or leave \"legs\" out and write the ticks into the order (a1:3 b1:3 ...)")

    def fitted(ticks: Sequence[int]) -> tuple[float, list[np.ndarray]]:
        times = [np.cumsum([0] + [ticks[i] for i in run[:-1]]) for _, run in runs]
        places = [np.array([feet[number][i] for i in run]) for number, run in runs]
        inner = [(t - t.mean(), x - x.mean()) for t, x in zip(times, places)]
        v = speed or -sum((t * x).sum() for t, x in inner) / max(1e-9, sum((t * t).sum() for t, _ in inner))
        return v, [x + v * t for t, x in inner]

    def cost(ticks: Sequence[int]) -> float:
        return sum((np.abs(off) ** 2).sum() for off in fitted(ticks)[1]) + 2 * sum((t - usual) ** 2 for t in ticks) + 1.5 * (sum(ticks) - usual * count) ** 2 / count
    ticks = [min(most, max(least, round(usual)))] * count
    best, better = cost(ticks), True
    while better:
        better = False
        for i in range(count):
            for option in range(least, most + 1):
                trial = [*ticks[:i], option, *ticks[i + 1:]]
                if (now := cost(trial)) < best - 1e-9:
                    ticks, best, better = trial, now, True
    v, off = fitted(ticks)
    table = [[0.] * count for _ in legs]
    for (number, run), values in zip(runs, off):
        for i, value in zip(run, values):
            table[number][i] = float(value)
    return {"speed": round(float(v), 2), "ticks": ticks, "off": table}


def knee_of(mask: np.ndarray) -> float:
    """The row from which a leg may lean: a third of the way down."""
    rows = np.nonzero(mask)[0]
    return rows.min() + .35 * (rows.max() - rows.min()) if len(rows) else mask.shape[0]


def leaned(drawing: Drawing, legs: Sequence[dict], shifts: Sequence[int]) -> Drawing:
    """Dyed legs lean by whole dots from the hip down until their feet are at the right place; the foot itself stays as it was
    painted. legs: from the farthest to the nearest one."""
    if not any(shifts):
        return drawing
    from scipy import ndimage
    reach = max(map(abs, shifts)) + 2
    old = np.pad(drawing.rgba, ((0, 0), (reach, reach), (0, 0)))
    there, square = solid(old), np.ones((3, 3), bool)
    masks = [tones_mask(old, leg["signal"]) for leg in legs]
    taken = np.any(masks, 0)
    dark = there & ~taken & (pixel_edit.brightness(old) <= 52)
    line = dark_line_of(old, taken)
    parts = []
    for mask in reversed(masks):                                                         # spots inside a leg and the line round it go with it
        inside = ndimage.binary_closing(np.pad(mask, 3), np.ones((5, 5)))[3:-3, 3:-3] & there
        around = ndimage.binary_dilation(mask, square, 2) & dark
        own = mask | ((inside | around) & ~taken)
        taken = taken | own
        parts.insert(0, own)
    away = np.stack([ndimage.distance_transform_cdt(~mask, "chessboard") if mask.any() else np.full(mask.shape, 999) for mask in masks])
    nearest = away.argmin(0)
    knees = np.array([knee_of(mask) for mask in masks])
    body = there & ~taken
    label, count = ndimage.label(body, square)
    small = np.bincount(label.ravel(), minlength=count + 1)[label] < .02 * there.sum()
    thin = ~ndimage.binary_opening(body, square)                                         # crumbs of an edge beside a leg, in a colour of their own
    crumbs = body & (away.min(0) <= 3) & (small | thin) & (np.arange(len(old))[:, None] > knees[nearest])
    for number, part in enumerate(parts):
        part |= crumbs & (nearest == number)
    body &= ~crumbs
    owner = np.where(body, -1, 0)
    new = np.where(body[..., None], old, 0).astype(np.uint8)
    moved = np.zeros(there.shape, bool)
    for number, (part, mask, shift) in enumerate(zip(parts, masks, shifts), 1):
        rows, columns = np.nonzero(part)
        if not mask.any():
            continue
        top, low = np.nonzero(mask)[0].min(), np.nonzero(mask)[0].max()
        knee, ankle = knee_of(mask), low - max(5, .2 * (low - top))
        by = np.round(shift * np.clip((rows - knee) / max(1., ankle - knee), 0, 1)).astype(int)
        shown = (owner[rows, columns + by] != -1) | (2 * number > len(legs))                 # the farther legs go behind the body
        new[rows[shown], (columns + by)[shown]] = old[rows, columns][shown]
        owner[rows[shown], (columns + by)[shown]] = number
        moved[rows[by != 0], columns[by != 0]] = moved[rows[by != 0], (columns + by)[by != 0]] = True
    for row, column in zip(*np.nonzero(there & ~solid(new))):                             # what a leg covered: more of the same thing, or ground
        left, right = np.nonzero(owner[row, :column])[0], np.nonzero(owner[row, column + 1:])[0]
        if len(left) and len(right) and column - left[-1] <= reach + 1 and right[0] <= reach and owner[row, left[-1]] == owner[row, column + 1 + right[0]]:
            near = [c for c in (left[-1], column + 1 + right[0]) if pixel_edit.brightness(new[row, c][None])[0] > 52] or [left[-1]]
            new[row, column] = new[row, min(near, key=lambda c: abs(c - column))]
    near = ndimage.binary_dilation(moved, square, 2)
    light = solid(new) & ((pixel_edit.brightness(new) > 52) | tones_mask(new, [tone for leg in legs for tone in leg["signal"]]))
    if len(line):                                                                        # the line again where a leg lies open now
        new[~solid(new) & ndimage.binary_dilation(light) & near] = (*map(int, line[0]), 255)
    new[solid(new) & ~light & ~ndimage.binary_dilation(light, square) & near] = 0
    label, count = ndimage.label(solid(new), square)
    if count > 1:
        sizes = np.bincount(label.ravel())
        new[(sizes[label] < 8) & (label > 0) & near] = 0
    part, cut, under = trimmed(new)
    return drawing._replace(rgba=part, x=drawing.x - reach + cut, y=drawing.y + under)


# ------------------------------------------------------------------ join
def like_it(signal: Sequence[int], own: np.ndarray) -> tuple[int, int, int] | None:
    """The sprite's own colour in the hue of a signal tone and about as light: what a painter gave that tone by mistake."""
    lab, tone = pg.to_oklab(own), pg.to_oklab(np.array([signal]))[0]
    turn = np.abs((np.arctan2(lab[:, 2], lab[:, 1]) - np.arctan2(tone[2], tone[1]) + np.pi) % (2 * np.pi) - np.pi)
    good = (np.hypot(lab[:, 1], lab[:, 2]) > .04) & (turn < np.radians(35)) & (np.abs(lab[:, 0] - tone[0]) < .15)
    return tuple(int(v) for v in own[good][((lab[good] - tone) ** 2).sum(1).argmin()]) if good.any() else None


def undyed(rgba: np.ndarray, marks: dict[str, dict], own: np.ndarray) -> np.ndarray:
    """Dyed parts in their own colours again. A few dots of a signal colour far from its part (on a lip, on a buckle, a dark blue
    handle painted in the blue of the sleeve) take the sprite's own colour that is like it, or else the one commonest round them."""
    from scipy import ndimage
    out = rgba.copy()
    every = [tone for mark in marks.values() for tone in mark["signal"]]
    dyed = tones_mask(rgba, every)
    if not dyed.any():
        return out
    hands = [mark for mark in marks.values() if mark["hand"]]                            # skin beside a hand is a wrist, not light
    wrist = tones_mask(rgba, [tone for hand in hands for tone in hand["back"]])
    wrist &= ndimage.binary_dilation(tones_mask(rgba, [tone for hand in hands for tone in hand["signal"]]), np.ones((3, 3)), 4)
    for mark in marks.values():
        mask = tones_mask(rgba, mark["signal"])
        found = blobs(mask, 1)
        if not found:
            continue
        far = ndimage.distance_transform_edt(~found[0][3])
        reach = max(5., .1 * np.ptp(np.nonzero(solid(rgba))[0]))                              # another piece of the same sleeve, behind hair or a strap
        part = mask & ((far < 5) | np.any([f[3] for f in found if f[0] >= 6 and (f[0] >= .3 * found[0][0] or far[f[3]].min() < reach)] or [found[0][3]], 0))
        for signal, back in zip(mark["signal"], mark["back"]):
            of_it = (rgba[..., :3] == np.uint8(signal)).all(-1)
            out[part & of_it, :3] = back
            if (like := like_it(signal, own)) is not None:
                out[mask & ~part & of_it, :3] = like
                mask &= ~of_it | part
        for row, column in zip(*np.nonzero(mask & ~part)):
            for reach in (1, 2, 3, 4):
                window = (slice(max(row - reach, 0), row + reach + 1), slice(max(column - reach, 0), column + reach + 1))
                good = solid(rgba[window]) & ~dyed[window] & (pixel_edit.brightness(rgba[window]) > 52)
                if good.any():
                    out[row, column, :3] = Counter(map(tuple, rgba[window][good][:, :3].tolist())).most_common(1)[0][0]
                    break
            else:
                out[row, column, :3] = mark["back"][1]
        tones = np.array(mark["back"] + [tuple(int(v) for v in tone) for tone in dark_line_of(rgba, dyed)])
        lightness, seen = pg.to_oklab(tones)[:, 0], rgba.copy()
        for dark in (True, False):                                                       # first in the line round the part, then on the part
            light = dye_light(seen, part, dyed, mark, dark) & ~wrist
            if light.any():
                out[light, :3] = seen[light, :3] = tones[np.abs(pg.to_oklab(rgba[light][:, :3])[:, :1] - lightness[None]).argmin(1)]
    line = dark_line_of(rgba, dyed)
    if len(line):                                                                        # the line round a dyed part, where it took some of the dye
        open_ = np.pad(~solid(rgba), 1, constant_values=True)
        rim = solid(rgba) & ~dyed & ndimage.binary_dilation(open_)[1:-1, 1:-1] & ndimage.binary_dilation(dyed, np.ones((3, 3)))
        out[rim & (pixel_edit.brightness(rgba) <= 80), :3] = line[0]
    return out


def dark_line_of(rgba: np.ndarray, dyed: np.ndarray) -> np.ndarray:
    """The dark line of this drawing: its commonest dark colour."""
    dark = rgba[solid(rgba) & ~dyed & (pixel_edit.brightness(rgba) <= 52)][:, :3]
    return np.array([Counter(map(tuple, dark.tolist())).most_common(1)[0][0]]) if len(dark) else np.zeros((0, 3), int)


def dye_light(rgba: np.ndarray, part: np.ndarray, dyed: np.ndarray, mark: dict, dark: bool = False) -> np.ndarray:
    """Dots in the hue of a signal colour against the dyed part: its light, which was read as another colour of the sprite. A
    colour that this part has in the sprite (a spot of moss, a buckle) counts only as single dots and thin lines."""
    from scipy import ndimage
    lab, tone = pg.to_oklab(rgba[..., :3]), pg.to_oklab(np.array(mark["signal"]))[1:4].mean(0)
    turn = np.arctan2(lab[..., 2], lab[..., 1]) - np.arctan2(tone[2], tone[1])
    if mark["name"] == "yellow":                       # its light is orange to brown, as its shade
        turn += np.radians(14)
    turn = np.abs((turn + np.pi) % (2 * np.pi) - np.pi)
    leans = solid(rgba) & ~dyed & (np.hypot(lab[..., 1], lab[..., 2]) > .03) & (turn < np.radians(60))
    lone = np.zeros(part.shape, bool)
    if not dark:                                       # dye and dark line mixed: one dot of a colour that nothing round it has, nor the part in the sprite
        for row, column in zip(*np.nonzero(leans & ndimage.binary_dilation(part) & ~tones_mask(rgba, mark["beside"]))):
            window = (slice(max(row - 1, 0), row + 2), slice(max(column - 1, 0), column + 2))
            lone[row, column] = (solid(rgba[window]) & ~dyed[window] & (np.linalg.norm(lab[window] - lab[row, column], axis=-1) < .08)).sum() == 1
        leans &= turn < np.radians(30)
    if dark:
        leans &= pixel_edit.brightness(rgba) <= 80
    wide = ndimage.binary_opening(leans, np.ones((2, 2)))
    thin = leans & ~wide & ~ndimage.binary_dilation(wide)
    strange = leans & ~tones_mask(rgba, mark["beside"]) if len(mark["beside"]) else leans
    against, light = ndimage.binary_dilation(part, np.ones((3, 3))), lone
    for kind, within, most in ((thin, thin, 12), (strange, leans, 12), (leans, leans, 5)):   # whatever hangs together with something larger is real
        label, count = ndimage.label(within, np.ones((3, 3)))
        touches = np.bincount(label[against], minlength=count + 1) > 0
        small = np.bincount(label.ravel(), minlength=count + 1) <= most
        light |= kind & (touches & small)[label]
    return light


def world_places(drawings: list[Drawing], ticks: Sequence[int]) -> list[Drawing]:
    """A leap goes on evenly: between the drawing that leaves the ground and the one that lands, the body's middle moves by the
    same amount in every tick."""
    out = list(drawings)
    ground = [d.y <= 1 for d in out]
    i = 0
    while i < len(out):
        if ground[i] or i == 0:
            i += 1
            continue
        start = i - 1
        end = i
        while end < len(out) and not ground[end]:
            end += 1
        if end < len(out):
            first, last = body_middle(out[start]), body_middle(out[end])
            total, gone = sum(ticks[start:end]), 0
            for k in range(start + 1, end):
                gone += ticks[k - 1]
                want = first + (last - first) * gone / total
                out[k] = out[k]._replace(x=out[k].x + round(want - body_middle(out[k])))
        i = end + 1
    return out


def on_canvas(drawings: Sequence[Drawing]) -> tuple[list[np.ndarray], list[int]]:
    """All drawings on one canvas, and the anchor on it (column, first row under the feet)."""
    left, right = min([-2] + [d.x for d in drawings]) - 1, max([2] + [d.right for d in drawings]) + 1
    low, high = min([0] + [d.y for d in drawings]) - 1, max(d.top for d in drawings) + 1
    frames = []
    for drawing in drawings:
        page = np.zeros((high - low, right - left, 4), np.uint8)
        rows, columns = drawing.rgba.shape[:2]
        page[high - drawing.top:high - drawing.top + rows, drawing.x - left:drawing.x - left + columns] = drawing.rgba
        frames.append(page)
    return frames, [-left, high]


def play(frames: Sequence[np.ndarray], anchor: Sequence[int], ticks: Sequence[int], path: Path, speed: float, sprite: np.ndarray, rounds: int = 3) -> None:
    """The move in motion, enlarged, on a ground with marks: a loop runs over them at its speed. The finished sprite stands beside it
    on the same line, so that a figure that grows, shrinks or changes its colours is seen."""
    high, wide = frames[0].shape[:2]
    zoom = 4 if high <= 110 else 3 if high <= 160 else 2
    margin, top = 18, max(4, sprite.shape[0] + 3 - anchor[1])
    start = sprite.shape[1] + 2 * margin                                                    # where the moving part of the picture begins
    still, ground = Image.fromarray(sprite, "RGBA"), top + anchor[1]
    pictures, times, gone = [], [], 0.
    for _ in range(rounds if speed else 1):
        for frame, tick in zip(frames, ticks):
            page = Image.new("RGB", (start + wide + 2 * margin, top + high + 6), PAPER)
            pen = ImageDraw.Draw(page)
            pen.rectangle([0, ground, page.width, page.height], fill=(84, 92, 104))
            for x in range(start - 24, page.width + 24, 24):
                at = round(x - gone % 24) if speed else x
                pen.line([(at, ground), (at - 3, page.height)], fill=(120, 130, 144))
            pen.rectangle([0, 0, start - 3, page.height], fill=(54, 60, 71))
            pen.rectangle([0, ground, start - 3, page.height], fill=(76, 83, 94))
            page.paste(still, (margin, ground - still.height), still)
            picture = Image.fromarray(frame, "RGBA")
            page.paste(picture, (start + margin, top), picture)
            pictures.append(page.resize((page.width * zoom, page.height * zoom), Image.Resampling.NEAREST))
            times.append(tick)
            gone += speed * tick
    edges = np.round(np.cumsum([0] + times) * TICK_MS).astype(int)
    pictures[0].save(path, save_all=True, append_images=pictures[1:], duration=np.diff(edges).tolist(), loop=0, lossless=True, quality=60)


EVENTS = ("in", "tell", "hit", "active_end", "cancel", "chain", "impact", "hold", "end", "sfx", "step_l", "step_r")


def event_name(name: str) -> str:
    """A name build_animation_clips.py knows; any other word becomes custom:<word>."""
    word = "_".join(str(name).split())
    if not word:
        raise ValueError("an event needs a name")
    return word if word in EVENTS or word.startswith("custom:") else f"custom:{word}"


def write_set(folder: Path, name: str, frames: Sequence[np.ndarray], anchor: Sequence[int], record: dict, sprite: np.ndarray) -> None:
    """clean/, motion.json (the drawings of one move, as pixel_motion.py poses reads them), clips.json for
    build_animation_clips.py, and look.webp."""
    (folder / "clean").mkdir()
    files = []
    for index, frame in enumerate(frames):
        files.append(f"clean/frame_{index:03d}.png")
        Image.fromarray(frame, "RGBA").save(folder / files[-1])
    high, wide = frames[0].shape[:2]
    edges = np.round(np.cumsum([0] + record["ticks"]) * TICK_MS).astype(int)
    motion = {"schema": SET_SCHEMA, "tool": TOOL, "name": name, "frameSize": [wide, high], "anchor": list(anchor),
              "durationsMs": np.diff(edges).tolist(), "loopPolicy": "cycle" if record["loop"] else "oneshot", **record}
    forge_core.write_json(folder / "motion.json", motion)
    clip = {"frames": list(range(len(frames))), "ticks": record["ticks"], "loop_policy": motion["loopPolicy"],
            "events": [{"at": at, "name": event_name(event)} for event, at in record["events"].items()]}
    if record.get("speed"):
        clip["stride_px_per_frame"] = round(record["speed"] * sum(record["ticks"]) / len(frames), 3)
    forge_core.write_json(folder / "clips.json", {
        "schema": CLIPS_SCHEMA, "frames": [{"name": f"{index:02d}-{drawing}", "file": file} for index, (file, drawing) in enumerate(zip(files, record["drawings"]))],
        "anchor_px": list(anchor), "sampling": "nearest", "pixel_art": True, "art_source": "mixed", "clips": {name: clip}})
    play(frames, anchor, record["ticks"], folder / "look.webp", record.get("speed") or 0., sprite)


def cmd_join(o: argparse.Namespace) -> dict:
    work = Work(o.plan)
    if o.move not in work.plan["moves"]:
        raise ValueError(f"the plan has no move {o.move!r}")
    move = work.move(o.move)
    work.use(o.move)
    names, ticks = parse_order(work, move.get("order") or "")
    drawings = [work.drawing(name) for name in names]
    loop, warnings, facts = bool(move.get("loop")), [], {}
    missing = [name for name, tick in zip(names, ticks) if tick is None]
    if loop:
        speed = move.get("speed")
        if missing and len(missing) < len(names):
            raise ValueError("give every drawing of the order its ticks, or none (then the standing feet give them)")
        if missing:
            low, high = move.get("ticks") or (2, 5)
            legs = move.get("legs") or []
            if set(legs) - set(work.marks):
                raise ValueError(f"move {o.move}: \"legs\" names marks of this move, from the farthest to the nearest ({', '.join(work.marks) or 'it has none'})")
            if legs:
                facts = leg_times(drawings, [work.marks[n] for n in legs], float(move.get("beat") or 3), int(low), int(high), speed)
                most = max(2, round(float(move.get("lean", .07)) * work.sprite.shape[0]))
                lean = [[max(-most, min(most, -round(off))) for off in row] for row in facts["off"]]
                drawings = [leaned(d, [work.marks[n] for n in legs], [row[i] for row in lean]) for i, d in enumerate(drawings)]
                left = [(abs(off + by), i, n) for n, row, moved in zip(legs, facts["off"], lean) for i, (off, by) in enumerate(zip(row, moved))]
                facts |= {"feet": sum(1 for row in facts["off"] for off in row if off), "slip": round(max(left)[0], 1), "shifts": [0] * len(drawings), "worst": [],
                          "leaned": {names[i]: {n: row[i] for n, row in zip(legs, lean) if row[i]} for i in range(len(names)) if any(row[i] for row in lean)}}
                far = [f"{names[i]} ({n}, {v:.0f})" for v, i, n in sorted(left, reverse=True)[:4] if v > 2.5]
                if far:
                    warnings.append(f"a foot stands beside its even place by more than a leg may lean here: {', '.join(far)} dots; paint this drawing again, or an even row (\"even\")")
            else:
                facts = feet_times(drawings, speed, float(move.get("beat") or 3), int(low), int(high))
            if facts["feet"] < 3:
                raise ValueError("too few feet stand in two drawings that follow each other; write the ticks into the order (a1:3 b1:3 ...)")
            ticks, speed = facts["ticks"], facts["speed"]
            drawings = [d._replace(x=d.x + s) for d, s in zip(drawings, facts["shifts"])]
            slide = max(4, .06 * work.sprite.shape[0])
            far = [f"{names[i]} > {names[j]} by {s:+.0f}" for i, j, s in facts["worst"] if abs(s) > slide]
            if far:
                warnings.append(f"a standing foot slides against the ground: {', '.join(far)} dots; paint a drawing between these two, or an even row (\"even\")")
        advance = 0
    else:
        if missing:
            ticks = [tick or 3 for tick in ticks]
            warnings.append(f"{len(missing)} drawings have no ticks; each stays 3 of them (a wind-up wants more, the blow itself 1 or 2)")
        drawings = world_places(drawings, ticks)
        speed = 0
        shift, share = feet_shift(drawings[-1], drawings[0]) if drawings[-1].y <= 1 and drawings[0].y <= 1 else (0, 0)
        advance = int(move.get("advance", shift if share >= .4 else round(body_middle(drawings[-1]) - body_middle(drawings[0]))))
    events = {}
    for event, name in (move.get("events") or {}).items():
        if name not in names:
            raise ValueError(f"event {event}: {name} is not in the order")
        events[event] = names.index(name)
    frames, anchor = on_canvas(drawings)
    accepted = [drawing.name == "sprite" and np.array_equal(drawing.rgba, work.dyed) for drawing in drawings]        # it is in the set as it is, dot by dot
    plain = on_canvas([d._replace(rgba=work.sprite) if own else d for d, own in zip(drawings, accepted)])[0]
    clean = [frame if own else undyed(frame, work.marks, work.own) for frame, own in zip(plain, accepted)]
    under = [name for name, drawing in zip(names, drawings) if drawing.y < 0]
    if under:
        warnings.append(f"{', '.join(under[:6])}: something hangs below the ground line; lift the drawing (\"air\") or erase it (\"repairs\")")
    sheets = dict.fromkeys(numbered(name)[0] for name in names if name != "sprite")
    record = {"drawings": names, "ticks": [int(t) for t in ticks], "loop": loop, "events": events, "advance": advance,
              "paintings": {sheet: work.record(sheet)["painting"] for sheet in sheets if "painting" in work.record(sheet)},
              **({"speed": float(speed)} if speed else {}), **({"feet": {k: facts[k] for k in ("feet", "slip", "shifts", "leaned") if k in facts}} if facts else {})}
    with forge_core.staged_output(o.output_dir, prefix=".painted-motion-") as folder:
        record["qa"] = {"status": "warn" if warnings else "pass", "warnings": warnings, "notProven": NOT_PROVEN}
        write_set(folder, o.move, clean, anchor, record, work.sprite)
        if work.marks:
            (folder / "dyed").mkdir()
            for index, frame in enumerate(frames):
                Image.fromarray(frame, "RGBA").save(folder / "dyed" / f"frame_{index:03d}.png")
    return {"status": "warn" if warnings else "ok", "outputDir": o.output_dir.as_posix(), "drawings": len(names), "ticks": record["ticks"],
            "seconds": round(sum(record["ticks"]) / 60, 2), **({"speed": record["speed"], "speedPerSecond": round(record["speed"] * 60, 1)} if speed else {}),
            "advance": advance, **({"slip": facts["slip"]} if facts else {}), "warnings": warnings,
            "next": "look at look.webp at the size of the game" + (f"; when the order stays, {scripts(True)[1]} hands --plan {kp.place(o.plan)} --set {kp.place(o.output_dir)} "
                                                                     "--output-dir <a new folder>" if any(mark["hand"] for mark in work.marks.values()) else "")}


# ------------------------------------------------------------------ hands
def by_number(path: Path) -> list[Any]:
    """Numbers by value: frame_1000.png comes after frame_999.png, not after frame_100.png."""
    return [int(part) if part.isdigit() else part.lower() for part in re.split(r"(\d+)", path.name)]


def load_set(folder: Path) -> tuple[dict, list[np.ndarray], list[np.ndarray]]:
    record = forge_core.read_json(folder / "motion.json", strict=True)
    if record.get("schema") != SET_SCHEMA:
        raise ValueError(f"{folder} is not a set of painted_motion.py join")
    clean = [pixel_edit.load_cells(path) for path in sorted((folder / "clean").glob("*.png"), key=by_number)]
    dyed = [pixel_edit.load_cells(path) for path in sorted((folder / "dyed").glob("*.png"), key=by_number)]
    if len(dyed) != len(clean):
        raise ValueError(f"{folder} has no dyed drawings: only parts named in \"marks\" can be painted again")
    return record, clean, dyed


def hand_core(mask: np.ndarray) -> np.ndarray:
    """The hand itself: the largest place of its colour, without thin tails."""
    from scipy import ndimage
    found = blobs(mask, 1)
    if not found:
        return np.zeros(mask.shape, bool)
    core = ndimage.binary_opening(found[0][3], np.ones((2, 2)))
    return ndimage.binary_dilation(core, np.ones((3, 3))) & found[0][3] if core.any() else found[0][3]


def cmd_hands(o: argparse.Namespace) -> dict:
    work = Work(o.plan)
    record, clean, dyed = load_set(o.set)
    accepted = [np.array_equal(trimmed(frame)[0], work.sprite) for frame in clean]           # the finished sprite has its hands
    marks = {name: mark for name, mark in work.marks.items() if mark["hand"]}
    if not marks:
        raise ValueError("no mark of the plan has \"hand\", the words for what the bare hand is and holds")
    fields = []
    for mark, facts in marks.items():
        for index, frame in enumerate(dyed):
            if accepted[index]:
                continue
            core = hand_core(tones_mask(frame, facts["signal"]))
            if core.sum() >= 8:
                rows, columns = np.nonzero(core)
                fields.append((mark, index, (columns.min() + columns.max() + 1) / 2, (rows.min() + rows.max() + 1) / 2,
                               max(columns.max() - columns.min(), rows.max() - rows.min()) + 1))
    if not fields:
        raise ValueError("no hand was found in the set")
    side = max(13, int(np.percentile([f[4] for f in fields], 90)) + 6) | 1
    size = o.size
    zoom = next((z for z in range(14, 5, -1) if (size[0] // (side * z + z)) * (size[1] // (side * z + z)) >= min(len(fields), 48)), 6)
    step = side * zoom + zoom
    columns, rows = size[0] // step, size[1] // step
    most = columns * rows
    sheets = [fields[start:start + most] for start in range(0, len(fields), most)]
    with forge_core.staged_output(o.output_dir, prefix=".painted-motion-") as folder:
        entries, files = [], []
        for number, part in enumerate(sheets, 1):
            page = np.zeros((size[1], size[0], 3), np.uint8)
            cells = []
            for at, (mark, index, x, y, _) in enumerate(part):
                window = cut_round(dyed[index], x, y, (side, side))
                left, top = at % columns * step + zoom // 2, at // columns * step + zoom // 2
                page[top:top + side * zoom, left:left + side * zoom] = on_ground(window, work.key).repeat(zoom, 0).repeat(zoom, 1)
                cells.append({"mark": mark, "drawing": index, "x": round(x), "y": round(y), "at": [left, top]})
            Image.fromarray(page).save(folder / f"{number}-hands.png")
            (folder / f"prompt-{number}.txt").write_text(hand_words(work, marks, cells, side, zoom, columns, size) + "\n", encoding="utf-8", newline="\n")
            files.append(f"{number}-hands.png")
            entries.append(cells)
        forge_core.write_json(folder / "ask.json", {
            "schema": ASK_SCHEMA, "tool": TOOL, "kind": "hands", "key": work.key, "size": list(size), "side": side, "zoom": zoom, "references": files,
            "set": forge_core.file_ref(o.set / "motion.json", o.output_dir.parent), "sheets": entries,
            "next": hands_step("<this folder>", len(sheets), size, "<the plan>", "<the set>")})
    return {"status": "ok", "outputDir": o.output_dir.as_posix(), "hands": len(fields), "sheets": len(sheets), "side": side, "zoom": zoom,
            "next": hands_step(o.output_dir.as_posix(), len(sheets), size, o.plan.as_posix(), o.set.as_posix(), True)}


def hands_step(folder: str, count: int, size: Sequence[int], plan: str, source: str, called: bool = False) -> str:
    media, own = scripts(called)
    each = "" if count == 1 else f"for N = 1 to {count}: "
    n = "1" if count == 1 else "N"
    paintings = " ".join(f"NEW-{number}/generated.png" for number in range(1, count + 1))
    return (f"{each}{media} image --prompt-file {kp.place(f'{folder}/prompt-{n}.txt')} --reference {kp.place(f'{folder}/{n}-hands.png')} --size {size[0]}x{size[1]} "
            f"--out-dir NEW-{n}; then {own} read --plan {kp.place(plan)} --ask {kp.place(folder)} --set {kp.place(source)} --painting {paintings} --output-dir <a new set>")


def hand_words(work: Work, marks: dict, cells: list, side: int, zoom: int, columns: int, size: Sequence[int]) -> str:
    wide = side * zoom
    kinds, lines = [], []
    for mark, facts in marks.items():
        count = sum(1 for cell in cells if cell["mark"] == mark)
        if not count:
            continue
        kinds.append(f"{facts['name'].upper()} in {WORDS[count] if count < 10 else count} of them")
        tones = ", ".join(pixel_edit.hex_of(t) for t in dict.fromkeys(facts["back"]))
        lines.append(f"- Every {facts['name'].upper()} glove becomes this: {facts['hand'].rstrip('.')}. Only these tones, flat, from light to dark: {tones}.")
    hand = max(3, side - 6)
    return "\n\n".join([
        f"The attached picture is a contact sheet of {len(cells)} small cut-outs from one pixel-art animation, much enlarged: every square pixel of "
        f"the sprite is {zoom} x {zoom} points here. The cut-outs lie in rows of {columns}, each {wide} x {wide} points, with black lines between them. "
        f"In the middle of each is ONE hand of the same figure: {work.sentence('who')}. The hand still wears a flat coloured glove without any "
        f"drawing in it: {', '.join(kinds)}.",
        "Paint the same sheet once more: the same size, every cut-out at the same place, every square pixel round the glove as it is. Change "
        "only one thing: take the gloves off.\n" + "\n".join(lines),
        f"Draw them as a master pixel artist draws a hand only {hand} square pixels wide or less. It fills exactly the shape of the glove: the same "
        "outline, the same size, the same place. It is a hand, not a ball and not an open palm: the fingers lie close together, told apart by one, "
        "two or three short darker lines one square pixel wide; the thumb is set off by one short darker line; a hand that holds something is "
        "closed round it. The upper left edge is a little lighter, the lower right edge one tone darker. In neighbouring cut-outs it is the same "
        "hand from the same side, only turned: draw it in the same way.",
        f"The dark outline round the hand stays as it is. No glove colour is left anywhere. No single stray pixels, no blur, no soft gradients, no "
        f"new things, no text, no numbers. Every square pixel is exactly {zoom} x {zoom} points, on the same squares as in the attached picture. The "
        f"finished picture is {size[0]} x {size[1]} points large."])


def shade_of_glove(window: np.ndarray, own: np.ndarray, marks: dict[str, dict], hand: np.ndarray, painted: np.ndarray) -> np.ndarray:
    """Dots against the glove that were read as another colour of the sprite, and which the painter took for the glove as well:
    there is a hand now. hand: its tones (OKLab), painted: where the painted cut-out has them."""
    from scipy import ndimage
    before = ((hand[None, None] - pg.to_oklab(window[..., :3])[:, :, None]) ** 2).sum(-1).min(-1) > .0144
    free = solid(window) & ~own & painted & before & (pixel_edit.brightness(window) > 52)
    free &= ~tones_mask(window, [tone for mark in marks.values() for tone in mark["signal"]]) & ndimage.binary_dilation(own, np.ones((3, 3)), 3)
    label, count = ndimage.label(free | own)
    whole = np.isin(label, np.unique(label[own])) & free
    return whole if whole.sum() <= .6 * own.sum() else np.zeros(own.shape, bool)


def read_hands(o: argparse.Namespace, ask: dict) -> dict:
    work = Work(o.plan)
    if o.set is None:
        raise ValueError("--set names the set whose hands were painted")
    record, clean, dyed = load_set(o.set)
    if len(o.painting) != len(ask["sheets"]):
        raise ValueError(f"{len(ask['sheets'])} sheets of hands were asked for: one --painting for each, in their order")
    side, zoom, size = ask["side"], ask["zoom"], ask["size"]
    changed, misses, worst = 0, [], 0.
    edge = max(1, zoom // 5)
    for number, (path, cells) in enumerate(zip(o.painting, ask["sheets"]), 1):
        with Image.open(path) as opened:
            painted = np.array(opened.convert("RGB").resize(tuple(size), Image.Resampling.NEAREST)).astype(int)
        with Image.open(o.ask / f"{number}-hands.png") as opened:
            asked = np.array(opened.convert("RGB")).astype(int)
        for cell in cells:
            facts, index = work.marks[cell["mark"]], cell["drawing"]
            (left, top), span = cell["at"], side * zoom
            source = asked[top:top + span, left:left + span]
            window = cut_round(dyed[index], cell["x"], cell["y"], (side, side))
            if (np.abs(on_ground(window, ask["key"]).astype(int) - source[zoom // 2::zoom, zoom // 2::zoom]).sum(-1) > 0).sum() > 4:
                raise ValueError("this set is not the one whose hands were asked for")
            around = ~np.isin(source @ np.array([65536, 256, 1]), [r * 65536 + g * 256 + b for m in work.marks.values() for r, g, b in m["signal"]])
            best = None
            for dy in range(-zoom, zoom + 1, 2):                                          # the painter shifts a cut-out by a few points
                for dx in range(-zoom, zoom + 1, 2):
                    y, x = top + dy, left + dx
                    if y < 0 or x < 0 or y + span > size[1] or x + span > size[0]:
                        continue
                    gap = np.abs(painted[y:y + span, x:x + span][::3, ::3] - source[::3, ::3]).sum(-1)[around[::3, ::3]].mean()
                    if best is None or gap < best[0]:
                        best = float(gap), x, y
            gap, x, y = best
            worst = max(worst, gap)
            if gap > 90:
                misses.append(f"{record['drawings'][index]} ({cell['mark']})")
                continue
            squares = painted[y:y + span, x:x + span].reshape(side, zoom, side, zoom, 3).transpose(0, 2, 1, 3, 4)
            dots = np.median(squares[:, :, edge:zoom - edge, edge:zoom - edge].reshape(side, side, -1, 3), 2)
            core = hand_core(tones_mask(dyed[index], facts["signal"]))
            tones = np.array(list(dict.fromkeys(facts["back"])))
            lab = pg.to_oklab(tones)
            gaps = ((lab[None, None] - pg.to_oklab(dots)[:, :, None]) ** 2).sum(-1)
            corner = cell["x"] - side // 2, cell["y"] - side // 2
            own = cut_round(np.uint8(core[..., None] * np.uint8([255] * 4)), cell["x"], cell["y"], (side, side))[..., 3] > 0
            own |= shade_of_glove(window, own, work.marks, lab, gaps.min(-1) < .0036)
            for row, column in zip(*np.nonzero(own)):
                r, c = row + corner[1], column + corner[0]
                if 0 <= r < core.shape[0] and 0 <= c < core.shape[1]:
                    new = tones[int(gaps[row, column].argmin())]
                    changed += int((clean[index][r, c, :3] != new).any())
                    clean[index][r, c, :3] = new
    warnings = [f"no hand was taken for {', '.join(misses[:8])}: the painter changed what lies round it"] if misses else []
    keep = {k: v for k, v in record.items() if k not in ("schema", "tool", "name", "frameSize", "anchor", "durationsMs", "loopPolicy", "qa")}
    keep["handsPainted"] = sum(len(cells) for cells in ask["sheets"]) - len(misses)
    keep["paintings"] = {**record.get("paintings", {}), "hands": [forge_core.file_ref(path, o.output_dir.parent) for path in o.painting]}
    with forge_core.staged_output(o.output_dir, prefix=".painted-motion-") as folder:
        keep["qa"] = {"status": "warn" if warnings else "pass", "warnings": warnings, "notProven": NOT_PROVEN}
        write_set(folder, record["name"], clean, record["anchor"], keep, work.sprite)
        shutil.copytree(o.set / "dyed", folder / "dyed")
        parts = []
        for cells in ask["sheets"]:
            parts += [(record["drawings"][c["drawing"]], cut_round(clean[c["drawing"]], c["x"], c["y"], (side, side))) for c in cells]
        tiles(parts, max(4, 150 // side)).save(folder / "hands.png")
    return {"status": "warn" if warnings else "ok", "outputDir": o.output_dir.as_posix(), "kind": "hands", "hands": keep["handsPainted"], "changed": changed,
            "worstFit": round(worst, 1), "note": "changed = dots that have a new colour; worstFit = how far the painter went from what lies round a glove: 0 not at all, "
                                                 "above 90 that hand is not taken", "warnings": warnings,
            "next": "look at every hand on its own arm, before (hands.png of the order) and after (hands.png of this set); this set is the finished one"}


# ------------------------------------------------------------------ command line
def _size(text: str) -> tuple[int, int]:
    match = re.fullmatch(r"(\d{3,4})x(\d{3,4})", text)
    if not match:
        raise argparse.ArgumentTypeError("a size is WIDTHxHEIGHT, as 1536x1024")
    return int(match[1]), int(match[2])


def _cli(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="painted_motion.py", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    sub = commands.add_parser("ask", help="the order for one sheet of the plan")
    sub.add_argument("--sheet", required=True, help="its name in \"sheets\"")
    sub.add_argument("--again", action="store_true", help="a \"fit\" sheet once more, over its drawings as they were read: when the painter left the squares")
    sub.add_argument("--take", type=int, help="a number written under the order, when the same sheet is asked again")
    sub.add_argument("--size", type=_size, default=SHEET, help="points of the painting (default 1536x1024)")
    sub.set_defaults(run=cmd_ask)
    sub = commands.add_parser("read", help="a painting as drawings, or painted hands into their set")
    sub.add_argument("--ask", type=Path, required=True, help="the folder ask or hands wrote")
    sub.add_argument("--painting", type=Path, nargs="+", action="extend", required=True, help="the picture; for hands one for every sheet, in their order")
    sub.add_argument("--set", type=Path, help="hands only: the set they belong to")
    sub.set_defaults(run=cmd_read)
    sub = commands.add_parser("check", help="pictures and measures of the drawings of a move")
    sub.add_argument("--move", required=True)
    sub.add_argument("--order", help="these drawings instead of the move's own order")
    sub.set_defaults(run=cmd_check)
    sub = commands.add_parser("join", help="the drawings of a move in their order -> a set")
    sub.add_argument("--move", required=True)
    sub.set_defaults(run=cmd_join)
    sub = commands.add_parser("hands", help="the order for the hands of a set")
    sub.add_argument("--set", type=Path, required=True)
    sub.add_argument("--size", type=_size, default=SHEET, help="points of the painting (default 1536x1024)")
    sub.set_defaults(run=cmd_hands)
    for sub in commands.choices.values():
        sub.add_argument("--plan", type=Path, required=True)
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

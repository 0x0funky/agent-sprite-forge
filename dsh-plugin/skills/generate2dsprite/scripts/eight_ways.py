#!/usr/bin/env python3
"""A small figure that walks in eight directions and stays the same figure: a jointed body of plain solids gives the poses,
an image model paints them, and every painted dot knows which limb it lies on.

From above a figure is seen from eight sides, eight drawings a side. Painted one by one, sizes, sides and faces drift. Here
the agent builds the body once, small and simple, from the shapes of solid_forms.py, and says where its joints are. The
walk comes from the feet: a foot that stands goes back by the same whole number of dots in every drawing, and knee, hip,
body and arms follow. The painter gets these drawings as a plan and makes the figure of them. The head is painted once a
side and used in all drawings of that side. Use it for figures of about 30 to 80 dots seen from above or from many sides;
for large figures from the side let the painter design the poses (painted_motion.py).

  show   the bare body from eight sides, standing and walking: look here before anything is painted
  ask    one sheet -> plan.png and prompt.txt for the painter: "stand" (all sides, the design) or a move from one or two sides
  read   the painting -> drawings in true pixels in the figure's own colours, with normals
  join   all sheets that were read -> frames, normals and clips of every direction, a page to walk about in

Body (JSON; numbers are dots: x to the right, y away from us, z up; the figure looks at us, its left hand is at our right):
  {"name": "smith", "size": [60, 44, 50], "look": "a small apprentice smith with a red headscarf and a leather apron",
   "joints": {
     "body": {"at": [30, 22, 14]},
     "head": {"at": [30, 22, 26]},
     "arm":  {"at": [38, 22, 24], "pair": true, "swings": 30},
     "hand": {"at": [40, 22, 19], "on": "arm", "pair": true, "swings": 14},
     "knot": {"at": [30, 31, 36], "on": "head", "hangs": 8},
     "leg":  {"hip": [34, 22, 13], "knee": [34, 22, 8], "ankle": [34, 22, 3], "pair": true}},
   "parts": [
     {"name": "scarf", "color": "#c23a34", "ball": [30, 22, 36], "radius": [10, 10, 9], "of": "head"},
     {"name": "sleeve", "color": "#d8d0bc", "rod": [[38, 22, 24], [40, 22, 18]], "radius": 3, "of": "arm"},
     {"name": "boot", "color": "#5a3c2c", "box": [31, 16, 0, 37, 25, 4], "of": "leg foot"}],
   "mirror": true,
   "moves": {"walk": {"step": 3, "beat": 5}}}

Joints: "at" is where the thing turns, "on" the joint it hangs on (default "body"). "pair" gives it to both sides: write
one side, the other is mirrored; the two are called "left arm" and "right arm" as the figure itself would say. A leg has
"hip", "ankle" and for longer legs "knee"; its parts are "of" "leg thigh", "leg shin", "leg foot" (without a knee "leg
thigh" and "leg foot"). A figure on four feet has two such pairs with their own names and "phase" (0 to 1 of the cycle).
"swings" is by how many degrees a joint swings with the walk, against the leg of its side; on a joint that swings itself it
only bends forward, like an elbow. "hangs" is by how many degrees something loose follows (a plait, a coat, a tail).
Parts are the shapes of solid_forms.py with "of", the joint they belong to; "of": "right hand" gives a part to one side only.
A dot belongs to a shape when its middle lies in it: a part one dot wide goes from one whole number to the next. A "mark" (an
eye, a stripe) colours the dots of its joint that lie in its shape, as deep as the shape is.
"mirror": true paints five sides and mirrors three; false paints all eight, for a figure with a sword in one hand.
The sides are named by the compass, s looks at us, e to our right; pictures show them in the order s se e ne n nw w sw.

Moves: "stand" is always there; {"breath": false} keeps it still. "walk" has "step" (whole dots a foot goes back in a
drawing), "drawings" (default 8), "beat" (ticks of 1/60 s a drawing), "lift", "bounce" (dots), "lean" (degrees). Any other
move is a list of "poses", each {"joint": [pitch, roll, yaw], ..., "feet": {"left leg": [forward, up, pitch]}, "hip": dots,
"slide": [x, forward]} with "ticks", "loop" and "events"; pitch leans forward and lets a hanging limb go back.

Every verb writes a new --output-dir and prints one ASCII JSON line; errors print "error: ..." and exit 1.
"""
from __future__ import annotations

import argparse
import html
import json
import math
import sys
from pathlib import Path
from typing import Any, NamedTuple, Sequence

import numpy as np
from PIL import Image

_HERE = str(Path(__file__).resolve().parent)
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)
import forge_core  # noqa: E402  (this skill's vendored copies)
import forge_pixelgrid as pg  # noqa: E402
import key_poses as kp  # noqa: E402
import painted_motion as pm  # noqa: E402
import pixel_edit  # noqa: E402
import solid_forms as sf  # noqa: E402

ASK_SCHEMA = "generate2dsprite.eight_ways_ask.v1"
READ_SCHEMA = "generate2dsprite.eight_ways_drawings.v1"
SET_SCHEMA = "generate2dsprite.eight_ways.v1"
CLIPS_SCHEMA = "generate2dsprite.animation_clips.v2"
TOOL = {"name": "eight_ways", "version": forge_core.FORGE_PACKAGE_VERSION}
SIDES = ("s", "se", "e", "ne", "n", "nw", "w", "sw")                  # where the figure looks to; s = toward us, e = to our right
MIRRORED = {"sw": "se", "w": "e", "nw": "ne"}
SEEN = {"s": "from the front, it looks at us", "se": "half from the front, it looks to the lower right", "e": "from the side, it looks to the right",
        "ne": "half from behind, it looks to the upper right", "n": "from behind, it looks away from us", "nw": "half from behind, it looks to the upper left",
        "w": "from the side, it looks to the left", "sw": "half from the front, it looks to the lower left"}
WALKS = {"s": "toward us", "se": "to the lower right", "e": "to the right", "ne": "to the upper right", "n": "away from us", "nw": "to the upper left",
         "w": "to the left", "sw": "to the lower left"}
CELLS = (10, 9, 8, 7, 6, 5, 4)
# One leg over a walk, in shares: place (1 = as far in front as it goes), lift (of the leg's length), pitch of the foot in degrees (toes up is below 0)
STANCE = ((1., -14.), (.5, 0.), (0., 0.), (-.5, 8.), (-1., 30.))
SWING = ((-.85, .16, 48.), (-.05, .24, 30.), (.75, .15, -8.))
NOT_PROVEN = ["That the figure looks good and is the same one from every side: look at every drawing enlarged, at hands, faces and both legs above all.",
              "That it walks well on the game's own ground: walk about in the page (index.html) and look at the feet."]


# ------------------------------------------------------------------ the body
class Joint(NamedTuple):
    name: str
    on: str | None
    at: np.ndarray                   # x, y, z in the body's own dots
    side: int                        # -1 right, 1 left, 0 middle
    swings: float
    hangs: float
    kind: str                        # "" or thigh, shin, foot
    leg: str                         # name of the leg this belongs to


class Leg(NamedTuple):
    name: str
    side: int
    hip: np.ndarray
    knee: np.ndarray | None
    ankle: np.ndarray
    on: str
    phase: float


class Limb(NamedTuple):
    """The solid of one joint: numbers of the body's parts in a volume, its place and the normals of its surface."""
    joint: str
    v: np.ndarray
    pivot: np.ndarray
    normal: np.ndarray


def three(value: Any, what: str) -> np.ndarray:
    if not isinstance(value, list) or len(value) != 3 or not all(isinstance(v, (int, float)) for v in value):
        raise ValueError(f"{what} is [x, y, z]")
    return np.array(value, float)


class Body:
    def __init__(self, path: Path):
        plan = forge_core.read_json(path, strict=True)
        if not isinstance(plan, dict) or not isinstance(plan.get("joints"), dict) or not isinstance(plan.get("parts"), list):
            raise ValueError(f"{path.name}: a body has \"size\", \"joints\" and \"parts\"")
        self.path, self.plan = path, plan
        self.name = str(plan.get("name") or path.stem)
        size = plan.get("size")
        if not isinstance(size, list) or len(size) != 3 or not all(isinstance(v, int) and 2 <= v <= sf.LARGEST for v in size):
            raise ValueError(f"{path.name}: \"size\" is [x, y, z] in dots, 2 to {sf.LARGEST} each")
        self.size = np.array(size)
        self.middle = np.array([size[0] / 2, size[1] / 2, 0.])
        self.mirror = plan.get("mirror", True) is not False
        self.joints: dict[str, Joint] = {}
        self.legs: list[Leg] = []
        for name, entry in plan["joints"].items():
            self._joint(str(name), entry)
        if "body" not in self.joints:
            raise ValueError(f"{path.name}: one joint is called \"body\"")
        for joint in self.joints.values():
            if joint.on is not None and joint.on not in self.joints:
                raise ValueError(f"{path.name}: {joint.name} hangs on {joint.on!r}, which is no joint")
        self.order = self._order()
        self.names, self.colours = [""], [(0, 0, 0)]
        self.limbs = self._limbs(plan["parts"])
        self.moves = plan.get("moves") or {}

    def sides_of(self, name: str, entry: dict, at: np.ndarray) -> list[int]:
        if not entry.get("pair"):
            return [0]
        if abs(at[0] - self.middle[0]) < .01:
            raise ValueError(f"{self.path.name}: {name} is a pair, but stands in the middle")
        return [1, -1] if at[0] > self.middle[0] else [-1, 1]

    def over(self, at: np.ndarray) -> np.ndarray:
        """The mirrored place."""
        return np.array([self.size[0] - at[0], at[1], at[2]])

    def called(self, name: str, side: int) -> str:
        return f"{'left' if side > 0 else 'right'} {name}" if side else name

    def _joint(self, name: str, entry: dict) -> None:
        if not isinstance(entry, dict):
            raise ValueError(f"{self.path.name}: joint {name} is an object")
        is_leg = "hip" in entry
        at = three(entry.get("hip" if is_leg else "at"), f"{self.path.name}: joint {name}, \"{'hip' if is_leg else 'at'}\"")
        places = {k: three(entry[k], f"{self.path.name}: joint {name}, \"{k}\"") for k in ("knee", "ankle") if k in entry}
        if is_leg and "ankle" not in places:
            raise ValueError(f"{self.path.name}: leg {name} needs \"ankle\"")
        sides = self.sides_of(name, entry, at)
        for index, side in enumerate(sides):
            turn = self.over if index else (lambda value: value)
            on = str(entry.get("on", "body"))
            pairs = self.plan["joints"].get(on, {})
            on = self.called(on, side) if isinstance(pairs, dict) and pairs.get("pair") else on
            if is_leg:
                leg = self.called(name, side)
                chain = ["thigh", "shin", "foot"] if "knee" in places else ["thigh", "foot"]
                spots = {"thigh": at, "shin": places.get("knee"), "foot": places["ankle"]}
                parent = on
                for kind in chain:
                    full = f"{leg} {kind}"
                    self.joints[full] = Joint(full, parent, turn(spots[kind]), side, 0., 0., kind, leg)
                    parent = full
                phase = float(entry.get("phase", 0)) + (.5 if side > 0 else 0)
                self.legs.append(Leg(leg, side, turn(at), turn(places["knee"]) if "knee" in places else None, turn(places["ankle"]), on, phase % 1))
            else:
                full = self.called(name, side)
                self.joints[full] = Joint(full, None if name == "body" else on, turn(at), side, float(entry.get("swings", 0)), float(entry.get("hangs", 0)), "", "")

    def _order(self) -> list[str]:
        done: list[str] = []
        while len(done) < len(self.joints):
            ready = [j.name for j in self.joints.values() if j.name not in done and (j.on is None or j.on in done)]
            if not ready:
                raise ValueError(f"{self.path.name}: joints hang on each other in a ring")
            done += ready
        return done

    def _limbs(self, parts: list) -> list[Limb]:
        volumes: dict[str, np.ndarray] = {}
        self.lost: list[str] = []                                                         # parts nobody will see
        z, y, x = np.mgrid[:self.size[2], :self.size[1], :self.size[0]] + .5
        shaper = sf.Form.__new__(sf.Form)
        shaper.path, shaper.v = self.path, np.zeros(tuple(self.size[::-1]), np.uint8)
        for number, part in enumerate(parts, 1):
            if not isinstance(part, dict):
                raise ValueError(f"{self.path.name}, part {number}: an object")
            shapes = [s for s in sf.SHAPES if s in part]
            if len(shapes) != 1:
                raise ValueError(f"{self.path.name}, part {number}: one of {', '.join(sf.SHAPES)}, not {sorted(part)}")
            of = str(part.get("of", "body"))
            targets = [of] if of in self.joints else [n for n in (f"left {of}", f"right {of}") if n in self.joints]
            if not targets:
                raise ValueError(f"{self.path.name}, part {number}: \"of\" {of!r} is no joint (there are {', '.join(self.joints)})")
            name = str(part.get("name") or shapes[0])
            try:
                if name not in self.names and not part.get("cut"):
                    self.names.append(name)
                    self.colours.append(pixel_edit.colour_of(part["color"]))
                mask = shaper._shape(shapes[0], part, x, y, z)
            except (KeyError, TypeError, IndexError) as error:
                raise ValueError(f"{self.path.name}, part {number} ({name}): {type(error).__name__} {error}") from None
            if part.get("mirror") == "x":
                mask = mask | mask[:, :, ::-1]
            elif part.get("mirror"):
                raise ValueError(f"{self.path.name}, part {number}: \"mirror\" is x")
            if not mask.any():
                self.lost.append(f"part {number} ({name}) has no dot: it is thinner than one, or lies outside \"size\"")
                continue
            given, touched = 1 if np.nonzero(mask)[2].mean() + .5 > self.middle[0] else -1, False
            for target in targets:
                own = mask[:, :, ::-1] if len(targets) == 2 and self.joints[target].side != given else mask
                volume = volumes.setdefault(target, np.zeros(shaper.v.shape, np.uint8))
                taken = own & (volume > 0) if part.get("cut") else sf.filled(volume, own, part)
                touched |= bool(taken.any())
                volume[taken] = 0 if part.get("cut") else self.names.index(name)
            if not touched:
                self.lost.append(f"part {number} ({name}) lies where nothing of {of} is" if part.get("cut") or part.get("mark") else f"part {number} ({name}) lies wholly inside what was there before")
        gone = [name for number, name in enumerate(self.names) if number and not any((volume == number).any() for volume in volumes.values())]
        if gone:
            self.lost.append(f"nothing of {', '.join(gone)} is left: later parts lie over it")
        limbs = []
        for name in self.order:
            if name in volumes and volumes[name].any():
                where = np.argwhere(volumes[name])
                low, top = where.min(0), where.max(0) + 1
                cut = volumes[name][tuple(slice(a, b) for a, b in zip(low, top))]
                limbs.append(Limb(name, cut, self.joints[name].at - low[::-1], sf.form_normals(cut, 2)))
        if not limbs:
            raise ValueError(f"{self.path.name}: the body has no parts")
        return limbs


# ------------------------------------------------------------------ poses
def turn_of(pitch: float = 0, roll: float = 0, yaw: float = 0) -> np.ndarray:
    """Pitch leans forward (toward us), roll to the figure's left, yaw turns it to its left."""
    a, b, c = np.radians([pitch, roll, yaw])
    about_x = np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])
    about_y = np.array([[math.cos(b), 0, math.sin(b)], [0, 1, 0], [-math.sin(b), 0, math.cos(b)]])
    return sf.turned_about_z(c) @ about_y @ about_x


def along(way: np.ndarray, front: np.ndarray, rest: np.ndarray) -> np.ndarray:
    """The turn that brings a bone from its direction at rest to `way`, its front side as near to `front` as it goes."""
    def frame(z: np.ndarray, y: np.ndarray) -> np.ndarray:
        z = z / (np.linalg.norm(z) + 1e-9)
        y = y - z * (y @ z)
        y = y / (np.linalg.norm(y) + 1e-9)
        return np.stack([np.cross(y, z), y, z], 1)
    return frame(way, front) @ frame(rest, np.array([0., -1, 0])).T


def leg_cycle(share: float, drawings: int) -> tuple[float, float, float]:
    """Place, lift and pitch of a foot at a share of the walk (0 = it touches the ground in front)."""
    share %= 1
    if share <= .5 + 1e-9:                                                                # it stands: straight back, always as fast
        at = share * 2 * (len(STANCE) - 1)
        i = min(int(at), len(STANCE) - 2)
        part = at - i
        return 1 - 4 * share, 0., STANCE[i][1] * (1 - part) + STANCE[i + 1][1] * part
    points = [(STANCE[-1][0], 0., STANCE[-1][1]), *SWING, (STANCE[0][0], 0., STANCE[0][1])]
    at = (share - .5) * 2 * (len(points) - 1)
    i = min(int(at), len(points) - 2)
    part = at - i
    return tuple(a * (1 - part) + b * part for a, b in zip(points[i], points[i + 1]))      # type: ignore[return-value]


def leg_length(leg: Leg) -> float:
    if leg.knee is None:
        return float(np.linalg.norm(leg.hip - leg.ankle))
    return float(np.linalg.norm(leg.hip - leg.knee) + np.linalg.norm(leg.knee - leg.ankle))


def placed(body: Body, pose: dict) -> dict[str, tuple[np.ndarray, np.ndarray]]:
    """Turn and place of every joint in the world (x right, y away, z up; the figure looks along -y, its middle at 0, 0)."""
    turns = pose.get("turns", {})
    sink = float(pose.get("hip", 0))
    slide = pose.get("slide", (0, 0))
    out: dict[str, tuple[np.ndarray, np.ndarray]] = {}
    upright = set(pose.get("upright", ()))
    for name in body.order:
        joint = body.joints[name]
        if joint.kind:
            continue
        own = turn_of(*turns.get(name, (0, 0, 0)))
        if joint.on is None:
            out[name] = own, joint.at - body.middle + np.array([slide[0], -slide[1], sink])
        else:
            turn, place = out[joint.on]
            out[name] = (own if name in upright else turn @ own), place + turn @ (joint.at - body.joints[joint.on].at)
    for leg in body.legs:
        forward, up, pitch, *more = [*pose.get("feet", {}).get(leg.name, (0, 0, 0))]
        outward = more[0] if more else 0.
        turn, place = out[leg.on]
        hip = place + turn @ (leg.hip - body.joints[leg.on].at)
        flat = turn_of(pitch)
        foot = next((limb for limb in body.limbs if limb.joint == f"{leg.name} foot"), None)
        below = float(leg.ankle[2])
        if foot is not None:                                                              # the lowest point of the turned foot touches the ground
            corners = np.array([[x, y, z] for x in (0, foot.v.shape[2]) for y in (0, foot.v.shape[1]) for z in (0, foot.v.shape[0])]) - foot.pivot
            below = -float((corners @ flat.T)[:, 2].min())
        rest = leg.ankle - body.middle
        ankle = np.array([rest[0] + leg.side * outward, rest[1] - forward, below + up])
        if leg.knee is None:
            out[f"{leg.name} thigh"] = along(ankle - hip, np.array([0., -1, 0]), leg.ankle - leg.hip), hip
            out[f"{leg.name} foot"] = flat, ankle
            continue
        upper, lower = np.linalg.norm(leg.knee - leg.hip), np.linalg.norm(leg.ankle - leg.knee)
        far = np.linalg.norm(ankle - hip)
        way = (ankle - hip) / (far + 1e-9)
        far = min(far, upper + lower - .05)
        beside = (upper ** 2 - lower ** 2 + far ** 2) / (2 * far)
        bend = np.array([0., -1, 0]) - way * -way[1]
        bend /= np.linalg.norm(bend) + 1e-9
        knee = hip + way * beside + bend * math.sqrt(max(upper ** 2 - beside ** 2, 0))
        front = np.array([0., -1, 0])
        out[f"{leg.name} thigh"] = along(knee - hip, front, leg.knee - leg.hip), hip
        out[f"{leg.name} shin"] = along(ankle - knee, front, leg.ankle - leg.knee), knee
        out[f"{leg.name} foot"] = flat, ankle
    return out


def walk_facts(body: Body) -> dict:
    move = body.moves.get("walk") or {}
    if not body.legs:
        raise ValueError(f"{body.path.name}: a figure walks on legs; give it joints with \"hip\" and \"ankle\"")
    length = min(leg_length(leg) for leg in body.legs)
    drawings = int(move.get("drawings", 8))
    if drawings not in range(4, 17) or drawings % 2:
        raise ValueError(f"{body.path.name}: \"drawings\" of the walk is an even number from 4 to 16")
    step = int(move.get("step") or max(1, round(2.4 * length / drawings)))
    if step < 1 or step * drawings / 4 > 1.3 * length:
        raise ValueError(f"{body.path.name}: \"step\" {step} is too long for legs of {length:.0f} dots")
    return {"step": step, "drawings": drawings, "beat": int(move.get("beat", 5)), "reach": step * drawings / 4, "length": length,
            "lift": float(move.get("lift", 1)), "bounce": float(move.get("bounce", max(1, round(length / 10)))), "lean": float(move.get("lean", 4))}


def walk_pose(body: Body, index: int) -> dict:
    """The feet first; the hips stand as high as the standing leg lets them, the arms go against the legs, loose things follow."""
    facts = walk_facts(body)
    share = index / facts["drawings"]
    feet, turns, turn = {}, {}, 2 * math.pi * share
    for leg in body.legs:
        place, lift, pitch = leg_cycle(share + leg.phase, facts["drawings"])
        feet[leg.name] = (place * facts["reach"], lift * facts["lift"] * leg_length(leg), pitch)
    # lowest when a foot has just taken the weight, highest when the legs pass each other
    pairs = len({leg.name.split(" ", 1)[-1] for leg in body.legs})
    hip = -facts["bounce"] * (.5 + .5 * math.cos(2 * turn - .8)) / (1 if pairs == 1 else 2)
    twist = 8 * math.cos(turn) if pairs == 1 else 0
    turns["body"] = (facts["lean"], 0, twist)                                              # the right foot is in front at 0: the left shoulder comes with it
    for joint in body.joints.values():
        if joint.kind or joint.name == "body":
            continue
        if joint.swings:
            wave = math.cos(turn) * (joint.side or 1)                                      # the arm goes with the leg of the other side
            nested = body.joints[joint.on].swings if joint.on else 0
            turns[joint.name] = (-joint.swings * (max(0, wave) if nested else wave), 0, 0)
        elif joint.hangs:
            depth, parent = 0, joint.on
            while parent and body.joints[parent].hangs:
                depth, parent = depth + 1, body.joints[parent].on
            late = .8 + .9 * depth
            turns[joint.name] = (joint.hangs * (.9 / (1 + depth) + .6 * math.cos(2 * turn - late)), joint.hangs * .5 * math.sin(turn - late), 0)
    return {"turns": turns, "feet": feet, "hip": round(hip), "upright": ["head"]}


def poses_of(body: Body, move: str) -> list[dict]:
    if move == "stand":
        return [{"turns": {}, "feet": {}, "hip": 0}]
    if move == "walk":
        return [walk_pose(body, index) for index in range(walk_facts(body)["drawings"])]
    entry = body.moves.get(move)
    if not isinstance(entry, dict) or not isinstance(entry.get("poses"), list) or not entry["poses"]:
        raise ValueError(f"{body.path.name}: move {move!r} is not there; \"moves\" names it with \"poses\"")
    known = {n for n in body.joints if not body.joints[n].kind}
    out = []
    for number, pose in enumerate(entry["poses"], 1):
        turns = {k: v for k, v in pose.items() if k not in ("feet", "hip", "slide")}
        if set(turns) - known or set(pose.get("feet", {})) - {leg.name for leg in body.legs}:
            raise ValueError(f"{body.path.name}: pose {number} of {move} turns {', '.join(sorted(set(turns) - known)) or 'feet'} that the body does not have "
                             f"(joints: {', '.join(sorted(known))}; feet: {', '.join(leg.name for leg in body.legs)})")
        out.append({"turns": turns, "feet": pose.get("feet", {}), "hip": pose.get("hip", 0), "slide": pose.get("slide", (0, 0)), "upright": ["head"] if "head" not in turns else []})
    return out


def sides_to_paint(body: Body) -> list[str]:
    return [s for s in SIDES if s not in MIRRORED] if body.mirror else list(SIDES)


# ------------------------------------------------------------------ one drawing of the plan
class Plan(NamedTuple):
    """rgba with its outline; limb = number of the limb + 1 (0 = nothing); normal (right, up, toward us); far = distance;
    part = number of the body's part."""
    rgba: np.ndarray
    limb: np.ndarray
    normal: np.ndarray
    far: np.ndarray
    part: np.ndarray


def canvas_of(body: Body, ground: float) -> tuple[tuple[int, int], tuple[int, int]]:
    """A picture that holds the body in any pose from any side, and where its middle on the ground lies in it."""
    round_ = math.hypot(*(body.size[:2] / 2)) + (max((leg_length(leg) for leg in body.legs), default=0))
    half = math.ceil(max(round_, body.size[2])) + 4
    below = math.ceil(round_ * ground) + 4
    return (2 * half, int(body.size[2]) + 2 * below + 12), (half, int(body.size[2]) + below + 12)


def seen_from(body: Body, pose: dict, side: str, ground: float) -> Plan:
    from scipy import ndimage
    size, foot = canvas_of(body, ground)
    over = 3
    angle = math.radians(45) * SIDES.index(side)
    world = sf.turned_about_z(angle)
    places = placed(body, pose)
    pieces = [sf.Piece(limb.v, *places[limb.joint], limb.pivot) for limb in body.limbs]
    seen = sf.cast(pieces, size, foot, angle, ground, over)
    count = len(seen["piece"])
    part, normal, level = np.zeros(count, int), np.zeros((count, 3), np.float32), np.zeros(count, int)
    lamp = sf.LAMP / np.linalg.norm(sf.LAMP)
    for number, (limb, piece) in enumerate(zip(body.limbs, pieces)):
        hit = np.nonzero(seen["piece"] == number)[0]
        if len(hit):
            z, y, x = seen["cell"][hit].T
            part[hit] = limb.v[z, y, x]
            normal[hit] = limb.normal[z, y, x] @ (world @ piece.turn).T
    light = normal @ lamp
    level = np.where(light > .8, 3, np.where(light > .25, 2, np.where(light > -.35, 1, 0)))
    code = np.where(seen["piece"] >= 0, 1 + level + 4 * (part + 256 * seen["piece"]), 0)

    def by_dot(values: np.ndarray) -> np.ndarray:
        return values.reshape(size[1], over, size[0], over, *values.shape[1:]).swapaxes(1, 2).reshape(size[1], size[0], over * over, *values.shape[1:])
    codes = by_dot(code)
    winner, there = sf.commonest(codes)
    chosen = codes == winner[..., None]
    share = np.maximum(chosen.sum(-1), 1)
    mean = (by_dot(normal) * chosen[..., None]).sum(2) / share[..., None]
    mean /= np.linalg.norm(mean, axis=-1, keepdims=True) + 1e-9
    far = np.where(there, np.where(chosen, by_dot(np.where(np.isfinite(seen["far"]), seen["far"], 1e6)), 0).sum(-1) / share, 1e6)
    number = np.where(there, winner - 1, 0)
    limb = np.where(there, number // 1024 + 1, 0)
    colour = np.array(body.colours, float)[number // 4 % 256] * sf.LEVELS[number % 4]
    part = np.where(there, number // 4 % 256, 0)
    for index, piece in enumerate(body.limbs, 1):                                       # the limb of a pair that is farther away is a tone darker
        joint = body.joints[piece.joint]
        if joint.side:
            other = piece.joint.replace("left " if joint.side > 0 else "right ", "right " if joint.side > 0 else "left ", 1)
            if other in places and (world @ (places[piece.joint][1] - places[other][1]))[1] > 2:
                colour[limb == index] *= .8
    line = np.zeros(there.shape, bool)
    for shift in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        beside, who = np.roll(far, shift, (0, 1)), np.roll(limb, shift, (0, 1))
        line |= there & (who > 0) & (who != limb) & (far - beside > 1.5)
    colour[line] *= .6
    rgba = np.dstack([np.clip(colour, 0, 255), there * 255.]).astype(np.uint8)
    rgba = tidied(rgba)
    rim = sf.outlined(rgba)
    where = ndimage.distance_transform_edt(limb == 0, return_distances=False, return_indices=True)
    on = rim[..., 3] > 0
    limb = np.where(on, limb[tuple(where)], 0)
    normal2 = np.stack([mean[..., 0], mean[..., 2], -mean[..., 1]], -1)[tuple(where)] * on[..., None]
    return Plan(rim, limb, normal2.astype(np.float32), np.where(on, far[tuple(where)], 1e6).astype(np.float32), np.where(on, part[tuple(where)], 0))


def tidied(rgba: np.ndarray) -> np.ndarray:
    """Single dots that stick out of the outline go, single notches in it are filled."""
    there = rgba[..., 3] > 0
    padded = np.pad(there, 1)
    beside = sum(np.roll(padded, shift, (0, 1))[1:-1, 1:-1].astype(int) for shift in ((0, 1), (0, -1), (1, 0), (-1, 0)))
    out = rgba.copy()
    out[there & (beside <= 1)] = 0
    for row, column in zip(*np.nonzero(~there & (beside >= 3))):
        near = [(row, column - 1), (row, column + 1), (row + 1, column), (row - 1, column)]
        out[row, column] = next(rgba[r, c] for r, c in near if 0 <= r < there.shape[0] and 0 <= c < there.shape[1] and there[r, c])
    return out


def _plan_job(job: tuple) -> Plan:
    return seen_from(*job)


def plans_of(body: Body, jobs: Sequence[tuple[dict, str]], ground: float) -> list[Plan]:
    """The plans of (pose, side)s."""
    if len(jobs) < 4:
        return [seen_from(body, pose, side, ground) for pose, side in jobs]
    with forge_core.worker_pool(min(10, len(jobs))) as pool:
        return list(pool.map(_plan_job, [(body, pose, side, ground) for pose, side in jobs]))


def box_round(masks: Sequence[np.ndarray], foot: Sequence[int], margin: int = 1) -> tuple[int, int, int, int]:
    """One frame round all drawings, as wide to the left of the figure's middle as to the right, so that it can be mirrored."""
    boxes = [kp.box_of(mask) for mask in masks if mask.any()]
    half = max(max(foot[0] - b[0], b[2] - foot[0]) for b in boxes) + margin
    return foot[0] - half, min(b[1] for b in boxes) - margin, foot[0] + half, max(max(b[3] for b in boxes), foot[1]) + margin


def cut(plan: Plan, box: Sequence[int]) -> Plan:
    left, top, right, bottom = box
    return Plan(*(layer[top:bottom, left:right] for layer in plan))


# ------------------------------------------------------------------ show, ask
def cmd_show(o: argparse.Namespace) -> dict:
    body = Body(o.body)
    moves = ["stand", *(["walk"] if body.legs else []), *(m for m in body.moves if m not in ("stand", "walk"))]
    warnings, zooms, tall = list(body.lost), {}, []
    _, foot = canvas_of(body, o.ground)
    with forge_core.staged_output(o.output_dir, prefix=".eight-ways-") as folder:
        for move in moves:
            poses = poses_of(body, move)
            jobs = [(pose, side) for side in SIDES for pose in poses]
            plans = plans_of(body, jobs, o.ground)
            box = box_round([p.rgba[..., 3] > 0 for p in plans], foot)
            pictures = [cut(p, box).rgba for p in plans]
            zoom = zooms[move] = max(1, min(6, 1500 // ((box[2] - box[0]) * (len(poses) if len(poses) > 1 else 4))))
            sf.in_rows([sf.paper(p, zoom) for p in pictures], len(poses) if len(poses) > 1 else 4, 2,
                       names=[f"{side} {index}" if len(poses) > 1 else side for side in SIDES for index in range(len(poses))]).save(folder / f"{move}.png")
            if move == "stand":
                boxes = [kp.box_of(p.rgba[..., 3] > 0) for p in plans]
                tall = [b[3] - b[1] for b in boxes]
            if len(poses) > 1:
                around(pictures, len(poses), 3, [100] * len(poses)).save(folder / f"{move}.webp")
        if body.legs:
            facts = walk_facts(body)
            loose = [leg.name for leg in body.legs if max(np.linalg.norm(placed(body, pose)[f"{leg.name} foot"][1] - placed(body, pose)[f"{leg.name} thigh"][1])
                                                         for pose in poses_of(body, "walk")) > leg_length(leg) + 1.2]
            if loose and any(leg.knee is not None for leg in body.legs):
                warnings.append(f"{', '.join(loose)}: too short for a step of {facts['step']} dots; the foot leaves the leg. Take a smaller \"step\" or more \"bounce\"")
        for limb in body.limbs:
            if loose := sf.loose_parts(limb.v, body.names):
                warnings.append(f"{limb.joint}: these hang in the air beside its largest part: {'; '.join(text.split(' round x')[0] for text in loose[:4])}")
    return {"status": "warn" if warnings else "ok", "outputDir": o.output_dir.as_posix(), "name": body.name, "joints": list(body.joints), "parts": body.names[1:],
            "moves": moves, "height": [min(tall), max(tall)], "zoom": zooms, "walk": walk_facts(body) if body.legs else None, "paint": sides_to_paint(body),
            "note": "height = rows of the standing drawing with its outline, from the lowest side to the highest: depth seen from above adds to it", "warnings": warnings}


class Film(NamedTuple):
    frames: list
    times: list

    def save(self, path: Path) -> None:
        self.frames[0].save(path, save_all=True, append_images=self.frames[1:], duration=self.times, loop=0, lossless=True)


def around(pictures: Sequence[np.ndarray], count: int, zoom: int, times: Sequence[int]) -> Film:
    """Eight sides at once, each at its place of the compass. pictures: side by side, `count` drawings each."""
    high, wide = pictures[0].shape[:2]
    spots = {"nw": (0, 0), "n": (1, 0), "ne": (2, 0), "w": (0, 1), "e": (2, 1), "sw": (0, 2), "s": (1, 2), "se": (2, 2)}
    frames = []
    for index in range(count):
        page = np.zeros((3 * high, 3 * wide, 4), np.uint8)
        for number, side in enumerate(SIDES):
            x, y = spots[side]
            page[y * high:(y + 1) * high, x * wide:(x + 1) * wide] = pictures[number * count + index]
        frames.append(sf.paper(page, zoom))
    return Film(frames, [int(t) for t in times])


def layout(count: int, wide: int, high: int, size: Sequence[int]) -> tuple[int, int, int]:
    """Points a dot, columns and rows of a sheet: as large as the drawings go."""
    best = None
    for columns in range(1, count + 1):
        rows = -(-count // columns)
        for cell in CELLS:
            if columns * wide * cell <= size[0] and rows * high * cell <= size[1]:
                if best is None or (cell, -abs(columns / rows - size[0] / size[1])) > (best[0], -abs(best[1] / best[2] - size[0] / size[1])):
                    best = cell, columns, rows
                break
    if best is None:
        raise ValueError("these drawings do not fit on one sheet: ask for fewer sides at once, or build a smaller figure")
    return best


def page_of(pictures: Sequence[np.ndarray], columns: int, cell: int, size: Sequence[int], key: str) -> tuple[Image.Image, list[list[int]]]:
    """Drawings in even fields on the ground colour; returns the sheet and the first column and row of every drawing, in dots."""
    high, wide = pictures[0].shape[:2]
    rows = -(-len(pictures) // columns)
    across, down = size[0] // cell, size[1] // cell
    page = np.empty((down, across, 3), np.uint8)
    page[...] = kp.KEYS[key]
    places = []
    for index, picture in enumerate(pictures):
        x = index % columns * (across // columns) + (across // columns - wide) // 2
        y = index // columns * (down // rows) + (down // rows - high) // 2
        there = picture[..., 3] > 0
        page[y:y + high, x:x + wide][there] = picture[there][:, :3]
        places.append([x, y])
    sheet = Image.new("RGB", tuple(size), kp.KEYS[key])
    sheet.paste(Image.fromarray(page).resize((across * cell, down * cell), Image.Resampling.NEAREST))
    return sheet, places


def numbered_sides(sides: Sequence[str], each: int, move: str) -> str:
    lines = []
    for index, side in enumerate(sides):
        first = index * each + 1
        if each == 1:
            lines.append(f"- drawing {first}: seen {SEEN[side]}")
        else:
            walks = f"it walks {WALKS[side]}" if move == "walk" else "the same side in all of them"
            lines.append(f"- drawings {first} to {first + each - 1}: seen {SEEN[side]}; {walks}")
    return "\n".join(lines)


def cmd_ask(o: argparse.Namespace) -> dict:
    body = Body(o.body)
    look = str(body.plan.get("look") or "").strip().rstrip(".")
    if not look:
        raise ValueError(f"{body.path.name}: needs \"look\": who the figure is, what it wears and what each thing is made of")
    poses = poses_of(body, o.move)
    allowed = sides_to_paint(body)
    sides = o.side or (allowed if o.move == "stand" else allowed[:1])
    if o.look and o.move != "stand":
        raise ValueError("--look is for the standing figure; a move takes its look from --stand")
    if set(sides) - set(allowed):
        raise ValueError(f"the sides {', '.join(s for s in sides if s not in allowed)} are mirrored; paint {', '.join(allowed)}")
    stand = None
    if o.move != "stand":
        if not o.stand:
            raise ValueError("a move is painted after the figure stands: give --stand, the folder of the \"stand\" sheet that was read")
        stand = load_drawings(o.stand)
        missing = [s for s in sides if ("stand", s) not in stand.items]
        if missing:
            raise ValueError(f"{o.stand} has no standing drawing from {', '.join(missing)}")
    _, foot = canvas_of(body, o.ground)
    plans = plans_of(body, [(pose, side) for side in sides for pose in poses], o.ground)
    box = box_round([p.rgba[..., 3] > 0 for p in plans], foot, 2)
    plans = [cut(p, box) for p in plans]
    high, wide = plans[0].rgba.shape[:2]
    cell, columns, rows = layout(len(plans), wide, high, o.size)
    key = o.key or (stand.record["key"] if stand else kp.far_key(np.array(body.colours[1:])))
    sheet, places = page_of([p.rgba for p in plans], columns, cell, o.size, key)
    references = ["plan.png"]
    each = len(poses)
    parts = ", ".join(f"{name} ({pixel_edit.hex_of(colour)})" for name, colour in zip(body.names[1:], body.colours[1:]))
    style = f"\n\nThe style: {o.style.strip().rstrip('.')}." if o.style else ""
    if o.wrong:
        style += "\n\nAn earlier painting of this sheet had these faults. Paint it right this time:\n" + "\n".join(f"- {text.strip().rstrip('.')}." for text in o.wrong)
    tall = kp.box_of(plans[0].rgba[..., 3] > 0)
    tall = tall[3] - tall[1]
    across, down = o.size[0] // cell, o.size[1] // cell
    technique = f"""Crisp pixel art: three to five clear tones to a material, clear clusters, the light from the upper left, a dark outline one square wide round the figure and thin dark lines between its large parts. No blur, no soft gradients, no grain, no dithering, no single stray pixels. The finished picture is {o.size[0]} x {o.size[1]} points large, and every square pixel in it is exactly {cell} x {cell} points: {across} squares across, {down} down, on the same squares as in the plan. The figure is only about {tall} squares high: large simple shapes, no detail smaller than a square. The ground stays flat pure {key} {kp.KEYS[key]}, also between the legs and under the arms. No {key} on the figure, no shadow on the ground, no text, no numbers, no frames, no lines between the drawings."""
    if stand is None:
        extra = f"\n\nThe SECOND attached picture shows the finished figure. Take from it the face, the clothes, the colours, the materials and the hand of the artist; sizes, places and sides come from the plan." if o.look else ""
        text = f"""The FIRST attached picture is a plan sheet for pixel art of a game: one small figure, the same one in all {len(plans)} drawings, seen from {len(sides)} sides and a little from above, on flat {key}. It is put together from plain solids: every size, every place, every limb and what lies in front of what is right, but the surfaces are still empty.

The figure: {look}.

The drawings, from left to right and from the upper row to the lower one:
{numbered_sides(sides, 1, o.move)}

The colours of the plan: {parts}. The limb that is farther away from us is a tone darker there.

Paint the finished sheet over this plan. Every drawing stays exactly at its place, in its size, turned as it is, and follows its outline; the plan's blocky edges may be rounded by a square. It is ONE figure that turns on the spot: the same clothes, the same number of buttons, straps and folds, every thing on the same side of its body from every side, and nothing of the face where only the back of the head is seen. A face is small: clear eyes with their light, no more lines than it needs. Behind a glass, a mask or a veil only that of it shows which the words above name. The hands are small closed shapes, no fingers spread.{style}{extra}

{technique}
"""
        if o.look:
            references.append("look.png")
    else:
        shown = []
        for side in sides:
            drawing = stand.items[("stand", side)][0]
            page = np.zeros((high, wide, 4), np.uint8)
            put(page, drawing.rgba, (foot[0] - box[0] - drawing.foot[0], foot[1] - box[1] - drawing.foot[1]))
            shown.append(page)
        look_sheet, _ = page_of(shown, len(shown), cell, o.size, key)
        references.append("figure.png")
        what = f"in {each} steps of one walk, from the moment its foot touches the ground until the same foot touches it again" if o.move == "walk" else f"in {each} drawings of one movement: {str(body.moves[o.move].get('what') or o.move)}"
        text = f"""The FIRST attached picture is a pose sheet for pixel art of a game: one small figure, the same one in all {len(plans)} drawings, {what}, on flat {key}. It is put together from plain solids: every size, every place, every limb and what lies in front of what is right, but the surfaces are still empty. The SECOND attached picture shows the finished figure standing, seen from the same {'side' if len(sides) == 1 else 'sides'} and in the same size.

The drawings, from left to right and from the upper row to the lower one:
{numbered_sides(sides, each, o.move)}

Paint the FIRST picture as the finished sheet: the figure of the SECOND picture in the poses of the first. Every drawing stays exactly at its place, in its size and in its pose, and follows its outline: both legs, both feet, both arms and hands lie where the plan has them, the limb that is a tone darker in the plan is the one farther away from us and stays a tone darker. Do not make two drawings alike and do not exchange the legs. The head is the head of the SECOND picture in every drawing: the same face, the same size, only moved. Clothes, colours, straps and everything the figure carries are those of the SECOND picture, on the same side of the body. The hands are small closed shapes, no fingers spread.{style}

{technique}
"""

    def step(folder: str, figure: str, media: str = "generate2dmedia/scripts/route_media.py", own: str = "eight_ways.py") -> str:
        return (f"{media} image --prompt-file {kp.place(folder + '/prompt.txt')} " + " ".join(f"--reference {kp.place(f'{folder}/{r}')}" for r in references)
                + f" --size {o.size[0]}x{o.size[1]} --out-dir NEW, then {own} read --ask {kp.place(folder)} --painting NEW/generated.png"
                + (f" --stand {kp.place(figure)}" if stand else "") + " --output-dir <a new folder>")
    with forge_core.staged_output(o.output_dir, prefix=".eight-ways-") as folder:
        sheet.save(folder / "plan.png")
        if stand is not None:
            look_sheet.save(folder / "figure.png")
        elif o.look:
            with Image.open(o.look) as opened:
                opened.convert("RGB").save(folder / "look.png")
        (folder / "prompt.txt").write_text(text, encoding="utf-8", newline="\n")
        np.savez_compressed(folder / "plans.npz", rgba=np.stack([p.rgba for p in plans]), limb=np.stack([p.limb for p in plans]).astype(np.uint8),
                            normal=np.round(np.stack([p.normal for p in plans]) * 127).astype(np.int8), far=np.stack([p.far for p in plans]).astype(np.float32),
                            part=np.stack([p.part for p in plans]).astype(np.uint8))
        forge_core.write_json(folder / "ask.json", {
            "schema": ASK_SCHEMA, "tool": TOOL, "name": body.name, "move": o.move, "sides": sides, "each": each, "key": key, "size": list(o.size), "cell": cell,
            "ground": o.ground, "frame": [wide, high], "foot": [foot[0] - box[0], foot[1] - box[1]], "places": places, "references": references,
            "limbs": [limb.joint for limb in body.limbs], "parts": body.names, "head": head_limbs(body), "still": [] if o.move == "stand" else [i for i, p in enumerate(poses) if "head" in p["upright"]],
            "body": forge_core.file_ref(body.path, o.output_dir.parent), "facts": facts_of(body, o.move, o.ground),
            "next": step("<this folder>", "<the folder of the standing figure>"), "qa": {"status": "warn" if body.lost else "pass", "warnings": body.lost}})
    return {"status": "warn" if body.lost else "ok", "outputDir": o.output_dir.as_posix(), "move": o.move, "sides": sides, "drawings": len(plans), "cell": cell, "key": key,
            "references": references, "warnings": body.lost, "next": step(o.output_dir.as_posix(), o.stand.as_posix() if o.stand else "", kp.call("route_media.py"), kp.call("eight_ways.py"))}


def head_limbs(body: Body) -> list[str]:
    """The head and what is fixed to it; what hangs from it is drawn in every drawing."""
    if "head" not in body.joints:
        return []
    fixed = ["head"]
    for name in body.order:
        if body.joints[name].on in fixed and not body.joints[name].hangs and not body.joints[name].swings:
            fixed.append(name)
    return [limb.joint for limb in body.limbs if limb.joint in fixed]


def facts_of(body: Body, move: str, ground: float) -> dict:
    """How long the drawings stay and how far the figure goes: dots of the picture a drawing, for every side."""
    if move == "stand":
        return {"loop": True, "breath": (body.moves.get("stand") or {}).get("breath", True) is not False}
    if move == "walk":
        facts = walk_facts(body)
        way = {side: [round(facts["step"] * math.sin(math.radians(45) * i), 3), round(facts["step"] * math.cos(math.radians(45) * i) * ground, 3)] for i, side in enumerate(SIDES)}
        return {"loop": True, "ticks": [facts["beat"]] * facts["drawings"], "step": facts["step"], "advance": way}
    entry = body.moves[move]
    ticks = entry.get("ticks") or [6] * len(entry["poses"])
    if len(ticks) != len(entry["poses"]) or not all(isinstance(t, int) and t > 0 for t in ticks):
        raise ValueError(f"{body.path.name}: move {move} needs one whole number of ticks a pose")
    return {"loop": bool(entry.get("loop", False)), "ticks": ticks, "events": entry.get("events") or {}}


# ------------------------------------------------------------------ read
class Drawn(NamedTuple):
    """A finished drawing: its dots, the limb and the normal of every dot, and where the figure's middle on the ground lies."""
    rgba: np.ndarray
    limb: np.ndarray
    normal: np.ndarray
    foot: tuple[int, int]


class Drawings(NamedTuple):
    record: dict
    items: dict[tuple[str, str], list[Drawn]]


def put(page: np.ndarray, rgba: np.ndarray, at: Sequence[int], where: np.ndarray | None = None) -> None:
    """A picture onto a larger one, its corner at (column, row); what lies outside is cut off."""
    left, top = int(at[0]), int(at[1])
    rows, columns = rgba.shape[:2]
    y0, y1, x0, x1 = max(top, 0), min(top + rows, page.shape[0]), max(left, 0), min(left + columns, page.shape[1])
    if y0 >= y1 or x0 >= x1:
        return
    part = rgba[y0 - top:y1 - top, x0 - left:x1 - left]
    mask = part[..., 3] > 0 if where is None else where[y0 - top:y1 - top, x0 - left:x1 - left]
    page[y0:y1, x0:x1][mask] = part[mask]


def load_drawings(folder: Path) -> Drawings:
    try:
        record = forge_core.read_json(folder / "drawings.json", strict=True)
        if record.get("schema") != READ_SCHEMA:
            raise ValueError("another schema")
        with np.load(folder / "drawings.npz", allow_pickle=False) as data:
            rgba, limb, normal = data["rgba"], data["limb"], data["normal"].astype(np.float32) / 127
    except (OSError, KeyError, ValueError) as error:
        raise ValueError(f"{folder} is no folder of eight_ways.py read ({error})") from None
    foot = tuple(record["foot"])
    items = {}
    for index, side in enumerate(record["sides"]):
        part = slice(index * record["each"], (index + 1) * record["each"])
        items[(record["move"], side)] = [Drawn(a, b, c, foot) for a, b, c in zip(rgba[part], limb[part], normal[part])]
    return Drawings(record, items)


def in_palette(drawings: list[np.ndarray], palette: np.ndarray, parts: list[np.ndarray] | None = None, foreign: np.ndarray | None = None) -> list[np.ndarray]:
    """Every dot in the nearest of the figure's own colours, a little calmer than each dot alone. With parts (the part of the body
    each dot lies on) a colour that this part does not have in the standing figure costs more (foreign[part, colour])."""
    lab = pg.to_oklab(palette)
    out = []
    for index, rgba in enumerate(drawings):
        there = rgba[..., 3] > 0
        distance = ((pg.to_oklab(rgba[there][:, :3])[:, None] - lab[None]) ** 2).sum(-1)
        if parts is not None:
            distance = distance + foreign[parts[index][there]]
        new = np.zeros_like(rgba)
        new[there, :3], new[there, 3] = palette[pm.settled(distance, there)], 255
        out.append(new)
    return out


def foreign_colours(stand: list[np.ndarray], stand_parts: list[np.ndarray], palette: np.ndarray, count: int) -> np.ndarray:
    """For every part and every colour of the figure: how far it is from the colours that part has while the figure stands (squared)."""
    lab = pg.to_oklab(palette)
    used = np.zeros((count, len(palette)))
    for rgba, parts in zip(stand, stand_parts):
        there = rgba[..., 3] > 0
        np.add.at(used, (parts[there], np.abs(rgba[there][:, None, :3].astype(int) - palette[None]).sum(-1).argmin(1)), 1)
    out = np.zeros(used.shape)
    for part in range(count):
        own = used[part] >= max(2, .08 * used[part].sum())
        if own.any():
            out[part] = np.minimum(2 * ((lab[:, None] - lab[own][None]) ** 2).sum(-1).min(1), .012)       # it decides between colours that are near to each other only
    return out


def with_one_trunk(drawings: list[Drawn], plans: list[Plan], trunk: int) -> tuple[list[Drawn], int]:
    """The trunk of all drawings of one side from one of them: buckles, pockets, straps and what is carried on the back would
    flicker when every drawing has its own. Near arms, legs and head all stays as painted. A drawing whose trunk is turned
    another way in the plan keeps its own. Returns the drawings and how many of them share the trunk."""
    from scipy import ndimage
    if len(drawings) < 3:
        return drawings, 0
    zones = []
    for drawn, plan in zip(drawings, plans):
        there = drawn.rgba[..., 3] > 0
        others = (there & (drawn.limb != trunk)) | (plan.limb > 0) & (plan.limb != trunk)
        own = ndimage.binary_dilation(there & (drawn.limb == trunk) | (plan.limb == trunk), iterations=2)
        away = ndimage.distance_transform_edt(~others) if others.any() else np.full(there.shape, 99.)
        dark = there & (pg.to_oklab(drawn.rgba[..., :3].reshape(-1, 3)).reshape(*there.shape, 3)[..., 0] < .3)
        zones.append(own & ((away > 2.3) | (away > 1.5) & there & ~dark))                        # the line of an arm lies on the trunk's side of it

    def shift(a: int, b: int) -> tuple[float, int, int]:
        """How drawing b has to move so that its trunk lies on that of a, and how well the two plans agree there."""
        best = (-1e9, 0, 0, 0.)
        for dx in range(-3, 4):
            for dy in range(-4, 5):
                both = zones[a] & slid(zones[b], dx, dy) & ((plans[a].limb == trunk) | slid(plans[b].limb == trunk, dx, dy))
                alike = both & (plans[a].part == slid(plans[b].part, dx, dy))
                count = int(both.sum())
                if count >= 12:
                    best = max(best, (2 * alike.sum() - count - .1 * (abs(dx) + abs(dy)), dx, dy, alike.sum() / count))
        return best[3], best[1], best[2]
    count = len(drawings)
    fits = [[(1., 0, 0) if a == b else shift(a, b) for b in range(count)] for a in range(count)]
    first = max(range(count), key=lambda a: sum(f[0] for f in fits[a]) * math.sqrt(zones[a].sum()))
    layers = [np.zeros_like(layer) for layer in drawings[first][:3]]
    known = np.zeros(zones[first].shape, bool)
    for b in sorted(range(count), key=lambda b: (b != first, -fits[first][b][0])):
        agree, dx, dy = fits[first][b]
        if agree < .72:
            continue
        fresh = slid(zones[b], dx, dy) & ~known
        for layer, source in zip(layers, drawings[b][:3]):
            layer[fresh] = slid(source, dx, dy)[fresh]
        known |= fresh
    out, shared = [], 0
    for b, drawn in enumerate(drawings):
        agree, dx, dy = fits[first][b]
        if agree < .72:
            out.append(drawn)
            continue
        take = zones[b] & slid(known, -dx, -dy)
        new = [layer.copy() for layer in drawn[:3]]
        for layer, source in zip(new, layers):
            layer[take] = slid(source, -dx, -dy)[take]
        out.append(Drawn(*new, drawn.foot))
        shared += 1
    return out, shared


def limbs_painted(rgba: np.ndarray, plan: Plan) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Limb, normal and part for every painted dot; a dot beside the plan belongs to the nearest one."""
    from scipy import ndimage
    near = tuple(ndimage.distance_transform_edt(plan.limb == 0, return_distances=False, return_indices=True))
    there = rgba[..., 3] > 0
    return np.where(there, plan.limb[near], 0), plan.normal[near] * there[..., None], np.where(there, plan.part[near], 0)


def slid(mask: np.ndarray, dx: int, dy: int) -> np.ndarray:
    out = np.zeros_like(mask)
    rows, columns = mask.shape[:2]
    out[max(dy, 0):rows + min(dy, 0), max(dx, 0):columns + min(dx, 0)] = mask[max(-dy, 0):rows + min(-dy, 0), max(-dx, 0):columns + min(-dx, 0)]
    return out


def with_head(new: Drawn, plan: Plan, stand: Drawn, stand_plan_head: np.ndarray, head: Sequence[int]) -> tuple[Drawn, float]:
    """The head of the standing drawing at the place where this drawing's plan has its head. What the plan holds in front of
    the head stays in front. Returns the drawing and how well the two plans agree."""
    from scipy import ndimage
    here = np.isin(plan.limb, head)
    if not here.any() or not stand_plan_head.any():
        return new, 0.
    shift = [round(float(a.mean() - b.mean())) for a, b in zip(np.nonzero(here), np.nonzero(stand_plan_head))]
    best = max(((slid(stand_plan_head, shift[1] + dx, shift[0] + dy) & here).sum() / (slid(stand_plan_head, shift[1] + dx, shift[0] + dy) | here).sum(), dx, dy)
               for dx in range(-2, 3) for dy in range(-2, 3))
    dx, dy = shift[1] + best[1], shift[0] + best[2]
    own = np.isin(stand.limb, head) & (stand.rgba[..., 3] > 0)
    from_stand = slid(own, dx, dy)
    old = np.isin(new.limb, head) & (new.rgba[..., 3] > 0)
    front = (plan.limb > 0) & ~here & ndimage.binary_dilation(slid(stand_plan_head, dx, dy), np.ones((3, 3))) & (new.rgba[..., 3] > 0) & ~old
    front = ndimage.binary_opening(front, np.ones((2, 2))) & slid(stand_plan_head, dx, dy)      # an arm or a tool before the face
    rgba, limb, normal = new.rgba.copy(), new.limb.copy(), new.normal.copy()
    rgba[old], limb[old], normal[old] = 0, 0, 0
    take = from_stand & ~front
    rgba[take], limb[take], normal[take] = slid(stand.rgba, dx, dy)[take], slid(stand.limb, dx, dy)[take], slid(stand.normal, dx, dy)[take]
    hole = old & ~take & here                                                             # where the head was and the plan still has it
    if hole.any():
        near = ndimage.distance_transform_edt(rgba[..., 3] == 0, return_distances=False, return_indices=True)
        rgba[hole], limb[hole], normal[hole] = rgba[tuple(near)][hole], limb[tuple(near)][hole], normal[tuple(near)][hole]
    return Drawn(rgba, limb, normal, new.foot), float(best[0])


def without_crumbs(drawn: Drawn, least: int = 10) -> Drawn:
    from scipy import ndimage
    there = drawn.rgba[..., 3] > 0
    label, _ = ndimage.label(there, np.ones((3, 3)))
    small = there & (np.bincount(label.ravel())[label] < least)
    if not small.any():
        return drawn
    rgba, limb, normal = drawn.rgba.copy(), drawn.limb.copy(), drawn.normal.copy()
    rgba[small], limb[small], normal[small] = 0, 0, 0
    return Drawn(rgba, limb, normal, drawn.foot)


def with_whole_line(drawn: Drawn, longest: int = 2) -> Drawn:
    """A figure with a dark outline has it all round: gaps of one or two dots are closed."""
    from scipy import ndimage
    there = drawn.rgba[..., 3] > 0
    rim = there & ~ndimage.binary_erosion(there)
    dark = rim & (pg.to_oklab(drawn.rgba[..., :3].reshape(-1, 3)).reshape(*there.shape, 3)[..., 0] < .3)
    if dark.sum() < .75 * rim.sum():
        return drawn
    rgba = drawn.rgba.copy()
    label, count = ndimage.label(rim & ~dark, np.ones((3, 3)))
    for number, box in enumerate(ndimage.find_objects(label), 1):
        wide = tuple(slice(max(0, s.start - 1), s.stop + 1) for s in box)
        gap = label[wide] == number
        beside = ndimage.binary_dilation(gap, np.ones((3, 3))) & dark[wide]
        if gap.sum() <= longest and beside.sum() >= 2:
            colours, amount = np.unique(rgba[wide][beside][:, :3], axis=0, return_counts=True)
            rgba[wide][gap] = [*colours[amount.argmax()], 255]
    return drawn._replace(rgba=rgba)


def cmd_read(o: argparse.Namespace) -> dict:
    ask = forge_core.read_json(o.ask / "ask.json", strict=True)
    if ask.get("schema") != ASK_SCHEMA:
        raise ValueError(f"{o.ask} is not a folder of eight_ways.py ask")
    pixels = pm.load_painting(o.painting, ask["size"], ask["key"])
    with np.load(o.ask / "plans.npz", allow_pickle=False) as data:
        plans = [Plan(a, b.astype(int), c.astype(np.float32) / 127, d, e.astype(int)) for a, b, c, d, e in zip(data["rgba"], data["limb"], data["normal"], data["far"], data["part"])]
    wide, high = ask["frame"]
    move, sides, each, foot = ask["move"], ask["sides"], ask["each"], tuple(ask["foot"])
    warnings, covers, raw = [], [], []

    def called(index: int) -> str:                                                       # as the frames of the set are called
        return f"{move}_{sides[index // each]}_{index % each}"
    for index, (plan, place) in enumerate(zip(plans, ask["places"])):
        rgba, share = sf.painted_view(pixels, {"at": place, "size": [wide, high]}, ask["cell"], ask["key"], plan.rgba)
        raw.append(rgba)
        covers.append(round(share, 3))
        if share < .8:
            warnings.append(f"{called(index)}: only {share:.0%} of the painted outline lies on the plan; look whether the painter changed the pose")
        for number, name in enumerate(ask["limbs"], 1):
            shown = plan.limb == number
            if shown.sum() >= 14 and (rgba[shown][:, 3] > 0).mean() < .5:
                warnings.append(f"{called(index)}: {name} is missing in the painting")
    stand, parts, foreign = None, [limbs_painted(rgba, plan)[2] for rgba, plan in zip(raw, plans)], None
    if move != "stand":
        if not o.stand:
            raise ValueError("a move is read against the standing figure: give --stand, its folder")
        stand = load_drawings(o.stand)
        palette = np.array(stand.record["palette"])
        with np.load(o.stand / "drawings.npz", allow_pickle=False) as data:
            heads, stand_parts = dict(zip(stand.record["sides"], data["head"])), dict(zip(stand.record["sides"], data["part"].astype(int)))
        if stand.record["parts"] != ask["parts"]:
            raise ValueError("the body has got other parts since the standing figure was painted: ask for and read \"stand\" again (the painting can stay)")
        still = {side: stand.items[("stand", side)][0].rgba for side in stand.record["sides"]}
        foreign = foreign_colours(list(still.values()), list(stand_parts.values()), palette, len(ask["parts"]))
        head = [ask["limbs"].index(name) + 1 for name in ask["head"]]
        raw = toned(raw, parts, [still[s] for s in sides], [stand_parts[s] for s in sides], each)
    else:
        dots = np.concatenate([r[r[..., 3] > 0][:, :3] for r in raw])
        palette = kp.measured_palette(dots, o.colors)
        head = [ask["limbs"].index(name) + 1 for name in ask["head"]]
    drawings = [Drawn(rgba, *limbs_painted(rgba, plan)[:2], foot) for rgba, plan in zip(in_palette(raw, palette, parts if foreign is not None else None, foreign), plans)]
    if "body" in ask["limbs"] and stand is not None:
        for start in range(0, len(drawings), each):
            drawings[start:start + each], _ = with_one_trunk(drawings[start:start + each], plans[start:start + each], ask["limbs"].index("body") + 1)
    if stand is not None and head and not o.painted_heads:
        for index in range(len(drawings)):
            if index % each not in ask["still"]:
                continue
            side = sides[index // each]
            source = heads[side]
            page = np.zeros((high, wide), bool)
            put(page, source, (foot[0] - stand.record["foot"][0], foot[1] - stand.record["foot"][1]), source)
            drawings[index], agree = with_head(drawings[index], plans[index], on_canvas(stand.items[("stand", side)][0], (wide, high), foot), page, head)
            if agree < .75:
                warnings.append(f"{called(index)}: the head of this pose lies {agree:.0%} on the standing one; look at the neck")
    drawings = [with_whole_line(without_crumbs(drawn)) for drawn in drawings]
    names = [called(index) for index in range(len(drawings))]
    if o.repairs:
        given = forge_core.read_json(o.repairs, strict=True)
        if not isinstance(given, dict) or set(given) - set(names):
            raise ValueError(f"{o.repairs.name}: names of drawings and what to change in each, in the words of pixel_edit.py: {{\"{names[0]}\": [{{\"put\": ...}}]}}; "
                             f"this sheet has {', '.join(names)}")
        drawings = [repaired(drawn, given[name], name) if name in given else drawn for name, drawn in zip(names, drawings)]
        if move == "stand":                                                                 # colours typed here are colours of the figure from now on
            palette = np.unique(np.concatenate([np.asarray(palette), *(d.rgba[d.rgba[..., 3] > 0][:, :3] for name, d in zip(names, drawings) if name in given)]), axis=0)
    record = {"schema": READ_SCHEMA, "tool": TOOL, "name": ask["name"], "move": move, "sides": sides, "each": each, "key": ask["key"], "ground": ask["ground"],
              "foot": list(foot), "limbs": ask["limbs"], "head": ask["head"], "facts": ask["facts"], "covers": covers,
              "palette": np.asarray(palette).tolist(), "parts": ask["parts"],
              "painting": forge_core.file_ref(o.painting, o.output_dir.parent), "qa": {"status": "warn" if warnings else "pass", "warnings": warnings, "notProven": NOT_PROVEN}}
    with forge_core.staged_output(o.output_dir, prefix=".eight-ways-") as folder:
        np.savez_compressed(folder / "drawings.npz", rgba=np.stack([d.rgba for d in drawings]), limb=np.stack([d.limb for d in drawings]).astype(np.uint8),
                            normal=np.round(np.stack([d.normal for d in drawings]) * 127).astype(np.int8),
                            head=np.stack([np.isin(p.limb, head) for p in plans]), part=np.stack(parts).astype(np.uint8))
        forge_core.write_json(folder / "drawings.json", record)
        (folder / "drawings").mkdir()
        for name, drawn in zip(names, drawings):
            Image.fromarray(drawn.rgba, "RGBA").save(folder / "drawings" / f"{name}.png")
        zoom = max(1, min(8, 380 // wide))
        pairs = [np.concatenate([p.rgba, d.rgba], 1) for p, d in zip(plans, drawings)]
        sf.in_rows([sf.paper(pair, zoom) for pair in pairs], 4 if len(pairs) > 5 else 3, names=names).save(folder / "look.png")
    return {"status": "warn" if warnings else "ok", "outputDir": o.output_dir.as_posix(), "move": move, "sides": sides, "drawings": len(drawings), "covers": covers,
            "colors": len(palette), "warnings": warnings}


def repaired(drawn: Drawn, edits: Any, name: str) -> Drawn:
    """Dots set by hand; a new one belongs to the limb beside it and looks where that looks."""
    from scipy import ndimage
    try:
        rgba, _ = pixel_edit.edited(drawn.rgba, edits)
    except ValueError as error:
        raise ValueError(f"repairs of {name}: {error}") from None
    there = rgba[..., 3] > 0
    near = tuple(ndimage.distance_transform_edt(drawn.rgba[..., 3] == 0, return_distances=False, return_indices=True))
    return Drawn(rgba, drawn.limb[near] * there, drawn.normal[near] * there[..., None], drawn.foot)


def on_canvas(drawn: Drawn, size: Sequence[int], foot: Sequence[int]) -> Drawn:
    """The drawing on another frame, the figure's middle at `foot`."""
    wide, high = size
    at = foot[0] - drawn.foot[0], foot[1] - drawn.foot[1]
    there = drawn.rgba[..., 3] > 0
    rgba, limb, normal = np.zeros((high, wide, 4), np.uint8), np.zeros((high, wide), int), np.zeros((high, wide, 3), np.float32)
    put(rgba, drawn.rgba, at, there)
    put(limb, drawn.limb, at, there)
    put(normal, drawn.normal, at, there)
    return Drawn(rgba, limb, normal, (int(foot[0]), int(foot[1])))


def toned(raw: list[np.ndarray], parts: list[np.ndarray], stand: list[np.ndarray], stand_parts: list[np.ndarray], each: int) -> list[np.ndarray]:
    """A painter gives a sheet its own brightness, and sometimes one material of it another tone. Every part gets the middle tone
    it has in the standing figure from the same side; dark lines and small things of another colour stay as they are."""
    LINE, ALIKE = .3, .12
    out = []
    for index in range(0, len(raw), each):
        still, where = stand[index // each], stand_parts[index // each]
        there = still[..., 3] > 0
        was, was_part = pg.to_oklab(still[there][:, :3]), where[there]
        labs = [pg.to_oklab(rgba[rgba[..., 3] > 0][:, :3]) for rgba in raw[index:index + each]]
        own = [part[rgba[..., 3] > 0] for part, rgba in zip(parts[index:index + each], raw[index:index + each])]
        every, every_part = np.concatenate(labs), np.concatenate(own)
        by, weight, middle = {}, {}, {}
        for part in np.unique(every_part):
            a, b = every[(every_part == part) & (every[:, 0] > LINE)], was[(was_part == part) & (was[:, 0] > LINE)]
            if len(a) >= 16 and len(b) >= 16 and np.linalg.norm(np.median(b, 0) - np.median(a, 0)) < 1.5 * ALIKE:
                middle[part] = np.median(a, 0)
                by[part] = np.clip(np.median(b, 0) - middle[part], [-.1, -.04, -.04], [.1, .04, .04])
                weight[part] = len(b)
        if not by:
            out += raw[index:index + each]
            continue
        common = np.median(np.repeat(np.array(list(by.values())), list(weight.values()), 0), 0)
        names = list(by)
        centres, moves = np.array([middle[p] for p in names]), np.array([by[p] for p in names])
        for rgba, lab, part in zip(raw[index:index + each], labs, own):
            there = rgba[..., 3] > 0
            far = np.linalg.norm(lab[:, None] - centres[None], axis=-1)
            far = np.where((part[:, None] == np.array(names)[None]) & (far < ALIKE), -1, far)                # its own part first, then the material it looks like
            nearest = far.argmin(1)
            shift = np.where((far.min(1) < ALIKE)[:, None], moves[nearest], common) * (lab[:, :1] > LINE)
            new = rgba.copy()
            new[there, :3] = np.clip(np.round(pg.from_oklab(lab + shift)), 0, 255)
            out.append(new)
    return out


# ------------------------------------------------------------------ join
def in_mirror(drawn: Drawn, limbs: Sequence[str]) -> Drawn:
    """The drawing seen from the other side: what was the left arm is the right one."""
    other = [0] + [1 + limbs.index(name.replace("left ", "\0").replace("right ", "left ").replace("\0", "right ")) if name.startswith(("left ", "right ")) and
                   name.replace("left ", "\0").replace("right ", "left ").replace("\0", "right ") in limbs else 1 + index for index, name in enumerate(limbs)]
    normal = drawn.normal[:, ::-1].copy()
    normal[..., 0] *= -1
    return Drawn(drawn.rgba[:, ::-1].copy(), np.array(other)[drawn.limb[:, ::-1]], normal, (drawn.rgba.shape[1] - drawn.foot[0], drawn.foot[1]))


def lowered(drawn: Drawn, group: np.ndarray) -> Drawn:
    """A part of the figure one dot lower; it covers what is below it."""
    layers = []
    for layer in (drawn.rgba, drawn.limb, drawn.normal):
        new = layer.copy()
        new[group] = 0
        down, mask = np.zeros_like(layer), np.zeros_like(group)
        down[1:], mask[1:] = layer[:-1], group[:-1]
        new[mask] = down[mask]
        layers.append(new)
    return Drawn(*layers, drawn.foot)


def breathing(drawn: Drawn, limbs: Sequence[str], head: Sequence[str]) -> list[Drawn]:
    """A standing figure breathes by whole dots: first the head sinks, then the body with it; the feet stand still."""
    names = ["", *limbs]
    legs = [number for number, name in enumerate(names) if name.endswith((" thigh", " shin", " foot"))]
    crown = [number for number, name in enumerate(names) if name in head]
    there = drawn.rgba[..., 3] > 0
    upper = there & ~np.isin(drawn.limb, legs)
    if not legs or not crown or not upper.any():
        return [drawn]
    nod = lowered(drawn, there & np.isin(drawn.limb, crown))
    return [drawn, nod, lowered(drawn, upper), nod]


BREATH = (34, 5, 30, 5)                  # ticks: up, head down, all down, head down


def cmd_join(o: argparse.Namespace) -> dict:
    sets = [load_drawings(folder) for folder in o.drawings]
    first = sets[0].record
    for other in sets[1:]:
        if other.record["name"] != first["name"] or other.record["limbs"] != first["limbs"] or other.record["palette"] != first["palette"]:
            raise ValueError(f"these folders do not belong to one figure: \"{other.record['move']}\" from {', '.join(other.record['sides'])} has another body, or was read against another "
                             "standing figure. If only the standing figure was read anew, read the other sheets again with it as --stand; their paintings can stay")
    limbs, warnings = first["limbs"], []
    drawn: dict[str, dict[str, list[Drawn]]] = {}
    facts: dict[str, dict] = {}
    for item in sets:
        facts[item.record["move"]] = item.record["facts"]
        for (move, side), drawings in item.items.items():
            drawn.setdefault(move, {})[side] = drawings
    moves: dict[str, dict] = {}
    mirrored = not any(side in by_side for by_side in drawn.values() for side in MIRRORED)
    for move, by_side in drawn.items():
        for side, source in MIRRORED.items():
            if side not in by_side and source in by_side:
                by_side[side] = [in_mirror(d, limbs) for d in by_side[source]]
        missing = [s for s in SIDES if s not in by_side]
        if missing:
            warnings.append(f"{move}: nothing was painted from {', '.join(missing)}")
        fact = facts[move]
        ticks = list(fact.get("ticks") or [60])
        if move == "stand" and fact.get("breath", True):
            by_side = {side: breathing(items[0], limbs, first["head"]) for side, items in by_side.items()}
            count = max(len(items) for items in by_side.values())
            ticks = list(BREATH) if count == 4 else [60]
        moves[move] = {"sides": {side: by_side[side] for side in SIDES if side in by_side}, "ticks": ticks, "loop": fact.get("loop", True),
                       "advance": fact.get("advance"), "events": fact.get("events") or {}, "step": fact.get("step")}
    if "stand" not in moves:
        raise ValueError("the folder of the standing figure is missing")
    every = [d for move in moves.values() for items in move["sides"].values() for d in items]
    half = max(max(d.foot[0] - kp.box_of(d.rgba[..., 3] > 0)[0], kp.box_of(d.rgba[..., 3] > 0)[2] - d.foot[0]) for d in every) + 1
    above = max(d.foot[1] - kp.box_of(d.rgba[..., 3] > 0)[1] for d in every) + 1
    below = max(1, max(kp.box_of(d.rgba[..., 3] > 0)[3] - d.foot[1] for d in every)) + 1
    size, foot = (2 * half, above + below), (half, above)
    tall = max(kp.box_of(d.rgba[..., 3] > 0)[3] - kp.box_of(d.rgba[..., 3] > 0)[1] for items in moves["stand"]["sides"].values() for d in items)
    files, clips, sheets, shown = [], {}, {}, {}
    with forge_core.staged_output(o.output_dir, prefix=".eight-ways-") as folder:
        (folder / "frames").mkdir()
        (folder / "normals").mkdir()
        for move, entry in moves.items():
            count = max(len(items) for items in entry["sides"].values())
            pages = {what: np.zeros((len(SIDES) * size[1], count * size[0], 4), np.uint8) for what in ("flat", "normal")}
            shown[move] = []
            for row, side in enumerate(SIDES):
                items = entry["sides"].get(side)
                if not items:
                    shown[move] += [np.zeros((size[1], size[0], 4), np.uint8)] * count
                    continue
                numbers = []
                for index, item in enumerate(items):
                    whole = on_canvas(item, size, foot)
                    normal = np.zeros((size[1], size[0], 4), np.uint8)
                    there = whole.rgba[..., 3] > 0
                    normal[there, :3], normal[there, 3] = np.round((whole.normal[there] * .5 + .5) * 255), 255
                    name = f"{move}_{side}_{index}"
                    Image.fromarray(whole.rgba, "RGBA").save(folder / "frames" / f"{name}.png")
                    Image.fromarray(normal, "RGBA").save(folder / "normals" / f"{name}.png")
                    numbers.append(len(files))
                    files.append({"name": name, "file": f"frames/{name}.png"})
                    at = slice(row * size[1], (row + 1) * size[1]), slice(index * size[0], (index + 1) * size[0])
                    pages["flat"][at], pages["normal"][at] = whole.rgba, normal
                    shown[move].append(whole.rgba)
                clip = {"frames": numbers, "ticks": entry["ticks"], "loop_policy": "cycle" if entry["loop"] else "oneshot",
                        "events": [{"at": at, "name": pm.event_name(event)} for event, at in entry["events"].items()]}
                if entry["advance"]:
                    clip["stride_px_per_frame"] = round(math.hypot(*entry["advance"][side]), 3)
                clips[f"{move}_{side}"] = clip
            for what, page in pages.items():
                Image.fromarray(page, "RGBA").save(folder / (f"{move}.png" if what == "flat" else f"{move}_normal.png"))
            sheets[move] = {"flat": f"{move}.png", "normal": f"{move}_normal.png", "columns": count, "rows": list(SIDES), "ticks": entry["ticks"], "loop": entry["loop"],
                            **({"events": entry["events"]} if entry["events"] else {}), **({"advance": entry["advance"], "step": entry["step"]} if entry["advance"] else {})}
            if count > 1:
                around(shown[move], count, 3, [round(t * 1000 / 60) for t in entry["ticks"]]).save(folder / f"{move}.webp")
        forge_core.write_json(folder / "clips.json", {"schema": CLIPS_SCHEMA, "frames": files, "anchor_px": list(foot), "sampling": "nearest", "pixel_art": True,
                                                       "art_source": "mixed", "body_height_px": int(tall), "clips": clips})
        record = {"schema": SET_SCHEMA, "tool": TOOL, "name": first["name"], "frameSize": list(size), "anchor": list(foot), "height": int(tall), "ground": first["ground"], "mirrored": mirrored,
                  "moves": sheets, "palette": len(first["palette"]),
                  "sides": "rows of a sheet: the figure looks to s (toward us), se, e (to our right), ne, n, nw, w, sw",
                  "advance": "dots of the picture [right, down] the figure goes in one drawing so that a standing foot does not slide",
                  "normals": "red = right, green = up, blue = toward the viewer",
                  "qa": {"status": "warn" if warnings else "pass", "warnings": warnings, "notProven": NOT_PROVEN}}
        forge_core.write_json(folder / "set.json", record)
        write_page(folder / "index.html", o.title or first["name"], record, folder)
    return {"status": "warn" if warnings else "ok", "outputDir": o.output_dir.as_posix(), "name": first["name"], "frameSize": list(size), "anchor": list(foot),
            "moves": {move: {"sides": len(entry["sides"]), "drawings": sheets[move]["columns"]} for move, entry in moves.items()}, "warnings": warnings}


def write_page(path: Path, title: str, record: dict, folder: Path) -> None:
    """One file to walk about in, with the sheets inside it."""
    import base64
    data = {"name": record["name"], "size": record["frameSize"], "foot": record["anchor"], "tall": record["height"], "ground": record["ground"], "sides": list(SIDES), "moves": {}}
    for move, sheet in record["moves"].items():
        data["moves"][move] = {k: sheet[k] for k in ("columns", "ticks", "loop", "advance") if k in sheet}
        for what in ("flat", "normal"):
            data["moves"][move][what] = "data:image/png;base64," + base64.b64encode((folder / sheet[what]).read_bytes()).decode("ascii")
    template = (Path(__file__).resolve().parent.parent / "assets" / "ways-page.html").read_text(encoding="utf-8")
    title = html.escape(title, quote=False)
    path.write_text(template.replace("{{title}}", title).replace("/*FIGURE*/{}", json.dumps(data).replace("</", "<\\/")), encoding="utf-8", newline="\n")


# ------------------------------------------------------------------ cli
def _cli(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="eight_ways.py", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    sub = commands.add_parser("show", help="the bare body from eight sides, standing and in every move")
    sub.add_argument("--body", type=Path, required=True)
    sub.set_defaults(run=cmd_show)
    sub = commands.add_parser("ask", help="a sheet for the painter")
    sub.add_argument("--body", type=Path, required=True)
    sub.add_argument("--move", default="stand", help="stand (the design, all sides) or a move of the body (default stand)")
    sub.add_argument("--side", nargs="+", action="extend", choices=SIDES, help="which sides (default: all for stand, one for a move; one or two a sheet are best)")
    sub.add_argument("--stand", type=Path, help="the folder of the standing figure (read), for every other move")
    sub.add_argument("--style", help="one or two sentences on the look of the game")
    sub.add_argument("--look", type=Path, help="a picture of the finished figure, for stand")
    sub.add_argument("--wrong", nargs="+", action="extend", help="when it is painted once more: what was wrong, and how it has to be; one text a fault")
    sub.add_argument("--key", choices=list(kp.KEYS))
    sub.add_argument("--size", type=sf._size, default=sf.SHEET, help="points of the painting (default 1536x1024)")
    sub.set_defaults(run=cmd_ask)
    sub = commands.add_parser("read", help="a painting back into drawings")
    sub.add_argument("--ask", type=Path, required=True)
    sub.add_argument("--painting", type=Path, required=True)
    sub.add_argument("--stand", type=Path, help="the folder of the standing figure, for every other move")
    sub.add_argument("--colors", type=int, default=40, help="colours of the figure at most, measured from the standing one (default 40)")
    sub.add_argument("--painted-heads", action="store_true", help="keep the head of every drawing as it was painted")
    sub.add_argument("--repairs", type=Path, help="JSON: {\"stand_s_0\": [edits of pixel_edit.py, counted in drawings/stand_s_0.png], ...}; a face mended in the standing "
                                                  "figure is mended in every move that is read against it")
    sub.set_defaults(run=cmd_read)
    sub = commands.add_parser("join", help="drawings -> frames, normals, clips and a page to walk about in")
    sub.add_argument("--drawings", type=Path, nargs="+", action="extend", required=True, help="folders of read, the standing figure among them")
    sub.add_argument("--title", help="title of the page")
    sub.set_defaults(run=cmd_join)
    for name, sub in commands.choices.items():
        if name in ("show", "ask"):
            sub.add_argument("--ground", type=sf._share, default=.36, help="dots of the picture for one dot of depth: .2 nearly from the side, 1 from above (default .36)")
        sub.add_argument("--output-dir", type=Path, required=True, help="a new folder")
    args = parser.parse_args(argv)
    if getattr(args, "colors", 40) not in range(8, 257):
        parser.error("--colors is 8 to 256")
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

#!/usr/bin/env python3
"""Give a finished sprite parts that break off: a horn, an arm, a leg, a door.

One picture is painted per part: the same figure with THE ONLY CHANGE that this part is broken. From it only the changed
place is taken, on the sprite's own cells and in its own colours; every other cell stays the sprite's. So parts can
break in any order: a sprite with three parts has eight states, and three paintings are enough for all of them.

  ask     write the prompt and the reference (the sprite enlarged on a flat key colour) for every part of a plan
  read    read the painted parts back: PART.json with its place, the broken cells, and the piece that was lost
  states  put together any set of broken parts: one sprite a state (default: every combination), and each lost piece
          turned in --turns steps, always on whole cells

Plan (paths relative to it):
  {"sprite": "boss.png",
   "parts": {"horn":  {"change": "the horn is broken off close to the head; a short jagged stump is left"},
             "doors": {"change": "the doors of its back are smashed in; golden light deep inside", "piece": false}}}
A part with "piece": false leaves nothing to fly away (a hole, a crack). "image" names its painting for read.

ask and read write new folders; success prints one ASCII JSON line, errors print "error: ..." and exit 1; a part whose
painting changed the rest of the figure too much stops read (paint it again).
"""
from __future__ import annotations

import argparse
import itertools
import json
import sys
from pathlib import Path
from typing import Any, Sequence

import numpy as np
from PIL import Image

_HERE = str(Path(__file__).resolve().parent)
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)
import forge_core  # noqa: E402  (this skill's vendored copy)

ASK_SCHEMA = "generate2dsprite.breakable_ask.v1"
PART_SCHEMA = "generate2dsprite.breakable_part.v1"
STATES_SCHEMA = "generate2dsprite.breakable_states.v1"
TOOL = {"name": "breakable_parts", "version": forge_core.FORGE_PACKAGE_VERSION}
CANVASES = ((1024, 1024), (1536, 1024), (1024, 1536))
KEYS = {"magenta": (255, 0, 255), "green": (0, 255, 0), "blue": (0, 0, 255)}
SMALLEST_CELL = 3               # px a cell in the picture the painter sees; below it the grid is lost
SAME = .72                      # share of the untouched figure's cells that must come back alike
LARGEST_BREAK = .6              # a break takes at most so much of the figure
MOST_STATES = 32


# ------------------------------------------------------------------ colour and the painted grid
_LMS = np.array([[.4122214708, .5363325363, .0514459929], [.2119034982, .6806995451, .1073969566],
                 [.0883024619, .2817188376, .6299787005]])
_LAB = np.array([[.2104542553, .7936177850, -.0040720468], [1.9779984951, -2.4285922050, .4505937099],
                 [.0259040371, .7827717662, -.8086757660]])


def oklab(colour) -> np.ndarray:
    c = np.asarray(colour, float) / 255
    c = np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
    return np.cbrt(c @ _LMS.T) @ _LAB.T


def nearest(values: np.ndarray, palette: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    from scipy.spatial import cKDTree
    distance, index = cKDTree(palette).query(values.reshape(-1, 3))
    return index.reshape(values.shape[:-1]), distance.reshape(values.shape[:-1])


def is_key(picture: np.ndarray, key: Sequence[int]) -> np.ndarray:
    """Pixels of the flat key colour, its soft edges included."""
    high = [c for c in range(3) if key[c]]
    low = [c for c in range(3) if not key[c]]
    pixels = picture.astype(int)
    return pixels[..., high].min(-1) - pixels[..., low].max(-1) > 60


def measured_key(picture: np.ndarray) -> tuple[int, int, int]:
    """The flat ground a painting really has: the pure key colour its border is nearest to."""
    border = np.concatenate([picture[:6].reshape(-1, 3), picture[-6:].reshape(-1, 3), picture[:, :6].reshape(-1, 3),
                             picture[:, -6:].reshape(-1, 3)])
    share = {name: float(is_key(border[None], key).mean()) for name, key in KEYS.items()}
    name = max(share, key=share.get)
    if share[name] < .7:
        raise ValueError("the painting has no flat magenta, green or blue ground round the figure; paint it again")
    return KEYS[name]


def named_pixels(picture: np.ndarray, key: Sequence[int], palette: np.ndarray) -> np.ndarray:
    """For every pixel the number of the palette colour nearest to it; len(palette) = the empty ground."""
    packed = picture.astype(np.int64) @ np.array([65536, 256, 1])
    colours, back = np.unique(packed, return_inverse=True)
    index, _ = nearest(oklab(np.stack([colours >> 16, colours >> 8 & 255, colours & 255], -1)), oklab(palette))
    return np.where(is_key(picture, key), len(palette), index[back.reshape(packed.shape)])


def read_cells(index: np.ndarray, count: int, cell: float, shift: Sequence[int], shape: Sequence[int]) -> np.ndarray:
    """Every cell takes the colour most of its pixels carry; -1 = empty. index = named_pixels of `count` colours."""
    rows, columns = shape
    row = np.floor((np.arange(index.shape[0]) + .5 - shift[1]) / cell).astype(int)
    column = np.floor((np.arange(index.shape[1]) + .5 - shift[0]) / cell).astype(int)
    ys, xs = np.nonzero((row >= 0) & (row < rows))[0], np.nonzero((column >= 0) & (column < columns))[0]
    part = index[ys[0]:ys[-1] + 1, xs[0]:xs[-1] + 1]
    slot = (row[ys][:, None] * columns + column[xs][None]) * (count + 1) + part
    votes = np.bincount(slot.ravel(), minlength=rows * columns * (count + 1)).reshape(rows, columns, -1)
    chosen = votes.argmax(-1)
    return np.where((chosen == count) | (votes.max(-1) == 0), -1, chosen)


def extra_colours(picture: np.ndarray, key: Sequence[int], palette: np.ndarray, count: int) -> np.ndarray:
    """Colours of the painting that the sprite does not have (light in a hole, raw wood at a break)."""
    values = picture[~is_key(picture, key)].reshape(-1, 3)
    values = values[np.random.default_rng(2).choice(len(values), min(len(values), 60000), replace=False)]
    _, distance = nearest(oklab(values), oklab(palette))
    far = values[distance > .045]
    if count < 1 or len(far) < 40:
        return np.zeros((0, 3), int)
    lab, random = oklab(far), np.random.default_rng(3)
    centres = lab[random.choice(len(lab), 1)]
    for _ in range(count - 1):
        gap = ((lab[:, None] - centres[None]) ** 2).sum(-1).min(1)
        centres = np.vstack([centres, lab[random.choice(len(lab), p=gap / gap.sum())]])
    for _ in range(12):
        near = ((lab[:, None] - centres[None]) ** 2).sum(-1).argmin(1)
        centres = np.array([lab[near == k].mean(0) if (near == k).any() else centres[k] for k in range(count)])
    near = ((lab[:, None] - centres[None]) ** 2).sum(-1).argmin(1)
    return np.array([np.round(far[near == k].mean(0)) for k in range(count) if (near == k).sum() >= 20], int).reshape(-1, 3)


# ------------------------------------------------------------------ one part
def groups(mask: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    from scipy import ndimage
    label, count = ndimage.label(mask, structure=np.ones((3, 3)))
    return label, np.bincount(label.ravel(), minlength=count + 1)


def changed_place(sprite: np.ndarray, painted: np.ndarray, colours: np.ndarray, share: float = .12) -> np.ndarray:
    """Where the painting shows something else. Scattered cells that merely came back in a neighbouring tone are not a
    change: a place counts when most of its surroundings differ clearly."""
    from scipy import ndimage
    had, has = sprite[..., 3] > 0, painted >= 0
    tone = np.zeros(had.shape)
    both = had & has
    tone[both] = np.sqrt(((oklab(sprite[..., :3][both]) - oklab(colours[painted[both]])) ** 2).sum(-1))
    differs = (had ^ has) | (tone > .09)
    dense = ndimage.uniform_filter(differs.astype(float), 7) > .5
    label, size = groups(dense)
    if len(size) < 2:
        return np.zeros(had.shape, bool)
    size[0] = 0
    keep = size >= max(24, share * size.max())
    core = ndimage.binary_dilation(keep[label], iterations=3) & differs
    core = ndimage.binary_closing(np.pad(core, 4), iterations=3)[4:-4, 4:-4] & (had | has)
    label, size = groups(core)
    size[0] = 0
    return (size >= 12)[label]


def take_part(sprite: np.ndarray, picture: np.ndarray, cell: float, *, new_colours: int = 8) -> dict[str, Any]:
    """Compare a painting of the broken figure with the sprite (both on the same canvas, `cell` px a sprite pixel)."""
    key = measured_key(picture)
    solid = sprite[..., 3] > 0
    own = np.unique(sprite[solid][:, :3], axis=0).astype(int)
    best, index = None, named_pixels(picture, key, own)
    for dx, dy in itertools.product(range(-3, 4), repeat=2):                 # the painter may move the figure a little
        got = read_cells(index, len(own), cell, (dx, dy), solid.shape)
        alike = solid & (got >= 0)
        same = int((np.abs(own[np.maximum(got, 0)] - sprite[..., :3]).sum(-1)[alike] < 48).sum())
        if best is None or same > best[0]:
            best = (same, (dx, dy))
    colours = np.vstack([own, extra_colours(picture, key, own, new_colours)])
    painted = read_cells(named_pixels(picture, key, colours), len(colours), cell, best[1], solid.shape)
    place = changed_place(sprite, painted, colours)
    if not place.any():
        raise ValueError("the painting shows no change; say the change more plainly and paint it again")
    if (place & solid).sum() > LARGEST_BREAK * solid.sum():
        raise ValueError(f"the painting changed {(place & solid).sum() / solid.sum():.0%} of the figure, not one part; paint it again")
    rest = solid & ~place
    near = np.sqrt(((oklab(sprite[..., :3][rest]) - oklab(colours[np.maximum(painted, 0)][rest])) ** 2).sum(-1))
    alike = float(((painted[rest] >= 0) & (near < .09)).mean())
    broken = sprite.copy()
    broken[place] = 0
    filled = place & (painted >= 0)
    broken[filled, :3], broken[filled, 3] = colours[painted[filled]], 255
    lost = np.zeros_like(sprite)
    gone = place & solid & (painted < 0)
    lost[gone] = sprite[gone]
    return {"place": place, "broken": broken, "piece": lost, "shift": best[1], "same": round(alike, 3),
            "cells": int(place.sum()), "lost": int(gone.sum()), "newColours": len(colours) - len(own)}


def biggest(piece: np.ndarray) -> np.ndarray:
    """The largest connected bit of a lost piece, cropped."""
    label, size = groups(piece[..., 3] > 0)
    size[0] = 0
    out = piece.copy()
    out[label != size.argmax()] = 0
    rows, columns = np.nonzero((out[..., 3] > 0).any(1))[0], np.nonzero((out[..., 3] > 0).any(0))[0]
    return out[rows[0]:rows[-1] + 1, columns[0]:columns[-1] + 1]


def turned(piece: np.ndarray, turns: int) -> list[np.ndarray]:
    """The piece turned in equal steps. It is enlarged by the edge rule three times (8x) before it is turned, and each
    cell takes the colour in its middle: whole cells, no new colours, no blur."""
    side = int(np.ceil(np.hypot(*piece.shape[:2]))) + 2
    field = np.zeros((side, side, 4), np.uint8)
    top, left = (side - piece.shape[0]) // 2, (side - piece.shape[1]) // 2
    field[top:top + piece.shape[0], left:left + piece.shape[1]] = piece
    colours, index = np.unique(field.reshape(-1, 4), axis=0, return_inverse=True)
    big = index.reshape(side, side)
    for _ in range(3):
        wide = np.pad(big, 1, mode="edge")
        up, down, before, after = wide[:-2, 1:-1], wide[2:, 1:-1], wide[1:-1, :-2], wide[1:-1, 2:]
        open_ = (up != down) & (before != after)
        double = np.repeat(np.repeat(big, 2, 0), 2, 1)
        double[::2, ::2] = np.where(open_ & (before == up), before, big)
        double[::2, 1::2] = np.where(open_ & (up == after), after, big)
        double[1::2, ::2] = np.where(open_ & (before == down), before, big)
        double[1::2, 1::2] = np.where(open_ & (down == after), after, big)
        big = double
    y, x = np.mgrid[:side, :side] + .5 - side / 2
    frames = []
    for step in range(turns):
        a = 2 * np.pi * step / turns
        u = ((x * np.cos(a) + y * np.sin(a) + side / 2) * 8).astype(int)
        v = ((-x * np.sin(a) + y * np.cos(a) + side / 2) * 8).astype(int)
        inside = (u >= 0) & (v >= 0) & (u < side * 8) & (v < side * 8)
        frame = np.zeros((side, side), int) + big[0, 0]
        frame[inside] = big[v[inside], u[inside]]
        frames.append(colours[frame])
    return frames


# ------------------------------------------------------------------ commands
def load_sprite(path: Path) -> np.ndarray:
    with Image.open(path) as opened:
        sprite = np.array(opened.convert("RGBA"))
    sprite[sprite[..., 3] < 128] = 0
    sprite[sprite[..., 3] > 0, 3] = 255
    if not (sprite[..., 3] > 0).any() or (sprite[..., 3] > 0).all():
        raise ValueError(f"{path.name}: needs a figure on a clear background, one pixel a cell")
    return sprite


def read_plan(path: Path) -> tuple[dict, np.ndarray]:
    plan = forge_core.read_json(path, strict=True)
    if not isinstance(plan, dict) or not isinstance(plan.get("sprite"), str) or not isinstance(plan.get("parts"), dict) \
            or not plan["parts"]:
        raise ValueError(f"{path.name}: needs \"sprite\" and \"parts\"")
    for name, part in plan["parts"].items():
        if not name.isidentifier() or not name.isascii():
            raise ValueError(f"part {name!r}: use a plain word as its name")
        if not isinstance(part, dict) or not str(part.get("change", "")).strip():
            raise ValueError(f"part {name}: say what breaks in \"change\"")
    return plan, load_sprite(path.parent / plan["sprite"])


def layout(sprite: np.ndarray) -> tuple[tuple[int, int], int, tuple[int, int]]:
    """The canvas that shows the sprite largest, the px a cell and the cell the sprite's corner stands on."""
    rows, columns = sprite.shape[:2]
    best = max(CANVASES, key=lambda c: (min(c[0] // columns, c[1] // rows), -c[0] * c[1]))
    cell = min(best[0] // columns, best[1] // rows, 8)
    if cell < SMALLEST_CELL:
        raise ValueError(f"a {columns}x{rows} sprite is too large: a cell would be {cell} px in the picture, "
                         f"{SMALLEST_CELL} are needed (at most {CANVASES[1][0] // SMALLEST_CELL}x"
                         f"{CANVASES[1][1] // SMALLEST_CELL})")
    return best, cell, ((best[0] // cell - columns) // 2, (best[1] // cell - rows) // 2)


def far_key(sprite: np.ndarray) -> str:
    """The key colour farthest from every colour of the sprite."""
    colours = oklab(np.unique(sprite[sprite[..., 3] > 0][:, :3], axis=0))
    return max(KEYS, key=lambda name: np.sqrt(((colours - oklab(KEYS[name])) ** 2).sum(-1)).min())


def prompt(change: str, cell: int, key: str) -> str:
    change = change.strip().rstrip(".")
    return "\n\n".join([
        f"One image is attached: a pixel-art game sprite on a flat {key} background, shown enlarged. Every square of "
        f"{cell} px in it is one pixel of the sprite.",
        "Reproduce the attached image exactly: the same single figure in the same pose, at exactly the same size and in "
        "the same place in the picture, the same square pixels on the same regular grid, one flat colour a pixel, hard "
        "edges, the same colours, the same picture format.",
        f"THE ONLY CHANGE: {change}. The break itself is painted with care: splinters, cracks, the raw inner material, "
        "in the same pixel size.",
        f"Where something was before and is gone now there is only the plain flat {key} background. No loose pieces beside "
        "the figure, no dust, no sparks, no shadow. Everything the change does not name stays exactly as it is, pixel "
        "for pixel."]) + "\n"


def cmd_ask(o: argparse.Namespace) -> dict:
    plan, sprite = read_plan(o.plan)
    canvas, cell, at = layout(sprite)
    key = o.key or far_key(sprite)
    page = np.empty((canvas[1], canvas[0], 3), np.uint8)
    page[...] = KEYS[key]
    big = np.repeat(np.repeat(sprite, cell, 0), cell, 1)
    window = page[at[1] * cell:at[1] * cell + big.shape[0], at[0] * cell:at[0] * cell + big.shape[1]]
    window[big[..., 3] > 0] = big[big[..., 3] > 0][:, :3]
    with forge_core.staged_output(o.output_dir, prefix=".breakable-") as folder:
        Image.fromarray(page).save(folder / "reference.png")
        Image.fromarray(sprite).save(folder / "sprite.png")
        for name, part in plan["parts"].items():
            (folder / f"{name}.txt").write_text(prompt(part["change"], cell, key), encoding="utf-8", newline="\n")
        size = f"{canvas[0]}x{canvas[1]}"
        forge_core.write_json(folder / "ask.json", {
            "schema": ASK_SCHEMA, "tool": TOOL, "canvas": list(canvas), "cell": cell, "at": list(at), "key": key,
            "size": [sprite.shape[1], sprite.shape[0]], "parts": plan["parts"],
            "next": "for every part: route_media.py image --prompt-file PART.txt --reference reference.png --size "
                    f"{size} --out-dir PART; then breakable_parts.py read --ask <this folder> --image PART=PART/generated.png"})
    return {"status": "ok", "outputDir": o.output_dir.as_posix(), "parts": list(plan["parts"]), "cell": cell, "size": size,
            "key": key}


def cmd_read(o: argparse.Namespace) -> dict:
    ask = forge_core.read_json(o.ask / "ask.json", strict=True)
    if ask.get("schema") != ASK_SCHEMA:
        raise ValueError(f"{o.ask} is not a folder of breakable_parts.py ask")
    sprite = load_sprite(o.ask / "sprite.png")
    rows, columns = ask["canvas"][1] // ask["cell"], ask["canvas"][0] // ask["cell"]
    full = np.zeros((rows, columns, 4), np.uint8)
    left, top = ask["at"]
    full[top:top + sprite.shape[0], left:left + sprite.shape[1]] = sprite
    images = dict(item.split("=", 1) for item in o.image)
    unknown = set(images) - set(ask["parts"])
    if unknown or not images:
        raise ValueError(f"--image PART=FILE names one of: {', '.join(ask['parts'])}")
    warnings, record = [], {}
    with forge_core.staged_output(o.output_dir, prefix=".breakable-") as folder:
        Image.fromarray(full).save(folder / "whole.png")
        for name, file in images.items():
            with Image.open(file) as opened:
                picture = np.array(opened.convert("RGB"))
            cell = ask["cell"] * picture.shape[1] / ask["canvas"][0]
            part = take_part(full, picture, cell, new_colours=o.new_colours)
            if part["same"] < SAME:
                raise ValueError(f"{name}: only {part['same']:.0%} of the rest of the figure came back alike; paint it again")
            leaves = ask["parts"][name].get("piece", True) and part["lost"] >= 12
            np.savez_compressed(folder / f"{name}.npz", place=part["place"], broken=part["broken"])
            if leaves:
                Image.fromarray(biggest(part["piece"])).save(folder / f"{name}-piece.png")
            Image.fromarray(part["broken"]).save(folder / f"{name}.png")
            record[name] = {"change": ask["parts"][name]["change"], "cells": part["cells"], "lost": part["lost"],
                            "restAlike": part["same"], "moved": [int(v) for v in part["shift"]],
                            "newColours": part["newColours"], "piece": f"{name}-piece.png" if leaves else None}
        for a, b in itertools.combinations(images, 2):
            both = int((np.load(folder / f"{a}.npz")["place"] & np.load(folder / f"{b}.npz")["place"]).sum())
            if both:
                warnings.append(f"{a} and {b} share {both} cells: whichever breaks last covers the other there")
        forge_core.write_json(folder / "parts.json", {"schema": PART_SCHEMA, "tool": TOOL, "parts": record,
                                                      "qa": {"status": "warn" if warnings else "pass", "warnings": warnings}})
    return {"status": "warn" if warnings else "ok", "outputDir": o.output_dir.as_posix(), "parts": record, "warnings": warnings}


def cmd_states(o: argparse.Namespace) -> dict:
    record = forge_core.read_json(o.parts / "parts.json", strict=True)
    names = list(record["parts"])
    if o.state:
        states = [[n for n in state.split("+") if n] for state in o.state]
    else:
        states = [list(s) for k in range(1, len(names) + 1) for s in itertools.combinations(names, k)]
    if len(states) > MOST_STATES:
        raise ValueError(f"{len(states)} states: name the ones you need with --state horn+doors")
    whole = load_sprite(o.parts / "whole.png")
    parts = {name: np.load(o.parts / f"{name}.npz") for name in names}
    made, pieces = {"whole": "whole.png"}, {}
    with forge_core.staged_output(o.output_dir, prefix=".breakable-") as folder:
        Image.fromarray(whole).save(folder / "whole.png")
        for state in states:
            sprite = whole.copy()
            for name in state:
                if name not in parts:
                    raise ValueError(f"no part {name}: {', '.join(names)}")
                sprite[parts[name]["place"]] = parts[name]["broken"][parts[name]["place"]]
            made["+".join(state)] = f"{'-'.join(state)}.png"
            Image.fromarray(sprite).save(folder / made["+".join(state)])
        for name in names:
            if record["parts"][name]["piece"]:
                with Image.open(o.parts / record["parts"][name]["piece"]) as opened:
                    frames = turned(np.array(opened.convert("RGBA")), o.turns)
                Image.fromarray(np.concatenate(frames, 1)).save(folder / f"{name}-turns.png")
                pieces[name] = {"file": f"{name}-turns.png", "turns": o.turns, "side": frames[0].shape[0]}
        forge_core.write_json(folder / "states.json", {"schema": STATES_SCHEMA, "tool": TOOL, "states": made, "pieces": pieces,
                                                       "size": [whole.shape[1], whole.shape[0]]})
    return {"status": "ok", "outputDir": o.output_dir.as_posix(), "states": list(made), "pieces": pieces}


def _cli(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    sub = commands.add_parser("ask", help="prompts and the reference picture")
    sub.add_argument("--plan", type=Path, required=True)
    sub.add_argument("--key", choices=sorted(KEYS), help="background colour (default: the one farthest from the sprite)")
    sub.set_defaults(run=cmd_ask)
    sub = commands.add_parser("read", help="take the changed places out of the paintings")
    sub.add_argument("--ask", type=Path, required=True, help="the folder ask wrote")
    sub.add_argument("--image", action="append", default=[], metavar="PART=FILE")
    sub.add_argument("--new-colours", type=int, default=8, help="colours a break may add (default 8)")
    sub.set_defaults(run=cmd_read)
    sub = commands.add_parser("states", help="sprites for the broken states and the turning pieces")
    sub.add_argument("--parts", type=Path, required=True, help="the folder read wrote")
    sub.add_argument("--state", action="append", metavar="PART+PART", help="only these states")
    sub.add_argument("--turns", type=int, default=16, help="steps of a full turn (default 16)")
    sub.set_defaults(run=cmd_states)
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

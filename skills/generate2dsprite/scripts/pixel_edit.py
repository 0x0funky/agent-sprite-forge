#!/usr/bin/env python3
"""Repair a pixel drawing cell by cell, as text: an agent that cannot hold a pencil can still read letters and type them.

An image model paints well but not faultlessly: a red band on a green leg, a tag that hangs in the air, an eye that lost
its light. Painting the whole drawing again changes everything else too. These are repairs of a few cells that leave
every other cell as it is.

  show   a part of a drawing as letters with their colours, and enlarged with a ruler
  apply  a list of edits -> the same drawing with only these cells changed, and a before/after picture

One pixel of the PNG is one cell. x, y count cells from the top left. An "area" is a box [left, top, right, bottom]
(right and bottom not included) or a polygon [[x, y], ...]. The edits file:
  {"keep": [area, ...],                          optional: nothing in here may change (a finished face)
   "edits": [
     {"put": ["..KK..", ".KrrK."], "at": [x, y], "colors": {"K": "#1a1016", "r": "#b02a30"}},
                                                 a letter sets the cell, "." leaves it, "_" empties it
     {"erase": area},                            empties it
     {"recolor": area, "map": {"#b02a30": "#3c4a3a"}},                 these colours, exactly
     {"recolor": area, "ramp": ["#1c2018", "#3c4a3a", "#6d7a58"]},     other colours, the same light and shade
     {"fill": area, "color": "#3c4a3a"},         every drawn cell in it, one colour
     {"line": [[x, y], ...], "color": "#1a1016"},                      one cell wide
     {"move": area, "by": [dx, dy]}]}            whole cells; what was there before becomes empty
"only": ["#rrggbb", ...] limits erase, recolor and fill to cells of these colours. Edits run from top to bottom.

Every verb writes something new and prints one ASCII JSON line; errors print "error: ..." and exit 1.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Sequence

import numpy as np
from PIL import Image, ImageDraw

_HERE = str(Path(__file__).resolve().parent)
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)
import forge_core  # noqa: E402

LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+*#%&$@=<>?!/|~^:;"
VERBS = {"put": {"at", "colors"}, "erase": {"only"}, "recolor": {"map", "ramp", "only"}, "fill": {"color", "only"},
         "line": {"color"}, "move": {"by"}}
LARGEST = 220                   # cells of a side shown as letters; more is not readable
PAPER = (62, 68, 80)


# ------------------------------------------------------------------ colours and areas
def hex_of(colour: Sequence[int]) -> str:
    return "#" + "".join(f"{int(v):02x}" for v in colour[:3])


def colour_of(text: Any) -> tuple[int, int, int]:
    value = str(text).lstrip("#")
    if len(value) != 6 or any(c not in "0123456789abcdefABCDEF" for c in value):
        raise ValueError(f"a colour is #rrggbb, not {text!r}")
    return tuple(int(value[i:i + 2], 16) for i in (0, 2, 4))


def inside(shape: Sequence[int], area: Any) -> np.ndarray:
    """The cells of an area: a box [left, top, right, bottom], or a polygon with its edge."""
    if isinstance(area, (list, tuple)) and len(area) == 4 and all(isinstance(v, (int, float)) for v in area):
        left, top, right, bottom = (int(v) for v in area)
        mask = np.zeros(shape[:2], bool)
        mask[max(0, top):max(0, bottom), max(0, left):max(0, right)] = True
    elif isinstance(area, (list, tuple)) and len(area) >= 3 and all(isinstance(p, (list, tuple)) and len(p) == 2 for p in area):
        page = Image.new("L", (shape[1], shape[0]))
        ImageDraw.Draw(page).polygon([tuple(float(v) for v in point) for point in area], fill=1, outline=1)
        mask = np.array(page) > 0
    else:
        raise ValueError(f"an area is [left, top, right, bottom] or [[x, y], [x, y], [x, y], ...], not {area!r}")
    if not mask.any():
        raise ValueError(f"the area {area!r} holds no cell of the drawing ({shape[1]} x {shape[0]})")
    return mask


def of_colours(cells: np.ndarray, colours: Sequence[Any] | None) -> np.ndarray:
    drawn = cells[..., 3] > 0
    if not colours:
        return drawn
    found = np.zeros(drawn.shape, bool)
    for colour in colours:
        found |= (cells[..., :3] == np.uint8(colour_of(colour))).all(-1)
    return found & drawn


def brightness(colours: np.ndarray) -> np.ndarray:
    return np.asarray(colours, float)[..., :3] @ np.array([.30, .59, .11])


# ------------------------------------------------------------------ the edits
def one_edit(cells: np.ndarray, edit: dict) -> np.ndarray:
    verbs = [verb for verb in VERBS if verb in edit]
    if len(verbs) != 1:
        raise ValueError(f"an edit has one of {', '.join(VERBS)}, not {sorted(edit)}")
    verb = verbs[0]
    unknown = set(edit) - {verb, "note"} - VERBS[verb]
    if unknown:
        raise ValueError(f"{verb} has no {', '.join(sorted(unknown))}")
    out, what = cells.copy(), edit[verb]
    high, wide = cells.shape[:2]
    if verb == "put":
        left, top = (int(v) for v in edit.get("at", (None, None)) if v is not None) if edit.get("at") else (0, 0)
        colours = {letter: colour_of(value) for letter, value in (edit.get("colors") or {}).items()}
        for y, row in enumerate(what, top):
            for x, letter in enumerate(row, left):
                if letter == ".":
                    continue
                if not (0 <= x < wide and 0 <= y < high):
                    raise ValueError(f"put writes at {x}, {y}, outside of the drawing ({wide} x {high})")
                if letter == "_":
                    out[y, x] = 0
                elif letter in colours:
                    out[y, x] = (*colours[letter], 255)
                else:
                    raise ValueError(f"put uses the letter {letter!r}; \"colors\" names {', '.join(colours) or 'none'}")
        return out
    if verb == "line":
        colour = (*colour_of(edit.get("color")), 255)
        page = Image.new("L", (wide, high))
        ImageDraw.Draw(page).line([tuple(float(v) for v in point) for point in what], fill=1)
        out[np.array(page) > 0] = colour
        return out
    area = inside(cells.shape, what)
    if verb == "move":
        dx, dy = (int(v) for v in edit.get("by", (0, 0)))
        taken = area & (cells[..., 3] > 0)
        rows, columns = np.nonzero(taken)
        if not rows.size:
            raise ValueError(f"move: nothing is drawn in {what!r}")
        if (rows + dy).min() < 0 or (rows + dy).max() >= high or (columns + dx).min() < 0 or (columns + dx).max() >= wide:
            raise ValueError(f"move by {dx}, {dy} leaves the drawing ({wide} x {high})")
        out[taken] = 0
        out[rows + dy, columns + dx] = cells[rows, columns]
        return out
    chosen = area & of_colours(cells, edit.get("only"))
    if edit.get("only") == [] or not chosen.any():
        raise ValueError(f"{verb}: no such cell in {what!r}")
    if verb == "erase":
        out[chosen] = 0
    elif verb == "fill":
        out[chosen] = (*colour_of(edit.get("color")), 255)
    elif edit.get("map"):
        for before, after in edit["map"].items():
            same = chosen & (cells[..., :3] == np.uint8(colour_of(before))).all(-1)
            if not same.any():
                raise ValueError(f"recolor: no cell of {before} in {what!r}")
            out[same] = (*colour_of(after), 255)
    elif edit.get("ramp"):
        ramp = np.array(sorted((colour_of(c) for c in edit["ramp"]), key=lambda c: float(brightness(np.array(c)))), np.uint8)
        light = brightness(cells[chosen])
        dark, bright = np.percentile(light, (4, 96))
        steps = np.clip((light - dark) / max(1.0, bright - dark), 0, 1) * (len(ramp) - 1)
        out[chosen] = np.concatenate([ramp[np.round(steps).astype(int)], np.full((len(light), 1), 255, np.uint8)], 1)
    else:
        raise ValueError('recolor needs "map" (colour to colour) or "ramp" (the new tones)')
    return out


def edited(cells: np.ndarray, plan: dict | list) -> tuple[np.ndarray, dict]:
    """The drawing after all edits, and what changed."""
    plan = {"edits": plan} if isinstance(plan, list) else plan
    if not isinstance(plan, dict) or not isinstance(plan.get("edits"), list) or not plan["edits"]:
        raise ValueError('the edits are {"edits": [...]} or a list')
    known = {hex_of(c) for c in np.unique(cells[cells[..., 3] > 0][:, :3], axis=0)}
    out, each = cells, []
    for number, edit in enumerate(plan["edits"]):
        try:
            after = one_edit(out, edit)
        except (TypeError, ValueError) as error:
            raise ValueError(f"edit {number}: {error}") from None
        each.append(int((after != out).any(-1).sum()))
        out = after
    changed = (out != cells).any(-1)
    for area in plan.get("keep") or ():
        broken = changed & inside(cells.shape, area)
        if broken.any():
            y, x = (int(v[0]) for v in np.nonzero(broken))
            raise ValueError(f"the edits change {int(broken.sum())} cells of {area!r}, which was to be kept (first at {x}, {y})")
    rows, columns = np.nonzero(changed)
    fresh = sorted({hex_of(c) for c in np.unique(out[out[..., 3] > 0][:, :3], axis=0)} - known) if (out[..., 3] > 0).any() else []
    facts = {"changed": int(changed.sum()), "each": each, "newColors": fresh,
             "box": [int(columns.min()), int(rows.min()), int(columns.max()) + 1, int(rows.max()) + 1] if rows.size else None}
    return out, facts


# ------------------------------------------------------------------ showing it
def load_cells(path: Path) -> np.ndarray:
    with Image.open(path) as opened:
        cells = np.array(opened.convert("RGBA"))
    part = (cells[..., 3] > 0) & (cells[..., 3] < 255)
    if part.any():
        raise ValueError(f"{path.name}: {int(part.sum())} cells are half transparent; this is not a pixel drawing")
    cells[cells[..., 3] == 0] = 0
    return cells


def enlarged(cells: np.ndarray, box: Sequence[int], zoom: int, step: int = 10) -> Image.Image:
    left, top, right, bottom = box
    part = Image.fromarray(cells[top:bottom, left:right], "RGBA").resize(((right - left) * zoom, (bottom - top) * zoom), Image.Resampling.NEAREST)
    room = 26
    page = Image.new("RGB", (part.width + room, part.height + 14), (24, 24, 28))
    page.paste(Image.new("RGB", part.size, PAPER), (room, 14))
    page.paste(part, (room, 14), part)
    pen = ImageDraw.Draw(page)
    for x in range(-(-left // step) * step, right, step):
        at = room + (x - left) * zoom
        pen.line([(at, 10), (at, page.height)], fill=(104, 112, 128))
        pen.text((at + 2, 0), str(x), fill=(255, 255, 255))
    for y in range(-(-top // step) * step, bottom, step):
        at = 14 + (y - top) * zoom
        pen.line([(room - 4, at), (page.width, at)], fill=(104, 112, 128))
        pen.text((1, at + 1), str(y), fill=(255, 255, 255))
    return page


def as_letters(cells: np.ndarray, box: Sequence[int]) -> tuple[str, dict[str, str]]:
    """The cells of a box as text, and which letter is which colour (the most frequent first)."""
    left, top, right, bottom = box
    part = cells[top:bottom, left:right]
    drawn = part[..., 3] > 0
    colours, counts = np.unique(part[drawn][:, :3], axis=0, return_counts=True)
    if len(colours) > len(LETTERS):
        raise ValueError(f"{len(colours)} colours in this part; show a smaller one (at most {len(LETTERS)} colours)")
    order = np.argsort(-counts, kind="stable")
    legend = {LETTERS[k]: hex_of(colours[i]) for k, i in enumerate(order)}
    letter = {value: key for key, value in legend.items()}
    lines = ["      " + "".join(str(x // 10 % 10) if x % 10 == 0 else " " for x in range(left, right)),
             "      " + "".join(str(x % 10) for x in range(left, right))]
    for y in range(top, bottom):
        lines.append(f"{y:5d} " + "".join(letter[hex_of(cells[y, x])] if cells[y, x, 3] else "." for x in range(left, right)))
    return "\n".join(lines) + "\n", legend


def cmd_show(o: argparse.Namespace) -> dict:
    cells = load_cells(o.input)
    high, wide = cells.shape[:2]
    left, top, right, bottom = o.box or (0, 0, wide, high)
    box = (max(0, left), max(0, top), min(wide, right), min(high, bottom))
    if box[0] >= box[2] or box[1] >= box[3]:
        raise ValueError(f"--box holds no cell of the drawing ({wide} x {high})")
    if max(box[2] - box[0], box[3] - box[1]) > LARGEST:
        raise ValueError(f"the drawing is {wide} x {high}; name a --box of at most {LARGEST} cells a side")
    text, legend = as_letters(cells, box)
    zoom = o.zoom or max(3, min(12, 1500 // max(box[2] - box[0], box[3] - box[1])))
    with forge_core.staged_output(o.output_dir, prefix=".pixel-edit-") as folder:
        enlarged(cells, box, zoom).save(folder / "part.png")
        (folder / "part.txt").write_text("\n".join(f"{letter} {colour}" for letter, colour in legend.items()) + "\n\n" + text, encoding="ascii")
    return {"status": "ok", "outputDir": o.output_dir.as_posix(), "size": [wide, high], "box": list(box), "colors": len(legend)}


def cmd_apply(o: argparse.Namespace) -> dict:
    cells = load_cells(o.input)
    try:
        plan = forge_core.read_json(o.edits)  # D28: UTF-8 with an optional BOM
    except json.JSONDecodeError as error:
        raise ValueError(f"{o.edits.name} is not JSON: {error}") from None
    after, facts = edited(cells, plan)
    name = o.input.stem + ".png"  # never the input's own format: WebP and JPEG would change every other cell
    with forge_core.staged_output(o.output_dir, prefix=".pixel-edit-") as folder:
        Image.fromarray(after, "RGBA").save(folder / name)
        high, wide = cells.shape[:2]
        if facts["box"]:
            left, top, right, bottom = facts["box"]
            box = (max(0, left - 12), max(0, top - 12), min(wide, right + 12), min(high, bottom + 12))
            zoom = max(2, min(10, 900 // max(box[2] - box[0], box[3] - box[1])))
            pair = [enlarged(part, box, zoom) for part in (cells, after)]
            page = Image.new("RGB", (pair[0].width * 2 + 8, pair[0].height), (24, 24, 28))
            page.paste(pair[0], (0, 0))
            page.paste(pair[1], (pair[0].width + 8, 0))
            page.save(folder / "before_after.png")
    warnings = []
    if not facts["changed"]:
        warnings.append("no cell changed")
    if facts["newColors"]:
        warnings.append(f"{len(facts['newColors'])} colours are new to this drawing: {', '.join(facts['newColors'][:6])}")
    for warning in warnings:
        print("warning: " + warning, file=sys.stderr)
    return {"status": "warn" if warnings else "ok", "outputDir": o.output_dir.as_posix(), "file": name, **facts}


def _box(text: str) -> tuple[int, int, int, int]:
    try:
        values = tuple(int(v) for v in text.split(","))
    except ValueError:
        values = ()
    if len(values) != 4:
        raise argparse.ArgumentTypeError("a box is LEFT,TOP,RIGHT,BOTTOM in cells")
    return values


def _cli(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="pixel_edit.py", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    show = commands.add_parser("show", help="a part of a drawing as letters, and enlarged with a ruler")
    show.add_argument("--box", type=_box, help="LEFT,TOP,RIGHT,BOTTOM in cells (default: all of it)")
    show.add_argument("--zoom", type=int, help="px a cell in the picture")
    apply = commands.add_parser("apply", help="change these cells and no others")
    apply.add_argument("--edits", type=Path, required=True, help="the JSON file with the edits")
    for sub in (show, apply):
        sub.add_argument("--input", type=Path, required=True, help="a pixel drawing, one pixel a cell")
        sub.add_argument("--output-dir", type=Path, required=True, help="a new folder")
    args = parser.parse_args(argv)
    result = {"show": cmd_show, "apply": cmd_apply}[args.command](args)
    print(json.dumps(result, ensure_ascii=True))
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    return forge_core.run_cli(_cli, argv)


if __name__ == "__main__":
    raise SystemExit(main())

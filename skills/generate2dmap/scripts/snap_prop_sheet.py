#!/usr/bin/env python3
"""Read the props of a generated pixel-art sheet back on their own grid: real 1x pixel props.

An image model asked for pixel art paints blocks that are not all one size, not always square and on no exact
grid, and it does not keep the block size a prompt or a reference asks for. Shrinking such a picture gives mud.
This tool reads every prop on the picture's own grid instead (forge_pixelgrid.snap_picture, the reading of a
pixel-look master), so a prop keeps the pixels the model drew; the grid is measured, never trusted:

  1. the sheet is cut into --rows x --cols cells (rounded edges: cells differ by at most 1 px) and each cell is
     read inside an inset of --inset px (default 6), on a flat key colour (--key, default magenta; auto measures
     it on the cell's border; a sheet with transparency is read over the key colour);
  2. the cell's block size is found (the FFT of its edge profiles and a comb, or the finest strong
     autocorrelation period when the FFT finds no clear peak), or given: --period PX for every cell,
     --period-for LABEL=PX for one; every block gives one colour, and the colours come down to --colors
     (default 48) by OKLab merging, closest pair first;
  3. a rare edge colour tinted by the key is taken off, islands of one or two pixels go, single holes are
     filled, and the prop is cropped to its pixels (one pixel a block: blocks that are not square are not
     corrected).

It writes a new --output-dir: <label>.png (the 1x prop), <label>-x4.png (4x nearest on a grey card),
contact-x4.png (every prop at 4x), sheet.png with boxes.json (every prop on one transparent 1x sheet, its box a
transparent pixel larger on every side: extract_prop_pack.py --input sheet.png --boxes-file boxes.json
--component-mode all --min-component-area 1 --component-padding 0 makes the prop pack) and snap.json (generate2dmap.prop_snap.v1: per prop its size, the block size measured, the grid finder, purity,
colours and fixes, and a QA envelope). Labels follow extract_prop_pack.py: row-major, comma-separated or one per
line in --labels-file; empty, skip or - skips a cell; a cell without a label becomes prop-<n>.

Success prints one ASCII JSON line; errors print "error: ..." and exit 1 (nothing is published); usage errors
exit 2; a sheet published with a cell that could not be read (QA status fail) exits 4.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
from pathlib import Path
from typing import Any, Sequence

import numpy as np
from PIL import Image, ImageDraw

_HERE = str(Path(__file__).resolve().parent)
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)
import forge_core  # noqa: E402  (this skill's vendored copies)
import forge_matte  # noqa: E402
import forge_pixelgrid as pg  # noqa: E402
import extract_prop_pack  # noqa: E402  (the label rules and the crop-box format of the prop pack, same skill)

SNAP_SCHEMA = "generate2dmap.prop_snap.v1"
TOOL = {"name": "snap_prop_sheet", "version": forge_core.FORGE_PACKAGE_VERSION}
RECORD_NAME = "snap.json"
SHEET_NAME = "sheet.png"
BOXES_NAME = "boxes.json"
CONTACT_NAME = "contact-x4.png"
KEYS = {"magenta": (255, 0, 255), "green": (0, 255, 0), "blue": (0, 0, 255)}
PREVIEW = 4                  # the zoom of every preview (nearest)
CARD = (70, 66, 80)          # the grey a preview stands on
CONTACT_WIDTH = 1900         # px a row of the contact sheet holds
SHEET_GAP = 4                # transparent px between the props of sheet.png
BOX_MARGIN = 1               # transparent px around a prop inside its box: the art never touches its box's edge
SHEET_WIDTH = 1024           # px a row of sheet.png holds (wider when one prop is wider)
SMALLEST_ISLAND = 3          # pixels: a group smaller than this that is not the prop goes
MIN_FIGURE = 16              # px of a cell that are not key: fewer is an empty cell (forge_pixelgrid's own floor)
MIN_READ = 8                 # px: the least width and height of a cell's read area
BLOCK_SPREAD = 0.15          # a prop whose block width or height is this far off the sheet's median was read on
                             # another grid (one game's 24 right reads: at most 0.081 off; its 4 misreads: 0.21 to 7.7)
SQUARE = 0.04                # blocks whose width and height differ by more than this share are not square
NOT_PROVEN = [
    "That each prop reads as the object asked for at game size: look at contact-x4.png.",
    "That a prop has the size planned for it: its size is the number of blocks the model drew, not a number the "
    "prompt asked for; put the props beside the hero (pixel_look.py lineup) before they are placed.",
    "That a cell holds one prop and nothing of its neighbours: a prop cut by the cell edge or a neighbour's part "
    "inside the cell is only flagged by edge_touch.",
    "That a prop keeps the proportions of its picture: one pixel a block, so blocks that are not square give a "
    "flatter or narrower prop (block_shape).",
]
METHOD = ("snap_prop_sheet v1 (shared forge_pixelgrid): the sheet cut into rounded grid cells, each read inside an "
          "inset on the flat key colour; snap_picture (the cell's block size from the FFT of its edge profiles and a "
          "comb, or the finest strong autocorrelation period, or a given period; every block one colour; OKLab "
          "closest-pair merging down to --colors); drop_key_tinted, remove_islands (smaller than 3 px) and "
          "fill_single_holes; cropped to the prop's pixels; nearest previews only for review")


class SnapError(ValueError):
    """A refused input: one "error: ..." line, nothing published."""


# --------------------------------------------------------------------------- options

def _period(text: str) -> float:
    try:
        value = float(text)
    except ValueError:
        value = math.nan
    if not (math.isfinite(value) and pg.PERIOD_MIN <= value <= pg.PERIOD_MAX):
        raise argparse.ArgumentTypeError(f"a block size in px, {pg.PERIOD_MIN} to {pg.PERIOD_MAX}")
    return value


def _period_for(text: str) -> tuple[str, float]:
    label, sep, value = text.rpartition("=")
    if not sep or not label.strip():
        raise argparse.ArgumentTypeError("use LABEL=PX, for example fence=6.3")
    return label.strip(), _period(value)


def _key_of(name: str) -> tuple[int, int, int] | None:
    return None if name == "auto" else KEYS[name]


# --------------------------------------------------------------------------- one cell

def figure_mask(cell: np.ndarray, key: np.ndarray) -> np.ndarray:
    """The pixels of a cell that are not the key colour (forge_pixelgrid's still-picture distance)."""
    return np.sqrt(((cell.astype(np.float32) - key.astype(np.float32)) ** 2).sum(axis=2)) >= pg.KEY_DISTANCE


def snap_cell(cell: np.ndarray, *, colors: int, key: tuple[int, int, int] | None, period: float | None) -> dict[str, Any]:
    """One cell's picture (RGB) -> {"status": "accepted", "sprite", ...} or {"status": "empty"}.

    Raises ValueError when the cell holds a figure that cannot be read."""
    measured = pg.measure_key(cell.astype(np.float32)) if key is None else np.asarray(key, np.float64)
    figure = figure_mask(cell, measured)
    if int(figure.sum()) < MIN_FIGURE:
        return {"status": "empty", "key": [int(round(v)) for v in measured]}
    touches = bool(figure[0].any() or figure[-1].any() or figure[:, 0].any() or figure[:, -1].any())
    snap = pg.snap_picture(cell, colors=colors, key=measured, period=period)
    sprite = snap["sprite"].copy()
    key_rgb = np.asarray(snap["key"], np.float64)
    tinted = int(pg.drop_key_tinted(sprite, key_rgb))
    islands = int(pg.remove_islands(sprite, smallest=SMALLEST_ISLAND))
    holes = int(pg.fill_single_holes(sprite))
    if not (sprite[..., 3] > 0).any():
        raise ValueError("nothing of the prop was left after the key and the islands were taken off")
    sprite = np.ascontiguousarray(pg.crop_to_figure(sprite))
    method = snap["method"]
    return {"status": "accepted", "sprite": sprite, "key": [int(v) for v in snap["key"]], "edge_touch": touches,
            "block_px": [float(v) for v in snap["cell"]], "period": [float(v) for v in snap["period"]],
            "finder": snap["finder"], "method": method, "purity": float(snap["purity"][method]),
            "fixes": {"key_tinted": tinted, "islands": islands, "holes": holes}}


# --------------------------------------------------------------------------- pictures

def card(sprite: np.ndarray, label: str | None = None) -> Image.Image:
    """The prop at 4x (nearest) on a grey card, with its label above it when given."""
    h, w = sprite.shape[:2]
    big = Image.fromarray(sprite, "RGBA").resize((w * PREVIEW, h * PREVIEW), Image.NEAREST)
    text = forge_core.ascii_text(label) if label else ""
    top = 22 if text else 8
    wide = math.ceil(ImageDraw.Draw(Image.new("RGBA", (1, 1))).textlength(text)) + 12 if text else 0
    page = Image.new("RGBA", (max(w * PREVIEW + 16, wide), h * PREVIEW + top + 8), (*CARD, 255))
    page.alpha_composite(big, (8, top))
    if text:
        ImageDraw.Draw(page).text((6, 4), text, fill=(255, 230, 160, 255))
    return page


def contact(cards: Sequence[Image.Image]) -> Image.Image:
    """Every card in reading order, rows of at most CONTACT_WIDTH px, on a dark ground."""
    rows: list[list[Image.Image]] = []
    line: list[Image.Image] = []
    width = 0
    for item in cards:
        if line and width + item.width > CONTACT_WIDTH:
            rows.append(line)
            line, width = [], 0
        line.append(item)
        width += item.width + 8
    if line:
        rows.append(line)
    page_w = max(sum(item.width + 8 for item in row) for row in rows)
    page_h = sum(max(item.height for item in row) + 8 for row in rows)
    page = Image.new("RGBA", (page_w, page_h), (30, 26, 36, 255))
    y = 0
    for row in rows:
        x = 0
        for item in row:
            page.alpha_composite(item, (x, y))
            x += item.width + 8
        y += max(item.height for item in row) + 8
    return page


def pack_sheet(sprites: Sequence[np.ndarray]) -> tuple[np.ndarray, list[list[int]]]:
    """Every prop on one transparent sheet, in rows (shelves) SHEET_GAP px apart: the sheet and each prop's box
    [x0, y0, x1, y1): its pixels and BOX_MARGIN transparent px around them, so no box overlaps another and no prop
    touches its box's edge."""
    limit = max(SHEET_WIDTH, max(s.shape[1] for s in sprites) + 2 * SHEET_GAP)
    places, x, y, shelf = [], SHEET_GAP, SHEET_GAP, 0
    for sprite in sprites:
        h, w = sprite.shape[:2]
        if x > SHEET_GAP and x + w + SHEET_GAP > limit:
            x, y, shelf = SHEET_GAP, y + shelf + SHEET_GAP, 0
        places.append((x, y))
        x += w + SHEET_GAP
        shelf = max(shelf, h)
    width = max(px + s.shape[1] for (px, _), s in zip(places, sprites)) + SHEET_GAP
    height = max(py + s.shape[0] for (_, py), s in zip(places, sprites)) + SHEET_GAP
    sheet = np.zeros((height, width, 4), np.uint8)
    boxes = []
    for (px, py), sprite in zip(places, sprites):
        h, w = sprite.shape[:2]
        sheet[py:py + h, px:px + w] = sprite
        boxes.append([px - BOX_MARGIN, py - BOX_MARGIN, px + w + BOX_MARGIN, py + h + BOX_MARGIN])
    return sheet, boxes


# --------------------------------------------------------------------------- QA

def block_off(item: dict[str, Any], median: Sequence[float]) -> float:
    """How far a prop's block width or height lies off the sheet's median, as a share (the larger of the two)."""
    return max(abs(item["block_px"][axis] / median[axis] - 1.0) for axis in (0, 1))


def checks_of(items: Sequence[dict[str, Any]]) -> list[dict[str, Any]]:
    read = [i for i in items if i["status"] == "accepted"]
    failed = [i["label"] for i in items if i["status"] == "failed"]
    empty = [i["label"] for i in items if i["status"] == "empty"]
    touching = [i["label"] for i in read if i["edge_touch"]]
    median = [float(np.median([i["block_px"][axis] for i in read])) for axis in (0, 1)] if read else [0.0, 0.0]
    off = [i["label"] for i in read if len(read) >= 3 and block_off(i, median) > BLOCK_SPREAD]
    weak = [i["label"] for i in read if i["finder"] == "autocorrelation"]
    shapes = {i["label"]: round(i["block_px"][0] / i["block_px"][1], 3) for i in read
              if abs(i["block_px"][0] / i["block_px"][1] - 1.0) > SQUARE}
    return [
        {"id": "snapped", "status": "fail" if failed else "pass", "value": len(failed), "threshold": 0,
         "failing": failed, "note": "every labelled cell that holds a figure was read on a grid"},
        {"id": "empty_cells", "status": "warn" if empty else "pass", "value": len(empty), "threshold": 0,
         "failing": empty, "note": "labelled cells with no figure on the key colour: skip them with -"},
        {"id": "edge_touch", "status": "warn" if touching else "pass", "value": len(touching), "threshold": 0,
         "failing": touching, "note": "a figure touches the edge of its read area: it may be cut off, or a "
                                       "neighbour reaches into the cell; regenerate with more margin"},
        {"id": "block_size", "status": "warn" if off else "pass",
         "value": {i["label"]: round(block_off(i, median), 3) for i in read}, "threshold": BLOCK_SPREAD,
         "failing": off, "median": [round(v, 3) for v in median],
         "note": "props drawn in one picture share one block size: a prop whose block width or height is more than "
                 "this share off the sheet's median was most likely read on another grid; look at it and give "
                 "--period-for LABEL=PX (needs three props or more)"},
        {"id": "finder", "status": "skipped", "value": weak, "threshold": None,
         "note": "props whose grid came from the autocorrelation (the FFT found no clear peak): look at these first"},
        {"id": "purity", "status": "skipped", "value": {i["label"]: round(i["purity"], 4) for i in read},
         "threshold": None, "note": "the share of a block's pixels that have the block's colour; a low one is a hint, "
                                    "not a verdict"},
        {"id": "block_shape", "status": "skipped", "value": shapes, "threshold": SQUARE,
         "note": "width / height of the blocks, where they are not square: one pixel a block, so the prop is that "
                 "much flatter (above 1) or narrower (below 1) than its picture"},
    ]


# --------------------------------------------------------------------------- the command

def cmd_snap(args: argparse.Namespace) -> dict[str, Any]:
    final = Path(args.output_dir)
    if os.path.lexists(final):
        raise SnapError(f"{final} exists already; name a new folder (nothing is ever replaced)")
    if args.labels and args.labels_file:
        raise SnapError("use --labels or --labels-file, not both")
    if args.rows < 1 or args.cols < 1:
        raise SnapError("--rows and --cols must be at least 1")
    if args.inset < 0:
        raise SnapError("--inset must be 0 or more")
    if not 2 <= args.colors <= 256:
        raise SnapError("--colors must be 2..256")
    image, info = forge_core.load_rgba(args.input)
    rgba = np.asarray(image).astype(np.float32)
    height, width = rgba.shape[:2]
    boxes = forge_core.rounded_grid_boxes(width, height, args.rows, args.cols)
    labels = extract_prop_pack.resolve_labels(extract_prop_pack.read_label_tokens(args), len(boxes))
    names = {label.slug: label.slug for label in labels if label.slug}
    names.update({label.display_name: label.slug for label in labels if label.slug})
    period_for: dict[str, float] = {}
    for name, value in args.period_for or ():
        if name not in names:
            raise SnapError(f"--period-for {name}: no cell has that label")
        period_for[names[name]] = value
    key = _key_of(args.key)
    alpha = rgba[..., 3:4] / 255.0
    ground = np.asarray(key or KEYS["magenta"], np.float32)
    rgb = np.clip(rgba[..., :3] * alpha + ground * (1.0 - alpha) + 0.5, 0, 255).astype(np.uint8)
    warnings: list[str] = []
    if key == KEYS["magenta"]:
        mended, restored = forge_matte.restore_key_ground(rgb)
        if restored:
            rgb = mended[..., :3]
            warnings.append(f"the ground is painted {restored['ground_hex']}, not #FF00FF; it got its pure key back")
    if (rgba[..., 3] < 255).any():
        warnings.append("the sheet has transparent pixels; they are read over the key colour")
    items: list[dict[str, Any]] = []
    sprites: dict[str, np.ndarray] = {}
    for index, (box, label) in enumerate(zip(boxes, labels)):
        if not label.slug:
            continue
        x0, y0, x1, y1 = box
        read = [x0 + args.inset, y0 + args.inset, x1 - args.inset, y1 - args.inset]
        if read[2] - read[0] < MIN_READ or read[3] - read[1] < MIN_READ:
            raise SnapError(f"--inset {args.inset} leaves no room in the {x1 - x0}x{y1 - y0} px cells")
        given = period_for.get(label.slug, args.period)
        item: dict[str, Any] = {"label": label.slug, "display_name": label.display_name, "cell": index,
                                "cell_box": list(box), "read_box": read, "period_given": given}
        try:
            result = snap_cell(rgb[read[1]:read[3], read[0]:read[2]], colors=args.colors, key=key, period=given)
        except ValueError as error:
            item.update(status="failed", error=forge_core.ascii_text(str(error)))
            items.append(item)
            continue
        item["status"] = result.pop("status")
        item["key"] = result.pop("key")
        if item["status"] == "accepted":
            sprite = result.pop("sprite")
            sprites[label.slug] = sprite
            palette = pg.palette_of(sprite)
            item.update(size=[int(sprite.shape[1]), int(sprite.shape[0])], colours=int(len(palette)), **result)
        items.append(item)
    accepted = [item for item in items if item["status"] == "accepted"]
    if not accepted:
        raise SnapError("no prop was read: every labelled cell is empty or failed "
                        + str({item["label"]: item.get("error", "empty") for item in items}))
    checks = checks_of(items)
    for check in checks:
        if check["status"] in ("warn", "fail"):
            warnings.append(f"{check['id']}: {', '.join(check['failing'])}")
    status = "fail" if any(c["status"] == "fail" for c in checks) else "needs-visual-review"
    sheet, sheet_boxes = pack_sheet([sprites[item["label"]] for item in accepted])
    with forge_core.staged_output(final) as stage:
        cards = []
        for item, box in zip(accepted, sheet_boxes):
            sprite = sprites[item["label"]]
            forge_core.save_png(sprite, stage / f"{item['label']}.png")
            forge_core.save_png(card(sprite), stage / f"{item['label']}-x{PREVIEW}.png")
            cards.append(card(sprite, f"{item['label']} {item['size'][0]}x{item['size'][1]} "
                                      f"block {item['block_px'][0]:.2f}x{item['block_px'][1]:.2f}"))
            item["image"] = forge_core.file_ref(stage / f"{item['label']}.png", stage)
            item["sheet_box"] = box
        forge_core.save_png(contact(cards), stage / CONTACT_NAME)
        forge_core.save_png(sheet, stage / SHEET_NAME)
        crop_items = []
        for item in accepted:
            entry = {"id": item["label"], "box": item["sheet_box"]}
            if item["display_name"] != item["label"]:
                entry["display_name"] = item["display_name"]
            crop_items.append(entry)
        forge_core.write_json(stage / BOXES_NAME, {"schema": extract_prop_pack.CROP_BOXES_SCHEMA, "items": crop_items})
        outputs = [item["image"] for item in accepted] + [forge_core.file_ref(stage / name, stage)
                                                          for name in (SHEET_NAME, BOXES_NAME, CONTACT_NAME)]
        source = forge_core.file_ref(args.input, final, sha256=info["sha256"])
        record = {
            "schema": SNAP_SCHEMA, "tool": dict(TOOL),
            "source": {**source, "size": [int(width), int(height)]},
            "grid": {"rows": args.rows, "cols": args.cols, "rounding": "nearest"},
            "inset": args.inset, "colors": args.colors, "key": args.key,
            "period": args.period, "period_for": period_for,
            "items": items,
            "sheet": outputs[-3], "boxes": outputs[-2], "contact": outputs[-1],
            "engine": {"sampling": "nearest", "pixelArt": True,
                       "note": "draw the props with nearest sampling at whole-number zoom; make the prop pack with "
                               "extract_prop_pack.py --input sheet.png --boxes-file boxes.json --component-mode all "
                               "--min-component-area 1 --component-padding 0"},
            "warnings": warnings,
            "qa": {"status": status, "method": METHOD, "notProven": NOT_PROVEN, "checks": checks,
                   "inputs": [source], "outputs": outputs, "tool": dict(TOOL)},
        }
        forge_core.write_json(stage / RECORD_NAME, record)
    final = final.resolve()
    return {"status": status, "output": str(final), "metadata": str(final / RECORD_NAME),
            "sheet": str(final / SHEET_NAME), "boxes": str(final / BOXES_NAME), "contact": str(final / CONTACT_NAME),
            "props": {item["label"]: item["size"] for item in accepted},
            "failed": [item["label"] for item in items if item["status"] == "failed"],
            "empty": [item["label"] for item in items if item["status"] == "empty"],
            "_warnings": warnings}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="snap_prop_sheet.py", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--input", type=Path, required=True,
                        help="the generated sheet: props drawn as pixel art, one a cell, on a flat key colour")
    parser.add_argument("--rows", type=int, required=True, help="rows of cells")
    parser.add_argument("--cols", type=int, required=True, help="columns of cells")
    parser.add_argument("--labels", help="comma-separated labels in row-major order; empty, skip or - skips a cell")
    parser.add_argument("--labels-file", type=Path, help="UTF-8 labels, one per line; # starts a comment")
    parser.add_argument("--output-dir", "--out-dir", type=Path, required=True, help="new folder (must not exist)")
    parser.add_argument("--inset", type=int, default=6, help="px of every cell edge that are not read (default 6)")
    parser.add_argument("--colors", type=int, default=48, help="the most colours a prop keeps (default 48)")
    parser.add_argument("--key", default="magenta", choices=["auto", *KEYS],
                        help="the flat ground colour (default magenta; auto: measured on each cell's border)")
    parser.add_argument("--period", type=_period, help="one block size in px for every cell (default: measured)")
    parser.add_argument("--period-for", type=_period_for, action="append", metavar="LABEL=PX",
                        help="the block size of one cell, measured on the picture where the reading is wrong; repeat")
    return parser


def _cli(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    summary = cmd_snap(args)
    for warning in summary.pop("_warnings"):
        print(f"warning: {forge_core.ascii_text(warning)}", file=sys.stderr)
    print(json.dumps(summary, ensure_ascii=True))
    return forge_core.EXIT_PUBLISHED_FAIL if summary["status"] == "fail" else 0


def main(argv: Sequence[str] | None = None) -> int:
    """The CLI under forge_core.run_cli (D26, D27)."""
    return forge_core.run_cli(_cli, argv)


if __name__ == "__main__":
    raise SystemExit(main())

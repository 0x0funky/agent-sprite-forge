"""CLI tests for skills/generate2dmap/scripts/snap_prop_sheet.py: props drawn as pixel art on one generated sheet,
read back on each picture's own grid, then made a prop pack by extract_prop_pack.py. A synthetic sheet only
(forge_pixel_fixtures' toy sprites painted as an image model paints pixel art: blocks of a fractional size, one
pair of them not square, soft block edges, on the key colour); nothing is generated."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from PIL import Image

from forge_pixel_fixtures import KEY, toy_sprite
from forge_testutils import assert_cli_help, assert_valid_contract, load_script, run_cli, script_path

TOOL = script_path("generate2dmap", "snap_prop_sheet")
PACK = script_path("generate2dmap", "extract_prop_pack")
LOOK = script_path("generate2dsprite", "pixel_look")
snap = load_script("generate2dmap", "snap_prop_sheet")

CELL = (400, 340)                                   # (width, height) of one cell of the sheet
# label -> sprite size (columns, rows), block width and height in px: about 6 px, as one game's sheets came back
# (blocks of 5 to 7 px, some up to a fifth off square)
PROPS = {"tree": ((24, 36), 6.4, 6.4), "bush": ((48, 30), 6.0, 5.6), "lantern": ((16, 24), 6.3, 6.3),
         "rock": ((20, 30), 6.6, 6.6)}


def painted(sprite: np.ndarray, block_w: float, block_h: float, margin: int = 30) -> np.ndarray:
    """``sprite`` painted on blocks of a fractional size (6.4 px: blocks of 6 and 7 px) with soft edges, on KEY."""
    xs = np.round(margin + np.arange(sprite.shape[1] + 1) * block_w).astype(int)
    ys = np.round(margin + np.arange(sprite.shape[0] + 1) * block_h).astype(int)
    picture = np.empty((ys[-1] + margin, xs[-1] + margin, 3), dtype=np.float64)
    picture[...] = KEY
    for row in range(sprite.shape[0]):
        for col in range(sprite.shape[1]):
            if sprite[row, col, 3]:
                picture[ys[row]:ys[row + 1], xs[col]:xs[col + 1]] = sprite[row, col, :3]
    padded = np.pad(picture, ((1, 1), (1, 1), (0, 0)), mode="edge")
    picture = sum(padded[dy:dy + picture.shape[0], dx:dx + picture.shape[1]] for dy in range(3) for dx in range(3)) / 9.0
    return np.clip(picture + 0.5, 0, 255).astype(np.uint8)


def sheet(path: Path, layout: list[str | None], cols: int = 3) -> Path:
    """One cell a prop of PROPS (row-major), "slab" a flat block with no grid inside it, None an empty cell."""
    rows = (len(layout) + cols - 1) // cols
    picture = np.empty((rows * CELL[1], cols * CELL[0], 3), dtype=np.uint8)
    picture[...] = KEY
    for index, name in enumerate(layout):
        x0, y0 = (index % cols) * CELL[0], (index // cols) * CELL[1]
        if name == "slab":
            picture[y0 + 120:y0 + 220, x0 + 140:x0 + 260] = (90, 140, 60)
        elif name is not None:
            size, block_w, block_h = PROPS[name]
            art = painted(toy_sprite(*size), block_w, block_h)
            top, left = y0 + (CELL[1] - art.shape[0]) // 2, x0 + (CELL[0] - art.shape[1]) // 2
            picture[top:top + art.shape[0], left:left + art.shape[1]] = art
    Image.fromarray(picture, "RGB").save(path)
    return path


def rgba(path) -> np.ndarray:
    return np.asarray(Image.open(path).convert("RGBA"))


def record(path) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def ran(*args, code: int = 0, tool: Path = TOOL) -> tuple[dict, str]:
    result = run_cli([tool, *map(str, args)], "cp1252")
    assert result.returncode == code, (result.stdout, result.stderr)
    lines = result.stdout.strip().splitlines()
    assert len(lines) == 1 and lines[0].isascii()
    return json.loads(lines[0]), result.stderr


def refused(*args, code: int = 1) -> str:
    result = run_cli([TOOL, *map(str, args)], "cp1252")
    assert result.returncode == code, (result.stdout, result.stderr)
    assert result.stdout == ""
    return result.stderr.strip().splitlines()[-1]


def test_help_is_ascii_on_narrow_consoles():
    assert_cli_help("generate2dmap", "snap_prop_sheet")


def test_every_prop_comes_back_pixel_for_pixel_and_makes_a_prop_pack(tmp_path):
    source = sheet(tmp_path / "props.png", ["tree", "bush", None, "lantern", "rock", None])
    out = tmp_path / "snap"
    summary, stderr = ran("--input", source, "--rows", 2, "--cols", 3, "--labels", "tree,bush,-,lantern,rock,well",
                          "--output-dir", out)
    assert summary["status"] == "needs-visual-review" and summary["failed"] == [] and summary["empty"] == ["well"]
    assert "warning: empty_cells: well" in stderr
    for label, (size, _, _) in PROPS.items():
        assert np.array_equal(rgba(out / f"{label}.png"), toy_sprite(*size)), label   # one pixel a block, exactly
        assert summary["props"][label] == list(size)
        assert Image.open(out / f"{label}-x4.png").height == size[1] * 4 + 16
    snapped = record(out / "snap.json")
    assert_valid_contract(snapped, "map", "prop_snap_v1", skill="generate2dmap")
    assert snapped["schema"] == snap.SNAP_SCHEMA and snapped["source"]["path"] == "../props.png"
    assert snapped["tool"] == snapped["qa"]["tool"] == {"name": "snap_prop_sheet", "version": "1.0.0"}  # D29
    items = {item["label"]: item for item in snapped["items"]}
    assert set(items) == {*PROPS, "well"} and items["well"]["status"] == "empty"            # the skipped cell is no item
    for label, (_, block_w, block_h) in PROPS.items():
        assert items[label]["finder"] == "fft" and abs(items[label]["block_px"][0] - block_w) < 0.05
        assert abs(items[label]["block_px"][1] - block_h) < 0.05
    checks = {check["id"]: check for check in snapped["qa"]["checks"]}
    assert checks["snapped"]["status"] == "pass" and checks["block_size"]["status"] == "pass"
    assert set(checks["block_shape"]["value"]) == {"bush"}                                  # 6.0 x 5.6 blocks
    assert snapped["qa"]["status"] == "needs-visual-review" and snapped["engine"]["sampling"] == "nearest"
    ran("--input", source, "--rows", 2, "--cols", 3, "--labels", "tree,bush,-,lantern,rock,well", "--output-dir",
        tmp_path / "again")
    assert (tmp_path / "again" / "snap.json").read_bytes() == (out / "snap.json").read_bytes()   # the same bytes
    # the one 1x sheet and its boxes are the prop pack's input, every prop exactly as snapped
    pack, _ = ran("--input", out / "sheet.png", "--boxes-file", out / "boxes.json", "--component-mode", "all",
                  "--min-component-area", "1", "--component-padding", "0", "--output-dir", tmp_path / "pack", tool=PACK)
    assert pack["accepted"] == 4 and pack["qa"] == "pass"
    manifest = record(tmp_path / "pack" / "prop-pack.json")
    for item in manifest["accepted"]:
        assert np.array_equal(rgba(tmp_path / "pack" / item["image"]), rgba(out / f"{item['label']}.png"))
    # and the props stand beside a figure on one ground line
    lineup, _ = ran("lineup", "--master", out / "tree.png", "--item", out / "rock.png", "--item", out / "bush.png",
                    "--output-dir", tmp_path / "lineup", tool=LOOK)
    assert Path(lineup["picture"]).is_file()


def test_a_given_block_size_and_a_cell_read_on_another_grid(tmp_path):
    source = sheet(tmp_path / "props.png", ["tree", "bush", "lantern", "slab"], cols=2)
    out = tmp_path / "snap"
    summary, stderr = ran("--input", source, "--rows", 2, "--cols", 2, "--labels", "tree,bush,lantern,slab",
                          "--period-for", "lantern=6.3", "--output-dir", out)
    assert summary["status"] == "needs-visual-review" and "warning: block_size: slab" in stderr
    snapped = record(out / "snap.json")
    items = {item["label"]: item for item in snapped["items"]}
    assert items["lantern"]["finder"] == "given" and items["lantern"]["period_given"] == 6.3
    assert np.array_equal(rgba(out / "lantern.png"), toy_sprite(16, 24))
    check = next(c for c in snapped["qa"]["checks"] if c["id"] == "block_size")
    assert check["status"] == "warn" and check["failing"] == ["slab"]       # a flat block has no grid of 6 px inside it
    assert snapped["period_for"] == {"lantern": 6.3}


def test_a_cell_that_cannot_be_read_is_published_as_a_failure(tmp_path, monkeypatch, capsys):
    source = sheet(tmp_path / "props.png", ["tree", "bush", "lantern", "rock"], cols=2)
    real = snap.pg.snap_picture
    calls = []

    def flaky(cell, **options):
        calls.append(1)
        if len(calls) == 2:
            raise ValueError("no pixel grid was found in the picture")
        return real(cell, **options)

    monkeypatch.setattr(snap.pg, "snap_picture", flaky)
    code = snap.main(["--input", str(source), "--rows", "2", "--cols", "2", "--labels", "tree,bush,lantern,rock",
                      "--output-dir", str(tmp_path / "snap")])
    assert code == 4
    summary = json.loads(capsys.readouterr().out.strip().splitlines()[-1])
    assert summary["status"] == "fail" and summary["failed"] == ["bush"]
    snapped = record(tmp_path / "snap" / "snap.json")
    assert_valid_contract(snapped, "map", "prop_snap_v1", skill="generate2dmap")
    bush = next(item for item in snapped["items"] if item["label"] == "bush")
    assert bush["status"] == "failed" and "no pixel grid" in bush["error"] and not (tmp_path / "snap" / "bush.png").exists()
    assert snapped["qa"]["status"] == "fail" and len(json.loads((tmp_path / "snap" / "boxes.json").read_text())["items"]) == 3


def test_refusals_publish_nothing(tmp_path):
    source = sheet(tmp_path / "props.png", ["tree", None], cols=2)
    base = ["--input", source, "--rows", 1, "--cols", 2]
    (tmp_path / "taken").mkdir()
    assert "exists already" in refused(*base, "--labels", "tree,-", "--output-dir", tmp_path / "taken")
    assert "no cell has that label" in refused(*base, "--labels", "tree,-", "--period-for", "pine=6",
                                               "--output-dir", tmp_path / "a1")
    assert "no prop was read" in refused(*base, "--labels=-,well", "--output-dir", tmp_path / "a2")
    assert "labels for 2 cells" in refused(*base, "--labels", "tree,rock,well", "--output-dir", tmp_path / "a3")
    assert "--inset" in refused(*base, "--inset", "200", "--output-dir", tmp_path / "a4")
    refused(*base, "--period-for", "tree", "--output-dir", tmp_path / "a5", code=2)            # LABEL=PX
    refused(*base, "--period", "1", "--output-dir", tmp_path / "a6", code=2)                   # 3 to 80 px
    refused(*base, "--key", "orange", "--output-dir", tmp_path / "a7", code=2)
    assert not any((tmp_path / name).exists() for name in ("a1", "a2", "a3", "a4", "a5", "a6", "a7"))
    assert not [p for p in tmp_path.iterdir() if ".stage-" in p.name]

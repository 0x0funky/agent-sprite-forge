"""CLI tests for pixel_look.py ask-redraw / redraw (the first master at a planned height, from an approved design) and
for the cells of 7 px beside a wide ruler. Synthetic pictures only (forge_pixel_fixtures); nothing is generated. The
ruler itself is made by video2dsprite's finish_frames.py, as in a real run."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from PIL import Image

from forge_pixel_fixtures import KEY, LINE, lattice_picture, on_canvas, toy_sprite
from forge_testutils import load_script, run_cli, script_path

TOOL = script_path("generate2dsprite", "pixel_look")
look = load_script("generate2dsprite", "pixel_look")


def ok(*args) -> dict:
    result = run_cli([TOOL, *map(str, args)])
    assert result.returncode == 0, result.stderr
    lines = result.stdout.strip().splitlines()
    assert len(lines) == 1 and lines[0].isascii() and result.stderr == ""
    return json.loads(lines[0])


def fails(*args, code: int = 1) -> str:
    result = run_cli([TOOL, *map(str, args)])
    assert result.returncode == code, (result.stdout, result.stderr)
    assert result.stdout == ""
    return result.stderr.strip().splitlines()[-1]


def rgba(path) -> np.ndarray:
    return np.asarray(Image.open(path).convert("RGBA"))


def record(path) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def design(path: Path, width: int = 16, height: int = 24, scale: int = 20) -> Path:
    """A flat cut-out like master_still's master_rgba.png: the toy figure enlarged, transparent around it."""
    big = np.repeat(np.repeat(toy_sprite(width, height), scale, axis=0), scale, axis=1)
    margin = 2 * scale
    canvas = np.zeros((big.shape[0] + 2 * margin, big.shape[1] + 2 * margin, 4), dtype=np.uint8)
    canvas[margin:margin + big.shape[0], margin:margin + big.shape[1]] = big
    Image.fromarray(canvas, "RGBA").save(path)
    return path


def master_still_folder(folder: Path, recap: str) -> Path:
    """What master_still approve writes, as far as ask-redraw reads it: master.json, the cut-out and the opaque still."""
    folder.mkdir()
    cut = design(folder / "master_rgba.png")
    figure = Image.open(cut).convert("RGBA")
    still = Image.new("RGBA", figure.size, (*KEY, 255))
    still.alpha_composite(figure)
    still.convert("RGB").save(folder / "master.png")
    (folder / "master.json").write_text(json.dumps({
        "schema": "generate2dsprite.master.v1", "identity_recap": recap,
        "files": {"master": {"path": "master.png"}, "cutout": {"path": "master_rgba.png"}}}), encoding="utf-8")
    return folder


def test_ask_redraw_makes_the_ruler_at_the_planned_height_and_asks_for_the_same_character(tmp_path):
    out = tmp_path / "ask"
    result = ok("ask-redraw", "--design", design(tmp_path / "squire.png"), "--height", 24, "--subject",
                "a squire in a teal tunic", "--output-dir", out)
    request = record(out / "request.json")
    ruler = rgba(out / "master.png")
    assert request["kind"] == "redraw" and request["sameHeight"] is True and request["references"] == ["reference.png", "design.png"]
    assert abs(ruler.shape[0] - 24) <= 1 and request["ruler"]["finish"] == "hibit" and request["ruler"]["lowered"] == []
    assert request["ruler"]["heightMade"] == ruler.shape[0] == result["heightMade"] and result["heightAsked"] == 24
    assert result["lowered"] is False and result["cell"] == request["cell"] >= 8
    assert request["line"] == look._hex(look.pg.outline_colour(look._sprite(out / "master.png")))
    assert (out / "ruler" / "finish.json").is_file() and (out / "ruler" / "frames" / "0000.png").is_file()
    shown = np.asarray(Image.open(out / "design.png"))
    assert shown.ndim == 3 and shown.shape[2] == 3 and tuple(shown[0, 0]) == look.GREY       # a cut-out is shown on grey
    text = (out / "prompt.txt").read_text(encoding="utf-8")
    # the cast's own prompt: the face and the details are drawn from the design (SECOND image), not copied from the ruler
    assert "The SECOND image is a picture of another character of the same game: a squire in a teal tunic." in text
    assert "add a SECOND figure: the character of the SECOND image" in text and "once more" not in text
    assert "It is exactly as tall as the first figure" in text and "Pose: exactly the pose of the first figure" in text
    assert text == look.cast_prompt("a squire in a teal tunic", look.REDRAW_POSE, None, request["cell"], request["key"])
    # eyes of whole pixels, right after "not more detailed", in the words that were tested
    assert text.count(look.EYES) == 1 and "It is not more detailed than the first figure. The face reads at this size" in text
    assert "each eye is one or two whole pixels of the grid" in text and "never a dot or a line smaller than one pixel." in text
    assert look.FACE not in text                                # cells over 7 px keep the prompt as it was
    assert "pixel_look.py redraw" in request["next"] and "--reference design.png" in request["next"]


def test_ask_redraw_takes_the_pixel_finish_and_one_line_colour_for_a_cast(tmp_path):
    out = tmp_path / "ask"
    ok("ask-redraw", "--design", design(tmp_path / "squire.png"), "--height", 24, "--ruler", "pixel", "--line", "#123456",
       "--subject", "a squire", "--output-dir", out)
    request = record(out / "request.json")
    ruler = look._sprite(out / "master.png")
    assert request["ruler"]["finish"] == "pixel" and request["line"] == "#123456"
    assert look.pg.outline_colour(ruler) == (0x12, 0x34, 0x56)
    hibit = tmp_path / "ask-hibit"                              # the hibit finish draws the given line colour itself
    ok("ask-redraw", "--design", tmp_path / "squire.png", "--height", 24, "--line", "#123456", "--subject", "a squire",
       "--output-dir", hibit)
    assert record(hibit / "request.json")["line"] == "#123456"
    assert look.pg.outline_colour(look._sprite(hibit / "master.png")) == (0x12, 0x34, 0x56)


def test_a_look_without_an_outline_gets_a_ruler_without_one(tmp_path):
    made = {}
    for edge in ("rule", "drawn"):
        ok("ask-redraw", "--design", design(tmp_path / "squire.png"), "--height", 24, "--outline", edge, "--subject", "a squire", "--output-dir", tmp_path / edge)
        assert record(tmp_path / edge / "request.json")["outline"] == edge
        made[edge] = look._sprite(tmp_path / edge / "master.png")
    colours = {edge: {tuple(int(v) for v in cell[:3]) for cell in ruler[ruler[..., 3] > 0]} for edge, ruler in made.items()}
    assert len(made["drawn"]) == len(made["rule"]) == 24 and len(colours["rule"] - colours["drawn"]) >= 1                     # the line, and nothing in its place
    rim = made["drawn"][..., 3] > 0
    rim &= ~(np.roll(rim, 1, 0) & np.roll(rim, -1, 0) & np.roll(rim, 1, 1) & np.roll(rim, -1, 1))
    own = {tuple(cell) for cell in toy_sprite()[0][toy_sprite()[0][:, 3] > 0][:, :3].tolist()}
    assert {tuple(cell) for cell in made["drawn"][rim][:, :3].tolist()} == own                                                # the edge is the design's own


def test_ask_redraw_lowers_a_ruler_too_wide_for_the_picture_and_says_so(tmp_path):
    out = tmp_path / "ask"
    result = ok("ask-redraw", "--design", design(tmp_path / "wide.png", 48, 24, 16), "--height", 60, "--subject", "a long beast",
                "--output-dir", out)
    request = record(out / "request.json")
    w, h = request["master"]["size"]
    assert result["lowered"] is True and request["ruler"]["lowered"] and request["ruler"]["heightMade"] == h < 60
    assert request["cell"] == look.RULER_MIN_CELL and look._room_beside(w, h, request["cell"])
    assert request["ruler"]["lowered"][0]["from"] == 60 and request["ruler"]["lowered"][-1]["to"] >= h - 1
    text = (out / "prompt.txt").read_text(encoding="utf-8")    # the smallest cells ask for a face of whole flat pixels
    assert text.count(look.FACE) == 1 and look.EYES + " " + look.FACE in text


def test_ask_redraw_reads_master_stills_folder_and_its_identity_recap(tmp_path):
    folder = master_still_folder(tmp_path / "master", "a squire in a teal tunic")
    out = tmp_path / "ask"
    ok("ask-redraw", "--design", folder, "--height", 24, "--output-dir", out)
    assert "of the same game: a squire in a teal tunic." in (out / "prompt.txt").read_text(encoding="utf-8")
    assert (out / "design.png").read_bytes() == (folder / "master.png").read_bytes()      # the still the user accepted
    assert record(out / "request.json")["design"]["path"] == str(folder)


def test_redraw_reads_the_same_character_beside_its_ruler(tmp_path):
    out = tmp_path / "ask"
    ok("ask-redraw", "--design", design(tmp_path / "squire.png"), "--height", 24, "--subject", "a squire", "--output-dir", out)
    request = record(out / "request.json")
    ruler = look._sprite(out / "master.png")
    cell, at = request["cell"], request["masterAt"]
    size = (1536 // cell, 1024 // cell)
    again = ruler.copy()                                        # the same character, one cell of the face drawn again
    inside = np.argwhere((again[..., 3] > 0) & (again[..., :3] != np.asarray(look._rgb(request["line"]))).any(axis=2))
    j, i = inside[len(inside) // 3]
    again[j, i, :3] = (250, 250, 250)
    drawn = lattice_picture(on_canvas(ruler, size, tuple(at)), cell, (1536, 1024), shift=(3, -2)).astype(np.int32)
    beside = lattice_picture(on_canvas(again, size, (size[0] // 2 + 4, at[1])), cell, (1536, 1024), shift=(3 + cell // 2, -2))
    drawn[:, 768:] = beside[:, 768:]
    source = tmp_path / "generated.png"
    Image.fromarray(drawn.astype(np.uint8), "RGB").save(source)
    made = tmp_path / "squire"
    done = ok("redraw", "--image", source, "--request", out, "--name", "squire", "--output-dir", made)
    assert done["size"] == [int(ruler.shape[1]), int(ruler.shape[0])] and done["warnings"] == []
    assert done["heightRows"] == done["masterHeightRows"] and done["rulerEqualShare"] == 1.0 and done["outlineClosed"] is True
    assert (rgba(made / "squire.png") == again).all()
    info = record(made / "squire.json")
    assert info["kind"] == "master" and info["read"]["method"] == "redrawn beside its ruler" and info["ruler"]["finish"] == "hibit"
    assert sorted(p.name for p in made.iterdir()) == ["squire-grounds.png", "squire-how.png", "squire-review.png", "squire.json",
                                                      "squire.png"]
    assert "not the request of ask-cast" in fails("cast", "--image", source, "--request", out, "--output-dir", tmp_path / "c1")
    assert not (tmp_path / "c1").exists()


def test_ask_cast_stands_a_wide_master_on_cells_of_7_px(tmp_path):
    who = tmp_path / "design.png"
    Image.new("RGB", (64, 64), (60, 200, 190)).save(who)
    wide = tmp_path / "wide.png"
    Image.fromarray(toy_sprite(100, 60), "RGBA").save(wide)
    asked = ok("ask-cast", "--master", wide, "--who", who, "--subject", "x", "--output-dir", tmp_path / "ask-wide")
    assert asked["cell"] == 7 and look._room_beside(100, 60, 7) and not look._room_beside(100, 60, 8)
    assert look.FACE in (tmp_path / "ask-wide" / "prompt.txt").read_text(encoding="utf-8")
    narrow = tmp_path / "narrow.png"
    Image.fromarray(toy_sprite(66, 52), "RGBA").save(narrow)          # one that fits at 8 px keeps 8 px
    assert ok("ask-cast", "--master", narrow, "--who", who, "--subject", "x", "--output-dir", tmp_path / "ask-narrow")["cell"] == 8
    assert look.FACE not in (tmp_path / "ask-narrow" / "prompt.txt").read_text(encoding="utf-8")
    assert "the least is 7" in fails("ask-cast", "--master", wide, "--who", who, "--subject", "x", "--cell", 6, "--output-dir",
                                     tmp_path / "c1")
    assert not (tmp_path / "c1").exists()


def test_ask_redraw_refusals(tmp_path):
    good = design(tmp_path / "squire.png")
    opaque = tmp_path / "opaque.png"
    Image.new("RGB", (200, 300), (120, 80, 60)).save(opaque)
    other = tmp_path / "other.json"
    other.write_text(json.dumps({"schema": "something.else"}), encoding="utf-8")
    assert "does not exist" in fails("ask-redraw", "--design", tmp_path / "none.png", "--height", 24, "--subject", "x",
                                     "--output-dir", tmp_path / "c1")
    assert "must be a cut-out" in fails("ask-redraw", "--design", opaque, "--height", 24, "--subject", "x", "--output-dir",
                                        tmp_path / "c2")
    assert "is not master_still's master.json" in fails("ask-redraw", "--design", other, "--height", 24, "--subject", "x",
                                                         "--output-dir", tmp_path / "c3")
    assert "at least 8 rows" in fails("ask-redraw", "--design", good, "--height", 5, "--subject", "x", "--output-dir",
                                      tmp_path / "c4")
    assert "give --subject" in fails("ask-redraw", "--design", good, "--height", 24, "--output-dir", tmp_path / "c5")
    assert "#rrggbb" in fails("ask-redraw", "--design", good, "--height", 24, "--subject", "x", "--line", "navy",
                              "--output-dir", tmp_path / "c6", code=2)
    assert not any((tmp_path / f"c{n}").exists() for n in range(1, 7))

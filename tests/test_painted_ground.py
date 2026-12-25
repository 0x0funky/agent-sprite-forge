"""A ground painted in another pink than asked for (1.0.1).

Image models asked for flat #FF00FF sometimes paint a darker or redder ground. Every tool that keys a still on
magenta takes such a ground out, the figure keeps its own reds and pinks, and a picture that was keyed rightly
before keeps its bytes. All figures are drawn here; nothing is generated.
"""
from __future__ import annotations

import contextlib
import io
import json

import numpy as np
import pytest
from PIL import Image, ImageDraw

from forge_testutils import assert_valid_contract, load_script

SPRITE = load_script("generate2dsprite", "generate2dsprite")
fm = SPRITE.forge_matte

PURE = (255, 0, 255)
FAR = [(181, 33, 115), (189, 20, 73), (173, 36, 112)]           # farther from #FF00FF than the old keys reach
NEARER = (208, 32, 137)                                         # its border still tells the soft key what to take
INK, STEEL, SKIN, HAIR = (24, 22, 34), (84, 104, 132), (222, 172, 132), (142, 72, 60)
LIKE_NEARER = (216, 70, 152)                                     # 42 away: a jacket of the kind of pink such a ground has


def figure(ground, jacket=STEEL, gap=None, size=160):
    """A figure with a hand on its hip (a closed gap), soft edges and a little noise on a flat ground.
    -> the picture (RGB) and three masks: surely figure, surely the ground around it, surely the gap."""
    many = 4
    page = Image.new("RGB", (size * many, size * many), ground)
    label = Image.new("RGB", page.size, (0, 0, 0))                       # red: figure, green: the gap
    draw, mark = ImageDraw.Draw(page), ImageDraw.Draw(label)

    def shape(kind, box, colour, where=(255, 0, 0), line=2):
        box = [v * many for v in box]
        getattr(draw, kind)(box, fill=colour, outline=INK, width=line * many)
        getattr(mark, kind)(box, fill=where)

    shape("ellipse", (84, 62, 126, 112), jacket)                         # the arm: a ring ...
    draw.ellipse([v * many for v in (94, 73, 115, 101)], fill=gap or ground)
    draw.ellipse([v * many for v in (94, 73, 115, 101)], outline=INK, width=2 * many)
    mark.ellipse([v * many for v in (96, 75, 113, 99)], fill=(0, 255, 0))
    shape("rectangle", (54, 60, 94, 114), jacket)                        # ... whose inner side the body covers
    mark.rectangle([v * many for v in (54, 60, 94, 114)], fill=(255, 0, 0))
    shape("rectangle", (56, 112, 70, 146), (60, 62, 84))
    shape("rectangle", (78, 112, 92, 146), (60, 62, 84))
    shape("ellipse", (54, 20, 94, 64), SKIN)
    shape("ellipse", (51, 14, 97, 42), HAIR)
    picture = np.asarray(page.resize((size, size), Image.Resampling.LANCZOS)).astype(float)
    noise = np.random.default_rng(5).normal(0, 1.2, picture.shape)
    marks = np.asarray(label.resize((size, size), Image.Resampling.BOX)).astype(int)
    inside, hole = marks[..., 0] > 0, marks[..., 1] > 0
    sure = [mask & ~(fm.forge_core.distance_to(~mask, reach + 1) <= reach)     # the rim is a mix of both: not judged here
            for mask, reach in ((inside & ~hole, 6), (~inside & ~hole, 3), (hole & ~inside, 3))]
    return np.clip(np.round(picture + noise), 0, 255).astype(np.uint8), *sure


def keyed(picture, quality, key="magenta"):
    image, info = fm.key_still(picture, quality, PURE if quality == "hard" and key == "magenta" else key)
    return np.asarray(image).astype(int), info


def whole(out, picture, inside):
    """The figure is all there in its own colours; the soft matte may calm a few pixels near dark lines."""
    apart = np.abs(out[..., :3] - picture.astype(int)).max(-1)[inside]
    return bool((out[inside][:, 3] > 250).all() and (apart > 3).mean() < .015)


# --------------------------------------------------------------------------- the key

@pytest.mark.parametrize("quality", ["hard", "soft", "dominance"])
@pytest.mark.parametrize("ground", [*FAR, NEARER])
def test_the_ground_goes_and_the_figure_stays(ground, quality):
    picture, inside, around, gap = figure(ground)
    out, info = keyed(picture, quality)
    assert min(inside.sum(), around.sum(), gap.sum()) > 80
    assert not out[around][:, 3].any() and not out[gap][:, 3].any()
    assert whole(out, picture, inside)
    if ground in FAR or quality != "soft":
        mended = info["restored_ground"]
        assert np.abs(np.array(mended["ground"]) - ground).max() <= 2 and mended["subject_at_risk"] < .01
    if ground in FAR:                                                    # what the old binary key left standing
        assert np.asarray(fm.legacy_hard_key(picture))[around][:, 3].all()


@pytest.mark.parametrize("quality", ["hard", "soft"])
def test_a_jacket_in_the_pink_of_the_ground_stays_whole(quality):
    picture, inside, around, gap = figure(NEARER, jacket=LIKE_NEARER)
    out, info = keyed(picture, quality)
    assert not out[around][:, 3].any() and not out[gap][:, 3].any()
    assert whole(out, picture, inside)
    assert info["restored_ground"]["subject_at_risk"] > .05
    if quality == "soft":                                                # a key of the painted colour takes the jacket along
        old, _ = keyed(picture, quality, [float(v) for v in fm.estimate_key(picture)[0]])
        assert (old[inside][:, 3] < 128).mean() > .2


def test_a_tinted_gap_is_cut_unless_the_figure_wears_that_pink():
    tinted = tuple(int(v) for v in np.add(NEARER, (-8, 16, -13)))        # a gap in the light of a lamp, 22 away from the ground
    for jacket, cut in ((STEEL, True), (LIKE_NEARER, False)):
        picture, inside, _, gap = figure(NEARER, jacket=jacket, gap=tinted)
        out, _ = keyed(picture, "hard")
        assert whole(out, picture, inside)
        assert (out[gap][:, 3] == 0).all() if cut else (out[gap][:, 3] == 255).all()


def test_a_soft_key_that_was_right_keeps_its_bytes():
    picture, *_ = figure(NEARER)
    key, estimate = fm.estimate_key(picture)
    assert estimate["valid"] and fm.restore_key_ground(picture)[1]["subject_at_risk"] < .01
    out, info = keyed(picture, "soft")
    assert "restored_ground" not in info
    assert np.array_equal(out, keyed(picture, "soft", [float(v) for v in key])[0])


def other_pictures():
    down, across = np.mgrid[:120, :160]
    dusk = np.stack([120 + down * .7, 40 + down * .3, 130 + across * .3], -1)
    sky = np.where(down[..., None] < 70, (178, 60, 120), dusk)                       # half a flat pink sky over land
    glass = np.zeros((120, 160, 4), np.uint8)
    glass[30:90, 40:120] = (190, 36, 107, 255)
    yield "pure", figure(PURE)[0]
    for name, ground in {"a painter's magenta": (247, 5, 250), "a pale one": (232, 24, 238), "green": (12, 240, 20),
                         "blue": (10, 20, 238), "white": (250, 250, 250), "grey": (120, 120, 124), "red": (200, 24, 30),
                         "dark violet": (52, 30, 60)}.items():
        yield name, figure(ground)[0]
    yield "dusk", dusk.astype(np.uint8)
    yield "sky", sky.astype(np.uint8)
    yield "transparent", glass


@pytest.mark.parametrize("name, picture", list(other_pictures()), ids=[name for name, _ in other_pictures()])
def test_every_other_picture_is_left_alone(name, picture):
    before = picture.copy()
    pixels, report = fm.restore_key_ground(picture)
    assert report is None and np.array_equal(pixels[..., :picture.shape[-1]], picture)
    settled, key, estimate, restored = fm.settle_key(picture)
    old_key, old_estimate = fm.estimate_key(picture)
    assert restored is None and np.array_equal(settled, pixels) and np.array_equal(key, old_key) and estimate == old_estimate
    assert np.array_equal(picture, before)                                           # the caller's picture is never written to


# --------------------------------------------------------------------------- the sprite sheet

def process(folder, picture, *more):
    folder.mkdir()
    Image.fromarray(picture).save(folder / "sheet.png")
    args = SPRITE.build_parser().parse_args(["process", "--input", str(folder / "sheet.png"), "--target", "asset", "--mode", "idle",
                                             "--output-dir", str(folder / "out"), *more])
    said = io.StringIO()
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(said):
        SPRITE.cmd_process(args)
    meta = json.loads((folder / "out" / "pipeline-meta.json").read_text(encoding="utf-8"))
    with Image.open(folder / "out" / "sheet-transparent.png") as opened:
        return meta, said.getvalue(), np.asarray(opened.convert("RGBA"))


@pytest.mark.parametrize("way", [(), ("--resampler", "nearest", "--pixel-scale", "1")], ids=["smooth", "pixels"])
def test_a_sheet_says_that_its_ground_was_mended(tmp_path, way):
    meta, said, out = process(tmp_path / "dull", np.tile(figure(FAR[0])[0], (2, 2, 1)), *way)
    clean, _, right = process(tmp_path / "pure", np.tile(figure(PURE)[0], (2, 2, 1)), *way)
    assert meta["matte"]["restored_ground"]["ground_hex"] == "#b52173"
    assert meta["warnings"] == ["the ground is painted #b52173, not #FF00FF; it got its pure key back before keying"]
    assert said == f"warning: {meta['warnings'][0]}\n"
    assert "warnings" not in clean and "restored_ground" not in clean["matte"]
    assert ((out[..., 3] > 127) == (right[..., 3] > 127)).mean() > .985           # the same figures as on the pure ground


def test_a_sheet_names_pink_parts_and_a_ground_that_stays(tmp_path):
    meta, said, _ = process(tmp_path / "pink", np.tile(figure(NEARER, jacket=LIKE_NEARER)[0], (2, 2, 1)))
    assert "has a colour like it and was kept" in meta["warnings"][0] and "--key green" in said
    lined = np.tile(figure(FAR[0])[0], (2, 2, 1))
    lined[:3] = lined[-3:] = lined[:, :3] = lined[:, -3:] = 255                      # a white frame: no border tells the ground
    meta, said, _ = process(tmp_path / "lined", lined)
    assert "restored_ground" not in meta["matte"] and len(meta["warnings"]) == 1
    assert meta["warnings"][0].startswith("100% of the sheet's border is still solid after keying")


# --------------------------------------------------------------------------- the other tools

def test_a_master_still_and_a_clip_reference_find_the_ground(tmp_path):
    still = load_script("generate2dsprite", "master_still")
    prepare = load_script("video2dsprite", "prepare_i2v_input")
    video = load_script("video2dsprite", "video2dsprite")
    for ground, jacket in ((FAR[0], STEEL), (FAR[1], STEEL), (NEARER, LIKE_NEARER)):
        picture, inside, around, gap = figure(ground, jacket=jacket)
        rgba = np.dstack([picture, np.full(picture.shape[:2], 255, np.uint8)])
        cut, record = still.key_subject(rgba, "#FF00FF", "soft")
        assert record["restored_ground"]["ground_px"] > around.sum()
        master, told = prepare.key_opaque_master(rgba, "auto", False)
        assert told["backdrop"] == "magenta"
        listed, told = video._keyed_master(rgba)
        assert told["backdrop"] == "magenta"
        for out in (cut, master, listed):
            assert not out[around | gap][:, 3].any() and whole(out.astype(int), picture, inside)


def test_props_come_out_of_a_dull_ground_as_out_of_the_pure_one(tmp_path):
    props = load_script("generate2dmap", "extract_prop_pack")
    found = {}
    for name, ground in (("pure", PURE), ("dull", FAR[0])):
        Image.fromarray(np.tile(figure(ground)[0], (1, 2, 1))).save(tmp_path / f"{name}.png")
        found[name] = props.extract(props.build_parser().parse_args(
            ["--input", str(tmp_path / f"{name}.png"), "--rows", "1", "--cols", "2", "--labels", "one,two",
             "--output-dir", str(tmp_path / name)]))
        assert_valid_contract(found[name], "map", "prop_pack_v2", skill="generate2dmap")
    assert "restored_ground" not in found["pure"] and found["dull"]["restored_ground"]["ground_hex"] == "#b52173"
    for right, item in zip(found["pure"]["accepted"], found["dull"]["accepted"], strict=True):
        assert np.abs(np.subtract(right["source_rect"], item["source_rect"])).max() <= 1
        assert not item["edge_touch"]


def test_platforms_and_terrain_overlays(tmp_path):
    strip, tiles = load_script("generate2dmap", "extract_platform_strip"), load_script("generate2dmap", "extract_terrain_tiles")
    page = np.empty((192, 384, 3), np.uint8)
    page[...] = FAR[0]
    page[64:160, 32:-32] = np.random.default_rng(2).integers(60, 130, (96, 320, 3))
    page[64:160, 32:-32, 1] = 140
    Image.fromarray(page).save(tmp_path / "strip.png")
    (tmp_path / "spec.json").write_text(json.dumps({"surface_y_px": 64, "collision_depth_px": 32, "pieces": [
        {"id": "left", "role": "left_cap", "source_box": [0, 0, 128, 192]}, {"id": "mid", "role": "middle", "source_box": [128, 0, 256, 192]},
        {"id": "right", "role": "right_cap", "source_box": [256, 0, 384, 192]}]}), encoding="utf-8")
    result = strip.extract(strip.build_parser().parse_args(
        ["--input", str(tmp_path / "strip.png"), "--spec", str(tmp_path / "spec.json"), "--background-mode", "chroma_key",
         "--output-dir", str(tmp_path / "strip")]))
    assert result["processing"]["restored_ground"]["ground_hex"] == "#b52173"
    middle = np.asarray(Image.open(tmp_path / "strip" / "mid.png").convert("RGBA"))
    assert not middle[:64, :, 3].any() and not middle[160:, :, 3].any() and (middle[64:160, :, 3] == 255).all()
    assert np.array_equal(middle[68:156, :, :3], page[68:156, 128:256])

    atlas = np.empty((32, 64, 3), np.uint8)
    atlas[...] = FAR[1]
    atlas[8:24, 8:24], atlas[8:24, 40:56] = (40, 160, 60), (60, 140, 40)
    atlas[12:18, 12:18] = atlas[12:18, 44:50] = (90, 200, 90)
    Image.fromarray(atlas).save(tmp_path / "atlas.png")
    result = tiles.extract(tiles.build_parser().parse_args(
        ["--input", str(tmp_path / "atlas.png"), "--rows", "1", "--cols", "2", "--terrain-row", "bush=0", "--layer", "overlay",
         "--shape", "rect", "--background-mode", "chroma_key", "--output-dir", str(tmp_path / "tiles")]))
    assert result["processing"]["restored_ground"]["ground_hex"] == "#bd1449"
    tile = np.asarray(Image.open(tmp_path / "tiles" / "bush-1.png").convert("RGBA"))
    assert np.array_equal(tile[..., 3] > 0, (atlas[:, :32] != FAR[1]).any(-1))
    assert np.abs(tile[8:12, 8:24, :3].astype(int) - (40, 160, 60)).max() <= 16 and tile[14, 14].tolist() == [90, 200, 90, 255]


def test_props_on_cells_and_things_of_a_stage(tmp_path):
    pictures, snap = load_script("generate2dmap", "hd2d_pictures"), load_script("generate2dmap", "snap_prop_sheet")
    drawing = np.random.default_rng(4).integers(0, 3, (24, 16))
    paints = np.array([(70, 90, 130), (40, 56, 90), (120, 150, 180)], np.uint8)
    sheets, cells, props = {}, {}, {}
    for name, ground in (("pure", PURE), ("dull", FAR[1])):
        page = np.empty((320, 480, 3), np.uint8)
        page[...] = ground
        for left in (56, 296):
            page[64:256, left:left + 128] = paints[drawing].repeat(8, 0).repeat(8, 1)
        sheets[name] = Image.fromarray(page)
        cells[name] = pictures.off_ground(sheets[name], 8, 8, "magenta")
        sheets[name].save(tmp_path / f"{name}.png")
        said = io.StringIO()
        with contextlib.redirect_stdout(said), contextlib.redirect_stderr(io.StringIO()):
            assert snap.main(["--input", str(tmp_path / f"{name}.png"), "--rows", "1", "--cols", "2", "--labels", "one,two", "--colors", "8",
                              "--output-dir", str(tmp_path / name)]) in (0, None)
        props[name] = [np.asarray(Image.open(tmp_path / name / f"{label}.png").convert("RGBA")) for label in ("one", "two")]
        told = json.loads((tmp_path / name / "snap.json").read_text(encoding="utf-8"))
        assert any("#bd1449" in text for text in told.get("warnings", [])) == (name == "dull")
    assert np.array_equal(cells["pure"], cells["dull"]) and (cells["dull"][..., 3] > 0).sum() == 2 * drawing.size
    for right, prop in zip(props["pure"], props["dull"], strict=True):
        assert prop.shape == (24, 16, 4) and np.array_equal(right, prop)

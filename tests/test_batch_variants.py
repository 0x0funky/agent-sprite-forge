"""Tests for ``skills/generate2dsprite/scripts/batch_variants.py``.

The synthetic source frames use flat, well-separated colours so every assertion can
look at exact pixels:

* skin    #f0c8a0  rectangle rows 6..12
* cloth   #3f6f8f  rectangle rows 13..21
* accent  #d9a441  rectangle rows 22..27
* outline #202028  1px border
* one semi-transparent skin pixel (alpha 128) and one semi-transparent cloth pixel (alpha 64)
* transparent background
"""

from __future__ import annotations

import itertools
import json
import math
import re
import shutil

import numpy as np
import pytest
from PIL import Image

from forge_testutils import (
    REPO_ROOT,
    assert_cli_help,
    load_script,
    run_cli,
    script_path,
)

SKILL = "generate2dsprite"
NAME = "batch_variants"
SCRIPT = script_path(SKILL, NAME)
PRESETS_PATH = REPO_ROOT / "skills" / SKILL / "references" / "npc-presets.json"
PRESETS = json.loads(PRESETS_PATH.read_text(encoding="utf-8"))
POOLS = PRESETS["defaults"]["palettes"]
LUTS_SCHEMA = "generate2dsprite.palette_luts.v1"
HEX_RE = re.compile(r"^#[0-9a-f]{6}$")

W, H = 36, 32
BASE_SKIN = (240, 200, 160)   # #f0c8a0
BASE_CLOTH = (63, 111, 143)   # #3f6f8f
BASE_ACCENT = (217, 164, 65)  # #d9a441
OUTLINE = (32, 32, 40)        # #202028
BASE_ROLES = {"skin": BASE_SKIN, "cloth": BASE_CLOTH, "accent": BASE_ACCENT}

# (x, y) probes inside frame 0
SKIN_PX = (16, 9)
CLOTH_PX = (16, 18)
ACCENT_PX = (16, 25)
OUTLINE_PX = (6, 15)
SEMI_SKIN_PX = (8, 6)
SEMI_CLOTH_PX = (9, 20)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _hex(value: str) -> tuple[int, int, int]:
    value = value.lstrip("#")
    return (int(value[0:2], 16), int(value[2:4], 16), int(value[4:6], 16))


def _hexstr(rgb) -> str:
    return "#{:02x}{:02x}{:02x}".format(*(int(c) for c in rgb))


def _sha(path) -> str:
    import hashlib

    return hashlib.sha256(path.read_bytes()).hexdigest()


def _write_json(path, data) -> str:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return str(path)


def _token_hex(role: str, token: str) -> str:
    entry = POOLS[role][token]
    return (entry["hex"] if isinstance(entry, dict) else entry).lower()


def _run(*args, timeout: float = 180.0, cwd=None):
    return run_cli(
        [str(SCRIPT), *[str(arg) for arg in args]], encoding="utf-8", timeout=timeout, cwd=cwd
    )


def _ok(result) -> dict:
    assert result.returncode == 0, (
        f"batch_variants failed with exit {result.returncode}\n"
        f"stdout: {result.stdout}\nstderr: {result.stderr}"
    )
    assert result.stderr == ""
    assert result.stdout.isascii(), "status JSON must stay ASCII under any console encoding"
    return json.loads(result.stdout)


def _err(result, *fragments: str) -> str:
    assert result.returncode != 0, f"expected a failure, got stdout: {result.stdout}"
    assert "Traceback" not in result.stderr, result.stderr
    assert "error:" in result.stderr, result.stderr
    for fragment in fragments:
        assert fragment in result.stderr, f"{fragment!r} not in stderr:\n{result.stderr}"
    return result.stderr


def _make_frame(shift: int = 0) -> Image.Image:
    arr = np.zeros((H, W, 4), dtype=np.uint8)
    x0, x1 = 6 + shift, 28 + shift
    arr[4:29, x0:x1] = (*OUTLINE, 255)
    ix0, ix1 = x0 + 2, x1 - 2
    arr[6:13, ix0:ix1] = (*BASE_SKIN, 255)
    arr[13:22, ix0:ix1] = (*BASE_CLOTH, 255)
    arr[22:28, ix0:ix1] = (*BASE_ACCENT, 255)
    arr[6, ix0] = (*BASE_SKIN, 128)
    arr[20, ix0 + 1] = (*BASE_CLOTH, 64)
    return Image.fromarray(arr)


def _make_frames(root):
    frames = root / "frames"
    frames.mkdir(parents=True)
    for index, shift in enumerate((0, 1)):
        _make_frame(shift).save(frames / f"idle_{index:02d}.png")
    return frames


@pytest.fixture
def frames_dir(tmp_path):
    return _make_frames(tmp_path)


def _pixels(path) -> np.ndarray:
    with Image.open(path) as image:
        return np.asarray(image.convert("RGBA")).copy()


def _tree(root) -> dict[str, str]:
    return {
        path.relative_to(root).as_posix(): _sha(path)
        for path in sorted(root.rglob("*"))
        if path.is_file()
    }


def _manifest(out) -> dict:
    return json.loads((out / "manifest.json").read_text(encoding="utf-8"))


def _variant_json(out, variant_id) -> dict:
    return json.loads((out / variant_id / "variant.json").read_text(encoding="utf-8"))


def _rgb_set(path) -> set[tuple[int, int, int]]:
    arr = _pixels(path)
    return {tuple(int(c) for c in row) for row in np.unique(arr[..., :3].reshape(-1, 3), axis=0)}


VILLAGER_ARCHETYPES = PRESETS["packs"]["villager"]["archetypes"]
GUARD_ARCHETYPES = PRESETS["packs"]["guard"]["archetypes"]
ENEMY_ARCHETYPES = PRESETS["packs"]["enemy"]["archetypes"]


# ---------------------------------------------------------------------------
# CLI surface: help / presets
# ---------------------------------------------------------------------------


def test_help_is_ascii_under_legacy_console_encodings(tmp_path):
    assert_cli_help(SKILL, NAME)
    result = run_cli([str(SCRIPT), "--help"], encoding="cp950", cwd=tmp_path)
    assert result.returncode == 0, result.stderr
    for flag in (
        "--frames", "--sheet", "--cast", "--preset", "--presets-file", "--out", "--count",
        "--seed", "--palette", "--quantize", "--snap", "--tolerance", "--contact-sheet",
        "--no-contact-sheet", "--columns", "--tile", "--font", "--prompts-out", "--dry-run",
        "--list-presets",
    ):
        assert flag in result.stdout, flag
    assert "Recolours existing pixels only" in result.stdout


def test_list_presets_lists_every_builtin_pack(tmp_path):
    data = _ok(_run("--list-presets", cwd=tmp_path))
    assert data["status"] == "ok"
    assert data["presetsFile"] == "npc-presets.json"
    assert data["schema"] == PRESETS["schema"]
    ids = [pack["id"] for pack in data["presets"]]
    assert ids == ["cultivator", "enemy", "guard", "merchant", "villager"]
    by_id = {pack["id"]: pack for pack in data["presets"]}
    for pack_id, pack in PRESETS["packs"].items():
        entry = by_id[pack_id]
        assert entry["name"] == pack["name"]
        assert entry["count"] == len(pack["archetypes"]) == len(entry["variants"])
        assert entry["count"] >= 10
        assert [v["id"] for v in entry["variants"]] == [a["id"] for a in pack["archetypes"]]
        for variant in entry["variants"]:
            assert variant["name"] == next(
                a["name"] for a in pack["archetypes"] if a["id"] == variant["id"]
            )
            assert re.search(r"[\u4e00-\u9fff]", variant["name"]), "display names must be Chinese"
    enemy_tiers = {v.get("tier") for v in by_id["enemy"]["variants"]}
    assert enemy_tiers == {"minion", "elite", "boss"}
    # every built-in variant maps all three roles so a recolor actually shows up
    for pack in PRESETS["packs"].values():
        for archetype in pack["archetypes"]:
            assert set(archetype["colors"]) == {"skin", "cloth", "accent"}
            assert "promptZh" in archetype and "promptEn" in archetype


# ---------------------------------------------------------------------------
# Core: villager pack -> 10 distinct NPC variants
# ---------------------------------------------------------------------------


def test_villager_pack_generates_ten_variants(tmp_path, frames_dir):
    out = tmp_path / "out"
    source_before = _tree(frames_dir)
    summary = _ok(_run("--frames", frames_dir, "--preset", "villager", "--out", out))
    assert summary["status"] == "ok"
    assert summary["preset"] == "villager"
    assert summary["count"] == 10
    assert summary["contactSheet"] is not None
    assert set(summary["tool"]) >= {"name", "version"}

    manifest = _manifest(out)
    assert manifest["schema"] == "generate2dsprite.npc_variants.v1"
    assert manifest["schemaVersion"] == 1
    assert manifest["tool"]["name"] == "batch_variants"
    assert manifest["seed"] == 0
    assert manifest["preset"] == "villager"
    assert manifest["count"] == 10
    assert manifest["warnings"] == []
    assert manifest["options"] == {
        "quantize": False,
        "quantizeColors": None,
        "snap": False,
        "tolerance": 0.1,
        "jitter": {"lightness": 0.035, "chroma": 0.1, "hue": 6.0},
        "contactSheet": True,
        "columns": 5,
        "tile": 96,
        "cycling": False,
        "dryRun": False,
    }

    # cast metadata
    cast = manifest["cast"]
    assert cast["kind"] == "preset"
    assert cast["id"] == "villager"
    assert cast["title"] == "村民"
    assert cast["titleEn"] == "Villager"
    assert cast["name"] == "村民" and cast["nameEn"] == "Villager"
    assert cast["file"] is None
    assert cast["available"] == 10
    assert cast["roles"] == ["skin", "cloth", "accent"]

    # source frame digests, sizes and order captured before anything is written
    assert manifest["source"]["kind"] == "frames"
    assert manifest["source"]["sheet"] is None
    assert [f["name"] for f in manifest["source"]["frames"]] == ["idle_00.png", "idle_01.png"]
    for entry in manifest["source"]["frames"]:
        path = frames_dir / entry["name"]
        assert entry["input"] == entry["name"]
        assert entry["sha256"] == _sha(path)
        assert entry["bytes"] == path.stat().st_size
        assert (entry["width"], entry["height"]) == (W, H)

    # palette derived from the source: 4 visible colours, alpha variants share rgb
    palette = manifest["palette"]
    assert palette["mode"] == "derived"
    assert palette["colorCount"] == 4
    assert palette["quantize"] is False and palette["snap"] is False
    assert set(palette["colors"]) == {
        _hexstr(BASE_SKIN), _hexstr(BASE_CLOTH), _hexstr(BASE_ACCENT), _hexstr(OUTLINE)
    }
    assert len(palette["sha256"]) == 64
    base_entries = {entry["role"]: entry for entry in manifest["baseColors"]}
    assert set(base_entries) == {"skin", "cloth", "accent"}
    for role, rgb in BASE_ROLES.items():
        entry = base_entries[role]
        assert entry["found"] is True
        assert entry["resolved"] == [_hexstr(rgb)]
        assert entry["distance"] == 0.0
        assert entry["indices"]

    # variants
    variants = manifest["variants"]
    assert len(variants) == 10
    assert [v["id"] for v in variants] == [a["id"] for a in VILLAGER_ARCHETYPES]
    assert len({v["id"] for v in variants}) == 10
    seen_triples = set()
    seen_names = set()
    for index, (variant, arch) in enumerate(zip(variants, VILLAGER_ARCHETYPES)):
        assert variant["slug"] == variant["id"] == arch["id"]
        assert variant["name"] == arch["name"] and variant["nameEn"] == arch["nameEn"]
        assert variant["role"] == arch["role"]
        assert variant["tags"] == arch["tags"]
        assert variant["seedOffset"] == (index + 1) * 100
        assert "round" not in variant  # round only lives in variant.json
        assert variant["name"] not in seen_names
        seen_names.add(variant["name"])

        expected = {role: _token_hex(role, token) for role, token in arch["colors"].items()}
        assert variant["colors"] == expected
        triple = tuple(sorted(expected.values()))
        assert triple not in seen_triples, f"variant {arch['id']} duplicates another colour set"
        seen_triples.add(triple)
        for role, hex_value in expected.items():
            assert hex_value != _hexstr(BASE_ROLES[role]), f"{arch['id']} {role} equals base colour"
            assert variant["colorNames"][role]["token"] == arch["colors"][role]
            assert variant["colorNames"][role]["en"]

        assert [t["role"] for t in variant["transforms"]] == ["skin", "cloth", "accent"]
        for transform in variant["transforms"]:
            role = transform["role"]
            assert transform["kind"] == "skin"
            assert transform["row"] == f"skin-{arch['id']}"
            assert transform["from"] == _hexstr(BASE_ROLES[role])
            assert transform["nominal"] == expected[role]
            assert transform["to"] == expected[role]
            assert transform["jittered"] is False
            assert transform["forcedDistinct"] is False
            assert transform["indices"]
        assert variant["skinMapping"] == {
            _hexstr(BASE_SKIN): expected["skin"],
            _hexstr(BASE_CLOTH): expected["cloth"],
            _hexstr(BASE_ACCENT): expected["accent"],
        }
        assert "skippedRoles" not in variant

        # prompt fragments: Chinese + English, archetype description included
        prompt = variant["prompt"]
        assert prompt["zh"].startswith(f"村民·{arch['name']}：{arch['promptZh']}。配色：")
        assert f"皮肤{POOLS['skin'][arch['colors']['skin']]['zh']} {expected['skin']}" in prompt["zh"]
        assert f"布衣{POOLS['cloth'][arch['colors']['cloth']]['zh']} {expected['cloth']}" in prompt["zh"]
        assert f"点缀{POOLS['accent'][arch['colors']['accent']]['zh']} {expected['accent']}" in prompt["zh"]
        assert prompt["zh"].endswith("保持原动作骨架、轮廓与像素网格，只替换颜色。")
        assert prompt["en"].startswith(f"Villager / {arch['nameEn']}: {arch['promptEn']}. Palette: ")
        assert f"cloth {POOLS['cloth'][arch['colors']['cloth']]['en']} {expected['cloth']}" in prompt["en"]
        assert prompt["en"].endswith("Keep the original action skeleton, silhouette and pixel grid; recolour only.")

        # files + hashes
        assert [f["frame"] for f in variant["files"]] == ["idle_00.png", "idle_01.png"]
        assert variant["sha256"] == {f["frame"]: f["sha256"] for f in variant["files"]}
        folder = out / arch["id"]
        for frame in variant["files"]:
            path = out / frame["path"]
            assert frame["path"] == f"{arch['id']}/{frame['frame']}"
            assert path.parent == folder
            assert frame["sha256"] == _sha(path) == variant["sha256"][frame["frame"]]
            assert frame["bytes"] == path.stat().st_size
            assert len(frame["sha256"]) == 64
        variant_file = out / variant["variantFile"]["path"]
        lut_file = out / variant["lutFile"]["path"]
        assert variant_file == folder / "variant.json"
        assert lut_file == folder / "luts.json"
        assert variant["variantFile"]["sha256"] == _sha(variant_file)
        assert variant["lutFile"]["sha256"] == _sha(lut_file)

        # pixel checks: recoloured skin/cloth/accent, untouched outline, alpha untouched
        frame0 = _pixels(folder / "idle_00.png")
        frame1 = _pixels(folder / "idle_01.png")
        assert frame0.shape == (H, W, 4) and frame0.dtype == np.uint8
        assert tuple(frame0[SKIN_PX[1], SKIN_PX[0]]) == (*_hex(expected["skin"]), 255)
        assert tuple(frame0[CLOTH_PX[1], CLOTH_PX[0]]) == (*_hex(expected["cloth"]), 255)
        assert tuple(frame0[ACCENT_PX[1], ACCENT_PX[0]]) == (*_hex(expected["accent"]), 255)
        assert tuple(frame0[OUTLINE_PX[1], OUTLINE_PX[0]]) == (*OUTLINE, 255)
        assert tuple(frame0[0, 0]) == (0, 0, 0, 0)
        assert tuple(frame0[31, 35]) == (0, 0, 0, 0)
        # alpha is preserved exactly, including semi-transparent pixels
        base0 = _pixels(frames_dir / "idle_00.png")
        base1 = _pixels(frames_dir / "idle_01.png")
        assert np.array_equal(frame0[..., 3], base0[..., 3])
        assert np.array_equal(frame1[..., 3], base1[..., 3])
        # semi-transparent pixels are recoloured too
        assert tuple(frame0[SEMI_SKIN_PX[1], SEMI_SKIN_PX[0]]) == (*_hex(expected["skin"]), 128)
        assert tuple(frame0[SEMI_CLOTH_PX[1], SEMI_CLOTH_PX[0]]) == (*_hex(expected["cloth"]), 64)
        # frame 1 is shifted by one pixel; the outline there is recoloured nowhere
        assert tuple(frame1[15, 7]) == (*OUTLINE, 255)
        assert tuple(frame1[9, 16]) == (*_hex(expected["skin"]), 255)
        assert not np.array_equal(frame0, base0), "output must differ from the base frame"
        assert not np.array_equal(frame1, base1), "every frame must be recoloured"

        # variant.json
        doc = _variant_json(out, arch["id"])
        assert doc["schema"] == "generate2dsprite.npc_variant.v1"
        assert doc["schemaVersion"] == 1
        assert doc["id"] == arch["id"] and doc["name"] == arch["name"]
        assert doc["seed"] == 0 and doc["seedOffset"] == (index + 1) * 100
        assert doc["round"] == 0
        assert doc["cast"] == {"kind": "preset", "id": "villager", "title": "村民", "titleEn": "Villager"}
        assert doc["colors"] == expected
        assert doc["transforms"] == variant["transforms"]
        assert doc["prompt"] == prompt
        assert doc["lutFile"] == "luts.json" and doc["lutRow"] == f"skin-{arch['id']}"

    # contact sheet
    sheet = Image.open(out / "contact_sheet.png")
    assert sheet.format == "PNG"
    sheet_arr = _pixels(out / "contact_sheet.png")
    assert sheet_arr.shape[2] == 4
    assert np.all(sheet_arr[..., 3] == 255)
    assert sheet_arr.shape[1] > 5 * 96 and sheet_arr.shape[0] > 2 * 96
    sheet_rgb = _rgb_set(out / "contact_sheet.png")
    for variant in variants:
        assert _hex(variant["colors"]["cloth"]) in sheet_rgb, (
            f"contact sheet must show variant {variant['id']}'s recoloured cloth"
        )
        assert _hex(variant["colors"]["skin"]) in sheet_rgb
    # regression: the sheet renders the baked variants, never the un-recoloured base
    assert BASE_CLOTH not in sheet_rgb
    assert BASE_SKIN not in sheet_rgb
    artifacts = manifest["artifacts"]
    assert len(artifacts) == 1
    contact = artifacts[0]
    assert contact["kind"] == "contactSheet"
    assert contact["path"] == "contact_sheet.png"
    assert contact["external"] is False
    assert contact["sha256"] == _sha(out / "contact_sheet.png")
    assert contact["bytes"] == (out / "contact_sheet.png").stat().st_size
    assert contact["columns"] == 5 and contact["rows"] == 2
    assert contact["width"] == sheet_arr.shape[1] and contact["height"] == sheet_arr.shape[0]
    assert contact["labeled"] is True
    assert contact["cjkLabels"] in (True, False)

    # output tree is clean: exactly variants + manifest + sheet, no intermediates
    top = {p.name for p in out.iterdir()}
    assert top == {a["id"] for a in VILLAGER_ARCHETYPES} | {"manifest.json", "contact_sheet.png"}
    for arch in VILLAGER_ARCHETYPES:
        assert {p.name for p in (out / arch["id"]).iterdir()} == {
            "idle_00.png", "idle_01.png", "luts.json", "variant.json"
        }

    # source frames are untouched
    assert _tree(frames_dir) == source_before
    assert frames_dir.parent == tmp_path and not (tmp_path / "frames" / "manifest.json").exists()


def test_shared_luts_rows_cover_every_variant(tmp_path, frames_dir):
    out = tmp_path / "out"
    _ok(_run("--frames", frames_dir, "--preset", "villager", "--out", out, "--count", "10"))
    for variant in _manifest(out)["variants"]:
        luts = json.loads((out / variant["id"] / "luts.json").read_text(encoding="utf-8"))
        assert luts["schema"] == LUTS_SCHEMA
        assert luts["size"] == 4 and luts["transparent_index"] == 255
        assert luts["rows"] == [
            "identity", "hitflash", "frozen", "silhouette",
            *[f"skin-{a['id']}" for a in VILLAGER_ARCHETYPES],
        ]
        assert set(luts["luts"]) == set(luts["rows"])
        for row in luts["rows"]:
            entry = luts["luts"][row]
            assert len(entry["colors"]) == luts["size"]
            assert all(HEX_RE.match(c) for c in entry["colors"])
            assert entry["kind"]
        # identity row is the palette order, hitflash fills every palette slot white
        identity = luts["luts"]["identity"]["colors"]
        assert set(identity) == {
            _hexstr(BASE_SKIN), _hexstr(BASE_CLOTH), _hexstr(BASE_ACCENT), _hexstr(OUTLINE)
        }
        assert luts["luts"]["hitflash"]["colors"] == ["#ffffff"] * luts["size"]
        assert len(luts["luts"]["frozen"]["colors"]) == luts["size"]
        row = luts["luts"][f"skin-{variant['id']}"]
        assert len(row["colors"]) == luts["size"]
        assert all(HEX_RE.match(c) for c in row["colors"])
        # each base role's palette slot maps to the variant target; outline keeps its colour
        changed = {i for i, (before, after) in enumerate(zip(identity, row["colors"])) if before != after}
        assert len(changed) == 3, "exactly the three declared base colours change"
        by_base = {
            _hexstr(BASE_SKIN): variant["colors"]["skin"],
            _hexstr(BASE_CLOTH): variant["colors"]["cloth"],
            _hexstr(BASE_ACCENT): variant["colors"]["accent"],
        }
        for index, before in enumerate(identity):
            if before in by_base:
                assert row["colors"][index] == by_base[before]
            else:
                assert before == _hexstr(OUTLINE)
                assert row["colors"][index] == before
        # the LUT row bakes exactly the manifest colours
        for role in ("skin", "cloth", "accent"):
            assert by_base[_hexstr(BASE_ROLES[role])] == variant["colors"][role]


# ---------------------------------------------------------------------------
# Determinism, seeds, idempotent reruns, cleanup, contact sheet toggle
# ---------------------------------------------------------------------------


def test_determinism_rerun_and_seed_sensitivity(tmp_path, frames_dir):
    out = tmp_path / "out"
    first = _ok(_run("--frames", frames_dir, "--preset", "villager", "--out", out))
    tree_a = _tree(out)
    manifest_a = _manifest(out)
    rerun = _ok(_run("--frames", frames_dir, "--preset", "villager", "--out", out))
    tree_b = _tree(out)
    assert tree_a == tree_b, "same inputs + seed must be byte-identical on rerun"
    assert first == rerun, "status output must be deterministic too"
    assert _manifest(out) == manifest_a

    # new seed: offsets stay pack metadata, jitter changes actual colours and pixels
    out_seed = tmp_path / "out_seed1"
    _ok(_run("--frames", frames_dir, "--preset", "villager", "--out", out_seed, "--seed", "1"))
    manifest_seed = _manifest(out_seed)
    assert manifest_seed["seed"] == 1
    assert [v["seedOffset"] for v in manifest_seed["variants"]] == [
        v["seedOffset"] for v in manifest_a["variants"]
    ]
    assert [v["name"] for v in manifest_seed["variants"]] == [v["name"] for v in manifest_a["variants"]]
    assert any(t["jittered"] for v in manifest_seed["variants"] for t in v["transforms"])
    changed_colours = 0
    changed_frames = 0
    for va, vb in zip(manifest_a["variants"], manifest_seed["variants"]):
        if va["colors"] != vb["colors"]:
            changed_colours += 1
        for role in ("skin", "cloth", "accent"):
            assert cls_hex(vb["colors"][role])
            assert vb["colors"][role] != _hexstr(BASE_ROLES[role])
        for fa, fb in zip(va["files"], vb["files"]):
            if fa["sha256"] != fb["sha256"]:
                changed_frames += 1
            assert fa["sha256"] == _sha(out / fa["path"])
            assert fb["sha256"] == _sha(out_seed / fb["path"])
    assert changed_colours >= 8, f"seed 1 should recolour most variants, changed {changed_colours}/10"
    assert changed_frames >= 8
    # seed 1 output still has distinct variant triples
    triples = [tuple(sorted(v["colors"].values())) for v in manifest_seed["variants"]]
    assert len(set(triples)) == len(triples)
    # seed 1 output is itself reproducible and differs from seed 0
    _ok(_run("--frames", frames_dir, "--preset", "villager", "--out", out_seed, "--seed", "1"))
    assert _tree(out_seed) == _tree(out_seed)
    assert _tree(out_seed) != tree_b

    # seed 0 on a second directory is identical to the first run
    out_zero = tmp_path / "out_seed0"
    _ok(_run("--frames", frames_dir, "--preset", "villager", "--out", out_zero, "--seed", "0"))
    assert _tree(out_zero) == tree_b


def cls_hex(value: str) -> bool:
    return bool(HEX_RE.match(value))


def test_count_cycling_cleanup_and_contact_sheet_toggle(tmp_path, frames_dir):
    out = tmp_path / "out"
    _ok(
        _run(
            "--frames", frames_dir, "--preset", "villager", "--out", out,
            "--prompts-out", out / "prompts.txt",
        )
    )
    assert (out / "prompts.txt").is_file()
    assert (out / "contact_sheet.png").is_file()
    assert len(_manifest(out)["variants"]) == 10

    # fewer variants: stale variant dirs, stale prompts and the sheet are removed
    _ok(
        _run(
            "--frames", frames_dir, "--preset", "villager", "--out", out,
            "--count", "3", "--no-contact-sheet",
        )
    )
    manifest = _manifest(out)
    assert [v["id"] for v in manifest["variants"]] == ["farmer", "fisherman", "woodcutter"]
    assert manifest["count"] == 3
    assert manifest["options"]["contactSheet"] is False
    assert manifest["artifacts"] == []
    assert {p.name for p in out.iterdir()} == {
        "farmer", "fisherman", "woodcutter", "manifest.json"
    }
    assert not (out / "contact_sheet.png").exists()
    assert not (out / "prompts.txt").exists()
    for stale in ("elder", "child", "peddler", "blacksmith", "herbalist", "innkeeper", "hunter"):
        assert not (out / stale).exists(), stale

    # count larger than the pack: variants cycle with distinct ids/names/colours
    out_cycle = tmp_path / "out_cycle"
    summary = _ok(
        _run(
            "--frames", frames_dir, "--preset", "villager", "--out", out_cycle,
            "--count", "12", "--no-contact-sheet",
        )
    )
    cycle_manifest = _manifest(out_cycle)
    assert cycle_manifest["count"] == 12
    assert cycle_manifest["options"]["cycling"] is True
    assert cycle_manifest["options"]["contactSheet"] is False
    assert not (out_cycle / "contact_sheet.png").exists()
    ids = [v["id"] for v in cycle_manifest["variants"]]
    assert ids == [a["id"] for a in VILLAGER_ARCHETYPES] + ["farmer-2", "fisherman-2"]
    assert summary["variants"] == ids
    assert len(set(ids)) == 12
    farmer = cycle_manifest["variants"][0]
    farmer2 = cycle_manifest["variants"][10]
    assert farmer2["name"] == "农夫（变体2）"
    assert farmer2["nameEn"] == f"{VILLAGER_ARCHETYPES[0]['nameEn']} (variation 2)"
    assert farmer2["role"] == farmer["role"] == "farmer"
    assert "cycle" in farmer2["tags"] and "cycle" not in farmer["tags"]
    assert farmer2["seedOffset"] == farmer["seedOffset"] + 10000
    assert farmer2["colors"] != farmer["colors"]
    assert farmer2["colorNames"] == farmer["colorNames"]  # same archetype palette
    assert any(t["jittered"] for t in farmer2["transforms"])
    for transform in farmer2["transforms"]:
        assert transform["row"] == "skin-farmer-2"
        assert transform["jittered"] is True
    farmer2_doc = _variant_json(out_cycle, "farmer-2")
    assert farmer2_doc["round"] == 1
    assert farmer2_doc["lutRow"] == "skin-farmer-2"
    assert "第 2 轮循环变体" in farmer2["prompt"]["zh"]
    assert "Cycle variation 2" in farmer2["prompt"]["en"]
    assert (out_cycle / "farmer-2" / "luts.json").is_file()
    # every cycled variant differs from its base archetype and all 12 triples are distinct
    for index in range(10, 12):
        base_variant = cycle_manifest["variants"][index - 10]
        cycled = cycle_manifest["variants"][index]
        assert cycled["colors"] != base_variant["colors"]
    triples = [tuple(sorted(v["colors"].values())) for v in cycle_manifest["variants"]]
    assert len(set(triples)) == 12
    # cycling is reproducible
    tree_cycle = _tree(out_cycle)
    _ok(
        _run(
            "--frames", frames_dir, "--preset", "villager", "--out", out_cycle,
            "--count", "12", "--no-contact-sheet",
        )
    )
    assert _tree(out_cycle) == tree_cycle

    # back to 10 with the sheet enabled: stale cycled dirs disappear, sheet returns
    _ok(
        _run(
            "--frames", frames_dir, "--preset", "villager", "--out", out_cycle,
            "--count", "10",
        )
    )
    manifest = _manifest(out_cycle)
    assert [v["id"] for v in manifest["variants"]] == [a["id"] for a in VILLAGER_ARCHETYPES]
    assert manifest["options"]["cycling"] is False
    assert manifest["options"]["contactSheet"] is True
    assert (out_cycle / "contact_sheet.png").is_file()
    assert not (out_cycle / "farmer-2").exists()
    assert not (out_cycle / "fisherman-2").exists()
    assert {p.name for p in out_cycle.iterdir()} == {
        a["id"] for a in VILLAGER_ARCHETYPES
    } | {"manifest.json", "contact_sheet.png"}


# ---------------------------------------------------------------------------
# Dry run
# ---------------------------------------------------------------------------


def test_dry_run_plans_without_writing(tmp_path, frames_dir):
    out = tmp_path / "dry-out"
    data = _ok(
        _run(
            "--frames", frames_dir, "--preset", "enemy", "--out", out,
            "--count", "4", "--seed", "3", "--prompts-out", out / "prompts.txt", "--dry-run",
        )
    )
    assert data["status"] == "dryRun"
    assert data["out"] == str(out)
    assert data["writes"] == []
    assert data["seed"] == 3 and data["count"] == 4
    assert [v["id"] for v in data["variants"]] == ["imp", "night-bat", "bone-soldier", "goblin-raider"]
    for variant in data["variants"]:
        assert set(variant) >= {"id", "name", "nameEn", "role", "tags", "colors", "transforms", "prompt"}
        assert variant["prompt"]["zh"] and variant["prompt"]["en"]
        assert set(variant["colors"]) == {"skin", "cloth", "accent"}
    assert data["source"]["kind"] == "frames"
    assert data["source"]["frames"] == ["idle_00.png", "idle_01.png"]
    assert data["palette"]["mode"] == "derived"
    assert not out.exists(), "dry-run must not create the output directory or prompts file"

    # dry-run against an existing owned output leaves it untouched
    real = tmp_path / "real-out"
    _ok(_run("--frames", frames_dir, "--preset", "villager", "--out", real, "--count", "2"))
    before = _tree(real)
    _ok(
        _run(
            "--frames", frames_dir, "--preset", "villager", "--out", real,
            "--count", "5", "--dry-run",
        )
    )
    assert _tree(real) == before
    assert len(_manifest(real)["variants"]) == 2

    # dry-run output matches the real plan for the same args
    dry = _ok(
        _run(
            "--frames", frames_dir, "--preset", "villager", "--out", out,
            "--count", "3", "--dry-run",
        )
    )
    _ok(_run("--frames", frames_dir, "--preset", "villager", "--out", out, "--count", "3"))
    manifest = _manifest(out)
    assert [v["id"] for v in manifest["variants"]] == [v["id"] for v in dry["variants"]]
    assert [v["colors"] for v in manifest["variants"]] == [v["colors"] for v in dry["variants"]]
    assert [v["prompt"] for v in manifest["variants"]] == [v["prompt"] for v in dry["variants"]]


# ---------------------------------------------------------------------------
# Custom cast files
# ---------------------------------------------------------------------------


def test_custom_cast_hex_targets_pools_and_forced_distinctness(tmp_path, frames_dir):
    cast_payload = {
        "schema": "generate2dsprite.npc_cast.v1",
        "id": "my-cast",
        "title": "自定义角色",
        "titleEn": "Custom Cast",
        "description": "test cast",
        "baseColors": {"skin": "#f0c8a0", "cloth": "#3f6f8f", "accent": "#d9a441"},
        "variants": [
            {
                "id": "twin-a",
                "name": "双生甲",
                "nameEn": "Twin A",
                "role": "twin",
                "tags": ["test", "red"],
                "colors": {"skin": "#F7D9BD", "cloth": "#8F2F2F", "accent": "#B86B3F"},
                "promptZh": "红衣双生",
                "promptEn": "red twin",
            },
            {
                "id": "twin-b",
                "name": "双生乙",
                "nameEn": "Twin B",
                "role": "twin",
                "tags": ["test", "red"],
                "colors": {"skin": "#F7D9BD", "cloth": "#8F2F2F", "accent": "#B86B3F"},
            },
            {
                "id": "same-cloth",
                "name": "同衣者",
                "nameEn": "Same Cloth",
                "role": "twin",
                # slate-blue is exactly the base cloth colour #3f6f8f, so it must be nudged away
                "colorMap": {"skin": "fair", "cloth": "slate-blue", "accent": "copper"},
                "promptZh": "蓝衣同衣者",
                "promptEn": "blue twin",
            },
        ],
    }
    cast_file = _write_json(tmp_path / "custom-cast.json", cast_payload)
    out = tmp_path / "out"
    _ok(
        _run(
            "--frames", frames_dir, "--cast", cast_file, "--out", out,
            "--count", "3", "--no-contact-sheet",
        )
    )
    manifest = _manifest(out)
    assert manifest["preset"] is None
    cast = manifest["cast"]
    assert cast["kind"] == "file"
    assert cast["id"] == "my-cast"
    assert cast["title"] == "自定义角色" and cast["titleEn"] == "Custom Cast"
    assert cast["name"] == "自定义角色"
    assert cast["file"] == "custom-cast.json"
    assert cast["available"] == 3
    variants = manifest["variants"]
    assert [v["id"] for v in variants] == ["twin-a", "twin-b", "same-cloth"]
    twin_a, twin_b, same_cloth = variants
    assert twin_a["role"] == "twin"

    # hex targets (case-insensitive input, lower-case manifest) and no colour names
    assert twin_a["colors"] == {"skin": "#f7d9bd", "cloth": "#8f2f2f", "accent": "#b86b3f"}
    assert twin_a["colorNames"] == {}, "hex targets carry no pool names"
    for transform in twin_a["transforms"]:
        assert transform["jittered"] is False and transform["forcedDistinct"] is False
        assert transform["to"] == transform["nominal"] == twin_a["colors"][transform["role"]]

    # exact prompt format: token names resolved from the shared pools, description from promptZh/En
    fair = POOLS["skin"]["fair"]
    crimson = POOLS["cloth"]["crimson"]
    copper = POOLS["accent"]["copper"]
    assert POOLS["skin"]["tan"]["hex"].lower() == "#cf9668"
    # hex targets carry no pool names, so their prompt fragments contain the bare hex value
    assert twin_a["prompt"]["zh"] == (
        "自定义角色·双生甲：红衣双生。配色：皮肤 #f7d9bd，布衣 #8f2f2f，"
        "点缀 #b86b3f。保持原动作骨架、轮廓与像素网格，只替换颜色。"
    )
    assert twin_a["prompt"]["en"] == (
        "Custom Cast / Twin A: red twin. Palette: skin #f7d9bd, cloth #8f2f2f, "
        "accent #b86b3f. Keep the original action skeleton, silhouette and pixel grid; recolour only."
    )

    # identical declared palettes must still produce visually distinct variants
    assert twin_b["colors"] != twin_a["colors"]
    forced = [t for t in twin_b["transforms"] if t["forcedDistinct"]]
    assert forced, "twin-b should have at least one forced-distinct colour"
    for transform in forced:
        assert transform["nominal"] == twin_a["colors"][transform["role"]]
        assert transform["to"] != transform["nominal"]
        assert transform["to"] != transform["from"]
        assert HEX_RE.match(transform["to"])
    assert any(not t["forcedDistinct"] for t in twin_b["transforms"])
    assert twin_b["prompt"]["en"].startswith("Custom Cast / Twin B: Twin B. Palette: ")

    # token targets equal to the base colour are nudged away from the base
    slate = POOLS["cloth"]["slate-blue"]
    assert slate["hex"].lower() == "#3f6f8f"
    assert same_cloth["colorNames"]["cloth"] == {
        "token": "slate-blue", "zh": slate["zh"], "en": slate["en"]
    }
    assert same_cloth["colorNames"]["skin"]["token"] == "fair"
    cloth_t = next(t for t in same_cloth["transforms"] if t["role"] == "cloth")
    assert cloth_t["from"] == cloth_t["nominal"] == "#3f6f8f"
    assert cloth_t["forcedDistinct"] is True
    assert cloth_t["to"] != "#3f6f8f" and HEX_RE.match(cloth_t["to"])
    assert same_cloth["colors"]["cloth"] == cloth_t["to"]
    assert same_cloth["colors"]["skin"] == fair["hex"].lower()
    assert same_cloth["colors"]["accent"] == copper["hex"].lower()
    # pool tokens resolve against the pack defaults even for a hand-written cast
    assert "布衣" + slate["zh"] + " " + cloth_t["to"] in same_cloth["prompt"]["zh"]

    # outputs exist and pixels carry the resolved target colours
    frame = _pixels(out / "twin-a" / "idle_00.png")
    assert tuple(frame[CLOTH_PX[1], CLOTH_PX[0]]) == (*_hex("#8f2f2f"), 255)
    assert tuple(frame[SKIN_PX[1], SKIN_PX[0]]) == (*_hex("#f7d9bd"), 255)
    assert tuple(frame[ACCENT_PX[1], ACCENT_PX[0]]) == (*_hex("#b86b3f"), 255)
    twin_b_frame = _pixels(out / "twin-b" / "idle_00.png")
    assert not np.array_equal(frame, twin_b_frame), "twin-b must not be pixel-identical to twin-a"
    base_frame = _pixels(frames_dir / "idle_00.png")
    assert not np.array_equal(frame, base_frame)
    assert not np.array_equal(twin_b_frame, base_frame)
    assert not np.array_equal(_pixels(out / "same-cloth" / "idle_00.png"), base_frame)
    doc = _variant_json(out, "twin-a")
    assert doc["cast"] == {"kind": "file", "id": "my-cast", "title": "自定义角色", "titleEn": "Custom Cast"}
    assert not (out / "contact_sheet.png").exists()


def test_custom_presets_file_adds_pack_without_code(tmp_path, frames_dir):
    custom = {
        "schema": "generate2dsprite.npc_presets.v1",
        "defaults": {
            "baseColors": {"skin": "#f0c8a0", "cloth": "#3f6f8f", "accent": "#d9a441"},
            "tolerance": 0.1,
            "jitter": {"lightness": 0.035, "chroma": 0.1, "hue": 6.0},
            "palettes": POOLS,
        },
        "packs": {
            "test-pack": {
                "name": "测试包",
                "nameEn": "Test Pack",
                "description": "data-only pack",
                "archetypes": [
                    {
                        "id": "alpha", "name": "甲", "nameEn": "Alpha", "role": "alpha",
                        "tags": ["test"], "colors": {"skin": "tan", "cloth": "crimson", "accent": "copper"},
                        "promptZh": "甲角色", "promptEn": "alpha role",
                    },
                    {
                        "id": "beta", "name": "乙", "nameEn": "Beta", "role": "beta",
                        "tags": ["test"], "colors": {"skin": "fair", "cloth": "indigo", "accent": "copper"},
                        "promptZh": "乙角色", "promptEn": "beta role",
                    },
                    {
                        "id": "gamma", "name": "丙", "nameEn": "Gamma", "role": "alpha",
                        "tags": ["test"], "colors": {"skin": "tan", "cloth": "indigo", "accent": "jade"},
                        "promptZh": "丙角色", "promptEn": "gamma role",
                    },
                ],
            }
        },
    }
    presets_file = _write_json(tmp_path / "custom-presets.json", custom)

    listing = _ok(_run("--list-presets", "--presets-file", presets_file))
    assert listing["presetsFile"] == "custom-presets.json"
    assert [p["id"] for p in listing["presets"]] == ["test-pack"]
    assert listing["presets"][0]["name"] == "测试包"
    assert listing["presets"][0]["count"] == 3
    assert "test-pack" not in [p["id"] for p in _ok(_run("--list-presets"))["presets"]]

    out = tmp_path / "out"
    _ok(
        _run(
            "--frames", frames_dir, "--preset", "test-pack", "--presets-file", presets_file,
            "--out", out, "--count", "3", "--no-contact-sheet",
        )
    )
    manifest = _manifest(out)
    assert manifest["preset"] == "test-pack"
    assert manifest["cast"]["name"] == "测试包" and manifest["cast"]["nameEn"] == "Test Pack"
    variants = manifest["variants"]
    assert [v["id"] for v in variants] == ["alpha", "beta", "gamma"]
    assert variants[0]["colors"] == {
        "skin": _token_hex("skin", "tan"),
        "cloth": _token_hex("cloth", "crimson"),
        "accent": _token_hex("accent", "copper"),
    }
    assert variants[1]["colors"] == {
        "skin": _token_hex("skin", "fair"),
        "cloth": _token_hex("cloth", "indigo"),
        "accent": _token_hex("accent", "copper"),
    }
    assert variants[2]["colors"] == {
        "skin": _token_hex("skin", "tan"),
        "cloth": _token_hex("cloth", "indigo"),
        "accent": _token_hex("accent", "jade"),
    }
    triples = {tuple(sorted(v["colors"].values())) for v in variants}
    assert len(triples) == 3
    for variant in variants:
        assert variant["colorNames"]["skin"]["token"] == next(
            a["colors"]["skin"] for a in custom["packs"]["test-pack"]["archetypes"] if a["id"] == variant["id"]
        )
    # using the custom presets file with a built-in pack name is a clean error
    result = _err(
        _run(
            "--frames", frames_dir, "--preset", "villager", "--presets-file", presets_file,
            "--out", tmp_path / "out2",
        ),
        "unknown preset pack 'villager'",
        "test-pack",
    )
    assert "Traceback" not in result


# ---------------------------------------------------------------------------
# Base-colour matching, warnings and skipped roles
# ---------------------------------------------------------------------------


def test_base_colour_mismatch_warns_and_all_mismatch_fails(tmp_path, frames_dir):
    # one role declared slightly off: matched within tolerance, warning + note in manifest
    near = {
        "id": "near-cast",
        "title": "近色",
        "titleEn": "Near",
        "tolerance": 0.1,
        "baseColors": {"skin": "#f0c8a2", "cloth": "#3f6f8f", "accent": "#d9a441"},
        "variants": [
            {
                "id": "solo", "name": "独行者", "nameEn": "Solo", "role": "solo",
                "colors": {"skin": "fair", "cloth": "crimson", "accent": "copper"},
            }
        ],
    }
    out = tmp_path / "near-out"
    _ok(
        _run(
            "--frames", frames_dir, "--cast", _write_json(tmp_path / "near.json", near),
            "--out", out, "--count", "1", "--no-contact-sheet",
        )
    )
    manifest = _manifest(out)
    entries = {entry["role"]: entry for entry in manifest["baseColors"]}
    assert entries["skin"]["requested"] == "#f0c8a2"
    assert entries["skin"]["found"] is True
    assert entries["skin"]["resolved"] == ["#f0c8a0"]
    assert entries["skin"]["distance"] > 0.0
    assert entries["cloth"]["distance"] == 0.0
    assert entries["accent"]["distance"] == 0.0
    # a declared colour within tolerance snaps to the nearest palette colour without a warning;
    # the manifest records what was requested versus what was actually resolved
    assert manifest["warnings"] == []
    assert len(manifest["variants"][0]["transforms"]) == 3

    # cloth far outside tolerance: role skipped with a warning, other roles still apply
    far = {
        "id": "far-cast",
        "title": "远色",
        "titleEn": "Far",
        "tolerance": 0.02,
        "baseColors": {"skin": "#f0c8a0", "cloth": "#00ff00", "accent": "#d9a441"},
        "variants": [
            {"id": "v1", "name": "一号", "nameEn": "One", "role": "r1", "colors": {"cloth": "crimson", "skin": "tan", "accent": "copper"}},
        ],
    }
    out_far = tmp_path / "far-out"
    summary = _ok(
        _run(
            "--frames", frames_dir, "--cast", _write_json(tmp_path / "far.json", far),
            "--out", out_far, "--count", "1", "--no-contact-sheet",
        )
    )
    manifest = _manifest(out_far)
    entries = {entry["role"]: entry for entry in manifest["baseColors"]}
    assert entries["cloth"]["found"] is False
    assert entries["cloth"]["indices"] == []
    assert entries["skin"]["found"] is True and entries["accent"]["found"] is True
    assert len(manifest["warnings"]) == 1
    assert "cloth" in manifest["warnings"][0] and "#00ff00" in manifest["warnings"][0]
    assert summary["warnings"] == manifest["warnings"]
    variant = manifest["variants"][0]
    assert variant["skippedRoles"] == [
        {"role": "cloth", "declared": "crimson", "reason": "base colour unresolved in palette"}
    ]
    assert [t["role"] for t in variant["transforms"]] == ["skin", "accent"]
    assert set(variant["colors"]) == {"skin", "accent"}
    assert "布衣" not in variant["prompt"]["zh"]
    assert "cloth" not in variant["prompt"]["en"].split("Palette: ")[1].split(". Keep")[0]
    frame = _pixels(out_far / "v1" / "idle_00.png")
    assert tuple(frame[CLOTH_PX[1], CLOTH_PX[0]]) == (*BASE_CLOTH, 255), "skipped cloth keeps base colour"
    assert tuple(frame[SKIN_PX[1], SKIN_PX[0]]) == (*_hex(_token_hex("skin", "tan")), 255)

    # all roles skipped -> nothing would change: clear error, no output written
    nothing = {
        "id": "nothing-cast",
        "title": "无色",
        "tolerance": 0.02,
        "baseColors": {"skin": "#ff00ff", "cloth": "#00ff00", "accent": "#00ffff"},
        "variants": [
            {"id": "v1", "name": "一号", "colors": {"skin": "#cf9668", "cloth": "#8f2f2f", "accent": "#b86b3f"}},
        ],
    }
    out_none = tmp_path / "none-out"
    stderr = _err(
        _run(
            "--frames", frames_dir, "--cast", _write_json(tmp_path / "nothing.json", nothing),
            "--out", out_none, "--count", "1",
        ),
        "none of the declared colours changes the base palette",
    )
    assert "declared roles: skin, cloth, accent" in stderr
    assert not out_none.exists()


def test_bad_cast_data_is_rejected_cleanly(tmp_path, frames_dir):
    def base(**overrides):
        payload = {
            "id": "bad-cast",
            "title": "坏角色",
            "baseColors": {"skin": "#f0c8a0", "cloth": "#3f6f8f", "accent": "#d9a441"},
            "variants": [
                {
                    "id": "alpha", "name": "甲", "nameEn": "Alpha",
                    "colors": {"skin": "#cf9668", "cloth": "#8f2f2f", "accent": "#b86b3f"},
                }
            ],
        }
        payload.update(overrides)
        return payload

    cases = [
        (base(variants=[{"id": "alpha", "name": "甲", "colors": {"skin": "neon-rainbow", "cloth": "#8f2f2f", "accent": "#b86b3f"}}]),
         ["neon-rainbow", "skin", "available"]),
        (base(variants=[{"id": "alpha", "name": "甲", "colors": {}}]),
         ["needs a non-empty 'colors' mapping"]),
        (base(variants=[{"id": "Bad_ID", "name": "甲", "colors": {"skin": "#cf9668"}}]),
         ["variant #1", "lowercase slug"]),
        (base(variants=[
            {"id": "dup", "name": "甲", "colors": {"skin": "#cf9668"}},
            {"id": "dup", "name": "乙", "colors": {"skin": "#f7d9bd"}},
        ]), ["duplicate variant id 'dup'"]),
        (base(variants=[{"id": "alpha", "name": "甲", "colors": {"hat": "#cf9668"}}]),
         ["unknown role 'hat'", "skin, cloth, accent"]),
        (base(variants=[{"id": "alpha", "name": "甲", "colors": {"skin": "not-a-hex"}}]),
         ["not-a-hex", "skin", "available"]),
        (base(variants=[{"id": "alpha", "name": "甲", "colors": {"skin": "#12345"}}]),
         ["#12345", "must look like #rrggbb"]),
        (base(variants=[{"id": "alpha", "name": "甲", "colors": {"skin": "#cf9668"}, "fx": {"glow": "#ffffff"}}]),
         ["fx key 'glow' is not supported", "hitflash"]),
        (base(variants=[]), ["non-empty 'variants' list"]),
        (base(schema="something-else"), ["unsupported cast schema"]),
        (base(tolerance=2.0), ["tolerance must be between 0 and 0.5"]),
        (base(id="Not A Slug"), ["must match", "Not A Slug"]),
    ]
    for index, (payload, fragments) in enumerate(cases):
        cast_file = _write_json(tmp_path / f"cast-{index}.json", payload)
        out = tmp_path / f"out-{index}"
        stderr = _err(
            _run(
                "--frames", frames_dir, "--cast", cast_file, "--out", out,
                "--count", "1", "--no-contact-sheet", "--dry-run",
            ),
            *fragments,
        )
        assert "Traceback" not in stderr
        assert not out.exists(), f"case {index} must not write output"


# ---------------------------------------------------------------------------
# Enemy pack: tiers, fx hints, prompt files
# ---------------------------------------------------------------------------


def test_enemy_pack_tiers_fx_and_prompt_outputs(tmp_path, frames_dir):
    out = tmp_path / "out"
    prompts_json = tmp_path / "prompts.json"
    prompts_txt = out / "prompts.txt"
    _ok(
        _run(
            "--frames", frames_dir, "--preset", "enemy", "--out", out, "--count", "6",
            "--prompts-out", prompts_json,
        )
    )
    manifest = _manifest(out)
    variants = manifest["variants"]
    assert [v["id"] for v in variants] == [a["id"] for a in ENEMY_ARCHETYPES[:6]]
    assert [v["tier"] for v in variants] == [a["tier"] for a in ENEMY_ARCHETYPES[:6]]
    assert [v["tier"] for v in variants] == ["minion", "minion", "minion", "minion", "elite", "elite"]
    assert manifest["cast"]["name"] == "妖物" and manifest["cast"]["nameEn"] == "Enemy"
    for variant, arch in zip(variants, ENEMY_ARCHETYPES[:6]):
        fx = arch["fx"]
        assert variant["fx"] == fx
        assert f"受击闪光 {fx['hitflash']}；" in variant["prompt"]["zh"]
        assert f"强调光效 {fx['accent']}；" in variant["prompt"]["zh"]
        assert f"Hit-flash colour {fx['hitflash']}; " in variant["prompt"]["en"]
        assert f"accent glow {fx['accent']}; " in variant["prompt"]["en"]
        # hitflash colour appears in the prompt hint; silhouette hint is only used without hitflash
        assert "剪影底色" not in variant["prompt"]["zh"]
        expected = {role: _token_hex(role, token) for role, token in arch["colors"].items()}
        assert variant["colors"] == expected
        frame = _pixels(out / arch["id"] / "idle_00.png")
        assert tuple(frame[CLOTH_PX[1], CLOTH_PX[0]]) == (*_hex(expected["cloth"]), 255)

    # shared luts rows are built from the first variant's hit-flash/silhouette hints
    luts = json.loads((out / "imp" / "luts.json").read_text(encoding="utf-8"))
    first_fx = ENEMY_ARCHETYPES[0]["fx"]
    assert luts["size"] == 4
    assert [c.lower() for c in luts["luts"]["hitflash"]["colors"]] == [first_fx["hitflash"]] * luts["size"]
    assert [c.lower() for c in luts["luts"]["silhouette"]["colors"]] == [first_fx["silhouette"]] * luts["size"]
    assert luts["luts"]["frozen"]["colors"]

    # JSON prompts file: full structured payload for downstream image APIs
    payload = json.loads(prompts_json.read_text(encoding="utf-8"))
    assert payload["schema"] == "generate2dsprite.npc_prompts.v1"
    assert payload["schemaVersion"] == 1
    assert payload["tool"]["name"] == "batch_variants"
    assert payload["preset"] == "enemy"
    assert payload["title"] == "妖物" and payload["titleEn"] == "Enemy"
    assert payload["seed"] == 0 and payload["count"] == 6
    assert [p["id"] for p in payload["prompts"]] == [v["id"] for v in variants]
    for item, variant in zip(payload["prompts"], variants):
        assert item["name"] == variant["name"] and item["nameEn"] == variant["nameEn"]
        assert item["role"] == variant["role"] and item["tags"] == variant["tags"]
        assert item["colors"] == variant["colors"]
        assert item["prompt"] == variant["prompt"]
    artifacts = {a["kind"]: a for a in manifest["artifacts"]}
    assert artifacts["prompts"]["path"] == "../prompts.json"
    assert artifacts["prompts"]["external"] is True
    assert artifacts["prompts"]["format"] == "json"
    assert artifacts["prompts"]["sha256"] == _sha(prompts_json)
    assert artifacts["prompts"]["bytes"] == prompts_json.stat().st_size

    # text prompts file inside --out
    _ok(
        _run(
            "--frames", frames_dir, "--preset", "enemy", "--out", out, "--count", "6",
            "--prompts-out", prompts_txt,
        )
    )
    manifest = _manifest(out)
    text = prompts_txt.read_text(encoding="utf-8")
    assert text.startswith("# NPC variant prompts — 妖物 (Enemy)\n")
    assert "# pack: enemy | seed: 0 | variants: 6\n" in text
    for variant in manifest["variants"]:
        assert f"[{variant['id']}] {variant['name']} / {variant['nameEn']} " in text
        assert f"  zh: {variant['prompt']['zh']}\n" in text
        assert f"  en: {variant['prompt']['en']}\n" in text
    assert "  colors: skin=" in text and "cloth=" in text and "accent=" in text
    artifacts = {a["kind"]: a for a in manifest["artifacts"]}
    assert set(artifacts) == {"contactSheet", "prompts"}
    assert artifacts["prompts"]["path"] == "prompts.txt"
    assert artifacts["prompts"]["external"] is False
    assert artifacts["prompts"]["format"] == "text"
    assert artifacts["prompts"]["sha256"] == _sha(prompts_txt)
    # dropping the external prompts file on a later run does not delete files outside --out
    _ok(_run("--frames", frames_dir, "--preset", "enemy", "--out", out, "--count", "6"))
    assert prompts_json.is_file(), "files outside --out are never deleted"
    assert not prompts_txt.exists(), "owned prompts inside --out are cleaned up when no longer requested"
    assert {a["kind"] for a in _manifest(out)["artifacts"]} == {"contactSheet"}


# ---------------------------------------------------------------------------
# Input forms: sheet, glob, shared palette, quantization
# ---------------------------------------------------------------------------


def test_sheet_input_is_a_single_frame(tmp_path, frames_dir):
    sheet_file = frames_dir / "idle_00.png"
    sheet_sha = _sha(sheet_file)
    out = tmp_path / "out"
    summary = _ok(
        _run("--sheet", sheet_file, "--preset", "guard", "--out", out, "--count", "3")
    )
    manifest = _manifest(out)
    assert manifest["source"]["kind"] == "sheet"
    assert manifest["source"]["frames"] == [{
        "name": "idle_00.png", "input": "idle_00.png", "sha256": sheet_sha,
        "bytes": sheet_file.stat().st_size, "width": W, "height": H,
    }]
    assert manifest["source"]["sheet"] == {
        "name": "idle_00.png", "sha256": sheet_sha, "bytes": sheet_file.stat().st_size,
    }
    assert manifest["cast"]["name"] == "守卫" and manifest["cast"]["nameEn"] == "Guard"
    assert [v["id"] for v in manifest["variants"]] == [a["id"] for a in GUARD_ARCHETYPES[:3]]
    assert summary["variants"] == [a["id"] for a in GUARD_ARCHETYPES[:3]]
    for variant, arch in zip(manifest["variants"], GUARD_ARCHETYPES[:3]):
        assert [f["frame"] for f in variant["files"]] == ["idle_00.png"]
        assert variant["files"][0]["path"] == f"{arch['id']}/idle_00.png"
        expected = {role: _token_hex(role, token) for role, token in arch["colors"].items()}
        assert variant["colors"] == expected
        frame = _pixels(out / arch["id"] / "idle_00.png")
        assert tuple(frame[CLOTH_PX[1], CLOTH_PX[0]]) == (*_hex(expected["cloth"]), 255)
        assert not np.array_equal(frame, _pixels(sheet_file))
    assert (out / "contact_sheet.png").is_file()
    assert _sha(sheet_file) == sheet_sha, "sheet input must not be modified"


def test_frames_glob_matches_directory_input(tmp_path, frames_dir):
    out_dir = tmp_path / "out-dir"
    out_glob = tmp_path / "out-glob"
    _ok(_run("--frames", frames_dir, "--preset", "villager", "--out", out_dir, "--count", "4", "--no-contact-sheet"))
    _ok(_run("--frames", str(frames_dir / "*.png"), "--preset", "villager", "--out", out_glob, "--count", "4", "--no-contact-sheet"))
    assert _tree(out_glob) == _tree(out_dir)
    assert _manifest(out_glob) == _manifest(out_dir)
    # a glob referencing files from two directories sorts naturally by name
    other = tmp_path / "frames2"
    other.mkdir()
    _make_frame(1).save(other / "idle_10.png")
    _make_frame(0).save(other / "idle_11.png")
    out_multi = tmp_path / "out-multi"
    _ok(_run("--frames", str(tmp_path / "frames*" / "idle_*.png"), "--preset", "villager", "--out", out_multi, "--count", "1", "--no-contact-sheet"))
    assert [f["name"] for f in _manifest(out_multi)["source"]["frames"]] == [
        "idle_00.png", "idle_01.png", "idle_10.png", "idle_11.png"
    ]
    assert len(list((out_multi / "farmer").glob("idle_*.png"))) == 4
    # two inputs that would map to the same output name are rejected cleanly
    for name in ("a", "b"):
        (tmp_path / "dupsrc" / name).mkdir(parents=True)
        _make_frame(0).save(tmp_path / "dupsrc" / name / "idle_00.png")
    _err(
        _run("--frames", str(tmp_path / "dupsrc" / "*" / "idle_00.png"), "--preset", "villager", "--out", tmp_path / "out-dup"),
        "would write the same output frame 'idle_00.png'",
    )
    assert not (tmp_path / "out-dup").exists()


def test_shared_palette_quantize_and_snap(tmp_path, frames_dir):
    # shared palette missing the outline -> clear error before any output
    small = {
        "schema": "generate2dsprite.palette.v1",
        "name": "Too Small",
        "colors": ["#3f6f8f", "#d9a441", "#f0c8a0"],
    }
    small_file = _write_json(tmp_path / "small-palette.json", small)
    out_small = tmp_path / "out-small"
    stderr = _err(
        _run(
            "--frames", frames_dir, "--preset", "villager", "--out", out_small,
            "--count", "3", "--palette", small_file,
        ),
        "missing from the shared palette",
        "#202028",
        "--quantize",
    )
    assert not out_small.exists()

    # shared palette + --quantize + --snap: base frames snap into the palette, every target lands on it
    shared = {
        "schema": "generate2dsprite.palette.v1",
        "name": "NPC Shared",
        "colors": ["#202028", "#3f6f8f", "#d9a441", "#f0c8a0", "#7a1f1f", "#e8e0c8", "#2f4f4f"],
    }
    shared_file = _write_json(tmp_path / "shared-palette.json", shared)
    out = tmp_path / "out-shared"
    _ok(
        _run(
            "--frames", frames_dir, "--preset", "villager", "--out", out, "--count", "6",
            "--palette", shared_file, "--quantize", "--snap", "--no-contact-sheet",
        )
    )
    manifest = _manifest(out)
    palette = manifest["palette"]
    assert palette["mode"] == "shared"
    assert palette["name"] == "NPC Shared"
    assert palette["quantize"] is True and palette["snap"] is True
    assert palette["colorCount"] == len(shared["colors"])
    assert set(palette["colors"]) == set(shared["colors"])
    allowed = {c.lower() for c in shared["colors"]}
    for entry in manifest["baseColors"]:
        assert entry["found"] is True
        assert set(entry["resolved"]) <= allowed
    triples = set()
    for variant in manifest["variants"]:
        for role, value in variant["colors"].items():
            assert value in allowed, f"{variant['id']} {role} {value} is off the shared palette"
            assert value != _hexstr(BASE_ROLES[role])
        triples.add(tuple(sorted(variant["colors"].values())))
        for transform in variant["transforms"]:
            assert transform["to"] in allowed
            assert transform["from"] in allowed
    assert len(triples) == 6

    # learned quantization without a shared palette
    out_learned = tmp_path / "out-learned"
    _ok(
        _run(
            "--frames", frames_dir, "--preset", "enemy", "--out", out_learned,
            "--count", "4", "--quantize", "--colors", "8", "--no-contact-sheet",
        )
    )
    manifest = _manifest(out_learned)
    assert manifest["palette"]["mode"] == "learned"
    assert manifest["palette"]["name"] == "quantized-8"
    assert manifest["palette"]["quantize"] is True
    assert manifest["options"]["quantizeColors"] == 8
    assert 2 <= manifest["palette"]["colorCount"] <= 8
    assert all(entry["found"] for entry in manifest["baseColors"])
    for variant in manifest["variants"]:
        assert len(variant["transforms"]) == 3
        for role, value in variant["colors"].items():
            assert value != _hexstr(BASE_ROLES[role])
            assert HEX_RE.match(value)
        frame = _pixels(out_learned / variant["id"] / "idle_00.png")
        assert not np.array_equal(frame, _pixels(frames_dir / "idle_00.png"))


def test_tiny_shared_palette_with_snap_warns_instead_of_silently_collapsing(tmp_path, frames_dir):
    """--snap can only land on palette colours; with a palette too small to spread the cast,
    variants that collapse onto an already used per-role colour set must be reported."""
    tiny = {
        "schema": "generate2dsprite.palette.v1",
        "name": "Tiny",
        "colors": ["#202028", "#3f6f8f", "#d9a441", "#f0c8a0"],
    }
    tiny_file = _write_json(tmp_path / "tiny-palette.json", tiny)
    out = tmp_path / "out-tiny"
    summary = _ok(
        _run(
            "--frames", frames_dir, "--preset", "enemy", "--out", out, "--count", "10",
            "--palette", tiny_file, "--quantize", "--snap", "--no-contact-sheet",
        )
    )
    manifest = _manifest(out)
    warnings = manifest["warnings"]
    assert warnings, "a 4-colour palette cannot keep 10 enemy variants distinct; a warning is expected"
    assert summary["warnings"] == warnings
    allowed = {c.lower() for c in tiny["colors"]}
    signatures: dict[tuple[str, ...], list[str]] = {}
    for variant in manifest["variants"]:
        for role, value in variant["colors"].items():
            assert value in allowed, f"{variant['id']} {role} {value} is off the shared palette"
            assert value != _hexstr(BASE_ROLES[role]), "every role must still move off its base colour"
        signature = tuple(variant["colors"][role] for role in ("skin", "cloth", "accent"))
        signatures.setdefault(signature, []).append(variant["id"])
    duplicates = {vid for ids in signatures.values() if len(ids) > 1 for vid in ids}
    assert duplicates, "this tiny palette is expected to produce at least one colliding pair"
    warned: set[str] = set()
    pattern = re.compile(
        r"^variant '([a-z0-9][a-z0-9_-]*)' resolves to the same palette colours as "
        r"'([a-z0-9][a-z0-9_-]*)' \(([^)]*)\); use a larger shared palette or drop --snap"
    )
    for warning in warnings:
        match = pattern.match(warning)
        assert match, warning
        assert match.group(1) != match.group(2)
        warned.add(match.group(1))
        # the listed palette colours are the signature both variants converged on
        listed = {part.strip() for part in match.group(3).split(",")}
        warned_variant = next(v for v in manifest["variants"] if v["id"] == match.group(1))
        assert listed == set(warned_variant["colors"].values())
    assert warned <= duplicates
    for ids in signatures.values():
        if len(ids) > 1:
            assert set(ids) & warned, f"colliding variants {ids} were not reported in warnings"
    # the warning is informational: outputs are still written and usable
    for variant in manifest["variants"]:
        assert (out / variant["id"] / "idle_00.png").is_file()
        assert _sha(out / variant["id"] / "idle_00.png") == variant["files"][0]["sha256"]
    assert not (out / "contact_sheet.png").exists()


# ---------------------------------------------------------------------------
# Error handling / output ownership
# ---------------------------------------------------------------------------


def _assert_argparse_error(result, *fragments):
    assert result.returncode == 2, f"expected exit 2, got {result.returncode}: {result.stderr}"
    assert "usage:" in result.stderr
    for fragment in fragments:
        assert fragment in result.stderr, f"{fragment!r} not in:\n{result.stderr}"


def test_argparse_errors_are_clean(tmp_path, frames_dir):
    base = [str(SCRIPT), "--frames", str(frames_dir), "--preset", "villager", "--out", str(tmp_path / "o")]
    _assert_argparse_error(run_cli([*base, "--count", "0"]), "expected a positive integer")
    _assert_argparse_error(run_cli([*base, "--count", "-3"]), "expected a positive integer")
    _assert_argparse_error(run_cli([*base, "--colors", "8"]), "--colors only applies together with --quantize")
    _assert_argparse_error(
        run_cli([*base, "--quantize", "--colors", "8", "--palette", str(tmp_path / "p.json")]),
        "--colors cannot be combined with --palette",
    )
    _assert_argparse_error(
        run_cli([*base, "--quantize", "--colors", "1"]), "--colors must be between 2 and 256"
    )
    _assert_argparse_error(run_cli([*base, "--tolerance", "0.9"]), "--tolerance must be between 0 and 0.5")
    _assert_argparse_error(
        run_cli([*base, "--sheet", str(frames_dir / "idle_00.png")]), "--frames and --sheet cannot be combined"
    )
    _assert_argparse_error(
        run_cli([*base, "--cast", str(tmp_path / "c.json")]), "--preset and --cast cannot be combined"
    )
    _assert_argparse_error(
        run_cli([str(SCRIPT), "--frames", str(frames_dir), "--out", str(tmp_path / "o")]),
        "one of --preset or --cast is required",
    )
    _assert_argparse_error(
        run_cli([str(SCRIPT), "--preset", "villager", "--out", str(tmp_path / "o")]),
        "one of --frames or --sheet is required",
    )
    _assert_argparse_error(
        run_cli([str(SCRIPT), "--frames", str(frames_dir), "--preset", "villager"]),
        "--out is required",
    )
    assert not (tmp_path / "o").exists()


def test_tool_errors_are_clean(tmp_path, frames_dir):
    out = tmp_path / "out"
    _err(
        _run("--frames", frames_dir, "--preset", "dragon", "--out", out),
        "unknown preset pack 'dragon'",
        "cultivator, enemy, guard, merchant, villager",
    )
    _err(
        _run("--frames", tmp_path / "missing", "--preset", "villager", "--out", out, "--dry-run"),
        "no frames matched",
    )
    empty = tmp_path / "empty"
    empty.mkdir()
    _err(
        _run("--frames", empty, "--preset", "villager", "--out", out, "--dry-run"),
        "no PNG frames found in directory",
    )
    _err(
        _run("--frames", str(tmp_path / "nope-*.png"), "--preset", "villager", "--out", out, "--dry-run"),
        "no frames matched",
    )
    _err(
        _run("--sheet", tmp_path / "missing.png", "--preset", "villager", "--out", out, "--dry-run"),
        "sheet not found",
    )
    _err(
        _run("--frames", frames_dir, "--preset", "villager", "--out", out, "--palette", tmp_path / "missing.json"),
        "palette file not found",
    )
    _err(
        _run(
            "--frames", frames_dir, "--preset", "villager", "--out", out,
            "--font", tmp_path / "missing.ttf",
        ),
        "font file not found",
    )
    _err(
        _run(
            "--frames", frames_dir, "--preset", "villager", "--out", out,
            "--presets-file", tmp_path / "missing-presets.json", "--dry-run",
        ),
        "preset file not found",
    )
    _err(
        _run("--frames", frames_dir, "--cast", tmp_path / "missing-cast.json", "--out", out, "--dry-run"),
        "cast file not found",
    )
    assert not out.exists()


def test_output_ownership_and_source_protection(tmp_path, frames_dir):
    # non-empty directory without our manifest is never touched
    out = tmp_path / "occupied"
    out.mkdir()
    keep = out / "keep.txt"
    keep.write_text("mine", encoding="utf-8")
    _err(
        _run("--frames", frames_dir, "--preset", "villager", "--out", out),
        "not empty and has no manifest.json from batch_variants",
    )
    assert keep.read_text(encoding="utf-8") == "mine"
    assert {p.name for p in out.iterdir()} == {"keep.txt"}
    assert not (out / "manifest.json").exists()

    # foreign manifest.json (other tool/schema) is never overwritten
    foreign = tmp_path / "foreign"
    foreign.mkdir()
    (foreign / "manifest.json").write_text(
        json.dumps({"schema": "some.other.tool.v1", "tool": {"name": "other"}}), encoding="utf-8"
    )
    sentinel = foreign / "sentinel.png"
    sentinel.write_bytes(b"not a png")
    before = _tree(foreign)
    _err(
        _run("--frames", frames_dir, "--preset", "villager", "--out", foreign),
        "was not written by batch_variants",
    )
    assert _tree(foreign) == before

    # --out pointing at the frame directory is refused even if it is empty of our files
    frames_before = _tree(frames_dir)
    _err(
        _run("--frames", frames_dir, "--preset", "villager", "--out", frames_dir),
        "--out must not be the same directory as --frames",
    )
    assert _tree(frames_dir) == frames_before

    # --out pointing at a file is refused
    target_file = tmp_path / "a-file"
    target_file.write_text("x", encoding="utf-8")
    _err(
        _run("--frames", frames_dir, "--preset", "villager", "--out", target_file),
        "exists and is not a directory",
    )
    assert target_file.read_text(encoding="utf-8") == "x"

    # an owned output directory may be rerun, and a corrupted manifest / owned dirs are handled
    out_ok = tmp_path / "owned"
    _ok(_run("--frames", frames_dir, "--preset", "villager", "--out", out_ok, "--count", "2"))
    assert {p.name for p in out_ok.iterdir()} == {"farmer", "fisherman", "manifest.json", "contact_sheet.png"}
    # an unrelated stray file in an owned directory survives rerun cleanup, while stale owned dirs do not
    stray = out_ok / "notes.txt"
    stray.write_text("keep", encoding="utf-8")
    _ok(_run("--frames", frames_dir, "--preset", "villager", "--out", out_ok, "--count", "1"))
    assert stray.read_text(encoding="utf-8") == "keep"
    assert not (out_ok / "fisherman").exists()
    assert {p.name for p in out_ok.iterdir()} == {"farmer", "manifest.json", "contact_sheet.png", "notes.txt"}
    # a non-directory sitting where an owned variant directory belongs is a clean error
    shutil.rmtree(out_ok / "farmer")
    (out_ok / "farmer").write_text("file instead of dir", encoding="utf-8")
    stderr = _err(
        _run("--frames", frames_dir, "--preset", "villager", "--out", out_ok, "--count", "1"),
        "cannot write variant 'farmer'",
        "exists and is not a directory",
    )
    assert "Traceback" not in stderr
    assert (out_ok / "farmer").read_text(encoding="utf-8") == "file instead of dir"
    assert (out_ok / "notes.txt").read_text(encoding="utf-8") == "keep"


# ---------------------------------------------------------------------------
# Importable pure helpers (module-level regression tests)
# ---------------------------------------------------------------------------


@pytest.fixture
def module():
    return load_script(SKILL, NAME)


def _token_cast(module):
    presets_data, presets_defaults, packs = module.load_presets(None)
    cast = module.load_cast(
        type("Args", (), {"preset": "villager", "cast": None})(),
        presets_data, presets_defaults, packs,
    )
    return cast


def _derived_palette(module, frames_dir):
    args = type("Args", (), {"palette": None, "quantize": False, "colors": None, "snap": False, "seed": 0})()
    frames, _source = module.load_frames(type("Args", (), {"sheet": None, "frames": str(frames_dir)})())
    presets_data, _defaults, _packs = module.load_presets(None)
    palette, info, snap = module.prepare_palette(frames, args, presets_data)
    return frames, palette, info


def test_module_helpers_are_deterministic_and_pure(tmp_path, frames_dir, module):
    import forge_palette as fp

    frames, palette, info = _derived_palette(module, frames_dir)
    assert info["mode"] == "derived" and info["colorCount"] == 4 and info["quantize"] is False and info["snap"] is False
    assert [f["name"] for f in frames] == ["idle_00.png", "idle_01.png"]

    cast = _token_cast(module)
    assert cast["id"] == "villager" and cast["title"] == "村民"
    entries, warnings = module.resolve_base_colors(palette, cast)
    assert warnings == []
    by_role = {entry["role"]: entry for entry in entries}
    assert by_role["skin"]["resolved"] == ["#f0c8a0"]
    assert by_role["cloth"]["resolved"] == ["#3f6f8f"]
    assert by_role["accent"]["resolved"] == ["#d9a441"]

    # token resolution
    assert module.resolve_variant_color("tan", "skin", cast, "test") == (
        "#cf9668", "tan", POOLS["skin"]["tan"]["zh"], POOLS["skin"]["tan"]["en"]
    )
    assert module.resolve_variant_color("#AbCdEf", "skin", cast, "test") == ("#abcdef", None, "", "")
    with pytest.raises(module.ToolError) as excinfo:
        module.resolve_variant_color("nope", "skin", cast, "test")
    assert "colour token 'nope'" in str(excinfo.value) and "available:" in str(excinfo.value)

    # deterministic unit floats
    u1 = module._unit_floats(0, 0, "villager", "farmer", "skin")
    u2 = module._unit_floats(0, 0, "villager", "farmer", "skin")
    assert u1 == u2 and len(u1) == 3 and all(-1.0 <= v <= 1.0 for v in u1)
    assert u1 != module._unit_floats(1, 0, "villager", "farmer", "skin")
    assert u1 != module._unit_floats(0, 0, "villager", "farmer", "cloth")
    assert u1 != module._unit_floats(0, 0, "villager", "fisherman", "skin")

    # jitter stays inside the OKLab safety envelope for every corner of the unit cube and every role
    jitter = {"lightness": 0.035, "chroma": 0.1, "hue": 6.0}
    lab = module._rgb_to_lab((207, 150, 104))
    for role in ("skin", "cloth", "accent", "unknown-role"):
        for u in itertools.product((-1.0, 0.0, 1.0), repeat=3):
            out_lab = module._jitter_lab(lab, u, jitter, role)
            assert 0.05 - 1e-6 <= float(out_lab[0]) <= 0.97 + 1e-6
            assert math.hypot(float(out_lab[1]), float(out_lab[2])) <= 0.37 + 1e-6
            rgb = module._lab_to_rgb(out_lab)
            assert all(isinstance(c, int) and 0 <= c <= 255 for c in rgb)

    # forced distinctness: non-snap nudges off-palette, snap stays on palette
    pal = fp.as_palette(["#202028", "#3f6f8f", "#d9a441", "#f0c8a0", "#7a1f1f", "#e8e0c8", "#4a8a6a"])
    base = (63, 111, 143)
    cand, actual, forced = module._force_distinct(pal, base, (122, 31, 31), False)
    assert (cand, actual, forced) == ((122, 31, 31), (122, 31, 31), False)
    cand, actual, forced = module._force_distinct(pal, base, base, False)
    assert forced is True and cand == actual and actual != base
    palette_rgb = {tuple(int(c) for c in row[:3]) for row in pal.rgb[pal.usable]}
    for _ in range(1):
        cand, actual, forced = module._force_distinct(pal, base, base, True)
        assert forced is True and actual != base and actual in palette_rgb

    # planning + LUT building are pure and reproducible
    plans, plan_warnings = module.plan_variants(cast, 10, 0, palette, entries, False)
    assert plan_warnings == [] and len(plans) == 10
    assert [p["id"] for p in plans] == [a["id"] for a in VILLAGER_ARCHETYPES]
    assert plans[0]["colors"] == {
        "skin": _token_hex("skin", "tan"),
        "cloth": _token_hex("cloth", "field-green"),
        "accent": _token_hex("accent", "straw"),
    }
    assert plans[0]["round"] == 0 and plans[0]["seedOffset"] == 100
    assert all(t["jittered"] is False and t["forcedDistinct"] is False for t in plans[0]["transforms"])
    lut_doc, tables = module.build_variant_luts(palette, plans, False)
    assert lut_doc["rows"][4:] == [f"skin-{a['id']}" for a in VILLAGER_ARCHETYPES]
    assert len(tables) == len(lut_doc["rows"]) and all(t.shape == (256, 4) for t in tables)
    table_by_row = dict(zip(lut_doc["rows"], tables))

    # bake_frame: recolours by LUT row, preserves alpha exactly, zeroes hidden rgb
    arr = frames[0]["array"]
    baked = module.bake_frame(arr, palette, table_by_row["skin-farmer"])
    assert baked.shape == arr.shape and baked.dtype == np.uint8
    assert np.array_equal(baked[..., 3], arr[..., 3])
    skin_target = _token_hex("skin", "tan")
    cloth_target = _token_hex("cloth", "field-green")
    accent_target = _token_hex("accent", "straw")
    assert tuple(baked[SKIN_PX[1], SKIN_PX[0]]) == (*_hex(skin_target), 255)
    assert tuple(baked[CLOTH_PX[1], CLOTH_PX[0]]) == (*_hex(cloth_target), 255)
    assert tuple(baked[ACCENT_PX[1], ACCENT_PX[0]]) == (*_hex(accent_target), 255)
    assert tuple(baked[OUTLINE_PX[1], OUTLINE_PX[0]]) == (*OUTLINE, 255)
    assert tuple(baked[0, 0]) == (0, 0, 0, 0)
    assert tuple(baked[SEMI_SKIN_PX[1], SEMI_SKIN_PX[0]]) == (*_hex(skin_target), 128)
    assert tuple(baked[SEMI_CLOTH_PX[1], SEMI_CLOTH_PX[0]]) == (*_hex(cloth_target), 64)
    assert not np.array_equal(baked, arr)

    # expand_frame_inputs: dir, single file and glob
    assert [p.name for p in module.expand_frame_inputs(frames_dir)] == ["idle_00.png", "idle_01.png"]
    assert [p.name for p in module.expand_frame_inputs(str(frames_dir / "*.png"))] == ["idle_00.png", "idle_01.png"]
    assert [p.name for p in module.expand_frame_inputs(frames_dir / "idle_01.png")] == ["idle_01.png"]
    with pytest.raises(module.ToolError):
        module.expand_frame_inputs(str(frames_dir / "*.jpg"))
    with pytest.raises(module.ToolError):
        module.expand_frame_inputs(str(tmp_path / "missing-dir"))

    # load_presets: built-in data validates, a bogus schema is rejected
    data, _defaults, packs = module.load_presets(None)
    assert data["schema"] == "generate2dsprite.npc_presets.v1" and set(packs) == {
        "villager", "guard", "cultivator", "enemy", "merchant"
    }
    bad = tmp_path / "bad-presets.json"
    bad.write_text(json.dumps({"schema": "wrong", "packs": {}}), encoding="utf-8")
    with pytest.raises(module.ToolError) as excinfo:
        module.load_presets(bad)
    assert "unsupported preset schema" in str(excinfo.value)


def test_resolve_base_colors_detects_duplicate_claims(module):
    import forge_palette as fp

    pal = fp.as_palette(["#202028", "#3f6f8f", "#d9a441", "#f0c8a0"])
    cast = {
        "baseColors": {"skin": "#f0c8a0", "cloth": "#f0c8a0"},
        "tolerance": 0.1,
    }
    with pytest.raises(module.ToolError) as excinfo:
        module.resolve_base_colors(pal, cast)
    message = str(excinfo.value)
    assert "both resolve to palette index 3" in message and "#f0c8a0" in message
    assert "distinct base colour" in message

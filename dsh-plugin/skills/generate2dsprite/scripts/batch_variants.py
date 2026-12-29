#!/usr/bin/env python3
"""Batch NPC recolour variants from one action skeleton.

One set of base frames (or a single sprite sheet) is recoloured into a cast of
NPCs (villagers, guards, cultivators, enemies, merchants, ...) through the
existing palette LUT mechanism: every variant gets a ``skin-<variant-id>`` row
that maps the base sprite's skin / cloth / accent colours to that archetype's
palette.  Nothing is synthesised: silhouette, pose and pixel grid stay exactly
those of the base frames.

Usage:
    python batch_variants.py --frames path/to/action --preset villager --out out/npc
    python batch_variants.py --sheet hero.png --preset enemy --count 10 --out out/enemies
    python batch_variants.py --frames base --cast my_cast.json --out out/custom
    python batch_variants.py --list-presets

Python 3.10+, stdlib + Pillow + numpy (same dependencies as palette_tool.py).
"""

from __future__ import annotations

import argparse
import glob
import hashlib
import json
import math
import os
import re
import shutil
import sys
from pathlib import Path

try:
    import numpy as np
    from PIL import Image, ImageDraw, ImageFont
except ModuleNotFoundError as exc:  # pragma: no cover - dependency guard
    _missing = exc.name or str(exc)
    print(
        f"error: missing Python module '{_missing}'; install with: "
        "python -m pip install numpy Pillow",
        file=sys.stderr,
    )
    raise SystemExit(1)

_SCRIPT_DIR = Path(__file__).resolve().parent
if str(_SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPT_DIR))

import forge_core  # noqa: E402
import forge_palette as fp  # noqa: E402


TOOL_NAME = "batch_variants"
TOOL_VERSION = forge_core.FORGE_PACKAGE_VERSION
MANIFEST_SCHEMA = "generate2dsprite.npc_variants.v1"
MANIFEST_SCHEMA_VERSION = 1
CAST_SCHEMA = "generate2dsprite.npc_cast.v1"
VARIANT_SCHEMA = "generate2dsprite.npc_variant.v1"
PRESET_SCHEMA = "generate2dsprite.npc_presets.v1"
PROMPTS_SCHEMA = "generate2dsprite.npc_prompts.v1"

PRESETS_PATH = _SCRIPT_DIR.parent / "references" / "npc-presets.json"

ID_RE = re.compile(r"^[a-z0-9][a-z0-9_-]*$")
ZERO_HASH = "0" * 64
ROLE_LABELS = {
    "skin": ("皮肤", "skin"),
    "cloth": ("布衣", "cloth"),
    "accent": ("点缀", "accent"),
    "trim": ("滚边", "trim"),
    "metal": ("金属", "metal"),
    "hair": ("发饰", "hair"),
}
ROLE_JITTER_SCALE = {
    "skin": {"lightness": 0.6, "chroma": 0.6, "hue": 0.35},
}
JITTER_LIMITS = {
    "lightness": (0.0, 0.12),
    "chroma": (0.0, 0.3),
    "hue": (0.0, 20.0),
}
CJK_FONT_HINTS = (
    "msyh", "simhei", "simsun", "deng", "notocjk", "notosanscjk",
    "notoserifcjk", "sourcehansans", "sourcehanserif", "wqy", "pingfang",
    "stheiti", "hiragino", "arial unicode", "droidsansfallback", "unifont",
)
FONT_CANDIDATES = {
    "win32": [
        r"C:\Windows\Fonts\msyh.ttc",
        r"C:\Windows\Fonts\msyhbd.ttc",
        r"C:\Windows\Fonts\simhei.ttf",
        r"C:\Windows\Fonts\simsun.ttc",
        r"C:\Windows\Fonts\Deng.ttf",
    ],
    "darwin": [
        "/System/Library/Fonts/PingFang.ttc",
        "/System/Library/Fonts/STHeiti Medium.ttc",
        "/Library/Fonts/Arial Unicode.ttf",
    ],
    "linux": [
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ],
}

SHEET_BG = (31, 36, 48, 255)
SHEET_CELL = (43, 50, 66, 255)
SHEET_CELL_BORDER = (72, 84, 110, 255)
SHEET_CHECKER_A = (58, 67, 86, 255)
SHEET_CHECKER_B = (47, 55, 72, 255)
SHEET_TITLE = (240, 232, 210, 255)
SHEET_NAME = (244, 240, 230, 255)
SHEET_META = (168, 180, 200, 255)


class ToolError(ValueError):
    """A user-facing error (reported by forge_core.run_cli as ``error: ...``)."""


# ---------------------------------------------------------------------------
# Small generic helpers
# ---------------------------------------------------------------------------


def _pick(mapping, *names, default=None):
    for name in names:
        if name in mapping:
            return mapping[name]
    return default


def _as_hex(value, what):
    """Parse ``#rgb`` / ``#rrggbb`` into a lowercase ``#rrggbb`` string."""
    if not isinstance(value, str):
        raise ToolError(f"{what} must be a hex colour string, got {type(value).__name__}")
    text = value.strip()
    if not text.startswith("#"):
        raise ToolError(f"{what} must look like #rrggbb, got {value!r}")
    body = text[1:]
    if len(body) == 3:
        body = "".join(ch * 2 for ch in body)
    if len(body) != 6 or any(ch not in "0123456789abcdefABCDEF" for ch in body):
        raise ToolError(f"{what} must look like #rrggbb, got {value!r}")
    return "#" + body.lower()


def _rgb_from_hex(hex_color):
    return (int(hex_color[1:3], 16), int(hex_color[3:5], 16), int(hex_color[5:7], 16))


def _hex_from_rgb(rgb):
    return "#%02x%02x%02x" % (int(rgb[0]), int(rgb[1]), int(rgb[2]))


def _natural_key(path):
    return [int(part) if part.isdigit() else part.lower() for part in re.split(r"(\d+)", path.name)]


def _sha256_file(path):
    return forge_core.sha256_file(path)


def _file_bytes(path):
    return Path(path).stat().st_size


def _write_text_atomic(path, text):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    try:
        with open(temp, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(text)
        forge_core.replace_file(temp, path)
    finally:
        if temp.exists():
            try:
                temp.unlink()
            except OSError:
                pass


# ---------------------------------------------------------------------------
# Preset / cast loading
# ---------------------------------------------------------------------------


def load_presets(path=None):
    path = Path(path) if path else PRESETS_PATH
    if not path.is_file():
        raise ToolError(f"preset file not found: {path}")
    data = forge_core.read_json(path)
    if not isinstance(data, dict):
        raise ToolError(f"preset file {path.name} must contain a JSON object")
    schema = data.get("schema")
    if schema is not None and schema != PRESET_SCHEMA:
        raise ToolError(f"unsupported preset schema {schema!r}; expected {PRESET_SCHEMA!r}")
    packs = data.get("packs")
    if not isinstance(packs, dict) or not packs:
        raise ToolError("preset file must define a non-empty 'packs' object")
    defaults = data.get("defaults") or {}
    if not isinstance(defaults, dict):
        raise ToolError("preset 'defaults' must be an object")
    return data, defaults, packs


def _normalize_pool(role, raw_pool, where):
    if not isinstance(raw_pool, dict) or not raw_pool:
        raise ToolError(f"{where}: palette for role '{role}' must be a non-empty object")
    pool = {}
    for token, entry in raw_pool.items():
        if not ID_RE.match(str(token)):
            raise ToolError(f"{where}: palette token {token!r} for role '{role}' must match {ID_RE.pattern}")
        if isinstance(entry, str):
            pool[token] = {"hex": _as_hex(entry, f"{where}: palette {role}.{token}")}
        elif isinstance(entry, dict):
            pool[token] = {
                "hex": _as_hex(entry.get("hex"), f"{where}: palette {role}.{token}"),
                "zh": str(entry.get("zh", "")),
                "en": str(entry.get("en", "")),
            }
        else:
            raise ToolError(f"{where}: palette {role}.{token} must be a hex string or object with 'hex'")
    return pool


def _normalize_jitter(raw, fallback, where):
    if raw is None:
        return dict(fallback)
    if not isinstance(raw, dict):
        raise ToolError(f"{where}: 'jitter' must be an object")
    result = dict(fallback)
    for key in ("lightness", "chroma", "hue"):
        if key in raw:
            value = raw[key]
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise ToolError(f"{where}: jitter.{key} must be a number")
            low, high = JITTER_LIMITS[key]
            if not (low <= float(value) <= high) or math.isnan(float(value)):
                raise ToolError(
                    f"{where}: jitter.{key}={value} outside the safe range {low}..{high}"
                )
            result[key] = float(value)
    return result


def _normalize_tolerance(value, where):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ToolError(f"{where}: tolerance must be a number")
    value = float(value)
    if math.isnan(value) or value < 0 or value > 0.5:
        raise ToolError(f"{where}: tolerance must be between 0 and 0.5, got {value}")
    return value


def _normalize_base_colors(raw, where):
    if not isinstance(raw, dict) or not raw:
        raise ToolError(f"{where}: 'baseColors' must be a non-empty object")
    result = {}
    for role, value in raw.items():
        if not isinstance(role, str) or not ID_RE.match(role):
            raise ToolError(f"{where}: base colour role {role!r} must match {ID_RE.pattern}")
        result[role] = _as_hex(value, f"{where}: baseColors.{role}")
    return result


def _normalize_fx(raw, where):
    if raw is None:
        return None
    if not isinstance(raw, dict):
        raise ToolError(f"{where}: 'fx' must be an object")
    result = {}
    for key, value in raw.items():
        if key not in ("hitflash", "accent", "silhouette"):
            raise ToolError(
                f"{where}: fx key {key!r} is not supported (use hitflash, accent or silhouette)"
            )
        result[key] = _as_hex(value, f"{where}: fx.{key}")
    return result or None


def _normalize_archetype(raw, index, cast, where):
    if not isinstance(raw, dict):
        raise ToolError(f"{where}: variant #{index + 1} must be an object")
    raw_id = raw.get("id")
    if not isinstance(raw_id, str) or not ID_RE.match(raw_id):
        raise ToolError(
            f"{where}: variant #{index + 1} needs an 'id' matching {ID_RE.pattern} (lowercase slug)"
        )
    name = raw.get("name") or raw_id
    if not isinstance(name, str) or not name.strip():
        raise ToolError(f"{where}: variant '{raw_id}' needs a non-empty 'name'")
    name_en = _pick(raw, "nameEn", "name_en", default=name)
    if not isinstance(name_en, str) or not name_en.strip():
        name_en = name
    role = raw.get("role") or raw_id
    if not isinstance(role, str) or not role.strip():
        raise ToolError(f"{where}: variant '{raw_id}' has an invalid 'role'")
    tags = raw.get("tags") or []
    if not isinstance(tags, list) or any(not isinstance(tag, str) or not tag for tag in tags):
        raise ToolError(f"{where}: variant '{raw_id}' has invalid 'tags' (list of non-empty strings)")
    colors = _pick(raw, "colors", "colorMap", "color_map")
    if not isinstance(colors, dict) or not colors:
        raise ToolError(f"{where}: variant '{raw_id}' needs a non-empty 'colors' mapping")
    for color_role, value in colors.items():
        if color_role not in cast["baseColors"]:
            raise ToolError(
                f"{where}: variant '{raw_id}' maps unknown role '{color_role}'; "
                f"declared base roles: {', '.join(cast['baseColors'])}"
            )
        if not isinstance(value, str) or not value.strip():
            raise ToolError(
                f"{where}: variant '{raw_id}' colors.{color_role} must be a pool token or #hex colour"
            )
    seed_offset = _pick(raw, "seedOffset", "seed_offset", default=(index + 1) * 100)
    if isinstance(seed_offset, bool) or not isinstance(seed_offset, (int, float)):
        raise ToolError(f"{where}: variant '{raw_id}' seedOffset must be an integer")
    tier = raw.get("tier")
    if tier is not None and (not isinstance(tier, str) or not tier.strip()):
        raise ToolError(f"{where}: variant '{raw_id}' tier must be a string when present")
    return {
        "index": index,
        "id": raw_id,
        "name": name.strip(),
        "nameEn": name_en.strip(),
        "role": role.strip(),
        "tags": [tag.strip() for tag in tags],
        "tier": tier.strip() if isinstance(tier, str) else None,
        "colors": dict(colors),
        "fx": _normalize_fx(raw.get("fx"), f"{where}: variant '{raw_id}'"),
        "seedOffset": int(seed_offset),
        "promptZh": _pick(raw, "promptZh", "prompt_zh", default=None),
        "promptEn": _pick(raw, "promptEn", "prompt_en", default=None),
    }


def _apply_cast_common(cast, source, where, presets_defaults):
    """Merge shared palette / baseColors / jitter / tolerance settings."""
    base_colors_raw = _pick(source, "baseColors", "base_colors")
    if base_colors_raw is None:
        base_colors_raw = presets_defaults.get("baseColors")
    if base_colors_raw is None:
        raise ToolError(
            f"{where}: no base colours given; provide 'baseColors' in the cast file "
            "or set defaults.baseColors in the preset file"
        )
    cast["baseColors"] = _normalize_base_colors(base_colors_raw, where)

    palettes = {}
    default_palettes = presets_defaults.get("palettes") or {}
    if not isinstance(default_palettes, dict):
        raise ToolError("preset defaults.palettes must be an object")
    for role, pool in default_palettes.items():
        palettes[role] = _normalize_pool(role, pool, "presets defaults")
    extra_palettes = _pick(source, "palettes", "colorPools", "color_pools")
    if extra_palettes is not None:
        if not isinstance(extra_palettes, dict):
            raise ToolError(f"{where}: 'palettes' must be an object keyed by role")
        for role, pool in extra_palettes.items():
            merged = dict(palettes.get(role, {}))
            merged.update(_normalize_pool(role, pool, where))
            palettes[role] = merged
    cast["palettes"] = palettes

    default_jitter = _normalize_jitter(
        presets_defaults.get("jitter"), {"lightness": 0.035, "chroma": 0.1, "hue": 6.0},
        "presets defaults",
    )
    cast["jitter"] = _normalize_jitter(source.get("jitter"), default_jitter, where)

    raw_tolerance = source.get("tolerance")
    if raw_tolerance is None:
        raw_tolerance = presets_defaults.get("tolerance", 0.1)
    cast["tolerance"] = _normalize_tolerance(raw_tolerance, where)


def load_cast(args, presets_data, presets_defaults, packs):
    """Return a normalized cast description from ``--preset`` or ``--cast``."""
    if args.preset is not None:
        pack_id = args.preset
        if pack_id not in packs:
            raise ToolError(
                f"unknown preset pack {pack_id!r}; available: {', '.join(sorted(packs))}"
            )
        pack = packs[pack_id]
        where = f"preset '{pack_id}'"
        if not isinstance(pack, dict):
            raise ToolError(f"{where}: pack must be an object")
        archetypes = pack.get("archetypes")
        if not isinstance(archetypes, list) or not archetypes:
            raise ToolError(f"{where}: pack needs a non-empty 'archetypes' list")
        cast = {
            "kind": "preset",
            "id": pack_id,
            "title": pack.get("title") or pack.get("name") or pack_id,
            "titleEn": _pick(pack, "titleEn", "title_en", default=pack.get("nameEn") or pack_id),
            "description": pack.get("description") or "",
            "file": None,
        }
        # Pack-level settings override the global defaults.
        merged_defaults = dict(presets_defaults)
        for key in ("baseColors", "tolerance", "jitter"):
            if key in pack:
                merged_defaults[key] = pack[key]
        if "palettes" in pack and isinstance(pack["palettes"], dict):
            merged_palettes = dict(presets_defaults.get("palettes") or {})
            for role, pool in pack["palettes"].items():
                role_pool = dict(merged_palettes.get(role, {}))
                role_pool.update(pool if isinstance(pool, dict) else {})
                merged_palettes[role] = role_pool
            merged_defaults["palettes"] = merged_palettes
        _apply_cast_common(cast, pack, where, merged_defaults)
    else:
        cast_path = Path(args.cast).expanduser()
        if not cast_path.is_file():
            raise ToolError(f"cast file not found: {cast_path}")
        raw = forge_core.read_json(cast_path)
        if not isinstance(raw, dict):
            raise ToolError(f"cast file {cast_path.name} must contain a JSON object")
        where = f"cast file '{cast_path.name}'"
        schema = raw.get("schema")
        if schema is not None and schema != CAST_SCHEMA:
            raise ToolError(f"unsupported cast schema {schema!r}; expected {CAST_SCHEMA!r}")
        archetypes = raw.get("variants")
        if not isinstance(archetypes, list) or not archetypes:
            raise ToolError(f"{where}: cast file needs a non-empty 'variants' list")
        cast = {
            "kind": "file",
            "id": raw.get("id") or cast_path.stem,
            "title": raw.get("title") or raw.get("name") or cast_path.stem,
            "titleEn": _pick(raw, "titleEn", "title_en", default=raw.get("nameEn") or cast_path.stem),
            "description": raw.get("description") or "",
            "file": cast_path.name,
        }
        if not isinstance(cast["id"], str) or not ID_RE.match(cast["id"]):
            raise ToolError(f"{where}: 'id' must match {ID_RE.pattern}, got {cast['id']!r}")
        _apply_cast_common(cast, raw, where, presets_defaults)

    normalized = []
    seen = set()
    for index, raw_variant in enumerate(archetypes):
        variant = _normalize_archetype(raw_variant, index, cast, where)
        if variant["id"] in seen:
            raise ToolError(f"{where}: duplicate variant id '{variant['id']}'")
        seen.add(variant["id"])
        normalized.append(variant)
    cast["variants"] = normalized
    cast["roles"] = list(cast["baseColors"])
    cast["available"] = len(normalized)
    return cast


# ---------------------------------------------------------------------------
# Inputs and palette
# ---------------------------------------------------------------------------


def expand_frame_inputs(value):
    """Resolve ``--frames`` (directory, single file or glob) to image paths."""
    raw = Path(value).expanduser()
    if raw.is_dir():
        paths = sorted((p for p in raw.iterdir() if p.is_file() and p.suffix.lower() == ".png"),
                       key=_natural_key)
        if not paths:
            raise ToolError(f"no PNG frames found in directory: {raw}")
        return paths
    if raw.is_file():
        return [raw]
    matches = [Path(p) for p in glob.glob(str(raw), recursive=True) if Path(p).is_file()]
    matches = sorted({p.resolve() for p in matches}, key=_natural_key)
    matches = [p for p in matches if p.suffix.lower() == ".png"]
    if not matches:
        raise ToolError(
            f"no frames matched {value!r}; pass a directory of PNGs, one PNG, or a glob such as frames/*.png"
        )
    return matches


def load_frames(args):
    """Load base frames; returns (frames, source_info)."""
    frames = []
    if args.sheet is not None:
        sheet_path = Path(args.sheet).expanduser()
        if not sheet_path.is_file():
            raise ToolError(f"sheet not found: {sheet_path}")
        out_name = sheet_path.name if sheet_path.suffix.lower() == ".png" else sheet_path.stem + ".png"
        inputs = [(sheet_path, out_name)]
        kind = "sheet"
    else:
        paths = expand_frame_inputs(args.frames)
        inputs = [(p, p.name if p.suffix.lower() == ".png" else p.stem + ".png") for p in paths]
        kind = "frames"

    names = {}
    for path, out_name in inputs:
        key = out_name.lower()
        if key in names:
            raise ToolError(
                f"two inputs would write the same output frame '{out_name}': {names[key].name} and {path.name}"
            )
        names[key] = path
    for index, (path, out_name) in enumerate(inputs):
        img, info = forge_core.load_rgba(path)
        arr = np.array(img, dtype=np.uint8)
        if arr.ndim != 3 or arr.shape[2] != 4:
            raise ToolError(f"could not read {path.name} as RGBA pixels")
        entry = {
            "index": index,
            "name": out_name,
            "input": path.name,
            "source_path": path,
            "image": img,
            "array": arr,
            "sha256": info.get("sha256") or _sha256_file(path),
            "bytes": info.get("bytes", _file_bytes(path)),
            "width": int(img.width),
            "height": int(img.height),
            "sourceMode": info.get("source_mode"),
        }
        frames.append(entry)

    source_frames = [
        {
            "name": frame["name"],
            "input": frame["input"],
            "sha256": frame["sha256"],
            "bytes": frame["bytes"],
            "width": frame["width"],
            "height": frame["height"],
        }
        for frame in frames
    ]
    source = {"kind": kind, "frames": source_frames, "sheet": None}
    if kind == "sheet":
        source["sheet"] = {
            "name": frames[0]["input"],
            "sha256": frames[0]["sha256"],
            "bytes": frames[0]["bytes"],
        }
    return frames, source


def _visible_rgb_arrays(frames):
    arrays = []
    for frame in frames:
        arr = frame["array"]
        mask = arr[..., 3] > 0
        if mask.any():
            arrays.append(arr[..., :3][mask])
    if not arrays:
        return np.zeros((0, 3), dtype=np.uint8)
    return np.concatenate(arrays, axis=0)


def prepare_palette(frames, args, presets_data):
    """Build or read the working palette; returns (palette, palette_info, snap)."""
    snap = bool(args.snap)
    visible = _visible_rgb_arrays(frames)
    if visible.shape[0] == 0:
        raise ToolError("the input frames contain no visible pixels (all alpha is zero)")

    if args.palette is not None:
        palette_path = Path(args.palette).expanduser()
        if not palette_path.is_file():
            raise ToolError(f"palette file not found: {palette_path}")
        try:
            palette = fp.read_palette(palette_path)
        except Exception as exc:  # noqa: BLE001 - surface palette parser errors as user errors
            raise ToolError(f"could not read palette {palette_path.name}: {exc}") from exc
        mode = "shared"
        pal_hex = [_hex_from_rgb(palette.rgb[int(i)]) for i in palette.usable]
        if not args.quantize:
            allowed = set(pal_hex)
            unique = np.unique(visible, axis=0)
            missing = [_hex_from_rgb(rgb) for rgb in unique if _hex_from_rgb(rgb) not in allowed]
            if missing:
                preview = ", ".join(missing[:6])
                more = "" if len(missing) <= 6 else f" (+{len(missing) - 6} more)"
                raise ToolError(
                    f"input uses {len(missing)} colour(s) missing from the shared palette "
                    f"({preview}{more}); add --quantize to snap them to the nearest palette colour, "
                    "or use a palette that covers every base colour"
                )
        info = {
            "mode": mode,
            "name": getattr(palette, "name", None) or palette_path.stem,
            "file": palette_path.name,
            "colorCount": len(palette),
            "colors": list(palette.hex_colors),
            "transparentIndex": palette.transparent_index,
            "quantize": bool(args.quantize),
            "snap": snap,
        }
    elif args.quantize:
        unique_count = int(np.unique(visible, axis=0).shape[0])
        k = int(args.colors) if args.colors is not None else 32
        if k < 2 or k > 256:
            raise ToolError(f"--colors must be between 2 and 256, got {k}")
        palette = fp.build_palette(
            [frame["array"] for frame in frames],
            k=k,
            seed=int(args.seed),
            alpha_threshold=1,
        )
        info = {
            "mode": "learned",
            "name": f"quantized-{k}",
            "file": None,
            "colorCount": len(palette),
            "colors": list(palette.hex_colors),
            "transparentIndex": palette.transparent_index,
            "quantize": True,
            "snap": snap,
            "learned": {
                "requestedColors": k,
                "seed": int(args.seed),
                "uniqueSourceColors": unique_count,
            },
        }
    else:
        unique = np.unique(visible, axis=0)
        unique_count = int(unique.shape[0])
        if unique_count > 256:
            raise ToolError(
                f"input uses {unique_count} distinct colours; the exact palette supports at most 256. "
                "Use --quantize (optionally --colors K) or --palette FILE, or --snap to snap to a smaller palette"
            )
        palette = fp.build_palette(
            [frame["array"] for frame in frames],
            k=unique_count,
            seed=0,
            alpha_threshold=1,
        )
        info = {
            "mode": "derived",
            "name": "derived-exact",
            "file": None,
            "colorCount": len(palette),
            "colors": list(palette.hex_colors),
            "transparentIndex": palette.transparent_index,
            "quantize": False,
            "snap": snap,
        }
    return palette, info, snap


def _palette_sha256(palette):
    payload = {
        "colors": list(palette.hex_colors),
        "transparentIndex": palette.transparent_index,
    }
    return hashlib.sha256(forge_core.json_bytes(payload)).hexdigest()


def _nearest_rgb(palette, rgb):
    idx = int(
        np.asarray(
            fp.nearest_index(np.asarray([[int(rgb[0]), int(rgb[1]), int(rgb[2])]], dtype=np.uint8), palette)
        ).reshape(-1)[0]
    )
    return idx, tuple(int(v) for v in palette.rgb[idx][:3])


def resolve_base_colors(palette, cast):
    """Map declared base colours onto palette indices; returns (list, warnings)."""
    usable = [int(i) for i in palette.usable]
    hex_by_index = {i: _hex_from_rgb(palette.rgb[i]) for i in usable}
    used = {}
    entries = []
    warnings = []
    for role, declared in cast["baseColors"].items():
        exact = [i for i in usable if hex_by_index[i] == declared]
        if exact:
            indices = exact
            distance = 0.0
            resolved = [declared]
            found = True
        else:
            target_lab = fp.to_oklab(np.asarray(_rgb_from_hex(declared), dtype=np.uint8))
            best_idx = None
            best_dist = None
            for i in usable:
                candidate = np.asarray(palette.rgb[i][:3], dtype=np.uint8)
                diff = fp.to_oklab(candidate) - target_lab
                dist = float(np.sqrt(np.sum(diff * diff)))
                if best_dist is None or dist < best_dist or (
                    dist == best_dist and (best_idx is None or i < best_idx)
                ):
                    best_idx, best_dist = i, dist
            found = best_dist is not None and best_dist <= cast["tolerance"]
            if found:
                indices = [int(best_idx)]
                distance = float(best_dist)
                resolved = [hex_by_index[int(best_idx)]]
            else:
                indices = []
                distance = float(best_dist) if best_dist is not None else None
                resolved = []
                warnings.append(
                    f"base colour for role '{role}' ({declared}) was not found in the palette "
                    f"(nearest is {best_dist:.3f} dE away, tolerance {cast['tolerance']}); role skipped"
                )
        entries.append(
            {
                "role": role,
                "requested": declared,
                "found": bool(found),
                "resolved": resolved,
                "indices": indices,
                "distance": round(distance, 4) if distance is not None else None,
            }
        )
        if found:
            for i in indices:
                if i in used and used[i] != role:
                    raise ToolError(
                        f"base roles '{used[i]}' and '{role}' both resolve to palette index {i} "
                        f"({hex_by_index[i]}); give each role a distinct base colour"
                    )
                used[i] = role
    return entries, warnings


# ---------------------------------------------------------------------------
# Colour math: token resolution, jitter, forced distinctness
# ---------------------------------------------------------------------------


def _unit_floats(seed, *parts):
    payload = "|".join([str(seed), *[str(part) for part in parts]]).encode("utf-8")
    digest = hashlib.sha256(payload).digest()
    values = []
    for offset in range(3):
        chunk = int.from_bytes(digest[offset * 8:(offset + 1) * 8], "big")
        values.append(chunk / float(2**64 - 1) * 2.0 - 1.0)
    return values


def _jitter_lab(lab, u, jitter, role):
    scale = ROLE_JITTER_SCALE.get(role, {"lightness": 1.0, "chroma": 1.0, "hue": 1.0})
    lightness = float(lab[0]) + u[0] * jitter["lightness"] * scale["lightness"]
    chroma = math.hypot(float(lab[1]), float(lab[2]))
    chroma = max(0.0, chroma * (1.0 + u[1] * jitter["chroma"] * scale["chroma"]))
    chroma = min(chroma, 0.37)
    angle = math.atan2(float(lab[2]), float(lab[1])) + math.radians(u[2] * jitter["hue"] * scale["hue"])
    lightness = min(0.97, max(0.05, lightness))
    return np.asarray([lightness, chroma * math.cos(angle), chroma * math.sin(angle)], dtype=np.float32)


def _lab_to_rgb(lab):
    rgb = fp.from_oklab(np.asarray([lab], dtype=np.float32))[0]
    return (int(rgb[0]), int(rgb[1]), int(rgb[2]))


def _rgb_to_lab(rgb):
    return np.asarray(fp.to_oklab(np.asarray(rgb, dtype=np.uint8)), dtype=np.float32)


def _force_distinct(palette, base_rgb, candidate_rgb, snap):
    """Nudge a target colour until its baked value differs from the base colour."""
    if snap:
        idx, actual = _nearest_rgb(palette, candidate_rgb)
        if actual != base_rgb:
            return candidate_rgb, actual, False
        base_lab = _rgb_to_lab(base_rgb)
        attempts = [
            (0.07, 1.0, 0.0), (-0.07, 1.0, 0.0), (0.12, 1.0, 0.0), (-0.12, 1.0, 0.0),
            (0.0, 1.15, 0.55), (0.0, 0.85, -0.55), (0.1, 1.1, 0.8), (-0.1, 1.1, -0.8),
            (0.16, 1.0, 0.0), (-0.16, 1.0, 0.0), (0.0, 1.3, 1.1), (0.0, 0.75, -1.1),
        ]
        for d_l, c_scale, d_angle in attempts:
            chroma = min(0.37, math.hypot(float(base_lab[1]), float(base_lab[2])) * c_scale)
            angle = math.atan2(float(base_lab[2]), float(base_lab[1])) + d_angle
            lab = np.asarray(
                [min(0.97, max(0.05, float(base_lab[0]) + d_l)), chroma * math.cos(angle), chroma * math.sin(angle)],
                dtype=np.float32,
            )
            nudged = _lab_to_rgb(lab)
            idx, actual = _nearest_rgb(palette, nudged)
            if actual != base_rgb:
                return nudged, actual, True
        raise ToolError("could not derive a colour distinct from the base colour for this palette")
    if candidate_rgb != base_rgb:
        return candidate_rgb, candidate_rgb, False
    base_lab = _rgb_to_lab(base_rgb)
    for d_l, d_angle in ((0.08, 0.0), (-0.08, 0.0), (0.14, 0.5), (-0.14, -0.5)):
        lab = np.asarray(
            [
                min(0.97, max(0.05, float(base_lab[0]) + d_l)),
                float(base_lab[1]) * math.cos(d_angle) - float(base_lab[2]) * math.sin(d_angle),
                float(base_lab[1]) * math.sin(d_angle) + float(base_lab[2]) * math.cos(d_angle),
            ],
            dtype=np.float32,
        )
        nudged = _lab_to_rgb(lab)
        if nudged != base_rgb:
            return nudged, nudged, True
    raise ToolError("could not derive a colour distinct from the base colour for this palette")


def resolve_variant_color(value, role, cast, where):
    """Return (nominal_hex, token_or_None, zh, en)."""
    if value.startswith("#"):
        return _as_hex(value, f"{where}: colors.{role}"), None, "", ""
    pool = cast["palettes"].get(role, {})
    if value not in pool:
        available = ", ".join(sorted(pool)) or "(none)"
        raise ToolError(
            f"{where}: colour token {value!r} is not defined for role '{role}'; available: {available}"
        )
    entry = pool[value]
    return entry["hex"], value, entry.get("zh", ""), entry.get("en", "")


# ---------------------------------------------------------------------------
# Variant planning (pure: no file writes)
# ---------------------------------------------------------------------------


def _role_label(role, lang):
    pair = ROLE_LABELS.get(role)
    if pair:
        return pair[0] if lang == "zh" else pair[1]
    return role


def build_prompt(cast, variant, applied, fx, round_index):
    zh_parts = []
    en_parts = []
    for item in applied:
        role = item["role"]
        zh_name = item.get("zh") or ""
        en_name = item.get("en") or ""
        color_zh = item["to"]
        zh_parts.append(f"{_role_label(role, 'zh')}{zh_name} {color_zh}")
        en_parts.append(f"{_role_label(role, 'en')} {en_name} {color_zh}".replace("  ", " "))
    zh_colors = "，".join(zh_parts)
    en_colors = ", ".join(en_parts)

    zh_desc = variant.get("promptZh") or variant["name"]
    en_desc = variant.get("promptEn") or variant["nameEn"]
    zh = f"{cast['title']}·{variant['name']}：{zh_desc}。配色：{zh_colors}。"
    en = f"{cast['titleEn']} / {variant['nameEn']}: {en_desc}. Palette: {en_colors}. "
    if fx:
        if fx.get("hitflash"):
            zh += f"受击闪光 {fx['hitflash']}；"
            en += f"Hit-flash colour {fx['hitflash']}; "
        if fx.get("accent"):
            zh += f"强调光效 {fx['accent']}；"
            en += f"accent glow {fx['accent']}; "
        if fx.get("silhouette") and not fx.get("hitflash"):
            zh += f"剪影底色 {fx['silhouette']}；"
            en += f"silhouette tint {fx['silhouette']}; "
    if round_index > 0:
        zh += f"（第 {round_index + 1} 轮循环变体，沿用同一配色并微调明度与色相。）"
        en += f"(Cycle variation {round_index + 1}: same archetype palette with a small lightness and hue shift.) "
    zh += "保持原动作骨架、轮廓与像素网格，只替换颜色。"
    en += "Keep the original action skeleton, silhouette and pixel grid; recolour only."
    return {"zh": zh, "en": en}


def plan_variants(cast, count, seed, palette, base_entries, snap):
    """Resolve every variant's colours, transforms, prompts and output ids."""
    base_by_role = {entry["role"]: entry for entry in base_entries}
    base_index_owner = {}
    for entry in base_entries:
        for index in entry["indices"]:
            base_index_owner[index] = entry["role"]

    archetypes = cast["variants"]
    available = len(archetypes)
    plans = []
    warnings = []
    used_signatures = {}
    for slot in range(count):
        base = archetypes[slot % available]
        round_index = slot // available
        if round_index == 0:
            variant_id = base["id"]
            name = base["name"]
            name_en = base["nameEn"]
            tags = list(base["tags"])
        else:
            suffix = round_index + 1
            variant_id = f"{base['id']}-{suffix}"
            name = f"{base['name']}（变体{suffix}）"
            name_en = f"{base['nameEn']} (variation {suffix})"
            tags = list(base["tags"])
            if "cycle" not in tags:
                tags.append("cycle")
        if not ID_RE.match(variant_id):
            raise ToolError(f"derived variant id {variant_id!r} is not a valid slug")
        where = f"variant '{variant_id}'"
        seed_offset = int(base["seedOffset"]) + round_index * 10000
        jitter_enabled = bool(seed) or round_index > 0

        applied = []
        skipped = []
        raw_transforms = []
        skin_mapping = {}
        for role, token_value in base["colors"].items():
            base_entry = base_by_role.get(role)
            if base_entry is None or not base_entry["found"]:
                skipped.append(
                    {"role": role, "declared": token_value, "reason": "base colour unresolved in palette"}
                )
                continue
            nominal_hex, token, zh_name, en_name = resolve_variant_color(token_value, role, cast, where)
            nominal_rgb = _rgb_from_hex(nominal_hex)
            target_rgb = nominal_rgb
            jittered = False
            forced = False
            if jitter_enabled:
                u = _unit_floats(seed, round_index, cast["id"], variant_id, role)
                lab = _rgb_to_lab(nominal_rgb)
                target_rgb = _lab_to_rgb(_jitter_lab(lab, u, cast["jitter"], role))
                jittered = target_rgb != nominal_rgb
            base_index = base_entry["indices"][0]
            base_actual = tuple(int(v) for v in palette.rgb[base_index][:3])
            base_hex = _hex_from_rgb(base_actual)
            target_rgb, actual_rgb, forced = _force_distinct(palette, base_actual, target_rgb, snap)
            if actual_rgb == base_actual:
                skipped.append({"role": role, "declared": token_value, "reason": "maps to the base colour"})
                continue
            actual_hex = _hex_from_rgb(actual_rgb)
            skin_mapping[base_hex] = actual_hex
            transform = {
                "role": role,
                "kind": "skin",
                "row": f"skin-{variant_id}",
                "indices": base_entry["indices"],
                "from": base_hex,
                "nominal": nominal_hex,
                "target": _hex_from_rgb(target_rgb),
                "to": actual_hex,
                "jittered": bool(jittered),
                "forcedDistinct": bool(forced),
                "snap": _hex_from_rgb(nominal_rgb) != actual_hex if snap else False,
            }
            raw_transforms.append(transform)
            applied.append(
                {
                    "role": role,
                    "kind": "skin",
                    "row": f"skin-{variant_id}",
                    "indices": base_entry["indices"],
                    "from": base_hex,
                    "nominal": nominal_hex,
                    "target": _hex_from_rgb(target_rgb),
                    "to": actual_hex,
                    "jittered": bool(jittered),
                    "forcedDistinct": bool(forced),
                    "token": token,
                    "zh": zh_name,
                    "en": en_name,
                }
            )
        if not applied:
            raise ToolError(
                f"{where}: none of the declared colours changes the base palette "
                f"(declared roles: {', '.join(base['colors'])}); use different target colours "
                "or verify baseColors match the actual sprite colours"
            )

        # A second role mapping the same base colour would overwrite the LUT entry.
        seen_from = set()
        for item in applied:
            if item["from"] in seen_from:
                raise ToolError(
                    f"{where}: two roles map the same base colour {item['from']}; "
                    "each base colour may only be claimed by one role"
                )
            seen_from.add(item["from"])

        # Snap palettes (and hand-written packs that reuse a palette) can collapse two
        # archetypes onto one colour triple. Nudge one role away from the earlier variant's
        # colour until the triple is unique again; when the palette is too small, warn.
        signature = tuple(item["to"] for item in applied)
        if signature in used_signatures:
            other_id = used_signatures[signature]
            resolved = False
            for item in applied:
                base_entry = base_by_role[item["role"]]
                base_actual = tuple(int(v) for v in palette.rgb[base_entry["indices"][0]][:3])
                current = _rgb_from_hex(item["to"])
                for _attempt in range(24):
                    try:
                        target_rgb, actual_rgb, _forced = _force_distinct(palette, current, current, snap)
                    except ToolError:
                        break
                    if actual_rgb == current:
                        break
                    current = actual_rgb
                    item["target"] = _hex_from_rgb(target_rgb)
                    item["to"] = _hex_from_rgb(actual_rgb)
                    item["forcedDistinct"] = True
                    if actual_rgb == base_actual:
                        continue
                    if tuple(x["to"] for x in applied) not in used_signatures:
                        resolved = True
                        break
                if resolved:
                    break
            if not resolved:
                warnings.append(
                    f"variant '{variant_id}' resolves to the same palette colours as '{other_id}' "
                    f"({', '.join(item['to'] for item in applied)}); "
                    "use a larger shared palette or drop --snap to keep every variant visually distinct"
                )
        used_signatures[tuple(item["to"] for item in applied)] = variant_id
        skin_mapping = {item["from"]: item["to"] for item in applied}

        fx = base["fx"]
        prompt = build_prompt(cast, {**base, "promptZh": base["promptZh"], "promptEn": base["promptEn"]}, applied, fx, round_index)
        colors = {item["role"]: item["to"] for item in applied}
        color_names = {
            item["role"]: {"token": item["token"], "zh": item["zh"], "en": item["en"]}
            for item in applied
            if item["token"]
        }
        transforms = [
            {
                "role": item["role"],
                "kind": item["kind"],
                "row": item["row"],
                "indices": item["indices"],
                "from": item["from"],
                "nominal": item["nominal"],
                "target": item["target"],
                "to": item["to"],
                "jittered": item["jittered"],
                "forcedDistinct": item["forcedDistinct"],
            }
            for item in applied
        ]
        plan = {
            "id": variant_id,
            "name": name,
            "nameEn": name_en,
            "role": base["role"],
            "tier": base["tier"],
            "tags": tags,
            "seedOffset": seed_offset,
            "round": round_index,
            "colors": colors,
            "colorNames": color_names,
            "transforms": transforms,
            "skinMapping": dict(sorted(skin_mapping.items())),
            "fx": fx,
            "prompt": prompt,
            "skippedRoles": skipped,
        }
        plans.append(plan)

    ids = [plan["id"] for plan in plans]
    if len(set(ids)) != len(ids):
        raise ToolError(f"variant ids are not unique after cycling: {ids}")
    return plans, warnings


# ---------------------------------------------------------------------------
# Baking
# ---------------------------------------------------------------------------


def build_variant_luts(palette, plans, snap):
    """Build one combined LUT document containing a ``skin-<id>`` row per variant."""
    skins = {f"skin-{plan['id']}": plan["skinMapping"] for plan in plans}
    flash = next((plan["fx"]["hitflash"] for plan in plans if plan["fx"] and plan["fx"].get("hitflash")), None)
    silhouette = next(
        (plan["fx"]["silhouette"] for plan in plans if plan["fx"] and plan["fx"].get("silhouette")), None
    )
    try:
        doc = fp.luts(
            palette,
            variants=("hitflash", "frozen", "silhouette"),
            skins=skins,
            flash_color=flash,
            silhouette_color=silhouette,
            snap=snap,
        )
    except fp.PaletteError as exc:
        raise ToolError(f"could not build colour LUTs: {exc}") from exc
    tables = fp.lut_image(doc)
    return doc, tables


def bake_frame(frame_array, palette, table):
    """Map one RGBA frame through a LUT row; alpha preserved exactly."""
    arr = frame_array
    alpha = arr[..., 3]
    visible = alpha > 0
    out = np.zeros_like(arr)
    if visible.any():
        indices = np.asarray(fp.nearest_index(arr[..., :3][visible], palette), dtype=np.int64).reshape(-1)
        mapped = table[indices]
        block = out[visible]
        block[:, :3] = mapped[:, :3]
        block[:, 3] = alpha[visible]
        out[visible] = block
    out[alpha == 0] = (0, 0, 0, 0)
    return out


# ---------------------------------------------------------------------------
# Contact sheet
# ---------------------------------------------------------------------------


def _font_is_cjk(name):
    low = name.lower()
    return any(hint in low for hint in CJK_FONT_HINTS)


def _resolve_fonts(font_path):
    """Pick fonts; returns dict with title/label/meta fonts and metadata."""
    chosen = None
    user = font_path is not None
    if font_path is not None:
        candidate = Path(font_path).expanduser()
        if not candidate.is_file():
            raise ToolError(f"font file not found: {candidate}")
        chosen = candidate
    else:
        for candidate in FONT_CANDIDATES.get(sys.platform, FONT_CANDIDATES["linux"]):
            if Path(candidate).is_file():
                chosen = Path(candidate)
                break
    if chosen is not None:
        try:
            title_font = ImageFont.truetype(str(chosen), 16)
            label_font = ImageFont.truetype(str(chosen), 13)
            meta_font = ImageFont.truetype(str(chosen), 11)
        except OSError as exc:
            if user:
                raise ToolError(f"could not load font {chosen.name}: {exc}") from exc
            chosen = None
        else:
            cjk = _font_is_cjk(chosen.name)
            if user and not cjk:
                # A user-supplied font may still cover CJK; try a quick probe.
                try:
                    probe = label_font.getmask("村")
                    cjk = probe.size[0] > 0 and probe.size[1] > 0
                except Exception:  # noqa: BLE001
                    cjk = False
            return {
                "title": title_font,
                "label": label_font,
                "meta": meta_font,
                "name": chosen.name,
                "labeled": True,
                "cjk": bool(cjk),
            }
    default = ImageFont.load_default()
    return {"title": default, "label": default, "meta": default, "name": "pillow-default", "labeled": False, "cjk": False}


def _line_height(font):
    try:
        bbox = font.getbbox("Ag")
        height = int(bbox[3] - bbox[1])
    except Exception:  # noqa: BLE001
        height = 11
    return max(11, height)


def _text_width(draw, text, font):
    try:
        bbox = draw.textbbox((0, 0), text, font=font)
        return int(bbox[2] - bbox[0])
    except Exception:  # noqa: BLE001
        return len(text) * 6


def render_contact_sheet(first_frames, plans, cast, seed, columns, tile, fonts):
    """Compose the labelled variant grid; returns (RGBA uint8 array, meta)."""
    pad = 16
    gap = 10
    header_h = 38
    label_gap = 4
    count = len(plans)
    cols = max(1, min(int(columns), count))
    rows = (count + cols - 1) // cols
    max_frame = max(max(img.width, img.height) for img in first_frames)
    cell_size = max(int(tile), max_frame)

    title_font = fonts["title"]
    label_font = fonts["label"]
    meta_font = fonts["meta"]
    use_chinese = bool(fonts["cjk"])
    probe = ImageDraw.Draw(Image.new("RGBA", (8, 8)))

    labels = []
    for plan in plans:
        line1 = plan["name"] if use_chinese else plan["nameEn"]
        sep = " · " if use_chinese else " | "
        line2 = f"{plan['id']}{sep}{plan['role']}"
        labels.append((line1, line2))
    label_h = _line_height(label_font) + label_gap + _line_height(meta_font)
    max_label_w = 0
    for line1, line2 in labels:
        max_label_w = max(
            max_label_w,
            _text_width(probe, line1, label_font),
            _text_width(probe, line2, meta_font),
        )
    cell_w = max(cell_size, max_label_w) + 22
    cell_h = cell_size + 8 + 8 + label_h + 10
    width = pad * 2 + cols * cell_w + (cols - 1) * gap
    height = header_h + rows * cell_h + (rows - 1) * gap + pad + 2
    sheet = Image.new("RGBA", (width, height), SHEET_BG)
    draw = ImageDraw.Draw(sheet)

    title = f"NPC variants | {cast['id']} | seed {seed} | {count} variants"
    try:
        draw.text((pad, 12), title, font=title_font, fill=SHEET_TITLE)
    except (UnicodeEncodeError, OSError):  # pragma: no cover - depends on system fonts
        draw.text((pad, 12), title.encode("ascii", "replace").decode("ascii"), font=title_font, fill=SHEET_TITLE)

    checker = 10
    for index, (plan, frame) in enumerate(zip(plans, first_frames)):
        col = index % cols
        row = index // cols
        x0 = pad + col * (cell_w + gap)
        y0 = header_h + row * (cell_h + gap)
        draw.rectangle([x0, y0, x0 + cell_w - 1, y0 + cell_h - 1], fill=SHEET_CELL, outline=SHEET_CELL_BORDER)
        img_x = x0 + (cell_w - cell_size) // 2
        img_y = y0 + 8
        # Checkerboard so transparent pixels are visible as transparency.
        for cy in range(0, cell_size, checker):
            for cx in range(0, cell_size, checker):
                color = SHEET_CHECKER_A if ((cx // checker) + (cy // checker)) % 2 == 0 else SHEET_CHECKER_B
                draw.rectangle(
                    [
                        img_x + cx,
                        img_y + cy,
                        min(img_x + cx + checker, img_x + cell_size) - 1,
                        min(img_y + cy + checker, img_y + cell_size) - 1,
                    ],
                    fill=color,
                )
        scale = max(1, cell_size // max(frame.width, frame.height))
        scaled = frame if scale == 1 else frame.resize(
            (frame.width * scale, frame.height * scale), Image.Resampling.NEAREST
        )
        px = img_x + (cell_size - scaled.width) // 2
        py = img_y + (cell_size - scaled.height) // 2
        sheet.alpha_composite(scaled, (px, py))

        line1, line2 = labels[index]
        y = img_y + cell_size + 8
        for text, font, fill in ((line1, label_font, SHEET_NAME), (line2, meta_font, SHEET_META)):
            draw_text = text
            try:
                tw = _text_width(draw, draw_text, font)
                bbox = draw.textbbox((0, 0), draw_text, font=font)
                x = x0 + (cell_w - tw) // 2
                draw.text((x - int(bbox[0]), y - int(bbox[1])), draw_text, font=font, fill=fill)
            except (UnicodeEncodeError, OSError):  # pragma: no cover - bitmap font fallback
                fallback = draw_text.encode("ascii", "replace").decode("ascii")
                tw = _text_width(draw, fallback, font)
                draw.text((x0 + (cell_w - tw) // 2, y), fallback, font=font, fill=fill)
            y += _line_height(font) + label_gap

    meta = {
        "columns": cols,
        "rows": rows,
        "tile": int(tile),
        "cellSize": int(cell_size),
        "width": int(width),
        "height": int(height),
        "labeled": bool(fonts["labeled"]),
        "font": fonts["name"],
        "cjkLabels": bool(use_chinese),
    }
    return np.asarray(sheet.convert("RGBA"), dtype=np.uint8), meta


# ---------------------------------------------------------------------------
# Prompts
# ---------------------------------------------------------------------------


def render_prompts_text(plans, cast, seed):
    lines = [
        f"# NPC variant prompts — {cast['title']} ({cast['titleEn']})",
        f"# pack: {cast['id']} | seed: {seed} | variants: {len(plans)}",
        "# Each entry: variant id / name / palette-swapped colours / zh + en prompt fragments.",
        "",
    ]
    for plan in plans:
        lines.append(f"[{plan['id']}] {plan['name']} / {plan['nameEn']} (role: {plan['role']}; tags: {', '.join(plan['tags'])})")
        lines.append(f"  colors: {' '.join(f'{role}={value}' for role, value in plan['colors'].items())}")
        lines.append(f"  zh: {plan['prompt']['zh']}")
        lines.append(f"  en: {plan['prompt']['en']}")
        lines.append("")
    return "\n".join(lines).rstrip("\n") + "\n"


def build_prompts_payload(plans, cast, seed, preset_id):
    return {
        "schema": PROMPTS_SCHEMA,
        "schemaVersion": 1,
        "tool": {"name": TOOL_NAME, "version": TOOL_VERSION},
        "preset": preset_id,
        "cast": cast["id"],
        "title": cast["title"],
        "titleEn": cast["titleEn"],
        "seed": int(seed),
        "count": len(plans),
        "prompts": [
            {
                "id": plan["id"],
                "name": plan["name"],
                "nameEn": plan["nameEn"],
                "role": plan["role"],
                "tags": plan["tags"],
                "colors": plan["colors"],
                "prompt": plan["prompt"],
            }
            for plan in plans
        ],
    }


# ---------------------------------------------------------------------------
# Output ownership, cleanup and manifest assembly
# ---------------------------------------------------------------------------


def read_owned_manifest(out_dir):
    """Return the previous manifest if ``out_dir`` is owned by this tool, else None."""
    out_dir = Path(out_dir)
    if not out_dir.exists():
        return None
    if not out_dir.is_dir():
        raise ToolError(f"output path exists and is not a directory: {out_dir}")
    if not any(out_dir.iterdir()):
        return None
    manifest_path = out_dir / "manifest.json"
    if not manifest_path.is_file():
        raise ToolError(
            f"output directory {out_dir} is not empty and has no manifest.json from {TOOL_NAME}; "
            "choose an empty or new --out directory"
        )
    try:
        previous = forge_core.read_json(manifest_path)
    except Exception as exc:  # noqa: BLE001
        raise ToolError(
            f"output directory {out_dir} has an unreadable manifest.json; refusing to overwrite"
        ) from exc
    tool = previous.get("tool") if isinstance(previous, dict) else None
    if not (
        isinstance(previous, dict)
        and previous.get("schema") == MANIFEST_SCHEMA
        and isinstance(tool, dict)
        and tool.get("name") == TOOL_NAME
    ):
        raise ToolError(
            f"output directory {out_dir} was not written by {TOOL_NAME} (manifest schema mismatch); "
            "choose another --out directory"
        )
    return previous


def cleanup_previous_outputs(out_dir, previous, new_ids, keep_contact_sheet, keep_prompts_path):
    """Remove stale variant folders and artifacts owned by the previous manifest."""
    out_dir = Path(out_dir)
    if not previous:
        return
    new_id_set = set(new_ids)
    for variant in previous.get("variants") or []:
        old_id = variant.get("id") if isinstance(variant, dict) else None
        if not isinstance(old_id, str) or not ID_RE.match(old_id) or old_id in new_id_set:
            continue
        target = (out_dir / old_id).resolve()
        if target.parent == out_dir.resolve() and target.is_dir():
            shutil.rmtree(target)
    for artifact in previous.get("artifacts") or []:
        if not isinstance(artifact, dict):
            continue
        kind = artifact.get("kind")
        rel = artifact.get("path")
        if not isinstance(rel, str) or os.path.isabs(rel):
            continue
        target = (out_dir / rel).resolve()
        if target.parent != out_dir.resolve() and out_dir.resolve() not in target.parents:
            continue
        if artifact.get("external"):
            continue
        if kind == "contactSheet" and keep_contact_sheet and target == (out_dir / "contact_sheet.png").resolve():
            continue
        if kind == "prompts" and keep_prompts_path is not None and target == Path(keep_prompts_path).resolve():
            continue
        if target.is_file():
            target.unlink()


def variant_manifest_entry(plan, files, variant_file_ref, lut_file_ref):
    base = {
        "id": plan["id"],
        "slug": plan["id"],
        "name": plan["name"],
        "nameEn": plan["nameEn"],
        "role": plan["role"],
        "tags": plan["tags"],
        "seedOffset": plan["seedOffset"],
        "colors": plan["colors"],
        "colorNames": plan["colorNames"],
        "transforms": plan["transforms"],
        "skinMapping": plan["skinMapping"],
        "prompt": plan["prompt"],
        "files": files,
        "sha256": {item["frame"]: item["sha256"] for item in files},
        "variantFile": variant_file_ref,
        "lutFile": lut_file_ref,
    }
    if plan["tier"] is not None:
        base["tier"] = plan["tier"]
    if plan["fx"]:
        base["fx"] = plan["fx"]
    if plan["skippedRoles"]:
        base["skippedRoles"] = plan["skippedRoles"]
    return base


def variant_json_document(plan, cast, seed):
    doc = {
        "schema": VARIANT_SCHEMA,
        "schemaVersion": 1,
        "id": plan["id"],
        "name": plan["name"],
        "nameEn": plan["nameEn"],
        "role": plan["role"],
        "tags": plan["tags"],
        "cast": {"kind": cast["kind"], "id": cast["id"], "title": cast["title"], "titleEn": cast["titleEn"]},
        "seed": int(seed),
        "seedOffset": plan["seedOffset"],
        "round": plan["round"],
        "colors": plan["colors"],
        "colorNames": plan["colorNames"],
        "transforms": plan["transforms"],
        "skinMapping": plan["skinMapping"],
        "prompt": plan["prompt"],
        "lutFile": "luts.json",
        "lutRow": f"skin-{plan['id']}",
    }
    if plan["tier"] is not None:
        doc["tier"] = plan["tier"]
    if plan["fx"]:
        doc["fx"] = plan["fx"]
    return doc


# ---------------------------------------------------------------------------
# Commands
# ---------------------------------------------------------------------------


def list_presets_command(args):
    data, defaults, packs = load_presets(args.presets_file)
    summaries = []
    for pack_id in sorted(packs):
        pack = packs[pack_id]
        if not isinstance(pack, dict):
            raise ToolError(f"preset '{pack_id}' must be an object")
        archetypes = pack.get("archetypes")
        if not isinstance(archetypes, list) or not archetypes:
            raise ToolError(f"preset '{pack_id}' needs a non-empty 'archetypes' list")
        variants = []
        for index, item in enumerate(archetypes):
            if not isinstance(item, dict) or not isinstance(item.get("id"), str):
                raise ToolError(f"preset '{pack_id}': variant #{index + 1} needs an 'id'")
            entry = {"id": item["id"], "name": item.get("name") or item["id"], "role": item.get("role") or item["id"]}
            if item.get("tier"):
                entry["tier"] = item["tier"]
            variants.append(entry)
        summaries.append(
            {
                "id": pack_id,
                "name": pack.get("title") or pack.get("name") or pack_id,
                "nameEn": _pick(pack, "titleEn", "title_en", default=pack.get("nameEn") or pack_id),
                "description": pack.get("description") or "",
                "count": len(archetypes),
                "variants": variants,
            }
        )
    payload = {
        "status": "ok",
        "tool": {"name": TOOL_NAME, "version": TOOL_VERSION},
        "presetsFile": Path(args.presets_file).name if args.presets_file else PRESETS_PATH.name,
        "schema": PRESET_SCHEMA,
        "presets": summaries,
    }
    print(json.dumps(payload, ensure_ascii=True, separators=(",", ":")))
    return 0


def run_batch(args, parser):
    presets_data, presets_defaults, packs = load_presets(args.presets_file)
    cast = load_cast(args, presets_data, presets_defaults, packs)

    out_dir = Path(args.out).expanduser()
    if out_dir.exists() and not out_dir.is_dir():
        raise ToolError(f"output path exists and is not a directory: {out_dir}")
    if args.frames is not None:
        frame_arg = Path(args.frames).expanduser()
        if frame_arg.is_dir():
            try:
                if out_dir.resolve() == frame_arg.resolve():
                    raise ToolError("--out must not be the same directory as --frames (source frames are never modified)")
            except OSError:
                pass

    frames, source = load_frames(args)
    palette, palette_info, snap = prepare_palette(frames, args, presets_data)
    palette_info["sha256"] = _palette_sha256(palette)

    base_entries, warnings = resolve_base_colors(palette, cast)
    count = int(args.count)
    seed = int(args.seed)
    plans, plan_warnings = plan_variants(cast, count, seed, palette, base_entries, snap)
    warnings.extend(plan_warnings)
    lut_doc, tables = build_variant_luts(palette, plans, snap)
    table_by_row = {row: tables[index] for index, row in enumerate(lut_doc["rows"])}

    previous = read_owned_manifest(out_dir)

    # Render / plan contact sheet and prompt payloads (pure; no writes yet).
    contact_enabled = bool(args.contact_sheet) and not args.dry_run
    sheet_np = None
    sheet_meta = None
    sheet_fonts = None
    if contact_enabled:
        sheet_fonts = _resolve_fonts(args.font)
        first_frames = [
            Image.fromarray(bake_frame(frames[0]["array"], palette, table_by_row[f"skin-{plan['id']}"]))
            for plan in plans
        ]
        sheet_np, sheet_meta = render_contact_sheet(
            first_frames, plans, cast, seed, args.columns, args.tile, sheet_fonts
        )
    elif args.font is not None and not args.dry_run:
        # Validate --font even when the contact sheet is disabled.
        _resolve_fonts(args.font)

    prompts_payload = build_prompts_payload(plans, cast, seed, args.preset)
    prompts_text = render_prompts_text(plans, cast, seed)
    prompts_path = Path(args.prompts_out).expanduser() if args.prompts_out else None
    prompts_is_json = prompts_path is not None and prompts_path.suffix.lower() == ".json"

    if args.dry_run:
        dry = {
            "status": "dryRun",
            "tool": {"name": TOOL_NAME, "version": TOOL_VERSION},
            "preset": args.preset,
            "cast": {
                "kind": cast["kind"],
                "id": cast["id"],
                "title": cast["title"],
                "titleEn": cast["titleEn"],
                "available": cast["available"],
            },
            "seed": seed,
            "count": len(plans),
            "out": str(args.out),
            "source": {"kind": source["kind"], "frames": [frame["name"] for frame in frames]},
            "palette": {key: palette_info[key] for key in ("mode", "name", "colorCount", "quantize", "snap")},
            "baseColors": base_entries,
            "variants": [
                {
                    "id": plan["id"],
                    "name": plan["name"],
                    "nameEn": plan["nameEn"],
                    "role": plan["role"],
                    "tags": plan["tags"],
                    "colors": plan["colors"],
                    "transforms": plan["transforms"],
                    "prompt": plan["prompt"],
                }
                for plan in plans
            ],
            "writes": [],
            "warnings": warnings,
        }
        print(json.dumps(dry, ensure_ascii=True, separators=(",", ":")))
        return 0

    # ---- write phase -------------------------------------------------------
    out_dir.mkdir(parents=True, exist_ok=True)
    contact_path = out_dir / "contact_sheet.png"
    keep_prompts = prompts_path if prompts_path is not None else None
    cleanup_previous_outputs(out_dir, previous, [plan["id"] for plan in plans], contact_enabled and sheet_np is not None, keep_prompts)

    # Refresh owned variant directories so stale frames never survive a rerun.
    for plan in plans:
        variant_dir = out_dir / plan["id"]
        if variant_dir.exists():
            if not variant_dir.is_dir():
                raise ToolError(f"cannot write variant '{plan['id']}': {variant_dir} exists and is not a directory")
            shutil.rmtree(variant_dir)
        variant_dir.mkdir(parents=True)

    variant_entries = []
    for index, plan in enumerate(plans):
        variant_dir = out_dir / plan["id"]
        table = table_by_row[f"skin-{plan['id']}"]
        files = []
        for frame in frames:
            baked = bake_frame(frame["array"], palette, table)
            target = variant_dir / frame["name"]
            forge_core.save_png(baked, target)
            digest = _sha256_file(target)
            size = _file_bytes(target)
            files.append(
                {
                    "path": f"{plan['id']}/{frame['name']}",
                    "frame": frame["name"],
                    "sha256": digest,
                    "bytes": size,
                }
            )
        luts_path = variant_dir / "luts.json"
        forge_core.write_json(luts_path, lut_doc, no_clobber=False)
        variant_doc = variant_json_document(plan, cast, seed)
        variant_path = variant_dir / "variant.json"
        forge_core.write_json(variant_path, variant_doc, no_clobber=False)
        variant_entries.append(
            variant_manifest_entry(
                plan,
                files,
                forge_core.file_ref(variant_path, out_dir),
                forge_core.file_ref(luts_path, out_dir),
            )
        )

    # Contact sheet (overwrite any previous one).
    artifacts = []
    contact_ref_path = None
    if contact_enabled and sheet_np is not None:
        forge_core.save_png(sheet_np, contact_path)
        ref = forge_core.file_ref(contact_path, out_dir)
        ref.update(
            {
                "kind": "contactSheet",
                "external": False,
                "columns": sheet_meta["columns"],
                "rows": sheet_meta["rows"],
                "tile": sheet_meta["tile"],
                "cellSize": sheet_meta["cellSize"],
                "width": sheet_meta["width"],
                "height": sheet_meta["height"],
                "labeled": sheet_meta["labeled"],
                "font": sheet_meta["font"],
                "cjkLabels": sheet_meta["cjkLabels"],
            }
        )
        artifacts.append(ref)
        contact_ref_path = str(contact_path)

    # Prompt fragments file (inside or outside --out).
    if prompts_path is not None:
        if prompts_is_json:
            content = forge_core.json_bytes(prompts_payload).decode("utf-8")
        else:
            content = prompts_text
        _write_text_atomic(prompts_path, content)
        encoded = content.encode("utf-8")
        rel = forge_core.manifest_path(prompts_path, out_dir)
        external = True
        try:
            resolved_out = out_dir.resolve()
            resolved_prompts = prompts_path.resolve()
            if resolved_out in resolved_prompts.parents or resolved_prompts == resolved_out:
                external = False
        except OSError:
            pass
        artifacts.append(
            {
                "kind": "prompts",
                "path": rel,
                "sha256": hashlib.sha256(encoded).hexdigest(),
                "bytes": len(encoded),
                "external": external,
                "format": "json" if prompts_is_json else "text",
            }
        )

    manifest = {
        "schema": MANIFEST_SCHEMA,
        "schemaVersion": MANIFEST_SCHEMA_VERSION,
        "tool": {
            "name": TOOL_NAME,
            "version": TOOL_VERSION,
            "paletteApi": fp.FORGE_PALETTE_API_VERSION,
            "paletteLutsSchema": fp.PALETTE_LUTS_SCHEMA,
        },
        "seed": seed,
        "preset": args.preset,
        "cast": {
            "kind": cast["kind"],
            "id": cast["id"],
            "name": cast["title"],
            "nameEn": cast["titleEn"],
            "title": cast["title"],
            "titleEn": cast["titleEn"],
            "description": cast["description"],
            "roles": cast["roles"],
            "tolerance": cast["tolerance"],
            "available": cast["available"],
            "file": cast["file"],
        },
        "count": len(plans),
        "source": source,
        "palette": palette_info,
        "baseColors": base_entries,
        "options": {
            "quantize": bool(args.quantize),
            "quantizeColors": int(args.colors) if args.colors is not None else (32 if args.quantize else None),
            "snap": snap,
            "tolerance": cast["tolerance"],
            "jitter": cast["jitter"],
            "contactSheet": contact_enabled and sheet_np is not None,
            "columns": int(args.columns),
            "tile": int(args.tile),
            "cycling": len(plans) > cast["available"],
            "dryRun": False,
        },
        "warnings": warnings,
        "variants": variant_entries,
        "artifacts": artifacts,
    }
    manifest_path = out_dir / "manifest.json"
    forge_core.write_json(manifest_path, manifest, no_clobber=False)

    summary = {
        "status": "ok",
        "tool": {"name": TOOL_NAME, "version": TOOL_VERSION},
        "out": str(out_dir),
        "manifest": str(manifest_path),
        "preset": args.preset,
        "cast": cast["id"],
        "seed": seed,
        "count": len(plans),
        "variants": [plan["id"] for plan in plans],
        "contactSheet": contact_ref_path,
        "promptsOut": str(prompts_path) if prompts_path is not None else None,
        "warnings": warnings,
    }
    print(json.dumps(summary, ensure_ascii=True, separators=(",", ":")))
    return 0


# ---------------------------------------------------------------------------
# Argument parser
# ---------------------------------------------------------------------------


def _positive_int(text):
    try:
        value = int(text)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(f"expected a positive integer, got {text!r}") from exc
    if value < 1:
        raise argparse.ArgumentTypeError(f"expected a positive integer, got {text!r}")
    return value


def build_parser():
    parser = argparse.ArgumentParser(
        prog="batch_variants.py",
        description=(
            "Batch NPC recolour variants from one action skeleton using palette LUT rows. "
            "Recolours existing pixels only; silhouette and pose are unchanged."
        ),
        epilog=(
            "Examples: --frames action/ --preset villager --out out/npcs ; "
            "--sheet hero.png --preset enemy --seed 7 --out out/enemies ; "
            "--frames base/ --cast cast.json --out out/custom ; --list-presets"
        ),
    )
    parser.add_argument("--frames", metavar="DIR|FILE|GLOB", help="base RGBA PNG frames: directory, single PNG or glob")
    parser.add_argument("--sheet", metavar="PNG", help="single RGBA sprite sheet PNG treated as one frame")
    parser.add_argument("--preset", metavar="PACK", help="built-in cast pack id (see --list-presets)")
    parser.add_argument("--cast", metavar="FILE.json", help="custom cast definition JSON")
    parser.add_argument("--presets-file", metavar="FILE.json", help=f"preset pack data file (default: {PRESETS_PATH.name})")
    parser.add_argument("--out", metavar="DIR", help="output directory for variants, manifest and contact sheet")
    parser.add_argument("--count", type=_positive_int, default=10, help="number of variants to generate (default: 10)")
    parser.add_argument("--seed", type=int, default=0, help="deterministic seed; 0 keeps exact pack colours and jitters nothing (default: 0)")
    parser.add_argument("--palette", metavar="FILE", help="shared palette JSON (palette.v1) or other forge_palette-readable file")
    parser.add_argument("--quantize", action="store_true", help="snap source colours to the working palette (learned if no --palette given)")
    parser.add_argument("--colors", type=int, metavar="K", help="palette size for learned quantization (2..256, default 32); only with --quantize")
    parser.add_argument("--snap", action="store_true", help="snap each target colour to the nearest palette colour (useful with shared or quantized palettes)")
    parser.add_argument("--tolerance", type=float, metavar="DE", help="OKLab tolerance when matching base colours to palette entries (default: 0.1)")
    parser.add_argument(
        "--contact-sheet",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="write contact_sheet.png with every variant (default: on; --no-contact-sheet disables)",
    )
    parser.add_argument("--columns", type=_positive_int, default=5, help="contact sheet columns (default: 5)")
    parser.add_argument("--tile", type=_positive_int, default=96, help="contact sheet cell size in pixels (default: 96)")
    parser.add_argument("--font", metavar="TTF", help="TrueType/OpenType font for contact-sheet labels (default: system CJK font, else ASCII default font)")
    parser.add_argument("--prompts-out", metavar="FILE", help="write prompt fragments to FILE (.json for JSON, otherwise text)")
    parser.add_argument("--dry-run", action="store_true", help="print the variant plan without writing any files")
    parser.add_argument("--list-presets", action="store_true", help="list built-in preset packs and exit")
    return parser


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.list_presets:
        return forge_core.run_cli(lambda _argv=None: list_presets_command(args), [])
    if args.frames is None and args.sheet is None:
        parser.error("one of --frames or --sheet is required")
    if args.frames is not None and args.sheet is not None:
        parser.error("--frames and --sheet cannot be combined; choose one input")
    if args.preset is None and args.cast is None:
        parser.error("one of --preset or --cast is required")
    if args.preset is not None and args.cast is not None:
        parser.error("--preset and --cast cannot be combined; choose one")
    if args.out is None:
        parser.error("--out is required")
    if args.colors is not None:
        if not args.quantize:
            parser.error("--colors only applies together with --quantize")
        if args.palette is not None:
            parser.error("--colors cannot be combined with --palette (the shared palette fixes the colour count)")
        if args.colors < 2 or args.colors > 256:
            parser.error("--colors must be between 2 and 256")
    if args.tolerance is not None and (math.isnan(args.tolerance) or args.tolerance < 0 or args.tolerance > 0.5):
        parser.error("--tolerance must be between 0 and 0.5")

    def runner(_argv=None):
        return run_batch(args, parser)

    return forge_core.run_cli(runner, [])


if __name__ == "__main__":
    sys.exit(main())

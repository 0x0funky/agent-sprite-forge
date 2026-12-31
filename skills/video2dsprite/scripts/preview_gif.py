#!/usr/bin/env python3
"""Write a looping preview GIF from finished sprite frames.

Reads a directory of PNG frames (numeric name order: frame_9 then frame_10) or an
animation.json / package directory from the packaging tools. Per-frame timing comes
from animation.json durationsMs when present; otherwise --fps or --duration-ms.
Writes a new directory with preview.gif and a small JSON sidecar. Does not modify
the input, and refuses an existing --output-dir.

  python preview_gif.py --frames-dir <frames> --fps 12 --output-dir <new>
  python preview_gif.py --package <dir-or-animation.json> --scale 3 --output-dir <new>
  python preview_gif.py --package <dir> --background "#1e1e28" --loop 0 --output-dir <new>
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
from pathlib import Path
from typing import Any, Mapping, Sequence

import numpy as np
from PIL import Image

_HERE = Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))
import engine_export  # noqa: E402  (atlas slicing for packaged animation.json)
import forge_core  # noqa: E402  (this skill's vendored copy)

TOOL_NAME = "preview_gif.py"
TOOL_VERSION = forge_core.FORGE_PACKAGE_VERSION
SCHEMA = "video2dsprite.preview_gif.v1"
GIF_NAME = "preview.gif"
SIDECAR_NAME = "preview.json"
MAX_FRAMES = 600
MAX_SCALE = 32
_HEX = re.compile(r"#?([0-9A-Fa-f]{3}|[0-9A-Fa-f]{6})$")
_NATURAL = re.compile(r"(\d+)")


# --------------------------------------------------------------------------- parsing

def natural_key(path: Path) -> list:
    """Sort frame_2 before frame_10."""
    return [int(part) if part.isdigit() else part.lower() for part in _NATURAL.split(path.name)]


def parse_hex(value: str) -> tuple[int, int, int]:
    text = str(value).strip()
    match = _HEX.fullmatch(text)
    if not match:
        raise ValueError(f"--background must be #RRGGBB, got {value!r}")
    digits = match.group(1)
    if len(digits) == 3:
        digits = "".join(ch * 2 for ch in digits)
    return int(digits[0:2], 16), int(digits[2:4], 16), int(digits[4:6], 16)


def hex_of(rgb: Sequence[int]) -> str:
    r, g, b = (int(v) for v in rgb)
    return f"#{r:02x}{g:02x}{b:02x}"


def parse_fps(text: str) -> float:
    raw = str(text).strip()
    try:
        if "/" in raw:
            numerator, denominator = raw.split("/", 1)
            value = int(numerator) / int(denominator)
        else:
            value = float(raw)
    except (TypeError, ValueError, ZeroDivisionError):
        raise ValueError(f"--fps must be a positive number or N/D, got {text!r}") from None
    if not math.isfinite(value) or value <= 0:
        raise ValueError(f"--fps must be a positive number or N/D, got {text!r}")
    return value


def ms_from_fps(fps: float) -> int:
    return max(1, int(round(1000.0 / fps)))


def gif_delays(durations: Sequence[int]) -> list[int]:
    """GIF delays (10 ms units) whose running sum follows the requested timeline."""
    delays: list[int] = []
    elapsed = 0
    previous = 0
    for duration in durations:
        elapsed += int(duration)
        end = 10 * ((elapsed + 5) // 10)
        delays.append(end - previous)
        previous = end
    return delays


def require_positive_ms(values: Sequence[int], label: str) -> list[int]:
    durations = [int(value) for value in values]
    if not durations or any(value < 1 for value in durations):
        raise ValueError(f"{label} must be a positive millisecond duration per frame")
    return durations


# --------------------------------------------------------------------------- frames

def frame_paths(directory: Path) -> list[Path]:
    """PNG files in numeric name order (frame_9 before frame_10)."""
    directory = Path(directory)
    if not directory.is_dir():
        raise ValueError(f"frames directory not found: {directory}")
    if (directory / "animation.json").is_file():
        raise ValueError(f"{directory} holds animation.json; use --package for a packaged clip")
    paths = sorted((path for path in directory.glob("*.png") if path.is_file()), key=natural_key)
    if not paths:
        raise ValueError(f"no PNG frames in {directory}")
    if len(paths) > MAX_FRAMES:
        raise ValueError(f"at most {MAX_FRAMES} frames are supported, found {len(paths)}")
    return paths


def load_images(paths: Sequence[Path]) -> list[Image.Image]:
    frames: list[Image.Image] = []
    size = None
    for path in paths:
        image, _info = forge_core.load_rgba(path)
        size = size or image.size
        if image.size != size:
            raise ValueError(f"frame {path.name} is {image.size[0]}x{image.size[1]}, expected {size[0]}x{size[1]}")
        frames.append(image)
    return frames


def _safe_member(root: Path, relative: str) -> Path:
    text = str(relative).replace("\\", "/")
    if not text or text.startswith("/") or re.match(r"[A-Za-z]:", text) or ".." in Path(text).parts:
        raise ValueError(f"refusing frame path {relative!r}")
    path = (root / text).resolve()
    base = root.resolve()
    if path != base and base not in path.parents:
        raise ValueError(f"frame path escapes the package: {relative}")
    return path


def durations_from_manifest(manifest: Mapping[str, Any], count: int) -> list[int] | None:
    if "durationsMs" in manifest:
        values = manifest["durationsMs"]
        if not isinstance(values, list) or len(values) != count:
            raise ValueError(f"durationsMs must list one millisecond duration per frame ({count})")
        return require_positive_ms(values, "durationsMs")
    if "duration_ms" in manifest:
        return require_positive_ms([manifest["duration_ms"]] * count, "duration_ms")
    return None


def infer_loop(manifest: Mapping[str, Any] | None, override: int | None) -> int:
    if override is not None:
        if override < 0:
            raise ValueError("--loop must be 0 (infinite) or a positive play count")
        return int(override)
    if not manifest:
        return 0
    policy = manifest.get("loopPolicy")
    if policy == "oneshot":
        return 1
    loop = manifest.get("loop")
    if loop is False:
        return 1
    if isinstance(loop, int) and not isinstance(loop, bool):
        if loop < 0:
            raise ValueError("animation.json loop must be 0 (infinite) or a positive play count")
        return int(loop)
    return 0


def load_package(path: Path) -> tuple[list[Image.Image], list[int] | None, dict[str, Any], Path]:
    """Load playback frames and packaged durations from animation.json or its directory."""
    path = Path(path)
    if path.is_dir():
        package_dir, manifest_path = path, path / "animation.json"
    elif path.is_file():
        package_dir, manifest_path = path.parent, path
    else:
        raise ValueError(f"package not found: {path}")
    if not manifest_path.is_file():
        raise ValueError(f"no animation.json in {package_dir}")
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise ValueError(f"animation.json is not valid JSON: {error}") from None
    if not isinstance(manifest, dict):
        raise ValueError("animation.json must be an object")

    pages = (manifest.get("fallback") or {}).get("pages") or []
    if pages:
        arrays = engine_export.atlas_frames(package_dir, manifest)
        if len(arrays) > MAX_FRAMES:
            raise ValueError(f"at most {MAX_FRAMES} frames are supported, found {len(arrays)}")
        frames = [Image.fromarray(np.ascontiguousarray(pixels), "RGBA") for pixels in arrays]
    elif isinstance(manifest.get("frames"), list) and manifest["frames"]:
        records = manifest["frames"]
        loaded: list[Image.Image] = []
        for record in records:
            if not isinstance(record, dict) or "file" not in record:
                raise ValueError("animation.json frames entries must name a file")
            loaded.extend(load_images([_safe_member(package_dir, record["file"])]))
        sequence = manifest.get("sequence")
        if sequence is None:
            frames = loaded
        else:
            if not isinstance(sequence, list) or not sequence:
                raise ValueError("animation.json sequence must be a list of frame indices")
            bad = [index for index in sequence if not isinstance(index, int) or not 0 <= index < len(loaded)]
            if bad:
                raise ValueError(f"animation.json sequence indices {bad[:5]} are outside the packaged frames")
            frames = [loaded[int(index)] for index in sequence]
        if len(frames) > MAX_FRAMES:
            raise ValueError(f"at most {MAX_FRAMES} frames are supported, found {len(frames)}")
    else:
        nested = package_dir / "frames"
        pngs = sorted((path for path in nested.glob("*.png") if path.is_file()), key=natural_key) if nested.is_dir() else []
        if not pngs:
            raise ValueError(f"{package_dir} has no PNG atlas pages and no frame files")
        if len(pngs) > MAX_FRAMES:
            raise ValueError(f"at most {MAX_FRAMES} frames are supported, found {len(pngs)}")
        frames = load_images(pngs)

    size = frames[0].size
    if any(frame.size != size for frame in frames):
        raise ValueError("packaged frames must share one canvas size")
    return frames, durations_from_manifest(manifest, len(frames)), manifest, manifest_path


def scale_nearest(frames: Sequence[Image.Image], scale: int) -> list[Image.Image]:
    if scale == 1:
        return [frame.copy() for frame in frames]
    width, height = frames[0].size
    size = (width * scale, height * scale)
    return [frame.resize(size, Image.Resampling.NEAREST) for frame in frames]


# --------------------------------------------------------------------------- GIF

def save_preview_gif(frames: Sequence[Image.Image], path: Path, durations: Sequence[int], *,
                     loop: int, background: tuple[int, int, int] | None) -> None:
    """Encode a shared palette. GIF alpha is binary (source alpha >= 128 is opaque).

    With --background, transparent pixels are composited onto that colour first.
    The transparent index is reserved from the alpha mask, not from an RGB sentinel.
    """
    if not frames:
        raise ValueError("no frames to encode")
    durations = require_positive_ms(durations, "duration")
    if len(durations) != len(frames):
        raise ValueError("need one duration per frame")
    if loop < 0:
        raise ValueError("loop must be 0 (infinite) or a positive play count")
    width, height = frames[0].size
    if any(frame.size != (width, height) for frame in frames):
        raise ValueError("GIF frames must have identical dimensions")

    prepared: list[Image.Image] = []
    for frame in frames:
        rgba = frame.convert("RGBA")
        if background is None:
            prepared.append(rgba)
            continue
        canvas = Image.new("RGBA", rgba.size, (*background, 255))
        canvas.alpha_composite(rgba)
        prepared.append(canvas)

    stacked = Image.new("RGB", (width, height * len(prepared)))
    opaque_masks = []
    for index, frame in enumerate(prepared):
        red, green, blue, alpha = frame.split()
        hard_mask = alpha.point(lambda value: 255 if value >= 128 else 0)
        opaque_masks.append(np.asarray(hard_mask) > 0)
        rgb = Image.merge("RGB", (red, green, blue))
        stacked.paste(rgb, (0, index * height), hard_mask)
    opaque = np.concatenate(opaque_masks, axis=0)
    has_transparency = background is None and not bool(opaque.all())
    paletted = stacked.quantize(
        colors=255 if has_transparency else 256,
        method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE,
    )
    save_options: dict[str, Any] = {}
    palette: list[int] = []
    if has_transparency:
        palette = (paletted.getpalette() or [])[:255 * 3]
        palette.extend([0] * (255 * 3 - len(palette)))
        indices = (np.asarray(paletted).astype(np.uint16) + 1).astype(np.uint8)
        indices[~opaque] = 0
        paletted = Image.frombytes("P", paletted.size, indices.tobytes())
        paletted.putpalette([0, 0, 0] + palette)
        save_options = {"transparency": 0, "background": 0}

    # GIF stores repeats after the initial play. No extension means play once.
    if loop != 1:
        save_options["loop"] = 0 if loop == 0 else loop - 1

    out_frames = [
        paletted.crop((0, index * height, width, (index + 1) * height))
        for index in range(len(prepared))
    ]
    if has_transparency:
        # Pillow (12.3) writes a second GIF header, a corrupt file, for a later frame equal to the
        # disposal-2 background when every frame shares one palette. An invisible change to colour 0
        # (the transparent index) keeps a fully transparent frame an ordinary frame.
        for frame, mask in zip(out_frames[1:], opaque_masks[1:]):
            if not mask.any():
                frame.putpalette([1, 1, 1] + palette)
    delays = gif_delays(durations)
    delay = delays if len(set(delays)) > 1 else delays[0]
    out_frames[0].save(
        path,
        format="GIF",
        save_all=True,
        append_images=out_frames[1:],
        duration=delay,
        disposal=2,
        optimize=False,
        **save_options,
    )


# --------------------------------------------------------------------------- command

def choose_durations(args: argparse.Namespace, packaged: list[int] | None, count: int) -> list[int]:
    if args.fps is not None:
        fps = parse_fps(args.fps)
        nominal = ms_from_fps(fps)
        period = 1000.0 / fps
        if period <= 1 or period.is_integer():
            return [nominal] * count
        # Round the timeline, not each frame on its own, so long clips keep the requested speed.
        durations: list[int] = []
        previous = 0
        for index in range(1, count + 1):
            end = int(math.floor(index * 1000.0 / fps + 0.5))
            durations.append(end - previous)
            previous = end
        return durations
    if args.duration_ms is not None:
        if args.duration_ms < 1:
            raise ValueError("--duration-ms must be a positive millisecond duration")
        return [int(args.duration_ms)] * count
    if packaged is not None:
        return list(packaged)
    raise ValueError("need --fps or --duration-ms (no durationsMs on the input)")


def preview(args: argparse.Namespace) -> dict[str, Any]:
    if args.scale < 1 or args.scale > MAX_SCALE:
        raise ValueError(f"--scale must be an integer 1..{MAX_SCALE}")
    background = None if args.background is None else parse_hex(args.background)
    if args.frames_dir is not None:
        source_kind = "frames"
        source_path = Path(args.frames_dir)
        paths = frame_paths(source_path)
        names = [path.name for path in paths]
        frames = load_images(paths)
        packaged_ms: list[int] | None = None
        manifest: dict[str, Any] | None = None
    else:
        source_kind = "package"
        frames, packaged_ms, manifest, source_path = load_package(Path(args.package))
        names = [f"frame_{index}" for index in range(len(frames))]
    durations = choose_durations(args, packaged_ms, len(frames))
    loop = infer_loop(manifest, args.loop)
    scaled = scale_nearest(frames, args.scale)
    out = Path(args.output_dir)
    with forge_core.staged_output(out) as stage:
        gif_path = stage / GIF_NAME
        save_preview_gif(scaled, gif_path, durations, loop=loop, background=background)
        sidecar = {
            "schema": SCHEMA,
            "tool": {"name": TOOL_NAME, "version": TOOL_VERSION},
            "gif": GIF_NAME,
            "frames": len(scaled),
            "names": names,
            "durationsMs": durations,
            "durationMs": int(sum(durations)),
            "scale": int(args.scale),
            "background": None if background is None else hex_of(background),
            "loop": loop,
            "size": list(scaled[0].size),
            "source": {"kind": source_kind, "path": str(source_path.resolve())},
        }
        forge_core.write_json(stage / SIDECAR_NAME, sidecar)
    return {
        "status": "ok",
        "output": str(out),
        "gif": str(out / GIF_NAME),
        "metadata": str(out / SIDECAR_NAME),
        "frames": len(scaled),
        "durationMs": int(sum(durations)),
        "size": list(scaled[0].size),
        "scale": int(args.scale),
        "loop": loop,
        "background": None if background is None else hex_of(background),
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog=TOOL_NAME, description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--frames-dir", type=Path,
                        help="directory of PNG frames (numeric name order)")
    source.add_argument("--package", type=Path,
                        help="package directory or animation.json from the packaging tools")
    parser.add_argument("--output-dir", type=Path, required=True,
                        help="new directory; refused if it exists")
    timing = parser.add_mutually_exclusive_group()
    timing.add_argument("--fps", help="constant frame rate (12, 12.5, 24000/1001); overrides packaged durationsMs")
    timing.add_argument("--duration-ms", type=int,
                        help="milliseconds per frame; overrides packaged durationsMs")
    parser.add_argument("--scale", type=int, default=1,
                        help="integer nearest-neighbour scale (default 1)")
    parser.add_argument("--background",
                        help="solid #RRGGBB backdrop so transparency is visible; omit to keep GIF transparency")
    parser.add_argument("--loop", type=int,
                        help="GIF loop count: 0 infinite (default for cycles), 1 play once (default for oneshot)")
    return parser


def _run(argv: Sequence[str] | None = None) -> int:
    print(json.dumps(preview(build_parser().parse_args(argv)), ensure_ascii=True))
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    """Usage errors exit 2; refused input prints ``error: ...`` and exits 1; anything
    unexpected prints ``error: internal error (...)`` (forge_core.run_cli)."""
    return forge_core.run_cli(_run, argv)


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""Build and light an HD-2D stage in Blender: flat pixel figures in a real 3D scene.

The stage itself is a short Python script the agent writes for its own scene (references/hd2d-stage.md shows how):

  def build(stage): ...                         put the scene together with the helpers of hd2d_kit.py
  VIEWS = {"main": {}, "close": {"move": (2, 5, -1.5), "blur": .2}}          cameras to render (default: main)
  MOVES = ((-1.5, 0, -.3), (1.5, 3, .4))        how far the game's camera moves, for the hole check
  LOOK = {"exposure": 1.1}                      the grade (see LOOK_DEFAULT)
  def moment(stage, view): ...                  optional: show, hide or move things before a view is rendered
  FILM = {"seconds": 12, "fps": 60}             for film: its length and speed
  def film(stage, second): return {"move": (x, y, z), "blur": .3}
                                                puts everything where it is at that second (figures, effects, lamps) and
                                                returns the camera, as in VIEWS; "look" in it changes the grade

  blender  is there a Blender, which one, and on what does it render (before anything is painted for a stage)
  render   build the stage, look for holes through every camera position, render the views and grade them
  film     render the film: several Blenders share the frames, each frame is graded as soon as it is done -> film.mp4
           and sheet.png. First a draft: --size 640x360 --samples 8 --every 4
  check    build it and look for holes only (seconds)
  grade    grade a rendered view again without Blender (--input NAME.npy)

Blender 4.2 or newer does the 3D work in the background: --blender, FORGE_BLENDER, PATH and the usual install folders are
tried in this order. Without it the command stops with exit 3; a painted plate (references/hd2d-plates.md) needs none.
--output-dir is a new folder: NAME.png (finished), NAME.npy (linear light, half floats), stage.json. Success prints one
ASCII JSON line; errors print "error: ..." and exit 1; a stage with holes is published and exits 4.
"""
from __future__ import annotations

import argparse
import ast
import json
import math
import os
import queue
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any, Sequence

import numpy as np
from PIL import Image

_HERE = str(Path(__file__).resolve().parent)
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)
import forge_av  # noqa: E402  (this skill's vendored copies)
import forge_core  # noqa: E402

SCHEMA = "generate2dmap.hd2d_stage.v1"
TOOL = {"name": "hd2d_stage", "version": forge_core.FORGE_PACKAGE_VERSION}
EXIT_NO_BLENDER = 3
QUIET_PEAKS = "alimiter=limit=0.72:level=false"     # AAC raises single peaks by up to 2 dB: hold them at -3 dB before it
LOOK_DEFAULT = {
    "exposure": 1.0,            # before everything else
    "glow": 1.0,                # how far bright cells shine into their surroundings
    "saturation": 1.0,
    "keep_hue": 0.0,            # 0: a very bright orange burns to yellow; 1: it stays orange (warm scenes: .5)
    "shadows": [0, 0, 0],       # added to the darks (linear light): [-.006, .006, .016] is a cool step down
    "lights": [0, 0, 0],        # added to the lights: [.022, .008, -.018] is a warm step up
    "corners": 0.0,             # how much the corners darken: .3 is felt, .6 is seen
    "grain": 0.0,               # .0024 is felt
}
NOT_PROVEN = [
    "That the picture is good: look at it at its full size, first the figures, then the light, then the edges.",
    "That nothing is wrong between the checked camera positions, or behind standing pictures.",
    "That a figure reads at game size (hide the scene and look at the figure alone).",
]


FILM_NOT_PROVEN = [
    "That the movement reads: watch the film at full speed, then every hit as single frames.",
    "That nothing flashes too much: count bright changes in one place, three in one second are the limit.",
    "That the stage has no holes on the way of the film's camera: run check with MOVES as wide as the film moves.",
]


class NoBlender(RuntimeError):
    """There is no usable Blender on this computer."""


# ------------------------------------------------------------------ Blender
def blender_places() -> list[Path]:
    places = [shutil.which("blender")]
    if os.name == "nt":
        roots = [os.environ.get(name) for name in ("ProgramFiles", "ProgramW6432", "LOCALAPPDATA")]
        for root in filter(None, roots):
            places += sorted(Path(root).glob("Blender Foundation/Blender*/blender.exe"), reverse=True)
    elif sys.platform == "darwin":
        places.append("/Applications/Blender.app/Contents/MacOS/Blender")
    else:
        places += ["/usr/bin/blender", "/snap/bin/blender", "/opt/blender/blender"]
    return [Path(place) for place in places if place]


def find_blender(asked: Path | None) -> tuple[Path, str]:
    """The program and its version line; a named one must work, the others are tried in turn."""
    named = asked or (Path(os.environ["FORGE_BLENDER"]) if os.environ.get("FORGE_BLENDER") else None)
    for place in [named] if named else blender_places():
        try:
            done = subprocess.run([str(place), "--version"], capture_output=True, text=True, timeout=60)
        except (OSError, subprocess.TimeoutExpired):
            continue
        match = re.search(r"Blender (\d+)\.(\d+)[^\r\n]*", done.stdout or "")
        if match and (int(match.group(1)), int(match.group(2))) >= (4, 2):
            return place, match.group(0).strip()
    raise NoBlender(f"{named} is not Blender 4.2 or newer" if named else
                    "no Blender 4.2 or newer found; install it from blender.org or set FORGE_BLENDER, or use a painted "
                    "plate (references/hd2d-plates.md), which needs none")


def renders_on(program: Path) -> str:
    """The device Cycles takes on this computer."""
    asks = f"import sys; sys.path.insert(0, {_HERE!r}); import hd2d_kit; print('DEVICE ' + hd2d_kit.prepare(16, 16, 1))"
    done = subprocess.run([str(program), "--background", "--factory-startup", "--python-exit-code", "1", "--python-expr", asks],
                          capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300)
    found = re.search(r"^DEVICE (.+)$", done.stdout or "", re.M)
    if done.returncode or not found:
        raise ValueError(f"{program} started but could not set up Cycles: {(done.stderr or done.stdout).strip()[-400:]}")
    return found.group(1).strip()


def blender_command(program: Path, job: dict[str, Any], folder: Path, name: str = "job") -> list[str]:
    job_file = folder / f"{name}.json"
    job_file.write_text(json.dumps(job), encoding="utf-8")
    module = job.get("module", "hd2d_kit")
    start = f"import sys; sys.path.insert(0, {_HERE!r}); import {module}; {module}.main({str(job_file)!r})"
    return [str(program), "-b", "--factory-startup", "-noaudio", "--python-exit-code", "1", "--python-expr", start]


def failure(output: str) -> ValueError:
    lines = [line for line in output.splitlines() if line.strip()]
    trace = next((i for i, line in enumerate(lines) if line.startswith("Traceback")), max(0, len(lines) - 8))
    return ValueError("the stage script failed in Blender:\n  " + "\n  ".join(lines[trace:trace + 24]))


def run_blender(program: Path, job: dict[str, Any], folder: Path, timeout: float) -> list[dict]:
    command = blender_command(program, job, folder)
    try:
        done = subprocess.run(command, capture_output=True, text=True, encoding="utf-8", errors="replace",
                              timeout=timeout, cwd=folder)
    except subprocess.TimeoutExpired:
        raise ValueError(f"Blender did not finish in {timeout:.0f} s (fewer --samples, a smaller --size, or --timeout)")
    reports = [json.loads(line[6:]) for line in done.stdout.splitlines() if line.startswith("STAGE {")]
    if done.returncode != 0:
        raise failure(done.stdout + "\n" + done.stderr)
    return reports


def many_blenders(program: Path, jobs: list[dict[str, Any]], folder: Path, timeout: float):
    """Run one Blender a job at the same time and yield what they report, as it comes. If one fails, all stop."""
    heard: queue.Queue = queue.Queue()
    running, output = [], [[] for _ in jobs]

    def listen(index: int, process: subprocess.Popen) -> None:
        for line in process.stdout:
            output[index].append(line)
            if line.startswith("STAGE {"):
                heard.put((index, json.loads(line[6:])))
        heard.put((index, None))
    low = {"creationflags": subprocess.BELOW_NORMAL_PRIORITY_CLASS} if os.name == "nt" else {}
    try:
        for index, job in enumerate(jobs):
            process = subprocess.Popen(blender_command(program, job, folder, f"job{index}"), stdout=subprocess.PIPE,
                                       stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, text=True, encoding="utf-8",
                                       errors="replace", cwd=folder, **low)
            running.append(process)
            threading.Thread(target=listen, args=(index, process), daemon=True).start()
        left, end = len(running), time.monotonic() + timeout
        while left:
            try:
                index, report = heard.get(timeout=max(.1, end - time.monotonic()))
            except queue.Empty:
                raise ValueError(f"Blender was not finished in {timeout:.0f} s (fewer --samples, a shorter --span, or a longer --timeout)")
            if report is not None:
                yield report
                continue
            left -= 1
            if running[index].wait() != 0:
                raise failure("".join(output[index]))
    finally:
        for process in running:
            if process.poll() is None:
                process.kill()
                process.wait()


# ------------------------------------------------------------------ the finished look
def _blur(image: np.ndarray, size: float) -> np.ndarray:
    from scipy import ndimage
    return np.stack([ndimage.gaussian_filter(image[..., c], size, mode="nearest") for c in range(3)], -1)


def glow_of(light: np.ndarray, threshold: float = .9) -> np.ndarray:
    """Four soft copies of what is brighter than the threshold."""
    from scipy import ndimage
    rows, columns = light.shape[:2]
    top = light.max(-1, keepdims=True)
    bright = np.minimum(light * np.clip((top - threshold) / (top + 1e-6), 0, 1), 14.0)
    pad = np.pad(bright, ((0, -rows % 4), (0, -columns % 4), (0, 0)), mode="edge")
    small = pad.reshape(pad.shape[0] // 4, 4, pad.shape[1] // 4, 4, 3).mean((1, 3))
    size = rows / 1080
    total = sum(_blur(small, max(.5, radius * size)) * share
                for radius, share in ((1.2, .20), (3.5, .16), (9., .12), (24., .09)))
    big = np.stack([ndimage.zoom(total[..., c], 4, order=1, mode="nearest", grid_mode=True) for c in range(3)], -1)
    return big[:rows, :columns]


def grade(light: np.ndarray, look: dict[str, Any] | None = None, seed: int = 0) -> np.ndarray:
    """Linear light -> a finished picture in 0..1 (sRGB): glow, a soft shoulder, cool darks and warm lights, corners."""
    look = {**LOOK_DEFAULT, **(look or {})}
    unknown = set(look) - set(LOOK_DEFAULT)
    if unknown:
        raise ValueError(f"LOOK has no {', '.join(sorted(unknown))}")
    rows, columns = light.shape[:2]
    light = np.nan_to_num(np.maximum(light.astype(np.float32), 0)) * np.float32(look["exposure"])
    light = light + glow_of(light) * np.float32(look["glow"])
    shoulder = lambda x: np.clip(x * (2.2 * x + .06) / (x * (2.0 * x + .62) + .12), 0, 1)  # noqa: E731
    tone = shoulder(light)
    if look["keep_hue"]:
        top = light.max(-1, keepdims=True)
        same = light / np.maximum(top, 1e-6) * shoulder(top)
        tone = tone + (same - tone) * np.float32(look["keep_hue"]) * np.clip((top - .7) / 1.6, 0, 1)
    grey = (tone @ np.float32([.2126, .7152, .0722]))[..., None]
    tone = grey + (tone - grey) * np.float32(look["saturation"])
    tone = tone + np.clip(1 - grey / .38, 0, 1) ** 1.5 * np.float32(look["shadows"])
    tone = tone + np.clip((grey - .5) / .5, 0, 1) * np.float32(look["lights"])
    y, x = np.mgrid[:rows, :columns]
    away = np.hypot(x / columns - .5, (y / rows - .5) * .86)
    tone = np.clip(tone * (1 - np.clip((away - .30) / .42, 0, 1) ** 1.6 * look["corners"])[..., None], 0, 1)
    tone = np.where(tone <= .0031308, tone * 12.92, 1.055 * tone ** (1 / 2.4) - .055)
    return np.clip(tone + np.random.default_rng(seed).normal(0, look["grain"], (rows, columns, 1)), 0, 1)


def save_picture(light_file: Path, look: dict | None, target: Path) -> dict[str, float]:
    light = np.load(light_file)
    if light.ndim != 3 or light.shape[2] != 3:
        raise ValueError(f"{light_file.name} is not a rendered view")
    picture = grade(light, look)
    Image.fromarray(np.round(picture * 255).astype(np.uint8)).save(target)
    return {"dark": round(float((picture.max(-1) < .06).mean()), 3), "burnt": round(float((picture.min(-1) > .985).mean()), 4),
            "middle": round(float(np.median(picture)), 3)}


# ------------------------------------------------------------------ commands
def script_look(script: Path, name: str = "LOOK") -> dict | None:
    """LOOK = {...} (or FILM) from the stage script, read as data (the script itself only runs in Blender)."""
    for node in ast.parse(script.read_text(encoding="utf-8")).body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == name for t in node.targets):
            return ast.literal_eval(node.value)
    return None


def _finish_frame(job: tuple[str, dict | None, int]) -> tuple[int, np.ndarray]:
    """One rendered frame -> a picture; the light is not kept. Returns the frame's number and a tiny copy for the checks."""
    light_file, look, index = Path(job[0]), job[1], job[2]
    picture = grade(np.load(light_file), look, seed=index)
    whole = Image.fromarray(np.round(picture * 255).astype(np.uint8))
    whole.save(light_file.with_suffix(".png"), compress_level=1)
    light_file.unlink()
    return index, np.asarray(whole.resize((64, 36), Image.Resampling.BOX), np.float32) / 255


MANY_ODD = 90            # more than this many differ from their neighbours: then the film flickers, it did not fail


def odd_pictures(tiny: list[np.ndarray], differ: float = .10, area: float = .01) -> list[dict[str, Any]]:
    """Pictures with a spot that neither the one before nor the one after has: the flash of a hit, or a drawing that
    failed (a black box for one frame, which nobody sees at full speed and everybody feels)."""
    found = []
    for index in range(1, len(tiny) - 1):
        before, now, after = tiny[index - 1], tiny[index], tiny[index + 1]
        apart = np.minimum(np.abs(now - before), np.abs(now - after)).mean(-1) - np.abs(before - after).mean(-1)
        spot = apart > differ
        if spot.mean() >= area:
            darker = float((now - (before + after) / 2).mean(-1)[spot].mean())
            found.append({"picture": index, "share": round(float(spot.mean()), 3), "is": "darker" if darker < 0 else "brighter"})
    return found


def film(script: Path, pictures: Path, output_dir: Path, *, size=(1920, 1080), samples=32, every=1, span=None, moments=(),
         workers=3, blender=None, timeout=14400.0, sound: Path | None = None, crf=16) -> dict[str, Any]:
    """The film of a stage script. With `moments` (seconds) only those pictures, each as a PNG of full size: the way to
    look at every hit before the whole film is rendered."""
    forge_core.require_modules(["scipy"])
    for path, what in ((script, "stage script"), (pictures / "pictures.json", "picture folder (hd2d_pictures.py)")):
        if not path.is_file():
            raise ValueError(f"no {what} at {path}")
    look, plan = script_look(script), script_look(script, "FILM")
    if not isinstance(plan, dict) or not plan.get("seconds"):
        raise ValueError(f"{script.name}: a film needs FILM = {{\"seconds\": 12, \"fps\": 60}} and def film(stage, second)")
    grade(np.zeros((8, 8, 3)), look)
    if size[0] % 2 or size[1] % 2:
        raise ValueError("a film needs an even --size")
    fps = int(plan.get("fps", 60))
    start, end = span or (0.0, float(plan["seconds"]))
    frames = sorted({round(second * fps) for second in moments}) or list(range(round(start * fps), round(end * fps), every))
    if not frames:
        raise ValueError(f"--span {start}-{end} holds no frame")
    program, version = find_blender(blender)
    began = time.monotonic()
    with forge_core.staged_output(output_dir, prefix=".hd2d-film-") as folder:
        with tempfile.TemporaryDirectory(prefix="hd2d-", ignore_cleanup_errors=True) as work:
            count = min(workers, len(frames))
            jobs = [{"script": str(script.resolve()), "pictures": str(pictures.resolve()), "out": work, "width": size[0],
                     "height": size[1], "samples": samples, "fps": fps, "frames": frames[k::count]} for k in range(count)]
            facts, seconds, waiting = {}, [], []
            with ProcessPoolExecutor(max(2, min(8, (os.cpu_count() or 4) // 3))) as pool:
                for part in many_blenders(program, jobs, Path(work), timeout):
                    if "frame" not in part:
                        facts.update(part)
                        continue
                    seconds.append(part["rendered"])
                    own = {**(look or {}), **(part.get("look") or {})}
                    waiting.append(pool.submit(_finish_frame, (str(Path(work) / f"{part['frame']:06d}.npy"), own, part["frame"])))
                    if len(seconds) % 60 == 0:
                        print(f"{len(seconds)} of {len(frames)} frames, {time.monotonic() - began:.0f} s", file=sys.stderr, flush=True)
                tiny = dict(item.result() for item in waiting)
                # a drawing that failed in one picture (Cycles does that now and then) is right the second time, the flash
                # of a hit is the same again
                odd = [frames[item["picture"]] for item in odd_pictures([tiny[index] for index in frames])] if every == 1 else []
                repaired = []
                if odd and not moments:
                    print(f"{len(odd)} pictures differ from both neighbours: rendered once more", file=sys.stderr, flush=True)
                    second = Path(work) / "again"
                    second.mkdir()
                    waiting = []
                    for part in many_blenders(program, [{**jobs[0], "out": str(second), "frames": odd[:MANY_ODD]}], Path(work), timeout):
                        if "frame" in part:
                            own = {**(look or {}), **(part.get("look") or {})}
                            waiting.append(pool.submit(_finish_frame, (str(second / f"{part['frame']:06d}.npy"), own, part["frame"])))
                    for index, again in (item.result() for item in waiting):
                        if (np.abs(again - tiny[index]).mean(-1) > .08).mean() >= .01:
                            (second / f"{index:06d}.png").replace(Path(work) / f"{index:06d}.png")
                            tiny[index] = again
                            repaired.append(round(index / fps, 3))
            stills = [Path(work) / f"{index:06d}.png" for index in frames]
            if moments:
                names = [f"at-{index / fps:06.2f}.png" for index in frames]
                for still, name in zip(stills, names):
                    shutil.copyfile(still, folder / name)
                forge_core.write_json(folder / "film.json", {
                    "schema": SCHEMA, "tool": TOOL, "blender": version, "script": forge_core.file_ref(script, output_dir.parent),
                    "size": list(size), "samples": samples, "fps": fps, "moments": dict(zip(names, (i / fps for i in frames))),
                    "secondsAFrame": round(float(np.median(seconds)), 2), **facts, "qa": {"notProven": FILM_NOT_PROVEN}})
                return {"status": "ok", "outputDir": output_dir.as_posix(), "moments": names,
                        "seconds": round(time.monotonic() - began)}
            for number, still in enumerate(stills):
                still.rename(Path(work) / f"film{number:06d}.png")
            stills = [Path(work) / f"film{number:06d}.png" for number in range(len(frames))]
            command = ["ffmpeg", "-y", "-v", "error", "-framerate", f"{fps}/{every}", "-i", str(Path(work) / "film%06d.png")]
            command += ["-ss", str(start), "-i", str(sound)] if sound else []
            command += ["-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", "-c:v", "libx264", "-crf", str(crf),
                        "-preset", "slow", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709"]
            command += ["-af", QUIET_PEAKS, "-c:a", "aac", "-b:a", "192k", "-shortest"] if sound else []
            forge_av.run([*command, "-movflags", "+faststart", str(folder / "film.mp4")], timeout=3600)
            picked = [stills[round(k * (len(stills) - 1) / 15)] for k in range(16)] if len(stills) > 15 else stills
            wide = 480
            high = round(wide * size[1] / size[0])
            sheet = Image.new("RGB", (4 * wide, math.ceil(len(picked) / 4) * high))
            for k, still in enumerate(picked):
                with Image.open(still) as opened:
                    sheet.paste(opened.resize((wide, high), Image.Resampling.LANCZOS), (k % 4 * wide, k // 4 * high))
            sheet.save(folder / "sheet.png")
        odd = [{"second": round(frames[item["picture"]] / fps, 3), "share": item["share"], "is": item["is"]}
               for item in odd_pictures([tiny[index] for index in frames])]
        if odd:
            print("warning: look at these pictures one by one (--moments), each has a spot that neither the one before nor the "
                  "one after has: " + ", ".join(f"{item['second']} s {item['is']}" for item in odd[:12])
                  + (" ..." if len(odd) > 12 else ""), file=sys.stderr)
        forge_core.write_json(folder / "film.json", {
            "schema": SCHEMA, "tool": TOOL, "blender": version, "script": forge_core.file_ref(script, output_dir.parent),
            "size": list(size), "samples": samples, "fps": fps, "every": every, "span": [start, end], "frames": len(frames),
            "look": {**LOOK_DEFAULT, **(look or {})}, "secondsAFrame": round(float(np.median(seconds)), 2), **facts,
            "qa": {"oddPictures": odd, "renderedAgain": sorted(repaired), "notProven": FILM_NOT_PROVEN}})
    return {"status": "ok", "outputDir": output_dir.as_posix(), "film": "film.mp4", "frames": len(frames),
            "seconds": round(time.monotonic() - began), "secondsAFrame": round(float(np.median(seconds)), 2),
            "oddPictures": len(odd), "renderedAgain": len(repaired)}


def stage(script: Path, pictures: Path, output_dir: Path, *, size=(1920, 1080), samples=128, views=(), blender=None,
          timeout=900.0, only_check=False) -> dict[str, Any]:
    forge_core.require_modules(["scipy"])
    for path, what in ((script, "stage script"), (pictures / "pictures.json", "picture folder (hd2d_pictures.py)")):
        if not path.is_file():
            raise ValueError(f"no {what} at {path}")
    look = script_look(script)
    grade(np.zeros((8, 8, 3)), look)                     # a wrong LOOK stops here, not after the render
    program, version = find_blender(blender)
    with forge_core.staged_output(output_dir, prefix=".hd2d-stage-") as folder:
        with tempfile.TemporaryDirectory(prefix="hd2d-", ignore_cleanup_errors=True) as work:
            job = {"script": str(script.resolve()), "pictures": str(pictures.resolve()), "out": work,
                   "width": size[0], "height": size[1], "samples": samples, "views": list(views),
                   "render": not only_check}
            reports = run_blender(program, job, Path(work), timeout)
            facts: dict[str, Any] = {}
            for part in reports:
                if "view" in part:
                    facts.setdefault("views", {})[part["view"]] = {"seconds": part["rendered"]}
                elif "move" not in part:
                    facts.update(part)
            for name, view in facts.get("views", {}).items():
                shutil.move(Path(work) / f"{name}.npy", folder / f"{name}.npy")
                view.update(save_picture(folder / f"{name}.npy", look, folder / f"{name}.png"))
        holes = facts.pop("holes", [])
        warnings = [f"{name}: {view['burnt']:.0%} of the picture is burnt out" for name, view in
                    facts.get("views", {}).items() if view["burnt"] > .02]
        warnings += [f"{name}: {view['dark']:.0%} of the picture is nearly black" for name, view in
                     facts.get("views", {}).items() if view["dark"] > .45]
        status = "fail" if holes else "warn" if warnings else "pass"
        forge_core.write_json(folder / "stage.json", {
            "schema": SCHEMA, "tool": TOOL, "blender": version, "script": forge_core.file_ref(script, output_dir.parent),
            "size": list(size), "samples": samples, "look": {**LOOK_DEFAULT, **(look or {})}, **facts,
            "qa": {"status": status, "holes": holes, "warnings": warnings, "notProven": NOT_PROVEN}})
    return {"status": status, "outputDir": output_dir.as_posix(), "views": sorted(facts.get("views", {})),
            "holes": holes, "warnings": warnings, "device": facts.get("device"), "quads": facts.get("quads")}


def _size(text: str) -> tuple[int, int]:
    match = re.fullmatch(r"(\d+)[xX](\d+)", text.strip())
    if not match or min(int(match.group(1)), int(match.group(2))) < 64:
        raise argparse.ArgumentTypeError("use WIDTHxHEIGHT, for example 1920x1080")
    return int(match.group(1)), int(match.group(2))


def _span(text: str) -> tuple[float, float]:
    match = re.fullmatch(r"(\d+(?:\.\d+)?)-(\d+(?:\.\d+)?)", text.strip())
    if not match or float(match.group(2)) <= float(match.group(1)):
        raise argparse.ArgumentTypeError("use FROM-TO in seconds, for example 3.5-6")
    return float(match.group(1)), float(match.group(2))


def _moments(text: str) -> tuple[float, ...]:
    try:
        return tuple(float(part) for part in text.split(",") if part.strip())
    except ValueError:
        raise argparse.ArgumentTypeError(f"seconds with commas, not {text!r}") from None


def _cli(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    sub = commands.add_parser("blender", help="which Blender, and on what it renders")
    sub.add_argument("--blender", type=Path, help="the Blender program (default: found by itself)")
    for name, text in (("render", "build, check, render and grade"), ("film", "render the film"),
                       ("check", "build and look for holes")):
        sub = commands.add_parser(name, help=text)
        sub.add_argument("--script", type=Path, required=True, help="the stage script")
        sub.add_argument("--pictures", type=Path, required=True, help="the folder hd2d_pictures.py wrote")
        sub.add_argument("--output-dir", type=Path, required=True, help="a new folder")
        sub.add_argument("--blender", type=Path, help="the Blender program (default: found by itself)")
        sub.add_argument("--timeout", type=float, default=14400 if name == "film" else 900, help="seconds for Blender")
        if name == "film":
            sub.add_argument("--size", type=_size, default=(1920, 1080), help="default 1920x1080")
            sub.add_argument("--samples", type=int, default=32, help="light samples (default 32; 8 for a draft)")
            sub.add_argument("--every", type=int, default=1, help="render every n-th frame only (a draft: 4)")
            sub.add_argument("--span", type=_span, help="only these seconds, for example 3.5-6")
            sub.add_argument("--moments", type=_moments, default=(), help="no film, only the pictures at these seconds, with commas: "
                             "look at every hit this way first")
            sub.add_argument("--blenders", type=int, default=3, help="programs side by side (default 3; one needs up to 8 GB of graphics memory)")
            sub.add_argument("--sound", type=Path, help="a sound file for the film, from its second 0")
        if name == "render":
            sub.add_argument("--views", default="", help="names from VIEWS, with commas (default: all)")
            sub.add_argument("--size", type=_size, default=(1920, 1080), help="default 1920x1080")
            sub.add_argument("--samples", type=int, default=128, help="light samples (default 128; 24 for a draft)")
    sub = commands.add_parser("grade", help="grade a rendered view again")
    sub.add_argument("--input", type=Path, required=True, help="NAME.npy")
    sub.add_argument("--script", type=Path, help="take LOOK from this stage script")
    sub.add_argument("--output", type=Path, required=True, help="a new PNG file")
    args = parser.parse_args(argv)
    if args.command == "grade":
        if args.output.exists():
            raise FileExistsError(f"Refusing to replace {args.output}")
        facts = save_picture(args.input, script_look(args.script) if args.script else None, args.output)
        print(json.dumps({"status": "ok", "output": args.output.as_posix(), **facts}, ensure_ascii=True))
        return 0
    try:
        if args.command == "blender":
            place, version = find_blender(args.blender)
            device = renders_on(place)
            if device == "CPU":
                print("warning: no graphics card Cycles can use: one picture takes minutes, a film many hours", file=sys.stderr)
            print(json.dumps({"status": "ok", "blender": place.as_posix(), "version": version, "device": device}, ensure_ascii=True))
            return 0
        if args.command == "film":
            if args.sound and not args.sound.is_file():
                raise ValueError(f"no sound at {args.sound}")
            result = film(args.script, args.pictures, args.output_dir, size=args.size, samples=args.samples, every=max(1, args.every),
                          span=args.span, moments=args.moments, workers=max(1, args.blenders), blender=args.blender,
                          timeout=args.timeout, sound=args.sound)
            print(json.dumps(result, ensure_ascii=True))
            return 0
    except NoBlender as error:
        print("error: " + forge_core.ascii_text(str(error)), file=sys.stderr)
        return EXIT_NO_BLENDER
    extra = {} if args.command == "check" else {"views": [v for v in args.views.split(",") if v], "size": args.size,
                                                "samples": args.samples}
    try:
        result = stage(args.script, args.pictures, args.output_dir, blender=args.blender, timeout=args.timeout,
                       only_check=args.command == "check", **extra)
    except NoBlender as error:
        print("error: " + forge_core.ascii_text(str(error)), file=sys.stderr)
        return EXIT_NO_BLENDER
    for hole in result["holes"]:
        print(f"warning: hole: at camera move {hole['move']} {hole['share']:.1%} of the picture sees {hole['sees']} "
              f"round {hole['at']} (0..1 from the top left)", file=sys.stderr)
    for warning in result["warnings"]:
        print("warning: " + forge_core.ascii_text(warning), file=sys.stderr)
    print(json.dumps(result, ensure_ascii=True))
    return forge_core.EXIT_PUBLISHED_FAIL if result["status"] == "fail" else 0


def main(argv: Sequence[str] | None = None) -> int:
    return forge_core.run_cli(_cli, argv)


if __name__ == "__main__":
    raise SystemExit(main())

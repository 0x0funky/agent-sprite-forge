"""Standalone preview GIF from finished frames or an animation.json package."""
from __future__ import annotations

import json
from pathlib import Path

import pytest
from PIL import Image

from forge_testutils import assert_cli_help, load_script, run_cli, script_path

P = load_script("video2dsprite", "preview_gif")
SKILL = "video2dsprite"
SCRIPT = script_path(SKILL, "preview_gif")


def stamp(path: Path, colour: tuple[int, int, int], *, size: int = 8, origin: tuple[int, int] = (2, 2)) -> Path:
    image = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    x, y = origin
    image.paste((*colour, 255), (x, y, x + 4, y + 4))
    image.save(path)
    return path


def write_frames(folder: Path, colours: list[tuple[int, int, int]], *, pattern: str = "frame_{n}.png",
                 size: int = 8) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    for index, colour in enumerate(colours):
        stamp(folder / pattern.format(n=index), colour, size=size)
    return folder


def gif_frames(path: Path) -> list[Image.Image]:
    frames = []
    with Image.open(path) as gif:
        for index in range(getattr(gif, "n_frames", 1)):
            gif.seek(index)
            frames.append(gif.convert("RGBA").copy())
    return frames


def gif_durations(path: Path) -> list[int]:
    durations = []
    with Image.open(path) as gif:
        for index in range(getattr(gif, "n_frames", 1)):
            gif.seek(index)
            durations.append(int(gif.info.get("duration") or 0))
    return durations


def run(*args) -> dict:
    result = run_cli([SCRIPT, *map(str, args)])
    assert result.returncode == 0, result.stderr
    assert result.stdout.isascii()
    return json.loads(result.stdout)


def sidecar(out: Path) -> dict:
    return json.loads((out / "preview.json").read_text(encoding="utf-8"))


def test_help_is_ascii():
    assert_cli_help(SKILL, "preview_gif")


def test_numeric_name_order(tmp_path):
    folder = tmp_path / "frames"
    folder.mkdir()
    stamp(folder / "frame_10.png", (0, 0, 255))
    stamp(folder / "frame_2.png", (0, 255, 0))
    stamp(folder / "frame_1.png", (255, 0, 0))
    out = tmp_path / "gif"
    summary = run("--frames-dir", folder, "--fps", "10", "--output-dir", out)
    assert summary["frames"] == 3 and summary["gif"].endswith("preview.gif")
    decoded = gif_frames(out / "preview.gif")
    assert len(decoded) == 3
    assert decoded[0].getpixel((3, 3))[:3] == (255, 0, 0)
    assert decoded[1].getpixel((3, 3))[:3] == (0, 255, 0)
    assert decoded[2].getpixel((3, 3))[:3] == (0, 0, 255)
    assert sidecar(out)["names"] == ["frame_1.png", "frame_2.png", "frame_10.png"]
    assert sidecar(out)["durationsMs"] == [100, 100, 100]


def test_duration_ms_and_fps(tmp_path):
    folder = write_frames(tmp_path / "frames", [(200, 30, 30), (30, 200, 30)])
    out = tmp_path / "ms"
    run("--frames-dir", folder, "--duration-ms", "80", "--output-dir", out)
    assert sidecar(out)["durationsMs"] == [80, 80]
    assert gif_durations(out / "preview.gif") == [80, 80]
    fps = tmp_path / "fps"
    run("--frames-dir", folder, "--fps", "12", "--output-dir", fps)
    assert sidecar(fps)["durationsMs"] == [83, 84]


def test_uneven_packaged_durations(tmp_path):
    folder = write_frames(tmp_path / "frames", [(200, 30, 30), (30, 30, 200)])
    out = tmp_path / "pkg-src"
    out.mkdir()
    (out / "animation.json").write_text(json.dumps({
        "frames": [{"file": "a.png"}, {"file": "b.png"}],
        "durationsMs": [100, 250],
        "loopPolicy": "cycle",
    }), encoding="utf-8")
    Image.open(folder / "frame_0.png").save(out / "a.png")
    Image.open(folder / "frame_1.png").save(out / "b.png")
    dest = tmp_path / "gif"
    run("--package", out, "--output-dir", dest)
    assert sidecar(dest)["durationsMs"] == [100, 250]
    assert gif_durations(dest / "preview.gif") == [100, 250]


def test_scale_nearest(tmp_path):
    folder = write_frames(tmp_path / "frames", [(40, 160, 210)], size=4)
    out = tmp_path / "x3"
    summary = run("--frames-dir", folder, "--duration-ms", "100", "--scale", "3", "--output-dir", out)
    assert summary["size"] == [12, 12]
    decoded = gif_frames(out / "preview.gif")[0]
    assert decoded.size == (12, 12)
    # The 2,2..6,6 block of the 4x4 source becomes 6,6..18,18 at 3x, clipped to 12x12.
    assert decoded.getpixel((7, 7))[:3] == (40, 160, 210)
    assert decoded.getpixel((0, 0))[3] == 0


def test_refuses_an_existing_output_dir(tmp_path):
    folder = write_frames(tmp_path / "frames", [(10, 20, 30)])
    existing = tmp_path / "out"
    existing.mkdir()
    marker = existing / "keep.txt"
    marker.write_text("no", encoding="utf-8")
    result = run_cli([SCRIPT, "--frames-dir", folder, "--fps", "10", "--output-dir", existing])
    assert result.returncode == 1 and result.stderr.startswith("error:")
    assert "Traceback" not in result.stderr
    assert marker.read_text(encoding="utf-8") == "no"
    assert list(existing.iterdir()) == [marker]


def test_package_atlas_and_animation_json_path(tmp_path):
    red = Image.new("RGBA", (8, 8), (0, 0, 0, 0))
    red.paste((220, 40, 40, 255), (1, 1, 7, 7))
    green = Image.new("RGBA", (8, 8), (0, 0, 0, 0))
    green.paste((40, 180, 40, 255), (1, 1, 7, 7))
    atlas = Image.new("RGBA", (16, 8), (0, 0, 0, 0))
    atlas.paste(red, (0, 0))
    atlas.paste(green, (8, 0))
    package = tmp_path / "clip"
    package.mkdir()
    atlas.save(package / "clip-atlas-00.png")
    manifest = {
        "frameCount": 2,
        "durationsMs": [120, 180],
        "loopPolicy": "cycle",
        "fallback": {
            "type": "png-atlas",
            "cellSize": [8, 8],
            "pages": [{"file": "clip-atlas-00.png", "firstFrame": 0, "frameCount": 2, "columns": 2}],
        },
    }
    (package / "animation.json").write_text(json.dumps(manifest), encoding="utf-8")
    out = tmp_path / "from-dir"
    run("--package", package, "--output-dir", out)
    decoded = gif_frames(out / "preview.gif")
    assert decoded[0].getpixel((4, 4))[:3] == (220, 40, 40)
    assert decoded[1].getpixel((4, 4))[:3] == (40, 180, 40)
    assert sidecar(out)["durationsMs"] == [120, 180]
    via_json = tmp_path / "from-json"
    run("--package", package / "animation.json", "--output-dir", via_json)
    assert sidecar(via_json)["source"]["kind"] == "package"


def test_transparency_kept_without_background(tmp_path):
    folder = write_frames(tmp_path / "frames", [(200, 10, 20)])
    out = tmp_path / "alpha"
    run("--frames-dir", folder, "--duration-ms", "100", "--output-dir", out)
    decoded = gif_frames(out / "preview.gif")[0]
    assert decoded.getpixel((0, 0))[3] == 0
    assert decoded.getpixel((3, 3))[:3] == (200, 10, 20)


def test_background_composites_transparency(tmp_path):
    folder = write_frames(tmp_path / "frames", [(200, 10, 20)])
    out = tmp_path / "bg"
    summary = run("--frames-dir", folder, "--duration-ms", "100", "--background", "#112233", "--output-dir", out)
    assert summary["background"] == "#112233"
    decoded = gif_frames(out / "preview.gif")[0]
    assert decoded.getpixel((0, 0))[:3] == (17, 34, 51)
    assert decoded.getpixel((0, 0))[3] == 255


def test_oneshot_package_defaults_loop_once(tmp_path):
    package = tmp_path / "shot"
    write_frames(package, [(9, 9, 200), (9, 200, 9)])
    (package / "animation.json").write_text(json.dumps({
        "frames": [{"file": "frame_0.png"}, {"file": "frame_1.png"}],
        "durationsMs": [100, 100],
        "loopPolicy": "oneshot",
    }), encoding="utf-8")
    out = tmp_path / "once"
    summary = run("--package", package, "--output-dir", out)
    assert summary["loop"] == 1
    with Image.open(out / "preview.gif") as gif:
        assert "loop" not in gif.info


@pytest.mark.parametrize(("plays", "repeats"), [(0, 0), (1, None), (2, 1), (3, 2)])
def test_loop_counts_include_the_first_play(tmp_path, plays, repeats):
    folder = write_frames(tmp_path / "frames", [(200, 9, 9), (9, 9, 200)])
    out = tmp_path / "preview"
    summary = run("--frames-dir", folder, "--duration-ms", "100", "--loop", str(plays), "--output-dir", out)
    assert summary["loop"] == plays
    with Image.open(out / "preview.gif") as gif:
        assert gif.info.get("loop") == repeats
        assert gif.n_frames == 2


def test_missing_timing_exits_1(tmp_path):
    folder = write_frames(tmp_path / "frames", [(1, 2, 3)])
    result = run_cli([SCRIPT, "--frames-dir", folder, "--output-dir", tmp_path / "out"])
    assert result.returncode == 1 and result.stderr.startswith("error:")
    assert "--fps" in result.stderr and not (tmp_path / "out").exists()


def test_fps_and_duration_ms_are_exclusive(tmp_path):
    folder = write_frames(tmp_path / "frames", [(1, 2, 3)])
    result = run_cli([SCRIPT, "--frames-dir", folder, "--fps", "12", "--duration-ms", "80",
                      "--output-dir", tmp_path / "out"])
    assert result.returncode == 2
    assert not (tmp_path / "out").exists()


def test_frames_dir_that_is_a_package_is_refused(tmp_path):
    folder = write_frames(tmp_path / "pkg", [(1, 2, 3)])
    (folder / "animation.json").write_text("{}", encoding="utf-8")
    result = run_cli([SCRIPT, "--frames-dir", folder, "--fps", "10", "--output-dir", tmp_path / "out"])
    assert result.returncode == 1 and "use --package" in result.stderr
    assert not (tmp_path / "out").exists()


@pytest.mark.parametrize("timing,count,expected_total", [
    (("--fps", "12"), 12, 1000),
    (("--fps", "15"), 15, 1000),
    (("--fps", "24"), 24, 1000),
    (("--fps", "30"), 30, 1000),
    (("--fps", "60"), 60, 1000),
    (("--fps", "24000/1001"), 24, 1000),
    (("--duration-ms", "83"), 12, 1000),
    (("--duration-ms", "100"), 4, 400),
])
def test_gif_does_not_accumulate_timing_error(tmp_path, timing, count, expected_total):
    colours = [(20 + 3 * index, 220 - 3 * index, 30 + index) for index in range(count)]
    folder = write_frames(tmp_path / "frames", colours)
    out = tmp_path / "gif"
    summary = run("--frames-dir", folder, *timing, "--output-dir", out)
    decoded = gif_durations(out / "preview.gif")
    assert len(decoded) == count
    assert sum(decoded) == expected_total
    recorded = sidecar(out)["durationsMs"]
    elapsed = 0
    played = 0
    for index, (duration, delay) in enumerate(zip(recorded, decoded), start=1):
        elapsed += duration
        played += delay
        assert abs(played - elapsed) <= 5
        if timing[0] == "--fps":
            numerator, _, denominator = timing[1].partition("/")
            exact = index * 1000 * float(denominator or 1) / float(numerator)
            assert abs(elapsed - exact) <= 0.5
    assert summary["durationMs"] == sidecar(out)["durationMs"] == sum(recorded)


def test_uneven_package_rounds_cumulative_gif_time(tmp_path):
    package = write_frames(tmp_path / "package", [(200, 30, 30), (30, 200, 30), (30, 30, 200), (200, 200, 30)])
    durations = [83, 83, 67, 67]
    original = json.dumps({
        "frames": [{"file": f"frame_{index}.png"} for index in range(4)],
        "durationsMs": durations,
        "loopPolicy": "cycle",
    })
    (package / "animation.json").write_text(original, encoding="utf-8")
    out = tmp_path / "gif"
    run("--package", package, "--output-dir", out)
    # The timeline ends at 83, 166, 233 and 300 ms.
    assert gif_durations(out / "preview.gif") == [80, 90, 60, 70]
    assert sidecar(out)["durationsMs"] == durations
    assert (package / "animation.json").read_text(encoding="utf-8") == original


def test_repeated_frames_keep_cumulative_gif_time(tmp_path):
    red, blue = (200, 30, 30), (30, 30, 200)
    folder = write_frames(tmp_path / "frames", [red, red, red, blue, blue, blue])
    out = tmp_path / "gif"
    run("--frames-dir", folder, "--fps", "30", "--output-dir", out)
    assert sum(gif_durations(out / "preview.gif")) == 200

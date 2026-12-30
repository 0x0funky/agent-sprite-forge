"""Tests for skills/generate2dsprite/scripts/visual_qa.py (vision-model QA gate).

All HTTP is mocked with a local loopback OpenAI-compatible server (no live API calls, no keys
needed). The CLI is exercised end-to-end through subprocesses; a handful of pure helpers are
also unit-tested directly. Synthetic Pillow images are used throughout.
"""
from __future__ import annotations

import importlib.util
import json
import os
import re
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

import pytest
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills" / "generate2dsprite" / "scripts" / "visual_qa.py"
REFERENCE_DOC = ROOT / "skills" / "generate2dsprite" / "references" / "visual-qa.md"

SECRET = "sk-test-SUPER-SECRET-9f8e7d6c5b4a"
SECRET_OPENAI = "sk-test-openai-sentinel-0001"
SECRET_SILICON = "sk-test-silicon-sentinel-0002"
SECRET_ZHIPU = "sk-test-zhipu-sentinel-0003"
SECRET_DASH = "sk-test-dash-sentinel-0004"
SECRET_ROUTER = "sk-test-router-sentinel-0005"
SECRET_VISUAL = "sk-test-visual-sentinel-0006"
SECRET_CONFIG = "sk-config-zhipu-7777"

ENV_SECRET_NAMES = {
    "OPENAI_API_KEY", "SILICONFLOW_API_KEY", "ZHIPUAI_API_KEY", "ZHIPU_API_KEY",
    "DASHSCOPE_API_KEY", "OPENROUTER_API_KEY", "VISUAL_QA_API_KEY", "VISUAL_QA_PROVIDER",
    "VISUAL_QA_MODEL", "GEMINI_API_KEY", "GOOGLE_API_KEY", "XAI_API_KEY", "ARK_API_KEY",
    "FAL_KEY", "DEEPSEEK_API_KEY", "ANTHROPIC_API_KEY", "MY_CUSTOM_TOKEN",
}


def _load_module():
    spec = importlib.util.spec_from_file_location("visual_qa_under_test", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules["visual_qa_under_test"] = module
    spec.loader.exec_module(module)
    return module


vqa = _load_module()


# --------------------------------------------------------------------------- helpers


def config_file_for(home: Path) -> Path:
    if os.name == "nt":
        return home / "AppData" / "Roaming" / "agent-sprite-forge" / "config.json"
    return home / "xdg" / "agent-sprite-forge" / "config.json"


def clean_env(home: Path, extra: dict[str, str] | None = None) -> dict[str, str]:
    """A copy of the environment without provider keys/proxies, pointing config lookups at ``home``."""
    env: dict[str, str] = {}
    for key, value in os.environ.items():
        upper = key.upper()
        if upper in ENV_SECRET_NAMES or upper.endswith("_API_KEY"):
            continue
        if upper in {"HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "NO_PROXY"}:
            continue
        env[key] = value
    env["APPDATA"] = str(home / "AppData" / "Roaming")
    env["XDG_CONFIG_HOME"] = str(home / "xdg")
    env["HOME"] = str(home)
    env["USERPROFILE"] = str(home)
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    env["NO_PROXY"] = "*"
    env["no_proxy"] = "*"
    if extra:
        env.update(extra)
    return env


def run_cli(args: list[Any], *, cwd: Path, env: dict[str, str], timeout: int = 120) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(SCRIPT), *[str(a) for a in args]],
        cwd=str(cwd), env=env, capture_output=True, text=True,
        encoding="utf-8", errors="replace", timeout=timeout,
    )


def provider_args(fake: "FakeVision", secret_var: str = "VISUAL_QA_API_KEY") -> list[str]:
    return ["--provider", "custom", "--base-url", fake.base_url, "--model", "fake-vl", "--api-key-env", secret_var]


def draw_sprite(image: Image.Image, body: tuple[int, int, int] = (214, 72, 60)) -> None:
    """An opaque, non-square RGBA character so resizing/compositing is visible in pixel checks."""
    draw = ImageDraw.Draw(image)
    draw.rectangle((28, 36, 67, 95), fill=body + (255,))
    draw.ellipse((32, 14, 63, 45), fill=(246, 214, 180, 255))
    draw.rectangle((18, 72, 30, 112), fill=body + (255,))
    draw.rectangle((66, 72, 78, 112), fill=body + (255,))


def make_frame_image(size: tuple[int, int] = (96, 128)) -> Image.Image:
    image = Image.new("RGBA", size, (0, 0, 0, 0))
    draw_sprite(image)
    return image


def write_frames(directory: Path, count: int) -> list[Path]:
    directory.mkdir(parents=True, exist_ok=True)
    paths: list[Path] = []
    for index in range(count):
        path = directory / f"frame_{index:02d}.png"
        image = make_frame_image()
        # Vary one pixel per frame so frames are distinct files, not copies.
        image.putpixel((0, 0), (index * 20 % 256, 10, 20, 255))
        image.save(path)
        paths.append(path)
    return paths


def make_grid_sheet(path: Path, rows: int, cols: int, cell: tuple[int, int] = (96, 128)) -> Path:
    sheet = Image.new("RGBA", (cols * cell[0], rows * cell[1]), (0, 0, 0, 0))
    for index in range(rows * cols):
        row, col = divmod(index, cols)
        tile = Image.new("RGBA", cell, (0, 0, 0, 0))
        draw_sprite(tile, body=(40 + index * 25, 72, 60))
        sheet.paste(tile, (col * cell[0], row * cell[1]))
    path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(path)
    return path


# --------------------------------------------------------------------------- fake vision server


def _chat_body(text: str) -> bytes:
    payload = {
        "id": "chatcmpl-test",
        "object": "chat.completion",
        "model": "fake-vl",
        "choices": [{"index": 0, "message": {"role": "assistant", "content": text}, "finish_reason": "stop"}],
        "usage": {"prompt_tokens": 10, "completion_tokens": 10, "total_tokens": 20},
    }
    return json.dumps(payload, ensure_ascii=False).encode("utf-8")


def _scores(value: float = 0.92, **overrides: Any) -> dict[str, Any]:
    scores: dict[str, Any] = {"anatomy": value, "hands": value, "face": value, "coherence": value}
    scores.update(overrides)
    return scores


def _judgment(frame: int, **fields: Any) -> dict[str, Any]:
    item: dict[str, Any] = {"frame": frame}
    item.update(fields)
    return item


def pass_frames(frames: list[int] | range, value: float = 0.92) -> dict[str, Any]:
    return {
        "overall": "pass",
        "summary": "No defects found.",
        "frames": [_judgment(frame, verdict="pass", scores=_scores(value), issues=[]) for frame in frames],
    }


def fail_frame(frame: int, **fields: Any) -> dict[str, Any]:
    item: dict[str, Any] = {
        "frame": frame,
        "verdict": "fail",
        "scores": _scores(0.9, hands=0.38),
        "issues": [{"code": "extra_finger", "severity": "high", "detail": "Frame shows six fingers on the right hand."}],
        "suggested_fix": "Redraw the right hand with five fingers.",
    }
    item.update(fields)
    return {"overall": "fail", "summary": "Hand defect.", "frames": [item]}


class _Handler(BaseHTTPRequestHandler):
    server_version = "FakeVision/1.0"
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt: str, *args: Any) -> None:  # silence test output
        return

    def _handle(self) -> None:
        owner: FakeVision = self.server.owner  # type: ignore[attr-defined]
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length) if length else b""
        try:
            parsed = json.loads(raw.decode("utf-8"))
        except Exception:
            parsed = None
        with owner.lock:
            owner.calls.append({
                "method": self.command,
                "path": self.path,
                "headers": dict(self.headers.items()),
                "body": raw,
                "json": parsed,
            })
            if owner.echo_key_status is not None:
                status = owner.echo_key_status
                auth = self.headers.get("Authorization", "")
                body = json.dumps({
                    "error": {
                        "message": f"Incorrect API key provided: {auth}. Check your key and try again.",
                        "type": "invalid_request_error",
                        "code": "invalid_api_key",
                    }
                }).encode("utf-8")
                headers: dict[str, str] = {}
                owner.echo_key_status = None
            elif owner.queue:
                status, body, headers = owner.queue.pop(0)
            else:
                status, body, headers = owner.default
            delay = owner.delay
        try:
            if delay:
                time.sleep(delay)
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            for name, value in headers.items():
                self.send_header(name, value)
            self.end_headers()
            self.wfile.write(body)
        except OSError:
            pass

    do_POST = _handle
    do_GET = _handle


class FakeVision:
    def __init__(self) -> None:
        self.calls: list[dict[str, Any]] = []
        self.queue: list[tuple[int, bytes, dict[str, str]]] = []
        self.default: tuple[int, bytes, dict[str, str]] = (200, _chat_body(json.dumps(pass_frames([0]))), {})
        self.echo_key_status: int | None = None
        self.delay: float = 0.0
        self.lock = threading.Lock()
        self.base_url = ""
        self.endpoint = ""

    # -- queuing helpers -------------------------------------------------
    def queue_text(self, text: str, status: int = 200, headers: dict[str, str] | None = None) -> None:
        self.queue.append((status, _chat_body(text), dict(headers or {})))

    def queue_json(self, payload: Any, status: int = 200, headers: dict[str, str] | None = None) -> None:
        text = payload if isinstance(payload, str) else json.dumps(payload, ensure_ascii=False)
        self.queue.append((status, _chat_body(text), dict(headers or {})))

    def queue_raw(self, status: int, body: bytes, headers: dict[str, str] | None = None) -> None:
        self.queue.append((status, body, dict(headers or {})))

    def set_default(self, payload: dict[str, Any]) -> None:
        self.default = (200, _chat_body(json.dumps(payload, ensure_ascii=False)), {})


@pytest.fixture()
def fake():
    server = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
    server.daemon_threads = True  # type: ignore[attr-defined]
    owner = FakeVision()
    server.owner = owner  # type: ignore[attr-defined]
    thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.02}, daemon=True)
    thread.start()
    port = server.server_address[1]
    owner.base_url = f"http://127.0.0.1:{port}/v1"
    owner.endpoint = owner.base_url + "/chat/completions"
    try:
        yield owner
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


def reset_fake(fake: FakeVision, default: dict[str, Any] | None = None) -> None:
    with fake.lock:
        fake.calls.clear()
        fake.queue.clear()
        fake.echo_key_status = None
        fake.delay = 0.0
        if default is not None:
            fake.default = (200, _chat_body(json.dumps(default, ensure_ascii=False)), {})


def read_report(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


# --------------------------------------------------------------------------- redraw helper script

REDRAW_SCRIPT = r'''
import argparse
import json
import os
import pathlib
import shutil
import sys

parser = argparse.ArgumentParser()
parser.add_argument("--sheet", required=True)
parser.add_argument("--frame", required=True, type=int)
parser.add_argument("--action", default="")
parser.add_argument("--report", required=True)
parser.add_argument("--attempt", type=int, default=1)
parser.add_argument("--log", required=True)
parser.add_argument("--out-dir", required=True)
parser.add_argument("--mode", default="copy")
args = parser.parse_args()

record = {
    "sheet": args.sheet,
    "frame": args.frame,
    "action": args.action,
    "report": args.report,
    "attempt": args.attempt,
    "has_openai_key": "OPENAI_API_KEY" in os.environ,
    "has_siliconflow_key": "SILICONFLOW_API_KEY" in os.environ,
    "has_zhipu_key": "ZHIPUAI_API_KEY" in os.environ,
    "has_visual_key": "VISUAL_QA_API_KEY" in os.environ,
}
with open(args.log, "a", encoding="utf-8") as fh:
    fh.write(json.dumps(record, ensure_ascii=False) + "\n")

out_dir = pathlib.Path(args.out_dir)
out_dir.mkdir(parents=True, exist_ok=True)

if args.mode == "copy":
    dst = out_dir / ("redrawn_%d_%d.png" % (args.attempt, abs(args.frame)))
    shutil.copyfile(args.sheet, dst)
    print(json.dumps({"outputs": [str(dst)]}))
elif args.mode == "report":
    dst = out_dir / ("redrawn_report_%d_%d.png" % (args.attempt, abs(args.frame)))
    shutil.copyfile(args.sheet, dst)
    sidecar = out_dir / ("redrawn_report_%d_%d.json" % (args.attempt, abs(args.frame)))
    sidecar.write_text(json.dumps({"outputs": [str(dst)]}), encoding="utf-8")
    print(json.dumps({"report": str(sidecar)}))
elif args.mode == "echo_sheet":
    print(args.sheet)
elif args.mode == "noop":
    print("nothing to redraw")
elif args.mode == "fail":
    print("redraw helper exploded", file=sys.stderr)
    sys.exit(3)
else:
    raise SystemExit("unknown mode: " + args.mode)
'''


def write_redraw_script(directory: Path) -> Path:
    path = directory / "fake_redraw.py"
    path.write_text(REDRAW_SCRIPT, encoding="utf-8")
    return path


def redraw_template(script: Path, log: Path, out_dir: Path, mode: str = "copy") -> str:
    # Placeholders are inserted unquoted: the tool shell-quotes every substituted value.
    return (f'"{sys.executable}" "{script}" --sheet {{sheet}} --frame {{frame}} --action {{action}} '
            f'--report {{report}} --attempt {{attempt}} --log "{log}" --out-dir "{out_dir}" --mode {mode}')


def read_redraw_log(log: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines() if line.strip()]


# =========================================================================== tests: dry-run / plan


def test_dry_run_single_frame_plan(tmp_path, fake):
    frames = write_frames(tmp_path / "frames", 2)
    env = clean_env(tmp_path / "home", {"VISUAL_QA_API_KEY": SECRET_VISUAL})
    result = run_cli(
        [frames[0], "--action", "idle", "--fps", "12", "--expected-frames", "2", "--dry-run", "--json", *provider_args(fake)],
        cwd=tmp_path, env=env,
    )
    assert result.returncode == 0, result.stderr
    assert fake.calls == []  # dry-run never touches the network

    plan_file = tmp_path / "visual_qa_plan.json"
    assert plan_file.is_file()
    plan = json.loads(result.stdout)
    assert plan == read_report(plan_file)

    assert plan["schema"] == vqa.SCHEMA_PLAN
    assert plan["tool"]["name"] == "visual_qa.py"
    assert plan["mode"] == "dry-run"
    assert plan["network_calls"] == 0
    assert plan["action"] == "idle"
    assert plan["fps"] == 12
    assert plan["expected_frames"] == 2
    assert plan["input_args"] == [str(frames[0])]
    assert plan["inputs"] == [str(frames[0])]
    assert plan["grid"] == {"rows": 1, "cols": 1}
    assert plan["config_file"] is None
    assert plan["redraw"] is None

    assert plan["provider"] == {
        "name": "custom", "model": "fake-vl", "base_url": fake.base_url,
        "endpoint": fake.endpoint, "key_source": "environment:VISUAL_QA_API_KEY",
    }
    assert plan["settings"]["layout"] == "single"
    assert plan["settings"]["threshold"] == 0.7
    assert plan["settings"]["max_frames"] == 8
    assert plan["settings"]["max_image_side"] == 1536
    assert plan["timing"] == {
        "fps": 12.0, "expected_frames": 2, "actual_frames": 1,
        "expected_duration_s": round(2 / 12, 4), "actual_duration_s": round(1 / 12, 4),
    }
    assert plan["frames"] == [{"frame": 0, "source": str(frames[0]), "cell": None}]

    assert len(plan["requests"]) == 1
    request = plan["requests"][0]
    assert request["index"] == 0
    assert request["round"] == 0
    assert request["layout"] == "single"
    assert request["frames"] == [0]
    assert [image["kind"] for image in request["images"]] == ["frame"]
    image = request["images"][0]
    assert image["frames"] == [0]
    assert image["source_paths"] == [str(frames[0])]
    assert (image["width"], image["height"]) == (96, 128)
    assert image["mime"] == "image/png"
    assert len(image["sha256"]) == 64
    assert image["bytes"] > 0
    assert plan["images"] == [{**image, "request": 0}]  # top-level image index adds the owning request index

    preview = request["request"]
    assert preview["method"] == "POST"
    assert preview["url"] == fake.endpoint
    assert preview["headers"] == {"Content-Type": "application/json", "Authorization": "Bearer <API_KEY>"}
    assert preview["body"]["model"] == "fake-vl"
    assert preview["body"]["messages"][0]["role"] == "system"
    user = preview["body"]["messages"][1]
    assert user["role"] == "user"
    assert user["content"][0]["type"] == "text"
    assert user["content"][1] == {"type": "image_ref", "image_id": image["image_id"]}
    prompt = user["content"][0]["text"]
    assert 'Review sprite animation frames for the action: "idle".' in prompt
    assert "Total frames in the set: 1." in prompt
    assert "Target playback: 12 fps." in prompt
    assert "Expected frame count: 2." in prompt
    assert "frame 0 (frame_00.png) shown as a single frame image" in prompt
    assert "Return the JSON object now" in prompt
    assert "**hands" not in prompt  # prompt uses JSON keys, no markdown

    # The plan never stores image base64 and never stores the key value.
    plan_text = plan_file.read_text(encoding="utf-8")
    assert "data:image/png;base64" not in plan_text
    assert SECRET_VISUAL not in plan_text
    assert SECRET_VISUAL not in result.stdout
    assert "notProven" in plan and plan["notProven"]


def test_dry_run_contact_sheet_bounds(tmp_path, fake):
    frames = write_frames(tmp_path / "frames", 3)
    env = clean_env(tmp_path / "home")
    result = run_cli(
        [*frames, "--action", "attack", "--dry-run", "--json", "--layout", "contact",
         "--max-frames", "8", "--max-image-side", "420", "--cell-size", "190", *provider_args(fake)],
        cwd=tmp_path, env=env,
    )
    assert result.returncode == 0, result.stderr
    assert fake.calls == []
    plan = json.loads(result.stdout)
    assert plan["settings"]["layout"] == "contact"
    assert plan["settings"]["cell_size"] == 190
    assert plan["settings"]["max_image_side"] == 420
    request = plan["requests"][0]
    assert request["layout"] == "contact"
    assert request["frames"] == [0, 1, 2]
    assert len(request["images"]) == 1
    image = request["images"][0]
    assert image["kind"] == "contact_sheet"
    assert image["role"] == "target"
    assert image["frames"] == [0, 1, 2]
    assert image["source_paths"] == [str(path) for path in frames]
    # margin=4, gap=4, cell=190x190, label band=18 -> 2x2 grid => 392x392 (<= 420).
    assert (image["width"], image["height"]) == (392, 392)
    preview_text = request["request"]["body"]["messages"][1]["content"][0]["text"]
    assert "contact sheet of frames 0-2" in preview_text
    assert "2 columns x 2 rows" in preview_text
    assert "labelled F<frame number>" in preview_text
    assert "Review exactly these frames: 0, 1, 2." in preview_text


def test_dry_run_frames_layout_with_reference_and_batches(tmp_path, fake):
    frames = write_frames(tmp_path / "frames", 3)
    reference = tmp_path / "hero.png"
    make_frame_image((64, 64)).save(reference)
    env = clean_env(tmp_path / "home")
    result = run_cli(
        [*frames, "--reference", reference, "--action", "walk", "--dry-run", "--json",
         "--layout", "frames", "--max-frames", "2", *provider_args(fake)],
        cwd=tmp_path, env=env,
    )
    assert result.returncode == 0, result.stderr
    assert fake.calls == []
    plan = json.loads(result.stdout)
    assert len(plan["requests"]) == 2
    assert [request["frames"] for request in plan["requests"]] == [[0, 1], [2]]
    all_layouts = [request["layout"] for request in plan["requests"]]
    assert all_layouts == ["frames", "frames"]

    first, second = plan["requests"]
    assert [(image["role"], image["kind"], image["frames"]) for image in first["images"]] == [
        ("reference", "reference", []),
        ("target", "frame", [0]),
        ("target", "frame", [1]),
    ]
    assert [(image["role"], image["kind"], image["frames"]) for image in second["images"]] == [
        ("reference", "reference", []),
        ("reference", "reference_frame", [0]),
        ("target", "frame", [2]),
    ]
    ref_image = first["images"][0]
    assert ref_image["source_paths"] == [str(reference)]
    assert (ref_image["width"], ref_image["height"]) == (64, 64)

    first_prompt = first["request"]["body"]["messages"][1]["content"][0]["text"]
    assert "approved reference design" in first_prompt
    assert "frame 0 (frame_00.png) shown as a single frame image" in first_prompt
    second_prompt = second["request"]["body"]["messages"][1]["content"][0]["text"]
    assert "reference image of already-reviewed frame 0; use it to spot drift" in second_prompt
    assert "frame 2 (frame_02.png) shown as a single frame image" in second_prompt
    assert "Review exactly these frames: 2." in second_prompt
    # No image base64 leaks into the plan document.
    assert "data:image/png;base64" not in json.dumps(plan)


def test_contact_sheet_sizing_stays_bounded(tmp_path, fake):
    """10 frames at defaults -> two requests, each image <= 1536 px, second one references the first."""
    frames = write_frames(tmp_path / "frames", 10)
    env = clean_env(tmp_path / "home")
    result = run_cli(
        [*frames, "--action", "run", "--dry-run", "--json", "--layout", "contact", *provider_args(fake)],
        cwd=tmp_path, env=env,
    )
    assert result.returncode == 0, result.stderr
    plan = json.loads(result.stdout)
    assert plan["settings"]["max_frames"] == 8
    assert plan["settings"]["max_image_side"] == 1536
    assert plan["settings"]["layout"] == "contact"
    first, second = plan["requests"]
    assert first["frames"] == list(range(0, 8))
    assert second["frames"] == [8, 9]
    assert [image["kind"] for image in first["images"]] == ["contact_sheet"]
    assert [image["kind"] for image in second["images"]] == ["reference_contact_sheet", "contact_sheet"]
    ref = second["images"][0]
    assert ref["frames"] == list(range(0, 8))
    assert ref["role"] == "reference"
    # 8 frames -> 3x3 grid: 24 + 3*498 + 2*9 = 1536 px; 2 frames -> 1x2 grid: 24 + 2*512 + 9 wide.
    assert (first["images"][0]["width"], first["images"][0]["height"]) == (1536, 1536)
    assert (second["images"][1]["width"], second["images"][1]["height"]) == (1057, 536)
    for request in (first, second):
        for image in request["images"]:
            assert image["width"] <= 1536 and image["height"] <= 1536
    second_prompt = second["request"]["body"]["messages"][1]["content"][0]["text"]
    assert "reference contact sheet of already-reviewed frames 0-7" in second_prompt
    assert "contact sheet of frames 8-9" in second_prompt
    assert "6 columns x 3 rows" not in second_prompt  # second batch is 1 row x 2 columns
    assert "1 columns x 2 rows" in second_prompt or "2 columns x 1 rows" in second_prompt


def test_plan_includes_redraw_section(tmp_path, fake):
    frames = write_frames(tmp_path / "frames", 1)
    env = clean_env(tmp_path / "home")
    template = 'python redraw.py --sheet {sheet} --frame {frame} --action {action} --report {report} --attempt {attempt}'
    result = run_cli(
        [frames[0], "--action", "hit", "--dry-run", "--json", "--redraw-cmd", template,
         "--max-redraws", "2", "--redraw-timeout", "30", *provider_args(fake)],
        cwd=tmp_path, env=env,
    )
    assert result.returncode == 0, result.stderr
    plan = json.loads(result.stdout)
    redraw = plan["redraw"]
    assert redraw["enabled"] is True
    assert redraw["command"] == template
    assert redraw["max_rounds"] == 2
    assert redraw["timeout"] == 30
    assert redraw["placeholders"] == ["sheet", "frame", "action", "report", "attempt"]
    assert "in-place overwrite" in redraw["outputs_contract"]
    assert plan["settings"]["redraw"] == {"enabled": True, "max_rounds": 2, "timeout": 30}


# =========================================================================== tests: inputs and slicing


def test_sliced_sheet_report_and_frames(tmp_path, fake):
    sheet = make_grid_sheet(tmp_path / "walk_sheet.png", rows=2, cols=3)
    env = clean_env(tmp_path / "home", {"OPENAI_API_KEY": SECRET_OPENAI})
    report_path = tmp_path / "walk_report.json"
    fake.set_default(pass_frames(list(range(6))))
    result = run_cli(
        [sheet, "--action", "walk", "--rows", "2", "--cols", "3",
         "--provider", "openai", "--base-url", fake.base_url, "--model", "gpt-fake",
         "--report", report_path, "--json"],
        cwd=tmp_path, env=env,
    )
    assert result.returncode == 0, result.stderr
    report = read_report(report_path)
    assert report["schema"] == vqa.SCHEMA_REPORT
    assert report["mode"] == "qa"
    assert json.loads(result.stdout) == report
    assert report["grid"] == {"rows": 2, "cols": 3}
    assert report["inputs"] == [str(sheet)]
    assert report["action"] == "walk"
    assert report["provider"]["name"] == "openai"
    assert report["provider"]["key_source"] == "environment:OPENAI_API_KEY"
    assert report["provider"]["endpoint"] == fake.endpoint
    assert report["network_calls"] == 1

    frames = report["frames"]
    assert len(frames) == 6
    assert [(f["frame"], f["cell"], f["cell_index"]) for f in frames] == [
        (index, [index // 3, index % 3], index) for index in range(6)
    ]
    assert all(f["source"] == str(sheet) for f in frames)
    assert all(f["verdict"] == "pass" for f in frames)

    # 6 frames -> 2 rows x 3 cols contact sheet: 24 + 3*498 + 2*9 = 1536 wide, 24 + 2*498 + 9 = 1029 tall.
    assert len(report["images"]) == 1
    image = report["images"][0]
    assert image["kind"] == "contact_sheet"
    assert image["frames"] == [0, 1, 2, 3, 4, 5]
    assert image["source_paths"] == [str(sheet)]
    assert (image["width"], image["height"]) == (1536, 1057) and image["width"] <= 1536

    # One real HTTP request; the body carries the contact sheet as a PNG data URL.
    assert len(fake.calls) == 1
    call = fake.calls[0]
    assert call["method"] == "POST" and call["path"] == "/v1/chat/completions"
    assert call["headers"]["Authorization"] == f"Bearer {SECRET_OPENAI}"
    payload = call["json"]
    assert payload["model"] == "gpt-fake"
    assert payload["temperature"] == 0.0
    assert payload["max_tokens"] == 2400
    parts = payload["messages"][1]["content"]
    assert parts[0]["type"] == "text"
    assert parts[1]["type"] == "image_url"
    data_url = parts[1]["image_url"]["url"]
    assert data_url.startswith("data:image/png;base64,")
    import base64
    import hashlib
    png = base64.b64decode(data_url.split(",", 1)[1])
    assert png.startswith(b"\x89PNG\r\n\x1a\n")
    assert hashlib.sha256(png).hexdigest() == image["sha256"]
    prompt = parts[0]["text"]
    assert "Total frames in the set: 6." in prompt
    assert "contact sheet of frames 0-5" in prompt
    assert "3 columns x 2 rows" in prompt
    assert "labelled F<frame number>" in prompt  # the prompt tells the model how cells are labelled
    assert "Review exactly these frames: 0, 1, 2, 3, 4, 5." in prompt

    assert report["requests"][0]["status"] == "ok"
    assert report["requests"][0]["http_status"] == 200
    assert report["requests"][0]["attempts"] == 1
    assert report["requests"][0]["frames"] == [0, 1, 2, 3, 4, 5]
    assert report["overall"]["verdict"] == "pass"
    assert report["overall"]["gate_pass"] is True
    assert report["overall"]["counts"] == {"pass": 6, "fail": 0, "uncertain": 0}
    assert report["redraw"] is None
    assert report["timing"] == {
        "fps": None, "expected_frames": None, "actual_frames": 6,
        "expected_duration_s": None, "actual_duration_s": None,
    }
    check_ids = [check["id"] for check in report["checks"]]
    assert check_ids == ["anatomy", "hands", "face", "coherence", "frame_count"]
    assert all(check["status"] == "pass" for check in report["checks"][:4])
    assert report["checks"][-1]["status"] == "skipped"

    report_text = report_path.read_text(encoding="utf-8")
    assert SECRET_OPENAI not in report_text
    assert SECRET_OPENAI not in result.stdout
    assert SECRET_OPENAI not in result.stderr


def test_glob_directory_and_natural_order(tmp_path, fake):
    directory = tmp_path / "frames_dir"
    directory.mkdir()
    for name in ("frame_1.png", "frame_2.png", "frame_10.png"):
        make_frame_image().save(directory / name)
    (directory / "notes.txt").write_text("not an image", encoding="utf-8")
    sub = directory / "nested"
    sub.mkdir()
    make_frame_image().save(sub / "frame_3.png")
    env = clean_env(tmp_path / "home")
    base = ["--action", "idle", "--dry-run", "--json", *provider_args(fake)]

    result = run_cli([str(directory / "*.png"), *base], cwd=tmp_path, env=env)
    assert result.returncode == 0, result.stderr
    plan = json.loads(result.stdout)
    assert [Path(item).name for item in plan["inputs"]] == ["frame_1.png", "frame_2.png", "frame_10.png"]
    assert plan["input_args"] == [str(directory / "*.png")]

    result = run_cli([str(directory), *base], cwd=tmp_path, env=env)
    assert result.returncode == 0, result.stderr
    plan = json.loads(result.stdout)
    assert [Path(item).name for item in plan["inputs"]] == ["frame_1.png", "frame_2.png", "frame_10.png"]

    result = run_cli([str(directory), "--recursive", *base], cwd=tmp_path, env=env)
    assert result.returncode == 0, result.stderr
    plan = json.loads(result.stdout)
    assert [Path(item).name for item in plan["inputs"]] == ["frame_1.png", "frame_2.png", "frame_10.png", "frame_3.png"]

    # Several explicit inputs keep their given order; a directory passed twice is not duplicated silently
    # (each input is expanded independently, so frames are simply numbered in order).
    result = run_cli([str(directory / "frame_10.png"), str(directory / "frame_2.png"), "--action", "idle",
                      "--dry-run", "--json", *provider_args(fake)], cwd=tmp_path, env=env)
    assert result.returncode == 0, result.stderr
    plan = json.loads(result.stdout)
    assert [Path(item).name for item in plan["inputs"]] == ["frame_10.png", "frame_2.png"]
    assert [frame["source"] for frame in plan["frames"]] == [str(directory / "frame_10.png"), str(directory / "frame_2.png")]


def test_expected_frames_mismatch_fails(tmp_path, fake):
    sheet = make_grid_sheet(tmp_path / "attack_sheet.png", rows=2, cols=3)
    env = clean_env(tmp_path / "home", {"OPENAI_API_KEY": SECRET_OPENAI})
    report_path = tmp_path / "attack_report.json"
    fake.set_default(pass_frames(list(range(6))))
    result = run_cli(
        [sheet, "--action", "attack", "--rows", "2", "--cols", "3", "--expected-frames", "5",
         "--provider", "openai", "--base-url", fake.base_url, "--model", "gpt-fake",
         "--report", report_path, "--json"],
        cwd=tmp_path, env=env,
    )
    assert result.returncode == 2, result.stderr
    report = read_report(report_path)
    assert report["overall"]["verdict"] == "fail"
    assert report["overall"]["gate_pass"] is False
    assert report["overall"]["exit_code"] == 2
    assert report["overall"]["model_overall"] == "pass"
    assert report["overall"]["counts"] == {"pass": 6, "fail": 0, "uncertain": 0}
    assert all(frame["verdict"] == "pass" for frame in report["frames"])
    frame_count = report["checks"][-1]
    assert frame_count["id"] == "frame_count"
    assert frame_count["status"] == "fail"
    assert (frame_count["value"], frame_count["expected"]) == (6, 5)
    assert report["timing"]["expected_frames"] == 5
    assert report["timing"]["actual_frames"] == 6
    assert json.loads(result.stdout) == report


# =========================================================================== tests: parsing and verdicts


def test_parsing_robustness_fence_prose_aliases_and_trailing_commas(tmp_path, fake):
    frames = write_frames(tmp_path / "frames", 3)
    env = clean_env(tmp_path / "home", {"VISUAL_QA_API_KEY": SECRET_VISUAL})
    reply = (
        "Sure! Here is the review of the three frames:\n"
        "```json\n"
        "{\n"
        '  "overall": "PASS",\n'
        '  "summary": "Looks consistent.",\n'
        '  "frames": [\n'
        '    {"frame": 0, "verdict": "passed", "scores": {"body": "90%", "hand": 85, "head": 9, "pose": 0.88}, "issues": []},\n'
        '    {"frame": 1, "verdict": "ok", "scores": {"anatomy": 0.9, "hands": 0.9, "face": 0.9, "coherence": 0.9}},\n'
        '    {"frame": 2, "verdict": "pass", "scores": {"anatomy": 0.9, "hands": 0.9, "face": 0.9, "coherence": 0.9}, '
        '"issues": [{"code": "extra-finger", "severity": "low", "detail": "minor"},]},\n'
        "  ],\n"
        "}\n"
        "```\n"
        "Let me know if you need anything else.\n"
    )
    report_path = tmp_path / "fence_report.json"
    fake.set_default({"unused": True})
    fake.queue_text(reply)
    result = run_cli(
        [*frames, "--action", "idle", "--layout", "frames", "--max-frames", "8", *provider_args(fake),
         "--report", report_path, "--json"],
        cwd=tmp_path, env=env,
    )
    assert result.returncode == 0, result.stderr
    report = read_report(report_path)
    assert report["overall"]["verdict"] == "pass"
    assert report["overall"]["gate_pass"] is True
    assert report["overall"]["model_overall"] == "pass"
    assert report["overall"]["model_summary"] == "Looks consistent."
    assert report["warnings"] == []
    assert report["requests"][0]["status"] == "ok"
    assert report["requests"][0]["raw"].startswith("Sure! Here is the review")
    assert "```json" in report["requests"][0]["raw"]
    assert report["requests"][0]["raw_truncated"] is False

    f0, f1, f2 = report["frames"]
    assert [f["verdict"] for f in report["frames"]] == ["pass", "pass", "pass"]
    assert f0["scores"] == {"anatomy": 0.9, "hands": 0.85, "face": 0.9, "coherence": 0.88}
    assert f0["model_verdict"] == "pass"
    assert f0["issues"] == []
    assert f1["scores"] == {"anatomy": 0.9, "hands": 0.9, "face": 0.9, "coherence": 0.9}
    assert f2["issues"] == [{"code": "extra_finger", "severity": "low", "detail": "minor"}]
    checks = {check["id"]: check for check in report["checks"]}
    assert checks["hands"]["status"] == "pass"
    assert checks["hands"]["issues"] == 1
    assert checks["hands"]["high_severity_issues"] == 0
    assert checks["hands"]["min_score"] == 0.85


def test_parsing_reordered_and_extra_judgments_and_dict_frames(tmp_path, fake):
    frames = write_frames(tmp_path / "frames", 2)
    env = clean_env(tmp_path / "home", {"VISUAL_QA_API_KEY": SECRET_VISUAL})

    # Judgments arrive in reverse order plus an extra one for a frame that was not requested.
    reply = json.dumps({
        "overall": "pass",
        "frames": [
            _judgment(1, verdict="pass", scores=_scores(0.91), issues=[]),
            _judgment(0, verdict="pass", scores=_scores(0.93), issues=[]),
            _judgment(5, verdict="fail", scores=_scores(0.2), issues=[{"code": "missing_arm", "severity": "high"}]),
        ],
    })
    fake.set_default({"unused": True})
    fake.queue_text(reply)
    report_path = tmp_path / "order_report.json"
    result = run_cli(
        [*frames, "--action", "jump", *provider_args(fake), "--report", report_path, "--json"],
        cwd=tmp_path, env=env,
    )
    assert result.returncode == 0, result.stderr
    report = read_report(report_path)
    assert [f["verdict"] for f in report["frames"]] == ["pass", "pass"]
    assert report["frames"][0]["scores"]["anatomy"] == 0.93
    assert report["frames"][1]["scores"]["anatomy"] == 0.91
    assert report["overall"]["verdict"] == "pass"
    warnings = "\n".join(report["warnings"])
    assert "ignored model judgment for frame 5" in warnings

    # "frames" given as an object keyed by frame index is accepted too.
    fake.queue_text(json.dumps({
        "overall": "pass",
        "frames": {"0": {"verdict": "pass", "scores": _scores(0.9), "issues": []}},
    }))
    single = write_frames(tmp_path / "single", 1)
    report_path2 = tmp_path / "dict_report.json"
    result = run_cli(
        [single[0], "--action", "idle", *provider_args(fake), "--report", report_path2, "--json"],
        cwd=tmp_path, env=env,
    )
    assert result.returncode == 0, result.stderr
    report = read_report(report_path2)
    assert report["frames"][0]["verdict"] == "pass"
    assert report["overall"]["verdict"] == "pass"


def test_threshold_rule_and_high_issue_override_model_verdict(tmp_path, fake):
    frames = write_frames(tmp_path / "frames", 2)
    env = clean_env(tmp_path / "home", {"VISUAL_QA_API_KEY": SECRET_VISUAL})
    report_path = tmp_path / "threshold_report.json"

    # Model says "pass" on both frames but hands score on frame 1 is below 0.7 -> rule forces fail.
    fake.set_default({"unused": True})
    fake.queue_json({
        "overall": "pass",
        "frames": [
            _judgment(0, verdict="pass", scores=_scores(0.9), issues=[]),
            _judgment(1, verdict="pass", scores=_scores(0.9, hands=0.4), issues=[], suggested_fix=""),
        ],
    })
    result = run_cli(
        [*frames, "--action", "wave", "--threshold", "0.7", *provider_args(fake),
         "--report", report_path, "--json"],
        cwd=tmp_path, env=env,
    )
    assert result.returncode == 2, result.stderr
    report = read_report(report_path)
    assert report["overall"]["verdict"] == "fail"
    assert report["overall"]["gate_pass"] is False
    assert report["overall"]["exit_code"] == 2
    assert report["overall"]["model_overall"] == "pass"
    assert report["overall"]["threshold"] == 0.7
    assert report["overall"]["counts"] == {"pass": 1, "fail": 1, "uncertain": 0}
    f0, f1 = report["frames"]
    assert f0["verdict"] == "pass"
    assert f1["verdict"] == "fail"
    assert f1["model_verdict"] == "pass"
    assert f1["suggested_fix"] == "Redraw frame 1 and fix below threshold 0.7 (hands 0.40)."
    checks = {check["id"]: check for check in report["checks"]}
    assert checks["hands"]["status"] == "fail"
    assert checks["hands"]["min_score"] == 0.4
    assert checks["hands"]["frames_below"] == [1]
    assert checks["hands"]["high_severity_issues"] == 0
    for name in ("anatomy", "face", "coherence"):
        assert checks[name]["status"] == "pass"

    # High-severity issue overrides a model "pass" even when every score is above threshold.
    fake.queue_json({
        "overall": "pass",
        "frames": [_judgment(0, verdict="pass", scores=_scores(0.95), issues=[
            {"code": "extra-finger", "severity": "critical", "detail": "Six fingers on the left hand."},
        ])],
    })
    single = write_frames(tmp_path / "single", 1)
    report_path2 = tmp_path / "issue_report.json"
    result = run_cli(
        [single[0], "--action", "wave", *provider_args(fake), "--report", report_path2, "--json"],
        cwd=tmp_path, env=env,
    )
    assert result.returncode == 2, result.stderr
    report = read_report(report_path2)
    frame = report["frames"][0]
    assert frame["verdict"] == "fail"
    assert frame["model_verdict"] == "pass"
    assert frame["scores"] == {"anatomy": 0.95, "hands": 0.95, "face": 0.95, "coherence": 0.95}
    assert frame["issues"] == [{"code": "extra_finger", "severity": "high", "detail": "Six fingers on the left hand."}]
    assert frame["suggested_fix"] == "Redraw frame 0 and fix extra_finger: Six fingers on the left hand."
    checks = {check["id"]: check for check in report["checks"]}
    assert checks["hands"]["status"] == "fail"
    assert checks["hands"]["high_severity_issues"] == 1
    assert checks["hands"]["frames_below"] == []
    assert checks["hands"]["min_score"] == 0.95
    assert checks["anatomy"]["status"] == "pass"
    assert report["overall"]["verdict"] == "fail"
    assert report["overall"]["model_overall"] == "pass"


def test_fail_on_uncertain_and_missing_judgment(tmp_path, fake):
    frames = write_frames(tmp_path / "frames", 2)
    env = clean_env(tmp_path / "home", {"VISUAL_QA_API_KEY": SECRET_VISUAL})
    uncertain_reply = {
        "overall": "uncertain",
        "frames": [
            _judgment(0, verdict="pass", scores=_scores(0.9), issues=[]),
            _judgment(1, verdict="uncertain", scores={"anatomy": 0.9, "hands": 0.85, "face": 0.8, "coherence": None}, issues=[]),
        ],
    }
    fake.set_default({"unused": True})

    # Default --fail-on fail: an uncertain frame does not fail the gate.
    fake.queue_json(uncertain_reply)
    report_path = tmp_path / "uncertain_default.json"
    result = run_cli(
        [*frames, "--action", "cast", *provider_args(fake), "--report", report_path, "--json"],
        cwd=tmp_path, env=env,
    )
    assert result.returncode == 0, result.stderr
    report = read_report(report_path)
    assert report["overall"]["verdict"] == "uncertain"
    assert report["overall"]["gate_pass"] is True
    assert report["overall"]["exit_code"] == 0
    assert report["overall"]["fail_on"] == "fail"
    assert report["overall"]["counts"] == {"pass": 1, "fail": 0, "uncertain": 1}
    f1 = report["frames"][1]
    assert f1["verdict"] == "uncertain"
    assert f1["scores"] == {"anatomy": 0.9, "hands": 0.85, "face": 0.8, "coherence": None}
    assert f1["model_verdict"] == "uncertain"
    assert f1["suggested_fix"] == "Review frame 1 at full size and re-run visual QA (missing scores for coherence)."
    checks = {check["id"]: check for check in report["checks"]}
    assert checks["coherence"]["status"] == "uncertain"
    assert checks["hands"]["status"] == "pass"

    # --fail-on uncertain: the same reply now fails the gate.
    fake.queue_json(uncertain_reply)
    report_path2 = tmp_path / "uncertain_strict.json"
    result = run_cli(
        [*frames, "--action", "cast", "--fail-on", "uncertain", *provider_args(fake),
         "--report", report_path2, "--json"],
        cwd=tmp_path, env=env,
    )
    assert result.returncode == 2, result.stderr
    report = read_report(report_path2)
    assert report["overall"]["verdict"] == "uncertain"
    assert report["overall"]["gate_pass"] is False
    assert report["overall"]["exit_code"] == 2
    assert report["overall"]["fail_on"] == "uncertain"
    assert report["settings"]["fail_on"] == "uncertain"

    # --fail-on uncertain also routes uncertain frames to the redraw hook.
    redraw_dir = tmp_path / "redraw"
    redraw_dir.mkdir()
    script = write_redraw_script(redraw_dir)
    log = redraw_dir / "redraw.log"
    template = redraw_template(script, log, redraw_dir / "out", mode="noop")
    fake.queue_json(uncertain_reply)
    report_path3 = tmp_path / "uncertain_redraw.json"
    result = run_cli(
        [*frames, "--action", "cast", "--fail-on", "uncertain", *provider_args(fake),
         "--report", report_path3, "--redraw-cmd", template, "--max-redraws", "1", "--json"],
        cwd=tmp_path, env=env,
    )
    assert result.returncode == 2, result.stderr
    report = read_report(report_path3)
    assert report["redraw"]["enabled"] is True
    assert report["redraw"]["attempts_used"] == 1
    assert report["redraw"]["fixed"] is False
    rounds = report["redraw"]["rounds"]
    assert len(rounds) == 1
    assert [target["frame"] for target in rounds[0]["targets"]] == [1]
    assert rounds[0]["requalified"] is False
    assert "produced no output images" in rounds[0]["note"]

    # A model omitting a frame entirely gets "missing_judgment" and an uncertain verdict.
    single = write_frames(tmp_path / "single", 2)
    fake.queue_json({"overall": "pass", "frames": [_judgment(0, verdict="pass", scores=_scores(0.9), issues=[])]})
    report_path4 = tmp_path / "missing_report.json"
    result = run_cli(
        [*single, "--action", "cast", *provider_args(fake), "--report", report_path4, "--json"],
        cwd=tmp_path, env=env,
    )
    assert result.returncode == 0, result.stderr
    report = read_report(report_path4)
    missing = report["frames"][1]
    assert missing["verdict"] == "uncertain"
    assert missing["model_verdict"] is None
    assert missing["scores"] == {"anatomy": None, "hands": None, "face": None, "coherence": None}
    assert missing["issues"] == [{"code": "missing_judgment", "severity": "medium",
                                  "detail": "The model returned no judgment for this frame."}]
    assert missing["suggested_fix"] == "Re-run visual QA for frame 1; the model did not return a judgment."
    assert missing["source"] == str(single[1])
    assert missing["cell"] is None
    assert report["overall"]["verdict"] == "uncertain"
    assert report["overall"]["counts"] == {"pass": 1, "fail": 0, "uncertain": 1}
    assert any("model returned no judgment for frame 1" in warning for warning in report["warnings"])


def test_malformed_replies_are_uncertain_and_bad_transport_is_error(tmp_path, fake):
    frames = write_frames(tmp_path / "frames", 1)
    env = clean_env(tmp_path / "home", {"VISUAL_QA_API_KEY": SECRET_VISUAL})
    report_path = tmp_path / "malformed_report.json"
    fake.set_default({"unused": True})

    # 1) Plain prose, no JSON at all.
    fake.queue_text("I cannot evaluate this image, sorry.")
    result = run_cli(
        [frames[0], "--action", "idle", *provider_args(fake), "--report", report_path, "--json"],
        cwd=tmp_path, env=env,
    )
    assert result.returncode == 0, result.stderr
    report = read_report(report_path)
    assert report["requests"][0]["status"] == "invalid_json"
    assert report["frames"][0]["verdict"] == "uncertain"
    assert report["frames"][0]["scores"] == {"anatomy": None, "hands": None, "face": None, "coherence": None}
    assert report["frames"][0]["model_verdict"] is None
    assert report["overall"]["verdict"] == "uncertain"
    assert report["overall"]["gate_pass"] is True
    assert any("not valid JSON" in warning for warning in report["warnings"])
    assert json.loads(result.stdout) == report

    # Same malformed reply under --fail-on uncertain fails the gate.
    report_path2 = tmp_path / "malformed_strict.json"
    fake.queue_text("I cannot evaluate this image, sorry.")
    result = run_cli(
        [frames[0], "--action", "idle", "--fail-on", "uncertain", *provider_args(fake),
         "--report", report_path2, "--json"],
        cwd=tmp_path, env=env,
    )
    assert result.returncode == 2, result.stderr
    report = read_report(report_path2)
    assert report["overall"]["verdict"] == "uncertain"
    assert report["overall"]["gate_pass"] is False

    # 2) Valid JSON, but "frames" is not a list.
    report_path3 = tmp_path / "bad_frames.json"
    fake.queue_text('{"overall": "pass", "frames": "looks fine to me"}')
    result = run_cli(
        [frames[0], "--action", "idle", *provider_args(fake), "--report", report_path3, "--json"],
        cwd=tmp_path, env=env,
    )
    assert result.returncode == 0, result.stderr
    report = read_report(report_path3)
    assert report["requests"][0]["status"] == "ok"
    assert report["frames"][0]["verdict"] == "uncertain"
    assert any("not a list" in warning for warning in report["warnings"])

    # 3) Valid JSON that is an empty object -> no judgments, all uncertain, but not a transport error.
    report_path4 = tmp_path / "empty_object.json"
    fake.queue_text("{}")
    result = run_cli(
        [frames[0], "--action", "idle", *provider_args(fake), "--report", report_path4, "--json"],
        cwd=tmp_path, env=env,
    )
    assert result.returncode == 0, result.stderr
    report = read_report(report_path4)
    assert report["requests"][0]["status"] == "ok"
    assert report["frames"][0]["verdict"] == "uncertain"
    assert report["overall"]["verdict"] == "uncertain"
    assert any("no frame judgments" in warning for warning in report["warnings"])

    # 4) Valid JSON, explicitly null frames.
    report_path5 = tmp_path / "null_frames.json"
    fake.queue_text('{"overall": "pass", "frames": null}')
    result = run_cli(
        [frames[0], "--action", "idle", *provider_args(fake), "--report", report_path5, "--json"],
        cwd=tmp_path, env=env,
    )
    assert result.returncode == 0, result.stderr
    report = read_report(report_path5)
    assert report["frames"][0]["verdict"] == "uncertain"

    # -- end of malformed-reply cases (all exit 0, advisory) --

    # 5) HTTP 200 with a non-JSON body -> hard error, exit 1, no report written.
    for name, body, needle in [
        ("html_body.json", b"<html><body>gateway error</body></html>", "non-JSON body"),
        ("list_body.json", b"[1, 2, 3]", "not an object"),
        ("empty_choices.json", b'{"choices": []}', "no choices"),
        ("empty_reply.json", _chat_body("   "), "empty reply"),
    ]:
        report_name = tmp_path / name
        fake.queue_raw(200, body)
        result = run_cli(
            [frames[0], "--action", "idle", "--retries", "0", *provider_args(fake),
             "--report", report_name, "--json"],
            cwd=tmp_path, env=env,
        )
        assert result.returncode == 1, (name, result.returncode, result.stdout, result.stderr)
        assert needle in result.stderr, (name, result.stderr)
        assert "Traceback" not in result.stderr
        assert not report_name.exists()
        assert result.stdout.strip() == ""

    # 6) Missing input / no frames never reach the network.
    fake.calls.clear()
    result = run_cli([str(tmp_path / "nope.png"), "--action", "idle", *provider_args(fake)], cwd=tmp_path, env=env)
    assert result.returncode == 1
    assert "input not found" in result.stderr
    assert fake.calls == []


# =========================================================================== tests: HTTP behaviour and keys


def test_missing_api_key_is_an_error_and_no_network_call(tmp_path, fake):
    frames = write_frames(tmp_path / "frames", 1)
    home = tmp_path / "home"
    env = clean_env(home)
    report_path = tmp_path / "report.json"

    result = run_cli(
        [frames[0], "--action", "idle", "--provider", "openai", "--base-url", fake.base_url,
         "--report", report_path, "--json"],
        cwd=tmp_path, env=env,
    )
    assert result.returncode == 1
    assert fake.calls == []
    assert not report_path.exists()
    assert "no API key configured for vision provider 'openai'" in result.stderr
    assert "OPENAI_API_KEY" in result.stderr
    assert str(config_file_for(home)) in result.stderr
    assert "--api-key-env" in result.stderr
    assert "Traceback" not in result.stderr
    assert result.stdout.strip() == ""

    # A present key for a *different* provider does not satisfy siliconflow.
    env2 = clean_env(home, {"OPENAI_API_KEY": SECRET_OPENAI})
    result = run_cli(
        [frames[0], "--action", "idle", "--provider", "siliconflow", "--base-url", fake.base_url,
         "--report", report_path, "--json"],
        cwd=tmp_path, env=env2,
    )
    assert result.returncode == 1
    assert fake.calls == []
    assert "provider 'siliconflow'" in result.stderr
    assert "SILICONFLOW_API_KEY" in result.stderr
    assert SECRET_OPENAI not in result.stderr

    # --api-key-env pointing at an unset variable is reported by name only.
    env3 = clean_env(home)
    result = run_cli(
        [frames[0], "--action", "idle", *provider_args(fake, secret_var="MY_QA_KEY"),
         "--report", report_path, "--json"],
        cwd=tmp_path, env=env3,
    )
    assert result.returncode == 1
    assert fake.calls == []
    assert "MY_QA_KEY" in result.stderr
    assert "no API key configured" in result.stderr

    # Dry-run without a key only warns, exit 0, no network.
    result = run_cli([frames[0], "--action", "idle", "--dry-run", "--json"], cwd=tmp_path, env=env)
    assert result.returncode == 0, result.stderr
    plan = json.loads(result.stdout)
    assert plan["provider"]["name"] == "openai"
    assert plan["provider"]["key_source"] is None
    assert any("dry-run: no API key configured for provider 'openai'" in w for w in plan["warnings"])
    assert fake.calls == []


def test_api_key_is_not_leaked_in_report_or_stdout(tmp_path, fake):
    frames = write_frames(tmp_path / "frames", 1)
    env = clean_env(tmp_path / "home", {"VISUAL_QA_API_KEY": SECRET})

    # 1) The API echoes the key back in an HTTP error body: the error must be redacted.
    fake.echo_key_status = 401
    report_path = tmp_path / "leak_http.json"
    result = run_cli(
        [frames[0], "--action", "idle", "--retries", "0", *provider_args(fake),
         "--report", report_path, "--json"],
        cwd=tmp_path, env=env,
    )
    assert result.returncode == 1
    assert not report_path.exists()
    assert "HTTP 401" in result.stderr
    assert fake.endpoint in result.stderr
    assert "Incorrect API key provided" in result.stderr
    assert "***REDACTED***" in result.stderr
    assert SECRET not in result.stderr
    assert SECRET not in result.stdout
    assert "Traceback" not in result.stderr
    assert len(fake.calls) == 1
    assert fake.calls[0]["headers"]["Authorization"] == f"Bearer {SECRET}"

    # 2) The model reply itself contains the key: raw text and report must be redacted.
    fake.queue_text(json.dumps({
        "overall": "pass",
        "summary": f"Reviewed with key {SECRET} (do not share).",
        "frames": [_judgment(0, verdict="pass", scores=_scores(0.9), issues=[])],
    }))
    report_path2 = tmp_path / "leak_reply.json"
    result = run_cli(
        [frames[0], "--action", "idle", *provider_args(fake), "--report", report_path2, "--json"],
        cwd=tmp_path, env=env,
    )
    assert result.returncode == 0, result.stderr
    report_text = report_path2.read_text(encoding="utf-8")
    assert SECRET not in report_text
    report = json.loads(report_text)
    assert "***REDACTED***" in report["requests"][0]["raw"]
    assert "***REDACTED***" in report["overall"]["model_summary"]
    assert SECRET not in result.stdout
    assert SECRET not in result.stderr
    assert json.loads(result.stdout) == report
    assert report["overall"]["verdict"] == "pass"

    # 3) Human summary path must redact as well.
    fake.queue_text(json.dumps({
        "overall": "pass",
        "summary": f"ok {SECRET}",
        "frames": [_judgment(0, verdict="pass", scores=_scores(0.9), issues=[])],
    }))
    report_path3 = tmp_path / "leak_human.json"
    result = run_cli(
        [frames[0], "--action", "idle", *provider_args(fake), "--report", report_path3],
        cwd=tmp_path, env=env,
    )
    assert result.returncode == 0, result.stderr
    assert SECRET not in result.stdout
    assert SECRET not in report_path3.read_text(encoding="utf-8")


def test_retry_on_429_and_5xx(tmp_path, fake):
    frames = write_frames(tmp_path / "frames", 1)
    env = clean_env(tmp_path / "home", {"VISUAL_QA_API_KEY": SECRET_VISUAL})
    report_path = tmp_path / "retry_report.json"
    fake.set_default(pass_frames([0]))

    fake.queue_raw(429, json.dumps({"error": {"message": "Rate limit reached"}}).encode(), {"Retry-After": "0"})
    fake.queue_raw(500, json.dumps({"error": {"message": "Internal error"}}).encode())
    result = run_cli(
        [frames[0], "--action", "idle", "--retries", "2", "--retry-backoff", "0",
         *provider_args(fake), "--report", report_path, "--json"],
        cwd=tmp_path, env=env,
    )
    assert result.returncode == 0, result.stderr
    report = read_report(report_path)
    assert len(fake.calls) == 3
    assert report["network_calls"] == 3
    assert report["requests"][0]["attempts"] == 3
    assert report["requests"][0]["http_status"] == 200
    warnings = "\n".join(report["warnings"])
    assert "HTTP 429; retry 1/2" in warnings
    assert "HTTP 500; retry 2/2" in warnings
    assert "after 0.00 s" in warnings
    assert report["overall"]["verdict"] == "pass"
    assert json.loads(result.stdout) == report

    # Retries exhausted -> hard error, exit 1, no report.
    report_path2 = tmp_path / "retry_exhausted.json"
    fake.queue_raw(503, b'{"error": {"message": "Service Unavailable"}}')
    fake.queue_raw(503, b'{"error": {"message": "Service Unavailable"}}')
    result = run_cli(
        [frames[0], "--action", "idle", "--retries", "1", "--retry-backoff", "0",
         *provider_args(fake), "--report", report_path2, "--json"],
        cwd=tmp_path, env=env,
    )
    assert result.returncode == 1
    assert "HTTP 503" in result.stderr
    assert "Traceback" not in result.stderr
    assert not report_path2.exists()

    # Non-retryable 400 is tried exactly once.
    fake.queue_raw(400, b'{"error": {"message": "bad request"}}')
    calls_before = len(fake.calls)
    result = run_cli(
        [frames[0], "--action", "idle", "--retries", "3", "--retry-backoff", "0",
         *provider_args(fake), "--report", report_path2, "--json"],
        cwd=tmp_path, env=env,
    )
    assert result.returncode == 1
    assert len(fake.calls) - calls_before == 1
    assert "HTTP 400" in result.stderr
    assert not report_path2.exists()


def test_timeout_is_retried_then_errors(tmp_path, fake):
    frames = write_frames(tmp_path / "frames", 1)
    env = clean_env(tmp_path / "home", {"VISUAL_QA_API_KEY": SECRET_VISUAL})
    report_path = tmp_path / "timeout_report.json"
    fake.set_default(pass_frames([0]))
    fake.delay = 1.5
    started = time.monotonic()
    result = run_cli(
        [frames[0], "--action", "idle", "--timeout", "0.35", "--retries", "1", "--retry-backoff", "0",
         *provider_args(fake), "--report", report_path, "--json"],
        cwd=tmp_path, env=env,
    )
    elapsed = time.monotonic() - started
    assert result.returncode == 1
    assert not report_path.exists()
    assert "vision request failed" in result.stderr
    assert "Traceback" not in result.stderr
    assert len(fake.calls) == 2
    assert elapsed < 20  # both attempts timed out at ~0.35 s, not at the server's 1.5 s


# =========================================================================== tests: redraw hook


def _redraw_setup(tmp_path: Path, mode: str) -> tuple[Path, Path, Path, str]:
    redraw_dir = tmp_path / "redraw"
    redraw_dir.mkdir(parents=True, exist_ok=True)
    script = write_redraw_script(redraw_dir)
    log = redraw_dir / "redraw.log"
    out_dir = redraw_dir / "out"
    return script, log, out_dir, redraw_template(script, log, out_dir, mode=mode)


def test_redraw_hook_requalifies_until_pass(tmp_path, fake):
    frames = write_frames(tmp_path / "frames", 4)
    script, log, out_dir, template = _redraw_setup(tmp_path, "copy")
    env = clean_env(tmp_path / "home", {
        "OPENAI_API_KEY": SECRET_OPENAI,
        "SILICONFLOW_API_KEY": SECRET_SILICON,
        "ZHIPUAI_API_KEY": SECRET_ZHIPU,
        "ZHIPU_API_KEY": SECRET_ZHIPU,
        "DASHSCOPE_API_KEY": SECRET_DASH,
        "OPENROUTER_API_KEY": SECRET_ROUTER,
        "VISUAL_QA_API_KEY": SECRET_VISUAL,
    })
    report_path = tmp_path / "redraw_report.json"
    fake.set_default(pass_frames([0, 1, 2, 3]))  # re-QA after the redraw passes
    fake.queue_json(fail_frame(2))               # first QA round: frame 2 fails

    result = run_cli(
        [*frames, "--action", "wave", "--fps", "8", "--expected-frames", "4",
         "--layout", "frames", "--max-frames", "8", *provider_args(fake, secret_var="VISUAL_QA_API_KEY"),
         "--report", report_path, "--redraw-cmd", template, "--max-redraws", "1", "--json"],
        cwd=tmp_path, env=env,
    )
    assert result.returncode == 0, result.stderr
    report = read_report(report_path)
    assert json.loads(result.stdout) == report

    # Two QA rounds -> two HTTP calls, both using the selected key only.
    assert len(fake.calls) == 2
    assert report["network_calls"] == 2
    assert [record["round"] for record in report["requests"]] == [0, 1]
    assert all(call["headers"]["Authorization"] == f"Bearer {SECRET_VISUAL}" for call in fake.calls)
    assert report["overall"]["verdict"] == "pass"
    assert report["overall"]["gate_pass"] is True
    assert report["overall"]["exit_code"] == 0
    assert report["timing"]["actual_frames"] == 4
    assert report["timing"]["expected_duration_s"] == 0.5
    assert report["timing"]["actual_duration_s"] == 0.5

    redraw = report["redraw"]
    assert redraw["enabled"] is True
    assert redraw["command"] == template
    assert redraw["max_rounds"] == 1
    assert redraw["attempts_used"] == 1
    assert redraw["fixed"] is True
    assert redraw["placeholders"] == ["sheet", "frame", "action", "report", "attempt"]
    assert len(redraw["rounds"]) == 1
    round_record = redraw["rounds"][0]
    assert round_record["round"] == 1
    assert round_record["verdict_before"] == "fail"
    assert round_record["requalified"] is True
    assert round_record["verdict_after"] == "pass"
    assert round_record["frames_after"] == 4
    assert round_record["changed_in_place"] is False
    assert len(round_record["targets"]) == 1
    target = round_record["targets"][0]
    assert target["frame"] == 2
    assert Path(target["sheet"]).resolve() == frames[2].resolve()
    assert target["attempt"] == 1
    assert target["returncode"] == 0
    assert target["status"] == "ok"
    assert target["changed_in_place"] is False
    assert target["error"] is None
    assert "sk-test" not in json.dumps(target)

    redrawn = out_dir / "redrawn_1_2.png"
    assert redrawn.is_file()
    assert [Path(path).resolve() for path in round_record["outputs"]] == [redrawn.resolve()]
    mapping = {entry["old_frame"]: entry for entry in round_record["frame_mapping"]}
    assert sorted(mapping) == [0, 1, 2, 3]
    assert mapping[2]["new_frame"] == 2
    assert Path(mapping[2]["output"]).resolve() == redrawn.resolve()
    for kept in (0, 1, 3):
        assert mapping[kept]["new_frame"] == kept
        assert mapping[kept]["output"] is None
        assert mapping[kept]["kept"] is True

    # The report describes the post-redraw frames: frame 2 now comes from the redrawn file.
    assert len(report["frames"]) == 4
    assert [frame["verdict"] for frame in report["frames"]] == ["pass", "pass", "pass", "pass"]
    assert Path(report["frames"][2]["source"]).resolve() == redrawn.resolve()
    assert [Path(frame["source"]).resolve() for frame in report["frames"]] == [
        frames[0].resolve(), frames[1].resolve(), redrawn.resolve(), frames[3].resolve()
    ]
    # Initial failing round is preserved in requests[0]["raw"].
    assert "six fingers" in report["requests"][0]["raw"].lower()

    # The child ran once, with the documented placeholders and no provider keys in its environment.
    records = read_redraw_log(log)
    assert len(records) == 1
    record = records[0]
    assert record["frame"] == 2
    assert record["action"] == "wave"
    assert record["attempt"] == 1
    assert Path(record["sheet"]).resolve() == frames[2].resolve()
    assert Path(record["report"]).resolve() == report_path.resolve()
    assert report_path.is_file()  # {report} existed when the child ran
    for key in ("has_openai_key", "has_siliconflow_key", "has_zhipu_key", "has_visual_key"):
        assert record[key] is False, key
    log_text = log.read_text(encoding="utf-8")
    for secret in (SECRET, SECRET_OPENAI, SECRET_SILICON, SECRET_ZHIPU, SECRET_DASH, SECRET_ROUTER):
        assert secret not in log_text

    # No key leaks anywhere in the deliverables.
    report_text = report_path.read_text(encoding="utf-8")
    for secret in (SECRET_VISUAL, SECRET_OPENAI, SECRET_SILICON, SECRET_ZHIPU, SECRET_DASH, SECRET_ROUTER):
        assert secret not in report_text, secret
        assert secret not in result.stdout, secret
        assert secret not in result.stderr, secret


def test_redraw_output_via_report_sidecar(tmp_path, fake):
    frames = write_frames(tmp_path / "frames", 2)
    script, log, out_dir, template = _redraw_setup(tmp_path, "report")
    env = clean_env(tmp_path / "home", {"VISUAL_QA_API_KEY": SECRET_VISUAL})
    report_path = tmp_path / "sidecar_report.json"
    fake.set_default(pass_frames([0, 1]))
    fake.queue_json(fail_frame(0))

    result = run_cli(
        [*frames, "--action", "guard", *provider_args(fake), "--report", report_path,
         "--redraw-cmd", template, "--max-redraws", "1", "--json"],
        cwd=tmp_path, env=env,
    )
    assert result.returncode == 0, result.stderr
    report = read_report(report_path)
    redraw = report["redraw"]
    assert redraw["fixed"] is True
    assert redraw["attempts_used"] == 1
    round_record = redraw["rounds"][0]
    assert round_record["requalified"] is True
    redrawn = out_dir / "redrawn_report_1_0.png"
    assert redrawn.is_file()
    assert len(round_record["outputs"]) == 1
    assert Path(round_record["outputs"][0]).resolve() == redrawn.resolve()
    assert Path(report["frames"][0]["source"]).resolve() == redrawn.resolve()
    assert len(report["frames"]) == 2
    assert report["overall"]["verdict"] == "pass"
    assert len(read_redraw_log(log)) == 1
    assert SECRET_VISUAL not in report_path.read_text(encoding="utf-8")


def test_redraw_hook_max_redraws_no_output_failed_command_and_unchanged_output(tmp_path, fake):
    frames = write_frames(tmp_path / "frames", 2)
    env = clean_env(tmp_path / "home", {"VISUAL_QA_API_KEY": SECRET_VISUAL})
    fake.set_default(fail_frame(0))

    # --- A) always failing; max-redraws 2 -> initial QA + 2 re-QA rounds, never fixed, exit 2.
    script, log, out_dir, template = _redraw_setup(tmp_path / "a", "copy")
    report_path = tmp_path / "a_report.json"
    fake.queue_json(fail_frame(0))
    result = run_cli(
        [*frames, "--action", "block", *provider_args(fake), "--report", report_path,
         "--redraw-cmd", template, "--max-redraws", "2", "--json"],
        cwd=tmp_path, env=env,
    )
    assert result.returncode == 2, result.stderr
    report = read_report(report_path)
    assert len(fake.calls) == 3
    assert report["network_calls"] == 3
    assert report["overall"]["verdict"] == "fail"
    assert report["overall"]["gate_pass"] is False
    assert report["overall"]["exit_code"] == 2
    redraw = report["redraw"]
    assert redraw["attempts_used"] == 2
    assert redraw["max_rounds"] == 2
    assert redraw["fixed"] is False
    assert [record["round"] for record in redraw["rounds"]] == [1, 2]
    assert all(record["requalified"] is True for record in redraw["rounds"])
    assert all(record["verdict_after"] == "fail" for record in redraw["rounds"])
    first_target = redraw["rounds"][0]["targets"][0]
    second_target = redraw["rounds"][1]["targets"][0]
    assert first_target["attempt"] == 1 and second_target["attempt"] == 2
    assert Path(first_target["sheet"]).resolve() == frames[0].resolve()
    redrawn1 = out_dir / "redrawn_1_0.png"
    redrawn2 = out_dir / "redrawn_2_0.png"
    assert Path(second_target["sheet"]).resolve() == redrawn1.resolve()
    assert Path(report["frames"][0]["source"]).resolve() == redrawn2.resolve()
    records = read_redraw_log(log)
    assert [record["attempt"] for record in records] == [1, 2]
    assert all(record["frame"] == 0 for record in records)

    # --- B) redraw command produces nothing -> exactly one QA call, not re-run, exit 2.
    fake.calls.clear()
    fake.queue_json(fail_frame(0))
    script_b, log_b, out_b, template_b = _redraw_setup(tmp_path / "b", "noop")
    report_path_b = tmp_path / "b_report.json"
    result = run_cli(
        [*frames, "--action", "block", *provider_args(fake), "--report", report_path_b,
         "--redraw-cmd", template_b, "--max-redraws", "1", "--json"],
        cwd=tmp_path, env=env,
    )
    assert result.returncode == 2, result.stderr
    report = read_report(report_path_b)
    assert len(fake.calls) == 1
    assert report["network_calls"] == 1
    redraw = report["redraw"]
    assert redraw["attempts_used"] == 1
    assert redraw["fixed"] is False
    round_record = redraw["rounds"][0]
    assert round_record["requalified"] is False
    assert round_record["note"] == "redraw command produced no output images and changed no source image; QA was not re-run"
    assert round_record["outputs"] == []
    assert round_record["targets"][0]["status"] == "no_output"
    assert round_record["targets"][0]["returncode"] == 0
    assert round_record["targets"][0]["error"] is None
    assert "verdict_after" not in round_record
    assert Path(report["frames"][0]["source"]).resolve() == frames[0].resolve()

    # --- C) redraw command fails with a non-zero exit code -> recorded, not re-run, exit 2.
    fake.calls.clear()
    fake.queue_json(fail_frame(0))
    script_c, log_c, out_c, template_c = _redraw_setup(tmp_path / "c", "fail")
    report_path_c = tmp_path / "c_report.json"
    result = run_cli(
        [*frames, "--action", "block", *provider_args(fake), "--report", report_path_c,
         "--redraw-cmd", template_c, "--max-redraws", "1", "--json"],
        cwd=tmp_path, env=env,
    )
    assert result.returncode == 2, result.stderr
    report = read_report(report_path_c)
    assert len(fake.calls) == 1
    round_record = report["redraw"]["rounds"][0]
    assert round_record["requalified"] is False
    target = round_record["targets"][0]
    assert target["status"] == "failed"
    assert target["returncode"] == 3
    assert target["error"] == "redraw command exited with code 3"
    assert "redraw helper exploded" in target["stderr"]
    assert report["redraw"]["fixed"] is False
    assert len(read_redraw_log(log_c)) == 1

    # --- D) redraw "outputs" point back at the unchanged source -> not re-run, exit 2.
    fake.calls.clear()
    fake.queue_json(fail_frame(0))
    script_d, log_d, out_d, template_d = _redraw_setup(tmp_path / "d", "echo_sheet")
    report_path_d = tmp_path / "d_report.json"
    result = run_cli(
        [*frames, "--action", "block", *provider_args(fake), "--report", report_path_d,
         "--redraw-cmd", template_d, "--max-redraws", "1", "--json"],
        cwd=tmp_path, env=env,
    )
    assert result.returncode == 2, result.stderr
    report = read_report(report_path_d)
    assert len(fake.calls) == 1
    round_record = report["redraw"]["rounds"][0]
    assert round_record["requalified"] is False
    assert round_record["note"] == "redraw outputs are the unchanged source images; QA was not re-run"
    assert round_record["targets"][0]["changed_in_place"] is False

    # --- E) max-redraws 0 disables the hook even when a command is configured.
    fake.calls.clear()
    fake.queue_json(fail_frame(0))
    report_path_e = tmp_path / "e_report.json"
    result = run_cli(
        [*frames, "--action", "block", *provider_args(fake), "--report", report_path_e,
         "--redraw-cmd", template, "--max-redraws", "0", "--json"],
        cwd=tmp_path, env=env,
    )
    assert result.returncode == 2, result.stderr
    report = read_report(report_path_e)
    assert len(fake.calls) == 1
    redraw = report["redraw"]
    assert redraw["enabled"] is False
    assert redraw["max_rounds"] == 0
    assert redraw["attempts_used"] == 0
    assert redraw["rounds"] == []
    assert redraw["fixed"] is False
    assert report["settings"]["redraw"] == {"enabled": False, "max_rounds": 0, "timeout": 600}

    # --- F) sheet-level failure with a single-output redraw of a sliced sheet re-slices in place.
    sheet = make_grid_sheet(tmp_path / "sheet_2x2.png", rows=2, cols=2)
    fake.calls.clear()
    fake.set_default(pass_frames([0, 1, 2, 3]))
    fake.queue_json({
        "overall": "fail",
        "frames": [_judgment(index, verdict="pass", scores=_scores(0.9), issues=[]) for index in range(4)],
        "issues": [{"code": "frame_count", "severity": "high", "detail": "too many frames"}],
    })
    # ^ model disagrees with itself: overall fail while no frame is judged failing -> sheet-level target.
    script_f, log_f, out_f, template_f = _redraw_setup(tmp_path / "f", "copy")
    report_path_f = tmp_path / "f_report.json"
    result = run_cli(
        [sheet, "--rows", "2", "--cols", "2", "--action", "spin", *provider_args(fake),
         "--report", report_path_f, "--redraw-cmd", template_f, "--max-redraws", "1", "--json"],
        cwd=tmp_path, env=env,
    )
    assert result.returncode == 0, result.stderr  # round 0 failed on model_overall; the redrawn sheet passes round 1
    report = read_report(report_path_f)
    assert len(fake.calls) == 2
    assert report["overall"]["verdict"] == "pass"
    assert report["redraw"]["fixed"] is True
    assert report["redraw"]["attempts_used"] == 1
    round_record = report["redraw"]["rounds"][0]
    assert round_record["verdict_before"] == "fail"
    assert round_record["requalified"] is True
    assert round_record["verdict_after"] == "pass"
    target = round_record["targets"][0]
    assert target["frame"] == -1
    assert Path(target["sheet"]).resolve() == sheet.resolve()
    redrawn = out_f / "redrawn_1_1.png"  # helper names outputs redrawn_{attempt}_{abs(frame)}.png, so frame -1 -> 1
    assert redrawn.is_file()
    # One sheet-level output for a 2x2 sliced sheet is re-sliced in place: 4 new frames, cells [r, c].
    mapping = round_record["frame_mapping"]
    assert [entry["new_frame"] for entry in mapping] == [0, 1, 2, 3]
    assert [entry["cell"] for entry in mapping] == [[0, 0], [0, 1], [1, 0], [1, 1]]
    assert all(entry["old_frame"] == 0 for entry in mapping)  # all cells came from the same (first) original frame slot
    assert all(Path(entry["output"]).resolve() == redrawn.resolve() for entry in mapping)
    assert all("kept" not in entry for entry in mapping)
    assert len(report["frames"]) == 4
    assert [frame["cell"] for frame in report["frames"]] == [[0, 0], [0, 1], [1, 0], [1, 1]]
    assert [frame["cell_index"] for frame in report["frames"]] == [0, 1, 2, 3]
    assert all(Path(frame["source"]).resolve() == redrawn.resolve() for frame in report["frames"])
    assert all(frame["verdict"] == "pass" for frame in report["frames"])


# =========================================================================== tests: providers and config


def test_provider_presets_and_resolution(tmp_path):
    frames = write_frames(tmp_path / "frames", 1)
    home = tmp_path / "home"
    env = clean_env(home, {"OPENROUTER_API_KEY": SECRET_ROUTER})

    def dry(extra_env: dict[str, str] | None = None, extra_args: list[str] | None = None):
        merged = clean_env(home, {"OPENROUTER_API_KEY": SECRET_ROUTER})
        if extra_env:
            merged.update(extra_env)
        result = run_cli([frames[0], "--action", "idle", "--dry-run", "--json", *(extra_args or [])],
                         cwd=tmp_path, env=merged)
        assert result.returncode == 0, result.stderr
        return json.loads(result.stdout), result

    # Auto-detection picks the first configured provider in the fixed order.
    plan, result = dry()
    assert plan["provider"] == {
        "name": "openrouter", "model": "qwen/qwen2.5-vl-72b-instruct",
        "base_url": "https://openrouter.ai/api/v1",
        "endpoint": "https://openrouter.ai/api/v1/chat/completions",
        "key_source": "environment:OPENROUTER_API_KEY",
    }
    assert plan["warnings"] == []
    assert SECRET_ROUTER not in result.stdout

    # With no keys at all the default is openai/gpt-4o-mini and dry-run only warns.
    plan, _ = dry(extra_env={"OPENROUTER_API_KEY": ""})
    assert plan["provider"]["name"] == "openai"
    assert plan["provider"]["model"] == "gpt-4o-mini"
    assert plan["provider"]["endpoint"] == "https://api.openai.com/v1/chat/completions"
    assert plan["provider"]["key_source"] is None
    assert any("dry-run: no API key configured for provider 'openai'" in warning for warning in plan["warnings"])

    # Explicit presets + key env names.
    plan, result = dry({"SILICONFLOW_API_KEY": SECRET_SILICON}, ["--provider", "siliconflow"])
    assert plan["provider"]["base_url"] == "https://api.siliconflow.cn/v1"
    assert plan["provider"]["endpoint"] == "https://api.siliconflow.cn/v1/chat/completions"
    assert plan["provider"]["model"] == "Qwen/Qwen2.5-VL-72B-Instruct"
    assert plan["provider"]["key_source"] == "environment:SILICONFLOW_API_KEY"
    assert SECRET_SILICON not in result.stdout

    plan, _ = dry({"ZHIPU_API_KEY": SECRET_ZHIPU}, ["--provider", "zhipu"])
    assert plan["provider"]["base_url"] == "https://open.bigmodel.cn/api/paas/v4"
    assert plan["provider"]["endpoint"] == "https://open.bigmodel.cn/api/paas/v4/chat/completions"
    assert plan["provider"]["model"] == "glm-4.6v"
    assert plan["provider"]["key_source"] == "environment:ZHIPU_API_KEY"

    plan, _ = dry({"ZHIPUAI_API_KEY": SECRET_ZHIPU}, ["--provider", "zhipu"])
    assert plan["provider"]["key_source"] == "environment:ZHIPUAI_API_KEY"

    plan, _ = dry({"DASHSCOPE_API_KEY": SECRET_DASH}, ["--provider", "dashscope"])
    assert plan["provider"]["base_url"] == "https://dashscope.aliyuncs.com/compatible-mode/v1"
    assert plan["provider"]["endpoint"] == "https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions"
    assert plan["provider"]["model"] == "qwen-vl-max"
    assert plan["provider"]["key_source"] == "environment:DASHSCOPE_API_KEY"

    plan, _ = dry({"OPENAI_API_KEY": SECRET_OPENAI}, ["--provider", "openai"])
    assert plan["provider"]["base_url"] == "https://api.openai.com/v1"
    assert plan["provider"]["model"] == "gpt-4o-mini"
    assert plan["provider"]["key_source"] == "environment:OPENAI_API_KEY"

    # CLI flags beat environment variables, which beat presets.
    plan, _ = dry({"OPENAI_API_KEY": SECRET_OPENAI, "VISUAL_QA_MODEL": "env-model"},
                  ["--provider", "openai", "--model", "cli-model", "--base-url", "https://example.test/v1/"])
    assert plan["provider"]["model"] == "cli-model"
    assert plan["provider"]["base_url"] == "https://example.test/v1/"  # kept verbatim; the endpoint is normalised
    assert plan["provider"]["endpoint"] == "https://example.test/v1/chat/completions"

    plan, _ = dry({"OPENAI_API_KEY": SECRET_OPENAI, "VISUAL_QA_MODEL": "env-model"}, ["--provider", "openai"])
    assert plan["provider"]["model"] == "env-model"

    # A base URL that already ends in /chat/completions is not doubled.
    plan, _ = dry({"OPENAI_API_KEY": SECRET_OPENAI},
                  ["--provider", "openai", "--base-url", "https://example.test/v1/chat/completions"])
    assert plan["provider"]["endpoint"] == "https://example.test/v1/chat/completions"

    # VISUAL_QA_PROVIDER selects the provider when --provider is not given.
    plan, _ = dry({"ZHIPU_API_KEY": SECRET_ZHIPU, "VISUAL_QA_PROVIDER": "zhipu"})
    assert plan["provider"]["name"] == "zhipu"


def test_config_file_fallback_and_cli_overrides(tmp_path, fake):
    frames = write_frames(tmp_path / "frames", 1)
    home = tmp_path / "home"
    config_file = config_file_for(home)
    config_file.parent.mkdir(parents=True, exist_ok=True)
    config = {
        "ZHIPU_API_KEY": SECRET_CONFIG,
        "vision": {
            "provider": "zhipu",
            "base_url": "http://127.0.0.1:9/v1",
            "models": {"zhipu": "glm-4.6v-test"},
            "threshold": 0.8,
            "max_frames": 4,
            "layout": "contact",
            "timeout": 12,
        },
    }
    config_file.write_text(json.dumps(config, indent=2), encoding="utf-8")
    env = clean_env(home)

    result = run_cli([frames[0], "--action", "idle", "--dry-run", "--json"], cwd=tmp_path, env=env)
    assert result.returncode == 0, result.stderr
    plan = json.loads(result.stdout)
    assert plan["config_file"] == str(config_file)
    assert plan["provider"] == {
        "name": "zhipu", "model": "glm-4.6v-test", "base_url": "http://127.0.0.1:9/v1",
        "endpoint": "http://127.0.0.1:9/v1/chat/completions", "key_source": "config:ZHIPU_API_KEY",
    }
    assert plan["settings"]["threshold"] == 0.8
    assert plan["settings"]["max_frames"] == 4
    assert plan["settings"]["layout"] == "contact"
    assert plan["settings"]["timeout"] == 12
    assert plan["warnings"] == []  # a config key satisfies the dry-run warning check
    assert SECRET_CONFIG not in result.stdout
    plan_file_text = (tmp_path / "visual_qa_plan.json").read_text(encoding="utf-8")
    assert SECRET_CONFIG not in plan_file_text

    # CLI flags override the config file; env keys take precedence over config keys.
    result = run_cli(
        [frames[0], "--action", "idle", "--dry-run", "--json", "--provider", "openai",
         "--model", "gpt-override", "--threshold", "0.6", "--max-frames", "1"],
        cwd=tmp_path, env=clean_env(home, {"OPENAI_API_KEY": SECRET_OPENAI}),
    )
    assert result.returncode == 0, result.stderr
    plan = json.loads(result.stdout)
    assert plan["provider"]["name"] == "openai"
    assert plan["provider"]["model"] == "gpt-override"
    assert plan["provider"]["key_source"] == "environment:OPENAI_API_KEY"
    assert plan["provider"]["base_url"] == "http://127.0.0.1:9/v1"  # vision.base_url applies to any provider
    assert plan["settings"]["threshold"] == 0.6
    assert plan["settings"]["max_frames"] == 1
    assert plan["settings"]["timeout"] == 12
    assert SECRET_OPENAI not in result.stdout
    assert SECRET_CONFIG not in result.stdout

    # An explicit --config file replaces the default location.
    other = tmp_path / "other_config.json"
    other.write_text(json.dumps({"vision": {"provider": "siliconflow", "models": {"siliconflow": "Qwen/test"}}}),
                     encoding="utf-8")
    result = run_cli(
        [frames[0], "--action", "idle", "--dry-run", "--json", "--config", str(other)],
        cwd=tmp_path, env=clean_env(home, {"SILICONFLOW_API_KEY": SECRET_SILICON}),
    )
    assert result.returncode == 0, result.stderr
    plan = json.loads(result.stdout)
    assert plan["config_file"] == str(other)
    assert plan["provider"]["name"] == "siliconflow"
    assert plan["provider"]["model"] == "Qwen/test"
    assert plan["provider"]["base_url"] == "https://api.siliconflow.cn/v1"
    assert plan["provider"]["key_source"] == "environment:SILICONFLOW_API_KEY"
    assert plan["settings"]["threshold"] == 0.7

    # Real QA against the fake server using only the config file (provider zhipu, model, key from config).
    config["vision"]["base_url"] = fake.base_url
    config["vision"]["models"]["zhipu"] = "glm-fake"
    config_file.write_text(json.dumps(config, indent=2), encoding="utf-8")
    report_path = tmp_path / "config_report.json"
    fake.set_default(pass_frames([0]))
    result = run_cli(
        [frames[0], "--action", "idle", "--threshold", "0.7", "--report", report_path, "--json"],
        cwd=tmp_path, env=clean_env(home),
    )
    assert result.returncode == 0, result.stderr
    report = read_report(report_path)
    assert len(fake.calls) == 1
    assert fake.calls[0]["headers"]["Authorization"] == f"Bearer {SECRET_CONFIG}"
    assert fake.calls[0]["json"]["model"] == "glm-fake"
    assert report["provider"]["key_source"] == "config:ZHIPU_API_KEY"
    assert report["config_file"] == str(config_file)
    assert report["overall"]["verdict"] == "pass"
    assert SECRET_CONFIG not in report_path.read_text(encoding="utf-8")
    assert SECRET_CONFIG not in result.stdout
    assert SECRET_CONFIG not in result.stderr


def test_config_errors_are_reported_without_content(tmp_path):
    frames = write_frames(tmp_path / "frames", 1)
    home = tmp_path / "home"
    env = clean_env(home)

    # Explicit --config that does not exist.
    result = run_cli(
        [frames[0], "--action", "idle", "--dry-run", "--config", str(tmp_path / "missing.json")],
        cwd=tmp_path, env=env,
    )
    assert result.returncode == 1
    assert "config file not found" in result.stderr
    assert "Traceback" not in result.stderr

    config_file = config_file_for(home)
    config_file.parent.mkdir(parents=True, exist_ok=True)

    # Malformed JSON: the content is never echoed.
    config_file.write_text('{ "vision": { "provider": "openai" ', encoding="utf-8")
    result = run_cli([frames[0], "--action", "idle", "--dry-run"], cwd=tmp_path, env=env)
    assert result.returncode == 1
    assert "not valid UTF-8 JSON" in result.stderr
    assert str(config_file) in result.stderr
    assert '"provider"' not in result.stderr
    assert "Traceback" not in result.stderr

    # Valid JSON but not an object.
    config_file.write_text("[1, 2, 3]", encoding="utf-8")
    result = run_cli([frames[0], "--action", "idle", "--dry-run"], cwd=tmp_path, env=env)
    assert result.returncode == 1
    assert "must hold one JSON object" in result.stderr
    assert "Traceback" not in result.stderr

    # Oversized config (> 64 KiB).
    config_file.write_text('{"pad": "' + "x" * 70000 + '"}', encoding="utf-8")
    result = run_cli([frames[0], "--action", "idle", "--dry-run"], cwd=tmp_path, env=env)
    assert result.returncode == 1
    assert "larger than 64 KiB" in result.stderr
    assert "Traceback" not in result.stderr

    # Non-object "vision" member.
    config_file.write_text('{"vision": "openai"}', encoding="utf-8")
    result = run_cli([frames[0], "--action", "idle", "--dry-run"], cwd=tmp_path, env=env)
    assert result.returncode == 1
    assert "config field 'vision' must be an object" in result.stderr
    assert "Traceback" not in result.stderr


def test_cli_validation_errors(tmp_path, fake):
    frames = write_frames(tmp_path / "frames", 1)
    env = clean_env(tmp_path / "home", {"VISUAL_QA_API_KEY": SECRET_VISUAL})
    base = [frames[0], "--action", "idle", *provider_args(fake)]

    def expect_error(args: list[Any], needle: str) -> None:
        result = run_cli(args, cwd=tmp_path, env=env)
        assert result.returncode == 1, (args, result.returncode, result.stdout, result.stderr)
        assert needle in result.stderr, (args, result.stderr)
        assert "Traceback" not in result.stderr
        assert result.stdout.strip() == ""

    expect_error([str(tmp_path / "missing.png"), "--action", "idle", *provider_args(fake)], "input not found")
    empty = tmp_path / "empty_dir"
    empty.mkdir()
    expect_error([str(empty), "--action", "idle", *provider_args(fake)], "no images found in directory")
    expect_error([str(tmp_path / "nope_*.png"), "--action", "idle", *provider_args(fake)], "no images matched input pattern")

    small = frames[0]
    expect_error([small, "--action", "idle", "--rows", "200", "--cols", "1", "--dry-run", *provider_args(fake)],
                 "cannot slice into 200 rows x 1 columns")
    expect_error([*base, "--expected-frames", "0", "--dry-run", "--json"], "--expected-frames must be >= 1")
    expect_error([*base, "--fps", "0", "--dry-run", "--json"], "--fps must be a positive number")
    expect_error([*base, "--fps", "-4", "--dry-run", "--json"], "--fps must be a positive number")
    expect_error([*base, "--threshold", "1.5", "--dry-run", "--json"], "--threshold must be <= 1")
    expect_error([*base, "--rows", "0", "--cols", "2", "--dry-run", "--json"], "--rows and --cols must be positive")
    expect_error([*base, "--redraw-cmd", "   ", "--dry-run", "--json"], "--redraw-cmd must not be empty")
    expect_error([*base, "--layout", "bogus", "--dry-run", "--json"], "invalid choice")
    expect_error([*base, "--fail-on", "never", "--dry-run", "--json"], "invalid choice")
    expect_error([*base, "--max-image-side", "64", "--dry-run", "--json"], "--max-image-side")
    expect_error([*base, "--cell-size", "16", "--dry-run", "--json"], "--cell-size")
    expect_error([*base, "--retries", "-1", "--dry-run", "--json"], "--retries")
    expect_error([*base, "--max-redraws", "99", "--dry-run", "--json"], "--max-redraws")
    expect_error([small, "--action", "idle", "--provider", "custom", "--model", "m", "--dry-run", "--json"],
                 "--base-url is required")
    expect_error([frame for frame in [small, "--action", "idle", "--provider", "custom", "--model", "m",
                                      "--base-url", "ftp://example.test/v1", "--dry-run", "--json"]],
                 "base URL must start with http:// or https://")

    # Invalid provider names from the environment or config file.
    result = run_cli([small, "--action", "idle", "--dry-run", "--json"], cwd=tmp_path,
                     env=clean_env(tmp_path / "home", {"VISUAL_QA_PROVIDER": "bogus", "VISUAL_QA_API_KEY": SECRET_VISUAL}))
    assert result.returncode == 1
    assert "VISUAL_QA_PROVIDER must be one of" in result.stderr
    assert "Traceback" not in result.stderr

    home = tmp_path / "badcfg_home"
    config_file = config_file_for(home)
    config_file.parent.mkdir(parents=True, exist_ok=True)
    config_file.write_text(json.dumps({"vision": {"provider": "bogus"}}), encoding="utf-8")
    result = run_cli([small, "--action", "idle", "--dry-run", "--json"], cwd=tmp_path, env=clean_env(home))
    assert result.returncode == 1
    assert "vision.provider must be one of" in result.stderr
    assert "Traceback" not in result.stderr

    # None of the validation failures may have reached the fake server.
    assert fake.calls == []


def test_human_summary_and_default_report_path(tmp_path, fake):
    frames = write_frames(tmp_path / "frames", 1)
    env = clean_env(tmp_path / "home", {"VISUAL_QA_API_KEY": SECRET_VISUAL})
    fake.set_default(pass_frames([0]))
    result = run_cli(
        [frames[0], "--action", "idle", *provider_args(fake)],
        cwd=tmp_path, env=env,
    )
    assert result.returncode == 0, result.stderr
    default_report = tmp_path / "visual_qa_report.json"
    assert default_report.is_file()
    report = read_report(default_report)
    assert report["overall"]["verdict"] == "pass"
    out = result.stdout
    assert "visual_qa: PASS action='idle' frames=1 provider=custom model=fake-vl" in out
    assert "gate: PASS (fail_on=fail, threshold=0.7); frames pass=1 fail=0 uncertain=0" in out
    assert "frame 0: PASS [anatomy=0.92 hands=0.92 face=0.92 coherence=0.92] no issues" in out
    assert "checks: anatomy=pass hands=pass face=pass coherence=pass frame_count=skipped" in out
    assert "report: visual_qa_report.json" in out
    assert "exit: 0 (pass)" in out
    assert SECRET_VISUAL not in out
    # Human summary is not JSON.
    with pytest.raises(json.JSONDecodeError):
        json.loads(out)

    # Failing run: exit 2 and a human-readable fail summary.
    fake.queue_json(fail_frame(0))
    report_path = tmp_path / "fail_report.json"
    result = run_cli(
        [frames[0], "--action", "hit", "--fail-on", "uncertain", *provider_args(fake), "--report", report_path],
        cwd=tmp_path, env=env,
    )
    assert result.returncode == 2, result.stderr
    assert "visual_qa: FAIL" in result.stdout
    assert "frame 0: FAIL" in result.stdout
    assert "exit: 2 (qa fail)" in result.stdout
    assert "fix: Redraw the right hand with five fingers." in result.stdout
    assert "report: " + str(report_path) in result.stdout

    # Dry-run human summary.
    result = run_cli(
        [frames[0], "--action", "idle", "--dry-run", *provider_args(fake)],
        cwd=tmp_path, env=env,
    )
    assert result.returncode == 0, result.stderr
    assert "visual_qa: DRY-RUN" in result.stdout
    assert "no network calls made" in result.stdout
    assert "plan: visual_qa_plan.json" in result.stdout


def test_unicode_action_and_paths(tmp_path, fake):
    directory = tmp_path / "角色 帧"
    directory.mkdir()
    frame = directory / "第1帧.png"
    make_frame_image().save(frame)
    env = clean_env(tmp_path / "home", {"VISUAL_QA_API_KEY": SECRET_VISUAL})
    report_path = tmp_path / "unicode_report.json"
    fake.set_default(pass_frames([0]))
    result = run_cli(
        [frame, "--action", "挥手", *provider_args(fake), "--report", report_path, "--json"],
        cwd=tmp_path, env=env,
    )
    assert result.returncode == 0, result.stderr
    report = read_report(report_path)
    assert report["action"] == "挥手"
    assert report["inputs"] == [str(frame)]
    assert report["frames"][0]["source"] == str(frame)
    assert report["frames"][0]["verdict"] == "pass"
    prompt = fake.calls[0]["json"]["messages"][1]["content"][0]["text"]
    assert 'for the action: "挥手"' in prompt
    assert "第1帧.png" in prompt
    assert report_path.read_text(encoding="utf-8").find("挥手") >= 0
    assert SECRET_VISUAL not in result.stdout and SECRET_VISUAL not in result.stderr


# =========================================================================== tests: units and docs


def test_contact_sheet_renderer_and_grid_unit():
    assert vqa.contact_grid(0) == (0, 0)
    assert vqa.contact_grid(1) == (1, 1)
    assert vqa.contact_grid(2) == (1, 2)
    assert vqa.contact_grid(3) == (2, 2)
    assert vqa.contact_grid(4) == (2, 2)
    assert vqa.contact_grid(6) == (2, 3)
    assert vqa.contact_grid(8) == (3, 3)
    assert vqa.contact_grid(10) == (3, 4)
    assert vqa.contact_grid(16) == (4, 4)

    frames = [make_frame_image() for _ in range(3)]
    entries = [(index, image) for index, image in enumerate(frames)]
    # max_side=420, cell_size=190 -> margin=4, gap=4, 2x2 grid, cell 190x190, label band 18 -> 392x392.
    sheet = vqa.render_contact_sheet(entries, max_side=420, cell_size=190)
    assert sheet.mode == "RGB"
    assert sheet.size == (392, 392)
    pixels = sheet.load()
    margin, label_h, cell = 4, 18, 190
    # Cell (0,0): dark label band at the top-left, then checkerboard.
    assert pixels[margin + 2, margin + 2] == vqa.LABEL_BG
    assert pixels[margin + 4, margin + label_h + 4] == vqa.CHECKER_A
    assert pixels[margin + 20, margin + label_h + 4] == vqa.CHECKER_B
    # Sprite body is present (opaque red tile) inside the cell below the label band.
    cell_box = sheet.crop((margin, margin + label_h, margin + cell, margin + cell))
    raw_pixels = cell_box.get_flattened_data() if hasattr(cell_box, "get_flattened_data") else cell_box.getdata()
    red_pixels = sum(1 for r, g, b in raw_pixels if r > 170 and g < 110 and b < 110)
    assert red_pixels > 1000
    # Second cell starts one cell + gap further right; its label band is also dark.
    second_x = margin + cell + 4
    assert pixels[second_x + 2, margin + 2] == vqa.LABEL_BG
    assert pixels[second_x + 4, margin + label_h + 4] == vqa.CHECKER_A
    # The empty fourth grid slot stays the sheet background.
    assert pixels[second_x + 2, margin + cell + 4 + 2] == vqa.SHEET_BG

    # Every image stays within the requested bound for a range of sizes.
    for max_side, cell_size in ((256, 128), (512, 256), (900, 420), (1536, 512)):
        for count in (1, 2, 5, 8, 9):
            rendered = vqa.render_contact_sheet([(index, frames[index % 3]) for index in range(count)],
                                                max_side=max_side, cell_size=cell_size)
            assert rendered.width <= max_side and rendered.height <= max_side, (max_side, cell_size, count, rendered.size)
            assert rendered.width > 0 and rendered.height > 0

    # Too small to fit the grid -> a clear QaError, not a crash.
    with pytest.raises(vqa.QaError) as excinfo:
        # 9 entries -> 3x3 grid; at max_side=128 every cell would be < 48 px.
        vqa.render_contact_sheet([(index, frames[index % 3]) for index in range(9)], max_side=128, cell_size=64)
    assert "too small" in str(excinfo.value)
    with pytest.raises(vqa.QaError):
        vqa.render_contact_sheet([], max_side=512)


def test_single_frame_fitting_and_checkerboard_unit():
    from PIL import Image as _Image

    rgba = _Image.new("RGBA", (300, 100), (0, 0, 0, 0))
    rgba.paste((214, 72, 60, 255), (100, 20, 200, 80))
    fitted = vqa._fit_single(rgba, 100)
    assert fitted.mode == "RGB"
    assert fitted.size == (100, 33)  # 300x100 scaled to fit 100 px, rounded
    pixels = fitted.load()
    assert pixels[0, 0] == vqa.CHECKER_A       # transparent corner shows the checkerboard
    assert pixels[1, 1] == vqa.CHECKER_A
    assert pixels[50, 16] == (214, 72, 60)     # opaque body keeps its colour
    assert vqa._fit_single(rgba, 1000).size == (300, 100)  # never upscales


def test_secret_hygiene_helpers(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test-openai-123456")
    monkeypatch.setenv("MY_CUSTOM_TOKEN", "tok-abcdef-999")
    monkeypatch.setenv("SAFE_SETTING", "visible")
    config = {"ZHIPU_API_KEY": "sk-config-zhipu-7777", "vision": {"provider": "zhipu"}}
    names = vqa.secret_env_names(config, extra_names=["VISUAL_QA_API_KEY"])
    assert {"OPENAI_API_KEY", "MY_CUSTOM_TOKEN", "ZHIPU_API_KEY", "VISUAL_QA_API_KEY"} <= names
    assert "SAFE_SETTING" not in names
    redactor = vqa.Redactor(vqa.collect_secrets(config, extra_names=["VISUAL_QA_API_KEY"]))
    text = redactor.text("a=sk-test-openai-123456 b=tok-abcdef-999 c=sk-config-zhipu-7777 d=visible")
    for secret in ("sk-test-openai-123456", "tok-abcdef-999", "sk-config-zhipu-7777"):
        assert secret not in text
    assert text.count("***REDACTED***") == 3
    assert "visible" in text
    data = redactor.data({"note": "prefix tok-abcdef-999 suffix", "nested": ["sk-test-openai-123456"]})
    assert data == {"note": "prefix ***REDACTED*** suffix", "nested": ["***REDACTED***"]}
    assert "tok-abcdef-999" not in redactor.json_text({"note": "tok-abcdef-999"})
    # The child environment keeps non-secret variables but strips every secret-looking one.
    child = vqa.child_environment(config, extra_names=["VISUAL_QA_API_KEY"])
    assert "OPENAI_API_KEY" not in child
    assert "MY_CUSTOM_TOKEN" not in child
    assert "ZHIPU_API_KEY" not in child
    assert "VISUAL_QA_API_KEY" not in child
    assert "SAFE_SETTING" in child
    assert "sk-test-openai-123456" not in json.dumps(child)


def test_config_path_platform_conventions(monkeypatch, tmp_path):
    home = tmp_path / "fakehome"
    monkeypatch.setattr(vqa.Path, "home", classmethod(lambda cls: home))
    monkeypatch.delenv("APPDATA", raising=False)
    monkeypatch.delenv("XDG_CONFIG_HOME", raising=False)
    if os.name == "nt":
        monkeypatch.setenv("APPDATA", str(tmp_path / "roaming"))
        assert vqa.config_path() == tmp_path / "roaming" / "agent-sprite-forge" / "config.json"
        monkeypatch.delenv("APPDATA")
        assert vqa.config_path() == home / "AppData" / "Roaming" / "agent-sprite-forge" / "config.json"
    else:
        monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "xdg"))
        assert vqa.config_path() == tmp_path / "xdg" / "agent-sprite-forge" / "config.json"
        monkeypatch.setenv("XDG_CONFIG_HOME", "relative/path")
        assert vqa.config_path() == home / ".config" / "agent-sprite-forge" / "config.json"
        monkeypatch.delenv("XDG_CONFIG_HOME")
        assert vqa.config_path() == home / ".config" / "agent-sprite-forge" / "config.json"


def test_parser_defaults_and_helpers_unit():
    parser = vqa.build_parser()
    args = parser.parse_args(["sheet.png"])
    assert args.provider == "auto"
    assert args.action == "sprite animation"
    assert args.layout is None  # resolved in resolve_settings
    assert args.fail_on is None  # resolved from config/default in resolve_settings
    assert args.rows == 1 and args.cols == 1
    assert args.report is None
    assert args.dry_run is False and args.json is False

    # _check_optional_cli accepts valid combinations and rejects impossible ones.
    args = parser.parse_args(["sheet.png", "--rows", "2", "--cols", "3", "--fps", "12", "--expected-frames", "6",
                              "--redraw-cmd", "echo {sheet}"])
    vqa._check_optional_cli(args)
    with pytest.raises(vqa.QaError):
        vqa._check_optional_cli(parser.parse_args(["sheet.png", "--rows", "0"]))
    with pytest.raises(vqa.QaError):
        vqa._check_optional_cli(parser.parse_args(["sheet.png", "--fps", "nan"]))
    with pytest.raises(vqa.QaError):
        vqa._check_optional_cli(parser.parse_args(["sheet.png", "--fps", "inf"]))
    with pytest.raises(vqa.QaError):
        vqa._check_optional_cli(parser.parse_args(["sheet.png", "--expected-frames", "-1"]))
    with pytest.raises(vqa.QaError):
        vqa._check_optional_cli(parser.parse_args(["sheet.png", "--redraw-cmd", " \t "]))

    # Layout resolution.
    assert vqa.resolve_layout("auto", 1) == "single"
    assert vqa.resolve_layout("auto", 2) == "contact"
    assert vqa.resolve_layout("frames", 5) == "frames"
    assert vqa.resolve_layout("contact", 1) == "contact"

    # Score/verdict/issue normalisation.
    assert vqa.normalize_score("95%") == 0.95
    assert vqa.normalize_score(85) == 0.85
    assert vqa.normalize_score(9) == 0.9
    assert vqa.normalize_score(0.88) == 0.88
    assert vqa.normalize_score(True) is None
    assert vqa.normalize_score("great") is None
    assert vqa.normalize_score(None) is None
    assert vqa.normalize_score(50) == 0.5
    assert vqa.normalize_verdict("Passed") == "pass"
    assert vqa.normalize_verdict("rejected") == "fail"
    assert vqa.normalize_verdict("unsure") == "uncertain"
    assert vqa.normalize_verdict("banana") is None
    assert vqa.normalize_code("extra-finger!") == "extra_finger"
    assert vqa.normalize_issue("odd left hand") == {"code": "other", "severity": "medium", "detail": "odd left hand"}
    assert vqa.normalize_issue({"type": "Jitter", "level": "minor", "message": "drifts"}) == {
        "code": "jitter", "severity": "low", "detail": "drifts"}
    assert vqa.issue_dimension("extra_finger") == "hands"
    assert vqa.issue_dimension("eye_misaligned") == "face"
    assert vqa.issue_dimension("third_arm") == "anatomy"
    assert vqa.issue_dimension("frame_drift") == "coherence"
    assert vqa.issue_dimension("weird") == "other"


def test_reference_doc_covers_contract():
    assert REFERENCE_DOC.is_file(), f"missing usage doc: {REFERENCE_DOC}"
    text = REFERENCE_DOC.read_text(encoding="utf-8")
    for needle in [
        "visual_qa.py", "--dry-run", "--redraw-cmd", "--max-redraws", "--fail-on", "--threshold",
        "--provider", "--base-url", "--model", "--api-key-env", "--report", "--action", "--fps",
        "--expected-frames", "--max-frames", "--max-image-side", "--layout", "--json",
        "OPENAI_API_KEY", "SILICONFLOW_API_KEY", "ZHIPUAI_API_KEY", "ZHIPU_API_KEY",
        "DASHSCOPE_API_KEY", "OPENROUTER_API_KEY", "VISUAL_QA_API_KEY",
        "openai", "siliconflow", "zhipu", "dashscope", "openrouter",
        "visual_qa_report.json", "visual_qa_plan.json",
        "config.json", "APPDATA", "XDG_CONFIG_HOME",
        "verdict", "anatomy", "hands", "face", "coherence", "suggested_fix", "issues",
        "exit", "0", "1", "2", "限制", "Limitations", "CI",
    ]:
        assert needle in text, f"reference doc is missing {needle!r}"

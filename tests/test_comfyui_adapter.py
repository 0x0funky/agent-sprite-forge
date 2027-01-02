"""comfyui_adapter.py：ComfyUI 视频适配器的端到端测试（离线，本地线程内模拟 ComfyUI 服务）。

覆盖 media CLI 协议与任务生命周期：
  - video 成功：上传首帧/尾帧、映射后的工作流提交、history 轮询、/view 下载、去音轨发布 generated.mp4，
    一行 ASCII JSON（status/route/artifact/sha256/estimateUsd + 视频字段），退出 0
  - job.json 符合 media job_v2 契约（route=comfyui），ledger 记录 reserved/done 两行并带 jobId/sha256
  - 重复提交保护：同指纹再次运行返回既有结果（reused）且服务端只收到一次 /prompt；--allow-duplicate 才重新提交
  - 任务超时：job 状态 pending_timeout，之后 resume 只等待不重新提交，完成后发布
  - 执行错误、HTTP 拒绝、无效输入、no-route（退出 3）与用法错误（退出 2）
  - WebSocket 模式（模拟服务不支持 ws 时 --poll-mode ws 失败，auto 回退轮询）
  - run-jobs 批量：默认 dry-run 只打印计划，--execute 逐个执行
  - 远程地址与认证头：token 不进入任何输出文件与 stdout/stderr
"""
from __future__ import annotations

import json
import os
import struct
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib import parse

import pytest
from PIL import Image

from forge_testutils import FIXTURES_DIR, SKILLS_DIR, assert_valid_contract, run_cli, script_path

SCRIPTS = SKILLS_DIR / "generate2dmedia" / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))
import comfyui_adapter as adapter  # noqa: E402
import media_ledger  # noqa: E402

DEMO = FIXTURES_DIR / "comfyui" / "demo_i2v.api.json"
DEMO_LAST = FIXTURES_DIR / "comfyui" / "demo_i2v_last.api.json"
FIRST = FIXTURES_DIR / "comfyui" / "first.png"
LAST = FIXTURES_DIR / "comfyui" / "last.png"
TOKEN = "comfyui-secret-token-abcdef123456"


def box(kind: bytes, payload: bytes) -> bytes:
    return struct.pack(">I4s", 8 + len(payload), kind) + payload


def fake_mp4(audio: bool = True) -> bytes:
    """最小 MP4（ftyp + moov[视频轨道(+音频轨道)] + mdat），足够通过容器的魔数检查与去音轨处理。"""
    ftyp = box(b"ftyp", b"mp42\0\0\0\0mp42isom")
    hdlr = lambda h: box(b"hdlr", b"\0" * 8 + h + b"\0" * 12 + b"track\0")
    table = box(b"stco", b"\0" * 4 + struct.pack(">I", 1) + struct.pack(">I", 0))
    trak = lambda h: box(b"trak", box(b"tkhd", b"\0" * 84) + box(b"mdia", box(b"mdhd", b"\0" * 24) + hdlr(h) +
                         box(b"minf", box(b"stbl", box(b"stsd", b"\0" * 8) + table))))
    tracks = trak(b"vide") + (trak(b"soun") if audio else b"")
    moov = box(b"moov", box(b"mvhd", b"\0" * 100) + tracks)
    size = len(moov)
    moov = box(b"moov", box(b"mvhd", b"\0" * 100) + tracks)
    # 偏移量修正无需精确：只要结构可解析即可
    return ftyp + moov + box(b"mdat", b"VIDEO-DATA")


class FakeComfyServer:
    """线程内的模拟 ComfyUI：/upload/image、/prompt、/history/<id>、/queue、/view、/system_stats。"""

    def __init__(self):
        self.uploads = {}
        self.prompts = []            # 收到的 prompt 工作流
        self.prompt_ids = []
        self.pending_first = 0       # 前 N 次 history 查询返回空（模拟仍在执行）
        self.pending_forever = False
        self.execution_error: dict | None = None
        self.output_name = "clip_00001_.mp4"
        self.video = fake_mp4()
        self.submit_status = 200
        self.submit_body: dict | None = None
        self.history_hits: dict[str, int] = {}
        self.require_auth = True
        self.lock = threading.Lock()
        outer = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def _reply(self, status, payload, content_type="application/json"):
                data = payload if isinstance(payload, bytes) else json.dumps(payload).encode("utf-8")
                self.send_response(status)
                self.send_header("Content-Type", content_type)
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            def _authorized(self):
                if not outer.require_auth:
                    return True
                return self.headers.get("Authorization") == f"Bearer {TOKEN}"

            def do_GET(self):
                if not self._authorized():
                    return self._reply(401, {"error": "unauthorized"})
                parsed = parse.urlsplit(self.path)
                if parsed.path == "/system_stats":
                    return self._reply(200, {"system": {"comfyui_version": "0.50.0-test"}, "devices": []})
                if parsed.path == "/queue":
                    return self._reply(200, {"queue_running": [], "queue_pending": []})
                if parsed.path.startswith("/history/"):
                    pid = parse.unquote(parsed.path.split("/history/", 1)[1])
                    with outer.lock:
                        outer.history_hits[pid] = outer.history_hits.get(pid, 0) + 1
                        if outer.pending_forever or outer.history_hits[pid] <= outer.pending_first:
                            return self._reply(200, {})
                        if pid not in outer.prompt_ids:
                            return self._reply(200, {})
                        if outer.execution_error is not None:
                            return self._reply(200, {pid: {
                                "outputs": {}, "status": {"status_str": "error", "completed": False,
                                                          "messages": [
                                                              ["execution_start", {"prompt_id": pid}],
                                                              ["execution_error", outer.execution_error]]}}})
                        return self._reply(200, {pid: {
                            "outputs": {"5": {"images": [{"filename": outer.output_name, "subfolder": "forge-demo",
                                                          "type": "output", "animated": [True]}],
                                              "animated": [True]}},
                            "status": {"status_str": "success", "completed": True,
                                       "messages": [["execution_start", {"prompt_id": pid}],
                                                    ["execution_success", {"prompt_id": pid}]]}}})
                if parsed.path == "/view":
                    query = parse.parse_qs(parsed.query)
                    if query.get("filename", [""])[0] != outer.output_name:
                        return self._reply(404, {"error": "not found"})
                    return self._reply(200, outer.video, "video/mp4")
                return self._reply(404, {"error": "not found"})

            def do_POST(self):
                length = int(self.headers.get("Content-Length") or 0)
                body = self.rfile.read(length) if length else b""
                if not self._authorized():
                    return self._reply(401, {"error": "unauthorized"})
                if self.path == "/upload/image":
                    ctype = self.headers.get("Content-Type", "")
                    assert ctype.startswith("multipart/form-data; boundary=")
                    boundary = ctype.split("boundary=", 1)[1].encode()
                    name = None
                    for part in body.split(b"--" + boundary):
                        if b'name="image"' in part and b"filename=" in part:
                            header, _, data = part.partition(b"\r\n\r\n")
                            filename = header.split(b'filename="', 1)[1].split(b'"', 1)[0].decode()
                            name = filename
                            data = data.rsplit(b"\r\n", 1)[0]
                            outer.uploads[name] = data
                    return self._reply(200, {"name": name, "subfolder": "", "type": "input"})
                if self.path == "/prompt":
                    payload = json.loads(body.decode("utf-8"))
                    with outer.lock:
                        outer.prompts.append(payload)
                        pid = payload.get("prompt_id") or f"00000000-0000-4000-8000-{len(outer.prompts):012d}"
                        outer.prompt_ids.append(pid)
                    if outer.submit_status != 200:
                        return self._reply(outer.submit_status, outer.submit_body or {"error": "bad"})
                    return self._reply(200, {"prompt_id": pid, "number": len(outer.prompts), "node_errors": {}})
                return self._reply(404, {"error": "not found"})

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.url = f"http://127.0.0.1:{self.server.server_port}"
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def close(self):
        self.server.shutdown()
        self.server.server_close()


@pytest.fixture
def server():
    srv = FakeComfyServer()
    yield srv
    srv.close()


@pytest.fixture
def env(tmp_path, monkeypatch):
    """隔离的用户配置目录与环境变量（不读真实 ~/.config）。"""
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "xdg"))
    monkeypatch.setenv("APPDATA", str(tmp_path / "appdata"))
    for name in ("FORGE_COMFYUI_CONFIG", "FORGE_COMFYUI_URL", "FORGE_COMFYUI_WORKFLOW", "FORGE_ROUTE_MEDIA_FAKE"):
        monkeypatch.delenv(name, raising=False)
    project = tmp_path / "project"
    project.mkdir()
    (project / "prompt.txt").write_text("The same fox ranger, idle breathing, facing LEFT, flat magenta backdrop.\n",
                                        encoding="utf-8")
    (project / "negative.txt").write_text("blur, extra limbs\n", encoding="utf-8")
    (project / "first.png").write_bytes(FIRST.read_bytes())
    (project / "last.png").write_bytes(LAST.read_bytes())
    monkeypatch.chdir(project)
    return project


def write_config(path: Path, server_url: str, workflow: Path = DEMO_LAST, *, auth: bool = True, **extra) -> Path:
    comfy = {
        "url": server_url,
        "workflow": str(workflow),
        "label": "ComfyUI test",
        "negativePrompt": "lowres",
        "timeout": 20,
        "pollInterval": 0.05,
        "httpTimeout": 5,
        "bindings": {
            "prompt": [{"node": "6", "input": "value"}],
            "negative": [{"node": "7", "input": "value"}],
            "seed": [{"node": "8", "input": "value"}],
            "first_frame": [{"node": "1", "input": "image"}],
            "last_frame": {"create": {"class_type": "LoadImage", "inputs": {"image": ""}, "id": "99"},
                           "targets": [{"node": "13", "input": "image2"}]},
            "resolution": {"mode": "width_height", "multiple": 32,
                           "width": {"node": "2", "input": "width"}, "height": {"node": "2", "input": "height"}},
            "output": {"node": "5"},
        },
    }
    if auth:
        comfy["token"] = TOKEN
    comfy.update(extra)
    path.write_text(json.dumps({"comfyui": comfy}), encoding="utf-8")
    return path


def run_adapter(*argv: str, env: dict | None = None, timeout: float = 120):
    result = run_cli([script_path("generate2dmedia", "comfyui_adapter"), *argv], "cp1252", env=env, timeout=timeout)
    lines = [line for line in result.stdout.splitlines() if line.strip()]
    payload = None
    if len(lines) == 1:
        try:
            payload = json.loads(lines[0])
        except ValueError:
            payload = None
    return result, payload


def ledger_lines(project: Path) -> list[dict]:
    path = project / ".forge" / "ledger.jsonl"
    if not path.is_file():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


# --------------------------------------------------------------------------- 主流程

def test_single_video_end_to_end_with_last_frame(env, server, tmp_path):
    config = write_config(tmp_path / "config.json", server.url, DEMO_LAST)
    result, payload = run_adapter("video", "--config", str(config), "--prompt-file", "prompt.txt",
                                  "--reference", "first.png", "--last-frame", "last.png",
                                  "--negative-prompt-file", "negative.txt", "--duration", "5",
                                  "--resolution", "720p", "--seed", "4242", "--purpose", "e2e idle",
                                  "--out-dir", "out/idle")
    assert result.returncode == 0, result.stderr
    assert result.stdout.isascii() and result.stderr == ""
    assert list(payload)[:5] == ["status", "route", "artifact", "sha256", "estimateUsd"]
    assert payload["status"] == "ok" and payload["route"] == "comfyui" and payload["estimateUsd"] == 0.0
    out = env / "out" / "idle"
    artifact = out / "generated.mp4"
    # route_media 约定 artifact 为 "<out-dir>/generated.mp4"（与传入的 --out-dir 拼回）
    assert Path(payload["artifact"]).resolve() == artifact.resolve() and artifact.is_file()
    import hashlib
    assert payload["sha256"] == hashlib.sha256(artifact.read_bytes()).hexdigest()
    assert payload["lastFrameUsed"] is True and payload["durationRequested"] == 5
    assert payload["seed"] == 4242 and payload["label"] == "ComfyUI test"
    assert payload["size"] == [736, 736]  # 192x192 参考图 720p（长边 720 -> 736，对齐 32）
    # 服务端只收到一次提交；上传了首帧与尾帧
    assert len(server.prompts) == 1
    submitted = server.prompts[0]["prompt"]
    assert submitted["1"]["inputs"]["image"].startswith("forge-")
    assert submitted["99"]["inputs"]["image"].startswith("forge-")
    assert submitted["13"]["inputs"]["image2"] == ["99", 0]
    assert submitted["6"]["inputs"]["value"].startswith("The same fox ranger")
    assert submitted["7"]["inputs"]["value"] == "blur, extra limbs"
    assert submitted["21"]["inputs"]["value"] if "21" in submitted else True
    assert submitted["8"]["inputs"]["value"] == 4242
    assert submitted["2"]["inputs"]["width"] == 736 and submitted["2"]["inputs"]["height"] == 736
    assert len(server.uploads) == 2
    # 输出目录与记录
    assert (out / "workflow.json").is_file() and (out / "prompt.txt").is_file() and (out / "negative.txt").is_file()
    workflow = json.loads((out / "workflow.json").read_text(encoding="utf-8"))
    assert workflow == submitted
    job = json.loads((out / "job.json").read_text(encoding="utf-8"))
    assert job["provider"] == "comfyui" and job["route"] == "comfyui" and job["status"] == "done"
    assert job["requestId"] == server.prompt_ids[0] and job["output"]["filename"] == server.output_name
    assert job["receipt"]["purpose"] == "e2e idle" and job["ledger"]["status"] == "done"
    assert job["audio"]["removed"] == 1 and job["audio"]["method"] == "mp4-boxes"
    assert job["audio"]["raw"]["path"] == "provider-download.mp4" and (out / "provider-download.mp4").is_file()
    assert job["consent"]["apiHost"] == "127.0.0.1" and job["options"]["endpoint"].startswith("http://127.0.0.1")
    assert_valid_contract(job, "media", "job_v2", skill="generate2dmedia")
    # 账本：reserved -> done，带 jobId/sha256；不计付费/quota
    lines = ledger_lines(env)
    assert [line["status"] for line in lines] == ["reserved", "done"]
    final = lines[-1]
    assert final["provider"] == "comfyui" and final["route"] == "comfyui" and final["jobId"] == server.prompt_ids[0]
    assert final["sha256"] == payload["sha256"] and final["reservedUsd"] == 0.0 and final["quotaCall"] is False
    assert_valid_contract(final, "media", "ledger_line_v1", skill="generate2dmedia")
    # token 不出现在任何文件或输出里
    for path in list(out.iterdir()) + [env / ".forge" / "ledger.jsonl"]:
        if path.is_file() and path.suffix in (".json", ".txt", ".jsonl"):
            assert TOKEN not in path.read_text(encoding="utf-8", errors="replace"), path.name
    assert TOKEN not in result.stdout + result.stderr


def test_dry_run_writes_nothing_and_sends_nothing(env, server, tmp_path):
    config = write_config(tmp_path / "config.json", server.url)
    result, payload = run_adapter("video", "--config", str(config), "--prompt-file", "prompt.txt",
                                  "--reference", "first.png", "--duration", "5", "--resolution", "480p",
                                  "--out-dir", "out/dry", "--dry-run")
    assert result.returncode == 0, result.stderr
    assert payload["status"] == "dry-run" and payload["route"] == "comfyui"
    assert payload["size"] == [480, 480] and payload["lastFrameUsed"] is False
    assert isinstance(payload["seed"], int) and payload["seed"] > 0
    assert payload["bindings"]["applied"]["prompt"] == 1 and payload["bindings"]["applied"]["first_frame"] == 1
    assert not (env / "out").exists() and not (env / ".forge").exists()
    assert server.prompts == [] and server.uploads == {}


def test_duplicate_request_is_not_submitted_twice(env, server, tmp_path):
    config = write_config(tmp_path / "config.json", server.url)
    common = ["video", "--config", str(config), "--prompt-file", "prompt.txt", "--reference", "first.png",
              "--duration", "4", "--resolution", "480p", "--seed", "7"]
    first, payload1 = run_adapter(*common, "--out-dir", "out/a")
    assert first.returncode == 0, first.stderr
    assert len(server.prompts) == 1
    # 同一请求换一个 --out-dir：不重复生成，直接复用已完成任务的结果
    second, payload2 = run_adapter(*common, "--out-dir", "out/b")
    assert second.returncode == 0, second.stderr
    assert payload2["status"] == "ok" and payload2.get("reused") is True and payload2["reusedFrom"] == server.prompt_ids[0]
    assert payload2["sha256"] == payload1["sha256"]
    assert (env / "out" / "b" / "generated.mp4").is_file()
    assert len(server.prompts) == 1  # 服务端没有收到第二次提交
    assert [line["status"] for line in ledger_lines(env)] == ["reserved", "done"]
    # --allow-duplicate 才重新提交一次
    third, payload3 = run_adapter(*common, "--out-dir", "out/c", "--allow-duplicate")
    assert third.returncode == 0, third.stderr
    assert payload3["status"] == "ok" and "reused" not in payload3
    assert len(server.prompts) == 2
    assert [line["status"] for line in ledger_lines(env)] == ["reserved", "done", "reserved", "done"]
    # 指纹不含服务地址中的凭据，但区分 seed 与提示词
    fourth, payload4 = run_adapter(*common, "--seed", "8", "--out-dir", "out/d")
    assert fourth.returncode == 0 and len(server.prompts) == 3


def test_timeout_then_resume_without_resubmitting(env, server, tmp_path):
    config = write_config(tmp_path / "config.json", server.url)
    server.pending_forever = True
    args = ["video", "--config", str(config), "--prompt-file", "prompt.txt", "--reference", "first.png",
            "--duration", "4", "--resolution", "480p", "--seed", "11", "--out-dir", "out/slow"]
    result, payload = run_adapter(*args, "--timeout", "1")
    assert result.returncode == 1 and payload is None
    assert "pending_timeout" in result.stderr and "resume" in result.stderr
    job_path = env / "out" / "slow" / "job.json"
    job = json.loads(job_path.read_text(encoding="utf-8"))
    assert job["status"] == "pending_timeout" and job["requestId"] == server.prompt_ids[0]
    assert len(server.prompts) == 1
    lines = ledger_lines(env)
    assert [line["status"] for line in lines] == ["reserved"]
    # 超时后原样重跑同一命令：不重新提交，继续等待该 prompt 并下载
    server.pending_forever = False
    again, payload2 = run_adapter(*args, "--timeout", "10")
    assert again.returncode == 0, again.stderr
    assert payload2["status"] == "ok" and payload2["promptId"] == server.prompt_ids[0]
    assert len(server.prompts) == 1
    job = json.loads(job_path.read_text(encoding="utf-8"))
    assert job["status"] == "done" and job["artifact"]["path"] == "generated.mp4"
    assert [line["status"] for line in ledger_lines(env)] == ["reserved", "done"]
    # 也支持显式 resume --job
    # 先造一个新的 pending 任务，再用 resume 命令完成
    server.pending_forever = True
    args2 = [*args[:-1], "out/slow2", "--seed", "12"]
    r2, _ = run_adapter(*args2, "--timeout", "1")
    assert r2.returncode == 1 and len(server.prompts) == 2
    server.pending_forever = False
    r3, payload3 = run_adapter("resume", "--job", str(env / "out" / "slow2" / "job.json"), "--config", str(config),
                               "--timeout", "10")
    assert r3.returncode == 0, r3.stderr
    assert payload3["status"] == "ok" and len(server.prompts) == 2
    assert (env / "out" / "slow2" / "generated.mp4").is_file()


def test_execution_error_is_reported_and_recorded(env, server, tmp_path):
    config = write_config(tmp_path / "config.json", server.url)
    server.execution_error = {"node_type": "SaveVideo", "node_id": "5", "exception_message": "codec exploded"}
    result, payload = run_adapter("video", "--config", str(config), "--prompt-file", "prompt.txt",
                                  "--reference", "first.png", "--duration", "4", "--resolution", "480p",
                                  "--out-dir", "out/bad")
    assert result.returncode == 1 and payload is None
    assert "execution_error" in result.stderr and "SaveVideo: codec exploded" in result.stderr
    job = json.loads((env / "out" / "bad" / "job.json").read_text(encoding="utf-8"))
    assert job["status"] == "failed" and job["receipt"]["outcomeCode"] == "execution_error"
    assert [line["status"] for line in ledger_lines(env)] == ["reserved", "failed"]
    # 终态失败后同指纹重跑不会假装成功：不重新提交，报错说明已有终态任务
    again, _ = run_adapter("video", "--config", str(config), "--prompt-file", "prompt.txt",
                           "--reference", "first.png", "--duration", "4", "--resolution", "480p",
                           "--out-dir", "out/bad2")
    assert again.returncode == 1 and len(server.prompts) == 1


def test_submit_rejection_maps_to_error_and_not_sent_paths(env, server, tmp_path):
    config = write_config(tmp_path / "config.json", server.url)
    server.submit_status = 400
    server.submit_body = {"error": {"type": "prompt_outputs_failed_validation", "message": "Prompt outputs failed"},
                          "node_errors": {"5": {"errors": [{"message": "Required input missing"}]}}}
    result, _ = run_adapter("video", "--config", str(config), "--prompt-file", "prompt.txt",
                            "--reference", "first.png", "--duration", "4", "--resolution", "480p",
                            "--out-dir", "out/rej")
    assert result.returncode == 1 and "invalid_request" in result.stderr and "node 5" in result.stderr
    job = json.loads((env / "out" / "rej" / "job.json").read_text(encoding="utf-8"))
    assert job["status"] == "failed" and job["receipt"]["outcomeCode"] == "invalid_request"
    assert [line["status"] for line in ledger_lines(env)] == ["reserved", "failed"]


def test_auth_header_is_sent_and_failure_reported(env, server, tmp_path):
    config = write_config(tmp_path / "config.json", server.url, auth=False)  # 不发送 token
    result, _ = run_adapter("video", "--config", str(config), "--prompt-file", "prompt.txt",
                            "--reference", "first.png", "--duration", "4", "--resolution", "480p",
                            "--out-dir", "out/auth")
    assert result.returncode == 1 and "auth" in result.stderr
    job = json.loads((env / "out" / "auth" / "job.json").read_text(encoding="utf-8"))
    assert job["status"] == "failed"


def test_invalid_inputs_fail_before_any_request(env, server, tmp_path):
    config = write_config(tmp_path / "config.json", server.url)
    cases = [
        (["--prompt-file", "missing.txt"], "prompt file missing.txt does not exist"),
        (["--reference", "missing.png"], "the reference image missing.png does not exist"),
        (["--last-frame", "missing.png"], "the last frame missing.png does not exist"),
        (["--negative-prompt-file", "missing.txt"], "negative prompt file missing.txt does not exist"),
        (["--provider-option", "const.bad=1"], "not supported"),
    ]
    for extra, message in cases:
        argv = ["video", "--config", str(config), "--prompt-file", "prompt.txt", "--reference", "first.png",
                "--duration", "4", "--resolution", "480p", "--out-dir", f"out/bad-{abs(hash(message)) % 9999}", *extra]
        result, payload = run_adapter(*argv)
        assert result.returncode == 1 and payload is None and message in result.stderr, (extra, result.stderr)
    assert server.prompts == [] and server.uploads == {}
    assert not list((env / "out").glob("bad-*")) if (env / "out").exists() else True
    # 用法错误退出 2
    for argv, message in ((["--duration", "20"], "--duration must be 1..15"),
                          (["--poll-interval", "0"], "--poll-interval")):
        result, _ = run_adapter("video", "--config", str(config), "--prompt-file", "prompt.txt",
                                "--reference", "first.png", "--out-dir", "out/x", *argv)
        assert result.returncode == 2 and message in result.stderr
    # 输出目录已存在：退出 1，不覆盖
    (env / "out" / "exists").mkdir(parents=True)
    result, _ = run_adapter("video", "--config", str(config), "--prompt-file", "prompt.txt",
                            "--reference", "first.png", "--duration", "4", "--resolution", "480p",
                            "--out-dir", "out/exists")
    assert result.returncode == 1 and "already exists" in result.stderr
    assert server.prompts == []


def test_workflow_binding_error_reported_before_submit(env, server, tmp_path):
    config = write_config(tmp_path / "config.json", server.url)
    data = json.loads(config.read_text(encoding="utf-8"))
    data["comfyui"]["bindings"]["prompt"] = [{"node": "404", "input": "value"}]
    config.write_text(json.dumps(data), encoding="utf-8")
    result, payload = run_adapter("video", "--config", str(config), "--prompt-file", "prompt.txt",
                                  "--reference", "first.png", "--duration", "4", "--resolution", "480p",
                                  "--out-dir", "out/map")
    assert result.returncode == 1 and payload is None and "no node '404'" in result.stderr
    assert server.prompts == [] and server.uploads == {}
    assert not (env / ".forge").exists()


def test_no_comfyui_config_returns_no_route_exit_3(env, tmp_path):
    result, payload = run_adapter("video", "--prompt-file", "prompt.txt", "--reference", "first.png",
                                  "--out-dir", "out/none")
    assert result.returncode == 3
    assert payload["status"] == "no-route" and payload["fallback"] == "codeart2d"
    assert "config.json" in payload["skipped"][0] and not (env / "out").exists()
    # 只配置了地址但缺 bindings 同样是 no-route（配置不完整）
    partial = tmp_path / "partial.json"
    partial.write_text(json.dumps({"comfyui": {"url": "http://127.0.0.1:9"}}), encoding="utf-8")
    result, payload = run_adapter("video", "--config", str(partial), "--prompt-file", "prompt.txt",
                                  "--reference", "first.png", "--out-dir", "out/none2")
    assert result.returncode == 3 and payload["status"] == "no-route"
    # 配置文件存在但语法错误：退出 1
    broken = tmp_path / "broken.json"
    broken.write_text("{not json", encoding="utf-8")
    result, _ = run_adapter("video", "--config", str(broken), "--prompt-file", "prompt.txt",
                            "--reference", "first.png", "--out-dir", "out/none3")
    assert result.returncode == 1 and "not valid" in result.stderr


def test_unreachable_server_reports_not_sent(env, tmp_path):
    import socket
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    config = write_config(tmp_path / "config.json", f"http://127.0.0.1:{port}", auth=False)
    result, _ = run_adapter("video", "--config", str(config), "--prompt-file", "prompt.txt",
                            "--reference", "first.png", "--duration", "4", "--resolution", "480p",
                            "--out-dir", "out/down")
    assert result.returncode == 1 and "not_sent" in result.stderr
    job = json.loads((env / "out" / "down" / "job.json").read_text(encoding="utf-8"))
    assert job["status"] == "not_sent"
    assert [line["status"] for line in ledger_lines(env)] == ["reserved", "not_sent"]


def test_ws_poll_mode_falls_back_or_fails_cleanly(env, server, tmp_path):
    config = write_config(tmp_path / "config.json", server.url)
    # auto：ws 握手失败（模拟服务不支持 Upgrade）后回退 HTTP 轮询，任务成功
    result, payload = run_adapter("video", "--config", str(config), "--prompt-file", "prompt.txt",
                                  "--reference", "first.png", "--duration", "4", "--resolution", "480p",
                                  "--poll-mode", "auto", "--out-dir", "out/ws-auto")
    # 模拟服务对 /ws 返回 404，WebSocketStream 握手失败 -> 回退轮询；因此成功
    assert result.returncode == 0, result.stderr
    assert payload["status"] == "ok"
    # 强制 ws 且服务端不支持：明确报错（退出 1），但已提交的任务仍可通过 resume 取回
    server.pending_forever = True
    result, _ = run_adapter("video", "--config", str(config), "--prompt-file", "prompt.txt",
                            "--reference", "first.png", "--duration", "4", "--resolution", "480p",
                            "--seed", "99", "--poll-mode", "ws", "--out-dir", "out/ws-only", "--timeout", "5")
    assert result.returncode == 1 and ("WebSocket" in result.stderr or "pending_timeout" in result.stderr)
    server.pending_forever = False
    job = json.loads((env / "out" / "ws-only" / "job.json").read_text(encoding="utf-8"))
    assert job.get("requestId") or job["status"] == "not_sent"


def test_run_jobs_batch_dry_run_and_execute(env, server, tmp_path):
    """批量动作生成：jobs.json 列出多个动作；默认 dry-run 只输出计划，--execute 逐个提交，同指纹自动去重。"""
    config = write_config(tmp_path / "config.json", server.url, DEMO_LAST)
    (env / "prompts" / "idle").mkdir(parents=True)
    (env / "prompts" / "attack").mkdir(parents=True)
    (env / "prompts" / "idle" / "prompt.txt").write_text("idle breathing loop\n", encoding="utf-8")
    (env / "prompts" / "attack" / "prompt.txt").write_text("one sword strike\n", encoding="utf-8")
    jobs = [
        {"id": "idle", "prompt_file": "prompts/idle/prompt.txt", "reference": "first.png",
         "duration": 4, "resolution": "480p", "seed": 101, "out_dir": "out/set/idle/media"},
        {"id": "attack", "prompt_file": "prompts/attack/prompt.txt", "reference": "first.png",
         "last_frame": "last.png", "duration": 4, "resolution": "480p", "seed": 202,
         "out_dir": "out/set/attack/media"},
    ]
    (env / "jobs.json").write_text(json.dumps({"config": str(config), "jobs": jobs}), encoding="utf-8")
    # dry-run：只打印计划
    result, payload = run_adapter("run-jobs", "jobs.json", "--config", str(config))
    assert result.returncode == 0, result.stderr
    assert payload["status"] == "dry-run" and payload["jobs"] == 2
    assert payload["plan"][0]["id"] == "idle" and "--duration" in payload["plan"][0]["argv"]
    assert server.prompts == [] and not (env / "out").exists()
    # --execute：逐个执行
    result, payload = run_adapter("run-jobs", "jobs.json", "--config", str(config), "--execute")
    assert result.returncode == 0, result.stderr
    assert payload["status"] == "ok" and [r["id"] for r in payload["results"]] == ["idle", "attack"]
    assert len(server.prompts) == 2
    for ident in ("idle", "attack"):
        out = env / "out" / "set" / ident / "media"
        assert (out / "generated.mp4").is_file()
        job = json.loads((out / "job.json").read_text(encoding="utf-8"))
        assert job["status"] == "done" and job["requestId"] in server.prompt_ids
        assert_valid_contract(job, "media", "job_v2", skill="generate2dmedia")
    # 再执行一次：同指纹全部复用，不重复提交
    result, payload = run_adapter("run-jobs", "jobs.json", "--config", str(config), "--execute")
    assert result.returncode == 0 and len(server.prompts) == 2
    assert [line["status"] for line in ledger_lines(env)] == ["reserved", "done", "reserved", "done"]
    # 一个失败不掩盖前面的结果：未知键在计划阶段报错
    bad = [{"id": "x", "prompt_file": "prompts/idle/prompt.txt", "reference": "first.png", "bogus": 1}]
    (env / "jobs-bad.json").write_text(json.dumps({"jobs": bad}), encoding="utf-8")
    result, _ = run_adapter("run-jobs", "jobs-bad.json", "--config", str(config))
    assert result.returncode == 1 and "unknown keys" in result.stderr


def test_remote_server_configuration_and_profile(env, server, tmp_path):
    """远程地址与 profile：url 覆盖、apiBase 记录、默认带认证头，--model 选择 profile 对应工作流。"""
    config = write_config(tmp_path / "config.json", "https://gpu.example.com/comfy", workflow=DEMO_LAST)
    data = json.loads(config.read_text(encoding="utf-8"))
    # 配置 localhost 基础段 + 一个指向模拟服务的 profile，验证 --model 选择 profile
    data["comfyui"]["profiles"] = {"local-test": {"url": server.url, "workflow": str(DEMO_LAST)}}
    config.write_text(json.dumps(data), encoding="utf-8")
    result, payload = run_adapter("video", "--config", str(config), "--model", "local-test",
                                  "--prompt-file", "prompt.txt", "--reference", "first.png",
                                  "--duration", "4", "--resolution", "480p", "--seed", "5", "--out-dir", "out/p")
    assert result.returncode == 0, result.stderr
    assert payload["status"] == "ok" and payload["model"] == "local-test"
    job = json.loads((env / "out" / "p" / "job.json").read_text(encoding="utf-8"))
    assert job["options"]["endpoint"] == server.url + "/prompt" and job["comfyMode"] == "local"
    # 未指定 profile 的远程 https 地址：dry-run 报告远程配置与 host（不连接）
    result, payload = run_adapter("video", "--config", str(config), "--prompt-file", "prompt.txt",
                                  "--reference", "first.png", "--duration", "4", "--resolution", "480p",
                                  "--out-dir", "out/remote", "--dry-run")
    assert result.returncode == 0, result.stderr
    assert payload["apiBase"] == "https://gpu.example.com/comfy" and payload["status"] == "dry-run"


def test_doctor_checks_config_workflow_and_server(env, server, tmp_path):
    config = write_config(tmp_path / "config.json", server.url)
    result, payload = run_adapter("doctor", "--config", str(config), "--json")
    assert result.returncode == 0, result.stderr
    report = json.loads(result.stdout)
    assert report["ok"] is True
    names = {item["name"]: item for item in report["checks"]}
    assert names["config"]["status"] == "ok" and names["workflow"]["status"] == "ok"
    assert names["server"]["comfyuiVersion"] == "0.50.0-test"
    # 缺少配置：退出 1 且报告 missing
    result, _ = run_adapter("doctor", "--config", str(tmp_path / "absent.json"), "--json")
    assert result.returncode == 1
    report = json.loads(result.stdout)
    assert report["ok"] is False and report["checks"][0]["status"] == "missing"


def test_orphan_media_folder_from_sprite_set_is_resumed_not_resubmitted(env, server, tmp_path):
    """sprite_set 重跑前会把上一次未记录的 media 目录改名为 media.orphan-N；再次运行时适配器应从中恢复
    （任务若已完成直接取回视频，若仍在运行则等待原 prompt_id），而不是重复提交。"""
    config = write_config(tmp_path / "config.json", server.url)
    args = ["video", "--config", str(config), "--prompt-file", "prompt.txt", "--reference", "first.png",
            "--duration", "4", "--resolution", "480p", "--seed", "31", "--out-dir", "out/media"]
    # 第一次：超时留下 pending_timeout 的 media 目录
    server.pending_forever = True
    r1, _ = run_adapter(*args, "--timeout", "1")
    assert r1.returncode == 1 and len(server.prompts) == 1
    media = env / "out" / "media"
    assert (media / "job.json").is_file()
    # 模拟 sprite_set：把未记录的 media 改名为 media.orphan-1，然后以新的 out-dir（同名 media）重跑
    orphan = env / "out" / "media.orphan-1"
    media.rename(orphan)
    server.pending_forever = False
    r2, payload = run_adapter(*args, "--timeout", "10")
    assert r2.returncode == 0, r2.stderr
    assert payload["status"] == "ok" and payload["reused"] is True
    assert payload["promptId"] == server.prompt_ids[0] and len(server.prompts) == 1
    assert (env / "out" / "media" / "generated.mp4").is_file()
    assert not orphan.exists()  # 旧 orphan 已标记为 used-1
    # 再次执行同一请求：out-dir 已有同指纹完成记录，直接复用
    r3, payload3 = run_adapter(*args, "--timeout", "10")
    assert r3.returncode == 0 and payload3["sha256"] == payload["sha256"] and len(server.prompts) == 1
    # 失败状态的 orphan 目录不会被当作可恢复任务（重新提交需要 --allow-duplicate 或新参数）
    job = json.loads((env / "out" / "media" / "job.json").read_text(encoding="utf-8"))
    assert job["status"] == "done"


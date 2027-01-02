"""comfyui_client.py：ComfyUI HTTP 客户端的离线测试（本地线程内模拟 ComfyUI 服务）。

覆盖：图片上传 multipart、提交（含客户端 prompt_id）、history/queue、/view 下载、错误码映射、
认证头、拒绝重定向（凭据不转发）、地址校验，以及两个适配层之上的行为：上传文件名清洗、
WebSocket 握手回退。所有网络都指向 127.0.0.1 的临时端口，不访问外网。
"""
from __future__ import annotations

import json
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

from forge_testutils import SKILLS_DIR

SCRIPTS = SKILLS_DIR / "generate2dmedia" / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))
import comfyui_client as cc  # noqa: E402


class FakeComfy:
    """线程内的最小 ComfyUI 模拟服务：记录请求，按路由返回预设应答。"""

    def __init__(self):
        self.requests = []
        self.routes = {}  # (method, path_prefix) -> (status, body dict|bytes, headers)
        self.redirect_to = None
        outer = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):  # 静音
                pass

            def _handle(self):
                length = int(self.headers.get("Content-Length") or 0)
                body = self.rfile.read(length) if length else b""
                record = {"method": self.command, "path": self.path, "headers": dict(self.headers), "body": body}
                outer.requests.append(record)
                if outer.redirect_to and self.path.startswith("/view"):
                    self.send_response(302)
                    self.send_header("Location", outer.redirect_to)
                    self.end_headers()
                    return
                for (method, prefix), (status, payload, headers) in outer.routes.items():
                    if self.command == method and self.path.startswith(prefix):
                        data = payload if isinstance(payload, bytes) else json.dumps(payload).encode("utf-8")
                        self.send_response(status)
                        self.send_header("Content-Type", "application/json")
                        for k, v in (headers or {}).items():
                            self.send_header(k, v)
                        self.send_header("Content-Length", str(len(data)))
                        self.end_headers()
                        self.wfile.write(data)
                        return
                self.send_response(404)
                self.end_headers()

            do_GET = _handle
            do_POST = _handle

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.url = f"http://127.0.0.1:{self.server.server_port}"
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def close(self):
        self.server.shutdown()
        self.server.server_close()


@pytest.fixture
def fake():
    server = FakeComfy()
    yield server
    server.close()


# --------------------------------------------------------------------------- 地址校验与工具

def test_check_base_url_and_scrub():
    assert cc.check_base_url("http://127.0.0.1:8188/") == "http://127.0.0.1:8188"
    assert cc.check_base_url("https://gpu.example.com/comfy") == "https://gpu.example.com/comfy"
    assert cc.check_base_url("http://192.168.1.5:8188") == "http://192.168.1.5:8188"  # 局域网地址允许
    for bad in ("", "ftp://x", "http://user:pw@host:8188", "http://host?x=1", "http://host#f", "not a url"):
        with pytest.raises(cc.ComfyError) as info:
            cc.check_base_url(bad)
        assert info.value.code == "invalid_request"
    with pytest.raises(cc.ComfyError):
        cc.check_base_url("http://remote.example:8188", allow_remote_http=False)
    assert cc.scrub_url("https://user:secret@gpu.example.com:9443/comfy?token=abc#frag") == \
        "https://gpu.example.com:9443/comfy"


def test_upload_filename_is_sanitised_and_unique(fake):
    fake.routes[("POST", "/upload/image")] = (200, {"name": "forge-abc-hero.png", "subfolder": "", "type": "input"}, {})
    client = cc.ComfyUIClient(fake.url)
    reply = client.upload_image(b"\x89PNG\r\n\x1a\nxx", "../../evil name.png")
    assert reply == {"name": "forge-abc-hero.png", "subfolder": "", "type": "input"}
    sent = fake.requests[-1]
    assert sent["headers"]["Content-Type"].startswith("multipart/form-data; boundary=")
    assert b'name="image"; filename="forge-' in sent["body"]
    assert b"evil name" not in sent["body"] and b".." not in sent["body"].split(b'filename="')[1][:80]
    assert b'name="type"\r\n\r\ninput' in sent["body"]


def test_upload_rejects_oversize_and_unsafe_extension(fake):
    fake.routes[("POST", "/upload/image")] = (200, {"name": "x.png", "subfolder": "", "type": "input"}, {})
    client = cc.ComfyUIClient(fake.url)
    with pytest.raises(cc.ComfyError) as info:
        client.upload_image(b"x" * (cc.UPLOAD_LIMIT + 1), "big.png")
    assert info.value.code == "invalid_request" and info.value.sent is False
    client.upload_image(b"\x89PNG\r\n\x1a\nxx", "noext")
    assert b"filename=\"forge-" in fake.requests[-1]["body"] and b".png\"\r\n" in fake.requests[-1]["body"]


def test_submit_sends_prompt_client_id_and_prompt_id(fake):
    fake.routes[("POST", "/prompt")] = (200, {"prompt_id": "12345678-1234-1234-1234-123456789abc", "number": 1,
                                              "node_errors": {}}, {})
    client = cc.ComfyUIClient(fake.url, token="secret-token-value")
    pid = client.submit({"1": {"class_type": "X", "inputs": {}}}, client_id="client-1",
                        prompt_id="12345678-1234-1234-1234-123456789abc")
    assert pid == "12345678-1234-1234-1234-123456789abc"
    body = json.loads(fake.requests[-1]["body"])
    assert body["client_id"] == "client-1" and body["prompt_id"] == "12345678-1234-1234-1234-123456789abc"
    assert body["prompt"]["1"]["class_type"] == "X"
    assert fake.requests[-1]["headers"]["Authorization"] == "Bearer secret-token-value"


def test_submit_error_mapping(fake):
    for status, payload, code in (
            (400, {"error": {"type": "prompt_outputs_failed_validation", "message": "Prompt outputs failed validation"},
                   "node_errors": {"1": {"errors": [{"message": "Required input is missing", "details": "prompt"}]}}},
             "invalid_request"),
            (401, {"error": "unauthorized", "message": "missing token"}, "auth"),
            (429, {"error": "rate"}, "rate_limit"),
            (503, {"error": "busy"}, "server_error")):
        fake.routes[("POST", "/prompt")] = (status, payload, {})
        client = cc.ComfyUIClient(fake.url)
        with pytest.raises(cc.ComfyError) as info:
            client.submit({}, client_id="c")
        assert info.value.code == code and info.value.sent is True
        assert f"HTTP {status}" in str(info.value)
    fake.routes[("POST", "/prompt")] = (400, {"error": {"message": "bad workflow"},
                                              "node_errors": {"7": {"errors": [{"message": "node exploded"}]}}}, {})
    with pytest.raises(cc.ComfyError) as info:
        cc.ComfyUIClient(fake.url).submit({}, client_id="c")
    assert "node 7" in str(info.value) and "node exploded" in str(info.value)


def test_connection_refused_is_not_sent_and_keeps_url_clean():
    # 一个未被监听的端口：连接立即被拒绝
    import socket
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    client = cc.ComfyUIClient(f"http://127.0.0.1:{port}")
    with pytest.raises(cc.ComfyError) as info:
        client.system_stats()
    assert info.value.code == "not_sent" and info.value.sent is False
    assert str(port) in str(info.value)


def test_history_queue_and_download(fake):
    pid = "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee"
    fake.routes[("GET", "/history/" + pid)] = (200, {pid: {"outputs": {"5": {"images": [
        {"filename": "clip_00001_.mp4", "subfolder": "forge-demo", "type": "output"}]}}, "status": {
        "status_str": "success", "completed": True}}}, {})
    fake.routes[("GET", "/history/")] = (200, {}, {})
    fake.routes[("GET", "/queue")] = (200, {"queue_running": [[1, pid, {}, {}, []]], "queue_pending": []}, {})
    fake.routes[("GET", "/view")] = (200, b"\x00\x00\x00\x18ftypmp42DATA", {"Content-Type": "video/mp4"})
    client = cc.ComfyUIClient(fake.url)
    entry = client.history(pid)
    assert entry["outputs"]["5"]["images"][0]["filename"] == "clip_00001_.mp4"
    assert client.history("missing") is None
    assert client.queue_state(pid) == "running"
    assert client.queue_state("zzz") == "absent"
    data = client.download({"filename": "clip_00001_.mp4", "subfolder": "forge-demo", "type": "output"})
    assert data.endswith(b"DATA")
    view = [r for r in fake.requests if r["path"].startswith("/view")][-1]
    assert "filename=clip_00001_.mp4" in view["path"] and "subfolder=forge-demo" in view["path"]
    with pytest.raises(cc.ComfyError) as info:
        client.download({"filename": "../secret.mp4"})
    assert info.value.code == "bad_response"


def test_redirect_is_refused_so_token_is_not_forwarded(fake):
    fake.routes[("GET", "/system_stats")] = (200, {"system": {}}, {})
    fake.redirect_to = "http://127.0.0.1:1/elsewhere"  # 任意其他主机
    fake.routes[("GET", "/view")] = (200, b"x", {})
    client = cc.ComfyUIClient(fake.url, token="tok-123456")
    with pytest.raises(cc.ComfyError) as info:
        client.download({"filename": "a.mp4"})
    assert "redirect" in str(info.value).lower()
    # 正常请求带认证头
    client.system_stats()
    assert fake.requests[-1]["headers"]["Authorization"] == "Bearer tok-123456"


def test_missing_fields_in_server_reply_are_bad_response(fake):
    fake.routes[("POST", "/upload/image")] = (200, {"type": "input"}, {})
    fake.routes[("POST", "/prompt")] = (200, {"number": 3}, {})
    fake.routes[("GET", "/system_stats")] = (200, b"not json", {})
    client = cc.ComfyUIClient(fake.url)
    with pytest.raises(cc.ComfyError) as info:
        client.upload_image(b"data", "a.png")
    assert info.value.code == "bad_response"
    with pytest.raises(cc.ComfyError) as info:
        client.submit({}, client_id="c")
    assert info.value.code == "bad_response"
    with pytest.raises(cc.ComfyError) as info:
        client.system_stats()
    assert info.value.code == "bad_response"


def test_ws_url_derivation():
    c = cc.ComfyUIClient("https://gpu.example.com:9443/comfy")
    assert cc.ws_url(c, "abc") == "wss://gpu.example.com:9443/comfy/ws?clientId=abc&number=0"
    c2 = cc.ComfyUIClient("http://127.0.0.1:8188")
    assert cc.ws_url(c2, "x y") == "ws://127.0.0.1:8188/ws?clientId=x%20y&number=0"

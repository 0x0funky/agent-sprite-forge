#!/usr/bin/env python3
"""ComfyUI HTTP 客户端：只负责与 ComfyUI 服务端通信，不包含任何工作流业务逻辑。

本模块是 ComfyUI 视频生成适配器的“传输层”：
  - 上传图片（POST /upload/image，multipart/form-data）
  - 提交 API Format 工作流（POST /prompt）
  - 查询任务状态（GET /history/{prompt_id} 与 GET /queue）
  - 下载生成结果（GET /view）
  - 读取服务信息（GET /system_stats）

仅使用 Python 标准库（urllib），支持 http 与 https 地址；本地 ComfyUI 默认 http://127.0.0.1:8188，
远程服务可通过配置中的 headers/authorization 携带认证头。所有错误统一为 ComfyError，
其中 code 沿用 media 适配层的结果码（not_sent、network、auth、invalid_request、bad_response 等），
sent 表示请求是否可能已经到达服务端（避免把已提交的任务误判为“未发送”）。

中文注释遵循项目约定：本文件不写 __pycache__、不回显服务端地址中的凭据。
"""
from __future__ import annotations

import base64
import hashlib
import http.client
import json
import mimetypes
import os
from pathlib import Path
import re
import socket
import ssl
import struct
import sys
import time
from urllib import error, parse, request
import uuid

sys.dont_write_bytecode = True  # 不在已安装的 skill 目录内留下 __pycache__

TOOL_VERSION = "1.2.2"
USER_AGENT = "agent-sprite-forge-comfyui/" + TOOL_VERSION
API_LIMIT = 32 * 1024 * 1024          # 普通 JSON 响应上限
DOWNLOAD_LIMIT = 512 * 1024 * 1024    # 视频下载上限（512 MiB）
UPLOAD_LIMIT = 64 * 1024 * 1024       # 单张参考图上传上限
IMAGE_SUFFIXES = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
                  ".webp": "image/webp"}
SAFE_NAME = re.compile(r"[^A-Za-z0-9_.-]+")


class _NoRedirect(request.HTTPRedirectHandler):
    """拒绝重定向：认证头绝不转发到另一个地址（与 generate_media.NoRedirect 同一策略）。"""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ComfyError("ComfyUI redirected the request; redirects are refused so credentials are not forwarded",
                         code="bad_response", sent=True)


class ComfyError(Exception):
    """ComfyUI 通信失败或服务端明确报错。

    code: 结果码（not_sent / network / auth / invalid_request / bad_response / server_error / execution_error）。
    sent: True 表示请求可能已经到达服务端（如提交后的网络中断），False 表示确定未发送，None 表示未知。
    """

    def __init__(self, message: str, *, code: str = "error", sent: bool | None = None):
        super().__init__(message)
        self.code, self.sent = code, sent


def _ascii(text: object) -> str:
    return str(text).encode("ascii", "backslashreplace").decode("ascii")


def scrub_url(url: str) -> str:
    """去掉 URL 中可能携带的凭据、查询串与片段，用于日志与错误信息。"""
    try:
        parts = parse.urlsplit(url)
    except ValueError:
        return "[url]"
    host = parts.hostname or ""
    port = f":{parts.port}" if parts.port else ""
    return f"{parts.scheme}://{host}{port}{parts.path}"


def check_base_url(url: object, *, allow_remote_http: bool = True) -> str:
    """校验 ComfyUI 服务地址：http(s)://host[:port][/prefix]，不带用户名密码、查询串与片段。"""
    if not isinstance(url, str) or not url.strip():
        raise ComfyError("ComfyUI server URL is empty", code="invalid_request", sent=False)
    text = url.strip().rstrip("/")
    parts = parse.urlsplit(text)
    if parts.scheme not in ("http", "https") or not parts.hostname:
        raise ComfyError("ComfyUI server URL must start with http:// or https://", code="invalid_request", sent=False)
    if parts.username or parts.password:
        raise ComfyError("ComfyUI server URL must not embed credentials; use the config auth field",
                         code="invalid_request", sent=False)
    if parts.query or parts.fragment:
        raise ComfyError("ComfyUI server URL must not have a query or fragment", code="invalid_request", sent=False)
    if parts.scheme == "http" and not allow_remote_http and parts.hostname not in ("127.0.0.1", "localhost", "::1"):
        raise ComfyError("remote ComfyUI servers need https:// in this configuration", code="invalid_request",
                         sent=False)
    return text


class ComfyUIClient:
    """一个 ComfyUI 服务端的 HTTP 客户端。无状态（除 base URL 与认证头），线程安全。"""

    def __init__(self, base_url: str, *, timeout: float = 30.0, headers: dict | None = None,
                 token: str | None = None):
        self.base_url = check_base_url(base_url)
        self.timeout = float(timeout)
        self.headers = {str(k): str(v) for k, v in (headers or {}).items()}
        if token:
            # 认证令牌只放在请求头里，绝不写入日志或 job.json
            self.headers.setdefault("Authorization", f"Bearer {token}")
        self.headers.setdefault("User-Agent", USER_AGENT)

    # ------------------------------------------------------------------ 底层请求

    def _open(self, req: request.Request, timeout: float, limit: int) -> tuple[int, dict, bytes]:
        """发送一个请求并读取响应；把各类网络错误映射为 ComfyError。"""
        try:
            with request.build_opener(_NoRedirect()).open(req, timeout=timeout) as response:
                data = response.read(limit + 1)
                return getattr(response, "status", None) or response.getcode(), dict(response.headers), data
        except error.HTTPError as exc:
            body = b""
            try:
                body = exc.read(65536)
            except (OSError, http.client.HTTPException, ValueError):
                pass
            raise self._http_error(exc.code, body, req) from None
        except error.URLError as exc:
            reason = exc.reason
            if isinstance(reason, (socket.gaierror, ConnectionRefusedError)):
                raise ComfyError(f"could not connect to ComfyUI at {scrub_url(self.base_url)} "
                                 f"({type(reason).__name__}); the request was not sent",
                                 code="not_sent", sent=False) from None
            raise ComfyError(f"ComfyUI connection failed ({type(reason).__name__}); outcome unknown",
                             code="network", sent=None) from None
        except (socket.timeout, TimeoutError):
            raise ComfyError("ComfyUI request timed out; outcome unknown", code="network", sent=None) from None
        except (OSError, http.client.HTTPException) as exc:
            raise ComfyError(f"ComfyUI connection failed after sending ({type(exc).__name__}); outcome unknown",
                             code="network", sent=None) from None

    def _http_error(self, status: int, body: bytes, req: request.Request) -> ComfyError:
        fields = self._error_fields(body)
        detail = fields.get("message") or fields.get("code") or ""
        text = f"ComfyUI HTTP {status}" + (f": {detail}" if detail else "")
        if status in (401, 403):
            code = "auth"
        elif status >= 500:
            code = "server_error"
        elif status == 429:
            code = "rate_limit"
        else:
            code = "invalid_request"
        return ComfyError(text[:300], code=code, sent=True)

    @staticmethod
    def _error_fields(body: bytes) -> dict:
        """从 ComfyUI 错误 JSON 中提取可读字段（error.message、node_errors 摘要）。"""
        found: dict = {}
        try:
            payload = json.loads(body.decode("utf-8", "replace")) if body else None
        except ValueError:
            payload = None
        if isinstance(payload, dict):
            err = payload.get("error")
            if isinstance(err, dict):
                msg = err.get("message") or err.get("details") or err.get("type")
                if isinstance(msg, str):
                    found["message"] = msg[:240]
                code = err.get("type")
                if isinstance(code, str):
                    found["code"] = code[:80]
            elif isinstance(err, str):
                found["message"] = err[:240]
            node_errors = payload.get("node_errors")
            if isinstance(node_errors, dict) and node_errors:
                first_node, first = next(iter(node_errors.items()))
                errs = first.get("errors") if isinstance(first, dict) else None
                if isinstance(errs, list) and errs and isinstance(errs[0], dict):
                    detail = errs[0].get("message") or errs[0].get("details")
                    if isinstance(detail, str):
                        found["message"] = f"{found.get('message', 'node validation failed')} "
                        found["message"] += f"(node {first_node}: {detail[:160]})"
        return found

    def _json_request(self, method: str, path: str, payload: dict | None = None, *, timeout: float | None = None,
                      body: bytes | None = None, content_type: str | None = None) -> dict:
        url = self.base_url + path
        headers = dict(self.headers)
        data = body
        if payload is not None:
            data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            headers["Content-Type"] = "application/json"
        elif content_type:
            headers["Content-Type"] = content_type
        req = request.Request(url, data=data, method=method, headers=headers)
        status, _resp_headers, raw = self._open(req, timeout or self.timeout, API_LIMIT)
        if len(raw) > API_LIMIT:
            raise ComfyError("ComfyUI response exceeds the 32 MiB limit", code="bad_response", sent=True)
        if not raw:
            return {}
        try:
            result = json.loads(raw.decode("utf-8-sig"))
        except (ValueError, UnicodeDecodeError):
            raise ComfyError("ComfyUI returned invalid JSON", code="bad_response", sent=True) from None
        if not isinstance(result, dict):
            raise ComfyError("ComfyUI returned an unexpected JSON shape", code="bad_response", sent=True)
        return result

    # ------------------------------------------------------------------ 公共接口

    def system_stats(self, timeout: float | None = None) -> dict:
        return self._json_request("GET", "/system_stats", timeout=timeout)

    def upload_image(self, data: bytes, filename: str, *, overwrite: bool = False,
                     subfolder: str = "", timeout: float | None = None) -> dict:
        """上传一张参考图到 ComfyUI input 目录，返回服务端的 {name, subfolder, type}。

        文件名会被清洗为只含字母数字与 _.- 的安全名字，并加唯一前缀避免多任务互相覆盖。
        """
        if len(data) > UPLOAD_LIMIT:
            raise ComfyError("reference image exceeds the 20 MiB upload limit", code="invalid_request", sent=False)
        safe = SAFE_NAME.sub("_", Path(filename).name) or "image.png"
        if not Path(safe).suffix or Path(safe).suffix.lower() not in IMAGE_SUFFIXES:
            safe += ".png"
        unique = f"forge-{uuid.uuid4().hex[:12]}-{safe}"
        mime = IMAGE_SUFFIXES[Path(unique).suffix.lower()]
        boundary = "forge-" + uuid.uuid4().hex
        parts: list[bytes] = []
        for name, value in (("type", "input"), ("subfolder", subfolder), ("overwrite", "true" if overwrite else "false")):
            parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"\r\n\r\n{value}\r\n'.encode())
        parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="image"; filename="{unique}"\r\n'
                     f"Content-Type: {mime}\r\n\r\n".encode())
        parts.append(data)
        parts.append(b"\r\n")
        parts.append(f"--{boundary}--\r\n".encode())
        body = b"".join(parts)
        result = self._json_request("POST", "/upload/image", body=body,
                                    content_type="multipart/form-data; boundary=" + boundary,
                                    timeout=timeout or max(self.timeout, 60.0))
        name = result.get("name")
        if not isinstance(name, str) or not name:
            raise ComfyError("ComfyUI upload response has no file name", code="bad_response", sent=True)
        return {"name": name, "subfolder": str(result.get("subfolder") or subfolder),
                "type": str(result.get("type") or "input")}

    def submit(self, workflow: dict, *, client_id: str, prompt_id: str | None = None,
               timeout: float | None = None) -> str:
        """提交 API Format 工作流，返回 prompt_id。调用方应在提交前生成并持久化 prompt_id，
        以便中断后仅凭该 id 轮询 /history 而不是重新提交。"""
        payload: dict = {"prompt": workflow, "client_id": client_id}
        if prompt_id:
            payload["prompt_id"] = prompt_id
        result = self._json_request("POST", "/prompt", payload, timeout=timeout or max(self.timeout, 60.0))
        returned = result.get("prompt_id")
        if not isinstance(returned, str) or not returned:
            raise ComfyError("ComfyUI /prompt response has no prompt_id", code="bad_response", sent=True)
        if prompt_id and returned != prompt_id:
            # 服务端支持客户端指定 prompt_id；若被改写则仍以服务端返回值为准并记录
            return returned
        return returned

    def history(self, prompt_id: str, timeout: float | None = None) -> dict | None:
        """查询 /history/{prompt_id}；没有记录时返回 None。"""
        result = self._json_request("GET", "/history/" + parse.quote(prompt_id, safe=""),
                                    timeout=timeout or self.timeout)
        entry = result.get(prompt_id)
        return entry if isinstance(entry, dict) else None

    def queue(self, timeout: float | None = None) -> dict:
        """查询 /queue，返回 {queue_running, queue_pending}。"""
        result = self._json_request("GET", "/queue", timeout=timeout or self.timeout)
        return {"queue_running": result.get("queue_running") or [],
                "queue_pending": result.get("queue_pending") or []}

    def queue_state(self, prompt_id: str, timeout: float | None = None) -> str:
        """任务在队列中的位置：running、pending 或 absent。"""
        info = self.queue(timeout=timeout)
        for item in info["queue_running"]:
            if _queue_item_id(item) == prompt_id:
                return "running"
        for item in info["queue_pending"]:
            if _queue_item_id(item) == prompt_id:
                return "pending"
        return "absent"

    def download(self, file_ref: dict, *, timeout: float | None = None) -> bytes:
        """按历史记录中的 {filename, subfolder, type} 通过 /view 下载结果文件。"""
        filename = file_ref.get("filename")
        if not isinstance(filename, str) or not filename or "/" in filename or "\\" in filename or ".." in filename:
            raise ComfyError("ComfyUI output has no safe file name", code="bad_response", sent=True)
        query = parse.urlencode({"filename": filename,
                                 "subfolder": str(file_ref.get("subfolder") or ""),
                                 "type": str(file_ref.get("type") or "output")})
        url = self.base_url + "/view?" + query
        req = request.Request(url, method="GET", headers=dict(self.headers))
        try:
            _status, _headers, data = self._open(req, timeout or max(self.timeout, 120.0), DOWNLOAD_LIMIT)
        except ComfyError:
            raise
        if len(data) > DOWNLOAD_LIMIT:
            raise ComfyError("ComfyUI media exceeds the 512 MiB download limit", code="bad_response", sent=True)
        return data


class WebSocketStream:
    """最小化的标准库 WebSocket 客户端（RFC 6455）：连接 ComfyUI /ws，逐条读取 JSON 事件。

    只实现客户端必需部分：握手、服务端文本帧、ping/pong、close 与分片帧重组；
    不发送应用消息（ComfyUI 只向客户端推送状态）。任何异常由调用方回退到 HTTP 轮询。
    """

    def __init__(self, url: str, *, headers: dict | None = None, timeout: float = 10.0):
        parts = parse.urlsplit(url)
        if parts.scheme not in ("ws", "wss") or not parts.hostname:
            raise ComfyError("WebSocket URL must start with ws:// or wss://", code="invalid_request", sent=False)
        self.host = parts.hostname
        self.port = parts.port or (443 if parts.scheme == "wss" else 80)
        self.path = (parts.path or "/") + (("?" + parts.query) if parts.query else "")
        self.timeout = timeout
        self.sock: socket.socket | None = None
        self._buffer = b""
        self._connect(parts.scheme == "wss", headers or {})

    def _connect(self, tls: bool, extra_headers: dict) -> None:
        raw = socket.create_connection((self.host, self.port), timeout=self.timeout)
        if tls:
            context = ssl.create_default_context()
            raw = context.wrap_socket(raw, server_hostname=self.host)
        key = base64.b64encode(os.urandom(16)).decode("ascii")
        lines = [f"GET {self.path} HTTP/1.1", f"Host: {self.host}:{self.port}", "Upgrade: websocket",
                 "Connection: Upgrade", f"Sec-WebSocket-Key: {key}", "Sec-WebSocket-Version: 13"]
        for name, value in extra_headers.items():
            if name.lower() in ("user-agent", "host", "connection", "upgrade", "sec-websocket-key",
                                "sec-websocket-version", "content-type"):
                continue
            lines.append(f"{name}: {value}")
        raw.sendall(("\r\n".join(lines) + "\r\n\r\n").encode("utf-8"))
        response = b""
        while b"\r\n\r\n" not in response:
            chunk = raw.recv(4096)
            if not chunk:
                raw.close()
                raise ComfyError("WebSocket handshake closed by server", code="network", sent=None)
            response += chunk
        head, _, rest = response.partition(b"\r\n\r\n")
        status_line = head.split(b"\r\n", 1)[0].decode("latin-1", "replace")
        if " 101 " not in status_line + " ":
            raw.close()
            raise ComfyError(f"WebSocket upgrade refused ({status_line[:60]})", code="network", sent=None)
        expected = base64.b64encode(hashlib.sha1((key + "258EAFA5-E914-47DA-95CA-C5AB0DC85B11")
                                                 .encode("ascii")).digest()).decode("ascii")
        if f"sec-websocket-accept: {expected}".lower() not in head.decode("latin-1", "replace").lower():
            raw.close()
            raise ComfyError("WebSocket handshake answer is invalid", code="network", sent=None)
        self.sock = raw
        self._buffer = rest

    def _recv_exact(self, count: int) -> bytes:
        while len(self._buffer) < count:
            assert self.sock is not None
            chunk = self.sock.recv(max(4096, count - len(self._buffer)))
            if not chunk:
                raise ComfyError("WebSocket closed", code="network", sent=None)
            self._buffer += chunk
        data, self._buffer = self._buffer[:count], self._buffer[count:]
        return data

    def _send_control(self, opcode: int, payload: bytes) -> None:
        """客户端发送掩码控制帧（pong/close）。"""
        if self.sock is None:
            return
        mask = os.urandom(4)
        masked = bytes(byte ^ mask[i % 4] for i, byte in enumerate(payload))
        header = bytes([0x80 | opcode])
        length = len(payload)
        if length < 126:
            header += bytes([0x80 | length])
        elif length < 65536:
            header += bytes([0x80 | 126]) + struct.pack(">H", length)
        else:
            header += bytes([0x80 | 127]) + struct.pack(">Q", length)
        try:
            self.sock.sendall(header + mask + masked)
        except OSError:
            pass

    def recv(self, timeout: float) -> str | None:
        """读取下一条文本消息；超时返回 None；连接关闭抛出 ComfyError。"""
        if self.sock is None:
            raise ComfyError("WebSocket is closed", code="network", sent=None)
        self.sock.settimeout(max(0.05, timeout))
        parts: list[bytes] = []
        while True:
            first, second = self._recv_exact(2)
            fin = bool(first & 0x80)
            opcode = first & 0x0F
            masked = bool(second & 0x80)
            length = second & 0x7F
            if length == 126:
                length = struct.unpack(">H", self._recv_exact(2))[0]
            elif length == 127:
                length = struct.unpack(">Q", self._recv_exact(8))[0]
            if length > 16 * 1024 * 1024:
                raise ComfyError("WebSocket frame too large", code="bad_response", sent=None)
            mask = self._recv_exact(4) if masked else None
            payload = self._recv_exact(length)
            if mask:
                payload = bytes(byte ^ mask[i % 4] for i, byte in enumerate(payload))
            if opcode == 0x9:  # ping -> pong
                self._send_control(0xA, payload)
                continue
            if opcode == 0xA:  # pong
                continue
            if opcode == 0x8:  # close
                self.close()
                raise ComfyError("WebSocket closed by server", code="network", sent=None)
            if opcode in (0x1, 0x2, 0x0):
                parts.append(payload)
                if fin:
                    return b"".join(parts).decode("utf-8", "replace")

    def close(self) -> None:
        if self.sock is not None:
            self._send_control(0x8, b"")
            try:
                self.sock.close()
            except OSError:
                pass
            self.sock = None

    def __enter__(self) -> "WebSocketStream":
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()


def ws_url(client: "ComfyUIClient", client_id: str) -> str:
    """由 HTTP 客户端地址推导 /ws?clientId=... 的 WebSocket 地址。"""
    base = client.base_url
    if base.startswith("https://"):
        base = "wss://" + base[len("https://"):]
    elif base.startswith("http://"):
        base = "ws://" + base[len("http://"):]
    return base + "/ws?clientId=" + parse.quote(client_id, safe="") + "&number=0"


def _queue_item_id(item: object) -> str | None:
    """队列条目为 [number, prompt_id, prompt, extra_data, outputs]，取出 prompt_id。"""
    if isinstance(item, (list, tuple)) and len(item) > 1 and isinstance(item[1], str):
        return item[1]
    if isinstance(item, dict):
        value = item.get("prompt_id") or item.get("id")
        return value if isinstance(value, str) else None
    return None


def file_mime(path: str | Path) -> str:
    return IMAGE_SUFFIXES.get(Path(path).suffix.lower()) or mimetypes.guess_type(str(path))[0] or "image/png"

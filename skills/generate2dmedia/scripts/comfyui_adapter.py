#!/usr/bin/env python3
"""ComfyUI video generation adapter (CLI layer) speaking the Agent Sprite Forge media CLI protocol.

  comfyui_adapter.py video --prompt-file P --reference FIRST.png [--last-frame LAST.png]
                           [--negative-prompt-file N] [--duration 6] [--resolution 720p]
                           --out-dir NEW [--seed N] [--config FILE] [--model PROFILE]
                           [--url URL] [--workflow FILE] [--provider-option constants.NODE.FIELD=VALUE]
                           [--project-dir DIR] [--purpose TEXT] [--timeout S]
                           [--poll-interval S] [--poll-mode auto|ws|poll] [--dry-run]
  comfyui_adapter.py resume --job <out-dir>/job.json [--timeout S] [--poll-interval S]
  comfyui_adapter.py doctor [--config FILE] [--json]
  comfyui_adapter.py run-jobs jobs.json [--execute]

No --execute flag is needed: a local or self-hosted ComfyUI has no per-call billing.
Configuration lives in the user config file's "comfyui" section (or --config / FORGE_COMFYUI_CONFIG);
workflow node ids and input fields come from the "bindings" map, never hardcoded.
Each job folder holds prompt.txt, job.json (media job_v2), workflow.json (mapped), generated.mp4
(audio removed) and provider-download.mp4. Identical requests are never submitted twice unless
--allow-duplicate is given; a timed-out job continues with resume or the same command.
Exit codes: 0 ok, 1 error (one error: line), 2 usage, 3 no ComfyUI config (no-route), 130 Ctrl+C.
Chinese implementation notes live in comments beside each function.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import random
import re
import shutil
import socket
import sys
import time
import uuid

sys.dont_write_bytecode = True  # 不在已安装的 skill 目录内留下 __pycache__

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import comfyui_client as client  # noqa: E402
import comfyui_config as config  # noqa: E402
import comfyui_workflow as workflow_mod  # noqa: E402
import media_ledger  # noqa: E402
import media_mp4  # noqa: E402
import media_providers  # noqa: E402

ROUTE = "comfyui"
TOOL = "comfyui_adapter/" + media_ledger.FORGE_PACKAGE_VERSION
PROVIDER = "comfyui"
NO_ROUTE_EXIT = 3
EXIT_PUBLISHED_FAIL = 4
UUID_RE = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")
PROMPT_LIMIT = 30000
CLIP_NAME = "generated.mp4"
RAW_NAME = "provider-download.mp4"
TERMINAL_FAILED = ("failed", "expired")
UNSETTLED = frozenset(("done", "reserved", "pending", "pending_timeout", "downloading", "interrupted",
                       "submit_unknown", "submitting"))
# 这些失败可以继续轮询/由用户处理；其余为终态
CONTINUE_BATCH_CODES = frozenset({"ok", "duplicate", "pending_timeout", "interrupted", "reused"})


# --------------------------------------------------------------------------- 基础工具

def _now() -> str:
    moment = datetime.now(timezone.utc)
    return moment.strftime("%Y-%m-%dT%H:%M:%S.") + f"{moment.microsecond // 1000:03d}Z"


def _ascii(text: object) -> str:
    return str(text).encode("ascii", "backslashreplace").decode("ascii")


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _portable(path: Path, base: Path) -> str:
    """相对 base 的 POSIX 路径；不在其下时返回绝对路径（job.json 的 artifact 等字段在 out-dir 内是相对名）。"""
    path, base = Path(path).resolve(), Path(base).resolve()
    try:
        return path.relative_to(base).as_posix()
    except ValueError:
        return path.as_posix()


def _redact(text: object, secrets: list[str] | tuple[str, ...]) -> str:
    value = str(text)
    for secret in secrets:
        if secret and len(secret) >= 4:
            value = value.replace(secret, "[redacted]")
    return value


def _scrub(text: object, secrets: list[str] | tuple[str, ...] = (), limit: int = 300) -> str:
    """错误/提示文本的脱敏与截断：去掉 token、Authorization 头与查询串。"""
    value = _redact(str(text), secrets)
    value = re.sub(r"(?i)\b(?:https?|wss?)://\S+", "[url]", value)
    value = re.sub(r"(?i)\bbearer\s+\S+", "Bearer [redacted]", value)
    value = "".join(ch if ch.isprintable() else " " for ch in value)
    return " ".join(value.split())[:limit]


def _emit(result: dict) -> None:
    print(json.dumps(result, ensure_ascii=True, separators=(",", ":")))


def _error(message: object, secrets: list[str] | tuple[str, ...] = ()) -> None:
    print("error: " + _ascii(_scrub(message, secrets, 2000)), file=sys.stderr)


def _write_json(path: Path, data: dict, secrets: list[str] | tuple[str, ...] = ()) -> None:
    """原子写入 JSON（先写临时文件再替换），内容经过脱敏。"""
    tmp = path.with_name(path.name + ".tmp")
    text = _redact(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False), secrets) + "\n"
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


def _read_json(path: Path) -> dict:
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    except FileNotFoundError:
        raise AdapterError(f"no job record at {Path(path).name}") from None
    except (OSError, ValueError):
        raise AdapterError(f"{Path(path).name} is not valid JSON") from None
    if not isinstance(data, dict):
        raise AdapterError(f"{Path(path).name} is not a job record")
    return data


class AdapterError(Exception):
    """适配层的失败：code 为结果码（与 media 适配层一致），message 为用户可读英文消息。"""

    def __init__(self, message: str, *, code: str = "error", sent: bool | None = None):
        super().__init__(message)
        self.code, self.sent = code, sent


class NoRoute(Exception):
    """没有可用的 ComfyUI 配置（按协议输出 no-route 并退出 3）。"""

    def __init__(self, message: str, skipped: list[str] | None = None):
        super().__init__(message)
        self.skipped = skipped or []


# --------------------------------------------------------------------------- 图片输入

MIME_MAGIC = ((b"\x89PNG\r\n\x1a\n", "PNG", "image/png"), (b"\xff\xd8\xff", "JPEG", "image/jpeg"))


def inspect_image(path: Path, *, label: str) -> tuple[dict, bytes]:
    """读取并校验参考图（PNG/JPEG/WebP）：返回 (元数据含 sha256/size/mime, 字节)。"""
    try:
        if not path.is_file():
            raise AdapterError(f"the {label} {path.name} does not exist", code="invalid_input", sent=False)
        if path.stat().st_size > 20 * 1024 * 1024:
            raise AdapterError(f"the {label} exceeds the 20 MiB upload limit", code="invalid_input", sent=False)
        data = path.read_bytes()
    except OSError as exc:
        raise AdapterError(f"cannot read the {label} ({type(exc).__name__})", code="invalid_input", sent=False) from None
    mime = None
    for magic, _fmt, kind in MIME_MAGIC:
        if data.startswith(magic):
            mime = kind
            break
    if mime is None and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        mime = "image/webp"
    if mime is None:
        raise AdapterError(f"the {label} must be a PNG, JPEG or WebP image", code="invalid_input", sent=False)
    size = None
    try:
        from PIL import Image  # noqa: PLC0415  （Pillow 是 generate2dmedia 的依赖）
        import io
        with Image.open(io.BytesIO(data)) as image:
            size = list(image.size)
            image.verify()
    except ImportError:
        pass
    except Exception:  # noqa: BLE001
        raise AdapterError(f"the {label} {path.name} does not decode as an image", code="invalid_input",
                           sent=False) from None
    return ({"path": str(path), "sha256": _sha256(data), "bytes": len(data), "mime": mime, "size": size}, data)


def parse_provider_options(items: list[str] | None) -> dict:
    """--provider-option KEY=VALUE：值为可解析的 JSON 时按 JSON 解释，否则按字符串。"""
    options: dict = {}
    for item in items or []:
        key, sep, raw = str(item).partition("=")
        key = key.strip()
        if not sep or not media_providers.OPTION_KEY.fullmatch(key):
            raise AdapterError(f"--provider-option needs KEY=VALUE with a letter-and-digit key (got {key[:40]!r})",
                               code="invalid_input", sent=False)
        try:
            value = json.loads(raw)
        except ValueError:
            value = raw
        options[key] = value
    return options


# --------------------------------------------------------------------------- 指纹与结算

def build_fingerprint(identity: dict, reference_hashes: list[str]) -> str:
    """与 media_ledger.fingerprint 同一算法：请求身份 + 有序参考图/尾帧哈希。"""
    return media_ledger.fingerprint(identity, reference_hashes)


def estimate_cost() -> dict:
    """本地 ComfyUI 没有按次计费：估算为 0 USD，不计入付费请求。"""
    return {"usd": 0.0, "currency": "USD", "basis": "local or self-hosted ComfyUI: no per-call price; 0 USD estimated",
            "pricesVersion": "n/a", "items": []}


def _ledger_lines(project: Path) -> list[dict]:
    """读取 .forge/ledger.jsonl 中的 comfyui 任务行（只读，容忍损坏行）。"""
    path = project / ".forge" / "ledger.jsonl"
    try:
        lines = path.read_text(encoding="utf-8-sig").splitlines()
    except FileNotFoundError:
        return []
    out = []
    for raw in lines:
        try:
            line = json.loads(raw)
        except ValueError:
            continue
        if isinstance(line, dict) and line.get("provider") == PROVIDER and isinstance(line.get("reservationId"), str):
            out.append(line)
    return out


def find_prior(project: Path, fingerprint: str) -> dict | None:
    """查询该指纹最近一次未终态或已完成的 comfyui 任务（用于避免重复提交）。"""
    states: dict[str, dict] = {}
    for line in _ledger_lines(project):
        rid = line["reservationId"]
        previous = states.get(rid, {})
        states[rid] = {**previous, **line}
    for state in reversed(list(states.values())):
        if state.get("fingerprint") == fingerprint and state.get("status") in (
                "reserved", "done", "unknown") and state.get("provider") == PROVIDER:
            return state
    return None


def _ledger(project: Path) -> media_ledger.Ledger:
    return media_ledger.Ledger(project)


def _reserve(project: Path, job: dict, out_dir: Path, args: argparse.Namespace) -> tuple[str | None, dict | None]:
    """在账本登记 comfyui 任务（quota 语义：不占付费额度）。返回 (reservationId, 已存在的同指纹任务)。

    注意：media_ledger 的路由枚举不含 comfyui，因此这里直接追加符合 ledger_line_v1 的行；
    同时保留 caps（--max-calls）检查。
    """
    ledger = _ledger(project)
    fingerprint = job["fingerprint"]
    with ledger._locked():
        states = ledger.entries()
        # 找到最近一个同指纹任务
        prior = None
        for state in reversed(list(states.values())):
            if state.get("fingerprint") == fingerprint and state.get("provider") == PROVIDER \
                    and state.get("route") == ROUTE and state.get("status") in (
                        "done", "failed", "reserved", "unknown", "pending", "downloading", "pending_timeout",
                        "interrupted"):
                prior = state
                break
        try:
            ledger.check_caps(getattr(args, "budget_usd", None), getattr(args, "max_calls", None), next_usd=0.0,
                              quota_call=True, states=states)
        except media_ledger.CapExceeded as exc:
            raise AdapterError(f"{exc}; nothing was sent", code="cap", sent=False) from None
        except media_ledger.LedgerError as exc:
            raise AdapterError(f"{exc}; nothing was sent", code="ledger", sent=False) from None
        if prior is not None and not getattr(args, "allow_duplicate", False):
            return None, prior
        rid = uuid.uuid4().hex
        line = {"ts": media_ledger.utc_timestamp(), "reservationId": rid, "status": "reserved",
                "jobDir": media_ledger.published_dir(_portable(out_dir, project)), "fingerprint": fingerprint,
                "provider": PROVIDER, "model": job["requestedModel"], "kind": job["kind"], "route": ROUTE,
                "reservedUsd": 0.0, "quotaCall": False}
        ledger._append(line)
        return rid, None


def _commit(project: Path, reservation_id: str | None, *, status: str, job_id: str | None = None,
            sha256: str | None = None) -> None:
    """把任务结果写入账本（追加行，最后一行生效）。"""
    if not reservation_id:
        return
    try:
        ledger = _ledger(project)
        with ledger._locked():
            state = ledger.entries().get(reservation_id)
            if state is None:
                return
            line = {k: state[k] for k in media_ledger.LINE_KEYS if k in state and k != "actualUsd"}
            line.update(ts=media_ledger.utc_timestamp(), status=status)
            if job_id and media_ledger.JOB_ID.fullmatch(job_id):
                line["jobId"] = job_id
            if sha256 and media_ledger.SHA256.fullmatch(sha256):
                line["sha256"] = sha256
            ledger._append(line)
    except (OSError, ValueError, media_ledger.LedgerError):
        pass  # 账本写入失败不应掩盖任务本身的错误；job.json 仍有记录


# --------------------------------------------------------------------------- 输出发布

def _validate_video(content: bytes) -> str:
    """校验返回的字节是 MP4/WebM 容器，返回扩展名。"""
    if len(content) < 12:
        raise AdapterError("downloaded video is too small to be a valid container", code="bad_response")
    if content[4:8] == b"ftyp":
        return ".mp4"
    if content[:4] == b"\x1a\x45\xdf\xa3":  # EBML (WebM/MKV)
        return ".webm"
    raise AdapterError("downloaded file is not an MP4 or WebM video container", code="bad_response")


def publish_video(out_dir: Path, data: bytes, job: dict) -> dict:
    """把下载的视频写入 out_dir：先去音轨（与 generate_media 一致），再原子发布 generated.mp4。

    ComfyUI 的 SaveVideo 输出可能带音轨（例如 MiniMax H3），本地不需要音轨，保留原始下载为
    provider-download.mp4。若结果是 WebM/MKV 而不带音轨移除能力，则原样发布；扩展名按容器保持 .mp4。
    """
    suffix = _validate_video(data)
    original_sha = _sha256(data)
    published = data
    audio = {"rawSha256": original_sha, "rawBytes": len(data), "removed": 0, "method": None}
    if suffix == ".mp4":
        try:
            silent, info = media_mp4.remove_audio(data)
            audio = {**audio, **info, "method": "mp4-boxes" if info.get("removed") else info.get("method")}
            published = silent
        except Exception as exc:  # noqa: BLE001
            audio["reason"] = f"audio removal failed ({type(exc).__name__}); original bytes published"
    elif suffix != ".mp4":
        raise AdapterError("ComfyUI returned a WebM/MKV container; this adapter publishes MP4 only "
                           "(configure SaveVideo format to mp4 or 'auto' with an mp4 codec)", code="bad_response")
    job["audio"] = audio
    final = out_dir / CLIP_NAME
    sha = _sha256(published)
    if final.exists():
        if _sha256(final.read_bytes()) == sha:
            return job["artifact"]
        raise AdapterError("artifact already exists and cannot be replaced", code="artifact_write")
    tmp = out_dir / (".artifact-" + uuid.uuid4().hex + ".partial")
    with open(tmp, "xb") as handle:
        handle.write(published)
        handle.flush()
        os.fsync(handle.fileno())
    try:
        os.link(tmp, final)
    except FileExistsError:
        if _sha256(final.read_bytes()) != sha:
            tmp.unlink(missing_ok=True)
            raise AdapterError("concurrent artifact publication conflict", code="artifact_write") from None
    except OSError:
        # 不支持硬链接的卷：改用独占创建
        try:
            with open(final, "xb") as handle:
                handle.write(published)
                handle.flush()
        except FileExistsError:
            if _sha256(final.read_bytes()) != sha:
                raise AdapterError("artifact already exists and cannot be replaced", code="artifact_write") from None
    tmp.unlink(missing_ok=True)
    if _sha256(final.read_bytes()) != sha:
        final.unlink(missing_ok=True)
        raise AdapterError("published artifact failed sha256 verification", code="artifact_write")
    # 保留原始下载（含音轨）以便追溯
    if published != data:
        raw = out_dir / RAW_NAME
        if not raw.exists():
            tmp_raw = out_dir / (".raw-" + uuid.uuid4().hex + ".partial")
            tmp_raw.write_bytes(data)
            os.replace(tmp_raw, raw)
            job["audio"]["raw"] = {"path": RAW_NAME, "sha256": original_sha, "bytes": len(data)}
    artifact = {"path": CLIP_NAME, "sha256": sha, "bytes": len(published),
                "validation": "container header only; run video2dsprite for decode and motion QA"}
    job["artifact"] = artifact
    return artifact


# --------------------------------------------------------------------------- 提交与等待

class ComfyRun:
    """一个任务的 job.json 读写与状态流转；所有保存都会脱敏并原子写入。"""

    def __init__(self, out_dir: Path, job: dict, secrets: list[str] | tuple[str, ...] = (),
                 project: Path | None = None):
        self.out_dir = Path(out_dir)
        self.path = self.out_dir / "job.json"
        self.job = job
        self.secrets = list(secrets)
        self.project = Path(project) if project is not None else None

    def save(self) -> None:
        self.job["updatedAt"] = _now()
        _write_json(self.path, self.job, self.secrets)

    def finish(self) -> None:
        for stale in ("error", "errorType"):
            self.job.pop(stale, None)
        self.job["status"] = "done"
        receipt = self.job.get("receipt")
        if isinstance(receipt, dict):
            now = _now()
            receipt["completedAt"] = receipt.get("completedAt") or now
            receipt["outcomeCode"] = "ok"
            if receipt.get("submittedAt"):
                receipt["wallMs"] = _ms_between(receipt["submittedAt"], datetime.now(timezone.utc))
        ledger = self.job.get("ledger")
        if isinstance(ledger, dict):
            ledger["status"] = "done"
        self.save()
        _commit(self.project or Path("."), (ledger or {}).get("reservationId") if isinstance(ledger, dict) else None,
                status="done", job_id=self.job.get("requestId"), sha256=(self.job.get("artifact") or {}).get("sha256"))

    def fail(self, exc: BaseException) -> None:
        """按 media job_v2 语义记录失败：提交前失败 not_sent；提交后未知 submit_unknown；终态失败 failed。"""
        job = self.job
        if isinstance(exc, AdapterError):
            code, sent = exc.code, exc.sent
        elif isinstance(exc, client.ComfyError):
            code, sent = exc.code, exc.sent
        else:
            code, sent = "error", None
        job["errorType"] = type(exc).__name__
        status = job.get("status")
        outcome: str | None
        if status == "submitting":
            if sent is False:
                job["status"], outcome = "not_sent", "not_sent"
            elif code in ("execution_error", "invalid_request", "auth", "failed"):
                job["status"], outcome = "failed", "failed"
            else:  # 提交过程中连接中断：任务可能已到达服务端
                job["status"], outcome = "submit_unknown", "unknown"
        elif status == "pending_timeout":
            outcome = None
        elif status in TERMINAL_FAILED:
            outcome = "failed"
        elif status == "done":
            outcome = "done"
        else:  # pending / downloading / interrupted
            if code == "execution_error" or status == "failed":
                job["status"], outcome = "failed", "failed"
            elif sent is False:
                job["status"], outcome = "failed", "failed"
            else:
                job["status"], outcome = "interrupted", None
        receipt = job.get("receipt")
        if isinstance(receipt, dict):
            receipt["outcomeCode"] = code
        ledger = job.get("ledger")
        if isinstance(ledger, dict) and outcome is not None:
            ledger["status"] = outcome
        self.save()
        if isinstance(ledger, dict) and outcome is not None:
            _commit(self.project or Path("."), ledger.get("reservationId"), status=outcome,
                    job_id=job.get("requestId"), sha256=(job.get("artifact") or {}).get("sha256"))


def _ms_between(start_iso: str, end: datetime) -> int | None:
    try:
        start = datetime.fromisoformat(start_iso.replace("Z", "+00:00"))
    except (AttributeError, ValueError):
        return None
    return max(0, round((end - start).total_seconds() * 1000))


def build_client(cfg: dict, *, url: str | None = None, timeout: float | None = None) -> client.ComfyUIClient:
    """按配置构造 HTTP 客户端（带认证头与超时）。"""
    server = url or cfg.get("url")
    if not server:
        raise NoRoute("ComfyUI server URL is not configured")
    try:
        return client.ComfyUIClient(server, timeout=timeout or cfg.get("httpTimeout", 30.0),
                                    headers=cfg.get("clientHeaders") or {})
    except client.ComfyError as exc:
        raise AdapterError(str(exc), code=exc.code, sent=False) from None


def prepare_job(args: argparse.Namespace, cfg: dict, run_out: Path, project: Path) -> tuple[dict, dict, bytes | None, bytes | None]:
    """准备阶段（不发网络请求）：读提示词/图片/工作流，应用映射，生成 job 记录与指纹。"""
    # 提示词
    prompt_path = Path(args.prompt_file)
    if not prompt_path.is_file():
        raise AdapterError(f"the prompt file {prompt_path.name} does not exist", code="invalid_input", sent=False)
    try:
        prompt = prompt_path.read_text(encoding="utf-8-sig").strip()
    except (OSError, UnicodeDecodeError):
        raise AdapterError(f"cannot read the prompt file {prompt_path.name} as UTF-8", code="invalid_input",
                           sent=False) from None
    if not prompt or len(prompt) > PROMPT_LIMIT:
        raise AdapterError("Prompt must contain 1..30000 characters", code="invalid_input", sent=False)

    # 负向提示词：--negative-prompt-file > 配置 negativePrompt
    negative = cfg.get("negativePrompt") or ""
    neg_file = getattr(args, "negative_prompt_file", None)
    if neg_file:
        neg_path = Path(neg_file)
        if not neg_path.is_file():
            raise AdapterError(f"the negative prompt file {neg_path.name} does not exist", code="invalid_input",
                               sent=False)
        negative = neg_path.read_text(encoding="utf-8-sig").strip()

    # 图片
    ref_path = Path(args.reference)
    ref_meta, ref_data = inspect_image(ref_path, label="reference image")
    last_meta = last_data = None
    if getattr(args, "last_frame", None):
        last_meta, last_data = inspect_image(Path(args.last_frame), label="last frame")
        if ref_meta.get("size") and last_meta.get("size") and ref_meta["size"] != last_meta["size"]:
            # 首尾帧尺寸不同：ComfyUI 节点会自行缩放，这里仅作提示，仍可提交
            pass

    # 工作流
    if cfg.get("workflowPath") is None:
        raise AdapterError("no ComfyUI workflow configured; set comfyui.workflow in the config or pass --workflow",
                           code="invalid_input", sent=False)
    wf_path = Path(cfg["workflowPath"])
    if not wf_path.is_file():
        raise AdapterError(f"the ComfyUI workflow {wf_path.name} does not exist", code="invalid_input", sent=False)
    try:
        raw_workflow, workflow_sha = workflow_mod.load_workflow(wf_path)
    except workflow_mod.WorkflowError as exc:
        raise AdapterError(str(exc), code="invalid_input", sent=False) from None
    bindings_cfg = cfg.get("bindings")
    if bindings_cfg is None:
        raise AdapterError("no ComfyUI bindings configured; add a 'bindings' object under comfyui "
                           "(nodes and input fields for prompt, seed, duration, resolution, first_frame)",
                           code="invalid_input", sent=False)
    try:
        bindings = workflow_mod.normalize_bindings(bindings_cfg)
        options = parse_provider_options(getattr(args, "provider_option", None))
        # --provider-option 可用于覆盖常量（constants.<node>.<input>=value）与种子等
        bindings = _apply_provider_options(bindings, options)
        reference_size = tuple(ref_meta.get("size") or (1024, 1024))
        seed = getattr(args, "seed", None)
        mapped, report = workflow_mod.apply_workflow(
            raw_workflow, bindings, prompt=prompt, negative_prompt=negative, seed=seed,
            duration=float(args.duration), resolution=args.resolution, reference_size=reference_size,
            first_frame_name="__FIRST_FRAME__", last_frame_name="__LAST_FRAME__" if last_data else None)
    except workflow_mod.WorkflowError as exc:
        raise AdapterError(str(exc), code="invalid_input", sent=False) from None
    except AdapterError:
        raise

    # 指纹：服务地址（无凭据）+ 工作流 sha256 + 配置名 + 时长/分辨率 + 方案（seed 固定时纳入）+ 提示词/输入哈希
    server = cfg.get("url") or ""
    identity = {
        "provider": PROVIDER, "kind": "video", "route": ROUTE,
        "requestedModel": cfg.get("profile") or (Path(cfg["workflowPath"]).stem if cfg.get("workflowPath")
                                                  else "comfyui"),
        "options": {"endpoint": (client.scrub_url(server) + "/prompt") if server else "", "workflowSha256": workflow_sha,
                    "duration": float(args.duration), "resolution": args.resolution,
                    "seed": report.get("seed") if report.get("seedSource") == "given" else None,
                    "negative": _sha256(negative.encode("utf-8"))[:16] if negative else None},
        "promptSha256": _sha256(prompt.encode("utf-8")),
    }
    hashes = [ref_meta["sha256"]] + ([last_meta["sha256"]] if last_meta else [])
    fingerprint = build_fingerprint(identity, hashes)
    estimate = estimate_cost()
    job = {
        "schemaVersion": 2, "provider": PROVIDER, "kind": "video", "route": ROUTE,
        "comfyMode": "local", "requestedModel": identity["requestedModel"],
        "options": identity["options"], "promptSha256": identity["promptSha256"],
        "references": [{"sha256": m["sha256"], "bytes": m["bytes"], "size": m.get("size")} for m in [ref_meta]],
        "lastFrame": {"sha256": last_meta["sha256"], "bytes": last_meta["bytes"], "size": last_meta.get("size")}
        if last_meta else None,
        "fingerprint": fingerprint, "estimate": estimate, "execution": "execute" if not args.dry_run else "dry-run",
        "comfyServer": client.scrub_url(server) if server else None,
        **({"apiBase": server} if isinstance(server, str) and server.startswith("https://") else {}),
        "endpoint": (client.scrub_url(server) + "/prompt") if server else "/prompt",
        "workflow": {"path": wf_path.name, "sha256": workflow_sha, **workflow_mod.workflow_summary(mapped)},
        "bindingReport": {k: v for k, v in report.items() if k != "notes"},
        "notes": list(report.get("notes") or []),
        "consent": {"provider": PROVIDER, "model": identity["requestedModel"], "calls": 1, "estimateUsd": 0.0,
                    "apiHost": _host(server) if server else None, "quota": False,
                    "note": "ComfyUI local/self-hosted server: no per-call billing"},
        "receipt": {"startedAt": _now(), "submittedAt": None, "completedAt": None, "wallMs": None,
                    "providerMs": None, "attempt": 1, "purpose": getattr(args, "purpose", None),
                    "toolVersion": TOOL, "outcomeCode": None},
        "status": "submitting", "clientRequestId": uuid.uuid4().hex,
    }
    if report.get("aspectRatio"):
        job["options"]["aspectRatio"] = report["aspectRatio"]
    if report.get("megapixels") is not None:
        job["options"]["megapixels"] = report["megapixels"]
    meta = {"mapped": mapped, "bindings": bindings, "prompt": prompt, "negative": negative,
            "ref_meta": ref_meta, "last_meta": last_meta, "report": report, "workflow_sha": workflow_sha,
            "raw_workflow": raw_workflow}
    return job, meta, ref_data, last_data


def _host(url: str) -> str | None:
    from urllib import parse
    try:
        return parse.urlsplit(url).hostname
    except ValueError:
        return None


def _apply_provider_options(bindings: dict, options: dict) -> dict:
    """把 --provider-option constants.<node>.<input>=value 合并进 bindings.constants。"""
    if not options:
        return bindings
    result = {**bindings, "constants": list(bindings.get("constants") or [])}
    for key, value in options.items():
        if key.startswith("constants."):
            parts = key.split(".")
            if len(parts) != 3 or not parts[1] or not parts[2]:
                raise AdapterError(f"--provider-option {key!r}: use constants.<nodeId>.<input>=value",
                                   code="invalid_input", sent=False)
            result["constants"].append({"node": parts[1], "input": parts[2], "value": value})
        else:
            raise AdapterError(f"--provider-option {key!r} is not supported by the ComfyUI adapter; use "
                               "constants.<nodeId>.<input>=VALUE", code="invalid_input", sent=False)
    return result


def submit_job(run: ComfyRun, cli: client.ComfyUIClient, meta: dict, ref_data: bytes, last_data: bytes | None,
               cfg: dict, *, poll: bool, timeout: float, poll_interval: float, poll_mode: str = "auto") -> dict:
    """上传参考图、提交工作流、等待并下载。提交前先持久化 job.json 与 prompt_id，确保中断后可恢复。"""
    job = run.job
    try:
        # 1) 上传首帧（与可选尾帧）
        first_name = _upload(cli, ref_data, job["references"][0]["sha256"], "first")
        last_name = None
        if last_data is not None:
            last_name = _upload(cli, last_data, (job.get("lastFrame") or {}).get("sha256") or "last", "last")
            job["uploaded"] = {"first": {"name": first_name}, "last": {"name": last_name}}
        else:
            job["uploaded"] = {"first": {"name": first_name}}
        # 2) 在映射后的工作流中替换图片占位符
        mapped = json.loads(json.dumps(meta["mapped"]))
        _replace_image_placeholders(mapped, first_name, last_name)
        job["mappedWorkflowSha256"] = _mapped_sha(mapped)
        _write_json(run.out_dir / "workflow.json", mapped, run.secrets)
        # 3) 生成 prompt_id 并在发出 POST 前保存
        prompt_id = str(uuid.uuid4())
        job["requestId"] = prompt_id
        job["status"] = "submitting"
        job["receipt"]["submittedAt"] = _now()
        run.save()
        started = time.monotonic()
        try:
            returned = cli.submit(mapped, client_id=job["clientRequestId"], prompt_id=prompt_id)
        except client.ComfyError as exc:
            if exc.code in ("invalid_request", "auth", "rate_limit", "server_error"):
                # 服务端明确拒绝（400/401/403/429/5xx）：保留可读错误，不能当作“可能已提交”
                raise AdapterError(f"ComfyUI rejected the workflow: {exc}", code=exc.code, sent=True) from None
            raise
        if returned != prompt_id:
            job["requestId"] = returned
        job["status"] = "pending"
        job["receipt"]["providerMs"] = round((time.monotonic() - started) * 1000)
        run.save()
        # 4) 等待并下载
        if poll:
            return wait_for_job(run, cli, timeout=timeout, poll_interval=poll_interval, cfg=cfg, poll_mode=poll_mode)
        return job
    except BaseException as exc:
        run.fail(exc)
        if isinstance(exc, AdapterError):
            raise
        if isinstance(exc, client.ComfyError):
            raise AdapterError(str(exc), code=exc.code, sent=exc.sent) from None
        raise


def _upload(cli: client.ComfyUIClient, data: bytes, sha: str, label: str) -> str:
    try:
        reply = cli.upload_image(data, f"{label}-{sha[:12]}.png")
    except client.ComfyError as exc:
        raise AdapterError(f"uploading the {label} frame failed: {exc}", code=exc.code,
                           sent=False if exc.sent is False else None) from None
    name = reply["name"]
    sub = reply.get("subfolder") or ""
    return f"{sub}/{name}" if sub else name


def _replace_image_placeholders(workflow: dict, first: str, last: str | None) -> None:
    for node in workflow.values():
        inputs = node.get("inputs") if isinstance(node, dict) else None
        if not isinstance(inputs, dict):
            continue
        for key, value in list(inputs.items()):
            if value == "__FIRST_FRAME__":
                inputs[key] = first
            elif value == "__LAST_FRAME__":
                if last is None:
                    inputs.pop(key, None)
                else:
                    inputs[key] = last
        # 新建的 LoadImage 节点：图片字段 placeholder 已在 create.inputs 中，可能正好是首帧占位符
        if inputs.get("image") in ("__FIRST_FRAME__", "__LAST_FRAME__"):
            if inputs["image"] == "__FIRST_FRAME__" and first:
                inputs["image"] = first
            elif inputs["image"] == "__LAST_FRAME__" and last:
                inputs["image"] = last


def _mapped_sha(mapped: dict) -> str:
    canonical = json.dumps(mapped, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    return _sha256(canonical.encode("ascii"))


def wait_for_job(run: ComfyRun, cli: client.ComfyUIClient, *, timeout: float, poll_interval: float,
                 cfg: dict, poll_mode: str = "poll") -> dict:
    """轮询 /history（或先短时 WebSocket），完成后下载并发布。超时记 pending_timeout；不重新提交。"""
    job = run.job
    prompt_id = job.get("requestId")
    if not isinstance(prompt_id, str) or not UUID_RE.fullmatch(prompt_id):
        raise AdapterError("job record has no valid ComfyUI prompt_id; automatic resubmission is disabled",
                           code="invalid_input", sent=False)
    deadline = time.monotonic() + max(0.1, float(timeout))
    sleep = time.sleep
    if poll_mode in ("auto", "ws"):
        ws_used = _ws_try_generate(cli, run, prompt_id, min(deadline, time.monotonic() + min(3.0, poll_interval)))
        if job.get("status") == "done":
            return job
        if poll_mode == "ws" and not ws_used:
            raise AdapterError("could not open the ComfyUI WebSocket (/ws); retry with --poll-mode poll",
                               code="network")
    job["status"] = "pending"
    run.save()
    last_note = None
    while time.monotonic() < deadline:
        try:
            entry = cli.history(prompt_id, timeout=min(30.0, max(1.0, deadline - time.monotonic())))
        except client.ComfyError as exc:
            if exc.code in ("not_sent", "network"):
                # 一次轮询失败不终止：等待下一次
                last_note = _scrub(str(exc), run.secrets, 200)
                sleep(min(poll_interval, max(0.0, deadline - time.monotonic())))
                continue
            raise AdapterError(str(exc), code=exc.code, sent=exc.sent) from None
        if entry is not None:
            status = entry.get("status") if isinstance(entry.get("status"), dict) else {}
            if status.get("status_str") == "error":
                message = workflow_mod.describe_error(entry)
                raise AdapterError(f"ComfyUI execution failed: {message}", code="execution_error", sent=True)
            if status.get("completed") is True or (status.get("status_str") == "success" and "outputs" in entry):
                return _finish_from_history(run, cli, entry, timeout=max(1.0, deadline - time.monotonic()))
            # 有记录但未完成：继续等
        sleep(min(poll_interval, max(0.0, deadline - time.monotonic())))
    job["status"] = "pending_timeout"
    job["timeoutSeconds"] = timeout
    if last_note:
        job["lastPollNote"] = last_note
    run.save()
    raise AdapterError(f"timed out after {timeout:g} s waiting for ComfyUI prompt {prompt_id}; the task is still on "
                       "the server: resume this job without submitting it again", code="pending_timeout")


def _finish_from_history(run: ComfyRun, cli: client.ComfyUIClient, entry: dict, *, timeout: float) -> dict:
    job = run.job
    outputs = entry.get("outputs") or {}
    chosen = workflow_mod.select_output(outputs, job.get("outputNode"), job.get("outputKind"))
    if chosen is None:
        raise AdapterError("ComfyUI finished but produced no output file", code="execution_error", sent=True)
    job["output"] = {k: chosen[k] for k in ("node", "filename", "subfolder", "type") if k in chosen}
    job["status"] = "downloading"
    run.save()
    try:
        data = cli.download({"filename": chosen["filename"], "subfolder": chosen.get("subfolder", ""),
                             "type": chosen.get("type", "output")}, timeout=max(10.0, min(timeout, 600.0)))
    except client.ComfyError as exc:
        raise AdapterError(f"downloading the ComfyUI output failed: {exc}", code=exc.code, sent=True) from None
    artifact = publish_video(run.out_dir, data, job)
    job["status"] = "done"
    run.finish()
    return job


def _ws_try_generate(cli: client.ComfyUIClient, run: ComfyRun, prompt_id: str, deadline: float) -> bool:
    """WebSocket 监听执行事件（标准库实现，无第三方依赖）。

    返回 True 表示已处理完成（任务完成并下载，或遇到 execution_error 已由调用方查询 history 确认）；
    返回 False 表示连接/握手失败，调用方应回退到 HTTP 轮询（auto 模式下不视为错误）。
    """
    job = run.job
    url = client.ws_url(cli, job.get("clientRequestId") or "")
    try:
        stream = client.WebSocketStream(url, headers=cli.headers, timeout=max(0.5, deadline - time.monotonic()))
    except (client.ComfyError, OSError):
        return False
    try:
        while time.monotonic() < deadline:
            try:
                raw = stream.recv(timeout=max(0.05, deadline - time.monotonic()))
            except (socket.timeout, TimeoutError):
                break
            except client.ComfyError:
                break
            if raw is None:
                break
            try:
                message = json.loads(raw)
            except (TypeError, ValueError):
                continue
            if not isinstance(message, dict):
                continue
            kind = message.get("type")
            data = message.get("data") if isinstance(message.get("data"), dict) else {}
            if data.get("prompt_id") not in (None, prompt_id):
                continue
            if kind == "execution_error":
                job["wsError"] = _scrub(data.get("exception_message") or "execution error", run.secrets, 200)
                try:
                    entry = cli.history(prompt_id)
                except client.ComfyError:
                    entry = None
                if entry is not None:
                    status = entry.get("status") if isinstance(entry.get("status"), dict) else {}
                    if status.get("status_str") == "error":
                        raise AdapterError(f"ComfyUI execution failed: {workflow_mod.describe_error(entry)}",
                                           code="execution_error", sent=True)
                break
            if kind == "executing" and data.get("node") is None and data.get("prompt_id") == prompt_id:
                try:
                    entry = cli.history(prompt_id)
                except client.ComfyError:
                    return True
                if entry is not None:
                    status = entry.get("status") if isinstance(entry.get("status"), dict) else {}
                    if status.get("status_str") == "error":
                        raise AdapterError(f"ComfyUI execution failed: {workflow_mod.describe_error(entry)}",
                                           code="execution_error", sent=True)
                    _finish_from_history(run, cli, entry, timeout=max(5.0, deadline - time.monotonic()))
                    return True
    finally:
        stream.close()
    return True


# --------------------------------------------------------------------------- 命令实现

def _build_job_context(args: argparse.Namespace, cfg: dict) -> tuple[Path, Path]:
    """确定输出目录与项目目录（--out-dir 必须不存在；dry-run 不写）。"""
    out_dir = Path(args.out_dir)
    project = Path(getattr(args, "project_dir", ".") or ".")
    return out_dir, project


ORPHAN_PATTERN = re.compile(r"^(?P<base>.+)\.orphan-(?P<number>\d+)$")


def _orphan_again(directory: Path) -> Path:
    """把已取回结果的 orphan 目录再改名为 <base>.orphan-<n>.used（保留原记录，不占名称）。"""
    for number in range(1, 1000):
        target = directory.with_name(f"{directory.name}.used-{number}")
        if not os.path.lexists(target):
            os.replace(directory, target)
            return target
    return directory


def _find_orphan_job(out_dir: Path, fingerprint: str) -> Path | None:
    """在 out_dir 同级目录中找同指纹、未完成的 orphan 任务目录（中断恢复：sprite_set 重跑前会把上一次
    未记录的 media 目录改名为 media.orphan-N）。取编号最大的一个。"""
    parent = out_dir.parent
    if not parent.is_dir():
        return None
    matches = []
    for entry in parent.iterdir():
        match = ORPHAN_PATTERN.match(entry.name)
        if not match or match.group("base") != out_dir.name or not entry.is_dir():
            continue
        job_file = entry / "job.json"
        if not job_file.is_file():
            continue
        try:
            record = json.loads(job_file.read_text(encoding="utf-8-sig"))
        except (OSError, ValueError):
            continue
        if not isinstance(record, dict) or record.get("fingerprint") != fingerprint:
            continue
        if record.get("status") in ("done", "pending", "pending_timeout", "downloading", "interrupted"):
            matches.append((int(match.group("number")), entry))
    return max(matches)[1] if matches else None


def _resume_orphan(out_dir: Path, orphan: Path, args: argparse.Namespace, cfg: dict, timeout: float,
                   poll_interval: float, poll_mode: str, *, emit: bool = True) -> int:
    """从中断前的 orphan 目录恢复：若 ComfyUI 已完成则下载到新的 out_dir；仍在运行则等待原 prompt_id。"""
    secrets = list(cfg.get("knownSecrets") or [])
    project = Path(getattr(args, "project_dir", ".") or ".")
    record = _read_json(orphan / "job.json")
    status = record.get("status")
    if status == "done":
        artifact = record.get("artifact") or {}
        source = orphan / (artifact.get("path") or CLIP_NAME)
        if not source.is_file() or _sha256(source.read_bytes()) != artifact.get("sha256"):
            raise AdapterError("an identical completed ComfyUI job is recorded in an orphan folder but its artifact "
                               "is missing or changed; pass --allow-duplicate to generate it again",
                               code="duplicate", sent=False)
        os.makedirs(out_dir, exist_ok=True)
        target = out_dir / CLIP_NAME
        if not target.exists():
            shutil.copyfile(source, target)
        for extra in ("provider-download.mp4", "workflow.json", "prompt.txt", "negative.txt"):
            extra_src = orphan / extra
            if extra_src.is_file() and not (out_dir / extra).exists():
                shutil.copyfile(extra_src, out_dir / extra)
        result_job = {**record, "artifact": {**artifact, "path": CLIP_NAME}, "reusedFrom": record.get("requestId")}
        _write_json(out_dir / "job.json", result_job, secrets)
        _orphan_again(orphan)
        _emit_ok(result_job, cfg, args, {"report": record.get("bindingReport") or {}}, out_dir=out_dir, emit=emit)
        return 0
    # 未完成：在原 orphan 目录内继续等待（job.json 的 relative artifact 路径不变），完成后复制到新的 out_dir
    run = ComfyRun(orphan, record, secrets, project)
    cli = build_client(cfg, timeout=cfg.get("httpTimeout"))
    wait_for_job(run, cli, timeout=timeout, poll_interval=poll_interval, cfg=cfg, poll_mode=poll_mode)
    os.makedirs(out_dir, exist_ok=True)
    artifact = run.job.get("artifact") or {}
    source = orphan / (artifact.get("path") or CLIP_NAME)
    target = out_dir / CLIP_NAME
    if source.is_file() and not target.exists():
        shutil.copyfile(source, target)
    for extra in ("provider-download.mp4", "workflow.json", "prompt.txt", "negative.txt"):
        extra_src = orphan / extra
        if extra_src.is_file() and not (out_dir / extra).exists():
            shutil.copyfile(extra_src, out_dir / extra)
    result_job = {**run.job, "artifact": {**artifact, "path": CLIP_NAME}, "reusedFrom": run.job.get("requestId")}
    _write_json(out_dir / "job.json", result_job, secrets)
    _orphan_again(orphan)
    _emit_ok(result_job, cfg, args, {"report": run.job.get("bindingReport") or {}}, out_dir=out_dir, emit=emit)
    return 0


def _out_dir_exists_error(out_dir: Path) -> AdapterError:
    return AdapterError(f"{out_dir.name} already exists; choose a new --out-dir", code="output_exists", sent=False)


def cmd_video(args: argparse.Namespace, *, emit: bool = True) -> int:
    """video 子命令：准备 → 去重 → 提交 → 等待 → 发布。emit=False 用于批量模式（由批量摘要输出）。"""
    cfg = _load_cfg(args)
    secrets = list(cfg.get("knownSecrets") or [])
    out_dir = Path(args.out_dir)
    project = Path(getattr(args, "project_dir", ".") or ".")
    if cfg.get("url") is None or cfg.get("workflowPath") is None or cfg.get("bindings") is None:
        missing = [name for name in ("url", "workflow", "bindings") if not _cfg_has(cfg, name)]
        raise NoRoute("ComfyUI is not fully configured (missing: " + ", ".join(missing) + "); "
                      + config.format_install_hint())
    job, meta, ref_data, last_data = prepare_job(args, cfg, out_dir, project)
    job["comfyMode"] = "remote" if _is_remote(cfg["url"]) else "local"
    if getattr(args, "keyframe", None):
        note = "the ComfyUI workflow has no keyframe binding; the keyframes were not sent"
        job.setdefault("notes", []).append(note)
        meta["report"].setdefault("notes", []).append(note)
    timeout = getattr(args, "timeout", None) or cfg["timeout"]
    poll_interval = getattr(args, "poll_interval", None) or cfg["pollInterval"]
    poll_mode = getattr(args, "poll_mode", "auto") or "auto"
    if args.dry_run:
        warnings = []
        if os.path.lexists(out_dir):
            if _resumable_same_job(out_dir, job["fingerprint"]) is not None:
                warnings.append("the output folder holds an unfinished job for this same request; a real run resumes it")
            else:
                warnings.append("the output folder already exists; a real run will refuse it")
        prior = None if args.allow_duplicate else _project_prior(project, job["fingerprint"])
        if prior is not None:
            warnings.append(_prior_note(prior))
        if getattr(args, "keyframe", None):
            job.setdefault("notes", []).append("the ComfyUI workflow has no keyframe binding; the keyframes were not "
                                               "sent")
        result = {"status": "dry-run", "route": ROUTE, "estimateUsd": 0.0, "estimate": job["estimate"]["basis"],
                  "kind": "video", "label": cfg["label"], "model": job["requestedModel"],
                  "endpoint": job["endpoint"], "apiBase": job.get("comfyServer"),
                  "workflow": job["workflow"], "bindings": job["bindingReport"], "size": meta["report"].get("size"),
                  "durationRequested": args.duration, "durationUsed": meta["report"].get("durationUsed", args.duration),
                  "seed": meta["report"].get("seed"), "lastFrameUsed": bool(meta["report"].get("lastFrameUsed")),
                  "notes": list(dict.fromkeys([*job.get("notes", []), *(meta["report"].get("notes") or [])])),
                  "warnings": warnings}
        if emit:
            _emit(result)
        return 0
    # out-dir 已存在：只有里面是同指纹的可续跑/已完成任务才允许继续（中断恢复），否则拒绝
    if os.path.lexists(out_dir):
        record = _resumable_same_job(out_dir, job["fingerprint"])
        if record is None:
            raise _out_dir_exists_error(out_dir)
        return _resume_same_dir(out_dir, record, args, cfg, timeout, poll_interval, poll_mode, emit=emit)
    # out-dir 不存在但上一次中断的 media 目录被 sprite_set 改名为 <name>.orphan-N：不重复提交，从中恢复
    if not args.allow_duplicate:
        orphan = _find_orphan_job(out_dir, job["fingerprint"])
        if orphan is not None:
            return _resume_orphan(out_dir, orphan, args, cfg, timeout, poll_interval, poll_mode, emit=emit)
    cli = build_client(cfg, timeout=cfg.get("httpTimeout"))
    existing = None if args.allow_duplicate else _existing_job(project, job["fingerprint"])
    if existing is not None:
        os.makedirs(out_dir, exist_ok=True)
        return _reuse_or_refuse(ComfyRun(out_dir, job, secrets, project), existing, args, cfg, timeout,
                                poll_interval, poll_mode, emit=emit)
    rid, prior = _reserve(project, job, out_dir, args)
    if prior is not None and not args.allow_duplicate:
        os.makedirs(out_dir, exist_ok=True)
        return _reuse_or_refuse(ComfyRun(out_dir, job, secrets, project), prior, args, cfg, timeout,
                                poll_interval, poll_mode, emit=emit)
    os.makedirs(out_dir, exist_ok=True)
    prompt_text = meta["prompt"] + ("\n" if meta["negative"] else "")
    (out_dir / "prompt.txt").write_text(prompt_text, encoding="utf-8")
    if meta["negative"]:
        (out_dir / "negative.txt").write_text(meta["negative"] + "\n", encoding="utf-8")
    run = ComfyRun(out_dir, job, secrets, project)
    job["ledger"] = {"projectDir": str(project.resolve()), "reservationId": rid, "status": "reserved"}
    job["receipt"]["attempt"] = 1 + sum(1 for line in _ledger_lines(project)
                                        if line.get("fingerprint") == job["fingerprint"]
                                        and line.get("status") != "not_sent")
    run.save()
    submit_job(run, cli, meta, ref_data, last_data, cfg, poll=True, timeout=timeout, poll_interval=poll_interval,
               poll_mode=poll_mode)
    _emit_ok(run.job, cfg, args, meta, out_dir=out_dir, emit=emit)
    return 0


def _resume_same_dir(out_dir: Path, record: dict, args: argparse.Namespace, cfg: dict, timeout: float,
                     poll_interval: float, poll_mode: str, *, emit: bool = True) -> int:
    """out-dir 内已有同指纹任务：已完成则复用，未完成则继续等待（不重新提交）。"""
    secrets = list(cfg.get("knownSecrets") or [])
    project = Path(getattr(args, "project_dir", ".") or ".")
    run = ComfyRun(out_dir, record, secrets, project)
    status = record.get("status")
    if status == "done":
        artifact = record.get("artifact") or {}
        path = out_dir / (artifact.get("path") or CLIP_NAME)
        if not path.is_file() or _sha256(path.read_bytes()) != artifact.get("sha256"):
            raise AdapterError("an identical completed ComfyUI job is recorded but its artifact is missing or "
                               "changed; pass --allow-duplicate to generate it again", code="duplicate", sent=False)
        _emit_ok(record, cfg, args, {"report": record.get("bindingReport") or {}}, out_dir=out_dir, emit=emit)
        return 0
    if status in TERMINAL_FAILED or status == "not_sent":
        raise AdapterError(f"an identical ComfyUI job in {out_dir.name} already ended ({status}); "
                           "pass --allow-duplicate or choose a new --out-dir", code="duplicate", sent=False)
    cli = build_client(cfg, timeout=cfg.get("httpTimeout"))
    wait_for_job(run, cli, timeout=timeout, poll_interval=poll_interval, cfg=cfg, poll_mode=poll_mode)
    # 若同级目录存在同指纹的旧 orphan 任务，取回结果后把它标记为 used，避免下次误用旧记录
    orphan = _find_orphan_job(out_dir, record.get("fingerprint") or "")
    if orphan is not None:
        _orphan_again(orphan)
    _emit_ok(run.job, cfg, args, {"report": run.job.get("bindingReport") or {}}, out_dir=out_dir, emit=emit)
    return 0


def _out_dir_exists_error(out_dir: Path) -> AdapterError:
    return AdapterError(f"{out_dir.name} already exists; choose a new --out-dir", code="output_exists", sent=False)


def _resumable_same_job(out_dir: Path, fingerprint: str) -> dict | None:
    """out-dir 已有 job.json 且指纹相同、状态为已完成/进行中/已中断时返回记录（可续跑或复用），否则 None。"""
    path = out_dir / "job.json"
    if not path.is_file():
        return None
    try:
        record = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return None
    if not isinstance(record, dict) or record.get("fingerprint") != fingerprint:
        return None
    status = record.get("status")
    if status == "done" or status in ("pending", "pending_timeout", "downloading", "interrupted", "submitting",
                                      "reserved"):
        return record
    return None


def _cfg_has(cfg: dict, name: str) -> bool:
    return {"url": bool(cfg.get("url")), "workflow": cfg.get("workflowPath") is not None,
            "bindings": cfg.get("bindings") is not None}[name]


def _is_remote(url: str) -> bool:
    from urllib import parse
    host = (parse.urlsplit(url).hostname or "").lower()
    return host not in ("127.0.0.1", "localhost", "::1")


def _project_prior(project: Path, fingerprint: str) -> dict | None:
    return find_prior(project, fingerprint)


def _prior_note(prior: dict) -> str:
    return (f"an identical ComfyUI request is already recorded: job {prior.get('jobDir')}, status "
            f"{prior.get('status')}, prompt {prior.get('jobId')}; pass --allow-duplicate to submit a new generation")


def _existing_job(project: Path, fingerprint: str) -> Path | None:
    """找到同指纹且有 job.json 的既有任务目录（优先仍未完成的，其次已完成的）。"""
    states: dict[str, dict] = {}
    for line in _ledger_lines(project):
        rid = line["reservationId"]
        states[rid] = {**states.get(rid, {}), **line}
    candidates: list[tuple[int, Path]] = []
    for state in states.values():
        if state.get("fingerprint") != fingerprint:
            continue
        status = state.get("status")
        if status not in UNSETTLED and status != "failed":
            continue
        job_dir = state.get("jobDir")
        if not isinstance(job_dir, str) or not job_dir:
            continue
        path = (project / job_dir).resolve()
        if path.is_dir() and (path / "job.json").is_file():
            rank = 0 if status in ("pending", "pending_timeout", "submitting", "reserved", "downloading") else 1
            candidates.append((rank, path))
    if not candidates:
        return None
    candidates.sort(key=lambda item: item[0])
    return candidates[0][1]


def _reuse_or_refuse(run: ComfyRun, existing: dict | Path, args: argparse.Namespace, cfg: dict, timeout: float,
                     poll_interval: float, poll_mode: str, *, emit: bool = True) -> int:
    """同指纹任务已存在：若已完成直接返回成功；若仍在服务端，按 resume 等待；否则报 duplicate（退出 1）。"""
    if isinstance(existing, Path):
        record = _read_json(existing / "job.json")
    else:
        record = existing  # ledger 状态行
        job_dir = record.get("jobDir")
        path = None
        if isinstance(job_dir, str):
            candidate = (Path(args.project_dir or ".") / job_dir).resolve()
            if (candidate / "job.json").is_file():
                path = candidate
        if path is None:
            raise AdapterError(f"an identical ComfyUI request already exists in the ledger (status "
                               f"{record.get('status')}); pass --allow-duplicate to submit a new generation",
                               code="duplicate", sent=False)
        record = _read_json(path / "job.json")
    status = record.get("status")
    prompt_id = record.get("requestId")
    artifact = record.get("artifact")
    if status == "done":
        # 已完成的同指纹任务：直接返回其结果（不重复生成）
        if isinstance(existing, Path):
            source_dir = existing
        else:
            source_dir = _locate_job_dir(Path(getattr(args, "project_dir", ".") or "."), record)
        sha = (artifact or {}).get("sha256")
        name = (artifact or {}).get("path")
        source = (source_dir / name) if source_dir is not None and isinstance(name, str) else None
        if source is not None and source.is_file() and _sha256(source.read_bytes()) == sha:
            target_dir = run.out_dir
            result_job = {**record}
            if target_dir.resolve() != source.parent.resolve():
                shutil.copyfile(source, target_dir / CLIP_NAME)
                for extra in ("provider-download.mp4", "workflow.json", "prompt.txt", "negative.txt"):
                    extra_src = source.parent / extra
                    if extra_src.is_file() and not (target_dir / extra).exists():
                        shutil.copyfile(extra_src, target_dir / extra)
                result_job["artifact"] = {**artifact, "path": CLIP_NAME}
                result_job["reusedFrom"] = record.get("requestId")
                _write_json(target_dir / "job.json", result_job, cfg.get("knownSecrets") or [])
                run.job = result_job
            _emit_ok(result_job, cfg, args, {"report": record.get("bindingReport") or {}}, out_dir=target_dir, emit=emit)
            return 0
        raise AdapterError("an identical completed ComfyUI job is recorded but its artifact is missing or changed; "
                           "pass --allow-duplicate to generate it again", code="duplicate", sent=False)
    if status in ("pending", "pending_timeout", "downloading", "interrupted", "submitting") and \
            isinstance(prompt_id, str) and UUID_RE.fullmatch(prompt_id):
        # 任务已提交给服务端：不重新提交，改为继续等待并下载
        # 找到该记录所在目录
        found = _locate_job_dir(Path(args.project_dir or "."), record)
        if found is not None:
            resumed_run = ComfyRun(found, record, cfg.get("knownSecrets") or [], Path(args.project_dir or "."))
            cli = build_client(cfg, timeout=cfg.get("httpTimeout"))
            wait_for_job(resumed_run, cli, timeout=timeout, poll_interval=poll_interval, cfg=cfg, poll_mode=poll_mode)
            _emit_ok(resumed_run.job, cfg, args, {"report": resumed_run.job.get("bindingReport") or {}},
                     out_dir=found, emit=emit)
            return 0
    raise AdapterError(f"an identical ComfyUI request already exists (status {status}, prompt {prompt_id}); "
                       "pass --allow-duplicate to submit a new generation, or run resume --job",
                       code="duplicate", sent=False)


def _locate_job_dir(project: Path, record: dict) -> Path | None:
    for line in reversed(_ledger_lines(project)):
        if line.get("provider") == PROVIDER and line.get("jobId") == record.get("requestId"):
            job_dir = line.get("jobDir")
            if isinstance(job_dir, str):
                candidate = (project / job_dir).resolve()
                if candidate.is_dir():
                    return candidate
    # 兜底：在项目内查找 requestId 匹配的 job.json（限制深度）
    target = record.get("requestId")
    if not target:
        return None
    for path in project.glob("*/*/*/media/job.json"):
        try:
            data = json.loads(path.read_text(encoding="utf-8-sig"))
        except (OSError, ValueError):
            continue
        if data.get("requestId") == target:
            return path.parent
    return None


def _emit_ok(job: dict, cfg: dict, args: argparse.Namespace, meta: dict, out_dir: Path | None = None,
             emit: bool = True) -> dict:
    artifact = job.get("artifact") or {}
    if out_dir is None:
        raw_out = getattr(args, "out_dir", None)
        out_dir = Path(raw_out) if raw_out else None
    path = artifact.get("path") or CLIP_NAME
    artifact_path = str((out_dir / path) if out_dir is not None else path)
    report = meta.get("report") or job.get("bindingReport") or {}
    notes = list(job.get("notes") or [])
    for note in report.get("notes") or []:
        if isinstance(note, str) and note not in notes:
            notes.append(note)
    result = {
        "status": "ok", "route": ROUTE, "artifact": artifact_path, "sha256": artifact.get("sha256", ""),
        "estimateUsd": 0.0, "kind": "video", "label": cfg.get("label", "ComfyUI"),
        "model": job.get("requestedModel"), "job": str((out_dir / "job.json") if out_dir is not None else "job.json"),
        "lastFrameUsed": bool(report.get("lastFrameUsed", False)),
        "durationRequested": getattr(args, "duration", job["options"].get("duration")),
        "durationUsed": report.get("durationUsed", getattr(args, "duration", job["options"].get("duration"))),
        "seed": report.get("seed", job["options"].get("seed")),
        "promptId": job.get("requestId"),
    }
    if report.get("size"):
        result["size"] = report["size"]
    if job.get("reusedFrom"):
        result["reused"] = True
        result["reusedFrom"] = job["reusedFrom"]
        notes.append("returned the artifact of an identical completed ComfyUI request (nothing was submitted again)")
    if notes:
        result["notes"] = notes
    if emit:
        _emit(result)
    return result


def cmd_resume(args: argparse.Namespace) -> int:
    """resume/wait 子命令：继续等待未完成的任务并下载，绝不重新提交。"""
    job_path = Path(args.job)
    if job_path.is_dir():
        job_path = job_path / "job.json"
    record = _read_json(job_path)
    if record.get("provider") != PROVIDER or record.get("route") != ROUTE:
        raise AdapterError(f"{job_path.name} is not a ComfyUI job record", code="invalid_input", sent=False)
    out_dir = job_path.parent
    project = Path(getattr(args, "project_dir", None) or (record.get("ledger") or {}).get("projectDir") or ".")
    cfg = _load_cfg(args, allow_missing=True)
    timeout = getattr(args, "timeout", None) or cfg.get("timeout") or config.DEFAULT_TIMEOUT
    poll_interval = getattr(args, "poll_interval", None) or cfg.get("pollInterval") or config.DEFAULT_POLL_INTERVAL
    poll_mode = getattr(args, "poll_mode", "auto") or "auto"
    run = ComfyRun(out_dir, record, cfg.get("knownSecrets") or [], project)
    status = record.get("status")
    if status == "done":
        artifact = record.get("artifact") or {}
        path = out_dir / (artifact.get("path") or CLIP_NAME)
        if not path.is_file() or _sha256(path.read_bytes()) != artifact.get("sha256"):
            raise AdapterError("completed artifact is missing or changed; no regeneration attempted", code="bad_response")
        if getattr(args, "out_dir", None) and Path(args.out_dir).resolve() != out_dir.resolve():
            target = Path(args.out_dir)
            target.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(path, target / CLIP_NAME)
            record = {**record, "artifact": {**artifact, "path": CLIP_NAME}}
            out_dir = target
        _emit_ok(record, cfg, args, {"report": record.get("bindingReport") or {}}, out_dir=out_dir)
        return 0
    if status in TERMINAL_FAILED:
        raise AdapterError(f"this ComfyUI job is terminal ({status}); no resubmission attempted", code="failed")
    if status == "not_sent":
        raise AdapterError("this job was never submitted; run the original command again", code="not_sent", sent=False)
    prompt_id = record.get("requestId")
    if not isinstance(prompt_id, str) or not UUID_RE.fullmatch(prompt_id):
        raise AdapterError("job record has no valid prompt_id; automatic resubmission is disabled",
                           code="invalid_input", sent=False)
    # 恢复：从 job.json 重建客户端（服务地址取自 job.apiBase，需与配置一致；凭据取当前配置）
    url = record.get("comfyServer") or record.get("apiBase")
    if not url:
        raise AdapterError("job record has no ComfyUI server URL; pass --config with the same server", code="invalid_input",
                           sent=False)
    cfg = {**cfg, "url": url}
    cli = build_client(cfg, timeout=cfg.get("httpTimeout"))
    try:
        wait_for_job(run, cli, timeout=timeout, poll_interval=poll_interval, cfg=cfg, poll_mode=poll_mode)
    except AdapterError as exc:
        if exc.code == "execution_error":
            raise
        raise
    _emit_ok(run.job, cfg, args, {"report": run.job.get("bindingReport") or {}}, out_dir=out_dir)
    return 0


def cmd_doctor(args: argparse.Namespace) -> int:
    """doctor：检查配置、工作流映射与 ComfyUI 服务可达性（只读，不提交任务）。"""
    report: dict = {"ok": False, "checks": []}
    cfg = None
    try:
        cfg = _load_cfg(args)
        report["checks"].append({"name": "config", "status": "ok", "source": cfg.get("source"),
                                 "apiHost": _host(cfg.get("url") or ""), "profile": cfg.get("profile"),
                                 "workflow": cfg.get("workflowName")})
    except NoRoute as exc:
        report["checks"].append({"name": "config", "status": "missing", "detail": str(exc)})
    except (config.ComfyConfigError, AdapterError) as exc:
        report["checks"].append({"name": "config", "status": "error", "detail": str(exc)})
    if cfg is not None:
        # 工作流与绑定校验
        try:
            wf_path = cfg.get("workflowPath")
            if wf_path is not None and Path(wf_path).is_file():
                raw, digest = workflow_mod.load_workflow(wf_path)
                bindings = workflow_mod.normalize_bindings(cfg.get("bindings") or {})
                workflow_mod.validate_bindings(raw, bindings)
                report["checks"].append({"name": "workflow", "status": "ok", "file": Path(wf_path).name,
                                         "sha256": digest, **workflow_mod.workflow_summary(raw),
                                         "bindings": {role: len(bindings.get(role, [])) for role in workflow_mod.ROLES}})
            else:
                report["checks"].append({"name": "workflow", "status": "error",
                                         "detail": "workflow file is not configured or missing"})
        except (workflow_mod.WorkflowError, config.ComfyConfigError) as exc:
            report["checks"].append({"name": "workflow", "status": "error", "detail": str(exc)})
        # 服务可达性
        if cfg.get("url"):
            try:
                cli = build_client(cfg)
                stats = cli.system_stats(timeout=min(10.0, cfg.get("httpTimeout", 30.0)))
                sysinfo = stats.get("system") if isinstance(stats.get("system"), dict) else {}
                report["checks"].append({"name": "server", "status": "ok", "apiHost": _host(cfg["url"]),
                                         "comfyuiVersion": sysinfo.get("comfyui_version")})
                try:
                    queue = cli.queue()
                    report["checks"].append({"name": "queue", "status": "ok",
                                             "running": len(queue["queue_running"]),
                                             "pending": len(queue["queue_pending"])})
                except client.ComfyError:
                    pass
            except (client.ComfyError, AdapterError) as exc:
                report["checks"].append({"name": "server", "status": "unreachable", "detail": _scrub(str(exc))})
        else:
            report["checks"].append({"name": "server", "status": "missing", "detail": "comfyui.url is not set"})
    report["ok"] = bool(report["checks"]) and all(item["status"] == "ok" for item in report["checks"])
    if getattr(args, "json", False):
        print(json.dumps(report, ensure_ascii=True))
    else:
        _emit({"status": "ok" if report["ok"] else "error", "doctor": report})
    return 0 if report["ok"] else 1


def cmd_run_jobs(args: argparse.Namespace) -> int:
    """批量：按 jobs 文件顺序生成多个视频（默认 dry-run 列出计划；--execute 才提交）。"""
    jobs_path = Path(args.jobs)
    try:
        data = json.loads(jobs_path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        raise AdapterError(f"cannot read jobs file {jobs_path.name}", code="invalid_input", sent=False) from None
    entries = data.get("jobs") if isinstance(data, dict) else data
    if not isinstance(entries, list) or not entries:
        raise AdapterError("jobs file must be a list of job objects (or {\"jobs\": [...]})", code="invalid_input")
    base = jobs_path.resolve().parent
    cfg_base = _load_cfg(args, allow_missing=True)
    rows = []
    results = []
    failures = 0
    for index, entry in enumerate(entries):
        if not isinstance(entry, dict):
            raise AdapterError(f"jobs[{index}] must be an object", code="invalid_input", sent=False)
        job_id = str(entry.get("id") or f"job-{index + 1}")
        argv = _job_argv(entry, base, default_config=getattr(args, "config", None),
                         default_model=getattr(args, "model", None))
        parser = _parser()
        parsed = parser.parse_args(argv)
        if getattr(args, "timeout", None):
            parsed.timeout = args.timeout
        if args.execute:
            try:
                code = cmd_video(parsed, emit=False)
                results.append({"id": job_id, "status": "ok" if code == 0 else "failed", "outcomeCode": "ok"})
            except AdapterError as exc:
                failures += 1
                results.append({"id": job_id, "status": "failed", "outcomeCode": exc.code})
                _error(f"{job_id}: {exc.code}: {exc}", cfg_base.get("knownSecrets") or [])
                if exc.code not in CONTINUE_BATCH_CODES:
                    break
            except NoRoute as exc:
                failures += 1
                results.append({"id": job_id, "status": "no-route", "outcomeCode": "no-route"})
                _error(f"{job_id}: no-route: {exc}")
                break
        else:
            rows.append({"id": job_id, "argv": [str(a) for a in argv]})
    if args.execute:
        _emit({"status": "ok" if failures == 0 else "error", "jobs": len(entries), "results": results})
        return 0 if failures == 0 else 1
    _emit({"status": "dry-run", "jobs": len(entries), "plan": rows})
    return 0


def _job_argv(entry: dict, base: Path, *, default_config: str | None = None,
              default_model: str | None = None) -> list[str]:
    allowed = {"id", "prompt_file", "reference", "last_frame", "negative_prompt_file", "duration", "resolution",
               "out_dir", "seed", "config", "model", "url", "workflow", "provider_option", "project_dir", "purpose",
               "poll_mode", "poll_interval", "timeout", "allow_duplicate", "dry_run"}
    unknown = set(entry) - allowed
    if unknown:
        raise AdapterError(f"job {entry.get('id')!r}: unknown keys {sorted(unknown)}", code="invalid_input",
                           sent=False)

    def rel(value: object) -> str:
        path = Path(str(value))
        return str(path if path.is_absolute() else base / path)

    argv = ["video"]
    if entry.get("config") is None and default_config:
        entry = {**entry, "config": default_config}
    if entry.get("model") is None and default_model:
        entry = {**entry, "model": default_model}
    for flag, key in (("--prompt-file", "prompt_file"), ("--reference", "reference"), ("--last-frame", "last_frame"),
                      ("--negative-prompt-file", "negative_prompt_file"), ("--out-dir", "out_dir"),
                      ("--config", "config"), ("--model", "model"), ("--url", "url"), ("--workflow", "workflow"),
                      ("--project-dir", "project_dir"), ("--purpose", "purpose"), ("--poll-mode", "poll_mode")):
        if entry.get(key) is not None:
            value = entry[key]
            if key in ("prompt_file", "reference", "last_frame", "negative_prompt_file", "out_dir", "config",
                       "workflow"):
                value = rel(value)
            argv += [flag, str(value)]
    for key, flag in (("duration", "--duration"), ("resolution", "--resolution"), ("seed", "--seed"),
                      ("poll_interval", "--poll-interval"), ("timeout", "--timeout")):
        if entry.get(key) is not None:
            argv += [flag, str(entry[key])]
    for option in entry.get("provider_option") or []:
        argv += ["--provider-option", str(option)]
    if entry.get("allow_duplicate"):
        argv.append("--allow-duplicate")
    if entry.get("dry_run"):
        argv.append("--dry-run")
    return argv


# --------------------------------------------------------------------------- CLI

def _validate_ranges(parser: argparse.ArgumentParser, args: argparse.Namespace) -> None:
    """与 route_media 一致的参数范围检查（用法错误退出 2）。"""
    if not 1 <= args.duration <= 15:
        parser.error("--duration must be 1..15 seconds")
    if args.timeout is not None and not 1 <= args.timeout <= 14400:
        parser.error("--timeout must be within 1..14400 seconds")
    if args.poll_interval is not None and not 0.05 <= args.poll_interval <= 120:
        parser.error("--poll-interval must be within 0.05..120 seconds")
    if args.purpose is not None and len(args.purpose) > 200:
        parser.error("--purpose must be at most 200 characters")
    if args.route not in ("comfyui", "auto"):
        parser.error("--route: the ComfyUI adapter only serves the comfyui route")
    if args.upload_url:
        parser.error("--upload-url is not supported by the ComfyUI adapter")
    if args.budget_usd is not None and (not (args.budget_usd >= 0)):
        parser.error("--budget-usd must be a finite amount >= 0")
    if args.max_calls is not None and args.max_calls < 0:
        parser.error("--max-calls must be >= 0")
    import re as _re
    for item in args.keyframe or []:
        path, sep, seconds = str(item).rpartition("@")
        if not sep or not path or not _re.fullmatch(r"[0-9.]+", seconds):
            parser.error("--keyframe needs PATH@SECONDS, for example still.png@2.5")


def _load_cfg(args: argparse.Namespace, *, allow_missing: bool = False) -> dict:
    """读取配置，把“未配置”转换为 NoRoute，把配置错误转换为 AdapterError。"""
    try:
        return config.load_comfyui_config(config_path=getattr(args, "config", None), profile=getattr(args, "model", None),
                                          url=getattr(args, "url", None), workflow=getattr(args, "workflow", None))
    except config.ComfyNotConfigured as exc:
        if allow_missing:
            return {"url": None, "workflowPath": None, "bindings": None, "negativePrompt": "",
                    "timeout": config.DEFAULT_TIMEOUT, "pollInterval": config.DEFAULT_POLL_INTERVAL,
                    "httpTimeout": config.DEFAULT_HTTP_TIMEOUT, "label": "ComfyUI", "profile": None,
                    "clientHeaders": {}, "knownSecrets": [], "source": "missing", "configPath": None}
        raise NoRoute(str(exc)) from None
    except config.ComfyConfigError as exc:
        raise AdapterError(str(exc), code="invalid_input", sent=False) from None


def _add_common(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--config", help="ComfyUI config JSON file (default: the user config file's comfyui section)")
    parser.add_argument("--model", help="ComfyUI profile name from comfyui.profiles (default: base comfyui section)")


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="comfyui_adapter.py", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    video = sub.add_parser("video", help="submit an API-format ComfyUI workflow for one image-to-video clip")
    video.add_argument("--prompt-file", required=True, help="UTF-8 positive prompt file")
    video.add_argument("--reference", required=True, help="first frame image (PNG, JPEG or WebP)")
    video.add_argument("--last-frame", help="optional last frame image (same canvas size as --reference)")
    video.add_argument("--negative-prompt-file", help="UTF-8 negative prompt file (overrides comfyui.negativePrompt)")
    video.add_argument("--duration", type=int, default=6, help="seconds, 1..15 (default 6)")
    video.add_argument("--resolution", choices=("480p", "720p", "1080p"), default="720p")
    video.add_argument("--seed", type=int, help="fixed noise seed (default: a random seed each run)")
    video.add_argument("--out-dir", required=True, help="new folder for generated.mp4, job.json, workflow.json and prompt.txt")
    video.add_argument("--provider-option", action="append", default=[], metavar="KEY=VALUE",
                       help="override a workflow constant: constants.<nodeId>.<input>=VALUE (repeatable)")
    video.add_argument("--project-dir", default=".", help="project root holding .forge/ ledger")
    video.add_argument("--purpose", help="free text for the receipt (at most 200 characters)")
    video.add_argument("--timeout", type=float, help="seconds to wait for the job (default from config, 1800)")
    video.add_argument("--poll-interval", type=float, help="seconds between status checks (default from config, 2)")
    video.add_argument("--poll-mode", choices=("auto", "ws", "poll"), default="auto",
                       help="auto (default): short WebSocket listen when websocket-client is installed, then poll; "
                            "poll: HTTP polling only; ws: WebSocket first, then poll")
    video.add_argument("--route", default="comfyui",
                       help="accepted for route_media.py compatibility; the ComfyUI adapter only runs the comfyui "
                            "route (any other value is an error)")
    video.add_argument("--tier", choices=("draft", "standard", "hero"),
                       help="accepted for route_media.py compatibility; selects no profile in this adapter (use "
                            "--model PROFILE)")
    video.add_argument("--budget-usd", type=float,
                       help="accepted for compatibility: local ComfyUI calls cost 0 USD, so the budget is never hit")
    video.add_argument("--max-calls", type=int, default=None,
                       help="refuse to start when the project's ledger already holds this many calls")
    video.add_argument("--keyframe", action="append", default=[], metavar="PATH@SECONDS",
                       help="accepted for compatibility; intermediate keyframes are not sent (noted in the result)")
    video.add_argument("--upload-url", help="not supported: this adapter talks to ComfyUI directly")
    video.add_argument("--allow-duplicate", action="store_true",
                       help="submit a new generation even if an identical request is already recorded")
    video.add_argument("--dry-run", action="store_true", help="print the mapped plan; nothing is sent or written")
    video.add_argument("--url", help="override the ComfyUI server URL from the config")
    video.add_argument("--workflow", help="override the API-format workflow JSON path from the config")
    _add_common(video)

    resume = sub.add_parser("resume", help="resume an unfinished ComfyUI job: wait and download, never submit again")
    resume.add_argument("--job", required=True, help="job.json or its folder")
    resume.add_argument("--timeout", type=float, help="seconds to wait for completion")
    resume.add_argument("--poll-interval", type=float)
    resume.add_argument("--poll-mode", choices=("auto", "ws", "poll"), default="auto")
    resume.add_argument("--project-dir", help="project root holding .forge/ ledger (default: recorded in job.json)")
    _add_common(resume)

    doctor = sub.add_parser("doctor", help="check the ComfyUI config, workflow bindings and server reachability")
    doctor.add_argument("--json", action="store_true", help="print the full report as JSON")
    _add_common(doctor)

    batch = sub.add_parser("run-jobs", help="run a list of video jobs from a JSON file (dry-run by default)")
    batch.add_argument("jobs", help="JSON list of jobs (or {\"jobs\": [...]})")
    batch.add_argument("--execute", action="store_true", help="actually submit the jobs (default: dry-run plan)")
    batch.add_argument("--timeout", type=float, help="override --timeout for every job")
    _add_common(batch)
    return parser


def main(argv: list[str] | None = None) -> int:
    """入口：用法错误退出 2；失败 1；no-route 3；Ctrl+C 130。"""
    media_ledger._local_utf8_stdio()
    parser = _parser()
    args = parser.parse_args(argv)
    if args.command == "video":
        _validate_ranges(parser, args)
    secrets: list[str] = []
    try:
        if args.command == "video":
            return cmd_video(args)
        if args.command == "resume":
            return cmd_resume(args)
        if args.command == "doctor":
            return cmd_doctor(args)
        return cmd_run_jobs(args)
    except NoRoute as exc:
        _emit({"status": "no-route", "fallback": "codeart2d", "kind": "video", "requested": "auto",
               "skipped": exc.skipped or [f"comfyui: {exc}"]})
        return NO_ROUTE_EXIT
    except AdapterError as exc:
        _error(f"{ROUTE}: {exc.code}: {exc}", secrets)
    except config.ComfyConfigError as exc:
        _error(exc)
    except KeyboardInterrupt:
        _error("interrupted; the job is recorded in job.json and can be resumed with resume --job")
        return 130
    except OSError as exc:
        _error(f"{type(exc).__name__}: local input/output failed")
    except Exception as exc:  # noqa: BLE001  （D27：不把 traceback 展示给用户）
        _error(f"internal error ({type(exc).__name__}: {_scrub(exc)})")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())

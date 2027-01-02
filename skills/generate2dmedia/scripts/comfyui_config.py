#!/usr/bin/env python3
"""ComfyUI 适配器配置加载：支持本地与远程 ComfyUI 服务地址、工作流路径、节点映射和预设 profile。

配置来源（优先级从高到低）：
  1. 命令行参数（--url / --workflow / --provider-option ... / --model 选择 profile）
  2. 环境变量：FORGE_COMFYUI_URL、FORGE_COMFYUI_WORKFLOW、FORGE_COMFYUI_CONFIG（独立配置文件路径）
  3. 配置文件中的 comfyui 段：
       - 默认使用 agent-sprite-forge 的用户配置文件（media_config.config_path()，
         ~/.config/agent-sprite-forge/config.json 或 %APPDATA%\\agent-sprite-forge\\config.json）
       - 或 FORGE_COMFYUI_CONFIG / --config 指定的 JSON 文件（可为 {"comfyui": {...}} 或直接是 comfyui 段）

comfyui 段字段（未知字段会报错，避免拼写错误被静默忽略）：
  url                  ComfyUI 服务地址，如 http://127.0.0.1:8188 或 https://gpu.example.com/comfy
  workflow             API Format 工作流 JSON 路径（相对路径按所在配置文件目录解析）
  bindings             节点 ID 与输入字段映射（见 comfyui_workflow.py）
  profiles             可选预设：{"名字": {与 comfyui 段同结构的覆盖字段}}，用 --model 名字 选择
  label                输出摘要中的显示名（默认 ComfyUI）
  negativePrompt       负向提示词（工作流有 negative 绑定时写入）
  negativePromptFile   负向提示词文件（UTF-8），设置后优先于 negativePrompt
  timeout              等待任务完成的总秒数（默认 1800；--timeout 覆盖）
  pollInterval         轮询间隔秒数（默认 2.0）
  httpTimeout          单次 HTTP 请求超时秒数（默认 30）
  headers              附加在每次请求上的 HTTP 头（不得含绝对敏感信息以外的限制）
  auth                 {"header": "Authorization", "value": "Bearer <token>"} 形式的手工认证头
  token                简写：Authorization: Bearer <token>

安全约定：token / auth.value 只保存在内存中的请求头里，绝不写入 job.json、任务记录、日志或 stderr。
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import sys

sys.dont_write_bytecode = True  # 不在已安装的 skill 目录内留下 __pycache__

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import media_config  # noqa: E402  （同 skill 的配置文件定位与读取）

ENV_CONFIG = "FORGE_COMFYUI_CONFIG"
ENV_URL = "FORGE_COMFYUI_URL"
ENV_WORKFLOW = "FORGE_COMFYUI_WORKFLOW"
DEFAULT_TIMEOUT = 1800.0
DEFAULT_POLL_INTERVAL = 2.0
DEFAULT_HTTP_TIMEOUT = 30.0
SECTION_KEYS = {"url", "workflow", "bindings", "profiles", "label", "negativePrompt", "negativePromptFile",
                "timeout", "pollInterval", "httpTimeout", "headers", "auth", "token"}
ALIASES = {"negative_prompt": "negativePrompt", "negative_prompt_file": "negativePromptFile",
           "poll_interval": "pollInterval", "http_timeout": "httpTimeout"}


class ComfyConfigError(ValueError):
    """配置存在但不合法（应作为普通错误处理，退出码 1）。"""


class ComfyNotConfigured(Exception):
    """没有 ComfyUI 配置（未配置服务地址或工作流）：按 no-route 处理，退出码 3。"""


def _section_path(path: str | Path | None) -> Path | None:
    """确定要读取的配置文件路径：显式 path -> FORGE_COMFYUI_CONFIG -> 用户配置文件。"""
    if path:
        return Path(path)
    env = (os.environ.get(ENV_CONFIG) or "").strip()
    if env:
        return Path(env)
    return media_config.config_path()


def _read_json(path: Path) -> dict:
    try:
        raw = path.read_bytes()
    except FileNotFoundError:
        return {}
    except OSError as exc:
        raise ComfyConfigError(f"cannot read ComfyUI config {path.name} ({type(exc).__name__})") from None
    if len(raw) > media_config.CONFIG_LIMIT:
        raise ComfyConfigError(f"ComfyUI config {path.name} is larger than 64 KiB")
    try:
        data = json.loads(raw.decode("utf-8-sig"))
    except (ValueError, UnicodeDecodeError):
        raise ComfyConfigError(f"ComfyUI config {path.name} is not valid UTF-8 JSON") from None
    if not isinstance(data, dict):
        raise ComfyConfigError(f"ComfyUI config {path.name} must hold one JSON object")
    return data


def _looks_like_comfyui(data: dict) -> bool:
    return isinstance(data, dict) and any(key in data for key in ("url", "workflow", "bindings", "profiles"))


def _looks_like_full_comfyui(data: dict) -> bool:
    return isinstance(data, dict) and not (set(data) - SECTION_KEYS - set(ALIASES))


def _extract_section(data: dict, name: str, *, explicit_file: bool) -> dict | None:
    """从用户配置或独立配置文件中取出 comfyui 段。"""
    if "comfyui" in data:
        section = data["comfyui"]
        if section is None:
            return None
        if not isinstance(section, dict):
            raise ComfyConfigError(f"{name}: 'comfyui' must be an object")
        return section
    if explicit_file and _looks_like_comfyui(data) and _looks_like_full_comfyui(data):
        return data  # 独立配置文件可直接写 comfyui 段本身（只允许已知的 comfyui 选项）
    return None


def _clean_section(section: dict, *, where: str) -> dict:
    """规范化字段别名并检查未知字段。"""
    clean: dict = {}
    for key, value in section.items():
        canonical = ALIASES.get(key, key)
        if canonical in clean:
            raise ComfyConfigError(f"{where}: both {key!r} and its alias are set")
        clean[canonical] = value
    unknown = set(clean) - SECTION_KEYS
    if unknown:
        raise ComfyConfigError(f"{where}: unknown comfyui option(s) {', '.join(sorted(unknown))}")
    return clean


def _positive_number(value: object, name: str, *, allow_zero: bool = False) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not (value > 0 or (allow_zero and value == 0)):
        raise ComfyConfigError(f"comfyui.{name} must be a positive number")
    return float(value)


def _merge_profile(base: dict, profile_name: str) -> dict:
    profiles = base.get("profiles")
    if profiles is None:
        raise ComfyConfigError(f"no ComfyUI profile named {profile_name!r} (the config has no profiles)")
    if not isinstance(profiles, dict):
        raise ComfyConfigError("comfyui.profiles must be an object")
    if profile_name not in profiles:
        known = ", ".join(sorted(profiles)) or "none"
        raise ComfyConfigError(f"no ComfyUI profile named {profile_name!r} (profiles: {known})")
    profile = profiles[profile_name]
    if not isinstance(profile, dict):
        raise ComfyConfigError(f"comfyui.profiles.{profile_name} must be an object")
    profile = _clean_section(profile, where=f"profiles.{profile_name}")
    if "profiles" in profile:
        raise ComfyConfigError(f"comfyui.profiles.{profile_name} must not nest another profiles table")
    merged = {key: value for key, value in base.items() if key != "profiles"}
    for key, value in profile.items():
        if key == "bindings" and isinstance(merged.get("bindings"), dict) and isinstance(value, dict):
            # profile 提供完整的 bindings 时整体替换，避免把两套工作流的节点映射混在一起
            merged["bindings"] = value
        else:
            merged[key] = value
    merged["profiles"] = profiles
    return merged


def load_comfyui_config(*, config_path: str | Path | None = None, profile: str | None = None,
                        url: str | None = None, workflow: str | None = None,
                        cwd: Path | None = None) -> dict:
    """读取并合并 ComfyUI 配置，返回规范化字典：

    {
      "url": "http://127.0.0.1:8188" | None,
      "workflowPath": Path | None, "workflowName": str | None,
      "bindings": dict, "negativePrompt": str,
      "timeout": 1800.0, "pollInterval": 2.0, "httpTimeout": 30.0,
      "label": "ComfyUI", "profile": profile or None,
      "clientHeaders": {...},          # 含认证头，仅内存使用
      "knownSecrets": [...],           # 用于脱敏
      "source": "config.json" | "env:FORGE_COMFYUI_CONFIG" | "--config"
    }
    未配置（没有 comfyui 段）抛出 ComfyNotConfigured；配置有误抛出 ComfyConfigError。
    """
    cwd = Path(cwd or os.getcwd())
    env_config = (os.environ.get(ENV_CONFIG) or "").strip()
    explicit = config_path is not None or bool(env_config)
    path = _section_path(config_path)
    assert path is not None
    data = _read_json(path)
    section = _extract_section(data, path.name, explicit_file=explicit)
    if section is None:
        # 独立配置文件里直接写了顶层 comfyui 字段但不能构成完整段（例如混入未知键）时给出明确错误
        if explicit and data and _looks_like_comfyui(data) and not _looks_like_full_comfyui(data):
            raise ComfyConfigError(f"{path.name} has ComfyUI options but no 'comfyui' section; wrap them under "
                                   '"comfyui"')
        raise ComfyNotConfigured(f"{path.name} has no 'comfyui' section; {format_install_hint()}")
    where = "comfyui"
    clean = _clean_section(section, where=where)
    if profile:
        clean = _merge_profile(clean, profile)
    base_dir = path.resolve().parent

    # 环境变量与命令行覆盖服务地址和工作流
    resolved_workflow: Path | None = None
    workflow_name: str | None = None
    if clean.get("workflow") is not None:
        if not isinstance(clean["workflow"], str) or not clean["workflow"].strip():
            raise ComfyConfigError("comfyui.workflow must be a non-empty path")
        candidate = Path(clean["workflow"]).expanduser()
        resolved_workflow = candidate if candidate.is_absolute() else (base_dir / candidate)
    env_workflow = (os.environ.get(ENV_WORKFLOW) or "").strip()
    if env_workflow:
        candidate = Path(env_workflow).expanduser()
        resolved_workflow = candidate if candidate.is_absolute() else (cwd / candidate)
    if workflow:
        candidate = Path(workflow).expanduser()
        resolved_workflow = candidate if candidate.is_absolute() else (cwd / candidate)
    if resolved_workflow is not None:
        resolved_workflow = resolved_workflow.resolve()
        workflow_name = resolved_workflow.name

    server_url = clean.get("url")
    if server_url is not None and not isinstance(server_url, str):
        raise ComfyConfigError("comfyui.url must be a string")
    env_url = (os.environ.get(ENV_URL) or "").strip()
    if env_url:
        server_url = env_url
    if url:
        server_url = url

    timeout = _positive_number(clean.get("timeout", DEFAULT_TIMEOUT), "timeout") if "timeout" in clean \
        else DEFAULT_TIMEOUT
    poll_interval = _positive_number(clean.get("pollInterval", DEFAULT_POLL_INTERVAL), "pollInterval") \
        if "pollInterval" in clean else DEFAULT_POLL_INTERVAL
    http_timeout = _positive_number(clean.get("httpTimeout", DEFAULT_HTTP_TIMEOUT), "httpTimeout") \
        if "httpTimeout" in clean else DEFAULT_HTTP_TIMEOUT

    headers_raw = clean.get("headers") or {}
    if not isinstance(headers_raw, dict) or not all(isinstance(k, str) and isinstance(v, str)
                                                    for k, v in headers_raw.items()):
        raise ComfyConfigError("comfyui.headers must be an object of string values")
    client_headers = dict(headers_raw)
    secrets: list[str] = []

    def remember(secret: str) -> None:
        if len(secret) >= 4 and secret not in secrets:
            secrets.append(secret)

    auth = clean.get("auth")
    if auth is not None:
        if not isinstance(auth, dict) or not isinstance(auth.get("header"), str) or not auth["header"]:
            raise ComfyConfigError("comfyui.auth needs an object with 'header' and 'value' (or 'token')")
        header = auth["header"]
        if "value" in auth:
            value = auth["value"]
        elif "token" in auth and isinstance(auth["token"], str):
            value = f"Bearer {auth['token']}"
        else:
            raise ComfyConfigError("comfyui.auth needs 'value' or 'token'")
        if not isinstance(value, str) or not value:
            raise ComfyConfigError("comfyui.auth value must be a non-empty string")
        client_headers[header] = value
        token_part = value.split(" ", 1)[-1]
        remember(token_part)
        if value != token_part:
            remember(value)
    token = clean.get("token")
    if token is not None:
        if not isinstance(token, str) or not token:
            raise ComfyConfigError("comfyui.token must be a non-empty string")
        client_headers.setdefault("Authorization", f"Bearer {token}")
        remember(token)

    # 负向提示词：文件优先于内联文本
    negative = clean.get("negativePrompt") or ""
    if not isinstance(negative, str):
        raise ComfyConfigError("comfyui.negativePrompt must be a string")
    negative_file = clean.get("negativePromptFile")
    if negative_file is not None:
        if not isinstance(negative_file, str) or not negative_file.strip():
            raise ComfyConfigError("comfyui.negativePromptFile must be a non-empty path")
        candidate = Path(negative_file).expanduser()
        candidate = candidate if candidate.is_absolute() else (base_dir / candidate)
        try:
            negative = candidate.read_text(encoding="utf-8-sig")
        except OSError as exc:
            raise ComfyConfigError(f"cannot read comfyui.negativePromptFile {candidate.name} "
                                   f"({type(exc).__name__})") from None

    bindings = clean.get("bindings")
    if bindings is not None and not isinstance(bindings, dict):
        raise ComfyConfigError("comfyui.bindings must be an object")

    label = clean.get("label") if isinstance(clean.get("label"), str) and clean.get("label").strip() else "ComfyUI"
    source = "config.json"
    if config_path is not None:
        source = "--config"
    elif env_config:
        source = f"env:{ENV_CONFIG}"
    return {"url": server_url.strip() if isinstance(server_url, str) and server_url.strip() else None,
            "workflowPath": resolved_workflow, "workflowName": workflow_name,
            "bindings": bindings, "negativePrompt": negative.strip(),
            "timeout": timeout, "pollInterval": poll_interval, "httpTimeout": http_timeout,
            "label": label, "profile": profile, "clientHeaders": client_headers,
            "knownSecrets": secrets, "source": source, "configPath": str(path)}


def format_install_hint() -> str:
    """未配置时给用户的提示（ASCII 安全）。"""
    return ("add a \"comfyui\" section to the user config file (see generate2dmedia references/comfyui.md) "
            "or set FORGE_COMFYUI_CONFIG to a config JSON")

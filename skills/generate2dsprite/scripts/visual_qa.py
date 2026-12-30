#!/usr/bin/env python3
"""Vision-model visual QA gate for sprite frames and sheets (generate2dsprite.visual_qa.v1).

Numeric QC (sheet_qc.py) measures geometry, identity ratios and drift; it cannot judge
hands, fingers or faces. This tool sends bounded contact sheet(s) of a frame set to an
OpenAI-compatible vision chat-completions endpoint and asks for a strict per-frame
verdict: pass / fail / uncertain, four scores (anatomy, hands, face, coherence), coded
issues and a suggested fix. The result is a deterministic JSON report plus a gate exit
code. It is advisory: a vision model can be wrong, and human review is still needed for
final art.

Run from the project root, for example:
  python "<skill-dir>/scripts/visual_qa.py" frames/ --action run --fps 12 --rows 2 --cols 4 --dry-run
  python "<skill-dir>/scripts/visual_qa.py" frames/ --action run --provider siliconflow --report qa/visual_qa.json
  python "<skill-dir>/scripts/visual_qa.py" sheet.png --rows 2 --cols 4 --action walk --fail-on uncertain --json

Provider presets (OpenAI-compatible POST {base_url}/chat/completions, base64 image_url):
  openai       https://api.openai.com/v1                         gpt-4o-mini                 OPENAI_API_KEY
  siliconflow  https://api.siliconflow.cn/v1                     Qwen/Qwen2.5-VL-72B-Instruct SILICONFLOW_API_KEY
  zhipu        https://open.bigmodel.cn/api/paas/v4              glm-4.6v                    ZHIPUAI_API_KEY or ZHIPU_API_KEY
  dashscope    https://dashscope.aliyuncs.com/compatible-mode/v1 qwen-vl-max                 DASHSCOPE_API_KEY
  openrouter   https://openrouter.ai/api/v1                      qwen/qwen2.5-vl-72b-instruct OPENROUTER_API_KEY
  custom       --base-url + --model + --api-key-env (or VISUAL_QA_API_KEY)

Keys come from the environment first, then from the user config file
  Windows    %APPDATA%\\agent-sprite-forge\\config.json
  elsewhere  $XDG_CONFIG_HOME/agent-sprite-forge/config.json (default ~/.config/...)
They are read in-process only: never printed, logged, written to the report/plan or passed
to a redraw child process. A key is the owner's consent to send the images to that provider.

Exit codes: 0 pass (or uncertain with --fail-on fail); 2 QA gate failed; 1 error.
Usage errors, a missing key and HTTP/network failures are errors (1); a reply that cannot
be parsed is NOT an error: the requested frames become uncertain with a 'model_output_invalid'
or 'missing_judgment' issue (so --fail-on uncertain makes CI fail).

Redraw hook: --redraw-cmd runs the command once per failing frame (or once per sheet with
{frame} = -1 when only the whole set fails). Placeholders {sheet}, {frame}, {action},
{report}, {attempt} are shell-quoted and replaced; {report} is the current QA report path
(written before the command runs so the child can read the issues). The command may
overwrite {sheet} in place and/or print regenerated image paths (one per line, or a JSON
object with outputs/output/images/sheet/frames/report keys). Printed images replace the
failed frame in the next QA round (multiple outputs replace it in place); when nothing is
printed and no source changed, QA is not re-run. --max-redraws bounds the number of
command+re-QA rounds. The child environment has secret-looking variables removed.

Only the Python standard library and Pillow are required (Python 3.10+).
"""
from __future__ import annotations

import argparse
import base64
import glob
import hashlib
import http.client
import io
import json
import math
import os
import re
import shlex
import subprocess
import sys
import time
import urllib.error
import urllib.request
import urllib.parse
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable, Sequence

from PIL import Image, ImageDraw, ImageFont

VERSION = "1.0.0"
SCHEMA_REPORT = "generate2dsprite.visual_qa.v1"
SCHEMA_PLAN = "generate2dsprite.visual_qa.plan.v1"
EXIT_PASS = 0
EXIT_ERROR = 1
EXIT_QA_FAIL = 2
DEFAULT_REPORT_NAME = "visual_qa_report.json"
DEFAULT_PLAN_NAME = "visual_qa_plan.json"
DEFAULT_ACTION = "sprite animation"
DEFAULT_THRESHOLD = 0.7
DEFAULT_MAX_FRAMES = 8
DEFAULT_MAX_IMAGE_SIDE = 1536
DEFAULT_CELL_SIZE = 512
DEFAULT_TIMEOUT = 90.0
DEFAULT_RETRIES = 2
DEFAULT_RETRY_BACKOFF = 1.0
DEFAULT_MAX_REDRAWS = 1
DEFAULT_REDRAW_TIMEOUT = 600.0
DEFAULT_TEMPERATURE = 0.0
DEFAULT_MAX_TOKENS = 2400
MAX_RETRY_AFTER = 30.0
MAX_RESPONSE_BYTES = 8 * 1024 * 1024
RAW_LIMIT = 6000
STDOUT_LIMIT = 4000
APP_FOLDER = "agent-sprite-forge"
CONFIG_NAME = "config.json"
CONFIG_LIMIT = 64 * 1024
DEFAULT_REDRAW_PLACEHOLDERS = ("sheet", "frame", "action", "report", "attempt")

IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".gif", ".tif", ".tiff"}

PRESETS: dict[str, dict[str, Any]] = {
    "openai": {"base_url": "https://api.openai.com/v1", "model": "gpt-4o-mini",
               "key_envs": ("OPENAI_API_KEY",)},
    "siliconflow": {"base_url": "https://api.siliconflow.cn/v1", "model": "Qwen/Qwen2.5-VL-72B-Instruct",
                    "key_envs": ("SILICONFLOW_API_KEY",)},
    "zhipu": {"base_url": "https://open.bigmodel.cn/api/paas/v4", "model": "glm-4.6v",
              "key_envs": ("ZHIPUAI_API_KEY", "ZHIPU_API_KEY")},
    "dashscope": {"base_url": "https://dashscope.aliyuncs.com/compatible-mode/v1", "model": "qwen-vl-max",
                  "key_envs": ("DASHSCOPE_API_KEY",)},
    "openrouter": {"base_url": "https://openrouter.ai/api/v1", "model": "qwen/qwen2.5-vl-72b-instruct",
                   "key_envs": ("OPENROUTER_API_KEY",)},
    "custom": {"base_url": "", "model": "", "key_envs": ("VISUAL_QA_API_KEY",)},
}
AUTO_PROVIDERS = ("openai", "siliconflow", "zhipu", "dashscope", "openrouter")
PROVIDER_CHOICES = ("auto",) + AUTO_PROVIDERS + ("custom",)
# Every key variable this repo knows about (the media keys are stripped from the redraw
# child environment too, so a child never receives an unrelated API key by accident).
KNOWN_KEY_ENVS = (
    "OPENAI_API_KEY", "SILICONFLOW_API_KEY", "ZHIPUAI_API_KEY", "ZHIPU_API_KEY",
    "DASHSCOPE_API_KEY", "OPENROUTER_API_KEY", "VISUAL_QA_API_KEY",
    "GEMINI_API_KEY", "GOOGLE_API_KEY", "XAI_API_KEY", "ARK_API_KEY", "FAL_KEY", "VOLCENGINE_ARK_API_KEY",
)
SECRET_ENV_RE = re.compile(r"(?:^|_)(?:API_?KEY|TOKEN|SECRET|PASSWORD|KEY)$", re.IGNORECASE)

DIMENSIONS = ("anatomy", "hands", "face", "coherence")
VERDICT_RANK = {"pass": 0, "uncertain": 1, "fail": 2}
SEVERITY_RANK = {"low": 0, "medium": 1, "high": 2}
SCORE_ALIASES = {
    "anatomy": ("anatomy", "body", "limbs"),
    "hands": ("hands", "hand"),
    "face": ("face", "faces", "head"),
    "coherence": ("coherence", "pose", "action", "consistency"),
}
ALLOWED_ISSUE_CODES = (
    "extra_hand", "missing_hand", "extra_finger", "missing_finger", "fused_fingers", "hand_anatomy",
    "face_structure", "eye_issue", "mouth_issue", "face_drift", "identity_drift",
    "limb_issue", "prop_issue", "prop_length", "pose_mismatch", "action_unclear",
    "frame_drift", "consistency_drift", "other",
)
NOT_PROVEN = [
    "Vision-model QA is advisory: a model can miss a defect or report one that is not there, especially on tiny, pixel-art or occluded figures.",
    "The model sees only the bounded images sent (contact sheets downsample each cell); details below that resolution are not judged.",
    "A passing visual QA report does not approve anatomy, motion or art quality; human review of final art is still required.",
    "Numeric QC (sheet_qc.py) is still needed: it checks spill, identity ratios, slider drift and timing that a vision model cannot measure.",
]


class QaError(ValueError):
    """A user-facing problem, printed as one redacted 'error: ...' line and exit 1."""


# --------------------------------------------------------------------------- small helpers

def _now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _text(value: Any) -> str | None:
    return value.strip() if isinstance(value, str) and value.strip() else None


def _clean_text(value: Any, limit: int) -> str:
    if value is None:
        return ""
    text = value if isinstance(value, str) else str(value)
    text = re.sub(r"\s+", " ", text).strip()
    if len(text) > limit:
        text = text[: max(0, limit - 3)].rstrip() + "..."
    return text


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _file_sha256(path: Path) -> str | None:
    try:
        digest = hashlib.sha256()
        with open(path, "rb") as stream:
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(chunk)
        return digest.hexdigest()
    except OSError:
        return None


class _Parser(argparse.ArgumentParser):
    """argparse with the gate's exit-code contract: usage errors are errors (exit 1), not 2."""

    def error(self, message: str) -> None:  # type: ignore[override]
        self.print_usage(sys.stderr)
        self.exit(EXIT_ERROR, f"error: {message}\n")


# --------------------------------------------------------------------------- config and secrets

def config_path() -> Path:
    """User-level config: %APPDATA%\\agent-sprite-forge\\config.json on Windows,
    $XDG_CONFIG_HOME (default ~/.config)/agent-sprite-forge/config.json elsewhere."""
    if os.name == "nt":
        base = (os.environ.get("APPDATA") or "").strip()
        root = Path(base) if base else Path.home() / "AppData" / "Roaming"
    else:
        base = (os.environ.get("XDG_CONFIG_HOME") or "").strip()
        root = Path(base) if base and os.path.isabs(base) else Path.home() / ".config"
    return root / APP_FOLDER / CONFIG_NAME


def load_config(path_override: str | None = None) -> tuple[dict, Path]:
    """Return (settings, path). A missing default file is fine; an explicit --config that
    is missing, or any unreadable/malformed file, is an error (never quoting its content)."""
    path = Path(path_override).expanduser() if path_override else config_path()
    try:
        with open(path, "rb") as stream:
            raw = stream.read(CONFIG_LIMIT + 1)
    except FileNotFoundError:
        if path_override:
            raise QaError(f"config file not found: {path}") from None
        return {}, path
    except OSError as exc:
        raise QaError(f"the user config file cannot be read ({type(exc).__name__}): {path}") from None
    if len(raw) > CONFIG_LIMIT:
        raise QaError(f"the user config file is larger than 64 KiB: {path}")
    try:
        data = json.loads(raw.decode("utf-8-sig"))
    except (UnicodeDecodeError, ValueError):
        raise QaError(f"the user config file is not valid UTF-8 JSON: {path}") from None
    if not isinstance(data, dict):
        raise QaError(f"the user config file must hold one JSON object: {path}")
    return data, path


def _vision_config(config: dict) -> dict:
    vision = config.get("vision")
    if vision is None:
        return {}
    if not isinstance(vision, dict):
        raise QaError("config field 'vision' must be an object")
    return vision


def secret_env_names(config: dict | None = None, extra_names: Iterable[str] = ()) -> set[str]:
    """Environment variable names whose values must never be printed or passed to a child."""
    names = {name.upper() for name in KNOWN_KEY_ENVS}
    names |= {str(name).upper() for name in extra_names if name}
    for name in os.environ:
        if SECRET_ENV_RE.search(name):
            names.add(name.upper())
    if isinstance(config, dict):
        for name, value in config.items():
            if isinstance(value, str) and SECRET_ENV_RE.search(str(name)):
                names.add(str(name).upper())
    return names


def collect_secrets(config: dict | None, extra_names: Iterable[str] = (), api_key: str | None = None) -> list[str]:
    """Every secret value available to this process, for redaction only. Never printed."""
    names = secret_env_names(config, extra_names)
    values: list[str] = []

    def add(value: Any) -> None:
        if isinstance(value, str):
            value = value.strip()
            if len(value) >= 6 and value not in values:
                values.append(value)

    add(api_key)
    for name in sorted(names):
        add(os.environ.get(name))
        if isinstance(config, dict):
            add(config.get(name))
    if isinstance(config, dict):
        for name, value in config.items():
            if SECRET_ENV_RE.search(str(name)):
                add(value)
    return sorted(values, key=len, reverse=True)


class Redactor:
    """Replace known secret values with ***REDACTED*** in anything stored or printed."""

    def __init__(self, secrets: Iterable[str]):
        self.secrets = [secret for secret in secrets if secret]
        self.secrets.sort(key=len, reverse=True)

    def text(self, value: Any) -> str:
        result = str(value)
        for secret in self.secrets:
            if secret in result:
                result = result.replace(secret, "***REDACTED***")
        return result

    def data(self, value: Any) -> Any:
        if isinstance(value, str):
            return self.text(value)
        if isinstance(value, list):
            return [self.data(item) for item in value]
        if isinstance(value, tuple):
            return [self.data(item) for item in value]
        if isinstance(value, dict):
            return {self.text(str(key)): self.data(item) for key, item in value.items()}
        return value

    def json_text(self, document: Any, *, indent: int | None = 2) -> str:
        text = json.dumps(self.data(document), ensure_ascii=False, indent=indent)
        # Safety net for values not embedded in the document structure. Skipping secrets
        # with JSON-significant characters keeps the output valid JSON; redactor.data
        # already replaced those inside strings.
        for secret in self.secrets:
            if secret in text and not any(ch in secret for ch in '"\\\n\r\t'):
                text = text.replace(secret, "***REDACTED***")
        return text


def child_environment(config: dict | None, extra_names: Iterable[str] = ()) -> dict[str, str]:
    """The current environment minus every secret-looking variable, for redraw children."""
    names = secret_env_names(config, extra_names)
    return {key: value for key, value in os.environ.items() if key.upper() not in names}


# --------------------------------------------------------------------------- provider resolution

@dataclass
class ProviderConfig:
    name: str
    base_url: str
    endpoint: str
    model: str
    api_key: str | None = None
    key_source: str | None = None  # "environment:VAR" or "config:VAR" or None; never the key
    key_envs: tuple[str, ...] = ()

    def public(self) -> dict:
        return {"name": self.name, "model": self.model, "base_url": self.base_url,
                "endpoint": self.endpoint, "key_source": self.key_source}


def _lookup_key(provider: str, config: dict, api_key_env: str | None = None) -> tuple[str | None, str | None, str | None]:
    """(key, source, variable): the environment first, then the config file's top-level fields."""
    names = (api_key_env,) if api_key_env else tuple(PRESETS[provider]["key_envs"])
    for name in names:
        value = _text(os.environ.get(name))
        if value:
            return value, "environment", name
    for name in names:
        value = _text(config.get(name))
        if value:
            return value, "config", name
    return None, None, None


def resolve_provider(args: argparse.Namespace, config: dict, *, dry_run: bool) -> ProviderConfig:
    """Resolve provider, base URL, model and key (never exposing the key)."""
    vision = _vision_config(config)
    api_key_env = _text(getattr(args, "api_key_env", None)) or _text(vision.get("api_key_env"))

    explicit: str | None = None
    requested = getattr(args, "provider", "auto")
    if requested and requested != "auto":
        explicit = requested
    if explicit is None:
        env_provider = _text(os.environ.get("VISUAL_QA_PROVIDER"))
        if env_provider:
            env_provider = env_provider.lower()
            if env_provider not in PRESETS:
                raise QaError(f"VISUAL_QA_PROVIDER must be one of {', '.join(PRESETS)}; got {env_provider!r}")
            explicit = env_provider
    if explicit is None:
        cfg_provider = _text(vision.get("provider"))
        if cfg_provider and cfg_provider.lower() != "auto":
            cfg_provider = cfg_provider.lower()
            if cfg_provider not in PRESETS:
                raise QaError(f"config vision.provider must be one of {', '.join(PRESETS)}; got {cfg_provider!r}")
            explicit = cfg_provider
    if explicit is None:
        # Pick the first provider that has a key, so a user with one configured key needs no flags.
        for candidate in AUTO_PROVIDERS:
            if _lookup_key(candidate, config, api_key_env)[0]:
                explicit = candidate
                break
        if explicit is None:
            explicit = "custom" if api_key_env else "openai"

    preset = PRESETS[explicit]
    base_url = (_text(getattr(args, "base_url", None)) or _text(vision.get("base_url")) or preset["base_url"]).strip()
    if not base_url:
        raise QaError("--base-url is required for --provider custom (or set vision.base_url in the config file)")
    if not re.match(r"^https?://", base_url, re.IGNORECASE):
        raise QaError(f"base URL must start with http:// or https://; got {base_url!r}")
    endpoint = base_url.rstrip("/")
    if not endpoint.endswith("/chat/completions"):
        endpoint += "/chat/completions"

    model = _text(getattr(args, "model", None)) or _text(os.environ.get("VISUAL_QA_MODEL"))
    if not model:
        models = vision.get("models")
        if isinstance(models, dict):
            model = _text(models.get(explicit)) or _text(models.get(f"visual-qa-{explicit}"))
    if not model:
        model = _text(vision.get("model"))
    if not model:
        models_top = config.get("models")
        if isinstance(models_top, dict):
            model = _text(models_top.get("visual-qa"))
    if not model:
        model = preset["model"]
    if not model:
        raise QaError("no vision model configured: pass --model, set VISUAL_QA_MODEL, or set vision.model in the config file")

    key, source, variable = _lookup_key(explicit, config, api_key_env)
    names = (api_key_env,) if api_key_env else tuple(preset["key_envs"])
    if not key and not dry_run:
        raise QaError(
            f"no API key configured for vision provider '{explicit}': set {' or '.join(names)} in the environment "
            f"or add it to the user config file {config_path()} (or pass --api-key-env NAME)")
    key_source = f"{source}:{variable}" if key else None
    return ProviderConfig(name=explicit, base_url=base_url, endpoint=endpoint, model=model,
                          api_key=key, key_source=key_source, key_envs=tuple(names))


# --------------------------------------------------------------------------- validators and settings

def _choice(choices: Sequence[str]):
    def validate(value: Any, name: str) -> str:
        text = str(value).strip().lower()
        if text not in choices:
            raise QaError(f"{name} must be one of {', '.join(choices)}; got {value!r}")
        return text
    return validate


def _v_int(minimum: int, maximum: int | None = None):
    def validate(value: Any, name: str) -> int:
        if isinstance(value, bool):
            raise QaError(f"{name} must be an integer; got {value!r}")
        if isinstance(value, float):
            if not value.is_integer():
                raise QaError(f"{name} must be an integer; got {value!r}")
            value = int(value)
        try:
            number = int(value)
        except (TypeError, ValueError):
            raise QaError(f"{name} must be an integer; got {value!r}") from None
        if number < minimum:
            raise QaError(f"{name} must be >= {minimum}; got {number}")
        if maximum is not None and number > maximum:
            raise QaError(f"{name} must be <= {maximum}; got {number}")
        return number
    return validate


def _v_float(minimum: float | None = None, maximum: float | None = None, *, exclusive_min: bool = False):
    def validate(value: Any, name: str) -> float:
        if isinstance(value, bool):
            raise QaError(f"{name} must be a number; got {value!r}")
        try:
            number = float(value)
        except (TypeError, ValueError):
            raise QaError(f"{name} must be a number; got {value!r}") from None
        if not math.isfinite(number):
            raise QaError(f"{name} must be a finite number; got {value!r}")
        if minimum is not None and (number <= minimum if exclusive_min else number < minimum):
            raise QaError(f"{name} must be {'>' if exclusive_min else '>='} {minimum:g}; got {number:g}")
        if maximum is not None and number > maximum:
            raise QaError(f"{name} must be <= {maximum:g}; got {number:g}")
        return number
    return validate


def resolve_settings(args: argparse.Namespace, config: dict) -> dict:
    """CLI flag > config 'vision' field > default, validated."""
    vision = _vision_config(config)

    def pick(cli: Any, key: str, default: Any, validator) -> Any:
        if cli is not None:
            return validator(cli, "--" + key.replace("_", "-"))
        if key in vision:
            return validator(vision[key], f"config vision.{key}")
        return default

    settings = {
        "threshold": pick(getattr(args, "threshold", None), "threshold", DEFAULT_THRESHOLD, _v_float(0.0, 1.0)),
        "fail_on": pick(getattr(args, "fail_on", None), "fail_on", "fail", _choice(("fail", "uncertain"))),
        "max_frames": pick(getattr(args, "max_frames", None), "max_frames", DEFAULT_MAX_FRAMES, _v_int(1)),
        "max_image_side": pick(getattr(args, "max_image_side", None), "max_image_side", DEFAULT_MAX_IMAGE_SIDE, _v_int(128, 8192)),
        "cell_size": pick(getattr(args, "cell_size", None), "cell_size", DEFAULT_CELL_SIZE, _v_int(64, 4096)),
        "layout_requested": pick(getattr(args, "layout", None), "layout", "auto", _choice(("auto", "contact", "frames"))),
        "image_detail": pick(getattr(args, "image_detail", None), "image_detail", "auto", _choice(("auto", "low", "high"))),
        "timeout": pick(getattr(args, "timeout", None), "timeout", DEFAULT_TIMEOUT, _v_float(0.0, exclusive_min=True)),
        "retries": pick(getattr(args, "retries", None), "retries", DEFAULT_RETRIES, _v_int(0, 10)),
        "retry_backoff": pick(getattr(args, "retry_backoff", None), "retry_backoff", DEFAULT_RETRY_BACKOFF, _v_float(0.0)),
        "max_redraws": pick(getattr(args, "max_redraws", None), "max_redraws", DEFAULT_MAX_REDRAWS, _v_int(0, 10)),
        "redraw_timeout": pick(getattr(args, "redraw_timeout", None), "redraw_timeout", DEFAULT_REDRAW_TIMEOUT, _v_float(0.0, exclusive_min=True)),
        "temperature": pick(getattr(args, "temperature", None), "temperature", DEFAULT_TEMPERATURE, _v_float(0.0, 2.0)),
        "max_tokens": pick(getattr(args, "max_tokens", None), "max_tokens", DEFAULT_MAX_TOKENS, _v_int(0, 100000)),
    }
    return settings


# --------------------------------------------------------------------------- frames and input discovery

@dataclass
class Frame:
    index: int
    source: Path
    rows: int = 1
    cols: int = 1
    cell_index: int = 0
    cell: tuple[int, int] | None = None


def _natural_key(path: Path) -> list[Any]:
    parts = re.split(r"(\d+)", str(path))
    return [int(part) if part.isdigit() else part.lower() for part in parts]


def _dir_images(directory: Path, recursive: bool) -> list[Path]:
    iterator = directory.rglob("*") if recursive else directory.iterdir()
    files = [p for p in iterator if p.is_file() and p.suffix.lower() in IMAGE_EXTENSIONS]
    return sorted(files, key=lambda p: _natural_key(p.relative_to(directory)))


def discover_inputs(raw_inputs: Sequence[str], recursive: bool) -> list[Path]:
    """Expand files, directories and glob patterns into an ordered, de-duplicated image list."""
    found: list[Path] = []
    seen: set[str] = set()

    def add(path: Path) -> None:
        key = os.path.normcase(str(path.resolve()))
        if key not in seen:
            seen.add(key)
            found.append(path)

    for raw in raw_inputs:
        pattern = str(raw).strip()
        if not pattern:
            continue
        if any(ch in pattern for ch in "*?["):
            matches = [Path(item) for item in glob.glob(pattern, recursive=recursive)]
            files: list[Path] = []
            for match in matches:
                if match.is_dir():
                    files.extend(_dir_images(match, recursive))
                elif match.is_file() and match.suffix.lower() in IMAGE_EXTENSIONS:
                    files.append(match)
            if not files:
                raise QaError(f"no images matched input pattern: {raw}")
            for path in sorted(files, key=_natural_key):
                add(path)
        else:
            path = Path(pattern)
            if path.is_dir():
                files = _dir_images(path, recursive)
                if not files:
                    raise QaError(f"no images found in directory: {raw}")
                for item in files:
                    add(item)
            elif path.is_file():
                add(path)
            else:
                raise QaError(f"input not found: {raw}")
    if not found:
        raise QaError("no input images")
    return found


def _grid_bounds(size: int, count: int) -> list[int]:
    """Half-up rounding of i*size/count, the same grid rule as the rest of the skill."""
    return [int(math.floor(index * size / count + 0.5)) for index in range(count + 1)]


def build_frames(files: Sequence[Path], rows: int, cols: int) -> list[Frame]:
    frames: list[Frame] = []
    for path in files:
        try:
            with Image.open(path) as image:
                width, height = image.size
        except Exception as exc:  # Pillow raises many types for bad files
            raise QaError(f"cannot read image {path}: {exc}") from None
        if width < cols or height < rows:
            raise QaError(f"{path.name} is {width}x{height}; cannot slice into {rows} rows x {cols} columns")
        if rows == 1 and cols == 1:
            frames.append(Frame(index=len(frames), source=path))
        else:
            for cell_index in range(rows * cols):
                r, c = divmod(cell_index, cols)
                frames.append(Frame(index=len(frames), source=path, rows=rows, cols=cols,
                                    cell_index=cell_index, cell=(r, c)))
    if not frames:
        raise QaError("no frames to review")
    return frames


def load_frame_rgba(frame: Frame) -> Image.Image:
    try:
        with Image.open(frame.source) as image:
            image.load()
            rgba = image.convert("RGBA")
    except Exception as exc:
        raise QaError(f"cannot read image {frame.source}: {exc}") from None
    if frame.rows * frame.cols > 1:
        width, height = rgba.size
        if width < frame.cols or height < frame.rows:
            raise QaError(f"{frame.source.name} is {width}x{height}; cannot slice into {frame.rows} rows x {frame.cols} columns")
        xs = _grid_bounds(width, frame.cols)
        ys = _grid_bounds(height, frame.rows)
        r, c = divmod(frame.cell_index, frame.cols)
        rgba = rgba.crop((xs[c], ys[r], xs[c + 1], ys[r + 1]))
    return rgba


def load_reference_image(path: Path) -> Image.Image:
    if not path.is_file():
        raise QaError(f"reference image not found: {path}")
    try:
        with Image.open(path) as image:
            image.load()
            return image.convert("RGBA")
    except Exception as exc:
        raise QaError(f"cannot read reference image {path}: {exc}") from None


# --------------------------------------------------------------------------- contact sheets and image packing

CHECKER_A = (214, 214, 218)
CHECKER_B = (176, 176, 182)
CHECKER_STEP = 16
LABEL_BG = (24, 26, 32)
LABEL_FG = (245, 245, 245)
SHEET_BG = (20, 21, 26)


def contact_grid(count: int) -> tuple[int, int]:
    """(rows, cols) of a contact sheet for ``count`` frames."""
    if count < 1:
        return (0, 0)
    cols = max(1, int(math.ceil(math.sqrt(count))))
    rows = int(math.ceil(count / cols))
    return (rows, cols)


def _load_font(px: int):
    try:
        return ImageFont.load_default(size=max(8, px))
    except TypeError:  # older Pillow without a size argument
        return ImageFont.load_default()


def _composite_on_checker(image: Image.Image) -> Image.Image:
    """Flatten RGBA over a neutral checkerboard so dark and light art both stay visible."""
    rgba = image.convert("RGBA")
    width, height = rgba.size
    background = Image.new("RGBA", (width, height), CHECKER_A + (255,))
    draw = ImageDraw.Draw(background)
    for y in range(0, height, CHECKER_STEP):
        for x in range(0, width, CHECKER_STEP):
            if ((x // CHECKER_STEP) + (y // CHECKER_STEP)) % 2:
                draw.rectangle((x, y, min(x + CHECKER_STEP - 1, width - 1), min(y + CHECKER_STEP - 1, height - 1)),
                               fill=CHECKER_B + (255,))
    return Image.alpha_composite(background, rgba).convert("RGB")


def _fit_single(image: Image.Image, max_side: int) -> Image.Image:
    """Composite a single frame over the checkerboard and cap its longest side."""
    rgba = image.convert("RGBA")
    width, height = rgba.size
    scale = min(1.0, max_side / max(width, height))
    if scale < 1.0:
        rgba = rgba.resize((max(1, int(round(width * scale))), max(1, int(round(height * scale)))),
                           Image.Resampling.LANCZOS)
    return _composite_on_checker(rgba)


def render_contact_sheet(entries: Sequence[tuple[int, Image.Image]], *, max_side: int = DEFAULT_MAX_IMAGE_SIDE,
                         cell_size: int = DEFAULT_CELL_SIZE, label_prefix: str = "F") -> Image.Image:
    """A bounded, labelled contact sheet: one cell per frame, read left-to-right, top-to-bottom.

    Each cell has a dark label band ("F<frame>"), a checkerboard background and the frame
    scaled to fit. The whole sheet is at most ``max_side`` pixels on either side.
    """
    count = len(entries)
    if count < 1:
        raise QaError("a contact sheet needs at least one frame")
    rows, cols = contact_grid(count)
    margin = max(4, min(12, max_side // 128))
    gap = max(4, min(10, max_side // 160))
    max_cell_w = (max_side - 2 * margin - (cols - 1) * gap) // cols
    max_cell_h = (max_side - 2 * margin - (rows - 1) * gap) // rows
    cell_w = min(cell_size, max_cell_w)
    cell_h = min(cell_size, max_cell_h)
    if cell_w < 48 or cell_h < 48:
        raise QaError(f"--max-image-side {max_side} is too small for a {rows}x{cols} contact sheet; raise it or lower --max-frames")
    label_h = max(18, min(34, int(round(cell_h * 0.07))))
    font_px = max(11, label_h - 10)
    font = _load_font(font_px)
    width = 2 * margin + cols * cell_w + (cols - 1) * gap
    height = 2 * margin + rows * cell_h + (rows - 1) * gap
    sheet = Image.new("RGB", (width, height), SHEET_BG)
    draw = ImageDraw.Draw(sheet)
    for position, (frame_index, image) in enumerate(entries):
        row, col = divmod(position, cols)
        x0 = margin + col * (cell_w + gap)
        y0 = margin + row * (cell_h + gap)
        draw.rectangle((x0, y0, x0 + cell_w - 1, y0 + label_h - 1), fill=LABEL_BG)
        label = f"{label_prefix}{frame_index}"
        bbox = draw.textbbox((0, 0), label, font=font)
        text_h = bbox[3] - bbox[1]
        draw.text((x0 + 8, y0 + max(1, (label_h - text_h) // 2 - bbox[1])), label, fill=LABEL_FG, font=font)
        area_w, area_h = cell_w, cell_h - label_h
        checker = Image.new("RGB", (area_w, area_h), CHECKER_A)
        cdraw = ImageDraw.Draw(checker)
        for yy in range(0, area_h, CHECKER_STEP):
            for xx in range(0, area_w, CHECKER_STEP):
                if ((xx // CHECKER_STEP) + (yy // CHECKER_STEP)) % 2:
                    cdraw.rectangle((xx, yy, min(xx + CHECKER_STEP - 1, area_w - 1), min(yy + CHECKER_STEP - 1, area_h - 1)),
                                    fill=CHECKER_B)
        rgba = image.convert("RGBA")
        fit = min(area_w / rgba.width, area_h / rgba.height)
        fit_w = max(1, int(round(rgba.width * fit)))
        fit_h = max(1, int(round(rgba.height * fit)))
        if (fit_w, fit_h) != rgba.size:
            rgba = rgba.resize((fit_w, fit_h), Image.Resampling.LANCZOS)
        cell = checker.convert("RGBA")
        cell.alpha_composite(rgba, ((area_w - fit_w) // 2, (area_h - fit_h) // 2))
        sheet.paste(cell.convert("RGB"), (x0, y0 + label_h))
    return sheet


def encode_png(image: Image.Image) -> bytes:
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


# --------------------------------------------------------------------------- prompts

def system_prompt(threshold: float) -> str:
    example = ('{"overall": "pass|fail|uncertain", "summary": "one or two sentences", '
               '"frames": [{"frame": 0, "verdict": "pass|fail|uncertain", '
               '"scores": {"anatomy": 1.0, "hands": 1.0, "face": 1.0, "coherence": 1.0}, '
               '"issues": [{"code": "extra_finger", "severity": "high", "detail": "what is wrong and where"}], '
               '"suggested_fix": "one concrete redraw instruction, or empty string"}]}')
    return "\n".join([
        "You are a strict visual QA reviewer for 2D game sprites and animation frames.",
        "You check what numeric tools cannot: hands and fingers, faces, pose and action coherence, limbs and props, and drift between frames.",
        "",
        "Rules:",
        "1. Judge only what is visible in the images supplied. If a required body part is hidden (back view, behind the body, outside the crop) or too small to inspect, do not invent a defect: use verdict 'uncertain' and explain why.",
        "2. Hands: count hands carefully. Look for extra or missing hands, extra or missing fingers, fused fingers, thumbs on the wrong side, a grip that does not close on the prop, a wrist bending the wrong way.",
        "3. Face: head structure and jaw intact, two eyes (unless the design says otherwise), eyes looking the same direction and placed correctly, a mouth where expected, no melted or extra features.",
        "4. Pose and action: the pose must read as the requested action and the frame must belong to that action's arc.",
        "5. Limbs and props: exactly the right number of arms and legs, attached at plausible joints, no impossible bends; a weapon or prop keeps its length, shape and grip.",
        "6. Consistency: compare each frame with the reference frame/contact sheet and with neighbouring frames; flag identity, proportion, scale, colour, facing, costume or prop-length drift.",
        "7. Report real defects only; do not fail a frame for style, rendering finish or a choice the design clearly intends. Do not flag something that is not visible.",
        "",
        "Scores: give four numbers from 0.0 to 1.0 for every frame (1.0 = no defect found, 0.0 = severe defect):",
        "  anatomy = body, limbs, joints and props; hands = hand and finger anatomy; face = face structure and features; coherence = pose, action and frame-to-frame consistency.",
        f"A score below {threshold:g} counts as a defect. Use issue severities 'low', 'medium' or 'high'; a 'high' issue is a defect that must be redrawn.",
        "Frame verdict: 'pass' when no defect is found, 'fail' when a defect must be fixed, 'uncertain' when the frame cannot be confirmed (hidden/too small) without calling it a defect.",
        "",
        "Reply with ONE JSON object only. No markdown code fence, no text before or after it. Exact shape:",
        example,
        "",
        "Allowed issue codes: " + ", ".join(ALLOWED_ISSUE_CODES) + ". Use 'other' only when none of the others fits.",
        "The 'frames' array must contain exactly one entry per requested frame number, in the requested order, with the requested frame number in 'frame'.",
    ])


def _frames_label(frames: Sequence[int]) -> str:
    if not frames:
        return "(none)"
    ordered = list(frames)
    if ordered == list(range(ordered[0], ordered[-1] + 1)):
        return f"{ordered[0]}-{ordered[-1]}" if len(ordered) > 1 else str(ordered[0])
    return ", ".join(str(item) for item in ordered)


def describe_image(image: "PreparedImage") -> str:
    if image.kind == "reference":
        return "approved reference design (identity, proportions, colours and props; not a frame to review)"
    if image.kind == "reference_contact_sheet":
        rows, cols = image.grid or contact_grid(len(image.frames))
        return (f"reference contact sheet of already-reviewed frames {_frames_label(image.frames)} "
                f"({cols} columns x {rows} rows); use it to spot drift")
    if image.kind == "reference_frame":
        return f"reference image of already-reviewed frame {image.frames[0]}; use it to spot drift"
    if image.kind == "contact_sheet":
        rows, cols = image.grid or contact_grid(len(image.frames))
        return (f"contact sheet of frames {_frames_label(image.frames)} ({len(image.frames)} cells; "
                f"{cols} columns x {rows} rows; read left-to-right then top-to-bottom; each cell is labelled F<frame number>)")
    name = Path(image.source_paths[0]).name if image.source_paths else ""
    where = f" ({name})" if name else ""
    return f"frame {image.frames[0]}{where} shown as a single frame image"


def build_user_prompt(*, images: Sequence["PreparedImage"], batch: Sequence[int], total_frames: int, action: str,
                      fps: float | None, expected_frames: int | None, threshold: float,
                      round_index: int = 0) -> str:
    lines: list[str] = []
    lines.append(f'Review sprite animation frames for the action: "{action}".')
    meta = f"Total frames in the set: {total_frames}."
    if fps:
        meta += f" Target playback: {fps:g} fps."
    if expected_frames is not None:
        meta += f" Expected frame count: {expected_frames}."
    lines.append(meta)
    lines.append("")
    lines.append("Images in this request, in order:")
    for position, image in enumerate(images, start=1):
        lines.append(f"- Image {position}: {describe_image(image)}")
    lines.append("")
    if round_index > 0:
        lines.append("Some frames were redrawn after the previous review. Judge the images as they are now and use the reference images for consistency.")
    lines.append("For every frame check: (1) hands: number of hands, finger count, fused/missing fingers, grip and wrist direction; "
                 "(2) face: head structure, eyes (count, placement, gaze), mouth, jaw, identity; "
                 "(3) pose and action coherence: the pose reads as the requested action; "
                 "(4) limb and prop integrity: the right number of arms and legs, attached, plausible joints, prop length and grip; "
                 "(5) frame-to-frame drift against the reference frame/contact sheet and neighbours: identity, proportions, scale, colours, facing, costume and prop length.")
    lines.append("")
    lines.append("Review exactly these frames: " + ", ".join(str(index) for index in batch) +
                 ". The JSON 'frames' array must contain exactly one entry for each of these frame numbers, using these numbers in the 'frame' field.")
    lines.append(f"Scores run from 0.0 to 1.0; a score below {threshold:g} counts as a defect. "
                 "Use verdict 'uncertain' when a required part is hidden, outside the crop or too small to judge; do not invent defects.")
    lines.append("")
    lines.append("Return the JSON object now: no markdown fence, no prose before or after the JSON.")
    return "\n".join(lines)


# --------------------------------------------------------------------------- request packing

@dataclass
class PreparedImage:
    image_id: str
    role: str  # "reference" | "target"
    kind: str  # reference | reference_contact_sheet | reference_frame | contact_sheet | frame
    frames: list[int]
    source_paths: list[str]
    width: int
    height: int
    png: bytes
    sha256: str
    grid: tuple[int, int] | None = None

    def meta(self) -> dict:
        return {
            "image_id": self.image_id, "role": self.role, "kind": self.kind, "frames": list(self.frames),
            "source_paths": list(self.source_paths), "width": self.width, "height": self.height,
            "bytes": len(self.png), "sha256": self.sha256, "mime": "image/png",
        }


@dataclass
class RequestSpec:
    index: int
    round: int
    frames: list[int]
    images: list[PreparedImage]
    layout: str
    system_prompt: str
    user_prompt: str


@dataclass
class RoundOptions:
    action: str
    fps: float | None
    expected_frames: int | None
    threshold: float
    max_frames: int
    max_image_side: int
    cell_size: int
    layout: str
    image_detail: str
    reference_image: Image.Image | None = None
    reference_path: str | None = None


def resolve_layout(requested: str, total_frames: int) -> str:
    """auto -> single (one frame) or contact (several); otherwise the requested layout."""
    if requested == "auto":
        return "single" if total_frames == 1 else "contact"
    return requested


def _copy_image(image: PreparedImage, image_id: str, *, role: str | None = None, kind: str | None = None,
                frames: list[int] | None = None) -> PreparedImage:
    return PreparedImage(
        image_id=image_id, role=role or image.role, kind=kind or image.kind,
        frames=list(image.frames if frames is None else frames), source_paths=list(image.source_paths),
        width=image.width, height=image.height, png=image.png, sha256=image.sha256,
        grid=image.grid,
    )


def prepare_requests(frames: Sequence[Frame], opts: RoundOptions, *, round_index: int = 0) -> list[RequestSpec]:
    """Build bounded requests: contact sheet(s) or individual frames, with reference images."""
    total = len(frames)
    if total < 1:
        raise QaError("no frames to review")
    layout = resolve_layout(opts.layout, total)
    batches = [list(range(start, min(start + opts.max_frames, total))) for start in range(0, total, opts.max_frames)]
    counter = {"n": 0}

    def next_id() -> str:
        counter["n"] += 1
        return f"r{round_index}_img_{counter['n']:02d}"

    user_reference: PreparedImage | None = None
    if opts.reference_image is not None:
        rgb = _fit_single(opts.reference_image, opts.max_image_side)
        png = encode_png(rgb)
        source = str(opts.reference_path) if opts.reference_path else ""
        user_reference = PreparedImage("", "reference", "reference", [], [source], rgb.width, rgb.height,
                                       png, _sha256_bytes(png))

    first_targets: list[PreparedImage] | None = None
    first_batch: list[int] = []
    requests: list[RequestSpec] = []
    for batch_index, batch in enumerate(batches):
        targets: list[PreparedImage] = []
        if layout == "frames":
            for frame_index in batch:
                rgb = _fit_single(load_frame_rgba(frames[frame_index]), opts.max_image_side)
                png = encode_png(rgb)
                targets.append(PreparedImage("", "target", "frame", [frame_index], [str(frames[frame_index].source)],
                                             rgb.width, rgb.height, png, _sha256_bytes(png)))
        elif layout == "single":
            frame_index = batch[0]
            rgb = _fit_single(load_frame_rgba(frames[frame_index]), opts.max_image_side)
            png = encode_png(rgb)
            targets.append(PreparedImage("", "target", "frame", [frame_index], [str(frames[frame_index].source)],
                                         rgb.width, rgb.height, png, _sha256_bytes(png)))
        else:
            entries = [(frame_index, load_frame_rgba(frames[frame_index])) for frame_index in batch]
            sheet = render_contact_sheet(entries, max_side=opts.max_image_side, cell_size=opts.cell_size)
            png = encode_png(sheet)
            sources: list[str] = []
            for frame_index in batch:
                source = str(frames[frame_index].source)
                if source not in sources:
                    sources.append(source)
            targets.append(PreparedImage("", "target", "contact_sheet", list(batch), sources,
                                         sheet.width, sheet.height, png, _sha256_bytes(png),
                                         grid=contact_grid(len(batch))))
        if batch_index == 0:
            first_targets = targets
            first_batch = list(batch)

        images: list[PreparedImage] = []
        if user_reference is not None:
            images.append(_copy_image(user_reference, next_id(), role="reference", kind="reference", frames=[]))
        if batch_index > 0 and first_targets:
            base = first_targets[0]
            if base.kind == "contact_sheet":
                images.append(_copy_image(base, next_id(), role="reference", kind="reference_contact_sheet",
                                          frames=list(first_batch)))
            else:
                images.append(_copy_image(base, next_id(), role="reference", kind="reference_frame",
                                          frames=list(first_batch[:1])))
        for base in targets:
            images.append(_copy_image(base, next_id(), role="target", kind=base.kind, frames=list(base.frames)))

        user_prompt = build_user_prompt(
            images=images, batch=batch, total_frames=total, action=opts.action, fps=opts.fps,
            expected_frames=opts.expected_frames, threshold=opts.threshold, round_index=round_index,
        )
        requests.append(RequestSpec(index=len(requests), round=round_index, frames=list(batch), images=images,
                                    layout=layout, system_prompt=system_prompt(opts.threshold),
                                    user_prompt=user_prompt))
    return requests


def build_chat_payload(request: RequestSpec, *, model: str, temperature: float, max_tokens: int,
                       image_detail: str) -> dict:
    content: list[dict] = [{"type": "text", "text": request.user_prompt}]
    for image in request.images:
        data_url = "data:image/png;base64," + base64.b64encode(image.png).decode("ascii")
        image_url: dict[str, Any] = {"url": data_url}
        if image_detail != "auto":
            image_url["detail"] = image_detail
        content.append({"type": "image_url", "image_url": image_url})
    payload: dict[str, Any] = {
        "model": model,
        "messages": [
            {"role": "system", "content": request.system_prompt},
            {"role": "user", "content": content},
        ],
        "temperature": temperature,
    }
    if max_tokens:
        payload["max_tokens"] = max_tokens
    return payload


def preview_messages(request: RequestSpec) -> list[dict]:
    """The request as stored in the plan/report: prompt text plus image metadata, no base64."""
    return [
        {"role": "system", "content": request.system_prompt},
        {"role": "user", "content": [{"type": "text", "text": request.user_prompt}] + [
            {"type": "image_ref", "image_id": image.image_id, "role": image.role, "kind": image.kind,
             "frames": list(image.frames), "source_paths": list(image.source_paths),
             "width": image.width, "height": image.height, "bytes": len(image.png)}
            for image in request.images
        ]},
    ]


def request_preview(request: RequestSpec, provider: ProviderConfig, settings: dict) -> dict:
    body: dict[str, Any] = {
        "model": provider.model,
        "messages": [{"role": "system", "content": request.system_prompt},
                     {"role": "user", "content": [{"type": "text", "text": request.user_prompt}] + [
                         {"type": "image_ref", "image_id": image.image_id} for image in request.images]}],
        "temperature": settings["temperature"],
    }
    if settings["max_tokens"]:
        body["max_tokens"] = settings["max_tokens"]
    if settings["image_detail"] != "auto":
        body["image_url_detail"] = settings["image_detail"]
    return {
        "method": "POST", "url": provider.endpoint,
        "headers": {"Content-Type": "application/json", "Authorization": "Bearer <API_KEY>"},
        "body": body,
    }


# --------------------------------------------------------------------------- model-output parsing

_CODE_FENCE_RE = re.compile(r"```(?:json|JSON)?\s*(.*?)```", re.DOTALL)


def _strip_trailing_commas(text: str) -> str:
    """Remove commas directly before } or ] outside JSON strings (a common model slip)."""
    output: list[str] = []
    in_string = False
    escaped = False
    for position, char in enumerate(text):
        if in_string:
            output.append(char)
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                in_string = False
            continue
        if char == '"':
            in_string = True
            output.append(char)
            continue
        if char == ",":
            ahead = position + 1
            while ahead < len(text) and text[ahead] in " \t\r\n":
                ahead += 1
            if ahead < len(text) and text[ahead] in "}]":
                continue
        output.append(char)
    return "".join(output)


def _unwrap_review(value: Any) -> dict | None:
    if isinstance(value, dict):
        for key in ("result", "review", "data", "output", "response"):
            inner = value.get(key)
            if isinstance(inner, dict) and ("frames" in inner or "overall" in inner or "verdict" in inner):
                return inner
        return value
    if isinstance(value, list):
        return {"frames": value}
    return None


def _loads_review(candidate: str) -> dict | None:
    for text in (candidate, _strip_trailing_commas(candidate)):
        try:
            value = json.loads(text)
        except Exception:
            continue
        return _unwrap_review(value)
    return None


def extract_json_object(text: str) -> dict | None:
    """Find the review object in a model reply: tolerate code fences, prose and trailing commas."""
    if not isinstance(text, str):
        return None
    text = text.lstrip("\ufeff").strip()
    if not text:
        return None
    direct = _loads_review(text)
    if direct is not None:
        return direct
    for block in _CODE_FENCE_RE.findall(text):
        parsed = _loads_review(block.strip())
        if parsed is not None:
            return parsed
    decoder = json.JSONDecoder()
    for match in re.finditer(r"\{", text):
        try:
            value, _end = decoder.raw_decode(text[match.start():])
        except ValueError:
            continue
        if isinstance(value, dict):
            return _unwrap_review(value)
    for match in re.finditer(r"\[", text):
        try:
            value, _end = decoder.raw_decode(text[match.start():])
        except ValueError:
            continue
        if isinstance(value, list):
            return _unwrap_review(value)
    return None


def _coerce_index(value: Any) -> int | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, float) and value.is_integer():
        return int(value)
    if isinstance(value, str):
        match = re.search(r"-?\d+", value)
        if match:
            return int(match.group())
    return None


def normalize_verdict(value: Any) -> str | None:
    if not isinstance(value, str):
        return None
    text = value.strip().lower().replace("_", "-")
    mapping = {
        "pass": "pass", "passed": "pass", "ok": "pass", "okay": "pass", "good": "pass", "clean": "pass",
        "acceptable": "pass", "approve": "pass", "approved": "pass",
        "fail": "fail", "failed": "fail", "reject": "fail", "rejected": "fail", "bad": "fail", "defect": "fail",
        "uncertain": "uncertain", "unsure": "uncertain", "unknown": "uncertain", "unclear": "uncertain",
        "maybe": "uncertain", "needs-review": "uncertain", "review": "uncertain", "inconclusive": "uncertain",
    }
    if text in mapping:
        return mapping[text]
    if "uncertain" in text or "unclear" in text or "unsure" in text:
        return "uncertain"
    if "fail" in text or "reject" in text or "defect" in text:
        return "fail"
    if "pass" in text or text.startswith("ok"):
        return "pass"
    return None


def normalize_severity(value: Any) -> str:
    if not isinstance(value, str):
        return "medium"
    text = value.strip().lower()
    if text in ("high", "high-severity", "critical", "crit", "blocker", "blocking", "fatal", "severe", "major", "must-fix"):
        return "high"
    if text in ("low", "minor", "info", "informational", "trivial", "cosmetic", "nit", "nitpick"):
        return "low"
    if text in ("medium", "med", "moderate", "normal", "warning", "warn", "should-fix"):
        return "medium"
    if "high" in text or "critical" in text or "severe" in text:
        return "high"
    if "low" in text or "minor" in text:
        return "low"
    return "medium"


def normalize_code(value: Any) -> str:
    if not isinstance(value, str):
        return "other"
    code = re.sub(r"[^a-z0-9]+", "_", value.strip().lower()).strip("_")
    return code[:48] or "other"


def normalize_score(value: Any) -> float | None:
    if value is None or isinstance(value, bool):
        return None
    percent = False
    if isinstance(value, str):
        text = value.strip()
        if text.endswith("%"):
            percent = True
            text = text[:-1].strip()
        try:
            number = float(text)
        except ValueError:
            return None
    elif isinstance(value, (int, float)):
        number = float(value)
    else:
        return None
    if not math.isfinite(number):
        return None
    if percent:
        number /= 100.0
    elif 1.0 < number <= 10.0:
        number /= 10.0  # a model that scored out of 10
    elif 10.0 < number <= 100.0:
        number /= 100.0  # a model that scored out of 100
    return round(max(0.0, min(1.0, number)), 3)


def normalize_scores(raw: Any) -> dict[str, float | None]:
    scores: dict[str, float | None] = {dimension: None for dimension in DIMENSIONS}
    if not isinstance(raw, dict):
        return scores
    lowered = {str(key).strip().lower(): value for key, value in raw.items()}
    for dimension in DIMENSIONS:
        for alias in SCORE_ALIASES[dimension]:
            if alias in lowered:
                scores[dimension] = normalize_score(lowered[alias])
                break
    return scores


def normalize_issue(raw: Any) -> dict | None:
    if isinstance(raw, str):
        detail = _clean_text(raw, 500)
        return {"code": "other", "severity": "medium", "detail": detail} if detail else None
    if not isinstance(raw, dict):
        return None
    code = normalize_code(raw.get("code", raw.get("type", raw.get("id", "other"))))
    severity = normalize_severity(raw.get("severity", raw.get("level", raw.get("priority"))))
    detail = raw.get("detail", raw.get("description", raw.get("message", raw.get("note", ""))))
    detail = _clean_text(detail, 500) or code.replace("_", " ")
    return {"code": code, "severity": severity, "detail": detail}


def issue_dimension(code: str) -> str:
    """Map an issue code to the score dimension / check it belongs to."""
    text = code.lower()
    if any(token in text for token in ("hand", "finger", "thumb", "grip", "palm", "wrist")):
        return "hands"
    if any(token in text for token in ("face", "eye", "mouth", "jaw", "nose", "chin", "ear", "brow", "head")):
        return "face"
    if any(token in text for token in ("limb", "prop", "arm", "leg", "foot", "feet", "weapon", "sword", "staff",
                                       "body", "torso", "anatomy", "shoulder", "knee", "weapon")):
        return "anatomy"
    if any(token in text for token in ("pose", "action", "drift", "consistency", "identity", "coherence",
                                       "phase", "frame")):
        return "coherence"
    return "other"


def normalize_frame(index: int, item: dict | None, threshold: float,
                    *, missing_reason: str | None = None) -> dict:
    """Normalize one frame judgment and derive its final verdict from the model's verdict + threshold rules."""
    if item is None:
        issues = [{"code": "missing_judgment", "severity": "medium",
                   "detail": missing_reason or "The model returned no judgment for this frame."}]
        return {
            "frame": index, "verdict": "uncertain", "scores": {dimension: None for dimension in DIMENSIONS},
            "issues": issues,
            "suggested_fix": f"Re-run visual QA for frame {index}; the model did not return a judgment.",
            "model_verdict": None,
        }
    model_verdict = normalize_verdict(item.get("verdict", item.get("result", item.get("status"))))
    scores = normalize_scores(item.get("scores", item.get("score")))
    raw_issues = item.get("issues", item.get("problems", []))
    if isinstance(raw_issues, dict):
        raw_issues = [raw_issues]
    issues: list[dict] = []
    if isinstance(raw_issues, list):
        for raw_issue in raw_issues:
            issue = normalize_issue(raw_issue)
            if issue is not None:
                issues.append(issue)
    high_issue = any(issue["severity"] == "high" for issue in issues)
    present = [value for value in scores.values() if value is not None]
    below = any(value < threshold for value in present)
    if below or high_issue:
        rule: str | None = "fail"
    elif len(present) == len(DIMENSIONS):
        rule = "pass"
    else:
        rule = None
    if model_verdict and rule:
        verdict = max((model_verdict, rule), key=VERDICT_RANK.__getitem__)
    elif model_verdict:
        verdict = model_verdict
    elif rule:
        verdict = rule
    else:
        verdict = "uncertain"
    suggested = _clean_text(item.get("suggested_fix", item.get("fix", item.get("suggestion", ""))), 600)
    if not suggested:
        if verdict == "fail":
            top = next((issue for issue in issues if issue["severity"] == "high"), issues[0] if issues else None)
            if top is not None:
                hint = f"{top['code']}: {top['detail']}" if top["detail"] else top["code"]
            else:
                below_dims = [d for d in DIMENSIONS if scores[d] is not None and scores[d] < threshold]
                why = ", ".join(f"{d} {scores[d]:.2f}" for d in below_dims) or "high-severity issue"
                hint = f"below threshold {threshold:g} ({why})"
            suffix = "" if hint.endswith((".", "!", "?")) else "."
            suggested = f"Redraw frame {index} and fix {hint}{suffix}"
        elif verdict == "uncertain":
            missing = [dimension for dimension in DIMENSIONS if scores[dimension] is None]
            why = "missing scores for " + ", ".join(missing) if missing else "the model could not confirm the frame"
            suggested = f"Review frame {index} at full size and re-run visual QA ({why})."
        else:
            suggested = ""
    return {
        "frame": index, "verdict": verdict, "scores": scores, "issues": issues,
        "suggested_fix": suggested, "model_verdict": model_verdict,
    }


def _map_model_frames(parsed: dict, expected: Sequence[int]) -> tuple[dict[int, dict], list[str]]:
    """Match the model's frame entries to the requested frame numbers robustly."""
    warnings: list[str] = []
    raw_frames = parsed.get("frames")
    if raw_frames is None and any(key in parsed for key in ("verdict", "scores", "issues")):
        raw_frames = [parsed]
    entries: list[tuple[int | None, int, dict]] = []
    if isinstance(raw_frames, list):
        position = 0
        for item in raw_frames:
            if isinstance(item, dict):
                entries.append((_coerce_index(item.get("frame", item.get("frame_index", item.get("index")))), position, item))
                position += 1
    elif isinstance(raw_frames, dict):
        for key, item in raw_frames.items():
            if isinstance(item, dict):
                entries.append((_coerce_index(key), len(entries), item))
    else:
        if raw_frames is not None:
            warnings.append("model output field 'frames' is not a list; treating the reply as unparsable")
        return {}, warnings

    expected_list = list(expected)
    expected_set = set(expected_list)
    matched: dict[int, dict] = {}
    pending: list[tuple[int | None, int, dict]] = []
    for explicit, position, item in entries:
        if explicit is not None and explicit in expected_set and explicit not in matched:
            matched[explicit] = item
        else:
            pending.append((explicit, position, item))
    for explicit, position, item in pending:
        target: int | None = None
        if 0 <= position < len(expected_list) and expected_list[position] not in matched:
            target = expected_list[position]
        if target is None:
            remaining = [index for index in expected_list if index not in matched]
            target = remaining[0] if remaining else None
        if target is None:
            if explicit is not None:
                warnings.append(f"ignored model judgment for frame {explicit} (not requested in this batch)")
            else:
                warnings.append("ignored an extra model judgment (more entries than requested frames)")
            continue
        if explicit is not None and explicit not in expected_set:
            warnings.append(f"model labelled a judgment as frame {explicit}; mapped it to requested frame {target} by position")
        elif explicit is None:
            warnings.append(f"model omitted the frame number for one judgment; mapped it to requested frame {target} by position")
        elif explicit in matched and explicit != target:
            warnings.append(f"duplicate model judgment for frame {explicit}; the first one was kept")
        matched[target] = item
    return matched, warnings


def merge_model_output(parsed: dict | None, expected: Sequence[int], threshold: float) -> dict:
    """Turn one parsed reply into normalized frames, model overall, summary and warnings."""
    warnings: list[str] = []
    model_overall: str | None = None
    summary = ""
    matched: dict[int, dict] = {}
    if parsed is None:
        warnings.append("model output was not valid JSON / contained no review object; all requested frames are marked uncertain")
    else:
        model_overall = normalize_verdict(parsed.get("overall", parsed.get("verdict")))
        summary = _clean_text(parsed.get("summary", parsed.get("overall_summary", "")), 600)
        matched, map_warnings = _map_model_frames(parsed, expected)
        warnings.extend(map_warnings)
        if not matched:
            warnings.append("model output contained no frame judgments; all requested frames are marked uncertain")
    frames: list[dict] = []
    for index in expected:
        item = matched.get(index)
        if item is None:
            reason = ("The model reply could not be parsed as JSON." if parsed is None
                      else "The model returned no judgment for this frame.")
            frames.append(normalize_frame(index, None, threshold, missing_reason=reason))
            if parsed is not None:
                warnings.append(f"model returned no judgment for frame {index}; marked uncertain")
        else:
            frames.append(normalize_frame(index, item, threshold))
    return {"frames": frames, "model_overall": model_overall, "model_summary": summary, "warnings": warnings}


# --------------------------------------------------------------------------- checks and overall verdict

def compute_checks(frames: Sequence[dict], threshold: float, *, expected_frames: int | None,
                   total_frames: int) -> list[dict]:
    """Aggregate per-frame scores and issues into check rows (fail if score < threshold or a high issue)."""
    checks: list[dict] = []
    for dimension in DIMENSIONS:
        values = [frame["scores"].get(dimension) for frame in frames]
        present = [value for value in values if value is not None]
        dimension_issues = [issue for frame in frames for issue in frame["issues"]
                            if issue_dimension(issue["code"]) == dimension]
        high = [issue for issue in dimension_issues if issue["severity"] == "high"]
        below_frames = [frame["frame"] for frame in frames
                        if frame["scores"].get(dimension) is not None and frame["scores"][dimension] < threshold]
        if high or below_frames:
            status = "fail"
        elif any(value is None for value in values) or not present:
            status = "uncertain"
        else:
            status = "pass"
        checks.append({
            "id": dimension, "status": status,
            "min_score": min(present) if present else None,
            "threshold": threshold,
            "frames_below": below_frames,
            "issues": len(dimension_issues),
            "high_severity_issues": len(high),
        })
    other_issues = [issue for frame in frames for issue in frame["issues"]
                    if issue_dimension(issue["code"]) == "other"]
    if other_issues:
        severities = [issue["severity"] for issue in other_issues]
        if "high" in severities:
            status = "fail"
        elif "medium" in severities:
            status = "uncertain"
        else:
            status = "pass"
        checks.append({
            "id": "other", "status": status, "min_score": None, "threshold": threshold,
            "frames_below": [], "issues": len(other_issues),
            "high_severity_issues": severities.count("high"),
        })
    if expected_frames is None:
        count_status = "skipped"
    else:
        count_status = "pass" if total_frames == expected_frames else "fail"
    checks.append({
        "id": "frame_count", "status": count_status, "value": total_frames, "expected": expected_frames,
        "threshold": None, "min_score": None, "frames_below": [], "issues": 0, "high_severity_issues": 0,
    })
    return checks


def derive_overall(frames: Sequence[dict], checks: Sequence[dict], model_overall: str | None,
                   fail_on: str) -> dict:
    """Overall verdict = worst of every frame verdict, every check, and the model's own overall."""
    candidates = [frame["verdict"] for frame in frames]
    candidates += [check["status"] for check in checks if check["status"] in VERDICT_RANK]
    if model_overall in VERDICT_RANK:
        candidates.append(model_overall)
    overall = max(candidates, key=VERDICT_RANK.__getitem__) if candidates else "uncertain"
    gate_fail = overall == "fail" or (fail_on == "uncertain" and overall == "uncertain")
    counts = {verdict: sum(1 for frame in frames if frame["verdict"] == verdict) for verdict in ("pass", "fail", "uncertain")}
    return {
        "verdict": overall, "gate_pass": not gate_fail, "fail_on": fail_on, "threshold": None,
        "counts": counts, "model_overall": model_overall,
        "exit_code": EXIT_QA_FAIL if gate_fail else EXIT_PASS,
    }


# --------------------------------------------------------------------------- HTTP transport

def _retry_after_seconds(value: str | None) -> float | None:
    if not value:
        return None
    try:
        seconds = float(value.strip())
    except (TypeError, ValueError):
        return None
    if seconds < 0 or not math.isfinite(seconds):
        return None
    return seconds


def _post_chat_completion(endpoint: str, api_key: str, payload: dict, *, timeout: float, retries: int,
                          retry_backoff: float, redactor: Redactor) -> tuple[dict, int, int, list[str]]:
    """POST the chat-completions payload; retry HTTP 429/5xx and network errors with backoff.

    Returns (response_object, http_status, attempts, warnings). Raises QaError on failure.
    The key is only ever placed in the Authorization header, never in a message or the report.
    """
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json",
        "Authorization": f"Bearer {api_key}",
        "User-Agent": f"agent-sprite-forge-visual-qa/{VERSION}",
    }
    warnings: list[str] = []
    last_error = "vision request failed"
    attempts_allowed = retries + 1
    # A loopback endpoint is a local server (or a test fixture): never route it through a proxy.
    loopback = (urllib.parse.urlsplit(endpoint).hostname or "").lower() in ("127.0.0.1", "localhost", "::1")
    for attempt in range(1, attempts_allowed + 1):
        request = urllib.request.Request(endpoint, data=body, headers=headers, method="POST")
        try:
            if loopback:
                response_context = urllib.request.build_opener(urllib.request.ProxyHandler({})).open(request, timeout=timeout)
            else:
                response_context = urllib.request.urlopen(request, timeout=timeout)
            with response_context as response:
                status = int(getattr(response, "status", 200) or 200)
                raw = response.read(MAX_RESPONSE_BYTES + 1)
        except urllib.error.HTTPError as exc:
            status = int(exc.code)
            try:
                raw = exc.read(MAX_RESPONSE_BYTES + 1)
            except Exception:
                raw = b""
            excerpt = redactor.text(re.sub(r"\s+", " ", raw[:4096].decode("utf-8", errors="replace")).strip())[:400]
            last_error = f"vision API error: HTTP {status} from {endpoint}" + (f": {excerpt}" if excerpt else "")
            retryable = status == 429 or 500 <= status <= 599
            if retryable and attempt < attempts_allowed:
                delay = retry_backoff * (2 ** (attempt - 1))
                header = None
                try:
                    header = exc.headers.get("Retry-After") if exc.headers else None
                except Exception:
                    header = None
                retry_after = _retry_after_seconds(header)
                if retry_after is not None:
                    delay = max(delay, min(retry_after, MAX_RETRY_AFTER))
                warnings.append(f"vision API returned HTTP {status}; retry {attempt}/{retries} after {delay:.2f} s")
                if delay > 0:
                    time.sleep(delay)
                continue
            raise QaError(last_error) from None
        except (urllib.error.URLError, http.client.HTTPException, TimeoutError, OSError) as exc:
            reason = getattr(exc, "reason", exc)
            last_error = f"vision request failed: {redactor.text(str(reason))[:300]} (endpoint {endpoint})"
            if attempt < attempts_allowed:
                delay = retry_backoff * (2 ** (attempt - 1))
                warnings.append(f"vision request failed ({type(exc).__name__}); retry {attempt}/{retries} after {delay:.2f} s")
                if delay > 0:
                    time.sleep(delay)
                continue
            raise QaError(last_error) from None
        if len(raw) > MAX_RESPONSE_BYTES:
            raise QaError(f"vision API response is larger than {MAX_RESPONSE_BYTES // (1024 * 1024)} MiB")
        try:
            data = json.loads(raw.decode("utf-8-sig"))
        except Exception:
            excerpt = redactor.text(raw[:400].decode("utf-8", errors="replace"))
            raise QaError(f"vision API returned HTTP {status} with a non-JSON body: {excerpt[:300]}") from None
        if not isinstance(data, dict):
            raise QaError("vision API returned a JSON value that is not an object")
        return data, status, attempt, warnings
    raise QaError(last_error)


def extract_reply_text(response: dict, redactor: Redactor) -> str:
    """Pull the assistant text out of a chat-completions response (string or content parts)."""
    choices = response.get("choices")
    if not isinstance(choices, list) or not choices:
        excerpt = redactor.text(json.dumps(response, ensure_ascii=False))[:300]
        raise QaError(f"vision API response has no choices: {excerpt}")
    choice = choices[0] if isinstance(choices[0], dict) else {}
    message = choice.get("message") if isinstance(choice.get("message"), dict) else {}
    content = message.get("content")
    text = ""
    if isinstance(content, str):
        text = content
    elif isinstance(content, list):
        parts: list[str] = []
        for part in content:
            if isinstance(part, str):
                parts.append(part)
            elif isinstance(part, dict):
                value = part.get("text")
                if isinstance(value, dict):
                    value = value.get("value")
                if isinstance(value, str):
                    parts.append(value)
        text = "\n".join(parts)
    if not text.strip():
        legacy = choice.get("text")
        if isinstance(legacy, str):
            text = legacy
    if not text.strip():
        reasoning = message.get("reasoning_content")
        if isinstance(reasoning, str) and reasoning.strip():
            text = reasoning  # last resort: some providers leave content empty
    if not text.strip():
        raise QaError("vision API returned an empty reply (no message content)")
    return text


# --------------------------------------------------------------------------- QA round

def run_qa_round(*, frames: Sequence[Frame], opts: RoundOptions, provider: ProviderConfig, settings: dict,
                 redactor: Redactor, round_index: int = 0) -> dict:
    """Build the request(s), call the vision provider, and return the normalized QA result."""
    requests = prepare_requests(frames, opts, round_index=round_index)
    by_frame: dict[int, dict] = {}
    warnings: list[str] = []
    records: list[dict] = []
    model_overalls: list[str] = []
    summaries: list[str] = []
    for request in requests:
        payload = build_chat_payload(request, model=provider.model, temperature=settings["temperature"],
                                     max_tokens=settings["max_tokens"], image_detail=settings["image_detail"])
        assert provider.api_key, "run_qa_round requires a resolved API key"
        response, status, attempts, http_warnings = _post_chat_completion(
            provider.endpoint, provider.api_key, payload, timeout=settings["timeout"],
            retries=settings["retries"], retry_backoff=settings["retry_backoff"], redactor=redactor)
        text = extract_reply_text(response, redactor)
        raw = redactor.text(text)
        parsed = extract_json_object(text)
        merged = merge_model_output(parsed, request.frames, settings["threshold"])
        for frame in merged["frames"]:
            by_frame[frame["frame"]] = frame
        if merged["model_overall"]:
            model_overalls.append(merged["model_overall"])
        if merged["model_summary"]:
            summaries.append(merged["model_summary"])
        warnings.extend(f"request {request.index + 1}: {warning}" for warning in http_warnings + merged["warnings"])
        records.append({
            "index": request.index, "round": round_index, "frames": list(request.frames),
            "images": [image.meta() for image in request.images],
            "endpoint": provider.endpoint, "model": provider.model,
            "status": "ok" if parsed is not None else "invalid_json",
            "http_status": status, "attempts": attempts,
            "raw": raw[:RAW_LIMIT], "raw_truncated": len(raw) > RAW_LIMIT,
            "warnings": [redactor.text(warning) for warning in merged["warnings"]],
        })
    result_frames: list[dict] = []
    for spec in frames:
        item = by_frame.get(spec.index)
        if item is None:
            item = normalize_frame(spec.index, None, settings["threshold"],
                                   missing_reason="The model returned no judgment for this frame.")
            warnings.append(f"frame {spec.index}: missing judgment; marked uncertain")
        normalized = dict(item)
        normalized["source"] = str(spec.source)
        normalized["cell"] = list(spec.cell) if spec.cell is not None else None
        if spec.rows * spec.cols > 1:
            normalized["cell_index"] = spec.cell_index
        result_frames.append(normalized)
    model_overall = max(model_overalls, key=VERDICT_RANK.__getitem__) if model_overalls else None
    checks = compute_checks(result_frames, settings["threshold"], expected_frames=opts.expected_frames,
                            total_frames=len(result_frames))
    overall = derive_overall(result_frames, checks, model_overall, settings["fail_on"])
    overall["threshold"] = settings["threshold"]
    overall["model_summary"] = " | ".join(summaries)[:1000]
    seen: set[str] = set()
    unique_warnings: list[str] = []
    for warning in warnings:
        clean = redactor.text(warning)
        if clean not in seen:
            seen.add(clean)
            unique_warnings.append(clean)
    return {
        "requests": requests, "records": records, "frames": result_frames, "checks": checks,
        "overall": overall, "warnings": unique_warnings,
        "images": [image.meta() for request in requests for image in request.images],
        "layout": requests[0].layout if requests else "single",
    }


# --------------------------------------------------------------------------- redraw hook

def _shell_quote(value: str) -> str:
    if os.name == "nt":
        return subprocess.list2cmdline([value])
    return shlex.quote(value)


def render_command(template: str, values: dict[str, str]) -> str:
    """Replace placeholders with shell-quoted values (safe for paths containing spaces)."""
    rendered = template
    for name, value in values.items():
        rendered = rendered.replace("{" + name + "}", _shell_quote(str(value)))
    return rendered


def _redraw_targets(qa: dict, frames: Sequence[Frame], fail_on: str) -> list[dict]:
    """Failing frames (or, when only the whole set fails, each source sheet with frame -1)."""
    targets: list[dict] = []
    seen: set[tuple[str, int]] = set()
    for frame in qa["frames"]:
        action = frame["verdict"] == "fail" or (fail_on == "uncertain" and frame["verdict"] == "uncertain")
        if not action:
            continue
        spec = frames[frame["frame"]]
        key = (str(spec.source), frame["frame"])
        if key in seen:
            continue
        seen.add(key)
        targets.append({"frame": frame["frame"], "sheet": spec.source, "verdict": frame["verdict"]})
    if not targets:
        seen_sheets: set[str] = set()
        for spec in frames:
            key = os.path.normcase(str(spec.source.resolve()))
            if key in seen_sheets:
                continue
            seen_sheets.add(key)
            targets.append({"frame": -1, "sheet": spec.source, "verdict": "sheet"})
    return targets


_OUTPUT_KEYS = ("outputs", "output", "images", "image", "sheet", "frames", "files", "paths", "artifacts")


def parse_redraw_outputs(stdout: str, *, cwd: str | os.PathLike | None = None) -> tuple[list[Path], list[str]]:
    """Parse a redraw command's stdout for regenerated image paths.

    Accepted: one path per line; or JSON object(s) with outputs/output/images/sheet/frames/
    files/paths keys; a "report" key points to another JSON file read for the same keys.
    Relative paths resolve against ``cwd`` (default: the current directory). Returns
    (paths in order, notes about missing/unreadable paths).
    """
    base = Path(cwd) if cwd is not None else Path.cwd()
    paths: list[Path] = []
    notes: list[str] = []

    def add(raw: str, *, require_exists: bool) -> None:
        text = raw.strip().strip('"').strip("'")
        if not text:
            return
        candidate = Path(text).expanduser()
        if not candidate.is_absolute():
            candidate = base / candidate
        try:
            resolved = candidate.resolve()
        except OSError:
            resolved = candidate
        if require_exists and not resolved.is_file():
            if str(resolved) not in notes:
                notes.append(f"reported output does not exist: {resolved}")
            return
        if resolved not in paths:
            paths.append(resolved)

    def visit(value: Any, depth: int = 0) -> None:
        if depth > 3:
            return
        if isinstance(value, dict):
            for key, item in value.items():
                lowered = str(key).lower()
                if lowered in _OUTPUT_KEYS:
                    items = item if isinstance(item, list) else [item]
                    for entry in items:
                        if isinstance(entry, str):
                            add(entry, require_exists=True)
                        elif isinstance(entry, dict):
                            visit(entry, depth + 1)
                elif lowered == "report":
                    reports = item if isinstance(item, list) else [item]
                    for entry in reports:
                        if not isinstance(entry, str):
                            continue
                        report_path = Path(entry).expanduser()
                        if not report_path.is_absolute():
                            report_path = base / report_path
                        if report_path.is_file():
                            try:
                                data = json.loads(report_path.read_text(encoding="utf-8-sig"))
                            except Exception:
                                notes.append(f"redraw report could not be read as JSON: {report_path}")
                                continue
                            visit(data, depth + 1)
                        else:
                            notes.append(f"redraw report not found: {report_path}")
                elif isinstance(item, (dict, list)) and depth < 2:
                    visit(item, depth + 1)
        elif isinstance(value, list):
            for entry in value:
                visit(entry, depth + 1)

    for line in stdout.splitlines():
        text = line.strip()
        if not text:
            continue
        if text[0] in "{[":
            try:
                data = json.loads(text)
            except Exception:
                continue
            visit(data)
        else:
            add(text, require_exists=True)
    return paths, notes


def execute_redraw(target: dict, *, command_template: str, action: str, report_path: Path, attempt: int,
                   timeout: float, child_env: dict[str, str], redactor: Redactor) -> dict:
    """Run the redraw command once for one target and capture what it produced."""
    sheet_path = Path(target["sheet"]).resolve()
    before = _file_sha256(sheet_path)
    values = {
        "sheet": str(sheet_path),
        "frame": str(target["frame"]),
        "action": action,
        "report": str(report_path.resolve()),
        "attempt": str(attempt),
    }
    command = redactor.text(render_command(command_template, values))
    record: dict[str, Any] = {
        "frame": target["frame"], "sheet": str(sheet_path), "attempt": attempt,
        "command": command, "returncode": None, "status": "error",
        "outputs": [], "changed_in_place": False, "stdout": "", "stderr": "", "error": None, "notes": [],
    }
    try:
        completed = subprocess.run(command, shell=True, cwd=os.getcwd(), env=child_env, capture_output=True,
                                   text=True, encoding="utf-8", errors="replace", timeout=timeout)
    except subprocess.TimeoutExpired as exc:
        stdout = exc.stdout if isinstance(exc.stdout, str) else (exc.stdout or b"").decode("utf-8", errors="replace")
        stderr = exc.stderr if isinstance(exc.stderr, str) else (exc.stderr or b"").decode("utf-8", errors="replace")
        record.update({
            "status": "timeout", "stdout": redactor.text(stdout.strip())[:STDOUT_LIMIT],
            "stderr": redactor.text(stderr.strip())[:STDOUT_LIMIT],
            "error": f"redraw command timed out after {timeout:g} s",
        })
        return record
    except OSError as exc:
        record["error"] = redactor.text(f"redraw command could not run: {type(exc).__name__}: {exc}")
        return record
    record["returncode"] = completed.returncode
    stdout = completed.stdout or ""
    record["stdout"] = redactor.text(stdout.strip())[:STDOUT_LIMIT]
    record["stderr"] = redactor.text((completed.stderr or "").strip())[:STDOUT_LIMIT]
    printed, notes = parse_redraw_outputs(stdout, cwd=os.getcwd())
    after = _file_sha256(sheet_path)
    if after is None:
        changed = before is not None
    else:
        changed = before is not None and after != before
    record["outputs"] = [str(path) for path in printed]
    record["changed_in_place"] = bool(changed)
    record["notes"] = [redactor.text(note) for note in notes]
    # Only images visible in {sheet} or printed as outputs can feed the next QA round.
    valid_outputs = [path for path in printed if path.is_file() and path.suffix.lower() in IMAGE_EXTENSIONS]
    for path in printed:
        if path not in valid_outputs:
            note = f"ignored redraw output that is not an image file: {path}"
            if note not in record["notes"]:
                record["notes"].append(note)
    record["outputs"] = [str(path) for path in valid_outputs]
    if completed.returncode == 0:
        record["status"] = "ok" if (valid_outputs or changed) else "no_output"
        if record["status"] == "no_output":
            record["notes"].append("redraw command produced no output images and changed no source image")
    else:
        record["status"] = "failed"
        record["error"] = f"redraw command exited with code {completed.returncode}"
    record["_paths"] = valid_outputs
    return record


def apply_redraw_outputs(frames: Sequence[Frame], target_records: Sequence[dict]) -> tuple[list[Frame], list[dict]]:
    """Replace failing frames (or a whole source sheet) with the regenerated images, then reindex.

    A single output replaces the failed frame as a complete frame. Several outputs replace it in
    place (each is a frame). For a sheet-level target (frame = -1): one output is re-sliced with
    the sheet's original rows/cols when the sheet was sliced, otherwise it becomes one frame;
    several outputs replace the sheet's frames in order.
    """
    replacements: dict[int, list[Path]] = {}
    sheet_outputs: dict[str, list[Path]] = {}
    for record in target_records:
        paths = [Path(path) for path in record.get("outputs", [])]
        if not paths:
            continue
        if int(record["frame"]) >= 0:
            replacements.setdefault(int(record["frame"]), []).extend(paths)
        else:
            sheet_outputs.setdefault(os.path.normcase(str(Path(record["sheet"]).resolve())), []).extend(paths)
    if not replacements and not sheet_outputs:
        return list(frames), []
    siblings: dict[str, list[Frame]] = {}
    for frame in frames:
        siblings.setdefault(os.path.normcase(str(frame.source.resolve())), []).append(frame)
    new_frames: list[Frame] = []
    mapping: list[dict] = []
    handled_sheets: set[str] = set()
    for frame in frames:
        key = os.path.normcase(str(frame.source.resolve()))
        if frame.index in replacements:
            for output in replacements[frame.index]:
                mapping.append({"old_frame": frame.index, "new_frame": len(new_frames), "output": str(output)})
                new_frames.append(Frame(index=len(new_frames), source=output))
            continue
        if key in sheet_outputs and key not in handled_sheets:
            handled_sheets.add(key)
            outputs = sheet_outputs[key]
            group = siblings[key]
            if len(outputs) == 1 and len(group) > 1 and group[0].rows * group[0].cols > 1:
                rows, cols = group[0].rows, group[0].cols
                for cell_index in range(rows * cols):
                    r, c = divmod(cell_index, cols)
                    mapping.append({"old_frame": group[0].index, "new_frame": len(new_frames),
                                    "output": str(outputs[0]), "cell": [r, c]})
                    new_frames.append(Frame(index=len(new_frames), source=outputs[0], rows=rows, cols=cols,
                                            cell_index=cell_index, cell=(r, c)))
            else:
                for output in outputs:
                    mapping.append({"old_frame": group[0].index, "new_frame": len(new_frames), "output": str(output)})
                    new_frames.append(Frame(index=len(new_frames), source=output))
            continue
        if key in sheet_outputs:
            continue  # an earlier sibling was replaced by sheet-level outputs
        mapping.append({"old_frame": frame.index, "new_frame": len(new_frames), "output": None, "kept": True})
        new_frames.append(Frame(index=len(new_frames), source=frame.source, rows=frame.rows, cols=frame.cols,
                                cell_index=frame.cell_index, cell=frame.cell))
    return new_frames, mapping


# --------------------------------------------------------------------------- report and plan documents

def timing_dict(fps: float | None, expected_frames: int | None, actual_frames: int) -> dict:
    return {
        "fps": fps,
        "expected_frames": expected_frames,
        "actual_frames": actual_frames,
        "expected_duration_s": round(expected_frames / fps, 4) if fps and expected_frames else None,
        "actual_duration_s": round(actual_frames / fps, 4) if fps else None,
    }


def settings_public(settings: dict, *, layout_resolved: str, redraw_enabled: bool) -> dict:
    public = {
        "threshold": settings["threshold"],
        "fail_on": settings["fail_on"],
        "max_frames": settings["max_frames"],
        "max_image_side": settings["max_image_side"],
        "cell_size": settings["cell_size"],
        "layout": layout_resolved,
        "layout_requested": settings["layout_requested"],
        "image_detail": settings["image_detail"],
        "timeout": settings["timeout"],
        "retries": settings["retries"],
        "retry_backoff": settings["retry_backoff"],
        "temperature": settings["temperature"],
        "max_tokens": settings["max_tokens"],
        "redraw": {
            "enabled": redraw_enabled,
            "max_rounds": settings["max_redraws"] if redraw_enabled else 0,
            "timeout": settings["redraw_timeout"],
        },
    }
    return public


def frames_metadata(frames: Sequence[Frame]) -> list[dict]:
    return [{"frame": spec.index, "source": str(spec.source),
             "cell": list(spec.cell) if spec.cell is not None else None} for spec in frames]


def redraw_section(command: str | None, *, enabled: bool, max_rounds: int, attempts_used: int, fixed: bool,
                   rounds: list[dict], redactor: Redactor) -> dict | None:
    if command is None:
        return None
    return {
        "enabled": enabled,
        "command": redactor.text(command),
        "max_rounds": max_rounds,
        "attempts_used": attempts_used,
        "fixed": fixed,
        "placeholders": list(DEFAULT_REDRAW_PLACEHOLDERS),
        "rounds": rounds,
    }


def build_plan_document(*, args: argparse.Namespace, provider: ProviderConfig, settings: dict, frames: Sequence[Frame],
                        requests: Sequence[RequestSpec], files: Sequence[Path], warnings: list[str],
                        redactor: Redactor, redraw_enabled: bool, config_file: Path) -> dict:
    layout_resolved = resolve_layout(settings["layout_requested"], len(frames))
    images: list[dict] = []
    for request in requests:
        for image in request.images:
            meta = image.meta()
            meta["request"] = request.index
            images.append(meta)
    request_docs = []
    for request in requests:
        request_docs.append({
            "index": request.index, "round": request.round, "frames": list(request.frames),
            "layout": request.layout,
            "images": [image.meta() for image in request.images],
            "messages": preview_messages(request),
            "request": request_preview(request, provider, settings),
        })
    redraw_plan = None
    if args.redraw_cmd is not None:
        redraw_plan = {
            "enabled": redraw_enabled, "command": redactor.text(args.redraw_cmd),
            "max_rounds": settings["max_redraws"] if redraw_enabled else 0,
            "timeout": settings["redraw_timeout"], "placeholders": list(DEFAULT_REDRAW_PLACEHOLDERS),
            "outputs_contract": "in-place overwrite of {sheet} and/or printed image paths (one per line, or JSON with outputs/output/images/sheet/frames/report)",
        }
    document = {
        "schema": SCHEMA_PLAN,
        "tool": {"name": "visual_qa.py", "version": VERSION},
        "created_at": _now_iso(),
        "mode": "dry-run",
        "network_calls": 0,
        "action": settings_action(args),
        "fps": settings_fps(args),
        "expected_frames": settings_expected(args),
        "timing": timing_dict(settings_fps(args), settings_expected(args), len(frames)),
        "input_args": [str(item) for item in args.inputs],
        "inputs": [str(path) for path in files],
        "grid": {"rows": args.rows, "cols": args.cols},
        "config_file": str(config_file) if config_file.is_file() else None,
        "provider": provider.public(),
        "settings": settings_public(settings, layout_resolved=layout_resolved, redraw_enabled=redraw_enabled),
        "frames": frames_metadata(frames),
        "images": images,
        "requests": request_docs,
        "redraw": redraw_plan,
        "warnings": [redactor.text(warning) for warning in warnings],
        "notProven": list(NOT_PROVEN),
    }
    return document


def settings_action(args: argparse.Namespace) -> str:
    return str(args.action)


def settings_fps(args: argparse.Namespace) -> float | None:
    return getattr(args, "_fps", None)


def settings_expected(args: argparse.Namespace) -> int | None:
    return getattr(args, "_expected_frames", None)


def build_report_document(*, args: argparse.Namespace, provider: ProviderConfig, settings: dict,
                          frames: Sequence[Frame], current: dict, all_records: list[dict], files: Sequence[Path],
                          warnings: list[str], redraw: dict | None, redactor: Redactor,
                          redraw_enabled: bool, config_file: Path) -> dict:
    layout_resolved = resolve_layout(settings["layout_requested"], len(frames))
    overall = dict(current["overall"])
    overall["exit_code"] = EXIT_QA_FAIL if not overall["gate_pass"] else EXIT_PASS
    network_calls = sum(int(record.get("attempts", 1)) for record in all_records)
    document = {
        "schema": SCHEMA_REPORT,
        "tool": {"name": "visual_qa.py", "version": VERSION},
        "created_at": _now_iso(),
        "mode": "qa",
        "network_calls": network_calls,
        "action": args.action,
        "fps": getattr(args, "_fps", None),
        "expected_frames": getattr(args, "_expected_frames", None),
        "timing": timing_dict(getattr(args, "_fps", None), getattr(args, "_expected_frames", None), len(frames)),
        "input_args": [str(item) for item in args.inputs],
        "inputs": [str(path) for path in files],
        "grid": {"rows": args.rows, "cols": args.cols},
        "config_file": str(config_file) if config_file.is_file() else None,
        "provider": provider.public(),
        "settings": settings_public(settings, layout_resolved=layout_resolved, redraw_enabled=redraw_enabled),
        "frames": current["frames"],
        "images": current["images"],
        "requests": all_records,
        "checks": current["checks"],
        "overall": overall,
        "redraw": redraw,
        "warnings": [redactor.text(warning) for warning in warnings],
        "notProven": list(NOT_PROVEN),
    }
    return document


# --------------------------------------------------------------------------- output and CLI

def _configure_stdio() -> None:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError, OSError):
            pass


def write_document(path: Path, document: Any, redactor: Redactor, *, compact: bool = False) -> str:
    """Write a JSON document atomically (redacted) and return its text."""
    if path.exists() and path.is_dir():
        raise QaError(f"refusing to write to a directory: {path}")
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        raise QaError(f"cannot create output folder for {path}: {type(exc).__name__}") from None
    text = redactor.json_text(document, indent=None if compact else 2) + "\n"
    temp = path.with_name(path.name + f".tmp-{os.getpid()}")
    try:
        temp.write_text(text, encoding="utf-8")
        os.replace(temp, path)
    except OSError as exc:
        try:
            temp.unlink(missing_ok=True)
        except OSError:
            pass
        raise QaError(f"cannot write {path}: {type(exc).__name__}") from None
    return text


def human_plan_summary(plan: dict, plan_path: Path) -> str:
    provider = plan["provider"]
    lines = [
        f"visual_qa: DRY-RUN action={plan['action']!r} frames={len(plan['frames'])} requests={len(plan['requests'])} "
        f"provider={provider['name']} model={provider['model']}",
        f"  endpoint: {provider['endpoint']}",
        f"  key: {provider['key_source'] or 'not configured (dry-run only)'}",
        f"  layout: {plan['settings']['layout']} (max_frames={plan['settings']['max_frames']}, "
        f"max_image_side={plan['settings']['max_image_side']})",
    ]
    for request in plan["requests"]:
        image_text = ", ".join(f"{image['kind']}[{','.join(str(f) for f in image['frames']) or 'ref'}]"
                               for image in request["images"])
        lines.append(f"  request {request['index'] + 1}: frames {request['frames']} -> images: {image_text}")
    for warning in plan.get("warnings", []):
        lines.append(f"  warning: {warning}")
    lines.append(f"  plan: {plan_path} (no network calls made)")
    return "\n".join(lines)


def human_report_summary(report: dict, report_path: Path) -> str:
    overall = report["overall"]
    provider = report["provider"]
    lines = [
        f"visual_qa: {overall['verdict'].upper()} action={report['action']!r} frames={len(report['frames'])} "
        f"provider={provider['name']} model={provider['model']}",
        f"  gate: {'PASS' if overall['gate_pass'] else 'FAIL'} (fail_on={overall['fail_on']}, threshold={overall['threshold']:g}); "
        f"frames pass={overall['counts']['pass']} fail={overall['counts']['fail']} uncertain={overall['counts']['uncertain']}",
    ]
    for frame in report["frames"]:
        scores = frame["scores"]
        score_text = " ".join(f"{key}={'-' if scores.get(key) is None else format(scores[key], '.2f')}" for key in DIMENSIONS)
        issue_text = "; ".join(f"{issue['severity']}:{issue['code']}" for issue in frame["issues"]) or "no issues"
        lines.append(f"  frame {frame['frame']}: {frame['verdict'].upper()} [{score_text}] {issue_text}")
        if frame.get("suggested_fix"):
            lines.append(f"    fix: {frame['suggested_fix']}")
    checks_text = " ".join(f"{check['id']}={check['status']}" for check in report["checks"])
    lines.append(f"  checks: {checks_text}")
    redraw = report.get("redraw")
    if redraw is not None:
        lines.append(f"  redraw: enabled={redraw['enabled']} attempts={redraw['attempts_used']}/{redraw['max_rounds']} fixed={redraw['fixed']}")
    for warning in report.get("warnings", [])[:20]:
        lines.append(f"  warning: {warning}")
    lines.append(f"  report: {report_path}")
    lines.append(f"  exit: {overall['exit_code']} ({'pass' if overall['exit_code'] == EXIT_PASS else 'qa fail'})")
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = _Parser(
        prog="visual_qa.py",
        description="Vision-model visual QA gate for sprite frames and sheets. Sends bounded contact sheet(s) "
                    "or individual frames to an OpenAI-compatible vision model and writes a strict JSON report. "
                    "Checks hands/fingers, faces, pose/action, limbs/props and frame-to-frame drift. Advisory: "
                    "human review is still required for final art.",
        epilog="Provider presets: openai, siliconflow, zhipu, dashscope, openrouter, custom. Keys come from the "
               "environment or the user config file. Exit codes: 0 pass, 2 QA gate fail, 1 error. "
               "See references/visual-qa.md for config, report schema and the redraw contract.",
    )
    parser.add_argument("inputs", nargs="+", metavar="INPUT",
                        help="frame/sheet image(s), directory(ies) or glob pattern(s), e.g. frames/ sheet.png 'out/*.png'")
    parser.add_argument("--action", default=DEFAULT_ACTION, help=f"action label the frames should show (default: {DEFAULT_ACTION!r})")
    parser.add_argument("--fps", type=float, default=None, help="target playback fps (context only; validated > 0)")
    parser.add_argument("--expected-frames", type=int, default=None, help="expected number of frames; a mismatch fails the gate")
    parser.add_argument("--rows", type=int, default=1, help="rows when each input image is a sheet to slice (default: 1)")
    parser.add_argument("--cols", type=int, default=1, help="columns when each input image is a sheet to slice (default: 1)")
    parser.add_argument("--recursive", action="store_true", help="recurse into input directories")
    parser.add_argument("--reference", default=None, help="optional approved reference-design image sent with every request")
    parser.add_argument("--provider", choices=PROVIDER_CHOICES, default="auto",
                        help="vision provider preset (default: auto: env/config key, else openai)")
    parser.add_argument("--base-url", default=None, help="override the provider base URL (OpenAI-compatible; /chat/completions is appended)")
    parser.add_argument("--model", default=None, help="override the vision model (also VISUAL_QA_MODEL / config vision.model)")
    parser.add_argument("--api-key-env", default=None, help="read the key from this env var / config field instead of the preset's")
    parser.add_argument("--config", default=None, help="user config JSON path (default: %%APPDATA%%\\agent-sprite-forge\\config.json or XDG)")
    parser.add_argument("--timeout", type=float, default=None, help="HTTP timeout in seconds (default: 90)")
    parser.add_argument("--retries", type=int, default=None, help="retries for HTTP 429/5xx and network errors (default: 2)")
    parser.add_argument("--retry-backoff", type=float, default=None, help="base retry backoff in seconds, doubled per retry (default: 1.0)")
    parser.add_argument("--max-frames", type=int, default=None, help="max frames per request / per contact sheet (default: 8)")
    parser.add_argument("--max-image-side", type=int, default=None, help="max width or height of any image sent, px (default: 1536)")
    parser.add_argument("--cell-size", type=int, default=None, help="max contact-sheet cell edge, px (default: 512)")
    parser.add_argument("--layout", choices=("auto", "contact", "frames"), default=None,
                        help="auto: one frame = single image, several = contact sheet; contact; frames: individual images (default: auto)")
    parser.add_argument("--image-detail", choices=("auto", "low", "high"), default=None, help="image_url detail hint sent to the provider (default: auto: omit)")
    parser.add_argument("--threshold", type=float, default=None, help="score threshold 0..1; scores below it fail (default: 0.7)")
    parser.add_argument("--fail-on", choices=("fail", "uncertain"), default=None,
                        help="what fails the gate: only fail, or fail and uncertain (default: fail)")
    parser.add_argument("--temperature", type=float, default=None, help="sampling temperature 0..2 (default: 0.0)")
    parser.add_argument("--max-tokens", type=int, default=None, help="max_tokens for the reply; 0 omits it (default: 2400)")
    parser.add_argument("--dry-run", action="store_true", help="write the request plan JSON only; no network calls; exit 0")
    parser.add_argument("--report", default=None, help=f"report path (default: {DEFAULT_REPORT_NAME}; with --dry-run: {DEFAULT_PLAN_NAME})")
    parser.add_argument("--json", action="store_true", help="print the report/plan as strict JSON on stdout instead of a human summary")
    parser.add_argument("--redraw-cmd", default=None,
                        help="command run per failing frame/sheet with {sheet} {frame} {action} {report} {attempt} placeholders")
    parser.add_argument("--max-redraws", type=int, default=None, help="max redraw command + re-QA rounds (default: 1; 0 disables)")
    parser.add_argument("--redraw-timeout", type=float, default=None, help="timeout per redraw command in seconds (default: 600)")
    return parser


def _check_optional_cli(args: argparse.Namespace) -> None:
    if args.rows < 1 or args.cols < 1:
        raise QaError(f"--rows and --cols must be positive; got {args.rows} x {args.cols}")
    if args.fps is not None:
        if not math.isfinite(args.fps) or args.fps <= 0:
            raise QaError(f"--fps must be a positive number; got {args.fps!r}")
    if args.expected_frames is not None and args.expected_frames < 1:
        raise QaError(f"--expected-frames must be >= 1; got {args.expected_frames!r}")
    if args.redraw_cmd is not None and not args.redraw_cmd.strip():
        raise QaError("--redraw-cmd must not be empty")


def main(argv: Sequence[str] | None = None) -> int:
    _configure_stdio()
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return _run(args)
    except QaError as exc:
        redactor = getattr(args, "_redactor", None) or Redactor(collect_secrets({}))
        print("error: " + redactor.text(str(exc)), file=sys.stderr)
        return EXIT_ERROR
    except KeyboardInterrupt:
        print("error: interrupted", file=sys.stderr)
        return EXIT_ERROR


def _run(args: argparse.Namespace) -> int:
    _check_optional_cli(args)
    config, config_file = load_config(args.config)
    settings = resolve_settings(args, config)
    provider = resolve_provider(args, config, dry_run=args.dry_run)
    vision = _vision_config(config)
    extra_names = [name for name in (getattr(args, "api_key_env", None), _text(vision.get("api_key_env"))) if name]
    redactor = Redactor(collect_secrets(config, extra_names=extra_names, api_key=provider.api_key))
    args._redactor = redactor  # type: ignore[attr-defined]
    args._fps = args.fps  # type: ignore[attr-defined]
    args._expected_frames = args.expected_frames  # type: ignore[attr-defined]

    files = discover_inputs(args.inputs, args.recursive)
    frames = build_frames(files, args.rows, args.cols)
    reference_image = None
    reference_path = None
    if args.reference:
        reference_path = Path(args.reference)
        reference_image = load_reference_image(reference_path)
    redraw_cmd = args.redraw_cmd if (args.redraw_cmd is not None and args.redraw_cmd.strip()) else None
    redraw_enabled = bool(redraw_cmd) and settings["max_redraws"] > 0

    opts = RoundOptions(
        action=args.action, fps=args.fps, expected_frames=args.expected_frames,
        threshold=settings["threshold"], max_frames=settings["max_frames"],
        max_image_side=settings["max_image_side"], cell_size=settings["cell_size"],
        layout=settings["layout_requested"], image_detail=settings["image_detail"],
        reference_image=reference_image, reference_path=str(reference_path) if reference_path else None,
    )
    warnings: list[str] = []

    if args.dry_run:
        requests = prepare_requests(frames, opts, round_index=0)
        if not provider.api_key:
            names = provider.key_envs or tuple(PRESETS[provider.name]["key_envs"])
            warnings.append(f"dry-run: no API key configured for provider '{provider.name}' (would need {' or '.join(names)}); no network calls were made")
        plan_path = Path(args.report) if args.report else Path(DEFAULT_PLAN_NAME)
        plan = build_plan_document(args=args, provider=provider, settings=settings, frames=frames, requests=requests,
                                    files=files, warnings=warnings, redactor=redactor,
                                    redraw_enabled=redraw_enabled, config_file=config_file)
        write_document(plan_path, plan, redactor)
        if args.json:
            print(redactor.json_text(plan, indent=None))
        else:
            print(redactor.text(human_plan_summary(plan, plan_path)))
        return EXIT_PASS

    report_path = Path(args.report) if args.report else Path(DEFAULT_REPORT_NAME)
    child_env = child_environment(config, extra_names=extra_names)
    current_frames: list[Frame] = list(frames)
    round_index = 0
    current = run_qa_round(frames=current_frames, opts=opts, provider=provider, settings=settings,
                           redactor=redactor, round_index=0)
    all_records: list[dict] = list(current["records"])
    warnings.extend(current["warnings"])
    gate_fail = not current["overall"]["gate_pass"]
    rounds_history: list[dict] = []
    attempts_used = 0
    redraw_fixed = False
    while gate_fail and redraw_enabled and attempts_used < settings["max_redraws"]:
        attempts_used += 1
        # Write the current report first so the redraw child can read {report}.
        interim = build_report_document(
            args=args, provider=provider, settings=settings, frames=current_frames, current=current,
            all_records=all_records, files=files, warnings=warnings,
            redraw=redraw_section(redraw_cmd, enabled=True, max_rounds=settings["max_redraws"],
                                  attempts_used=attempts_used - 1, fixed=False, rounds=rounds_history,
                                  redactor=redactor),
            redactor=redactor, redraw_enabled=True, config_file=config_file)
        write_document(report_path, interim, redactor)
        targets = _redraw_targets(current, current_frames, settings["fail_on"])
        round_record: dict[str, Any] = {
            "round": attempts_used, "verdict_before": current["overall"]["verdict"],
            "targets": [], "requalified": False, "outputs": [], "frame_mapping": [],
        }
        records: list[dict] = []
        for target in targets:
            record = execute_redraw(target, command_template=redraw_cmd or "", action=args.action,
                                    report_path=report_path, attempt=attempts_used, timeout=settings["redraw_timeout"],
                                    child_env=child_env, redactor=redactor)
            record.pop("_paths", None)
            records.append(record)
        round_record["targets"] = records
        produced = [path for record in records for path in record.get("outputs", [])]
        changed = any(record.get("changed_in_place") for record in records)
        round_record["outputs"] = produced
        round_record["changed_in_place"] = changed
        output_paths = {os.path.normcase(str(Path(path).resolve())) for path in produced}
        unchanged_outputs = bool(output_paths) and not changed and all(
            os.path.normcase(str(Path(record["sheet"]).resolve())) in output_paths for record in records)
        if not produced and not changed:
            round_record["requalified"] = False
            round_record["note"] = "redraw command produced no output images and changed no source image; QA was not re-run"
            rounds_history.append(round_record)
            break
        if unchanged_outputs:
            round_record["requalified"] = False
            round_record["note"] = "redraw outputs are the unchanged source images; QA was not re-run"
            rounds_history.append(round_record)
            break
        next_frames, mapping = apply_redraw_outputs(current_frames, records)
        round_record["frame_mapping"] = mapping
        current_frames = next_frames
        round_index += 1
        current = run_qa_round(frames=current_frames, opts=opts, provider=provider, settings=settings,
                               redactor=redactor, round_index=round_index)
        all_records.extend(current["records"])
        warnings.extend(current["warnings"])
        round_record["requalified"] = True
        round_record["verdict_after"] = current["overall"]["verdict"]
        round_record["frames_after"] = len(current_frames)
        rounds_history.append(round_record)
        gate_fail = not current["overall"]["gate_pass"]
    if rounds_history and not gate_fail:
        redraw_fixed = True
    redraw = redraw_section(redraw_cmd, enabled=redraw_enabled, max_rounds=settings["max_redraws"] if redraw_enabled else 0,
                            attempts_used=attempts_used, fixed=redraw_fixed, rounds=rounds_history, redactor=redactor)
    report = build_report_document(
        args=args, provider=provider, settings=settings, frames=current_frames, current=current,
        all_records=all_records, files=files, warnings=warnings, redraw=redraw, redactor=redactor,
        redraw_enabled=redraw_enabled, config_file=config_file)
    write_document(report_path, report, redactor)
    if args.json:
        print(redactor.json_text(report, indent=None))
    else:
        print(redactor.text(human_report_summary(report, report_path)))
    return int(report["overall"]["exit_code"])


if __name__ == "__main__":
    raise SystemExit(main())

"""Opt-in, loopback-only ComfyUI image-to-video using a user-owned API workflow."""
from __future__ import annotations

from copy import deepcopy
import json
import math
from pathlib import Path
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid

import generate_media as media
import media_config
import media_ledger

LIMIT = 4 * 1024 * 1024
VIDEO_LIMIT = 512 * 1024 * 1024
BINDINGS = {"prompt", "reference", "last_frame", "width", "height", "duration", "frames", "seed"}


def invalid(message):
    return media.MediaError("ComfyUI: " + message, code="invalid_input", sent=False)


def configuration(settings=None):
    """Validate locally, without contacting ComfyUI or reading any credentials."""
    if settings is None:
        settings, problem = media_config.load_config()
        if problem:
            raise invalid(problem)
    config = settings.get("comfyui")
    if not isinstance(config, dict):
        raise invalid("configure comfyui in the user config file")
    server = config.get("server", "http://127.0.0.1:8188")
    if not isinstance(server, str):
        raise invalid("server must be a loopback HTTP URL")
    try:
        url = urllib.parse.urlsplit(server)
        port = url.port
    except ValueError:
        raise invalid("invalid server port") from None
    if (url.scheme != "http" or url.hostname not in ("127.0.0.1", "::1", "localhost")
            or url.username or url.password or url.query or url.fragment or url.path not in ("", "/")
            or port == 0):
        raise invalid("server must be a loopback HTTP URL without credentials or a path")
    workflow_path = config.get("workflow")
    if not isinstance(workflow_path, str) or not workflow_path.strip():
        raise invalid("workflow must name an API-format JSON file")
    path = Path(workflow_path).expanduser()
    if not path.is_absolute():
        path = media_config.config_path().parent / path
    try:
        with path.open("rb") as stream:
            raw = stream.read(LIMIT + 1)
    except OSError:
        raise invalid("workflow file cannot be read") from None
    if len(raw) > LIMIT:
        raise invalid("workflow exceeds 4 MiB")
    try:
        workflow = json.loads(raw.decode("utf-8-sig"))
    except (ValueError, UnicodeDecodeError):
        raise invalid("workflow must contain UTF-8 JSON") from None
    if not isinstance(workflow, dict) or not workflow or any(
            not isinstance(node, dict) or not isinstance(node.get("class_type"), str)
            or not isinstance(node.get("inputs"), dict) for node in workflow.values()):
        raise invalid("export the workflow in API format (node ids with class_type and inputs)")
    inputs = config.get("inputs")
    if not isinstance(inputs, dict) or not {"prompt", "reference"} <= inputs.keys() or inputs.keys() - BINDINGS:
        raise invalid("inputs needs prompt and reference bindings; unknown bindings are not allowed")
    targets = set()
    for name, binding in inputs.items():
        if (not isinstance(binding, list) or len(binding) != 2
                or not all(isinstance(part, str) and part for part in binding)):
            raise invalid(f"inputs.{name} must be [\"node_id\", \"input_name\"]")
        node, field = binding
        if node not in workflow or field not in workflow[node]["inputs"]:
            raise invalid(f"inputs.{name} does not name an existing workflow input")
        if isinstance(workflow[node]["inputs"][field], (list, dict)):
            raise invalid(f"inputs.{name} must target a literal input, not a node link")
        if tuple(binding) in targets:
            raise invalid("each binding must target a different input")
        targets.add(tuple(binding))
    if ("width" in inputs) != ("height" in inputs):
        raise invalid("width and height must be bound together")
    if not {"duration", "frames"} & inputs.keys():
        raise invalid("bind duration (seconds) or frames so --duration is honored")
    fps = config.get("fps", 24)
    if isinstance(fps, bool) or not isinstance(fps, int) or not 1 <= fps <= 120:
        raise invalid("fps must be an integer from 1 to 120")
    output = config.get("output_node")
    if not isinstance(output, str) or output not in workflow:
        raise invalid("output_node must name the node that saves one MP4")
    return {**config, "server": server.rstrip("/"), "inputs": inputs, "fps": fps}, workflow


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class Transport:
    """Only the configured loopback server; no proxies, redirects, auth or retries."""

    def __init__(self, server):
        self.server = server
        self.opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())

    def request(self, method, path, body=None, content_type="application/json", timeout=90, binary=False):
        req = urllib.request.Request(self.server + path, data=body, method=method,
                                     headers={"Content-Type": content_type} if body is not None else {})
        limit = VIDEO_LIMIT if binary else LIMIT
        try:
            with self.opener.open(req, timeout=timeout) as response:
                data = response.read(limit + 1)
        except urllib.error.HTTPError as exc:
            raise media.MediaError(f"ComfyUI HTTP {exc.code}", code="comfyui_http",
                                   sent=True if exc.code in (400, 422) else None,
                                   provider={"httpStatus": exc.code}) from None
        except (urllib.error.URLError, TimeoutError, OSError):
            raise media.MediaError("ComfyUI connection failed; no request was retried",
                                   code="comfyui_connection") from None
        if len(data) > limit:
            raise media.MediaError("ComfyUI response exceeds the size limit", code="bad_response")
        if binary:
            return data
        try:
            value = json.loads(data)
        except ValueError:
            raise media.MediaError("ComfyUI returned invalid JSON", code="bad_response") from None
        if not isinstance(value, dict):
            raise media.MediaError("ComfyUI response must be an object", code="bad_response")
        return value


def upload(transport, image, timeout):
    meta, content = image
    suffix = {"image/png": ".png", "image/jpeg": ".jpg", "image/webp": ".webp"}.get(meta["mime"])
    if suffix is None:
        raise invalid("reference must be PNG, JPEG or WebP")
    boundary = uuid.uuid4().hex
    filename = "forge-" + uuid.uuid4().hex + suffix
    body = (f'--{boundary}\r\nContent-Disposition: form-data; name="image"; filename="{filename}"\r\n'
            f'Content-Type: {meta["mime"]}\r\n\r\n').encode() + content + (
                f'\r\n--{boundary}\r\nContent-Disposition: form-data; name="type"\r\n\r\ninput\r\n'
                f'--{boundary}--\r\n').encode()
    result = transport.request("POST", "/upload/image", body, "multipart/form-data; boundary=" + boundary,
                               timeout=timeout)
    name, folder = result.get("name"), result.get("subfolder", "")
    if (not isinstance(name, str) or not name or name in (".", "..") or "/" in name or "\\" in name
            or not isinstance(folder, str) or "\\" in folder or folder.startswith("/")
            or ".." in folder.split("/") or result.get("type") != "input"):
        raise media.MediaError("ComfyUI returned an invalid upload descriptor", code="bad_response")
    return folder + "/" + name if folder else name


def result_file(history, prompt_id, output_node):
    record = history.get(prompt_id)
    if record is None:
        return None
    if not isinstance(record, dict) or not isinstance(record.get("status"), dict):
        raise media.MediaError("ComfyUI returned invalid history", code="bad_response")
    status = record["status"]
    messages = status.get("messages", [])
    if not isinstance(messages, list):
        raise media.MediaError("ComfyUI returned invalid status messages", code="bad_response")
    if status.get("status_str") == "error" or any(
            isinstance(message, list) and message and message[0] in ("execution_error", "execution_interrupted")
            for message in messages):
        raise media.MediaError("ComfyUI workflow execution failed; inspect the server history",
                               code="comfyui_execution", sent=True)
    if status.get("completed") is not True:
        return None
    outputs = record.get("outputs")
    output = outputs.get(output_node) if isinstance(outputs, dict) else None
    if not isinstance(output, dict):
        raise media.MediaError("ComfyUI completed without the configured output node", code="bad_response")
    if any(key in output and not isinstance(output[key], list) for key in ("videos", "gifs", "images")):
        raise media.MediaError("ComfyUI returned invalid output files", code="bad_response")
    files = [item for key in ("videos", "gifs", "images") for item in output.get(key, [])
             if isinstance(item, dict) and isinstance(item.get("filename"), str)
             and item["filename"].lower().endswith(".mp4") and item.get("type") == "output"]
    if len(files) != 1:
        raise media.MediaError("ComfyUI output node must save exactly one MP4 (not a preview)", code="bad_response")
    file = files[0]
    name, folder = file["filename"], file.get("subfolder", "")
    if ("/" in name or "\\" in name or not isinstance(folder, str) or folder.startswith("/")
            or "\\" in folder or ".." in folder.split("/")):
        raise media.MediaError("ComfyUI returned an invalid result descriptor", code="bad_response")
    return {"filename": name, "subfolder": folder, "type": "output"}


def execute(candidate, args, transport=None, *, clock=time.monotonic, sleep=time.sleep):
    config, workflow = configuration()
    if args.upload_url or args.wanted.keyframes:
        raise invalid("--upload-url and --keyframe are not supported")
    options = {**args.wanted.options.get("*", {}), **args.wanted.options.get("comfyui", {})}
    seed = options.get("seed")
    if options.keys() - {"seed"} or ("seed" in options and (
            isinstance(seed, bool) or not isinstance(seed, int) or not 0 <= seed <= 2**64 - 1)):
        raise invalid("only --provider-option comfyui:seed=<unsigned 64-bit integer> is supported")
    if seed is not None and "seed" not in config["inputs"]:
        raise invalid("bind inputs.seed before setting seed")
    timeout = 600 if args.timeout is None else args.timeout
    if not math.isfinite(timeout) or timeout <= 0:
        raise invalid("--timeout must be positive and finite")
    prompt = Path(args.prompt_file).read_text(encoding="utf-8-sig").strip()
    if not prompt:
        raise invalid("prompt file is empty")
    if media._secret_in(prompt, media_config.known_secrets()):
        raise invalid("prompt contains a configured API key; nothing was sent or written")
    workflow = deepcopy(workflow)
    values = {"prompt": prompt, "duration": args.duration, "frames": args.duration * config["fps"]}
    width, height = args.wanted.references[0][0]["size"]
    short = int(args.resolution.removesuffix("p"))
    scale = short / min(width, height)
    values.update(width=max(16, round(width * scale / 16) * 16),
                  height=max(16, round(height * scale / 16) * 16))
    if seed is not None:
        values["seed"] = seed
    for name, value in values.items():
        if name in config["inputs"]:
            node, field = config["inputs"][name]
            workflow[node]["inputs"][field] = value
    refs = [meta for meta, _ in args.wanted.references]
    if candidate.pin:
        refs.append(args.wanted.last_frame[0])
    estimate = {"usd": 0.0, "currency": "USD", "basis": "user-owned local ComfyUI; no API charge",
                "pricesVersion": "local", "items": []}
    plan = {"schemaVersion": 2, "provider": "comfyui", "kind": "video", "route": "comfyui",
            "requestedModel": "user-workflow", "promptSha256": media.digest(prompt.encode()),
            "references": refs, "estimate": estimate, "execution": "dry-run" if args.dry_run else "execute",
            "options": {"workflowSha256": media.digest(json.dumps(workflow, sort_keys=True).encode()),
                        "server": config["server"], "outputNode": config["output_node"], **values}}
    plan["fingerprint"] = media_ledger.fingerprint(plan, [ref["sha256"] for ref in refs])
    if len(json.dumps(workflow).encode()) > LIMIT:
        raise invalid("prepared workflow exceeds 4 MiB")
    ledger = media_ledger.Ledger(args.project_dir)
    if args.dry_run:
        try:
            ledger.check_caps(args.budget_usd, args.max_calls, next_usd=0.0, local_call=True)
        except (media_ledger.LedgerError, ValueError) as exc:
            raise media.MediaError(str(exc), code="cap", sent=False) from None
        return {"estimateUsd": 0.0, "estimate": estimate["basis"], "notes": candidate.notes}
    out = Path(args.out_dir)
    if out.exists() or out.is_symlink():
        raise invalid("output directory already exists")
    started = media_ledger.utc_timestamp()
    attempt = 1 + sum(entry["fingerprint"] == plan["fingerprint"] and entry["status"] != "not_sent"
                      for entry in ledger.entries().values())
    try:
        reservation = ledger.reserve(
            {"jobDir": media._portable(out, args.project_dir), "fingerprint": plan["fingerprint"],
             "provider": "comfyui", "model": "user-workflow", "kind": "video", "route": "comfyui",
             "reservedUsd": 0.0, "quotaCall": False}, budget_usd=args.budget_usd, max_calls=args.max_calls)
    except (media_ledger.LedgerError, ValueError) as exc:
        raise media.MediaError(str(exc), code="ledger", sent=False) from None
    job = {**plan, "status": "submitting",
           "receipt": {"startedAt": started, "submittedAt": None, "completedAt": None, "wallMs": None,
                       "providerMs": None, "attempt": attempt, "purpose": args.purpose or "route_media video",
                       "toolVersion": media.TOOL, "outcomeCode": None},
           "ledger": {"projectDir": str(Path(args.project_dir).resolve()),
                      "reservationId": reservation, "status": "reserved"}}
    run = media._Run(out / "job.json", job, media_config.known_secrets(), ledger)
    deadline = clock() + timeout
    queued = False

    def left():
        remaining = deadline - clock()
        if remaining <= 0:
            job["status"] = "pending_timeout" if queued else "not_sent"
            raise media.MediaError("ComfyUI timed out; the queued workflow was not cancelled or retried",
                                   code="comfyui_timeout", sent=queued)
        return remaining

    try:
        out.mkdir(parents=True, exist_ok=False)
    except OSError:
        ledger.commit(reservation, status="not_sent")
        raise
    try:
        (out / "prompt.txt").write_text(prompt + "\n", encoding="utf-8")
        run.save()
        transport = transport or Transport(config["server"])
        for name, image in (("reference", args.wanted.references[0]),
                            ("last_frame", args.wanted.last_frame if candidate.pin else None)):
            if image is not None:
                value = upload(transport, image, left())
                node, field = config["inputs"][name]
                workflow[node]["inputs"][field] = value
        job["receipt"]["submittedAt"] = media_ledger.utc_timestamp()
        run.save()
        submit_timeout = left()
        queued = True  # a lost POST response may still have queued the workflow
        response = transport.request("POST", "/prompt", json.dumps(
            {"prompt": workflow, "client_id": uuid.uuid4().hex}).encode(), timeout=submit_timeout)
        prompt_id = response.get("prompt_id")
        if response.get("error") or response.get("node_errors"):
            job["status"] = "failed"
            raise media.MediaError("ComfyUI rejected the workflow; inspect the server node errors",
                                   code="comfyui_rejected", sent=True)
        if not isinstance(prompt_id, str) or not media_ledger.JOB_ID.fullmatch(prompt_id):
            raise media.MediaError("ComfyUI did not return a prompt_id; nothing was retried", code="bad_response")
        job.update(requestId=prompt_id, status="pending")
        run.save()
        while True:
            history = transport.request("GET", "/history/" + urllib.parse.quote(prompt_id, safe=""), timeout=left())
            try:
                file = result_file(history, prompt_id, config["output_node"])
            except media.MediaError as exc:
                if exc.code == "comfyui_execution":
                    job["status"] = "failed"
                raise
            if file is not None:
                break
            sleep(min(1, left()))
        job["status"] = "downloading"
        run.save()
        data = transport.request("GET", "/view?" + urllib.parse.urlencode(file), timeout=left(), binary=True)
        media._publish(out, job, data, media.media_providers.MediaRef(), media_config.known_secrets())
        job["status"] = "done"
        run.finish()
    except BaseException as exc:
        if not queued:
            job["status"] = "not_sent"
            job["errorType"] = type(exc).__name__
            run._close(exc.code if isinstance(exc, media.MediaError) else "interrupted", "not_sent")
        else:
            run.fail(exc)
        raise
    notes = []
    if job.get("audio", {}).get("reason"):
        notes.append("the clip's audio could not be removed: " + job["audio"]["reason"])
    if job["ledger"].get("error"):
        raise media.MediaError(job["ledger"]["error"], code="ledger", sent=True)
    return {"artifact": str(out / job["artifact"]["path"]), "sha256": job["artifact"]["sha256"],
            "estimateUsd": 0.0, "job": str(out / "job.json"), "notes": notes}

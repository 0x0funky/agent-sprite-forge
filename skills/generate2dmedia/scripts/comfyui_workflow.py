#!/usr/bin/env python3
"""ComfyUI API Format 工作流参数映射：加载工作流 JSON，按配置把请求参数写入对应节点与输入字段。

本模块是 ComfyUI 适配器的“映射层”，只做纯数据变换，不发起任何网络请求、不读写文件以外的状态：
  - load_workflow(path)           读取并校验 API Format 工作流（{节点ID: {class_type, inputs}}）
  - normalize_bindings(cfg)       把配置里的 bindings 规范化为各角色的绑定列表
  - apply_workflow(workflow, ...) 返回 (新工作流, 映射报告)，包含：
      * 正/负提示词写入
      * Seed 写入（未配置时随机生成，避免 ComfyUI 节点缓存导致重复结果）
      * 视频时长写入（支持秒与帧两种单位，可按 17k+5 之类的网格对齐）
      * 分辨率写入（width/height 模式，或 aspect_ratio + megapixels 模式）
      * 首帧 / 可选尾帧写入（上传后的图片文件名；尾帧可用 create 克隆一个 LoadImage 节点）
      * 常量覆盖（例如固定步数、开关节点）
  - select_output(outputs, explicit_node)  从 /history 的 outputs 中选出最终视频文件

所有节点 ID 与输入字段都来自配置，不硬编码；映射前会校验节点与输入字段确实存在（可选输入允许新建连接）。

配置示例（位于用户配置文件 ~/.config/agent-sprite-forge/config.json 的 "comfyui" 段）：
  {
    "url": "http://127.0.0.1:8188",
    "workflow": "minimax_h3_i2v.api.json",
    "bindings": {
      "prompt":    [{"node": "105:104", "input": "prompt"}, {"node": "105:156", "input": "prompt"}],
      "negative":  [],
      "seed":      [{"node": "105:15", "input": "noise_seed"}],
      "duration":  [{"node": "105:111", "input": "value", "unit": "seconds"}],
      "first_frame": [{"node": "114", "input": "image"}],
      "last_frame":  {"create": {"class_type": "LoadImage", "inputs": {"image": ""}},
                      "targets": [{"node": "105:104", "input": "last_frame"},
                                  {"node": "105:156", "input": "last_frame"}]},
      "resolution": {
        "mode": "aspect_megapixels",
        "multiple": 32,
        "aspect_ratio": {"node": "115", "input": "aspect_ratio", "options": {
            "1:1": "1:1 (Square)", "16:9": "16:9 (Widescreen)", "9:16": "9:16 (Portrait Widescreen)",
            "3:4": "3:4 (Portrait Standard)", "4:3": "4:3 (Standard)", "2:3": "2:3 (Portrait Photo)",
            "3:2": "3:2 (Photo)"}},
        "megapixels": {"node": "115", "input": "megapixels", "table": {"480p": 0.4, "720p": 0.9, "1080p": 2.0}}
      },
      "output": {"node": "92"}
    }
  }
"""
from __future__ import annotations

import copy
import json
import math
from pathlib import Path
import random
import re
import sys

sys.dont_write_bytecode = True  # 不在已安装的 skill 目录内留下 __pycache__

VIDEO_SUFFIXES = (".mp4", ".webm", ".mov", ".m4v", ".mkv")
DEFAULT_RESOLUTION_LONG_SIDE = {"480p": 480, "720p": 720, "1080p": 1080}
DEFAULT_MULTIPLE = 32
ROLES = ("prompt", "negative", "seed", "duration", "first_frame", "last_frame")
# 输出节点候选：常见保存视频/图像的节点类型；配置里指定 output.node 时优先使用它
OUTPUT_CLASS_HINTS = ("SaveVideo", "VHS_VideoCombine", "SaveAnimatedWEBP", "SaveAnimatedPNG", "SaveImage",
                      "PreviewVideo", "SaveWEBM")


class WorkflowError(ValueError):
    """工作流或映射配置不合法（在提交前发现，退出码 1）。"""

    def __init__(self, message: str, *, code: str = "invalid_request"):
        super().__init__(message)
        self.code = code


# --------------------------------------------------------------------------- 工作流读取与校验

def load_workflow(path: str | Path) -> tuple[dict, str]:
    """读取 API Format 工作流 JSON，返回 (工作流字典, sha256)。UI Format（含 nodes/links）会明确拒绝。"""
    path = Path(path)
    try:
        raw = path.read_bytes()
    except OSError as exc:
        raise WorkflowError(f"cannot read workflow {path.name} ({type(exc).__name__})") from None
    import hashlib
    digest = hashlib.sha256(raw).hexdigest()
    try:
        data = json.loads(raw.decode("utf-8-sig"))
    except (ValueError, UnicodeDecodeError):
        raise WorkflowError(f"workflow {path.name} is not valid UTF-8 JSON") from None
    validate_workflow(data, path.name)
    return data, digest


def validate_workflow(workflow: object, name: str = "workflow") -> None:
    """校验 API Format 结构：顶层为 {节点ID: {class_type: str, inputs: dict}}。"""
    if not isinstance(workflow, dict) or not workflow:
        raise WorkflowError(f"{name} is not an API-format workflow (expected an object of node id -> node)")
    if "nodes" in workflow and isinstance(workflow.get("nodes"), list):
        raise WorkflowError(f"{name} looks like a UI-format workflow; export it with 'Save (API Format)' in ComfyUI")
    for node_id, node in workflow.items():
        if not isinstance(node, dict) or not isinstance(node.get("class_type"), str) or not node["class_type"]:
            raise WorkflowError(f"{name}: node {node_id!r} has no class_type; not an API-format workflow")
        if not isinstance(node.get("inputs"), dict):
            raise WorkflowError(f"{name}: node {node_id!r} ({node['class_type']}) has no inputs object")


def workflow_summary(workflow: dict) -> dict:
    """给报告用的工作流摘要：节点数、类名计数。"""
    classes: dict[str, int] = {}
    for node in workflow.values():
        name = node.get("class_type", "")
        classes[name] = classes.get(name, 0) + 1
    return {"nodes": len(workflow), "classes": classes}


# --------------------------------------------------------------------------- 绑定配置规范化

def _node_id(value: object) -> str:
    if isinstance(value, bool) or not isinstance(value, (str, int)):
        raise WorkflowError("binding node must be a node id string or integer")
    text = str(value)
    if not text:
        raise WorkflowError("binding node must not be empty")
    return text


def _binding(item: object, role: str) -> dict:
    if not isinstance(item, dict) or "node" not in item or not isinstance(item.get("input"), str) or not item["input"]:
        raise WorkflowError(f"binding {role}: each entry needs 'node' and 'input'")
    allowed = {"node", "input", "unit", "fps", "grid", "table", "type", "optional", "options"}
    unknown = set(item) - allowed
    if unknown:
        raise WorkflowError(f"binding {role}: unknown keys {sorted(unknown)}")
    out = {"node": _node_id(item["node"]), "input": item["input"]}
    if role == "duration":
        unit = item.get("unit", "seconds")
        if unit not in ("seconds", "frames"):
            raise WorkflowError(f"binding duration: unit must be 'seconds' or 'frames', got {unit!r}")
        out["unit"] = unit
        fps = item.get("fps", 24)
        if isinstance(fps, bool) or not isinstance(fps, (int, float)) or fps <= 0:
            raise WorkflowError("binding duration: fps must be a positive number")
        out["fps"] = fps
        grid = item.get("grid")
        if grid is not None:
            if not isinstance(grid, dict) or not isinstance(grid.get("step"), int) or isinstance(grid.get("step"), bool) \
                    or grid["step"] < 1 or not isinstance(grid.get("offset"), int) \
                    or isinstance(grid.get("offset"), bool) or grid["offset"] < 0:
                raise WorkflowError("binding duration: grid needs integer 'step' >= 1 and 'offset' >= 0")
            out["grid"] = {"step": grid["step"], "offset": grid["offset"]}
        if item.get("type") not in (None, "int", "float"):
            raise WorkflowError("binding duration: type must be 'int' or 'float'")
        if item.get("type"):
            out["type"] = item["type"]
    if role in ("resolution", "aspect_ratio", "megapixels"):
        if isinstance(item.get("table"), dict):
            out["table"] = item["table"]
        if isinstance(item.get("options"), dict):
            if not all(isinstance(k, str) and isinstance(v, str) for k, v in item["options"].items()):
                raise WorkflowError(f"binding {role}: options must map ratio names to node option strings")
            out["options"] = item["options"]
        if item.get("type") not in (None, "int", "float"):
            raise WorkflowError(f"binding {role}: type must be 'int' or 'float'")
        if item.get("type"):
            out["type"] = item["type"]
    if item.get("optional") is True:
        out["optional"] = True
    return out


def _binding_list(value: object, role: str) -> list[dict]:
    """单个绑定对象或绑定列表 -> 规范化后的列表。"""
    if value is None:
        return []
    if isinstance(value, dict):
        # create 形式只用于 last_frame / first_frame，单独规范化为 {"create": {...}, "targets": [...]}
        if "node" not in value and "create" in value:
            return [_create_binding(value, role)]
        items = [value]
    elif isinstance(value, list):
        items = value
    else:
        raise WorkflowError(f"binding {role} must be an object or a list of objects")
    result = []
    for item in items:
        if isinstance(item, dict) and "node" not in item and "create" in item:
            result.append(_create_binding(item, role))
        else:
            result.append(_binding(item, role))
    return result


def _create_binding(item: dict, role: str) -> dict:
    """尾帧/首帧的“新建图片节点并连接”形式：{"create": {...}, "targets": [{node, input}]}。"""
    if role not in ("first_frame", "last_frame"):
        raise WorkflowError(f"binding {role}: 'create' is only supported for image bindings")
    unknown = set(item) - {"create", "targets", "class_type", "inputs", "node_label"}
    if unknown:
        raise WorkflowError(f"binding {role}: unknown keys {sorted(unknown)}")
    template = item.get("create")
    if isinstance(template, dict) and "class_type" in template:
        if set(template) - {"class_type", "inputs", "id"}:
            raise WorkflowError(f"binding {role}: create has unknown keys {sorted(set(template) - {'class_type', 'inputs', 'id'})}")
        class_type = template.get("class_type")
        inputs = template.get("inputs")
    else:
        class_type = item.get("class_type")
        inputs = item.get("inputs")
    if not isinstance(class_type, str) or not class_type or not isinstance(inputs, dict) or "image" not in inputs:
        raise WorkflowError(f"binding {role}: create needs class_type and inputs with an 'image' field")
    targets = item.get("targets") or []
    if not isinstance(targets, list) or not targets:
        raise WorkflowError(f"binding {role}: create needs a non-empty 'targets' list")
    if not isinstance(class_type, str) or not class_type or not isinstance(inputs, dict) or "image" not in inputs:
        raise WorkflowError(f"binding {role}: create needs class_type and inputs with an 'image' field")
    clean_targets = []
    for target in targets:
        if not isinstance(target, dict) or "node" not in target or not isinstance(target.get("input"), str) \
                or not target["input"]:
            raise WorkflowError(f"binding {role}: each create target needs 'node' and 'input'")
        clean_targets.append({"node": _node_id(target["node"]), "input": target["input"]})
    spec = {"class_type": class_type, "inputs": dict(inputs)}
    if isinstance(template, dict) and isinstance(template.get("id"), str) and template["id"].strip():
        spec["id"] = template["id"].strip()
    return {"create": spec, "targets": clean_targets}


def normalize_bindings(cfg: object) -> dict:
    """把配置 filestore 之外的 bindings 规范化为统一结构。缺失的必需角色交给调用方检查。"""
    if not isinstance(cfg, dict):
        raise WorkflowError("bindings must be an object")
    known = set(ROLES) | {"resolution", "constants", "output"}
    unknown = set(cfg) - known
    if unknown:
        raise WorkflowError(f"bindings: unknown keys {sorted(unknown)}")
    out: dict = {}
    for role in ROLES:
        out[role] = _binding_list(cfg.get(role), role)
    res = cfg.get("resolution")
    if res is not None:
        if not isinstance(res, dict):
            raise WorkflowError("bindings.resolution must be an object")
        mode = res.get("mode", "width_height")
        if mode not in ("width_height", "aspect_megapixels"):
            raise WorkflowError("bindings.resolution.mode must be 'width_height' or 'aspect_megapixels'")
        multiple = res.get("multiple", DEFAULT_MULTIPLE)
        if isinstance(multiple, bool) or not isinstance(multiple, int) or multiple < 1:
            raise WorkflowError("bindings.resolution.multiple must be a positive integer")
        normalized = {"mode": mode, "multiple": multiple}
        if isinstance(res.get("options"), dict):
            if not all(isinstance(k, str) and isinstance(v, str) for k, v in res["options"].items()):
                raise WorkflowError("bindings.resolution.options must map ratio names to node option strings")
            normalized["options"] = dict(res["options"])
        for key in ("width", "height", "aspect_ratio", "megapixels", "long_side"):
            if key in res and res[key] is not None:
                if isinstance(res[key], dict):
                    if "node" in res[key]:
                        normalized[key] = [_binding(res[key], "resolution")]
                    else:
                        normalized[key] = res[key]
                elif isinstance(res[key], list):
                    normalized[key] = [_binding(item, "resolution") for item in res[key]]
                else:
                    normalized[key] = res[key]
        out["resolution"] = normalized
    constants = cfg.get("constants") or []
    if not isinstance(constants, list):
        raise WorkflowError("bindings.constants must be a list")
    clean_constants = []
    for item in constants:
        if not isinstance(item, dict) or "node" not in item or not isinstance(item.get("input"), str) \
                or "value" not in item:
            raise WorkflowError("bindings.constants: each entry needs node, input and value")
        clean_constants.append({"node": _node_id(item["node"]), "input": item["input"], "value": item["value"]})
    out["constants"] = clean_constants
    output = cfg.get("output")
    if output is not None:
        if not isinstance(output, dict) or "node" not in output:
            raise WorkflowError("bindings.output needs a 'node'")
        out["output"] = {"node": _node_id(output["node"]),
                         "kind": output.get("kind") if isinstance(output.get("kind"), str) else None}
    return out


# --------------------------------------------------------------------------- 参数计算

def target_size(reference_size: tuple[int, int], resolution: str, multiple: int,
                long_sides: dict | None = None) -> tuple[int, int]:
    """按参考图宽高比与分辨率档位计算目标像素尺寸：长边等于档位（480/720/1080），各边对齐到 multiple。"""
    width, height = int(reference_size[0]), int(reference_size[1])
    if width <= 0 or height <= 0:
        raise WorkflowError(f"reference image has an invalid size {width}x{height}")
    table = {**(long_sides or {}), **DEFAULT_RESOLUTION_LONG_SIDE}
    if resolution not in table:
        raise WorkflowError(f"resolution {resolution!r} has no pixel mapping; choose from {', '.join(sorted(table))}")
    long_side = float(table[resolution])
    def snap(value: float) -> int:
        # 四舍五入到 multiple 的倍数（项目惯例：half up，不使用银行家舍入）
        if multiple <= 1:
            return max(1, int(math.floor(value + 0.5)))
        return max(multiple, int(math.floor(value / multiple + 0.5)) * multiple)
    # 先把长边对齐到 multiple，再按原始比例推短边，宽高比的误差最小
    if width >= height:
        snapped_w = snap(long_side)
        return snapped_w, snap(snapped_w * height / width)
    snapped_h = snap(long_side)
    return snap(snapped_h * width / height), snapped_h


def size_for_megapixels(reference_size: tuple[int, int], megapixels: float, multiple: int) -> tuple[int, int]:
    """与 ComfyUI ResolutionSelector 相同的算法：按目标总像素缩放参考图比例，再按 multiple 取整。
    返回节点实际会得到的 (width, height)，用于在 aspect_megapixels 模式下报告真实尺寸。"""
    width, height = int(reference_size[0]), int(reference_size[1])
    if width <= 0 or height <= 0:
        raise WorkflowError(f"reference image has an invalid size {width}x{height}")
    if megapixels <= 0:
        raise WorkflowError("megapixels must be positive")
    scale = math.sqrt(float(megapixels) * 1024 * 1024 / (width * height))
    step = max(1, int(multiple))
    out_w = max(step, int(round(width * scale / step)) * step)
    out_h = max(step, int(round(height * scale / step)) * step)
    return out_w, out_h


def nearest_aspect_ratio(ratio: float, options: dict) -> str:
    """在 options（{比例名: 节点选项值}）里找与 ratio 最接近的比例名。"""
    def value_of(name: str) -> float:
        try:
            a, b = str(name).split(":", 1)
            return float(a) / float(b)
        except (ValueError, ZeroDivisionError):
            return 0.0
    candidates = [(abs(math.log(ratio / value_of(name))), name) for name in options if value_of(name) > 0]
    if not candidates:
        raise WorkflowError("binding aspect_ratio.options lists no usable W:H ratio")
    return min(candidates)[1]


def snap_duration_frames(seconds: float, fps: float, grid: dict | None) -> int:
    """秒 -> 帧数（至少 1 帧）；配置了 grid 时向上对齐到 offset + k * step（例如 H3 的 17k+5）。"""
    frames = max(1, int(round(seconds * fps)))
    if grid:
        step, offset = int(grid["step"]), int(grid["offset"])
        if frames > offset:
            frames = frames + ((offset - frames) % step)
        else:
            frames = offset
    return frames


# --------------------------------------------------------------------------- 应用映射

def _require_node(workflow: dict, node_id: str, where: str) -> None:
    if node_id not in workflow:
        raise WorkflowError(f"{where}: workflow has no node {node_id!r}")


def _set_input(workflow: dict, node_id: str, field: str, value: object, *, allow_new: bool = False,
               where: str = "") -> None:
    node = workflow.get(node_id)
    if not isinstance(node, dict):
        raise WorkflowError(f"{where or 'binding'}: workflow has no node {node_id!r} "
                            f"(nodes: {', '.join(sorted(workflow)[:12])}...)")
    inputs = node["inputs"]
    if field not in inputs and not allow_new:
        raise WorkflowError(f"{where or 'binding'}: node {node_id!r} ({node.get('class_type')}) has no input "
                            f"{field!r} (inputs: {', '.join(sorted(inputs)) or 'none'})")
    inputs[field] = value


def _check_bindings_exist(workflow: dict, bindings: dict) -> None:
    """提交前检查所有固定绑定（非 create）指向的节点和输入字段都存在。"""
    for role in ROLES:
        for item in bindings.get(role, []):
            if "create" in item:
                if "id" in item["create"] and not isinstance(item["create"]["id"], str):
                    raise WorkflowError(f"binding {role}.create.id must be a string")
                for target in item["targets"]:
                    if not isinstance(target, dict) or not isinstance(target.get("node"), str):
                        raise WorkflowError(f"binding {role}.targets: each target needs a node id string")
                    if target["node"] not in workflow:
                        raise WorkflowError(f"binding {role}.targets: workflow has no node {target['node']!r}")
                    node = workflow[target["node"]]
                    if not isinstance(node, dict) or not isinstance(node.get("inputs"), dict):
                        raise WorkflowError(f"binding {role}.targets: node {target['node']!r} is malformed")
                continue
            node = workflow.get(item["node"])
            if not isinstance(node, dict):
                raise WorkflowError(f"binding {role}: workflow has no node {item['node']!r}")
            if item["input"] not in node.get("inputs", {}) and not item.get("optional"):
                raise WorkflowError(f"binding {role}: node {item['node']!r} ({node.get('class_type')}) has no input "
                                    f"{item['input']!r} (inputs: {', '.join(sorted(node.get('inputs', {}))) or 'none'})")
    res = bindings.get("resolution")
    if res:
        for key in ("width", "height", "aspect_ratio", "megapixels"):
            for item in res.get(key, []) if isinstance(res.get(key), list) else []:
                node = workflow.get(item["node"])
                if not isinstance(node, dict):
                    raise WorkflowError(f"binding resolution.{key}: workflow has no node {item['node']!r}")
                if item["input"] not in node.get("inputs", {}) and not item.get("optional"):
                    raise WorkflowError(f"binding resolution.{key}: node {item['node']!r} ({node.get('class_type')}) "
                                        f"has no input {item['input']!r}")
    for item in bindings.get("constants", []):
        _set_input_check(workflow, item)
    if bindings.get("output"):
        if bindings["output"]["node"] not in workflow:
            raise WorkflowError(f"binding output: workflow has no node {bindings['output']['node']!r}")


def _set_input_check(workflow: dict, item: dict) -> None:
    node = workflow.get(item["node"])
    if not isinstance(node, dict) or item["input"] not in node.get("inputs", {}):
        raise WorkflowError(f"binding constants: node {item['node']!r} has no input {item['input']!r}")


def validate_bindings(workflow: dict, bindings: dict) -> None:
    """公开的绑定校验入口：节点与输入字段都必须存在于工作流中（空值或错误在提交前报出）。"""
    if not isinstance(workflow, dict) or not isinstance(bindings, dict):
        raise WorkflowError("workflow and bindings must be objects")
    _check_bindings_exist(workflow, bindings)


def _new_node_id(workflow: dict, hint: str, preferred: object = None) -> str:
    """为 create 克隆出的新节点选 ID：优先使用配置中 create.id（若未占用），否则 forge-<hint>[-N]。"""
    if isinstance(preferred, str) and preferred and preferred not in workflow:
        return preferred
    base = f"forge-{hint}"
    if base not in workflow:
        return base
    index = 2
    while f"{base}-{index}" in workflow:
        index += 1
    return f"{base}-{index}"


def apply_workflow(workflow: dict, bindings: dict, *, prompt: str, negative_prompt: str | None = None,
                   seed: int | None = None, duration: float = 6, resolution: str = "720p",
                   reference_size: tuple[int, int] = (1024, 1024), first_frame_name: str | None = None,
                   last_frame_name: str | None = None,
                   rng: random.Random | None = None) -> tuple[dict, dict]:
    """把请求参数写入 API 工作流，返回 (新工作流, 报告)。

    报告字段：seed、durationSeconds、resolution、size（若可计算）、applied（各角色写入的节点数）、
    notes（例如“尾帧未提供/未映射”）、negativeSent、lastFrameUsed、outputNode。
    原始 workflow 不会被修改。
    """
    if not isinstance(workflow, dict):
        raise WorkflowError("workflow must be an API-format object")
    result = copy.deepcopy(workflow)
    _check_bindings_exist(result, bindings)
    notes: list[str] = []
    applied = {"prompt": 0, "negative": 0, "seed": 0, "duration": 0, "first_frame": 0, "last_frame": 0,
               "resolution": 0, "constants": 0}
    report: dict = {"applied": applied, "notes": notes}

    # 常量先写入，再由具体角色覆盖（角色参数优先）
    for item in bindings.get("constants", []):
        _set_input(result, item["node"], item["input"], item["value"], where="constants")
        applied["constants"] += 1

    # 正提示词
    if not bindings.get("prompt"):
        raise WorkflowError("bindings.prompt is required: the workflow needs a positive prompt binding")
    for item in bindings["prompt"]:
        _set_input(result, item["node"], item["input"], prompt, where="prompt")
        applied["prompt"] += 1

    # 负提示词（可选）
    negative = negative_prompt.strip() if isinstance(negative_prompt, str) else ""
    if bindings.get("negative"):
        for item in bindings["negative"]:
            _set_input(result, item["node"], item["input"], negative, where="negative")
            applied["negative"] += 1
        report["negativeSent"] = True
    else:
        report["negativeSent"] = False
        if negative:
            notes.append("the workflow has no negative prompt binding; the negative prompt was not sent")

    # Seed：配置/命令行给出则使用，否则随机生成（避免 ComfyUI 节点缓存返回同一结果）
    if bindings.get("seed"):
        chosen_seed = int(seed) if seed is not None else (rng or random).randint(1, 2 ** 31 - 1)
        for item in bindings["seed"]:
            original = result[item["node"]]["inputs"].get(item["input"])
            value = chosen_seed if not isinstance(original, str) else str(chosen_seed)
            _set_input(result, item["node"], item["input"], value, where="seed")
            applied["seed"] += 1
        report["seed"] = chosen_seed
        report["seedSource"] = "given" if seed is not None else "random"
    else:
        report["seed"] = None
        report["seedSource"] = None

    # 时长
    report["durationSeconds"] = duration
    report["durationUsed"] = duration
    if bindings.get("duration"):
        for item in bindings["duration"]:
            if item["unit"] == "frames":
                frames = snap_duration_frames(float(duration), float(item["fps"]), item.get("grid"))
                value: object = frames
            else:
                grid = item.get("grid")
                if grid:
                    frames = snap_duration_frames(float(duration), float(item["fps"]), grid)
                    value = frames / float(item["fps"])
                else:
                    value = float(duration)
                original = result[item["node"]]["inputs"].get(item["input"])
                if item.get("type") == "int" or (item.get("type") is None and isinstance(original, int)
                                                 and not isinstance(original, bool) and float(value).is_integer()):
                    value = int(round(float(value)))
                elif item.get("type") == "float":
                    value = float(value)
            if item["unit"] == "seconds" and item.get("grid"):
                report["durationUsed"] = round(float(value), 4)
            _set_input(result, item["node"], item["input"], value, where="duration")
            applied["duration"] += 1
    else:
        notes.append("the workflow has no duration binding; the duration was not sent")

    # 分辨率
    res_cfg = bindings.get("resolution") or {}
    mode = res_cfg.get("mode", "width_height")
    multiple = int(res_cfg.get("multiple", DEFAULT_MULTIPLE))
    long_sides = res_cfg.get("long_side") if isinstance(res_cfg.get("long_side"), dict) else {}
    width, height = target_size(reference_size, resolution, multiple, long_sides)
    if mode == "aspect_megapixels":
        mp_items_pre = res_cfg.get("megapixels") if isinstance(res_cfg.get("megapixels"), list) else []
        table0 = mp_items_pre[0].get("table") if mp_items_pre and isinstance(mp_items_pre[0].get("table"), dict) \
            else (res_cfg.get("megapixelsTable") if isinstance(res_cfg.get("megapixelsTable"), dict) else None)
        if table0 and resolution in table0:
            width, height = size_for_megapixels(reference_size, float(table0[resolution]), multiple)
        else:
            # 无表时按默认长边尺寸换算成面积（节点会按该面积生成，报告尺寸保持一致）
            width, height = size_for_megapixels(reference_size, round(width * height / (1024.0 * 1024.0), 4), multiple)
    report["resolution"] = resolution
    report["size"] = [width, height]
    if res_cfg:
        if mode == "width_height":
            for key, value in (("width", width), ("height", height)):
                for item in res_cfg.get(key, []) if isinstance(res_cfg.get(key), list) else []:
                    _set_input(result, item["node"], item["input"], value, where=f"resolution.{key}")
                    applied["resolution"] += 1
            if not res_cfg.get("width") and not res_cfg.get("height"):
                notes.append("the workflow has no width/height bindings; the resolution was not sent")
        else:  # aspect_megapixels
            ratio = width / height
            aspect_items = res_cfg.get("aspect_ratio") if isinstance(res_cfg.get("aspect_ratio"), list) else []
            for item in aspect_items:
                # options 既可写在 resolution 级，也可写在单个绑定内（后者优先）
                options = item.get("options") if isinstance(item.get("options"), dict) else (
                    res_cfg.get("options") if isinstance(res_cfg.get("options"), dict) else {})
                if not options and isinstance(item.get("table"), dict):
                    options = item["table"]
                if not options:
                    raise WorkflowError("resolution.aspect_ratio needs an options map {W:H: node option}")
                name = nearest_aspect_ratio(ratio, options)
                _set_input(result, item["node"], item["input"], options[name], where="resolution.aspect_ratio")
                report["aspectRatio"] = name
                applied["resolution"] += 1
            mp_items = res_cfg.get("megapixels") if isinstance(res_cfg.get("megapixels"), list) else []
            for item in mp_items:
                table = item.get("table") if isinstance(item.get("table"), dict) else None
                if table is not None:
                    if resolution not in table:
                        raise WorkflowError(f"resolution.megapixels.table has no entry for {resolution!r}")
                    value = table[resolution]
                else:
                    value = round(width * height / (1024.0 * 1024.0), 2)
                if item.get("type") == "int":
                    value = int(round(float(value)))
                _set_input(result, item["node"], item["input"], value, where="resolution.megapixels")
                report["megapixels"] = value
                applied["resolution"] += 1
            if not aspect_items and not mp_items:
                notes.append("the workflow has no resolution bindings; the resolution was not sent")
    else:
        notes.append("the workflow has no resolution binding; the resolution was not sent")

    # 首帧
    if not first_frame_name:
        raise WorkflowError("the first frame (--reference) is required for an image-to-video workflow")
    first_items = bindings.get("first_frame") or []
    if not first_items:
        raise WorkflowError("bindings.first_frame is required: the workflow needs a first-frame image input")
    for item in first_items:
        if "create" in item:  # 理论上不会用于首帧，但保持对称
            node_id = _new_node_id(result, "first-frame", item["create"].get("id"))
            inputs = copy.deepcopy(item["create"]["inputs"])
            inputs["image"] = first_frame_name
            result[node_id] = {"class_type": item["create"]["class_type"], "inputs": inputs}
            for target in item["targets"]:
                _require_node(result, target["node"], "first_frame.targets")
                _set_input(result, target["node"], target["input"], [node_id, 0], allow_new=True,
                           where="first_frame.targets")
        else:
            _set_input(result, item["node"], item["input"], first_frame_name, where="first_frame")
        applied["first_frame"] += 1

    # 尾帧（可选）
    report["lastFrameUsed"] = False
    last_items = bindings.get("last_frame") or []
    if last_frame_name and last_items:
        for item in last_items:
            if "create" in item:
                node_id = _new_node_id(result, "last-frame", item["create"].get("id"))
                inputs = copy.deepcopy(item["create"]["inputs"])
                inputs["image"] = last_frame_name
                result[node_id] = {"class_type": item["create"]["class_type"], "inputs": inputs}
                for target in item["targets"]:
                    _require_node(result, target["node"], "last_frame.targets")
                    _set_input(result, target["node"], target["input"], [node_id, 0], allow_new=True,
                               where="last_frame.targets")
            else:
                _set_input(result, item["node"], item["input"], last_frame_name, where="last_frame")
            applied["last_frame"] += 1
        report["lastFrameUsed"] = True
    elif last_frame_name and not last_items:
        notes.append("the workflow has no last_frame binding; the last frame was not used")

    # 输出节点
    if bindings.get("output"):
        report["outputNode"] = bindings["output"]["node"]
        report["outputKind"] = bindings["output"].get("kind")
    else:
        candidates = [node_id for node_id, node in result.items()
                      if node.get("class_type") in OUTPUT_CLASS_HINTS]
        videos = [node_id for node_id in candidates if _produces_video(result, node_id)]
        chosen = (videos or candidates or [None])[-1]
        report["outputNode"] = chosen
        report["outputKind"] = None
    return result, report


def _produces_video(workflow: dict, node_id: str) -> bool:
    """粗判输出节点是否产出视频：SaveVideo/VHS 等直接算，CreateVideo/SaveImage 跟随类名。"""
    cls = workflow.get(node_id, {}).get("class_type", "")
    return cls in ("SaveVideo", "VHS_VideoCombine", "SaveAnimatedWEBP", "SaveAnimatedPNG", "SaveWEBM")


# --------------------------------------------------------------------------- 结果文件选择

def _items_for(output: dict, kind: str | None) -> list[dict]:
    keys = [kind] if kind else ["videos", "gifs", "images", "animated", "audio"]
    found: list[dict] = []
    for key in keys:
        value = output.get(key)
        if isinstance(value, list):
            found.extend(item for item in value if isinstance(item, dict) and isinstance(item.get("filename"), str))
    return found


def select_output(outputs: object, explicit_node: str | None = None,
                  kind: str | None = None) -> dict | None:
    """从 /history/{id} 的 outputs 中选出最终视频：显式配置的节点优先（有输出即用），否则按视频扩展名搜索。"""
    if not isinstance(outputs, dict):
        return None
    order: list[str] = []
    if explicit_node and explicit_node in outputs:
        order.append(explicit_node)
    order += [node_id for node_id in outputs if node_id not in order]
    fallback = None
    for node_id in order:
        output = outputs.get(node_id)
        if not isinstance(output, dict):
            continue
        is_explicit = node_id == explicit_node
        items = _items_for(output, kind if is_explicit else None)
        for item in items:
            name = item["filename"]
            entry = {"node": node_id, "filename": name, "subfolder": str(item.get("subfolder") or ""),
                     "type": str(item.get("type") or "output")}
            if is_explicit:
                return {**entry, "kind": "video" if name.lower().endswith(VIDEO_SUFFIXES) else "other"}
            if name.lower().endswith(VIDEO_SUFFIXES):
                return {**entry, "kind": "video"}
            if fallback is None:
                fallback = {**entry, "kind": "other"}
    return fallback


def describe_error(history_entry: dict) -> str:
    """从 /history/{id} 的 status.messages 中提取执行错误信息（截断到 300 字符）。"""
    status = history_entry.get("status") if isinstance(history_entry, dict) else None
    if not isinstance(status, dict):
        return "ComfyUI execution failed"
    for message in status.get("messages") or []:
        if isinstance(message, (list, tuple)) and len(message) >= 2 and message[0] == "execution_error":
            detail = message[1] if isinstance(message[1], dict) else {}
            node_type = detail.get("node_type") or detail.get("node_id") or "?"
            text = detail.get("exception_message") or detail.get("message") or "execution error"
            return f"node {node_type}: {str(text).strip()}"[:300]
        if isinstance(message, (list, tuple)) and len(message) >= 2 and message[0] == "execution_interrupted":
            return "ComfyUI execution was interrupted"
    return f"ComfyUI status {status.get('status_str') or 'unknown'}"[:300]

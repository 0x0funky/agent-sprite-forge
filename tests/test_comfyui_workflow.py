"""comfyui_workflow.py 与 comfyui_config.py：工作流映射与配置加载的离线测试。

不依赖真实 ComfyUI：用 tests/fixtures/comfyui 的演示工作流和仓库自带的 MiniMax H3 API 工作流（若存在）做样例，
验证：
  - 只接受 API Format，拒绝 UI Format 与坏节点
  - 所有节点 ID/输入字段都由 bindings 配置给出：同一工作流换一套节点 ID 的配置依然可用（不硬编码）
  - 正/负提示词、Seed（给定/随机）、时长（秒/帧，网格对齐）、分辨率（width_height 与 aspect_megapixels）
  - 首帧替换与可选尾帧（create 克隆 LoadImage 并连接多个目标；未提供尾帧时不创建节点）
  - 常量覆盖与 --provider-option constants
  - 配置：profiles、环境变量覆盖、未知字段、认证头不进入报告、相对路径解析
"""
from __future__ import annotations

import json
from pathlib import Path
import sys

import pytest

from forge_testutils import FIXTURES_DIR, SKILLS_DIR

SCRIPTS = SKILLS_DIR / "generate2dmedia" / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))
import comfyui_config as cfg_mod  # noqa: E402
import comfyui_workflow as wf  # noqa: E402

DEMO = FIXTURES_DIR / "comfyui" / "demo_i2v.api.json"
DEMO_LAST = FIXTURES_DIR / "comfyui" / "demo_i2v_last.api.json"
H3 = Path("/root/data/minimax-h3/workflows/api/minimax_h3_i2v.test.api.json")




def with_seed_node(workflow: dict) -> dict:
    """演示工作流加一个独立的 PrimitiveInt 节点 21 作为 seed 绑定目标（8 号节点用于 duration）。"""
    wf_copy = dict(workflow)
    wf_copy["21"] = {"class_type": "PrimitiveInt", "inputs": {"value": 0}}
    return wf_copy


def _raw(bindings: dict) -> dict:
    """把简写 bindings 补齐为 apply_workflow 约定的规范化结构（测试直接调用 apply_workflow 用）。"""
    base = {"prompt": [], "negative": [], "seed": [], "duration": [], "first_frame": [], "last_frame": [],
            "constants": [], "resolution": None, "output": None}
    out = {**base, **bindings}

    def norm(value):
        if value is None:
            return []
        return [value] if isinstance(value, dict) else list(value)
    for role in ("prompt", "negative", "seed", "duration", "first_frame", "last_frame"):
        items = norm(out.get(role))
        if role in ("first_frame", "last_frame"):
            items = [({"create": {"class_type": i["class_type"], "inputs": i["inputs"]},
                       "targets": i["targets"]} if isinstance(i, dict) and "class_type" in i else i)
                     for i in items]
        out[role] = items
    res = out.get("resolution")
    if isinstance(res, dict):
        res = dict(res)
        for key in ("width", "height", "aspect_ratio", "megapixels"):
            if isinstance(res.get(key), dict) and "node" in res[key]:
                res[key] = [res[key]]
        out["resolution"] = res
    return out


def demo_bindings(**extra) -> dict:
    bindings = {
        "prompt": [{"node": "6", "input": "value"}],
        "negative": [{"node": "7", "input": "value"}],
        "seed": [{"node": "21", "input": "value"}],
        "duration": [{"node": "8", "input": "value", "unit": "frames", "fps": 24, "type": "int"}],
        "first_frame": [{"node": "1", "input": "image"}],
        "last_frame": {"create": {"class_type": "LoadImage", "inputs": {"image": ""}, "id": "99"},
                       "targets": [{"node": "13", "input": "image2"}]},
        "resolution": {"mode": "width_height", "multiple": 32,
                       "width": {"node": "2", "input": "width"}, "height": {"node": "2", "input": "height"}},
        "output": {"node": "5"},
    }
    bindings.update(extra)
    return bindings


def test_load_workflow_accepts_api_format_and_rejects_ui_format(tmp_path):
    workflow, digest = wf.load_workflow(DEMO)
    assert len(digest) == 64 and workflow["1"]["class_type"] == "LoadImage"
    ui = tmp_path / "ui.json"
    ui.write_text(json.dumps({"nodes": [{"id": 1, "type": "KSampler"}], "links": []}), encoding="utf-8")
    with pytest.raises(wf.WorkflowError) as info:
        wf.load_workflow(ui)
    assert "UI-format" in str(info.value) and "API Format" in str(info.value)
    bad = tmp_path / "bad.json"
    bad.write_text(json.dumps({"1": {"inputs": {}}}), encoding="utf-8")
    with pytest.raises(wf.WorkflowError):
        wf.load_workflow(bad)
    with pytest.raises(wf.WorkflowError):
        wf.load_workflow(tmp_path / "missing.json")


def test_apply_workflow_maps_every_parameter_by_configuration():
    workflow, _ = wf.load_workflow(DEMO_LAST)
    workflow = with_seed_node(workflow)
    bindings = demo_bindings()
    mapped, report = wf.apply_workflow(
        workflow, _raw(bindings), prompt="hero swings a sword", negative_prompt="blur, extra limbs",
        seed=4242, duration=5, resolution="720p", reference_size=(384, 512),
        first_frame_name="upl-first.png", last_frame_name="upl-last.png")
    assert mapped["1"]["inputs"]["image"] == "upl-first.png"
    assert mapped["2"]["inputs"]["width"] == 544 and mapped["2"]["inputs"]["height"] == 736
    assert mapped["6"]["inputs"]["value"] == "hero swings a sword"
    assert mapped["7"]["inputs"]["value"] == "blur, extra limbs"
    # 尾帧：创建新 LoadImage 节点（配置的 create.id=99）并连接到目标输入
    new_nodes = [nid for nid in mapped if nid not in workflow]
    assert new_nodes == ["99"]
    created = mapped["99"]
    assert created["class_type"] == "LoadImage" and created["inputs"]["image"] == "upl-last.png"
    assert mapped["13"]["inputs"]["image2"] == ["99", 0]
    assert report["lastFrameUsed"] is True and report["negativeSent"] is True
    assert report["seed"] == 4242 and report["seedSource"] == "given" and mapped["21"]["inputs"]["value"] == 4242
    assert report["applied"]["prompt"] == 1 and report["applied"]["negative"] == 1
    assert report["applied"]["first_frame"] == 1 and report["applied"]["last_frame"] == 1
    assert report["applied"]["resolution"] == 2 and report["outputNode"] == "5"
    # 原工作流未被修改（深拷贝）
    assert workflow["1"]["inputs"]["image"] == "master.png" and "13" not in workflow["1"]["inputs"]


def test_duration_frames_and_seconds_and_grid():
    workflow, _ = wf.load_workflow(DEMO)
    bindings = demo_bindings(seed=[], last_frame=None)
    # 帧单位：5s * 24fps = 120 帧；带 17k+5 网格向上对齐 -> 124
    bindings["duration"] = [{"node": "8", "input": "value", "unit": "frames", "fps": 24,
                             "grid": {"step": 17, "offset": 5}, "type": "int"}]
    mapped, report = wf.apply_workflow(workflow, _raw(bindings), prompt="p", duration=5, resolution="720p",
                                       reference_size=(384, 512), first_frame_name="a.png")
    assert mapped["8"]["inputs"]["value"] == 124 and report["durationUsed"] == 5
    # 秒单位 + 浮点（MiniMax H3 的 PrimitiveFloat 时长）
    bindings["duration"] = [{"node": "8", "input": "value", "unit": "seconds", "fps": 24,
                             "grid": {"step": 17, "offset": 5}, "type": "float"}]
    mapped, report = wf.apply_workflow(workflow, _raw(bindings), prompt="p", duration=5, resolution="480p",
                                       reference_size=(384, 512), first_frame_name="a.png")
    assert mapped["8"]["inputs"]["value"] == pytest.approx(124 / 24, abs=1e-4)
    assert report["durationUsed"] == pytest.approx(124 / 24, abs=1e-4)
    # 无网格：3 秒 * 16 帧 = 48
    bindings["duration"] = [{"node": "8", "input": "value", "unit": "frames", "fps": 16, "type": "int"}]
    mapped, _ = wf.apply_workflow(workflow, _raw(bindings), prompt="p", duration=3, resolution="720p",
                                  reference_size=(384, 512), first_frame_name="a.png")
    assert mapped["8"]["inputs"]["value"] == 48


def test_resolution_modes_and_rounding():
    workflow, _ = wf.load_workflow(DEMO)
    workflow["30"] = {"class_type": "PrimitiveString", "inputs": {"value": ""}}
    workflow["31"] = {"class_type": "PrimitiveInt", "inputs": {"value": 0}}
    bindings = demo_bindings(seed=[], last_frame=None)
    # 3:4（竖版）：长边 720 -> 高 736（32 的倍数），宽 544
    mapped, report = wf.apply_workflow(workflow, _raw(bindings), prompt="p", duration=1, resolution="720p",
                                       reference_size=(384, 512), first_frame_name="a.png")
    assert report["size"] == [544, 736] and mapped["2"]["inputs"]["width"] == 544 and mapped["2"]["inputs"]["height"] == 736
    # aspect_megapixels：ResolutionSelector 风格
    bindings2 = demo_bindings(seed=[], last_frame=None, resolution={
        "mode": "aspect_megapixels", "multiple": 32,
        "options": {"1:1": "1:1 (Square)", "16:9": "16:9 (Widescreen)", "9:16": "9:16 (Portrait Widescreen)"},
        "aspect_ratio": {"node": "30", "input": "value"},
        "megapixels": {"node": "31", "input": "value", "table": {"480p": 0.4, "720p": 0.9, "1080p": 2.0}}})
    mapped2, report2 = wf.apply_workflow(workflow, _raw(bindings2), prompt="p", duration=1, resolution="480p",
                                         reference_size=(1920, 1080), first_frame_name="a.png")
    assert report2["aspectRatio"] == "16:9" and mapped2["30"]["inputs"]["value"] == "16:9 (Widescreen)"
    assert mapped2["31"]["inputs"]["value"] == 0.4 and report2["size"] == [864, 480]  # 长边 480，16:9 -> 864x480 对齐 32
    assert wf.target_size((1024, 1024), "1080p", 32) == (1088, 1088)
    with pytest.raises(wf.WorkflowError):
        wf.target_size((100, 100), "4k", 32)


def test_no_last_frame_creates_no_node_and_notes_missing_bindings():
    workflow, _ = wf.load_workflow(DEMO_LAST)
    bindings = demo_bindings(prompt=None, negative=None, seed=[], last_frame=None)
    with pytest.raises(wf.WorkflowError) as info:
        wf.apply_workflow(workflow, _raw(bindings), prompt="p", duration=1, resolution="720p", first_frame_name="a.png")
    assert "prompt" in str(info.value)
    workflow = with_seed_node(workflow)
    bindings = demo_bindings(negative=None, duration=[], resolution=None, last_frame=None)
    mapped, report = wf.apply_workflow(workflow, _raw(bindings), prompt="p", negative_prompt="ignored", duration=4,
                                       resolution="720p", first_frame_name="a.png")
    assert set(mapped) == set(workflow)  # 没有尾帧就不创建新节点
    assert report["lastFrameUsed"] is False and report["negativeSent"] is False
    notes = " ".join(report["notes"])
    assert "negative prompt was not sent" in notes and "duration was not sent" in notes and \
        "resolution was not sent" in notes
    assert isinstance(report["seed"], int) and report["seedSource"] == "random"
    # 尾帧给了但工作流没有 last_frame 绑定时提示未使用
    mapped, report = wf.apply_workflow(workflow, _raw(demo_bindings(seed=[], last_frame=None)),
                                       prompt="p", duration=1, resolution="720p", first_frame_name="a.png",
                                       last_frame_name="b.png")
    assert report["lastFrameUsed"] is False and "last_frame binding" in " ".join(report["notes"])


def test_random_seed_when_not_given_is_reported():
    workflow, _ = wf.load_workflow(DEMO)
    workflow = with_seed_node(workflow)
    bindings = demo_bindings(last_frame=None)
    mapped, report = wf.apply_workflow(workflow, _raw(bindings), prompt="p", duration=1, resolution="720p",
                                       first_frame_name="a.png")
    assert isinstance(report["seed"], int) and report["seed"] > 0 and report["seedSource"] == "random"
    assert mapped["21"]["inputs"]["value"] == report["seed"]
    # 节点原值是字符串时写入字符串（部分自定义采样节点把 seed 当文本）
    workflow["21"]["inputs"]["value"] = "0"
    mapped, _ = wf.apply_workflow(workflow, _raw(bindings), prompt="p", seed=77, duration=1, resolution="720p",
                                  first_frame_name="a.png")
    assert mapped["21"]["inputs"]["value"] == "77"


def test_bindings_errors_are_rejected_before_submit():
    workflow, _ = wf.load_workflow(DEMO)
    # normalize_bindings 只检查结构；节点与输入字段是否存在由 validate_bindings/apply_workflow 检查
    for bad, message in (
            ({"prompt": [{"node": "6"}]}, "needs 'node' and 'input'"),
            ({"prompt": [{"node": "6", "input": "value"}], "bogus": []}, "unknown keys"),
            ({"prompt": [{"node": "6", "input": "value"}], "duration": [{"node": "8", "input": "value", "unit": "ms"}]},
             "unit must be"),
            ({"prompt": [{"node": "6", "input": "value"}], "duration": [{"node": "8", "input": "value",
                                                                         "grid": {"step": 0, "offset": 5}}]},
             "grid needs integer"),
            ({"prompt": [{"node": "6", "input": "value"}], "last_frame": {"create": {"class_type": "X",
                                                                                     "inputs": {"image": ""}}}},
             "targets"),
            ({"prompt": [{"node": "6", "input": "value"}], "output": {}}, "needs a 'node'")):
        with pytest.raises(wf.WorkflowError) as info:
            wf.normalize_bindings(bad)
        assert message in str(info.value), (bad, str(info.value))
    for bad, message in (
            ({"prompt": [{"node": "99", "input": "value"}]}, "no node '99'"),
            ({"prompt": [{"node": "6", "input": "nope"}]}, "has no input 'nope'"),
            ({"prompt": [{"node": "6", "input": "value"}],
              "constants": [{"node": "6", "input": "missing", "value": 1}]}, "constants"),
            ({"prompt": [{"node": "6", "input": "value"}],
              "last_frame": {"create": {"class_type": "LoadImage", "inputs": {"image": ""}},
                             "targets": [{"node": "404", "input": "x"}]}}, "no node '404'"),
            ({"prompt": [{"node": "6", "input": "value"}]}, None)):  # 最后一个：prompt 在但 first_frame 缺失，由 apply 报错
        bindings = wf.normalize_bindings(bad)
        if message is None:
            with pytest.raises(wf.WorkflowError) as info:
                wf.apply_workflow(workflow, bindings, prompt="p", duration=1, resolution="720p",
                                  first_frame_name="a.png")
            assert "first_frame" in str(info.value)
            continue
        with pytest.raises(wf.WorkflowError) as info:
            wf.validate_bindings(workflow, bindings)
        assert message in str(info.value), (bad, str(info.value))
    # --provider-option constants 指向不存在的输入同样在提交前报错
    raw = demo_bindings(seed=[], last_frame=None)
    raw["constants"] = [{"node": "6", "input": "missing", "value": 1}]
    bindings = wf.normalize_bindings(raw)
    with pytest.raises(wf.WorkflowError) as info:
        wf.validate_bindings(workflow, bindings)
    assert "constants" in str(info.value)


def test_node_ids_come_from_config_not_code(tmp_path):
    """把演示工作流的节点 ID 全部改名，同时改配置里的 bindings，映射仍然正确：证明没有硬编码节点 ID。"""
    workflow, _ = wf.load_workflow(DEMO)
    rename = {old: f"n{index}" for index, old in enumerate(workflow, 1)}
    renamed = {}
    for old, node in workflow.items():
        inputs = {}
        for key, value in node["inputs"].items():
            if isinstance(value, list) and len(value) == 2 and isinstance(value[0], str) and value[0] in rename:
                inputs[key] = [rename[value[0]], value[1]]
            else:
                inputs[key] = value
        renamed[rename[old]] = {"class_type": node["class_type"], "inputs": inputs}
    bindings = {
        "prompt": [{"node": rename["6"], "input": "value"}],
        "negative": [{"node": rename["7"], "input": "value"}],
        "seed": [{"node": rename["8"], "input": "value"}],
        "first_frame": [{"node": rename["1"], "input": "image"}],
        "resolution": {"mode": "width_height", "width": {"node": rename["2"], "input": "width"},
                       "height": {"node": rename["2"], "input": "height"}},
        "constants": [{"node": rename["3"], "input": "amount", "value": 3}],
        "output": {"node": rename["5"]},
    }
    mapped, report = wf.apply_workflow(renamed, _raw(bindings), prompt="renamed node ids", seed=9, duration=2,
                                       resolution="480p", reference_size=(64, 64), first_frame_name="f.png")
    assert mapped[rename["6"]]["inputs"]["value"] == "renamed node ids"
    assert mapped[rename["1"]]["inputs"]["image"] == "f.png"
    assert mapped[rename["2"]]["inputs"]["width"] == 480 and mapped[rename["2"]]["inputs"]["height"] == 480
    assert mapped[rename["3"]]["inputs"]["amount"] == 3 and mapped[rename["8"]]["inputs"]["value"] == 9
    assert report["outputNode"] == rename["5"]
    assert all("forge-" not in key for key in mapped)


def test_select_output_prefers_explicit_node_then_video_extension():
    outputs = {
        "9": {"images": [{"filename": "preview.png", "subfolder": "", "type": "output"}]},
        "92": {"images": [{"filename": "clip_00001_.mp4", "subfolder": "video", "type": "output"}]},
        "7": {"gifs": [{"filename": "anim.webm", "subfolder": "", "type": "output"}]},
    }
    chosen = wf.select_output(outputs)
    assert chosen["filename"] == "clip_00001_.mp4" and chosen["node"] == "92" and chosen["kind"] == "video"
    # 显式节点有输出就优先（即使扩展名不是视频：配置指定了它）
    chosen = wf.select_output(outputs, explicit_node="9")
    assert chosen["filename"] == "preview.png" and chosen["node"] == "9" and chosen["kind"] == "other"
    # 显式节点不在 outputs 中时回退到视频搜索
    chosen = wf.select_output(outputs, explicit_node="missing")
    assert chosen["node"] == "92"
    assert wf.select_output({}) is None and wf.select_output(None) is None


def test_describe_error_reads_history_status():
    entry = {"status": {"status_str": "error", "messages": [
        ["execution_start", {}], ["execution_error", {"node_type": "SaveVideo", "node_id": "5",
                                                      "exception_message": "bad format"}]], "completed": False}}
    assert wf.describe_error(entry) == "node SaveVideo: bad format"
    assert "interrupted" in wf.describe_error({"status": {"messages": [["execution_interrupted", {}]]}})
    assert wf.describe_error({}) == "ComfyUI execution failed"
    assert "oom" in wf.describe_error({"status": {"status_str": "error", "messages": [
        ["execution_error", {"node_type": "Sampler", "exception_message": "oom"}]]}})


# --------------------------------------------------------------------------- 配置加载

CONFIG_TEMPLATE = {
    "comfyui": {
        "url": "http://127.0.0.1:8188",
        "workflow": str(DEMO),
        "label": "ComfyUI test",
        "negativePrompt": "lowres, blur",
        "timeout": 120,
        "pollInterval": 0.5,
        "bindings": demo_bindings(),
        "auth": {"header": "Authorization", "value": "Bearer top-secret-token-xyz"},
        "profiles": {
            "draft": {"workflow": str(DEMO_LAST)},
            "remote": {"url": "https://gpu.example.com/comfy"},
        },
    }
}


@pytest.fixture
def cfg_file(tmp_path, monkeypatch):
    for name in (cfg_mod.ENV_URL, cfg_mod.ENV_WORKFLOW, cfg_mod.ENV_CONFIG):
        monkeypatch.delenv(name, raising=False)
    path = tmp_path / "config.json"
    path.write_text(json.dumps(CONFIG_TEMPLATE), encoding="utf-8")
    return path


def test_load_config_reads_section_and_profiles(cfg_file):
    cfg = cfg_mod.load_comfyui_config(config_path=cfg_file)
    assert cfg["url"] == "http://127.0.0.1:8188" and cfg["workflowName"] == DEMO.name
    assert cfg["timeout"] == 120.0 and cfg["pollInterval"] == 0.5 and cfg["bindings"]["prompt"][0]["node"] == "6"
    assert cfg["negativePrompt"] == "lowres, blur" and cfg["profile"] is None
    assert cfg["clientHeaders"]["Authorization"] == "Bearer top-secret-token-xyz"
    assert "top-secret-token-xyz" in cfg["knownSecrets"]
    public = {k: (v.as_posix() if isinstance(v, Path) else v) for k, v in cfg.items()
              if k not in ("clientHeaders", "knownSecrets")}
    assert "top-secret" not in json.dumps(public)
    draft = cfg_mod.load_comfyui_config(config_path=cfg_file, profile="draft")
    assert draft["workflowName"] == DEMO_LAST.name and draft["profile"] == "draft"
    remote = cfg_mod.load_comfyui_config(config_path=cfg_file, profile="remote")
    assert remote["url"] == "https://gpu.example.com/comfy" and remote["workflowName"] == DEMO.name
    with pytest.raises(cfg_mod.ComfyConfigError) as info:
        cfg_mod.load_comfyui_config(config_path=cfg_file, profile="nope")
    assert "no ComfyUI profile named 'nope'" in str(info.value) and "draft" in str(info.value)


def test_config_overrides_by_env_and_cli(cfg_file, tmp_path, monkeypatch):
    monkeypatch.setenv(cfg_mod.ENV_URL, "http://10.0.0.5:8188")
    workflow = tmp_path / "other.api.json"
    workflow.write_text(DEMO.read_text(encoding="utf-8"), encoding="utf-8")
    cfg = cfg_mod.load_comfyui_config(config_path=cfg_file, url="https://cli.example.com", workflow=str(workflow))
    assert cfg["url"] == "https://cli.example.com" and cfg["workflowPath"] == workflow.resolve()
    cfg2 = cfg_mod.load_comfyui_config(config_path=cfg_file)
    assert cfg2["url"] == "http://10.0.0.5:8188"
    monkeypatch.setenv(cfg_mod.ENV_WORKFLOW, str(workflow))
    assert cfg_mod.load_comfyui_config(config_path=cfg_file)["workflowPath"] == workflow.resolve()


def test_config_relative_paths_resolve_from_config_folder(tmp_path):
    folder = tmp_path / "conf"
    folder.mkdir()
    (folder / "wf.api.json").write_text(DEMO.read_text(encoding="utf-8"), encoding="utf-8")
    (folder / "negative.txt").write_text("watermark, text\n", encoding="utf-8")
    (folder / "config.json").write_text(json.dumps({"comfyui": {
        "url": "http://127.0.0.1:8188", "workflow": "wf.api.json", "negativePromptFile": "negative.txt",
        "negativePrompt": "inline ignored", "bindings": demo_bindings()}}), encoding="utf-8")
    cfg = cfg_mod.load_comfyui_config(config_path=folder / "config.json")
    assert cfg["workflowPath"] == (folder / "wf.api.json").resolve()
    assert cfg["negativePrompt"] == "watermark, text"


def test_config_accepts_standalone_file_and_rejects_bad_shapes(tmp_path):
    standalone = tmp_path / "standalone.json"
    standalone.write_text(json.dumps({"url": "http://127.0.0.1:1", "workflow": str(DEMO),
                                      "bindings": demo_bindings()}), encoding="utf-8")
    cfg = cfg_mod.load_comfyui_config(config_path=standalone)
    assert cfg["url"] == "http://127.0.0.1:1" and cfg["source"] == "--config"
    for data, message in (
            ({"comfyui": {"unknownField": 1}}, "unknown comfyui option"),
            ({"comfyui": {"timeout": -1}}, "timeout must be a positive number"),
            ({"comfyui": {"pollInterval": "fast"}}, "pollInterval must be a positive number"),
            ({"comfyui": {"headers": {"X": 1}}}, "string values"),
            ({"comfyui": {"auth": {"header": "X"}}}, "needs 'value' or 'token'"),
            ({"comfyui": {"bindings": []}}, "bindings must be an object"),
            ({"comfyui": {"workflow": ""}}, "workflow must be a non-empty path"),
            ({"other": 1, "workflow": str(DEMO)}, "has ComfyUI options but no 'comfyui' section"),
            ({"url": "http://127.0.0.1:8188", "other": 1}, "has ComfyUI options but no 'comfyui' section")):
        path = tmp_path / "bad.json"
        path.write_text(json.dumps(data), encoding="utf-8")
        with pytest.raises(cfg_mod.ComfyConfigError) as info:
            cfg_mod.load_comfyui_config(config_path=path)
        assert message in str(info.value), (data, str(info.value))


def test_missing_section_is_not_configured(tmp_path):
    path = tmp_path / "user.json"
    path.write_text(json.dumps({"OPENAI_API_KEY": "sk-x"}), encoding="utf-8")
    with pytest.raises(cfg_mod.ComfyNotConfigured):
        cfg_mod.load_comfyui_config(config_path=path)
    # 默认用户配置不存在时同样视为未配置
    import os
    empty = tmp_path / "empty-home"
    env = {"XDG_CONFIG_HOME": str(empty)}
    old = {k: os.environ.get(k) for k in ("XDG_CONFIG_HOME", cfg_mod.ENV_CONFIG)}
    try:
        os.environ["XDG_CONFIG_HOME"] = str(empty)
        os.environ.pop(cfg_mod.ENV_CONFIG, None)
        import media_config
        if media_config.config_path().exists():
            pytest.skip("user config file exists on this machine")
        with pytest.raises(cfg_mod.ComfyNotConfigured):
            cfg_mod.load_comfyui_config()
    finally:
        for key, value in old.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value


@pytest.mark.skipif(not H3.is_file(), reason="local MiniMax H3 workflow is not present on this machine")
def test_example_minimax_h3_config_maps_every_field():
    """示例配置 config.minimax_h3.json 针对本机 MiniMax H3 工作流：doctor 校验通过，参数映射到正确节点。"""
    example = SKILLS_DIR / "generate2dmedia" / "examples" / "comfyui" / "config.minimax_h3.json"
    data = json.loads(example.read_text(encoding="utf-8"))
    data["comfyui"]["workflow"] = str(H3)
    tmp = example.parent / ".config.minimax_h3.test.json"
    tmp.write_text(json.dumps(data), encoding="utf-8")
    try:
        cfg = cfg_mod.load_comfyui_config(config_path=tmp)
    finally:
        tmp.unlink()
    workflow, digest = wf.load_workflow(cfg["workflowPath"])
    bindings = wf.normalize_bindings(cfg["bindings"])
    wf.validate_bindings(workflow, bindings)
    mapped, report = wf.apply_workflow(workflow, _raw(bindings), prompt="ranger attacks", seed=12345, duration=5,
                                       resolution="720p", reference_size=(512, 512),
                                       first_frame_name="first.png", last_frame_name="last.png")
    assert mapped["105:104"]["inputs"]["prompt"] == "ranger attacks"
    assert mapped["105:156"]["inputs"]["prompt"] == "ranger attacks"
    assert mapped["105:15"]["inputs"]["noise_seed"] == 12345
    assert mapped["105:111"]["inputs"]["value"] == pytest.approx(124 / 24, abs=1e-4)
    assert mapped["114"]["inputs"]["image"] == "first.png"
    # 尾帧由配置 clone 出的新 LoadImage 节点连接（不改动原有 114 节点）
    created = [nid for nid in mapped if nid not in workflow]
    assert len(created) == 1 and mapped[created[0]]["class_type"] == "LoadImage"
    assert mapped[created[0]]["inputs"]["image"] == "last.png"
    assert mapped["105:104"]["inputs"]["last_frame"] == [created[0], 0]
    assert mapped["105:156"]["inputs"]["last_frame"] == [created[0], 0]
    assert mapped["115"]["inputs"]["aspect_ratio"] == "1:1 (Square)"
    assert mapped["115"]["inputs"]["megapixels"] == 0.9
    assert report["size"] == [960, 960] and report["aspectRatio"] == "1:1"
    assert report["outputNode"] == "92" and report["lastFrameUsed"] is True
    # 3:4 参考图 -> 3:4 (Portrait Standard)
    mapped2, report2 = wf.apply_workflow(workflow, _raw(bindings), prompt="p", duration=4, resolution="480p",
                                         reference_size=(384, 512), first_frame_name="f.png")
    assert report2["aspectRatio"] == "3:4" and mapped2["115"]["inputs"]["aspect_ratio"] == "3:4 (Portrait Standard)"
    assert report2["megapixels"] == 0.4
    # 未提供尾帧时不会创建新节点，也不设置 last_frame 连接
    mapped3, report3 = wf.apply_workflow(workflow, _raw(bindings), prompt="p", duration=4, resolution="480p",
                                         reference_size=(384, 512), first_frame_name="f.png")
    assert set(mapped3) == set(workflow) and report3["lastFrameUsed"] is False
    assert "last_frame" not in mapped3["105:104"]["inputs"]

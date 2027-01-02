"""comfyui_adapter.py 针对真实本地 ComfyUI 服务的端到端测试（默认在服务不可达时跳过）。

  - demo 工作流（tests/fixtures/comfyui/demo_i2v.api.json）：只用 ComfyUI 核心节点转码首帧为 MP4，
    验证上传 -> 提交 -> WebSocket/轮询 -> 下载 -> 去音轨 -> job_v2 契约 的完整链路。
    用环境变量 FORGE_COMFYUI_LIVE=0 可显式跳过。
  - 真实模型工作流（MiniMax H3，由 FORGE_COMFYUI_H3_CONFIG 指定配置文件）：慢（约 2 分钟，占显存），
    仅当 FORGE_COMFYUI_LIVE_H3=1 时运行；验证单角色单动作的完整 sprite_set 流程（plan -> run 通过
    --media-cli comfyui_adapter.py -> 解帧/背景移除/质量检测/锚点对齐/颜色锁定/动作重定时/资产导出）。
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import shutil
import socket
import sys

import pytest

from forge_testutils import FIXTURES_DIR, SKILLS_DIR, run_cli, script_path

SCRIPTS = SKILLS_DIR / "generate2dmedia" / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))
import comfyui_client as cc  # noqa: E402

DEMO = FIXTURES_DIR / "comfyui" / "demo_i2v_last.api.json"
FIRST = FIXTURES_DIR / "comfyui" / "first.png"
LAST = FIXTURES_DIR / "comfyui" / "last.png"
REPO = Path(__file__).resolve().parents[1]
DEFAULT_URL = os.environ.get("FORGE_COMFYUI_LIVE_URL", "http://127.0.0.1:8188")


def _reachable(url: str) -> bool:
    if os.environ.get("FORGE_COMFYUI_LIVE", "1") == "0":
        return False
    try:
        cc.ComfyUIClient(url, timeout=2.0).system_stats(timeout=2.0)
        return True
    except Exception:  # noqa: BLE001
        return False


pytestmark = pytest.mark.skipif(not _reachable(DEFAULT_URL), reason="no live ComfyUI server at " + DEFAULT_URL)


def _mmss(timeout: float = 60.0) -> str:
    return f"{timeout:g}"


def test_live_demo_workflow_roundtrip(tmp_path):
    """真实 ComfyUI：上传首帧+尾帧，提交演示工作流（CreateVideo+SaveVideo），下载并发布 MP4。"""
    project = tmp_path / "project"
    project.mkdir()
    (project / "prompt.txt").write_text("live demo: hero breathing on flat magenta\n", encoding="utf-8")
    (project / "negative.txt").write_text("blurry\n", encoding="utf-8")
    (project / "first.png").write_bytes(FIRST.read_bytes())
    (project / "last.png").write_bytes(LAST.read_bytes())
    config = tmp_path / "config.json"
    config.write_text(json.dumps({"comfyui": {
        "url": DEFAULT_URL, "workflow": str(DEMO), "label": "ComfyUI live demo", "timeout": 60,
        "pollInterval": 0.2, "bindings": {
            "prompt": [{"node": "6", "input": "value"}], "negative": [{"node": "7", "input": "value"}],
            "seed": [{"node": "8", "input": "value"}],
            "first_frame": [{"node": "1", "input": "image"}],
            "last_frame": {"create": {"class_type": "LoadImage", "inputs": {"image": ""}, "id": "99"},
                           "targets": [{"node": "13", "input": "image2"}]},
            "resolution": {"mode": "width_height", "multiple": 32,
                           "width": {"node": "2", "input": "width"}, "height": {"node": "2", "input": "height"}},
            "output": {"node": "5"}}}}), encoding="utf-8")
    env = {**os.environ, "XDG_CONFIG_HOME": str(tmp_path / "xdg"), "APPDATA": str(tmp_path / "appdata")}
    result = run_cli([script_path("generate2dmedia", "comfyui_adapter"), "video", "--config", str(config),
                      "--prompt-file", "prompt.txt", "--reference", "first.png", "--last-frame", "last.png",
                      "--negative-prompt-file", "negative.txt", "--duration", "4", "--resolution", "480p",
                      "--seed", "7", "--out-dir", "out/live", "--poll-mode", "auto"],
                     "cp1252", env=env, cwd=project, timeout=120)
    assert result.returncode == 0, result.stderr
    assert result.stdout.isascii()
    payload = json.loads(result.stdout.strip())
    assert payload["status"] == "ok" and payload["route"] == "comfyui" and payload["lastFrameUsed"] is True
    out = project / "out" / "live"
    clip = out / "generated.mp4"
    assert clip.is_file() and clip.stat().st_size > 1000
    assert (out / "workflow.json").is_file() and (out / "job.json").is_file()
    job = json.loads((out / "job.json").read_text(encoding="utf-8"))
    assert job["status"] == "done" and job["output"]["filename"].endswith(".mp4")
    # 真实 ComfyUI 输出含音轨（H3/CreateVideo 无音频时也可能无）：无论有无音轨，发布结果可被 ffprobe 解码
    import shutil
    if shutil.which("ffprobe"):
        import subprocess
        probe = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height",
                                "-of", "json", str(clip)], capture_output=True, text=True, timeout=30)
        assert probe.returncode == 0, probe.stderr
        streams = json.loads(probe.stdout)["streams"]
        video = [s for s in streams if s.get("codec_type") == "video"]
        assert video and video[0]["width"] == 480 and video[0]["height"] == 480  # 480p 绑定到 ImageScale.width/height
        # 8 帧首帧 + 1 帧尾帧 = 9 帧（ImageScale 192x192 后 ImageBatch 追加尾帧）
        frame_probe = subprocess.run(["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0",
                                      "-show_entries", "stream=nb_read_frames", "-of", "json", str(clip)],
                                     capture_output=True, text=True, timeout=30)
        assert json.loads(frame_probe.stdout)["streams"][0]["nb_read_frames"] == "9"
        assert not [s for s in streams if s.get("codec_type") == "audio"]  # 发布前已去音轨
    # 同一请求再跑一次：复用已完成结果，不再提交（history 仍指向同一 prompt）
    again = run_cli([script_path("generate2dmedia", "comfyui_adapter"), "video", "--config", str(config),
                     "--prompt-file", "prompt.txt", "--reference", "first.png", "--last-frame", "last.png",
                     "--negative-prompt-file", "negative.txt", "--duration", "4", "--resolution", "480p",
                     "--seed", "7", "--out-dir", "out/live2", "--poll-mode", "auto"],
                    "cp1252", env=env, cwd=project, timeout=120)
    assert again.returncode == 0, again.stderr
    payload2 = json.loads(again.stdout.strip())
    assert payload2.get("reused") is True and payload2["sha256"] == payload["sha256"]

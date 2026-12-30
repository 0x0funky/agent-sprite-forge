"""China-accessible image providers (SiliconFlow, Zhipu BigModel, Alibaba Cloud DashScope, Volcengine Ark China).

Offline contract tests: the real generate_media.Transport talks to MockHTTPS (test_media_providers_common);
no socket is opened and no live API was called. Request and response shapes follow the vendors' official
documentation checked on 2026-12-29 (see references/china-providers.md).
"""
from __future__ import annotations

import base64
import json
from pathlib import Path

import pytest

from test_media_providers_common import (KEYS, assert_contracts, assert_no_secret, b64png, http, ledger_lines,  # noqa: F401
                                         no_network, png, project, run_media, run_route, surfaces)

import media_config
import media_providers

SILICONFLOW = "https://api.siliconflow.cn/v1"
ZHIPU = "https://open.bigmodel.cn/api/paas/v4"
DASHSCOPE = "https://dashscope.aliyuncs.com/api/v1"
WAN_CREATE = DASHSCOPE + "/services/aigc/image-generation/generation"
WANX_CREATE = DASHSCOPE + "/services/aigc/text2image/image-synthesis"
VOLCENGINE = "https://ark.cn-beijing.volces.com/api/v3"

PROMPT = "The same fox knight. Idle in place, facing LEFT. Flat #FF00FF."


def data_uri(path: Path) -> str:
    return "data:image/png;base64," + base64.b64encode(path.read_bytes()).decode()


def test_default_tiers_and_strict_model_lists():
    assert media_providers.default_model("siliconflow", "image") == ("Kwai-Kolors/Kolors", None)
    assert media_providers.default_model("siliconflow", "image", "hero") == ("Qwen/Qwen-Image", None)
    assert media_providers.default_model("zhipu", "image") == ("glm-image", None)
    assert media_providers.default_model("zhipu", "image", "draft") == ("cogview-4-250304", None)
    assert media_providers.default_model("zhipu", "image", "hero") == ("glm-image", None)
    assert media_providers.default_model("dashscope", "image") == ("wan2.6-t2i", None)
    assert media_providers.default_model("dashscope", "image", "draft") == ("wanx2.1-t2i-turbo", None)
    assert media_providers.default_model("volcengine", "image") == ("doubao-seedream-5-0-pro-260628", None)
    assert media_providers.default_model("volcengine", "image", "draft") == ("doubao-seedream-5-0-flash-260915", None)
    assert media_providers.default_model("volcengine", "image", "hero") == ("doubao-seedream-5-5-261028", None)
    # Only curated image models are accepted; video and unknown ids are refused before any request.
    for name in ("siliconflow", "zhipu", "dashscope", "volcengine"):
        assert media_providers.adapter(name).kinds == ("image",)
        assert media_providers.adapter(name).record["unknownModels"] == "none"


@pytest.mark.parametrize("provider,model", [
    ("siliconflow", "Qwen/not-a-model"),
    ("zhipu", "glm-image-9"),
    ("dashscope", "wan9.9-t2i"),
    ("volcengine", "doubao-seedream-9-0-260101"),
])
def test_unknown_models_are_refused(capsys, http, project, provider, model):
    rc, out, err = run_media(capsys, "image", "--provider", provider, "--model", model, "--prompt-file", "prompt.txt",
                             "--out-dir", "out/unknown", "--project-dir", ".")
    assert rc == 1 and "Unsupported image model" in err
    assert not http.requests


def test_key_env_precedence_and_the_shared_ark_key(monkeypatch, project):
    monkeypatch.setenv("ZHIPU_API_KEY", KEYS["ZHIPU_API_KEY"])
    assert media_config.api_key("zhipu") == KEYS["ZHIPU_API_KEY"]
    monkeypatch.setenv("ZHIPUAI_API_KEY", KEYS["ZHIPUAI_API_KEY"])
    assert media_config.api_key("zhipu") == KEYS["ZHIPUAI_API_KEY"]
    assert media_config.key_variable("zhipu") == "ZHIPUAI_API_KEY"
    monkeypatch.delenv("ZHIPUAI_API_KEY")
    monkeypatch.delenv("ZHIPU_API_KEY")
    assert media_config.api_key("zhipu") is None

    # ARK_API_KEY is shared by BytePlus ModelArk and Volcengine Ark China; the CN-specific variable wins.
    monkeypatch.setenv("ARK_API_KEY", KEYS["ARK_API_KEY"])
    assert media_config.api_key("byteplus") == KEYS["ARK_API_KEY"]
    assert media_config.api_key("volcengine") == KEYS["ARK_API_KEY"]
    assert media_config.key_variable("volcengine") == "ARK_API_KEY"
    monkeypatch.setenv("VOLCENGINE_ARK_API_KEY", KEYS["VOLCENGINE_ARK_API_KEY"])
    assert media_config.api_key("volcengine") == KEYS["VOLCENGINE_ARK_API_KEY"]
    assert media_config.api_key("byteplus") == KEYS["ARK_API_KEY"]
    monkeypatch.delenv("ARK_API_KEY")
    configured = media_config.configured()
    assert configured["byteplus"] is False and configured["volcengine"] is True


# --------------------------------------------------------------------------- SiliconFlow

def test_siliconflow_default_kolors_request_and_url_download(project, http, monkeypatch, capsys):
    monkeypatch.setenv("SILICONFLOW_API_KEY", KEYS["SILICONFLOW_API_KEY"])
    result_url = "https://siliconflow-result.example/img.png"
    http.on("POST", SILICONFLOW + "/images/generations",
            (200, {"images": [{"url": result_url}], "timings": {"inference": 0.5}, "seed": 7}))
    http.on("GET", result_url, (200, png((64, 64))))
    code, result, err = run_route(capsys, "image", "--prompt-file", "prompt.txt", "--route", "siliconflow",
                                  "--out-dir", "out/sf")
    assert code == 0, err
    assert (result["route"], result["model"]) == ("api:siliconflow", "Kwai-Kolors/Kolors")
    sent, = http.calls("POST")
    assert sent.headers["authorization"] == "Bearer " + KEYS["SILICONFLOW_API_KEY"]
    assert "x-enable-watermark" not in sent.headers  # the vendor's explicit AI watermark stays on by default
    body = sent.json()
    assert body == {"model": "Kwai-Kolors/Kolors", "prompt": PROMPT, "image_size": "1024x1024"}
    download = http.calls("GET")[-1]
    assert download.url == result_url and "authorization" not in download.headers
    job = json.loads(Path(result["job"]).read_text(encoding="utf-8"))
    assert job["status"] == "done" and job["returnedModel"] is None
    assert job["options"] == {"model": "Kwai-Kolors/Kolors", "image_size": "1024x1024"}
    assert result["estimateUsd"] is None  # no USD price row yet
    assert_contracts(job, project)
    assert_no_secret(*surfaces(project, "out/sf", json.dumps(result), err))


def test_siliconflow_qwen_image_edit_sends_images_and_omits_image_size(project, http, monkeypatch, capsys):
    monkeypatch.setenv("SILICONFLOW_API_KEY", KEYS["SILICONFLOW_API_KEY"])
    result_url = "https://siliconflow-result.example/edit.png"
    http.on("POST", SILICONFLOW + "/images/generations", (200, {"images": [{"url": result_url}]}))
    http.on("GET", result_url, (200, png((64, 64))))
    code, result, err = run_route(capsys, "image", "--prompt-file", "prompt.txt", "--route", "siliconflow",
                                  "--model", "Qwen/Qwen-Image-Edit-2509", "--reference", "master.png",
                                  "--reference", "peer.png", "--reference", "wide.png", "--out-dir", "out/sf-edit")
    assert code == 0, err
    assert result["model"] == "Qwen/Qwen-Image-Edit-2509"
    body = http.calls("POST")[0].json()
    assert body == {"model": "Qwen/Qwen-Image-Edit-2509", "prompt": PROMPT,
                    "images": [{"url": data_uri(project / name)} for name in ("master.png", "peer.png", "wide.png")]}
    assert "image_size" not in body
    job = json.loads(Path(result["job"]).read_text(encoding="utf-8"))
    assert job["options"]["images"] == [{"url": "<image>"}, {"url": "<image>"}, {"url": "<image>"}]
    assert_contracts(job, project)


def test_siliconflow_gates_generation_editing_and_reference_limits(project, http, monkeypatch, capsys):
    monkeypatch.setenv("SILICONFLOW_API_KEY", KEYS["SILICONFLOW_API_KEY"])
    # Qwen-Image is text-to-image only.
    rc, _, err = run_media(capsys, "image", "--provider", "siliconflow", "--model", "Qwen/Qwen-Image",
                           "--reference", "master.png", "--prompt-file", "prompt.txt", "--out-dir", "out/a",
                           "--project-dir", ".")
    assert rc == 1 and "text only" in err
    # The edit model needs a reference and takes at most three.
    rc, _, err = run_media(capsys, "image", "--provider", "siliconflow", "--model", "Qwen/Qwen-Image-Edit-2509",
                           "--prompt-file", "prompt.txt", "--out-dir", "out/b", "--project-dir", ".")
    assert rc == 1 and "pass --reference" in err
    rc, _, err = run_media(capsys, "image", "--provider", "siliconflow", "--model", "Kwai-Kolors/Kolors",
                           "--reference", "master.png", "--reference", "peer.png", "--prompt-file", "prompt.txt",
                           "--out-dir", "out/c", "--project-dir", ".")
    assert rc == 1 and "takes at most 1 reference image" in err
    assert not http.requests


# --------------------------------------------------------------------------- Zhipu / BigModel

def test_zhipu_glm_image_request_uses_the_zhipu_alias_and_url_result(project, http, monkeypatch, capsys):
    monkeypatch.setenv("ZHIPU_API_KEY", KEYS["ZHIPU_API_KEY"])
    result_url = "https://zhipu-result.example/img.png"
    http.on("POST", ZHIPU + "/images/generations",
            (200, {"created": 1798000000, "data": [{"url": result_url}]}))
    http.on("GET", result_url, (200, png((64, 64))))
    code, result, err = run_route(capsys, "image", "--prompt-file", "prompt.txt", "--route", "zhipu",
                                  "--out-dir", "out/glm")
    assert code == 0, err
    assert (result["route"], result["model"]) == ("api:zhipu", "glm-image")
    sent, = http.calls("POST")
    assert sent.headers["authorization"] == "Bearer " + KEYS["ZHIPU_API_KEY"]
    assert sent.json() == {"model": "glm-image", "prompt": PROMPT, "size": "1024x1024"}
    download = http.calls("GET")[-1]
    assert download.url == result_url and "authorization" not in download.headers
    assert result["estimateUsd"] is None
    job = json.loads(Path(result["job"]).read_text(encoding="utf-8"))
    assert job["status"] == "done" and job["capability"]["async"] is False
    assert_contracts(job, project)
    assert_no_secret(*surfaces(project, "out/glm", json.dumps(result), err))


def test_zhipu_draft_sends_quality_and_passes_through_provider_options(project, http, monkeypatch, capsys):
    monkeypatch.setenv("ZHIPUAI_API_KEY", KEYS["ZHIPUAI_API_KEY"])
    result_url = "https://zhipu-result.example/draft.png"
    http.on("POST", ZHIPU + "/images/generations", (200, {"data": [{"url": result_url}]}))
    http.on("GET", result_url, (200, png((64, 64))))
    code, result, err = run_route(capsys, "image", "--prompt-file", "prompt.txt", "--route", "zhipu",
                                  "--tier", "draft", "--provider-option", "quality=standard",
                                  "--provider-option", "user_id=player-0001",
                                  "--provider-option", "watermark_enabled=false", "--out-dir", "out/cog")
    assert code == 0, err
    body = http.calls("POST")[0].json()
    assert body == {"model": "cogview-4-250304", "prompt": PROMPT, "quality": "standard", "size": "1024x1024",
                    "user_id": "player-0001", "watermark_enabled": False}
    assert result["model"] == "cogview-4-250304"
    job = json.loads(Path(result["job"]).read_text(encoding="utf-8"))
    assert job["options"]["quality"] == "standard" and job["options"]["watermark_enabled"] is False
    assert_contracts(job, project)


def test_zhipu_gates_size_quality_references_and_reserved_options(project, http, monkeypatch, capsys):
    monkeypatch.setenv("ZHIPUAI_API_KEY", KEYS["ZHIPUAI_API_KEY"])
    cases = [
        ("--size", "1000x1000", "divisible by 32"),
        ("--size", "2080x2048", "each side must be 1024..2048 px"),
        ("--quality", "high", "provider-option quality"),
        ("--reference", "master.png", "text only"),
    ]
    for i, (flag, value, expected) in enumerate(cases):
        rc, _, err = run_media(capsys, "image", "--provider", "zhipu", "--model", "glm-image", flag, value,
                               "--prompt-file", "prompt.txt", "--out-dir", f"out/bad{i}", "--project-dir", ".")
        assert rc == 1 and expected in err, err
    # cogview-4-250304 has a different size rule (512-2048 px, multiples of 16).
    rc, _, err = run_media(capsys, "image", "--provider", "zhipu", "--model", "cogview-4-250304", "--size", "400x400",
                           "--prompt-file", "prompt.txt", "--out-dir", "out/small", "--project-dir", ".")
    assert rc == 1 and "512..2048 px" in err
    rc, _, err = run_media(capsys, "image", "--provider", "zhipu", "--model", "glm-image",
                           "--provider-option", "model=glm-image-2", "--prompt-file", "prompt.txt",
                           "--out-dir", "out/opt", "--project-dir", ".")
    assert rc == 1 and "model is set by ASF itself" in err
    # Provider quality names differ from ASF's --quality scale and are validated against the model record.
    rc, _, err = run_media(capsys, "image", "--provider", "zhipu", "--model", "glm-image",
                           "--provider-option", "quality=standard", "--prompt-file", "prompt.txt",
                           "--out-dir", "out/opt2", "--project-dir", ".")
    assert rc == 1 and "quality is one of hd" in err
    assert not http.requests


def test_zhipu_errors_and_content_filter_map_to_outcome_codes(project, http, monkeypatch, capsys):
    monkeypatch.setenv("ZHIPUAI_API_KEY", KEYS["ZHIPUAI_API_KEY"])
    http.on("POST", ZHIPU + "/images/generations",
            (400, {"error": {"code": "1301", "message": "content rejected"}}))
    rc, _, err = run_media(capsys, "image", "--provider", "zhipu", "--model", "glm-image", "--prompt-file",
                           "prompt.txt", "--out-dir", "out/err", "--project-dir", ".", "--execute")
    assert rc == 1 and len(http.requests) == 1
    job = json.loads((project / "out" / "err" / "job.json").read_text(encoding="utf-8"))
    assert job["receipt"]["outcomeCode"] == "moderation" and job["error"]["code"] == "1301"

    http.routes.clear()
    http.requests.clear()
    http.on("POST", ZHIPU + "/images/generations",
            (200, {"content_filter": [{"role": "assistant", "level": 0}]}))
    rc, _, err = run_media(capsys, "image", "--provider", "zhipu", "--model", "glm-image", "--prompt-file",
                           "prompt.txt", "--out-dir", "out/filter", "--project-dir", ".", "--execute")
    assert rc == 1 and "withheld the image" in err
    job = json.loads((project / "out" / "filter" / "job.json").read_text(encoding="utf-8"))
    assert job["status"] == "failed" and job["receipt"]["outcomeCode"] == "moderation"


# --------------------------------------------------------------------------- DashScope / Wanx

def test_dashscope_wan26_creates_an_async_task_polls_and_downloads(project, http, monkeypatch, capsys):
    monkeypatch.setenv("DASHSCOPE_API_KEY", KEYS["DASHSCOPE_API_KEY"])
    task_url = DASHSCOPE + "/tasks/task-wan-1"
    image_url = "https://dashscope-result-bj.oss-cn-beijing.aliyuncs.com/wan-1.png?Expires=1"
    http.on("POST", WAN_CREATE, (200, {"request_id": "req-1", "task_id": "task-wan-1", "status": "PENDING"},
                                  {"x-request-id": "req-1"}))
    http.on("GET", task_url,
            (200, {"output": {"task_id": "task-wan-1", "task_status": "PENDING"}}),
            (200, {"output": {"task_id": "task-wan-1", "task_status": "RUNNING"}}),
            (200, {"output": {"task_id": "task-wan-1", "task_status": "SUCCEEDED",
                              "results": [{"orig_prompt": PROMPT, "url": image_url}]},
                   "usage": {"image_count": 1}}))
    http.on("GET", image_url, (200, png((64, 64))))
    code, result, err = run_route(capsys, "image", "--prompt-file", "prompt.txt", "--route", "dashscope",
                                  "--provider-option", "parameters.prompt_extend=false",
                                  "--provider-option", "parameters.watermark=false", "--out-dir", "out/wan")
    assert code == 0, err
    assert (result["route"], result["model"]) == ("api:dashscope", "wan2.6-t2i")
    sent, = http.calls("POST")
    assert sent.url == WAN_CREATE
    assert sent.headers["authorization"] == "Bearer " + KEYS["DASHSCOPE_API_KEY"]
    assert sent.headers["x-dashscope-async"] == "enable"
    assert sent.json() == {"model": "wan2.6-t2i",
                           "input": {"messages": [{"role": "user", "content": [{"text": PROMPT}]}]},
                           "parameters": {"n": 1, "size": "1280*1280", "prompt_extend": False, "watermark": False}}
    assert any("adjusted to 1280x1280" in note for note in result["notes"])
    polls = [s for s in http.calls("GET") if s.url == task_url]
    assert len(polls) == 3 and all("x-dashscope-async" not in s.headers for s in polls)
    assert all(s.headers["authorization"] == "Bearer " + KEYS["DASHSCOPE_API_KEY"] for s in polls)
    download = http.calls("GET")[-1]
    assert download.url == image_url and "authorization" not in download.headers
    assert result["estimateUsd"] is None
    job = json.loads(Path(result["job"]).read_text(encoding="utf-8"))
    assert job["status"] == "done" and job["requestId"] == "task-wan-1"
    assert job["providerRequestId"] == "req-1" and job["capability"]["async"] is True
    assert job["options"] == {"model": "wan2.6-t2i",
                              "parameters": {"n": 1, "size": "1280*1280", "prompt_extend": False, "watermark": False}}
    assert_contracts(job, project)
    assert ledger_lines(project)[-1]["jobId"] == "task-wan-1"
    assert_no_secret(*surfaces(project, "out/wan", json.dumps(result), err))


def test_dashscope_wanx21_draft_uses_the_legacy_protocol_and_top_level_task_id(project, http, monkeypatch, capsys):
    monkeypatch.setenv("DASHSCOPE_API_KEY", KEYS["DASHSCOPE_API_KEY"])
    task_url = DASHSCOPE + "/tasks/task-wanx-1"
    image_url = "https://dashscope-result-bj.oss-cn-beijing.aliyuncs.com/wanx-1.png?Expires=1"
    http.on("POST", WANX_CREATE, (200, {"output": {"task_id": "task-wanx-1", "task_status": "PENDING"},
                                        "request_id": "req-2"}))
    http.on("GET", task_url, (200, {"output": {"task_id": "task-wanx-1", "task_status": "SUCCEEDED",
                                               "results": [{"url": image_url}]}}))
    http.on("GET", image_url, (200, png((64, 64))))
    code, result, err = run_route(capsys, "image", "--prompt-file", "prompt.txt", "--route", "dashscope",
                                  "--tier", "draft", "--size", "1024x1024", "--out-dir", "out/wanx")
    assert code == 0, err
    assert result["model"] == "wanx2.1-t2i-turbo"
    sent, = http.calls("POST")
    assert sent.url == WANX_CREATE and sent.headers["x-dashscope-async"] == "enable"
    assert sent.json() == {"model": "wanx2.1-t2i-turbo", "input": {"prompt": PROMPT},
                           "parameters": {"n": 1, "size": "1024*1024"}}
    job = json.loads(Path(result["job"]).read_text(encoding="utf-8"))
    assert job["status"] == "done" and job["requestId"] == "task-wanx-1"
    assert_contracts(job, project)


def test_dashscope_a_failed_task_is_final_and_never_resubmitted(project, http, monkeypatch, capsys):
    monkeypatch.setenv("DASHSCOPE_API_KEY", KEYS["DASHSCOPE_API_KEY"])
    task_url = DASHSCOPE + "/tasks/task-fail"
    http.on("POST", WAN_CREATE, (200, {"task_id": "task-fail", "status": "PENDING"}))
    http.on("GET", task_url, (200, {"output": {"task_id": "task-fail", "task_status": "FAILED",
                                               "code": "DataInspectionFailed", "message": "blocked"}}))
    code, _, err = run_route(capsys, "image", "--prompt-file", "prompt.txt", "--route", "dashscope",
                             "--out-dir", "out/fail")
    assert code == 1 and err.startswith("error: api:dashscope: moderation:") and len(http.calls("POST")) == 1
    job = json.loads((project / "out" / "fail" / "job.json").read_text(encoding="utf-8"))
    assert job["status"] == "failed" and job["error"]["code"] == "DataInspectionFailed"
    assert ledger_lines(project)[-1]["status"] == "unknown"  # moderation outcomes stay unknown, never "failed"


def test_dashscope_an_interrupted_poll_resumes_without_a_new_paid_request(project, http, monkeypatch, capsys):
    monkeypatch.setenv("DASHSCOPE_API_KEY", KEYS["DASHSCOPE_API_KEY"])
    task_url = DASHSCOPE + "/tasks/task-resume"
    image_url = "https://dashscope-result-bj.oss-cn-beijing.aliyuncs.com/wan-resume.png?Expires=1"
    http.on("POST", WAN_CREATE, (200, {"task_id": "task-resume", "status": "PENDING"}))
    http.on("GET", task_url,
            (503, {"code": "InternalError", "message": "Service unavailable", "request_id": "req-503"}),
            (200, {"output": {"task_id": "task-resume", "task_status": "SUCCEEDED",
                              "results": [{"url": image_url}]}}))
    http.on("GET", image_url, (200, png((64, 64))))
    rc, out, err = run_media(capsys, "image", "--provider", "dashscope", "--model", "wan2.6-t2i", "--prompt-file",
                             "prompt.txt", "--out-dir", "out/resume", "--project-dir", ".", "--execute")
    assert rc == 1 and "503" in err
    job = json.loads((project / "out" / "resume" / "job.json").read_text(encoding="utf-8"))
    assert job["status"] == "interrupted" and job["requestId"] == "task-resume"
    rc, job, err = run_media(capsys, "resume", "--job", "out/resume/job.json")
    assert rc == 0, err
    assert job["status"] == "done" and len(http.calls("POST")) == 1
    assert [s.url for s in http.calls("GET")][-2:] == [task_url, image_url]
    assert ledger_lines(project)[-1]["jobId"] == "task-resume"


def test_dashscope_gates_sizes_references_and_reserved_fields(project, http, monkeypatch, capsys):
    monkeypatch.setenv("DASHSCOPE_API_KEY", KEYS["DASHSCOPE_API_KEY"])
    base = ["image", "--provider", "dashscope", "--model", "wan2.6-t2i", "--prompt-file", "prompt.txt",
            "--project-dir", "."]
    rc, _, err = run_media(capsys, *base, "--size", "1500x300", "--out-dir", "out/x0")
    assert rc == 1 and "aspect ratio between 1:4 and 4:1" in err
    # 256x256 is raised into the 1,638,400..2,073,600 pixel window and stays square; the dry run shows the plan.
    rc, plan, err = run_media(capsys, *base, "--size", "256x256", "--out-dir", "out/x1")
    assert rc == 0, err
    assert plan["options"]["parameters"]["size"] == "1280*1280"
    assert any("adjusted to 1280x1280" in note for note in plan["notes"])
    rc, _, err = run_media(capsys, *base, "--reference", "master.png", "--out-dir", "out/x3")
    assert rc == 1 and "text only" in err
    rc, _, err = run_media(capsys, *base, "--provider-option", "parameters.n=4", "--out-dir", "out/x4")
    assert rc == 1 and "parameters.n is set by ASF itself" in err
    rc, _, err = run_media(capsys, *base, "--quality", "high", "--out-dir", "out/x5")
    assert rc == 1 and "takes --size only" in err
    assert not http.requests


# --------------------------------------------------------------------------- Volcengine Ark (China)

def test_volcengine_seedream_uses_the_cn_endpoint_and_its_own_key(project, http, monkeypatch, capsys):
    monkeypatch.setenv("ARK_API_KEY", KEYS["ARK_API_KEY"])
    monkeypatch.setenv("VOLCENGINE_ARK_API_KEY", KEYS["VOLCENGINE_ARK_API_KEY"])
    http.on("POST", VOLCENGINE + "/images/generations",
            (200, {"model": "doubao-seedream-5-0-pro-260628", "created": 1,
                   "data": [{"b64_json": b64png(), "size": "1024x1024"}],
                   "usage": {"generated_images": 1, "output_tokens": 4096, "total_tokens": 4096}}))
    code, result, err = run_route(capsys, "image", "--prompt-file", "prompt.txt", "--route", "volcengine",
                                  "--out-dir", "out/seed-cn")
    assert code == 0, err
    assert (result["route"], result["model"]) == ("api:volcengine", "doubao-seedream-5-0-pro-260628")
    sent, = http.requests
    assert sent.url == VOLCENGINE + "/images/generations"
    assert sent.headers["authorization"] == "Bearer " + KEYS["VOLCENGINE_ARK_API_KEY"]
    body = sent.json()
    assert body == {"model": "doubao-seedream-5-0-pro-260628", "prompt": PROMPT, "response_format": "b64_json",
                    "output_format": "png", "watermark": False, "size": "1024x1024"}
    job = json.loads(Path(result["job"]).read_text(encoding="utf-8"))
    assert job["status"] == "done" and job["returnedModel"] == "doubao-seedream-5-0-pro-260628"
    assert_contracts(job, project)
    assert_no_secret(*surfaces(project, "out/seed-cn", json.dumps(result), err))


def test_volcengine_seedream55_hero_sends_references_and_native_transparency(project, http, monkeypatch, capsys):
    monkeypatch.setenv("ARK_API_KEY", KEYS["ARK_API_KEY"])
    http.on("POST", VOLCENGINE + "/images/generations",
            (200, {"model": "doubao-seedream-5-5-261028", "data": [{"b64_json": b64png(), "size": "1024x1024"}]}))
    code, result, err = run_route(capsys, "image", "--prompt-file", "prompt.txt", "--route", "volcengine",
                                  "--tier", "hero", "--reference", "master.png", "--reference", "peer.png",
                                  "--transparent", "--out-dir", "out/seed-rgba")
    assert code == 0, err
    assert result["model"] == "doubao-seedream-5-5-261028"
    body = http.calls("POST")[0].json()
    assert body == {"model": "doubao-seedream-5-5-261028", "prompt": PROMPT, "response_format": "b64_json",
                    "output_format": "png", "watermark": False, "size": "1024x1024", "background": "transparent",
                    "image": [data_uri(project / "master.png"), data_uri(project / "peer.png")]}
    assert not result.get("notes")  # Seedream-5.5 has native RGBA, so the route does not key-colour it
    job = json.loads(Path(result["job"]).read_text(encoding="utf-8"))
    assert job["options"]["background"] == "transparent"
    assert job["options"]["image"] == ["<image>", "<image>"]
    assert_contracts(job, project)


def test_volcengine_gates_transparency_models_and_pixel_range(project, http, monkeypatch, capsys):
    monkeypatch.setenv("ARK_API_KEY", KEYS["ARK_API_KEY"])
    rc, _, err = run_media(capsys, "image", "--provider", "volcengine", "--model", "doubao-seedream-5-0-pro-260628",
                           "--transparent", "--prompt-file", "prompt.txt", "--out-dir", "out/v0", "--project-dir", ".")
    assert rc == 1 and "flat key colour" in err
    rc, _, err = run_media(capsys, "image", "--provider", "volcengine", "--model", "doubao-seedream-5-5-261028",
                           "--size", "3000x3000", "--prompt-file", "prompt.txt", "--out-dir", "out/v1",
                           "--project-dir", ".")
    assert rc == 1 and "renders at most 8,294,400 pixels" in err
    rc, _, err = run_media(capsys, "image", "--provider", "volcengine", "--model", "doubao-seedream-4-0-250828",
                           "--prompt-file", "prompt.txt", "--out-dir", "out/v2", "--project-dir", ".")
    assert rc == 1 and "Unsupported image model" in err
    assert not http.requests


def test_shared_ark_key_keeps_byteplus_first_in_the_default_order(project, monkeypatch, capsys):
    monkeypatch.setenv("ARK_API_KEY", KEYS["ARK_API_KEY"])
    code, result, _ = run_route(capsys, "resolve", "--kind", "image")
    assert code == 0 and result["route"] == "api:byteplus" and result["model"] == "dola-seedream-5-0-pro-260628"
    assert result["available"] == ["api:byteplus", "api:volcengine"]
    monkeypatch.setenv("VOLCENGINE_ARK_API_KEY", KEYS["VOLCENGINE_ARK_API_KEY"])
    code, result, _ = run_route(capsys, "resolve", "--kind", "image")
    assert code == 0 and result["route"] == "api:byteplus" and result["available"] == ["api:byteplus",
                                                                                         "api:volcengine"]


# --------------------------------------------------------------------------- shared error mapping

@pytest.mark.parametrize("provider,status,fields,expected", [
    ("siliconflow", 429, {"code": "insufficient_balance", "message": "余额不足"}, "quota"),
    ("siliconflow", 400, {"code": "invalid_parameter", "message": "content policy violated"}, "moderation"),
    ("zhipu", 400, {"code": "1113", "message": "余额不足"}, "quota"),
    ("zhipu", 400, {"code": "1301", "message": "内容不安全"}, "moderation"),
    ("zhipu", 401, {"code": "1002", "message": "令牌无效"}, "auth"),
    ("zhipu", 400, {"code": "1211", "message": "模型不存在"}, "entitlement"),
    ("dashscope", 400, {"code": "DataInspectionFailed", "message": "Input data may contain inappropriate content"},
     "moderation"),
    ("dashscope", 403, {"code": "Arrearage", "message": "Access denied, please make sure your account is in good "
                                                        "standing"}, "quota"),
    ("dashscope", 429, {"code": "Throttling", "message": "Requests rate limit exceeded"}, "rate_limit"),
    ("dashscope", 401, {"code": "InvalidApiKey", "message": "Invalid API-key provided"}, "auth"),
    ("volcengine", 400, {"code": "InputImageSensitiveContentDetected.PrivacyInformation", "message": "blocked"},
     "moderation"),
    ("volcengine", 403, {"code": "AccountOverdueError", "message": "overdue"}, "quota"),
])
def test_provider_error_codes_map_to_asf_outcomes(provider, status, fields, expected):
    assert media_providers.adapter(provider).classify(status, fields) == expected

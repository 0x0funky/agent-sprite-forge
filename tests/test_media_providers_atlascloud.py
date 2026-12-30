"""Atlas Cloud adapter (media_providers.AtlasCloudAdapter): text to image through the asynchronous
generateImage / prediction API: the request shape, polling, a failed prediction, an interrupted poll that
resumes, error codes and gating.

Offline: the real generate_media.Transport talks to MockHTTPS (test_media_providers_common). The shapes follow
the Atlas Cloud API as read on 2026-12-30.
"""
from __future__ import annotations

import json

import pytest

from test_media_providers_common import (KEYS, assert_contracts, assert_no_secret, http, ledger_lines, no_network,  # noqa: F401
                                         png, project, run_media, run_route, surfaces)

API = "https://api.atlascloud.ai/api/v1"
MODEL = "google/nano-banana-2/text-to-image"
KEY = KEYS["ATLASCLOUD_API_KEY"]
OUTPUT = "https://cdn.atlascloud.example/out/image.png"
PREDICTION = f"{API}/model/prediction/pred-1"


@pytest.fixture
def key(monkeypatch, project):
    monkeypatch.setenv("ATLASCLOUD_API_KEY", KEY)


def done(status, **extra):
    return 200, {"code": 200, "data": {"id": "pred-1", "status": status, **extra}}


def script(http, states=("processing", "completed"), submit=None, replies=None):
    """Script one prediction: the submit answer, the status answers (or replies verbatim) and the image."""
    http.on("POST", f"{API}/model/generateImage", submit or (200, {"code": 200, "data": {"id": "pred-1", "status": "starting"}}),
            exact=True)
    replies = replies or [done(s, **({"outputs": [OUTPUT]} if s == "completed" else {})) for s in states]
    http.on("GET", PREDICTION, *replies, exact=True)
    http.on("GET", OUTPUT, (200, png((64, 64), (30, 100, 180))), exact=True)


def test_text_to_image_submits_polls_and_downloads(project, http, key, capsys):
    script(http)
    code, result, err = run_route(capsys, "image", "--prompt-file", "prompt.txt", "--route", "atlascloud", "--size",
                                  "1792x1024", "--out-dir", "out/a")
    assert code == 0, err
    assert (result["route"], result["model"]) == ("api:atlascloud", MODEL)
    sent, = http.calls("POST")
    assert sent.headers["authorization"] == "Bearer " + KEY and sent.headers["content-type"] == "application/json"
    body = json.loads(sent.body)
    assert body["model"] == MODEL and body["aspect_ratio"] == "16:9" and body["resolution"] == "2k"
    assert body["output_format"] == "png" and "enable_sync_mode" not in body
    assert [s.url for s in http.calls("GET")] == [PREDICTION, PREDICTION, OUTPUT]
    job = json.loads((project / "out" / "a" / "job.json").read_text(encoding="utf-8"))
    assert job["status"] == "done" and job["requestId"] == "pred-1"
    assert_contracts(job, project)
    assert ledger_lines(project)[-1]["jobId"] == "pred-1"
    assert_no_secret(*surfaces(project, "out/a", err, json.dumps(result)))


def test_the_default_size_is_one_k_square(project, http, key, capsys):
    script(http, states=("completed",))
    code, _, err = run_route(capsys, "image", "--prompt-file", "prompt.txt", "--route", "atlascloud", "--out-dir", "out/d")
    assert code == 0, err
    body = json.loads(http.calls("POST")[0].body)
    assert (body["aspect_ratio"], body["resolution"]) == ("1:1", "1k")


def test_a_failed_prediction_is_final_and_never_resubmitted(project, http, key, capsys):
    script(http, replies=[done("processing"), done("failed", error="Content blocked by safety filter")])
    code, _, err = run_media(capsys, "image", "--provider", "atlascloud", "--model", MODEL, "--prompt-file", "prompt.txt",
                             "--out-dir", "out/f", "--project-dir", ".", "--execute")
    assert code == 1 and "failed" in err
    job = json.loads((project / "out" / "f" / "job.json").read_text(encoding="utf-8"))
    assert job["status"] == "failed" and job["receipt"]["outcomeCode"] == "moderation"
    assert len(http.calls("POST")) == 1


def test_an_interrupted_poll_resumes_without_a_new_paid_request(project, http, key, capsys):
    script(http, replies=[(503, {"message": "unavailable"}), done("completed", outputs=[OUTPUT])])
    rc, _, err = run_media(capsys, "image", "--provider", "atlascloud", "--model", MODEL, "--prompt-file", "prompt.txt",
                           "--out-dir", "out/r", "--project-dir", ".", "--execute")
    assert rc == 1 and "503" in err
    job = json.loads((project / "out" / "r" / "job.json").read_text(encoding="utf-8"))
    assert job["status"] == "interrupted" and job["requestId"] == "pred-1"
    rc, job, err = run_media(capsys, "resume", "--job", "out/r/job.json")
    assert rc == 0, err
    assert job["status"] == "done" and len(http.calls("POST")) == 1
    assert [s.url for s in http.calls("GET")][-2:] == [PREDICTION, OUTPUT]


@pytest.mark.parametrize("status,code", [(401, "auth"), (402, "quota"), (429, "rate_limit")])
def test_error_answers_get_an_outcome_code(project, http, key, capsys, status, code):
    http.on("POST", f"{API}/model/generateImage", (status, {"code": status, "message": "no way"}), exact=True)
    rc, _, err = run_route(capsys, "image", "--prompt-file", "prompt.txt", "--route", "atlascloud", "--out-dir", "out/e")
    assert rc == 1 and err.startswith(f"error: api:atlascloud: {code}:") and len(http.calls("POST")) == 1


def test_a_submit_answer_without_an_id_is_refused_for_resubmission(project, http, key, capsys):
    script(http, submit=(200, {"code": 200, "data": {}}))
    rc, _, err = run_route(capsys, "image", "--prompt-file", "prompt.txt", "--route", "atlascloud", "--out-dir", "out/n")
    assert rc == 1 and "valid prediction id" in err and len(http.calls("POST")) == 1


def test_gating_refuses_what_the_model_cannot_do_before_anything_is_sent(project, http, key, capsys):
    (project / "still.png").write_bytes(png((512, 512)))
    code, _, err = run_media(capsys, "image", "--provider", "atlascloud", "--model", MODEL, "--prompt-file", "prompt.txt",
                             "--reference", "still.png", "--out-dir", "out/g1", "--project-dir", ".", "--execute")
    assert code == 1 and "at most 0 reference image" in err
    code, _, err = run_media(capsys, "image", "--provider", "atlascloud", "--model", "google/nano-banana-2/edit",
                             "--prompt-file", "prompt.txt", "--out-dir", "out/g2", "--project-dir", ".", "--execute")
    assert code == 1 and "Unsupported image model" in err
    code, _, err = run_media(capsys, "image", "--provider", "atlascloud", "--model", MODEL, "--prompt-file", "prompt.txt",
                             "--provider-option", "prompt=x", "--out-dir", "out/g3", "--project-dir", ".", "--execute")
    assert code == 1 and "set by ASF itself" in err
    assert not http.requests

"""Gemini Omni: image-to-video through the Interactions API. Offline (MockHTTPS)."""
from __future__ import annotations

import base64
import io
import json

import pytest
from PIL import Image

from test_media_providers_common import (KEYS, assert_no_secret, assert_valid_contract, configure, http,  # noqa: F401
                                         media_providers, no_network, png, project, route_media, run_route)
from test_media_providers_gemini import key  # noqa: F401

SUBMIT = "https://generativelanguage.googleapis.com/v1beta/interactions"
FILE_URI = "https://generativelanguage.googleapis.com/v1beta/files/abc:download?alt=media"
VIDEO = ("video", "--prompt-file", "prompt.txt", "--reference", "master.png", "--route", "gemini", "--out-dir", "out/v")


def request(**changes):
    size = changes.pop("size", (64, 64))
    data = png(size)
    meta = {"mime": "image/png", "size": list(size), "bytes": len(data)}
    values = {"kind": "video", "model": "gemini-omni-1.2-flash", "prompt": "She walks.", "references": [(meta, data)],
              "duration": 6, "resolution": "720p", **changes}
    if values.pop("pin", False):
        values["last_frame"] = (meta, data)
    return media_providers.MediaRequest(**values)


def body(req):
    built = media_providers.adapter("gemini").build(req, media_providers.adapter("gemini").api_base)
    return built, json.loads(built.body)


NAMED_ONLY = "api:gemini: serves video only when it is named (--route gemini)"


@pytest.mark.parametrize("order", [None, ["gemini"], {"video": ["gemini"]}])
@pytest.mark.parametrize("extra", [(), ("--route", "auto"), ("--route", "api"), ("--model", "gemini-omni-1.2-flash")])
def test_a_gemini_key_never_pays_for_a_clip_unasked(project, http, key, capsys, order, extra):
    """The key may be there for images: only --route gemini may spend it on video."""
    if order is not None:
        configure(providers={"order": order})
    code, result, _ = run_route(capsys, "resolve", "--kind", "video", *extra[:2 if "--route" in extra else 0])
    assert code == 3 and "api:gemini" not in result.get("order", []) and NAMED_ONLY in result["skipped"]
    code, _, _ = run_route(capsys, "video", "--prompt-file", "prompt.txt", "--reference", "master.png", *extra,
                           "--out-dir", "out/v")
    assert code == 3 and not http.requests and not (project / "out").exists()


def test_other_keys_keep_their_video_route(project, key, monkeypatch, capsys):
    monkeypatch.setenv("XAI_API_KEY", KEYS["XAI_API_KEY"])
    monkeypatch.setenv("FAL_KEY", KEYS["FAL_KEY"])
    configure(providers={"order": ["gemini"]})  # leads for images, changes nothing for video
    assert run_route(capsys, "resolve", "--kind", "image")[1]["route"] == "api:gemini"
    result = run_route(capsys, "resolve", "--kind", "video")[1]
    assert result["available"] == ["api:xai", "api:fal"] and NAMED_ONLY in result["skipped"]
    result = run_route(capsys, "resolve", "--kind", "video", "--route", "gemini")[1]
    assert (result["route"], result["available"]) == ("api:gemini", ["api:gemini"])


def test_a_square_still_is_padded_and_the_crop_is_kept():
    built, fields = body(request())
    assert built.endpoint == SUBMIT and fields["background"] is True
    image, text = fields["input"]
    with Image.open(io.BytesIO(base64.b64decode(image["data"]))) as sent:
        assert abs(sent.width / sent.height - 16 / 9) < 0.03
    assert text["text"].startswith("She walks.") and "starting frame" in text["text"]
    assert fields["response_format"] == {"type": "video", "delivery": "uri", "aspect_ratio": "16:9", "duration": "6s",
                                         "resolution": "720p"}
    assert built.extra["crop"]["height"] == 1 and built.warnings
    assert built.pricing["quantity"] == 6 and "not included" in built.pricing["note"]


def test_a_last_frame_is_the_second_image():
    _, fields = body(request(pin=True))
    assert [part["type"] for part in fields["input"]] == ["image", "image", "text"]
    assert "final frame" in fields["input"][-1]["text"]


@pytest.mark.parametrize("pin", [False, True])
def test_a_prompt_that_names_its_frames_is_sent_as_it_is(pin):
    prompt = "Use the supplied image as the First Frame and last frame. One shot."
    _, fields = body(request(prompt=prompt, pin=pin))
    assert fields["input"][-1]["text"] == prompt


@pytest.mark.parametrize("changes, message", [
    ({"resolution": "480p"}, "720p, 1080p"), ({"duration": 2}, "3..15"), ({"duration": 12, "pin": True}, "at most 10 s")])
def test_what_omni_cannot_do_is_refused_before_sending(changes, message):
    with pytest.raises(media_providers.MediaError, match=message):
        media_providers.adapter("gemini").check(request(**changes))


def test_a_pinned_clip_is_shortened_not_refused(project, key, capsys):
    code, result, err = run_route(capsys, *VIDEO, "--last-frame", "master.png", "--duration", "14", "--dry-run")
    assert code == 0, err
    assert "10 s" in json.dumps(result) + err


def test_submit_poll_and_result():
    adapter = media_providers.adapter("gemini")
    assert adapter.read_submit({"id": "int-9", "status": "in_progress"}, "video").id == "int-9"
    record = {"requestId": "int-9", "kind": "video"}
    assert adapter.status_url(record, adapter.api_base) == SUBMIT + "/int-9"
    assert adapter.status({"status": "in_progress"}, record) == ("pending", None)
    state, media = adapter.status({"status": "completed", "output_video": {"type": "video", "uri": FILE_URI}}, record)
    assert state == "done" and media.url == FILE_URI and media.auth
    steps = {"status": "completed", "steps": [{"content": [{"type": "video", "uri": "https://cdn.example/v.mp4"}]}]}
    assert not adapter.status(steps, record)[1].auth  # another host never gets the key
    for bad in ({"status": "in_progress"}, {"status": "in_progress", "id": "../x"}):
        with pytest.raises(media_providers.MediaError, match="no interaction id"):
            adapter.read_submit(bad, "video")
    with pytest.raises(media_providers.MediaError, match="HTTPS URI"):
        adapter.status({"status": "completed", "output_video": {"uri": "http://plain.example/v.mp4"}}, record)


def test_a_failed_job_is_final():
    adapter = media_providers.adapter("gemini")
    failed = {"status": "failed", "errors": [{"message": "blocked"}]}
    with pytest.raises(media_providers.JobFailure, match="blocked"):
        adapter.status(failed, {"requestId": "int-9"})
    with pytest.raises(media_providers.MediaError, match="blocked"):
        adapter.refusal(failed)


def test_the_paid_route_sends_the_key_once_and_never_stores_it(project, http, key, capsys):
    http.on("POST", SUBMIT, (200, {"id": "int-1", "status": "failed", "errors": [{"message": "blocked"}]}))
    code, _, err = run_route(capsys, *VIDEO)
    assert code == 1 and "blocked" in err
    sent, = http.requests  # never retried, never handed to another provider
    assert sent.headers["x-goog-api-key"] == KEYS["GEMINI_API_KEY"] and "authorization" not in sent.headers
    assert not any(KEYS["GEMINI_API_KEY"] in path.read_text(encoding="utf-8", errors="ignore")
                   for path in project.rglob("*.json*"))


def test_the_doctor_reports_gemini_video(project, tmp_path, monkeypatch):
    doctor = route_media.forge_doctor
    monkeypatch.setenv("PATH", str(tmp_path))
    monkeypatch.setenv("GEMINI_API_KEY", KEYS["GEMINI_API_KEY"])
    report = doctor.diagnose(host_tools="none", project_dir=project, run_versions=False, console_encoding="utf-8")
    assert report["providers"]["gemini"]["kinds"] == ["image", "video"]
    assert "api:gemini" in report["routeOrder"]["image"] and "api:gemini" not in report["routeOrder"]["video"]
    assert_valid_contract(report, "media", "doctor_v1", skill="generate2dmedia")
    assert_no_secret(json.dumps(report), doctor.render_text(report))

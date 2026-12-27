"""The Antigravity (local CLI) route, antigravity-cli: Google's agy and its image generator, through cli_media.py and
route_media.py (measured on agy 1.5.21, 2026-12-02).

Offline: agy is tests/fixtures/fake_cli/fake_agy.py run with this interpreter (it prints the events the real agy
printed), and FORGE_AGY_HOME, CODEX_HOME and GROK_HOME point at temporary folders, so the real ~/.gemini is never
read, no real CLI is started and nothing contacts a provider.
"""
from __future__ import annotations

import io
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from types import SimpleNamespace

from PIL import Image
import pytest

from forge_testutils import FIXTURES_DIR, SKILLS_DIR, assert_valid_contract

SCRIPTS = SKILLS_DIR / "generate2dmedia" / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))
import cli_media  # noqa: E402  (the instances the scripts themselves import)
import forge_doctor  # noqa: E402
import media_config  # noqa: E402
import media_ledger  # noqa: E402
import route_media  # noqa: E402

FAKES = FIXTURES_DIR / "fake_cli"
CONVERSATION = "c3071984-b448-4ae8-94a6-4646a2ed550a"
SUBAGENT = "dfc599f6-70ea-4715-947b-d983c6eb5f87"
COMMAND = ["--input-format", "stream-json", "--output-format", "stream-json", "--mode", "accept-edits"]
CANARIES = {"GEMINI_API_KEY": "gemini-canary-0123456789abcdef", "GOOGLE_API_KEY": "google-canary-0123456789abcdef",
            "OPENAI_API_KEY": "sk-agy-canary-0123456789abcdef"}


def png(size=(32, 48), colour=(255, 0, 255), kind="PNG") -> bytes:
    output = io.BytesIO()
    Image.new("RGB", size, colour).save(output, kind)
    return output.getvalue()


@pytest.fixture
def env(tmp_path, monkeypatch):
    """A project as cwd, the fake agy (Codex and Grok not installed), every CLI home and the user config folder in
    temporary folders, no key, no cap."""
    for name in (*media_config.KEY_VARIABLES, "CODEX_API_KEY", media_ledger.MAX_PAID_ENV, route_media.FAKE_ENV,
                 "FAKE_CLI_MODE", "FAKE_AGY_VERSION", "FAKE_AGY_STRANGER", "FAKE_AGY_OUTSIDE", "FAKE_THREAD_ID",
                 "FAKE_SESSION_ID", "FAKE_CODEX_VERSION", "FAKE_GROK_VERSION", media_config.AGY_MODEL_ENV,
                 *media_ledger.SESSION_ENV.values()):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("APPDATA", str(tmp_path / "appdata"))
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "xdg"))
    monkeypatch.setenv("CODEX_HOME", str(tmp_path / "codex-home"))
    monkeypatch.setenv("GROK_HOME", str(tmp_path / "grok-home"))
    monkeypatch.setenv("FORGE_GROK_ISOLATED_HOME", str(tmp_path / "isolated-home"))
    monkeypatch.setenv("FORGE_AGY_HOME", str(tmp_path / "agy-home"))
    monkeypatch.setenv("FAKE_AGY_CONVERSATION", CONVERSATION)
    monkeypatch.setenv("FAKE_AGY_SUBAGENT", SUBAGENT)
    log = tmp_path / "fake.log"
    monkeypatch.setenv("FAKE_CLI_LOG", str(log))
    project = tmp_path / "project"
    project.mkdir()
    monkeypatch.chdir(project)
    installed = {"codex": False, "agy": True, "grok": False}

    def fake(cli):
        if not installed[cli]:
            return cli_media.RouteCli([], forge_doctor.CliInfo(cli, problem="not found on PATH"))
        path = FAKES / f"fake_{cli}.py"
        return cli_media.RouteCli([sys.executable, str(path)], forge_doctor.CliInfo(cli, path=path, source="test"))

    monkeypatch.setattr(cli_media, "resolve_route_cli", fake)
    monkeypatch.setattr(cli_media, "_agy_notes", lambda: tmp_path / "agy-notes")
    (project / "prompt.txt").write_text("One square 1024x1024 image of a small red gem on flat #FF00FF.", encoding="utf-8")
    (project / "first.png").write_bytes(png())
    (project / "peer.png").write_bytes(png(colour=(10, 200, 10)))
    return SimpleNamespace(tmp=tmp_path, project=project, log=log, installed=installed,
                           brain=tmp_path / "agy-home" / "brain")


def run_route(capsys, *argv):
    """route_media.main in-process: (exit code, the one-line JSON on stdout or None, stderr)."""
    code = route_media.main(list(argv))
    out, err = capsys.readouterr()
    lines = [line for line in out.splitlines() if line.strip()]
    assert len(lines) <= 1, out
    assert out.isascii() and err.isascii()
    return code, json.loads(lines[0]) if lines else None, err


def run_cli_media(capsys, *argv):
    code = cli_media.main(list(argv))
    out, err = capsys.readouterr()
    lines = [line for line in out.splitlines() if line.strip()]
    assert len(lines) <= 1, out
    assert out.isascii() and err.isascii()
    return code, json.loads(lines[0]) if lines else None, err


def agy_args(output="out/gem", *extra):
    return ["image", "--route", "antigravity-cli", "--prompt-file", "prompt.txt", "--output-dir", output, *extra]


def turns(log: Path) -> list[dict]:
    """The logged agy turns (anything but --version)."""
    entries = [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()] if log.exists() else []
    return [e for e in entries if e.get("cli") == "agy" and e["argv"][:1] != ["--version"]]


def ledger_states(project: Path) -> list[str]:
    return [state["status"] for state in media_ledger.Ledger(project).entries().values()]


def run_records(project: Path) -> list[dict]:
    return [json.loads(p.read_text(encoding="utf-8")) for p in sorted((project / ".forge" / "cli-runs").glob("*.json"))]


def leftovers(folder: Path) -> list[str]:
    """Anything a run leaves beside its output folder (agy's work folder must be gone)."""
    return sorted(p.name for p in folder.iterdir()) if folder.exists() else []


def configure(**fields) -> None:
    path = media_config.config_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(fields), encoding="utf-8")


# --------------------------------------------------------------------------- the route order

def test_route_order_and_explicit_selection(env, capsys, monkeypatch):
    """Images and edits try Codex (local CLI), then Antigravity (local CLI), then Grok (local CLI); a route named
    explicitly wins; resolve reports it. Antigravity takes up to 8 references and makes no video."""
    env.installed.update(codex=True, grok=True)
    code, result, _ = run_route(capsys, "resolve", "--kind", "image")
    assert code == 0 and result["route"] == "local:codex-cli"
    assert result["order"][-3:] == ["local:codex-cli", "local:antigravity-cli", "local:grok-cli"]
    assert result["available"] == ["local:codex-cli", "local:antigravity-cli", "local:grok-cli"]
    code, result, _ = run_route(capsys, "resolve", "--kind", "image", "--route", "antigravity-cli")
    assert (code, result["route"], result["label"], result["order"]) == (
        0, "local:antigravity-cli", "Antigravity (local CLI)", ["local:antigravity-cli"])
    code, result, _ = run_route(capsys, "resolve", "--kind", "image", "--route", "local", "--references", "2")
    assert result["available"] == ["local:codex-cli", "local:antigravity-cli"]
    env.installed["codex"] = False
    code, result, _ = run_route(capsys, "resolve", "--kind", "image", "--references", "2")
    assert result["route"] == "local:antigravity-cli" and result["available"] == ["local:antigravity-cli"]
    assert "local:codex-cli: Codex CLI is not installed (not found on PATH)" in result["skipped"]
    code, result, _ = run_route(capsys, "resolve", "--kind", "image", "--references", "9")
    assert code == 3 and "local:antigravity-cli: takes at most 8 reference images" in result["skipped"]
    configure(providers={"order": ["antigravity-cli"]})
    env.installed["codex"] = True
    assert run_route(capsys, "resolve", "--kind", "image")[1]["route"] == "local:antigravity-cli"
    with pytest.raises(SystemExit) as usage:
        route_media.main(["resolve", "--kind", "video", "--route", "antigravity-cli"])
    assert usage.value.code == 2
    capsys.readouterr()
    code, _, err = run_route(capsys, "image", "--prompt-file", "prompt.txt", "--route", "antigravity-cli", "--model",
                             "gemini-4-neon-low", "--out-dir", "out/x")
    assert code == 1 and "FORGE_AGY_MODEL" in err and not turns(env.log)


def test_route_auto_of_cli_media_takes_antigravity_when_codex_has_no_proof(env, capsys):
    env.installed.update(codex=True, grok=True)
    proofs = [{"route": route, "tool": "image_gen", "version": version, "level": "VERIFIED", "recipe": recipe,
               "verifiedAt": "2026-12-02T03:00:00.000Z", "runId": "ab" * 16, "artifactSha256": "cd" * 32}
              for route, version, recipe in (("antigravity-cli", "1.5.21", "agy-stream-image/1"),
                                             ("grok-cli", "1.0.40", "grok-headless-image/1"))]
    (env.project / ".forge").mkdir()
    (env.project / ".forge" / "route-proofs.json").write_text(json.dumps({"schema": forge_doctor.PROOFS_SCHEMA,
                                                                         "proofs": proofs}), encoding="utf-8")
    code, summary, err = run_cli_media(capsys, "image", "--route", "auto", "--prompt-file", "prompt.txt",
                                       "--reference", "first.png", "--output-dir", "out/auto", "--execute")
    assert code == 0, err
    assert summary["route"] == "antigravity-cli" and summary["label"] == "Antigravity (local CLI)"
    assert summary["routeChoice"]["order"] == ["codex-cli", "antigravity-cli", "grok-cli"]
    assert summary["routeChoice"]["skipped"] == ["codex-cli: no VERIFIED proof for 0.155.1"]


# --------------------------------------------------------------------------- one image, end to end

def test_image_with_references_through_route_media(env, capsys, monkeypatch):
    """The whole route: a hidden work folder beside the output, the references copied into it, ONE stream-json line
    naming them by absolute path in order with the art direction verbatim, the image the answer names adopted from
    AGY_HOME/brain/<conversation>/, published as PNG with its provenance, the ledger line and the proof."""
    for name, value in CANARIES.items():  # the local group only: these keys must never reach agy
        monkeypatch.setenv(name, value)
    code, result, err = run_route(capsys, "image", "--prompt-file", "prompt.txt", "--reference", "first.png",
                                  "--reference", "peer.png", "--route", "local", "--out-dir", "out/master")
    assert code == 0, err
    assert list(result)[:5] == ["status", "route", "artifact", "sha256", "estimateUsd"]
    assert (result["status"], result["route"], result["estimateUsd"]) == ("ok", "local:antigravity-cli", 0.0)
    assert (result["label"], result["model"]) == ("Antigravity (local CLI)", "agy-image_gen")
    assert (result["conversationId"], result["agentModel"]) == (CONVERSATION, "gemini-4-neon-low")
    out = env.project / "out" / "master"
    assert sorted(p.name for p in out.iterdir()) == ["generated.png", "job.json", "prompt.txt"]
    assert leftovers(env.project / "out") == ["master"]  # the work folder is gone
    artifact = Path(result["artifact"])
    assert artifact == Path("out/master/generated.png") and forge_doctor.file_sha256(artifact) == result["sha256"]
    source, = (env.brain / CONVERSATION).glob("*.jpg")
    with Image.open(artifact) as published, Image.open(source) as saved:
        assert published.format == "PNG" and saved.format == "JPEG" and published.size == saved.size == (64, 48)
        assert published.convert("RGB").tobytes() == saved.convert("RGB").tobytes()  # the decoded pixels, losslessly
    job = json.loads((out / "job.json").read_text(encoding="utf-8"))
    assert_valid_contract(job, "media", "job_v2", skill="generate2dmedia")
    assert (job["route"], job["provider"], job["requestedModel"], job["status"]) == (
        "antigravity-cli", "google", "agy-image_gen", "done")
    assert job["artifact"]["format"] == "PNG" and job["artifact"]["size"] == [64, 48]
    assert job["consent"]["quota"] is True and job["consent"]["account"] == "the user's own Antigravity sign-in"
    adoption = job["adoption"]
    assert adoption["source"] == f"AGY_HOME/brain/{CONVERSATION}/{source.name}"
    assert adoption["sourceSha256"] == forge_doctor.file_sha256(source) != result["sha256"]
    assert (adoption["locatedBy"], adoption["finalAnswerNamesFile"]) == ("answer", True)
    assert adoption["converted"] == {"from": "JPEG", "to": "PNG", "sourceBytes": source.stat().st_size,
                                     "sourceSize": [64, 48]}
    assert [r["sha256"] for r in job["references"]] == [forge_doctor.file_sha256(env.project / n)
                                                        for n in ("first.png", "peer.png")]
    run = job["cliRun"]
    assert (run["conversationId"], run["conversations"], run["home"], run["version"]) == (
        CONVERSATION, [SUBAGENT], "AGY_HOME", "1.5.21")
    assert run["sourceRel"] == f"brain/{CONVERSATION}/{source.name}" and run["agentModel"] == "gemini-4-neon-low"
    assert run["cwd"].startswith("out/.master.forge-cli-")
    line, = media_ledger.Ledger(env.project).entries().values()
    assert (line["status"], line["route"], line["provider"], line["quotaCall"], line["reservedUsd"]) == (
        "done", "antigravity-cli", "google", True, 0.0)
    proofs = json.loads((env.project / ".forge" / "route-proofs.json").read_text(encoding="utf-8"))
    assert_valid_contract(proofs, "media", "route_proofs_v1", skill="generate2dmedia")
    assert [(p["route"], p["tool"], p["version"], p["level"]) for p in proofs["proofs"]] == [
        ("antigravity-cli", "image_gen", "1.5.21", "VERIFIED")]
    # What agy got: its own folder beside the output, the two copies, one stdin line, the exact command.
    turn, = turns(env.log)
    assert turn["argv"] == COMMAND and turn["stdinLines"] == 1 and turn["credentialEnv"] == []
    work = Path(turn["cwd"])
    assert os.path.normcase(str(work.parent)) == os.path.normcase(str((env.project / "out").resolve()))
    assert work.name.startswith(".master.forge-cli-") and not work.exists()
    assert turn["files"] == ["reference-1.png", "reference-2.png"]
    content = turn["content"]
    first, second = (str(work / f"reference-{n}.png") for n in (1, 2))
    assert f"1. the FIRST attached image: {first}\n2. the SECOND attached image: {second}\n" in content
    assert content.index(first) < content.index(second)
    prompt = (env.project / "prompt.txt").read_text(encoding="utf-8")
    assert f"<art_direction>\n{prompt}\n</art_direction>\n" in content and "exactly once" in content
    assert content.endswith("reply with only its absolute file path.")
    texts = [json.dumps(result), err, (out / "job.json").read_text(encoding="utf-8"),
             (env.project / ".forge" / "ledger.jsonl").read_text(encoding="utf-8")]
    assert not any(secret in text for text in texts for secret in CANARIES.values())


def test_a_png_from_agy_is_kept_byte_for_byte(env, capsys, monkeypatch):
    monkeypatch.setenv("FAKE_CLI_MODE", "png")
    code, summary, err = run_cli_media(capsys, *agy_args(), "--execute")
    assert code == 0, err
    source, = (env.brain / CONVERSATION).glob("*.png")
    published = env.project / "out" / "gem" / "generated.png"
    assert published.read_bytes() == source.read_bytes()
    job = json.loads(published.with_name("job.json").read_text(encoding="utf-8"))
    assert "converted" not in job["adoption"] and job["adoption"]["sourceSha256"] == summary["sha256"]


# --------------------------------------------------------------------------- finding the image

@pytest.mark.parametrize("mode, located, folder", [
    ("subagent_folder", "run-conversation", SUBAGENT),  # the answer names a file that is not there (measured)
    ("no_path", "run-conversation", CONVERSATION),
    ("echo_reference", "run-conversation", SUBAGENT),  # a reference copy is never the output
    ("unreported", "brain", SUBAGENT),  # a subagent whose conversation the stream never named
])
def test_the_newest_image_of_the_run_when_the_answer_names_none(env, capsys, monkeypatch, mode, located, folder):
    old = env.brain / "0199aa11-2222-7333-8444-955556666777" / "earlier_1700000000000.jpg"
    old.parent.mkdir(parents=True)
    old.write_bytes(png((64, 48), kind="JPEG"))
    past = time.time() - 2 * 86400
    os.utime(old, (past, past))  # an image of an earlier session is never taken
    monkeypatch.setenv("FAKE_CLI_MODE", mode)
    code, summary, err = run_cli_media(capsys, *agy_args(), *(["--reference", "first.png"] if mode == "echo_reference"
                                                             else []), "--execute")
    assert code == 0, err
    job = json.loads(Path(summary["metadata"]).read_text(encoding="utf-8"))
    assert_valid_contract(job, "media", "job_v2", skill="generate2dmedia")
    source, = (env.brain / folder).glob("*.jpg")
    assert job["adoption"]["source"] == f"AGY_HOME/brain/{folder}/{source.name}"
    assert job["adoption"]["locatedBy"] == located and job["adoption"]["finalAnswerNamesFile"] is False
    assert job["adoption"]["sourceSha256"] == forge_doctor.file_sha256(source)


def test_the_runs_own_conversation_wins_over_a_newer_stranger(env, capsys, monkeypatch):
    """Another agy session saves a newer image during the run: the image in the run's own (subagent) conversation
    folder is taken, not the newest of all."""
    monkeypatch.setenv("FAKE_CLI_MODE", "subagent_folder")
    monkeypatch.setenv("FAKE_AGY_STRANGER", "1")
    code, summary, err = run_cli_media(capsys, *agy_args(), "--execute")
    assert code == 0, err
    job = json.loads(Path(summary["metadata"]).read_text(encoding="utf-8"))
    assert job["adoption"]["source"].startswith(f"AGY_HOME/brain/{SUBAGENT}/")
    assert len(list(env.brain.glob("*/*.jpg"))) == 2


def test_two_runs_at_once_never_take_each_others_image(env, capsys, monkeypatch):
    """The stream never named the subagent's conversation, and another agy painted at the same time. As long as nobody
    knows whose the second image is, nothing is taken; when another run has noted it as its own, the right one is."""
    other = "0199bb22-3333-7444-8555-966667777888"
    monkeypatch.setenv("FAKE_CLI_MODE", "unreported")
    monkeypatch.setenv("FAKE_AGY_STRANGER", other)
    code, _, err = run_cli_media(capsys, *agy_args(), "--execute")
    assert code == 1 and "ARTIFACT_COUNT" in err and not (env.project / "out" / "gem").exists()
    for old in env.brain.glob("*/*.jpg"):
        old.unlink()
    cli_media.note_agy_conversation(env.tmp / "another-run", other)
    code, summary, err = run_cli_media(capsys, *agy_args(), "--execute")
    assert code == 0, err
    job = json.loads(Path(summary["metadata"]).read_text(encoding="utf-8"))
    assert job["adoption"]["source"].startswith(f"AGY_HOME/brain/{SUBAGENT}/") and job["adoption"]["locatedBy"] == "brain"
    assert cli_media.strange_agy_conversations(env.tmp / "another-run") == {CONVERSATION}  # and this run has noted its own


def test_an_answer_that_names_another_runs_image_is_not_believed(env, capsys, monkeypatch):
    cli_media.note_agy_conversation(env.tmp / "another-run", CONVERSATION)  # as if the agent had looked into a strange folder
    state = cli_media.RunState(cli_id=SUBAGENT, exposed=True)
    strange = env.brain / CONVERSATION / "gem.jpg"
    strange.parent.mkdir(parents=True)
    strange.write_bytes(png((64, 48), kind="JPEG"))
    state.final_text = str(strange)
    with pytest.raises(cli_media.CliMediaError, match="ARTIFACT_MISSING|no image of this run"):
        cli_media.locate_agy(state, env.tmp / "run", [], set(), time.time() - 5)


def test_an_image_in_the_run_folder_named_by_the_answer(env, capsys, monkeypatch):
    monkeypatch.setenv("FAKE_CLI_MODE", "workspace")
    code, summary, err = run_cli_media(capsys, *agy_args(), "--execute")
    assert code == 0, err
    job = json.loads(Path(summary["metadata"]).read_text(encoding="utf-8"))
    assert_valid_contract(job, "media", "job_v2", skill="generate2dmedia")
    assert (job["adoption"]["source"], job["adoption"]["locatedBy"]) == ("AGY_RUN/red_gem.jpg", "answer")
    assert "sourceRel" not in job["cliRun"] and leftovers(env.project / "out") == ["gem"]


def test_a_file_outside_the_brain_and_the_run_folder_is_never_read(env, capsys, monkeypatch):
    outside = env.tmp / "elsewhere" / "private.png"
    outside.parent.mkdir()
    outside.write_bytes(png((64, 48), (1, 2, 3)))
    monkeypatch.setenv("FAKE_CLI_MODE", "outside")
    monkeypatch.setenv("FAKE_AGY_OUTSIDE", str(outside))
    code, summary, err = run_cli_media(capsys, *agy_args(), "--execute")
    assert code == 0, err
    job = json.loads(Path(summary["metadata"]).read_text(encoding="utf-8"))
    assert job["adoption"]["source"].startswith(f"AGY_HOME/brain/{SUBAGENT}/")
    assert job["adoption"]["sourceSha256"] != forge_doctor.file_sha256(outside)


def test_subagent_attempts_are_not_a_second_image(env, capsys, monkeypatch):
    """The image-generator's own generate_image calls (its conversation, up to three attempts) never count as a
    second image call of the run."""
    monkeypatch.setenv("FAKE_CLI_MODE", "subagent_steps")
    code, _, err = run_cli_media(capsys, *agy_args(), "--execute")
    assert code == 0, err


def test_the_agent_may_wait_for_its_subagent(env, capsys, monkeypatch):
    """The live run of 2026-12-02 (agy 1.5.21): after the image-generator had saved its picture, the agent called
    schedule while it waited, and the first allowlist stopped the run there. Its own orchestration tools (schedule,
    its inbox, wait) are part of a normal turn."""
    monkeypatch.setenv("FAKE_CLI_MODE", "orchestrates")
    code, summary, err = run_cli_media(capsys, *agy_args(), "--execute")
    assert code == 0, err
    job = json.loads(Path(summary["metadata"]).read_text(encoding="utf-8"))
    assert job["adoption"]["locatedBy"] == "answer" and job["status"] == "done"


# --------------------------------------------------------------------------- failures

@pytest.mark.parametrize("mode, error, ledger, words", [
    ("auth", "AUTH_REQUIRED", "failed", "open agy once in your own terminal to sign in"),
    ("crash", "PROVIDER_ERROR", "unknown", "exited with an error (panic: runtime error"),
    ("quota", "RATE_LIMIT", "failed", "reports a quota or rate limit"),
    ("error_status", "GENERATION_FAILED", "failed",
     "the Antigravity CLI reported an error: the model returned an internal error (finished error)"),
    ("no_image", "ARTIFACT_MISSING", "failed", "the agent answered: The image generator did not return an image."),
    ("busy", "RATE_LIMIT", "failed", "No capacity available for the image model"),
    ("refuse", "GENERATION_FAILED", "failed", "the agent did not call its image generator"),
    ("unavailable", "TOOL_UNAVAILABLE", "failed", "does not offer its image generator"),
    ("denied", "GENERATION_FAILED", "failed", "headless mode denied command (Bash)"),
    ("unexpected_tool", "UNEXPECTED_TOOL", "failed", "(run_command)"),
    ("other_subagent", "UNEXPECTED_TOOL", "failed", "a subagent that is not allowed (browser)"),
    ("two_images", "TOOL_LIMIT", "failed", "a second image generation"),
])
def test_failures_are_typed_and_publish_nothing(env, capsys, monkeypatch, mode, error, ledger, words):
    monkeypatch.setenv("FAKE_CLI_MODE", mode)
    started = time.monotonic()
    code, _, err = run_cli_media(capsys, *agy_args(), "--execute", "--timeout", "45")
    assert code == 1 and f"{error}: " in err and words in err, err
    assert time.monotonic() - started < 30  # a kill is at once, never after the fake's 60 s sleep
    assert not (env.project / "out").exists()  # no output, no work folder, not even the parent made for it
    assert ledger_states(env.project) == [ledger]
    record, = run_records(env.project)
    assert record["error"]["code"] == error and record["cliRun"]["home"] == "AGY_HOME"
    assert_valid_contract(record, "media", "job_v2", skill="generate2dmedia")


def test_route_media_passes_an_unserved_request_to_grok(env, capsys, monkeypatch):
    """A sign-in or quota refusal of Antigravity passes the image on to Grok (local CLI), as for the other CLIs."""
    env.installed["grok"] = True
    (env.project / "prompt.txt").write_text("A red gem on flat #FF00FF. [[fake:quota]]", encoding="utf-8")
    code, result, err = run_route(capsys, "image", "--prompt-file", "prompt.txt", "--out-dir", "out/gem")
    assert code == 0, err
    assert result["route"] == "local:grok-cli"
    assert [(a["route"], a["code"]) for a in result["attempts"]] == [("local:antigravity-cli", "RATE_LIMIT")]


def test_a_timeout_keeps_the_conversations_and_resume_adopts_the_image(env, capsys, monkeypatch):
    monkeypatch.setenv("FAKE_CLI_MODE", "hang_after_image")
    started = time.monotonic()
    code, _, err = run_cli_media(capsys, *agy_args(), "--execute", "--timeout", "3")
    assert code == 1 and "TIMEOUT" in err and time.monotonic() - started < 25
    assert not (env.project / "out").exists() and ledger_states(env.project) == ["unknown"]
    record, = run_records(env.project)
    run = record["cliRun"]
    assert (run["conversationId"], run["conversations"], record["status"]) == (CONVERSATION, [SUBAGENT], "submit_unknown")
    code, inspection, err = run_cli_media(capsys, "resume", "--run", run["runId"])
    assert code == 0 and inspection["adoptable"] is True, err
    assert inspection["source"].startswith(f"AGY_HOME/brain/{SUBAGENT}/")
    code, adopted, err = run_cli_media(capsys, "resume", "--run", run["runId"], "--adopt")
    assert code == 0 and adopted["adopted"] is True, err
    job = json.loads(Path(adopted["metadata"]).read_text(encoding="utf-8"))
    assert_valid_contract(job, "media", "job_v2", skill="generate2dmedia")
    source, = (env.brain / SUBAGENT).glob("*.jpg")
    assert job["artifact"]["path"] == "generated.png" and job["adoption"]["converted"]["from"] == "JPEG"
    assert job["adoption"]["sourceSha256"] == forge_doctor.file_sha256(source)
    with Image.open(env.project / "out" / "gem" / "generated.png") as image:
        assert image.format == "PNG" and image.size == (64, 48)
    assert ledger_states(env.project) == ["done"] and len(turns(env.log)) == 1  # agy never ran again


# --------------------------------------------------------------------------- the agent model and the plan

def test_the_agent_model_comes_from_the_environment_or_the_user_config(env, capsys, monkeypatch):
    configure(models={"antigravity-cli": "gemini-4-carbon-low"})
    code, summary, err = run_cli_media(capsys, *agy_args("out/a"), "--execute")
    assert code == 0 and summary["agentModel"] == "gemini-4-carbon-low", err
    monkeypatch.setenv("FORGE_AGY_MODEL", "claude-sonnet-5-5-low")  # the environment wins
    code, summary, err = run_cli_media(capsys, *agy_args("out/b"), "--execute", "--allow-duplicate")
    assert code == 0, err
    first, second = turns(env.log)
    assert first["argv"] == [*COMMAND, "--model", "gemini-4-carbon-low"]
    assert second["argv"] == [*COMMAND, "--model", "claude-sonnet-5-5-low"]
    job = json.loads(Path(summary["metadata"]).read_text(encoding="utf-8"))
    assert job["options"] == {"tool": "image_gen", "agentModel": "claude-sonnet-5-5-low"}
    # A value that is not a model id (it would be read as another option) runs nothing.
    monkeypatch.setenv("FORGE_AGY_MODEL", "--dangerously-skip-permissions")
    code, _, err = run_cli_media(capsys, *agy_args("out/c"), "--execute")
    assert code == 1 and "INVALID_REQUEST" in err and "FORGE_AGY_MODEL must be a model id" in err
    assert len(turns(env.log)) == 2 and not (env.project / "out" / "c").exists()
    code, result, _ = run_route(capsys, "resolve", "--kind", "image")
    assert code == 3 and any(s.startswith("local:antigravity-cli: FORGE_AGY_MODEL must be") for s in result["skipped"])


def test_the_dry_run_spawns_and_writes_nothing(env, capsys, monkeypatch):
    monkeypatch.setattr(subprocess, "Popen", lambda *a, **k: pytest.fail("a dry run must not start a process"))
    monkeypatch.setenv("FORGE_AGY_MODEL", "gemini-4-neon-low")
    before = sorted(p.name for p in env.project.iterdir())
    code, plan, err = run_cli_media(capsys, *agy_args(), "--reference", "first.png")
    assert code == 0, err
    assert (plan["execution"], plan["route"], plan["label"]) == ("dry-run", "antigravity-cli", "Antigravity (local CLI)")
    assert plan["command"] == ["agy", *COMMAND, "--model", "gemini-4-neon-low"]
    assert plan["consent"]["quota"] is True and plan["estimate"]["usd"] == 0.0
    assert plan["cli"]["recipe"] == "agy-stream-image/1" and any("no proof" in w for w in plan["warnings"])
    code, plan, err = run_route(capsys, "image", "--prompt-file", "prompt.txt", "--route", "antigravity-cli",
                                "--out-dir", "out/x", "--dry-run")
    assert code == 0 and plan["status"] == "dry-run" and plan["route"] == "local:antigravity-cli", err
    assert sorted(p.name for p in env.project.iterdir()) == before and not env.log.exists()

"""cli_media.py: opt-in Codex/Grok CLI routes, provenance, resume --adopt and adopt --codex-thread
(plan B22-T2, B22-T3; F-13 issue #4 / PR #5).

Offline: every CLI here is a fake from tests/fixtures/fake_cli, run with this interpreter, and
CODEX_HOME / GROK_HOME point at temporary folders. Nothing contacts a provider, no real CLI is
started and no credential file is read.

The skill's scripts import each other by their plain names (forge_doctor, media_ledger), so the
tests import them the same way to patch the instances the scripts use.
"""
from __future__ import annotations

import base64
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
import time
from types import SimpleNamespace

import pytest

from forge_testutils import FIXTURES_DIR, SKILLS_DIR, assert_cli_help, assert_valid_contract, run_cli, script_path

SCRIPTS = SKILLS_DIR / "generate2dmedia" / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))
import cli_media  # noqa: E402
import forge_doctor  # noqa: E402
import media_ledger  # noqa: E402

FAKES = FIXTURES_DIR / "fake_cli"
THREAD = "0199aa11-2222-7333-8444-955556666777"
SESSION = "01a0bb22-3333-7444-8555-a66667777888"
CANARIES = {"OPENAI_API_KEY": "sk-cli-canary-0123456789abcdef", "XAI_API_KEY": "xai-cli-canary-0123456789abcdef",
            "CODEX_API_KEY": "codex-cli-canary-0123456789ab", "GITHUB_TOKEN": "ghp_cli_canary_0123456789abcdef"}
def assert_media(document: dict, name: str) -> None:
    assert_valid_contract(document, "media", name, skill="generate2dmedia")


@pytest.fixture
def env(tmp_path, monkeypatch):
    """Hermetic CLI homes, the fake CLIs in place of the native ones, a project folder as cwd."""
    for name in (*CANARIES, "FORGE_MAX_PAID_REQUESTS", "FAKE_CLI_MODE", "FAKE_THREAD_ID", "FAKE_SESSION_ID",
                 "FAKE_CODEX_LOGIN", "FAKE_CODEX_VERSION", "FAKE_GROK_VERSION", "FAKE_GROK_DURATIONS",
                 "FAKE_TOOL_ERROR", "FAKE_AGY_VERSION", "FAKE_AGY_CONVERSATION", "FAKE_AGY_SUBAGENT",
                 "FAKE_AGY_STRANGER", "FAKE_AGY_OUTSIDE", "FORGE_AGY_MODEL", *media_ledger.SESSION_ENV.values()):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("CODEX_HOME", str(tmp_path / "codex-home"))
    monkeypatch.setenv("GROK_HOME", str(tmp_path / "grok-home"))
    monkeypatch.setenv("FORGE_AGY_HOME", str(tmp_path / "agy-home"))
    monkeypatch.setenv("FORGE_GROK_ISOLATED_HOME", str(tmp_path / "isolated-home"))  # the empty home of grok children
    monkeypatch.setenv("APPDATA", str(tmp_path / "appdata"))  # no real user config file is ever read
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "xdg"))
    log = tmp_path / "fake.log"
    monkeypatch.setenv("FAKE_CLI_LOG", str(log))
    project = tmp_path / "project"
    project.mkdir()
    monkeypatch.chdir(project)

    def fake(cli):
        path = FAKES / f"fake_{cli}.py"
        return cli_media.RouteCli([sys.executable, str(path)], forge_doctor.CliInfo(cli, path=path, source="test"))

    monkeypatch.setattr(cli_media, "resolve_route_cli", fake)
    (project / "prompt.txt").write_text("A small red apple icon on flat magenta.", encoding="utf-8")
    (project / "ref.png").write_bytes(forge_doctor._tiny_png(64))
    return SimpleNamespace(tmp=tmp_path, project=project, log=log, fake=fake)


def run(capsys, *argv):
    """cli_media.main in-process: (exit code, the one-line JSON on stdout or None, stderr)."""
    code = cli_media.main(list(argv))
    out, err = capsys.readouterr()
    lines = [line for line in out.splitlines() if line.strip()]
    assert len(lines) <= 1, out
    assert out.isascii() and err.isascii()
    return code, json.loads(lines[0]) if lines else None, err


def entries(log: Path) -> list[dict]:
    return [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()] if log.exists() else []


def generations(log: Path) -> list[dict]:
    """Logged CLI invocations that would spend quota (anything but --version / login status)."""
    return [e for e in entries(log) if "argv" in e and e["argv"][:1] not in (["--version"], ["login"])]


def image_args(output="out/hero", route="codex-cli", *extra):
    return ["image", "--route", route, "--prompt-file", "prompt.txt", "--output-dir", output, *extra]


def ledger_states(project: Path) -> list[str]:
    return [state["status"] for state in media_ledger.Ledger(project).entries().values()]


def run_records(project: Path) -> list[dict]:
    return [json.loads(p.read_text(encoding="utf-8")) for p in sorted((project / ".forge" / "cli-runs").glob("*.json"))]


# --------------------------------------------------------------------------- the three standard CLI tests

def test_help_works_under_cp1252():
    assert_cli_help("generate2dmedia", "cli_media")
    for verb in ("image", "edit", "video", "resume", "adopt", "batch"):
        result = run_cli([script_path("generate2dmedia", "cli_media"), verb, "--help"], "cp1252", timeout=120)
        assert result.returncode == 0 and result.stdout.isascii() and "--" in result.stdout, (verb, result.stderr)


def test_refuses_an_existing_output_dir(env, capsys):
    (env.project / "out" / "hero").mkdir(parents=True)
    code, _, err = run(capsys, *image_args(), "--execute")
    assert code == 1 and "OUTPUT_EXISTS" in err
    assert not generations(env.log) and not (env.project / ".forge" / "ledger.jsonl").exists()


@pytest.mark.parametrize("mode, error", [("bad_magic", "ARTIFACT_INVALID"), ("stale", "ARTIFACT_STALE"),
                                         ("wrong_path", "ARTIFACT_PATH_REJECTED"), ("unavailable", "TOOL_UNAVAILABLE"),
                                         ("two_images", "ARTIFACT_COUNT")])
def test_qc_failure_publishes_nothing(env, capsys, monkeypatch, mode, error):
    monkeypatch.setenv("FAKE_CLI_MODE", mode)
    code, _, err = run(capsys, *image_args(), "--execute")
    assert code == 1 and error in err
    out = env.project / "out"
    assert not (out / "hero").exists()
    assert not list(out.glob(".hero.stage-*")) if out.exists() else True  # no stage left behind either
    assert ledger_states(env.project) == ["failed"]
    record, = run_records(env.project)
    assert record["status"] == "failed" and record["error"]["code"] == error
    assert_media(record, "job_v2")


# --------------------------------------------------------------------------- dry run and success paths

def test_dry_run_spawns_nothing(env, capsys, monkeypatch):
    def refuse(*args, **kwargs):
        raise AssertionError("a dry run must not start any process")

    monkeypatch.setattr(subprocess, "Popen", refuse)
    before = sorted(p.name for p in env.project.iterdir())
    plans = [run(capsys, *image_args())[1],
             run(capsys, "edit", "--route", "grok-cli", "--reference", "ref.png", "--prompt-file", "prompt.txt",
                 "--output-dir", "out/edit")[1],
             run(capsys, "video", "--route", "grok-acp", "--reference", "ref.png", "--prompt-file", "prompt.txt",
                 "--output-dir", "out/clip")[1]]
    jobs = env.project / "jobs.json"
    jobs.write_text(json.dumps({"jobs": [{"id": "a", "command": "image", "route": "codex-cli",
                                          "prompt_file": "prompt.txt", "output_dir": "out/a"}]}), encoding="utf-8")
    code, batch, _ = run(capsys, "batch", "jobs.json")
    assert code == 0 and batch["execution"] == "dry-run" and batch["consent"][0]["consent"] == "quota"
    jobs.unlink()
    for plan in plans:
        assert plan["execution"] == "dry-run" and plan["consent"]["quota"] is True and plan["consent"]["calls"] == 1
        assert plan["estimate"]["usd"] == 0.0 and plan["cli"]["recipe"]
        assert any("no proof" in w for w in plan["warnings"])
    codex, grok, acp = (plan["command"] for plan in plans)
    assert (plans[2]["durationRequested"], plans[2]["durationUsed"], plans[2]["lastFrameUsed"]) == (6, 6, False)
    assert "notes" not in plans[2] and "durationUsed" not in plans[0]
    assert {"--ignore-user-config", "--ephemeral", "read-only", "--disable", "shell_tool"} <= set(codex)
    assert {"--no-subagents", "--disable-web-search", "--deny", "Bash", "streaming-json", "image_edit"} <= set(grok)
    assert acp[1:3] == ["agent", "--no-leader"] and acp[-1] == "stdio"
    assert sorted(p.name for p in env.project.iterdir()) == before  # nothing written
    assert not env.log.exists()


def test_codex_success_has_provenance_ledger_and_proof(env, capsys, monkeypatch):
    for name, value in CANARIES.items():
        monkeypatch.setenv(name, value)
    code, summary, err = run(capsys, *image_args(), "--purpose", "hero idle v1", "--execute")
    assert code == 0, err
    out = env.project / "out" / "hero"
    assert sorted(p.name for p in out.iterdir()) == ["generated.png", "job.json", "prompt.txt"]
    job = json.loads((out / "job.json").read_text(encoding="utf-8"))
    assert_media(job, "job_v2")
    assert job["route"] == "codex-cli" and job["status"] == "done" and job["artSource"] == "host_image"
    assert job["artifact"]["path"] == "generated.png" and job["artifact"]["sha256"] == summary["sha256"]
    assert forge_doctor.file_sha256(out / "generated.png") == summary["sha256"] == job["adoption"]["sourceSha256"]
    assert job["adoption"]["source"].startswith(f"CODEX_HOME/generated_images/{job['cliRun']['threadId']}/")
    assert job["adoption"]["finalAnswerNamesFile"] is True and job["receipt"]["purpose"] == "hero idle v1"
    assert job["ledger"]["projectDir"] == "../.." and job["cliRun"]["version"] == "0.155.1"
    lines = media_ledger.Ledger(env.project).lines()
    assert [line["status"] for line in lines] == ["reserved", "done"]
    assert all(line["route"] == "codex-cli" and line["quotaCall"] is True and line["reservedUsd"] == 0.0 for line in lines)
    for line in lines:
        assert_media(line, "ledger_line_v1")
    record, = run_records(env.project)
    assert_media(record, "job_v2")
    assert record["status"] == "done" and record["cliRun"]["threadId"] == job["cliRun"]["threadId"]
    assert (env.project / ".forge" / "cli-runs" / f"{record['cliRun']['runId']}.prompt.txt").is_file()
    proofs = json.loads((env.project / ".forge" / "route-proofs.json").read_text(encoding="utf-8"))
    assert_media(proofs, "route_proofs_v1")
    proof, = proofs["proofs"]
    assert (proof["route"], proof["level"], proof["version"]) == ("codex-cli", "VERIFIED", "0.155.1")
    assert proof["artifactSha256"] == summary["sha256"] and proof["jobDir"] == "out/hero"
    exec_entry, = generations(env.log)
    assert exec_entry["credentialEnv"] == []  # API keys and other credentials never reach the CLI
    assert {"--sandbox", "read-only", "--ephemeral", "--json"} <= set(exec_entry["argv"])
    texts = [json.dumps(summary), err, (out / "job.json").read_text(encoding="utf-8"),
             (env.project / ".forge" / "ledger.jsonl").read_text(encoding="utf-8"), json.dumps(record),
             (env.project / ".forge" / "route-proofs.json").read_text(encoding="utf-8")]
    for secret in CANARIES.values():
        assert not any(secret in text for text in texts)


def test_grok_image_edit_and_acp_video_succeed(env, capsys):
    reference = forge_doctor.file_sha256(env.project / "ref.png")
    results = {
        "image": run(capsys, *image_args("out/gen", "grok-cli"), "--execute"),
        "edit": run(capsys, "edit", "--route", "grok-cli", "--reference", "ref.png", "--prompt-file", "prompt.txt",
                    "--output-dir", "out/edit", "--execute"),
        "video": run(capsys, "video", "--route", "grok-acp", "--reference", "ref.png", "--prompt-file", "prompt.txt",
                     "--duration", "4", "--resolution", "480p", "--output-dir", "out/clip", "--execute"),
    }
    for verb, (code, summary, err) in results.items():
        assert code == 0, (verb, err)
        job = json.loads(Path(summary["metadata"]).read_text(encoding="utf-8"))
        assert_media(job, "job_v2")
        assert job["adoption"]["source"].startswith("GROK_HOME/sessions/*/" + job["cliRun"]["sessionId"])
        assert "%3A" not in json.dumps(job) and "Users" not in job["adoption"]["source"]  # no absolute paths
    video = json.loads((env.project / "out" / "clip" / "job.json").read_text(encoding="utf-8"))
    # Grok renders 6 or 10 s (live run 2026-10-06): the 4 s asked for is sent as 6 s, and every record says so.
    assert video["artifact"]["path"] == "generated.mp4" and video["options"] == {
        "tool": "image_to_video", "duration": 6, "resolution": "480p"}
    facts = {"durationRequested": 4, "durationUsed": 6, "lastFrameUsed": False,
             "notes": [cli_media.duration_note(4, 6)]}
    assert {key: video[key] for key in facts} == facts == {key: results["video"][1][key] for key in facts}
    assert video["references"][0]["sha256"] == reference
    log = entries(env.log)
    assert {"outcome": "selected", "optionId": "allow-once"} in [e.get("permission") for e in log]
    assert next(e for e in log if e.get("args"))["args"]["duration"] == 6
    # Every grok child (headless image, edit, ACP video) ran in the isolated home: no ~/.claude plugins to load.
    runs = [e for e in log if e.get("cli") == "grok" and "homes" in e and e.get("argv", ["--version"])[:1] != ["--version"]]
    assert len(runs) >= 3
    for entry in runs:
        homes = entry["homes"]
        assert homes["HOME"] == homes["USERPROFILE"] == str(env.tmp / "isolated-home")
        assert homes["GROK_HOME"] == str(env.tmp / "grok-home")
    assert (env.tmp / "isolated-home").is_dir() and not any((env.tmp / "isolated-home").iterdir())
    starts = [e for e in log if e.get("cli") == "grok" and "argv" in e]
    assert all(e["isolation"] == {"GROK_DISABLE_AUTOUPDATER": "true", "GROK_MEMORY": "false", "GROK_SUBAGENTS": "0"}
               for e in starts)
    assert all(e["credentialEnv"] == [] for e in starts)
    proofs = json.loads((env.project / ".forge" / "route-proofs.json").read_text(encoding="utf-8"))
    assert_media(proofs, "route_proofs_v1")
    assert {(p["route"], p["tool"], p["level"]) for p in proofs["proofs"]} == {
        ("grok-cli", "image_gen", "VERIFIED"), ("grok-cli", "image_edit", "VERIFIED"),
        ("grok-acp", "image_to_video", "VERIFIED")}


def test_grok_children_get_an_isolated_home_and_keep_grok_and_git(tmp_path, monkeypatch):
    real = tmp_path / "real-user"
    real.mkdir()
    (real / ".gitconfig").write_text("[user]\n\tname = t\n", encoding="utf-8")
    for name in ("HOME", "USERPROFILE"):
        monkeypatch.setenv(name, str(real))
    for name in ("GROK_HOME", "GIT_CONFIG_GLOBAL", "FORGE_GROK_ISOLATED_HOME", "XDG_STATE_HOME"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "localappdata"))
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "localappdata"))
    expected = tmp_path / "localappdata" / "agent-sprite-forge" / "grok-home"  # LOCALAPPDATA or XDG_STATE_HOME
    assert forge_doctor.grok_isolated_home() == expected
    probe = forge_doctor.isolated_env("grok", create_home=False)
    assert probe["HOME"] == probe["USERPROFILE"] == str(expected) and not expected.exists()  # --version writes nothing
    env = forge_doctor.isolated_env("grok")
    assert env["HOME"] == env["USERPROFILE"] == str(expected) and expected.is_dir()
    assert env["GROK_HOME"] == str(real / ".grok")  # the real Grok folder: sign-in, sessions, skills
    assert env["GIT_CONFIG_GLOBAL"] == str(real / ".gitconfig")
    assert env["GROK_DISABLE_AUTOUPDATER"] == "true" and env["GROK_CLAUDE_MCPS_ENABLED"] == "false"
    monkeypatch.setenv("GROK_HOME", str(tmp_path / "custom-grok"))
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(tmp_path / "custom.gitconfig"))
    monkeypatch.setenv("FORGE_GROK_ISOLATED_HOME", str(tmp_path / "chosen-home"))
    env = forge_doctor.isolated_env("grok")
    assert env["GROK_HOME"] == str(tmp_path / "custom-grok") and env["GIT_CONFIG_GLOBAL"] == str(tmp_path / "custom.gitconfig")
    assert env["HOME"] == env["USERPROFILE"] == str(tmp_path / "chosen-home")
    (real / ".gitconfig").unlink()
    monkeypatch.delenv("GIT_CONFIG_GLOBAL")
    assert "GIT_CONFIG_GLOBAL" not in forge_doctor.isolated_env("grok")
    codex = forge_doctor.isolated_env("codex")  # only grok children move home
    assert codex["HOME"] == codex["USERPROFILE"] == str(real) and "GROK_DISABLE_AUTOUPDATER" not in codex


# --------------------------------------------------------------------------- kill switches and typed errors

@pytest.mark.parametrize("argv, mode, error", [
    (image_args(), "unexpected_tool", "UNEXPECTED_TOOL"),
    (image_args(), "second_image_item", "TOOL_LIMIT"),
    (image_args(), "unexpected_call", "UNEXPECTED_TOOL"),
    (image_args(), "second_image_call", "TOOL_LIMIT"),
    (image_args(route="grok-cli"), "unexpected_tool", "UNEXPECTED_TOOL"),
    (image_args(route="grok-cli"), "two_calls", "TOOL_LIMIT"),
    (["video", "--route", "grok-acp", "--reference", "ref.png", "--prompt-file", "prompt.txt", "--output-dir",
      "out/hero"], "unexpected_tool", "UNEXPECTED_TOOL"),
    (["video", "--route", "grok-acp", "--reference", "ref.png", "--prompt-file", "prompt.txt", "--output-dir",
      "out/hero"], "mismatch", "PERMISSION_MISMATCH"),
])
def test_unexpected_tool_calls_kill_the_run(env, capsys, argv, mode, error):
    (env.project / "prompt.txt").write_text(f"A slime idles. [[fake:{mode}]]", encoding="utf-8")
    started = time.monotonic()
    code, _, err = run(capsys, *argv, "--execute", "--timeout", "45")
    assert code == 1 and error in err
    assert time.monotonic() - started < 30  # killed at once, not after the fake's 60 s sleep or the timeout
    assert not (env.project / "out" / "hero").exists()
    record, = run_records(env.project)
    assert record["error"]["code"] == error and record["status"] == "failed"
    assert ledger_states(env.project) == ["failed"]
    granted = [e["permission"] for e in entries(env.log) if e.get("permission", {}).get("outcome") == "selected"]
    assert not granted  # a mismatched or unexpected call is never allowed


def test_codex_reports_its_calls_by_tool_name(env, capsys):
    """codex-cli 0.179 sends every call as a tool_call item: the exec wrapper and the image tool pass."""
    (env.project / "prompt.txt").write_text("A slime idles. [[fake:tool_calls]]", encoding="utf-8")
    code, summary, err = run(capsys, *image_args(), "--execute")
    assert code == 0 and summary["status"] in ("done", "ok"), err
    record, = run_records(env.project)
    assert record["status"] == "done" and "error" not in record


def test_timeout_kills_and_keeps_the_run_id(env, capsys, monkeypatch):
    monkeypatch.setenv("FAKE_CLI_MODE", "timeout")
    monkeypatch.setenv("FAKE_THREAD_ID", THREAD)
    started = time.monotonic()
    code, _, err = run(capsys, *image_args(), "--execute", "--timeout", "2")
    assert code == 1 and "TIMEOUT" in err and time.monotonic() - started < 20
    record, = run_records(env.project)
    assert record["status"] == "submit_unknown" and record["cliRun"]["threadId"] == THREAD
    assert ledger_states(env.project) == ["unknown"]  # quota may have been spent: held until settled
    assert_media(record, "job_v2")


@pytest.mark.parametrize("mode, error", [("auth", "AUTH_REQUIRED"), ("rate", "RATE_LIMIT"), ("flood", "OUTPUT_LIMIT")])
def test_cli_failures_are_typed(env, capsys, monkeypatch, mode, error):
    monkeypatch.setenv("FAKE_CLI_MODE", mode)
    code, _, err = run(capsys, *image_args(), "--execute", "--timeout", "45")
    assert code == 1 and error in err
    assert not (env.project / "out" / "hero").exists()


def test_acp_auth_error_and_refused_client_requests(env, capsys, monkeypatch):
    video = ["video", "--route", "grok-acp", "--reference", "ref.png", "--prompt-file", "prompt.txt"]
    monkeypatch.setenv("FAKE_CLI_MODE", "auth")
    code, _, err = run(capsys, *video, "--output-dir", "out/a", "--execute")
    assert code == 1 and "AUTH_REQUIRED" in err
    monkeypatch.setenv("FAKE_CLI_MODE", "fs_request")
    code, summary, err = run(capsys, *video, "--output-dir", "out/b", "--execute")
    assert code == 0, err
    assert -32601 in [e.get("fsAnswer") for e in entries(env.log)]  # the client offers no file system


# --------------------------------------------------------------------------- batch, caps and duplicates

def test_auth_error_stops_the_batch(env, capsys):
    prompts = {"a": "A red apple.", "b": "A blue pear. [[fake:auth]]", "c": "A green plum."}
    for name, text in prompts.items():
        (env.project / f"{name}.txt").write_text(text, encoding="utf-8")
    jobs = [{"id": name, "command": "image", "route": "codex-cli", "prompt_file": f"{name}.txt",
             "output_dir": f"out/{name}"} for name in prompts]
    (env.project / "jobs.json").write_text(json.dumps({"jobs": jobs}), encoding="utf-8")
    code, _, err = run(capsys, "batch", "jobs.json", "--execute")
    assert code == 1 and "NOT_VERIFIED" in err and not generations(env.log)  # unverified routes need opting in
    code, summary, err = run(capsys, "batch", "jobs.json", "--execute", "--allow-unverified")
    assert code == 1 and "stopped at b: AUTH_REQUIRED" in err
    assert [(r["id"], r["status"], r["outcomeCode"]) for r in summary["results"]] == [
        ("a", "generated", "ok"), ("b", "failed", "AUTH_REQUIRED")]
    assert summary["remaining"] == ["c"] and summary["stopped"] and not summary["complete"]
    assert len(generations(env.log)) == 2  # c was never dispatched and nothing was retried
    progress = json.loads((env.project / "jobs.progress.json").read_text(encoding="utf-8"))
    assert_media(progress, "batch_progress_v1")
    assert (env.project / "out" / "a" / "generated.png").is_file() and not (env.project / "out" / "c").exists()


def test_duplicate_guard_and_call_cap(env, capsys):
    assert run(capsys, *image_args("out/one"), "--execute")[0] == 0
    code, _, err = run(capsys, *image_args("out/two"), "--execute")
    assert code == 1 and "DUPLICATE" in err and not (env.project / "out" / "two").exists()
    assert run(capsys, *image_args("out/two"), "--execute", "--allow-duplicate")[0] == 0
    code, _, err = run(capsys, *image_args("out/three"), "--execute", "--allow-duplicate", "--max-calls", "2")
    assert code == 1 and "CAP" in err
    assert len(generations(env.log)) == 2 and ledger_states(env.project) == ["done", "done"]


# --------------------------------------------------------------------------- provenance: resume and adopt

def test_resume_adopts_without_rerunning(env, capsys, monkeypatch):
    monkeypatch.setenv("FAKE_CLI_MODE", "hang_after_image")
    code, _, err = run(capsys, *image_args(), "--execute", "--timeout", "3")
    assert code == 1 and "TIMEOUT" in err and not (env.project / "out" / "hero").exists()
    record, = run_records(env.project)
    run_id = record["cliRun"]["runId"]
    assert ledger_states(env.project) == ["unknown"]
    code, inspection, _ = run(capsys, "resume", "--run", run_id)
    assert code == 0 and inspection["adoptable"] is True and not (env.project / "out" / "hero").exists()
    code, adopted, err = run(capsys, "resume", "--run", run_id, "--adopt")
    assert code == 0 and adopted["adopted"] is True, err
    out = env.project / "out" / "hero"
    job = json.loads((out / "job.json").read_text(encoding="utf-8"))
    assert_media(job, "job_v2")
    assert job["adoption"]["method"].endswith("(resume --adopt)") and job["receipt"]["outcomeCode"] == "adopted"
    assert (out / "prompt.txt").read_text(encoding="utf-8").startswith("A small red apple")
    assert forge_doctor.file_sha256(out / "generated.png") == adopted["sha256"]
    assert ledger_states(env.project) == ["done"] and len(generations(env.log)) == 1  # the CLI never ran again
    final, = run_records(env.project)
    assert final["status"] == "done"
    assert_media(final, "job_v2")
    assert run(capsys, "resume", "--run", run_id, "--adopt")[1]["adopted"] is False  # idempotent


def test_grok_resume_finds_the_output_without_the_end_event(env, capsys, monkeypatch):
    """Killed before Grok's end event: the record holds only the masked output path, which names the session."""
    monkeypatch.setenv("FAKE_CLI_MODE", "hang_after_tool")
    monkeypatch.setenv("FAKE_SESSION_ID", SESSION)
    code, _, err = run(capsys, *image_args(route="grok-cli"), "--execute", "--timeout", "3")
    assert code == 1 and "TIMEOUT" in err
    record, = run_records(env.project)
    assert "sessionId" not in record["cliRun"] and record["cliRun"]["sourceRel"] == f"*/{SESSION}/images/1.png"
    code, adopted, err = run(capsys, "resume", "--run", record["cliRun"]["runId"], "--adopt", "--output-dir", "out/kept")
    assert code == 0, err
    job = json.loads(Path(adopted["metadata"]).read_text(encoding="utf-8"))
    assert_media(job, "job_v2")
    assert job["adoption"]["source"] == f"GROK_HOME/sessions/*/{SESSION}/images/1.png"
    assert len(generations(env.log)) == 1 and ledger_states(env.project) == ["done"]


def test_unclassified_cli_errors_keep_a_scrubbed_clue(monkeypatch):
    monkeypatch.setenv("XAI_API_KEY", CANARIES["XAI_API_KEY"])
    text = f"panic: unknown flag --disable sleep_tool\nat {Path.home() / 'x'}\nkey {CANARIES['XAI_API_KEY']}"
    message = cli_media._failure_message(cli_media.classify_failure(text), "codex", text)
    assert "unknown flag --disable sleep_tool" in message and "~" in message
    assert CANARIES["XAI_API_KEY"] not in message and str(Path.home()) not in message


def _dir_link(link: Path, target: Path) -> None:
    """A directory symlink, or on Windows without the privilege a junction; skip if neither works."""
    target.mkdir(parents=True, exist_ok=True)
    link.parent.mkdir(parents=True, exist_ok=True)
    try:
        os.symlink(target, link, target_is_directory=True)
        return
    except (OSError, NotImplementedError):
        pass
    if os.name == "nt":
        try:
            import _winapi
            _winapi.CreateJunction(str(target), str(link))
            return
        except (ImportError, OSError, AttributeError):
            pass
    pytest.skip("cannot create a symlink or junction here")


def test_symlinked_output_folder_is_rejected(env, capsys, monkeypatch):
    monkeypatch.setenv("FAKE_THREAD_ID", THREAD)
    _dir_link(env.tmp / "codex-home" / "generated_images" / THREAD, env.tmp / "elsewhere")
    code, _, err = run(capsys, *image_args(), "--execute")
    assert code == 1 and "ARTIFACT_PATH_REJECTED" in err and not (env.project / "out" / "hero").exists()
    assert list((env.tmp / "elsewhere").glob("*.png"))  # the image existed, behind the link
    code, _, err = run(capsys, "adopt", "--codex-thread", THREAD, "--output-dir", "out/adopted")
    assert code == 1 and "ARTIFACT_PATH_REJECTED" in err and not (env.project / "out" / "adopted").exists()


def test_symlinked_image_file_is_rejected(env, capsys):
    folder = env.tmp / "codex-home" / "generated_images" / THREAD
    folder.mkdir(parents=True)
    outside = env.tmp / "outside.png"
    outside.write_bytes(forge_doctor._tiny_png(64))
    try:
        os.symlink(outside, folder / "exec-link.png")
    except (OSError, NotImplementedError):
        pytest.skip("file symlinks need a privilege on this machine")
    code, _, err = run(capsys, "adopt", "--codex-thread", THREAD, "--output-dir", "out/adopted")
    assert code == 1 and "ARTIFACT_PATH_REJECTED" in err


def test_two_images_are_rejected_unless_one_is_chosen(env, capsys, monkeypatch):
    monkeypatch.setenv("FAKE_CLI_MODE", "two_images")
    monkeypatch.setenv("FAKE_THREAD_ID", THREAD)
    code, _, err = run(capsys, *image_args(), "--execute")
    assert code == 1 and "ARTIFACT_COUNT" in err and not (env.project / "out" / "hero").exists()
    code, _, err = run(capsys, "adopt", "--codex-thread", THREAD, "--output-dir", "out/adopted")
    assert code == 1 and "ARTIFACT_COUNT" in err and "--file" in err
    name = sorted((env.tmp / "codex-home" / "generated_images" / THREAD).glob("*.png"))[1].name
    lines = media_ledger.Ledger(env.project).lines()
    code, adopted, err = run(capsys, "adopt", "--codex-thread", THREAD, "--file", name, "--output-dir", "out/adopted")
    assert code == 0, err
    job = json.loads(Path(adopted["metadata"]).read_text(encoding="utf-8"))
    assert_media(job, "job_v2")
    assert job["adoption"]["method"] == "codex-thread-folder" and job["adoption"]["threadId"] == THREAD
    assert job["adoption"]["source"].endswith("/" + name)
    assert media_ledger.Ledger(env.project).lines() == lines  # adopting spends nothing and records no call


def _rollout(home: Path, thread: str, records: list[dict]) -> Path:
    path = home / "sessions" / "2026" / "10" / "05" / f"rollout-2026-10-05T01-02-03-{thread}.jsonl"
    path.parent.mkdir(parents=True)
    lines = [{"type": "session_meta", "payload": {"id": thread}}, *records,
             {"type": "event_msg", "payload": {"type": "agent_message", "message": "done"}}]
    path.write_text("\n".join(json.dumps(line) for line in lines) + "\n", encoding="utf-8")
    return path


def test_adopt_codex_thread_from_the_session_rollout(env, capsys):
    """Codex Desktop keeps no PNG (issue #4): the image is inline in the session rollout."""
    image = base64.b64encode(forge_doctor._tiny_png(64)).decode("ascii")
    other = base64.b64encode(forge_doctor._tiny_png(96)).decode("ascii")
    _rollout(env.tmp / "codex-home", THREAD, [
        {"type": "event_msg", "payload": {"type": "item_completed", "item": {
            "type": "Extension", "kind": "image_gen.generation", "status": "completed", "result": image}}},
        {"type": "event_msg", "payload": {"type": "image_generation_end", "status": "completed", "result": other}}])
    code, _, err = run(capsys, "adopt", "--codex-thread", THREAD, "--output-dir", "out/a")
    assert code == 1 and "ARTIFACT_COUNT" in err and "--index" in err
    code, adopted, err = run(capsys, "adopt", "--codex-thread", THREAD, "--index", "2", "--output-dir", "out/a")
    assert code == 0, err
    assert (env.project / "out" / "a" / "generated.png").read_bytes() == forge_doctor._tiny_png(96)
    job = json.loads(Path(adopted["metadata"]).read_text(encoding="utf-8"))
    assert_media(job, "job_v2")
    assert job["adoption"]["method"] == "codex-thread-rollout"
    code, _, err = run(capsys, "adopt", "--codex-thread", "no-such-thread-0000", "--output-dir", "out/b")
    assert code == 1 and "ARTIFACT_MISSING" in err


def test_invalid_requests_fail_before_anything_runs(env, capsys):
    cases = [
        (image_args("out/x", "codex-cli", "--timeout", "0.5"), "--timeout"),
        (["video", "--route", "grok-acp", "--reference", "prompt.txt", "--prompt-file", "prompt.txt",
          "--output-dir", "out/x"], "PNG, JPEG or WebP"),
        (["video", "--route", "grok-acp", "--reference", "ref.png", "--prompt-file", "prompt.txt", "--duration",
          "30", "--output-dir", "out/x"], "--duration"),
    ]
    (env.project / "empty.txt").write_text("   ", encoding="utf-8")
    cases.append((["image", "--route", "codex-cli", "--prompt-file", "empty.txt", "--output-dir", "out/x"], "prompt"))
    for argv, message in cases:
        code, _, err = run(capsys, *argv, "--execute")
        assert code == 1 and "INVALID_REQUEST" in err and message in err, err
    assert not env.log.exists() and not (env.project / ".forge").exists()


# --------------------------------------------------------------------------- D22: --route auto and the session cap

def write_proofs(project: Path, *records: tuple[str, str, str]) -> None:
    """VERIFIED proofs (route, tool, version) for the recipes cli_media runs today."""
    proofs = []
    for route, tool, version in records:
        recipe = next(c.recipe for c in forge_doctor.CAPABILITIES if (c.route, c.tool) == (route, tool))
        proofs.append({"route": route, "tool": tool, "version": version, "recipe": recipe, "level": "VERIFIED",
                       "verifiedAt": "2026-10-05T06:00:00.000Z", "runId": "ab" * 16, "artifactSha256": "cd" * 32})
    (project / ".forge").mkdir(exist_ok=True)
    (project / ".forge" / "route-proofs.json").write_text(json.dumps(
        {"schema": forge_doctor.PROOFS_SCHEMA, "proofs": proofs}), encoding="utf-8")


def test_route_auto_takes_the_first_verified_local_route(env, capsys, monkeypatch):
    """Owner decision 13 / D22: Codex (local CLI) first, then Antigravity (local CLI), then Grok (local CLI); only
    VERIFIED routes for the installed version count, and the route used is always named."""
    code, _, err = run(capsys, *image_args("out/none", "auto"))
    assert code == 1 and "NOT_VERIFIED" in err and "codex-cli" in err and "grok-cli" in err
    write_proofs(env.project, ("codex-cli", "image_gen", "0.150.0"), ("grok-cli", "image_gen", "1.0.40"))
    # A dry run reads no version (nothing is spawned): the newest VERIFIED proof is enough to plan with.
    with monkeypatch.context() as patch:
        patch.setattr(subprocess, "Popen", lambda *a, **k: pytest.fail("a dry run must not start a process"))
        code, plan, err = run(capsys, *image_args("out/a", "auto"))
    assert code == 0, err
    assert plan["route"] == "codex-cli" and plan["routeChoice"]["verifiedFor"] == "0.150.0"
    assert plan["label"] == "Codex (local CLI)"
    assert plan["routeChoice"]["order"] == ["codex-cli", "antigravity-cli", "grok-cli"]
    # Executed, the installed Codex is 0.155.1, whose proof is missing, and Antigravity has none: Grok (local CLI)
    # is used and named.
    code, summary, err = run(capsys, *image_args("out/a", "auto"), "--execute")
    assert code == 0, err
    assert summary["route"] == "grok-cli" and summary["label"] == "Grok (local CLI, one-shot image mode)"
    assert summary["routeChoice"]["skipped"] == ["codex-cli: no VERIFIED proof for 0.155.1",
                                                 "antigravity-cli: no VERIFIED proof for 1.5.21"]
    job = json.loads(Path(summary["metadata"]).read_text(encoding="utf-8"))
    assert_media(job, "job_v2")
    assert job["route"] == "grok-cli" and job["routeChoice"]["route"] == "grok-cli"
    assert [e["cli"] for e in generations(env.log)] == ["grok"]
    # With a proof for the installed Codex, Codex comes first; video goes to Grok (local CLI, ACP).
    write_proofs(env.project, ("codex-cli", "image_gen", "0.155.1"), ("grok-acp", "image_to_video", "1.0.40"))
    code, summary, err = run(capsys, *image_args("out/b", "auto"), "--execute")
    assert code == 0 and summary["route"] == "codex-cli" and summary["routeChoice"]["skipped"] == [], err
    code, summary, err = run(capsys, "video", "--route", "auto", "--reference", "ref.png", "--prompt-file",
                             "prompt.txt", "--duration", "2", "--resolution", "480p", "--output-dir", "out/clip",
                             "--execute")
    assert code == 0 and summary["route"] == "grok-acp", err
    code, _, err = run(capsys, "edit", "--route", "auto", "--reference", "ref.png", "--prompt-file", "prompt.txt",
                       "--output-dir", "out/edit")
    assert code == 1 and "NOT_VERIFIED" in err  # no image_edit proof: auto never runs an unverified route


def test_route_auto_skips_a_cli_that_is_not_installed(env, capsys, monkeypatch):
    def only_grok(cli):
        if cli in ("codex", "agy"):
            return cli_media.RouteCli([], forge_doctor.CliInfo(cli, problem="not found on PATH"))
        return env.fake(cli)

    monkeypatch.setattr(cli_media, "resolve_route_cli", only_grok)
    write_proofs(env.project, ("codex-cli", "image_gen", "0.155.1"), ("grok-cli", "image_gen", "1.0.40"))
    code, summary, err = run(capsys, *image_args("out/a", "auto"), "--execute")
    assert code == 0 and summary["route"] == "grok-cli", err
    assert summary["routeChoice"]["skipped"] == ["codex-cli: not found on PATH", "antigravity-cli: not found on PATH"]


def test_session_cap_is_opt_in_and_enforced_through_the_ledger(env, capsys, monkeypatch):
    """Owner decision 2026-10-06: no session cap by default. An opt-in cap (a flag or FORGE_SESSION_*) is counted
    in the project's ledger before anything is spawned."""
    assert media_ledger.SESSION_DEFAULTS == {"image": None, "video": None, "hours": 12.0}
    assert media_ledger.session_limits() == {"image": None, "video": None, "hours": 12.0}
    for index in range(2):
        (env.project / f"p{index}.txt").write_text(f"A red apple, variant {index}.", encoding="utf-8")
        code, _, err = run(capsys, "image", "--route", "codex-cli", "--prompt-file", f"p{index}.txt", "--output-dir",
                           f"out/{index}", "--execute", "--session-images", "2")
        assert code == 0, err
    (env.project / "p2.txt").write_text("A red apple, variant 2.", encoding="utf-8")
    third = ["image", "--route", "codex-cli", "--prompt-file", "p2.txt", "--output-dir", "out/2"]
    code, plan, _ = run(capsys, *third, "--session-images", "2")
    assert code == 0 and plan["ledger"]["session"]["images"] == {"used": 2, "cap": 2}
    assert any("session cap reached" in warning for warning in plan["warnings"])
    code, _, err = run(capsys, *third, "--execute", "--session-images", "2")
    assert code == 1 and "CAP" in err and "session cap reached" in err and "--session-images" in err
    assert len(generations(env.log)) == 2 and not (env.project / "out" / "2").exists()
    monkeypatch.setenv("FORGE_SESSION_IMAGES", "3")  # the environment raises it; the flag still wins
    assert run(capsys, *third, "--execute")[0] == 0
    monkeypatch.delenv("FORGE_SESSION_IMAGES")  # no cap at all: a fourth image runs
    (env.project / "p3.txt").write_text("A red apple, variant 3.", encoding="utf-8")
    code, plan, _ = run(capsys, "image", "--route", "codex-cli", "--prompt-file", "p3.txt", "--output-dir", "out/3")
    assert code == 0 and plan["ledger"]["session"]["images"] == {"used": 3, "cap": None}
    assert not any("session cap" in warning for warning in plan["warnings"])
    assert run(capsys, "image", "--route", "codex-cli", "--prompt-file", "p3.txt", "--output-dir", "out/3",
               "--execute")[0] == 0
    # Videos have their own cap; a video does not use the image cap.
    monkeypatch.setenv("FORGE_SESSION_VIDEOS", "0")
    code, _, err = run(capsys, "video", "--route", "grok-acp", "--reference", "ref.png", "--prompt-file", "prompt.txt",
                       "--output-dir", "out/clip", "--execute")
    assert code == 1 and "session cap reached: 0 local CLI video call(s) of at most 0" in err
    monkeypatch.setenv("FORGE_SESSION_VIDEOS", "two")
    code, _, err = run(capsys, "video", "--route", "grok-acp", "--reference", "ref.png", "--prompt-file", "prompt.txt",
                       "--output-dir", "out/clip")
    assert code == 1 and "INVALID_REQUEST" in err and "FORGE_SESSION_VIDEOS" in err
    assert len(generations(env.log)) == 4


def test_session_window_counts_only_recent_quota_calls(tmp_path, monkeypatch):
    """The session is a window of hours over the ledger: older calls, paid REST calls and not_sent calls do
    not count; a reservation whose time cannot be read does (the cap errs on the safe side)."""
    monkeypatch.delenv(media_ledger.MAX_PAID_ENV, raising=False)
    ledger = media_ledger.Ledger(tmp_path)
    entry = {"jobDir": "out/a", "fingerprint": "ab" * 32, "provider": "openai", "model": "codex-image_gen",
             "kind": "image", "route": "codex-cli", "reservedUsd": 0.0}
    limits = media_ledger.session_limits(1, 1, 12)
    first = ledger.reserve(entry, session=limits)
    ledger.commit(first, status="done")
    with pytest.raises(media_ledger.SessionCapExceeded):
        ledger.reserve({**entry, "fingerprint": "cd" * 32}, session=limits)
    lines = ledger.path.read_text(encoding="utf-8").splitlines()
    old = [json.loads(line) for line in lines]
    for line in old:
        line["ts"] = "2000-01-01T00:00:00.000Z"  # long before any window, whatever the clock says
    ledger.path.write_text("".join(json.dumps(line) + "\n" for line in old), encoding="utf-8")
    second = ledger.reserve({**entry, "fingerprint": "cd" * 32}, session=limits)
    ledger.commit(second, status="not_sent")
    paid = ledger.reserve({**entry, "fingerprint": "ef" * 32, "route": "rest", "reservedUsd": 0.1}, session=limits)
    ledger.commit(paid, status="done")
    usage = ledger.session_usage(12)
    assert (usage["image"], usage["video"]) == (0, 0)
    ledger.reserve({**entry, "fingerprint": "12" * 32}, session=limits)
    assert ledger.session_usage(12)["image"] == 1
    with open(ledger.path, "a", encoding="utf-8") as stream:
        stream.write(json.dumps({**json.loads(lines[0]), "reservationId": "f" * 32, "ts": "not a time",
                                 "kind": "video"}) + "\n")
    assert ledger.session_usage(12)["video"] == 1
    with pytest.raises(media_ledger.LedgerError):
        media_ledger.session_limits(-1, None, None)
    with pytest.raises(media_ledger.LedgerError):
        media_ledger.session_limits(None, None, 0)


# --------------------------------------------------------------------------- D25, D27, scrub

def test_batch_progress_paths_are_relative(env, capsys):
    """D25 (reviewer b22_spot.py case 3): the progress file records jobsFile and every jobDir relative to its
    own folder, never an absolute path."""
    jobs_dir = env.project / "jobs"
    jobs_dir.mkdir()
    (jobs_dir / "p.txt").write_text("A blue pear.", encoding="utf-8")
    (jobs_dir / "jobs.json").write_text(json.dumps({"jobs": [
        {"id": "a", "command": "image", "route": "codex-cli", "prompt_file": "p.txt", "output_dir": "../out/a"}]}),
        encoding="utf-8")
    code, summary, err = run(capsys, "batch", "jobs/jobs.json", "--execute", "--allow-unverified")
    assert code == 0, err
    text = (jobs_dir / "jobs.progress.json").read_text(encoding="utf-8")
    progress = json.loads(text)
    assert_media(progress, "batch_progress_v1")
    assert progress["jobsFile"] == "jobs.json" and progress["results"][0]["jobDir"] == "../out/a"
    for needle in (str(env.tmp), env.tmp.as_posix(), str(Path.home()), Path.home().as_posix()):
        assert needle not in text
    # A re-run reuses the finished job and keeps the paths relative; --progress elsewhere stays relative too.
    code, summary, err = run(capsys, "batch", "jobs/jobs.json", "--execute", "--progress", "logs/run.json")
    assert code == 0, err
    other = json.loads((env.project / "logs" / "run.json").read_text(encoding="utf-8"))
    assert other["jobsFile"] == "../jobs/jobs.json" and other["results"][0]["jobDir"] == "../out/a"
    assert other["results"][0]["status"] == "reused"


def test_internal_errors_are_one_clean_line(env, capsys, monkeypatch):
    """D27: an unexpected exception prints error: internal error (<Type>: <message>), scrubbed, and exits 1."""
    monkeypatch.setenv("XAI_API_KEY", CANARIES["XAI_API_KEY"])

    def broken(*args, **kwargs):
        raise RuntimeError(f"state broke near {Path.home() / 'x'} with {CANARIES['XAI_API_KEY']}")
    monkeypatch.setattr(cli_media, "dry_run", broken)
    code, out, err = run(capsys, *image_args())
    assert code == 1 and out is None
    assert err.startswith("error: internal error (RuntimeError: state broke near ~") and "nothing was retried" in err
    assert CANARIES["XAI_API_KEY"] not in err and str(Path.home()) not in err and "Traceback" not in err


def test_scrub_keeps_long_relative_paths_readable():
    """Reviewer note: the blob pattern used to eat '/', so a 40+ character relative job folder read as
    'job .[blob]'; tokens and keys are still masked."""
    path = ".forge/route-checks/codex-cli-20261005T123928Z-a1b2c3"
    assert cli_media.scrub(f"An identical request already succeeded: job {path}") == \
        f"An identical request already succeeded: job {path}"
    token = "eyJhbGciOiJIUzI1NiJ9" + "Q" * 30
    assert cli_media.scrub(f"token {token} refused") == "token [blob] refused"
    assert cli_media.scrub("auth sk-proj-abcdefghijklmnop failed") == "auth [redacted] failed"


def test_cli_routes_doc_matches_the_tools():
    """cli-routes.md: single-line commands whose options exist, the owner's order (2026-10-06) and the user-facing
    route names."""
    import re

    references = SKILLS_DIR / "generate2dmedia" / "references"
    text = (references / "cli-routes.md").read_text(encoding="utf-8")
    commands = [line for block in re.findall(r"```bash\n(.*?)```", text, re.S) for line in block.splitlines() if line]
    assert len(commands) >= 10
    parser = cli_media.build_parser()
    verbs = next(a for a in parser._actions if isinstance(a, cli_media.argparse._SubParsersAction)).choices
    for command in commands:
        assert command.startswith('python "<skill-dir>/scripts/') and not command.endswith("\\"), command
        if "/cli_media.py" in command:
            verb = command.split('cli_media.py" ', 1)[1].split()[0]
            options = set(re.findall(r"\s(--[a-z-]+)", command))
            assert options <= set(verbs[verb]._option_string_actions), command
    for phrase in ("Codex (local CLI)", "Antigravity (local CLI)", "Grok (local CLI)", "--route auto", "route_media.py",
                   "no session cap by default", "12 hours", "FORGE_AGY_EXE", "FORGE_AGY_HOME", "FORGE_AGY_MODEL"):
        assert phrase in text, phrase
    for stale in ("8 images", "2 videos", "envelope", "consent for every request"):
        assert stale not in text, stale
    section = text[text.index("## Route order"):]
    order = [section.index(name) for name in ("**the paid API**", "**local**", "the host's own image tool",
                                              "**Codex (local CLI)**", "**Antigravity (local CLI)**",
                                              "**Grok (local CLI)** in one-shot mode", "**codeart2d**")]
    assert order == sorted(order)
    readme = (references / "agent-profiles" / "README.md").read_text(encoding="utf-8")
    profiles = sorted(p.name for p in (references / "agent-profiles").glob("*.md") if p.name != "README.md")
    assert profiles == ["video-agent.md"] and all(f"]({name})" in readme for name in profiles)


def test_batch_dry_run_warns_about_the_session_cap(env, capsys):
    """A batch plan says where an opt-in session cap would stop it, before anything runs; without a cap there is
    no such warning."""
    for index in range(3):
        (env.project / f"p{index}.txt").write_text(f"A green plum, variant {index}.", encoding="utf-8")
    (env.project / "jobs.json").write_text(json.dumps({"jobs": [
        {"id": f"j{index}", "command": "image", "route": "codex-cli", "prompt_file": f"p{index}.txt",
         "output_dir": f"out/{index}"} for index in range(3)]}), encoding="utf-8")
    code, plan, err = run(capsys, "batch", "jobs.json", "--session-images", "2")
    assert code == 0 and plan["calls"] == 3, err
    assert plan["warnings"] == ["the session cap stops the batch after 2 more local CLI image call(s) "
                                "(0 of 2 used in the last 12 h)"]
    code, plan, err = run(capsys, "batch", "jobs.json")
    assert code == 0 and plan["calls"] == 3 and plan["warnings"] == [], err
    assert not env.log.exists()


def test_codex_image_attaches_reference_images(env, capsys, monkeypatch):
    """codex exec takes reference images with --image (copies in the run folder, in order); Grok's one-shot image
    route takes none (its edit verb takes one), and --route auto skips it when references are given."""
    (env.project / "peer.png").write_bytes(forge_doctor._tiny_png(96))
    refs = ["--reference", "ref.png", "--reference", "peer.png"]
    code, plan, err = run(capsys, *image_args("out/master"), *refs)
    assert code == 0, err
    flagged = [plan["command"][i + 1] for i, a in enumerate(plan["command"]) if a == "--image"]
    assert [Path(p).name for p in flagged] == ["reference-1.png", "reference-2.png"]
    assert plan["command"].index("--image") < plan["command"].index("--ignore-user-config")
    code, summary, err = run(capsys, *image_args("out/master"), *refs, "--execute")
    assert code == 0, err
    run_entry, = generations(env.log)
    attached = [run_entry["argv"][i + 1] for i, a in enumerate(run_entry["argv"]) if a == "--image"]
    assert [Path(p).name for p in attached] == ["reference-1.png", "reference-2.png"]
    assert run_entry["argv"][-1] == "-"  # the prompt still comes on stdin, after every option
    job = json.loads(Path(summary["metadata"]).read_text(encoding="utf-8"))
    assert_media(job, "job_v2")
    assert [r["sha256"] for r in job["references"]] == [forge_doctor.file_sha256(env.project / n)
                                                        for n in ("ref.png", "peer.png")]
    code, _, err = run(capsys, *image_args("out/grok", "grok-cli"), "--reference", "ref.png")
    assert code == 1 and "INVALID_REQUEST" in err and "edit --route grok-cli" in err
    code, _, err = run(capsys, *image_args("out/many"), *(["--reference", "ref.png"] * 9))
    assert code == 1 and "at most 8 reference images" in err
    write_proofs(env.project, ("codex-cli", "image_gen", "0.150.0"), ("grok-cli", "image_gen", "1.0.40"))
    code, _, err = run(capsys, *image_args("out/auto", "auto"), "--reference", "ref.png", "--execute")
    assert code == 1 and "NOT_VERIFIED" in err and "grok-cli: takes no reference image" in err
    jobs = env.project / "jobs.json"
    jobs.write_text(json.dumps({"jobs": [{"id": "m", "command": "image", "route": "codex-cli", "prompt_file": "prompt.txt",
                                          "reference": ["ref.png", "peer.png"], "output_dir": "out/batch"}]}),
                    encoding="utf-8")
    code, batch, err = run(capsys, "batch", "jobs.json", "--allow-duplicate")
    assert code == 0 and batch["consent"][0]["action"] == "send", err


# --------------------------------------------------------------------------- the run folder (live run 2026-10-06)

def _windows_dacl(path: Path) -> str:
    """The DACL of ``path`` as SDDL text, read with the Win32 API (Windows only)."""
    import ctypes
    from ctypes import wintypes

    advapi32 = ctypes.WinDLL("advapi32", use_last_error=True)
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    get_info = advapi32.GetNamedSecurityInfoW
    get_info.argtypes = [wintypes.LPCWSTR, ctypes.c_int, wintypes.DWORD, ctypes.c_void_p, ctypes.c_void_p,
                         ctypes.c_void_p, ctypes.c_void_p, ctypes.POINTER(ctypes.c_void_p)]
    get_info.restype = wintypes.DWORD
    to_text = advapi32.ConvertSecurityDescriptorToStringSecurityDescriptorW
    to_text.argtypes = [ctypes.c_void_p, wintypes.DWORD, wintypes.DWORD, ctypes.POINTER(ctypes.c_void_p),
                        ctypes.c_void_p]
    to_text.restype = wintypes.BOOL
    kernel32.LocalFree.argtypes = [ctypes.c_void_p]
    kernel32.LocalFree.restype = ctypes.c_void_p
    file_object, dacl_only, sddl_revision = 1, 4, 1
    descriptor, text = ctypes.c_void_p(), ctypes.c_void_p()
    assert get_info(str(path), file_object, dacl_only, None, None, None, None, ctypes.byref(descriptor)) == 0
    try:
        assert to_text(descriptor, sddl_revision, dacl_only, ctypes.byref(text), None), ctypes.get_last_error()
        try:
            return ctypes.wstring_at(text.value)
        finally:
            kernel32.LocalFree(text)
    finally:
        kernel32.LocalFree(descriptor)


def test_codex_run_folder_lets_the_cli_sandbox_read_the_references(env, capsys, monkeypatch):
    """Live run 2026-10-06 (Windows, Python 3.13): the run folder came from tempfile.mkdtemp, which since Python
    3.12.4 gets an owner-only ACL that inherits nothing, so Codex's sandbox (other local users, group
    CodexSandboxUsers) could not read the attached references and every master-still edit failed with
    ARTIFACT_MISSING. The run folder is now a plain new folder in the temporary folder: on Windows it and the
    reference copies inherit the temporary folder's ACL, which the Codex sandbox setup extends to its group (a
    grant to BUILTIN\\Users stands in for it here). Elsewhere the CLIs run as the user: the folder stays 0o700."""
    base = env.tmp / "system-temp"
    base.mkdir()
    if os.name == "nt":
        granted = subprocess.run(["icacls", str(base), "/grant", "*S-1-5-32-545:(OI)(CI)(RX)"], capture_output=True,
                                 stdin=subprocess.DEVNULL, timeout=60, creationflags=forge_doctor.NO_WINDOW)
        assert granted.returncode == 0, granted.stdout + granted.stderr
    monkeypatch.setattr(tempfile, "tempdir", str(base))  # tempfile.gettempdir(): the system temporary folder
    seen = {}
    drive = cli_media.DRIVERS["codex-cli"]

    def spy(cli, req, run_dir, state, persist, deadline):
        """What the CLI finds when it starts: the run folder and the reference copies in it."""
        found = [run_dir, *sorted(run_dir.iterdir())]
        seen.update(run_dir=run_dir, names=[p.name for p in found[1:]],
                    access={p.name: _windows_dacl(p) if os.name == "nt" else stat.S_IMODE(p.stat().st_mode)
                            for p in found})
        return drive(cli, req, run_dir, state, persist, deadline)

    monkeypatch.setitem(cli_media.DRIVERS, "codex-cli", spy)
    code, summary, err = run(capsys, *image_args("out/master"), "--reference", "ref.png", "--execute")
    assert code == 0, err
    run_dir = seen["run_dir"]
    assert run_dir.parent == base and run_dir.name.startswith("forge-cli-") and seen["names"] == ["reference-1.png"]
    assert not run_dir.exists()  # removed after the run
    record, = run_records(env.project)
    assert record["cliRun"]["cwd"] == f"<tmp>/{run_dir.name}"
    if os.name == "nt":
        for name, dacl in seen["access"].items():
            assert not dacl.startswith("D:P"), (name, dacl)  # a protected DACL would inherit nothing
            assert ";BU)" in dacl, (name, dacl)  # the group granted on the temporary folder can read it
    else:
        assert seen["access"][run_dir.name] == 0o700


def test_codex_without_an_image_says_what_codex_answered(env, capsys, monkeypatch):
    """The live symptom: Codex ended its turn without an image and the error said only ARTIFACT_MISSING. Its own
    answer now comes with the error, scrubbed (the home folder is masked)."""
    monkeypatch.setenv("FAKE_CLI_MODE", "access_denied")
    code, _, err = run(capsys, *image_args("out/master"), "--reference", "ref.png", "--execute")
    assert code == 1 and "ARTIFACT_MISSING: the Codex thread folder holds no image; Codex answered:" in err
    assert "reference-1.png: access denied (os error 5)" in err and str(Path.home()) not in err
    record, = run_records(env.project)
    assert record["error"]["code"] == "ARTIFACT_MISSING" and "os error 5" in record["error"]["message"]
    assert str(Path.home()) not in record["error"]["message"] and len(record["error"]["message"]) <= 300
    assert ledger_states(env.project) == ["failed"] and not (env.project / "out" / "master").exists()
    assert_media(record, "job_v2")


def test_a_run_folder_that_cannot_be_made_sends_nothing(env, capsys, monkeypatch):
    def refuse(run_id, base=None):
        raise PermissionError(13, "Access is denied")

    monkeypatch.setattr(cli_media, "make_run_dir", refuse)
    code, _, err = run(capsys, *image_args(), "--execute")
    assert code == 1 and "SPAWN_FAILED" in err and "nothing was sent" in err
    assert not generations(env.log) and ledger_states(env.project) == ["not_sent"]


def test_run_folders_are_new_unique_and_private_where_the_cli_runs_as_the_user(tmp_path):
    first, second = (cli_media.make_run_dir("ab" * 16, tmp_path) for _ in range(2))
    assert first != second and first.parent == second.parent == tmp_path
    for folder in (first, second):
        assert folder.is_dir() and not any(folder.iterdir()) and folder.name.startswith("forge-cli-abababababab-")
    if os.name != "nt":
        assert stat.S_IMODE(first.stat().st_mode) == 0o700


# --------------------------------------------------------------------------- Grok renders 6 or 10 s (2026-10-06)

@pytest.mark.parametrize("asked, used", [(1, 6), (4, 6), (6, 6), (7, 6), (8, 10), (9, 10), (10, 10), (15, 10)])
def test_video_duration_snaps_to_what_grok_renders(asked, used):
    assert cli_media.video_duration(asked) == used  # a tie (8 s) takes the longer length, as the API routes do


def test_acp_video_duration_is_snapped_in_the_plan_and_the_batch(env, capsys):
    """Grok's image_to_video takes 6 or 10 s only; a 4 s request failed as a bare GENERATION_FAILED. The plan says
    what is asked for and what is sent; lengths that snap alike are the same request."""
    video = ["video", "--route", "grok-acp", "--reference", "ref.png", "--prompt-file", "prompt.txt"]
    code, plan, err = run(capsys, *video, "--duration", "9", "--output-dir", "out/a")
    assert code == 0, err
    assert (plan["durationRequested"], plan["durationUsed"], plan["lastFrameUsed"]) == (9, 10, False)
    assert plan["notes"] == [cli_media.duration_note(9, 10)]
    assert "renders 10 s, the nearest length it takes (6 or 10 s) to the 9 s asked for" in plan["notes"][0]
    fingerprints = {run(capsys, *video, "--duration", str(asked), "--output-dir", "out/a")[1]["fingerprint"]
                    for asked in (4, 5, 6)}
    assert len(fingerprints) == 1  # all three send image_to_video duration 6
    (env.project / "jobs.json").write_text(json.dumps({"jobs": [
        {"id": "walk", "command": "video", "route": "grok-acp", "prompt_file": "prompt.txt", "reference": "ref.png",
         "duration": 3, "output_dir": "out/walk"}]}), encoding="utf-8")
    code, batch, err = run(capsys, "batch", "jobs.json")
    assert code == 0 and batch["consent"][0]["notes"] == [cli_media.duration_note(3, 6)], err
    assert not env.log.exists()


def test_video_arguments_are_checked_before_anything_is_sent(env, capsys):
    """A Request built by other code is validated too, before the ledger, the CLI or its --version are touched."""
    args = cli_media.build_parser().parse_args(["video", "--route", "grok-acp", "--reference", "ref.png",
                                               "--prompt-file", "prompt.txt", "--output-dir", "out/v", "--execute"])
    req = cli_media.build_request(args)
    assert (req.duration, req.duration_requested) == (6, 6)
    for field, value, message in (("duration", 4, "6 or 10 s, not 4 s"), ("resolution", "1080p", "480p or 720p")):
        broken = cli_media.Request(**{**vars(req), field: value})
        with pytest.raises(cli_media.CliMediaError) as refused:
            cli_media.execute(broken, env.fake("grok"), args)
        assert refused.value.code == "INVALID_REQUEST" and message in str(refused.value)
    assert not env.log.exists() and not (env.project / ".forge").exists()


def test_acp_tool_failure_names_the_provider_reason(env, capsys, monkeypatch):
    """Grok ends its turn normally (end_turn) after a refused image_to_video call; the reason was only in its session
    log. The error now carries the failed call's own message. This fake Grok takes 5 or 8 s, as a later Grok might."""
    monkeypatch.setenv("FAKE_GROK_DURATIONS", "5,8")
    code, _, err = run(capsys, "video", "--route", "grok-acp", "--reference", "ref.png", "--prompt-file", "prompt.txt",
                       "--duration", "4", "--output-dir", "out/clip", "--execute")
    reason = ("image_to_video reported a failure: `duration` must be either 5 or 8 seconds. Got 6. "
              "(stop reason end_turn)")
    assert code == 1 and f"GENERATION_FAILED: {reason} (run " in err
    record, = run_records(env.project)
    assert record["error"] == {"code": "GENERATION_FAILED", "message": reason}
    assert (record["durationRequested"], record["durationUsed"], record["options"]["duration"]) == (4, 6, 6)
    assert ledger_states(env.project) == ["failed"] and not (env.project / "out" / "clip").exists()
    assert_media(record, "job_v2")


def test_acp_tool_failure_reason_is_classified_and_scrubbed(env, capsys, monkeypatch):
    """The provider's text is classified (moderation here) and never leaks a key, a URL, the home folder or the
    account's e-mail address."""
    for name, value in CANARIES.items():
        monkeypatch.setenv(name, value)
    monkeypatch.setenv("FAKE_TOOL_ERROR", f"blocked by content moderation for player.one@example.com; appeal at "
                                          f"https://grok.example/a?sig=abc for {Path.home() / 'art' / 'ref.png'} "
                                          f"(key {CANARIES['XAI_API_KEY']})")
    (env.project / "prompt.txt").write_text("A slime idles. [[fake:tool_error]]", encoding="utf-8")
    code, _, err = run(capsys, "video", "--route", "grok-acp", "--reference", "ref.png", "--prompt-file", "prompt.txt",
                       "--output-dir", "out/clip", "--execute")
    assert code == 1 and "MODERATION: image_to_video reported a failure: blocked by content moderation" in err
    record, = run_records(env.project)
    for text in (err, record["error"]["message"]):
        assert "[url]" in text and "[redacted]" in text and "[email]" in text and "ref.png" in text
        assert "grok.example" not in text and "player.one" not in text and str(Path.home()) not in text
        assert not any(secret in text for secret in CANARIES.values())
    assert record["error"]["code"] == "MODERATION" and ledger_states(env.project) == ["failed"]

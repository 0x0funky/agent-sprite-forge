#!/usr/bin/env python3
"""Fake Antigravity CLI (agy) for tests/test_cli_media.py, tests/test_route_media.py and tests/test_forge_doctor.py.
Never contacts anything and never touches the real ~/.gemini.

Speaks the subset of `agy` that cli_media.py and forge_doctor.py use, shaped like the output recorded from agy
1.5.21 on 2026-12-02 (fixtures image-turn.jsonl and image-with-reference-turn.jsonl of that measurement):

  --version   prints FAKE_AGY_VERSION (default "1.5.21")
  --input-format stream-json --output-format stream-json --mode accept-edits [--model M]
              reads ONE line on stdin, {"event":"user","message":{"role":"user","content":"..."}}, and prints the
              init, step_update and result events of one turn; the image-generator subagent's picture is saved as
              a JPEG in $FORGE_AGY_HOME/brain/<conversation id>/<name>_<epoch ms>.jpg and the answer names it

The behaviour comes from a marker in the message, [[fake:MODE]], or else from FAKE_CLI_MODE (default success).
FAKE_AGY_CONVERSATION and FAKE_AGY_SUBAGENT fix the conversation ids; FAKE_AGY_STRANGER=1 also saves a newer
image in another conversation's folder during the turn (another agy session at work). Every invocation is appended to
FAKE_CLI_LOG as one JSON line: argv, cwd, the files in cwd, the names (never the values) of credential-like
variables, the number of stdin lines and the message received.
"""
import io
import json
import os
from pathlib import Path
import re
import sys
import time
import uuid

TOOLS = ["ask_custom_permission", "ask_permission", "ask_question", "browser_click_element", "browser_subagent",
         "call_mcp_tool", "command_status", "define_subagent", "find_by_name", "finish", "generate_image",
         "grep_search", "invoke_subagent", "list_dir", "manage_subagents", "multi_replace_file_content",
         "read_url_content", "replace_file_content", "run_command", "search_web", "send_message", "view_file",
         "wait", "wait_5_seconds", "write_to_file"]


def log(**entry):
    target = os.environ.get("FAKE_CLI_LOG")
    if target:
        with open(target, "a", encoding="utf-8") as stream:
            stream.write(json.dumps(entry) + "\n")


def emit(event):
    sys.stdout.write(json.dumps(event) + "\n")
    sys.stdout.flush()


def picture(kind="JPEG"):
    """A small flat key-coloured picture with a red gem, as agy's image generator saves it (a JPEG)."""
    from PIL import Image  # the test interpreter has Pillow (a generate2dmedia dependency)
    image = Image.new("RGB", (64, 48), (253, 22, 248))
    image.paste((200, 20, 30), (24, 16, 40, 32))
    stream = io.BytesIO()
    image.save(stream, kind, **({"quality": 90} if kind == "JPEG" else {}))
    return stream.getvalue()


class Turn:
    def __init__(self, argv, content, mode):
        self.mode = mode
        self.conversation = os.environ.get("FAKE_AGY_CONVERSATION") or str(uuid.uuid4())
        self.sub_id = os.environ.get("FAKE_AGY_SUBAGENT") or str(uuid.uuid4())
        self.model = argv[argv.index("--model") + 1] if "--model" in argv else "gemini-4-neon-low"
        self.content = content
        self.index = 0
        home = os.environ.get("FORGE_AGY_HOME", "").strip()
        if not home:
            raise SystemExit("fake agy: FORGE_AGY_HOME is not set; refusing to use the real home folder")
        self.brain = Path(home) / "brain"

    def step(self, step_type, state="DONE", **fields):
        event = {"conversation_id": fields.pop("conversation_id", self.conversation), "step_index": self.index,
                 "state": state, "step_type": step_type, **fields}
        emit({"event": "step_update", "step_update": event})

    def say(self, text):
        for start in range(0, len(text), 12):
            self.step("agent_response", "ACTIVE", text_delta=text[start:start + 12])
        self.step("agent_response", "DONE", text_delta="\n", duration_seconds=1.0,
                  usage={"input_tokens": 10, "output_tokens": 5, "total_tokens": 15})
        self.index += 1

    def subagent(self, type_name="image-generator", count=1, reported=True):
        agents = [{"type_name": type_name, "role": "Image Generator", "initial_prompt": "Generate exactly one image."}
                  for _ in range(count)]
        self.step("subagent", "ACTIVE", tool_name="invoke_subagent", subagent_info={"subagents": agents})
        done = [{**agent, **({"conversation_id": self.sub_id} if reported else {}),
                 "log_uri": f"file:///fake/brain/{self.sub_id}/.system_generated/logs/transcript.jsonl",
                 "workspace_uris": [Path(os.getcwd()).as_uri()]} for agent in agents]
        self.step("subagent", "DONE", tool_name="invoke_subagent", duration_seconds=1.2,
                  subagent_info={"subagents": done})
        self.index += 1

    def save(self, conversation, kind="JPEG"):
        folder = self.brain / conversation
        folder.mkdir(parents=True, exist_ok=True)
        target = folder / f"red_gem_magenta_bg_{int(time.time() * 1000)}.{'jpg' if kind == 'JPEG' else 'png'}"
        target.write_bytes(picture(kind))
        return target

    def result(self, response, status="SUCCESS", **extra):
        emit({"event": "result", "result": {"conversation_id": self.conversation, "status": status,
                                            "response": response, "duration_seconds": 31.9, "num_turns": 1,
                                            "usage": {"input_tokens": 18219, "output_tokens": 669,
                                                      "total_tokens": 18888}, **extra}})

    def run(self):
        mode = self.mode
        if mode == "auth":
            print("Error: not signed in. Please sign in to continue.", file=sys.stderr)
            return 1
        if mode == "crash":
            print("panic: runtime error: invalid memory address or nil pointer dereference", file=sys.stderr)
            return 2
        tools = [t for t in TOOLS if t not in ("generate_image", "invoke_subagent")] if mode == "unavailable" else TOOLS
        emit({"event": "init", "conversation_id": self.conversation,
              "init": {"model": self.model, "cwd": os.getcwd(), "tools": tools, "permission_mode": "accept-edits"}})
        self.step("user_input")
        self.index += 1
        self.step("agent_response", duration_seconds=5.1, usage={"input_tokens": 12971, "output_tokens": 438})
        self.index += 1
        if mode == "timeout":
            time.sleep(60)
            return 0
        if mode == "unexpected_tool":
            self.step("tool", "ACTIVE", tool_name="run_command",
                      tool_info={"name": "run_command", "parameters": {"CommandLine": "git status"}})
            time.sleep(60)
            return 0
        if mode == "other_subagent":
            self.subagent("browser")
            time.sleep(60)
            return 0
        if mode == "two_images":
            self.subagent()
            self.subagent()
            time.sleep(60)
            return 0
        if mode == "unavailable":
            self.say("IMAGE_UNAVAILABLE")
            self.result("IMAGE_UNAVAILABLE\n")
            return 0
        if mode == "refuse":
            self.say("I cannot make that picture.")
            self.result("I cannot make that picture.\n")
            return 0
        if mode == "denied":
            print('jetski: no output produced - a tool required the "command" permission that headless mode cannot '
                  "prompt for, so it was auto-denied.", file=sys.stderr)
            self.result("", denied_actions=[{"action": "command", "display_name": "Bash"}])
            return 0
        if mode == "quota":
            self.result("", status="ERROR", error="RESOURCE_EXHAUSTED: the image quota of this account is used up",
                        finished_reason="error")
            return 1
        if mode == "error_status":
            self.result("", status="ERROR", error="the model returned an internal error", finished_reason="error")
            return 0
        self.subagent(reported=mode != "unreported")
        if mode == "subagent_steps":  # the subagent's own attempts, on its own conversation, are no second image
            for _ in range(3):
                self.step("tool", "ACTIVE", tool_name="generate_image", conversation_id=self.sub_id)
                self.step("tool", "DONE", tool_name="generate_image", conversation_id=self.sub_id)
                self.index += 1
        self.say("Generating the image now. I will reply with the saved file path once it is ready.")
        if mode == "orchestrates":  # as in a live run: the agent waits for its subagent with its own tools
            for name in ("schedule", "manage_inbox", "wait_5_seconds"):
                self.step("tool", "ACTIVE", tool_name=name, tool_info={"name": name, "parameters": {}})
                self.step("tool", "DONE", tool_name=name, tool_info={"name": name, "parameters": {}})
                self.index += 1
        self.step("system_message", duration_seconds=0.001)
        self.index += 1
        if mode == "no_image":
            self.say("The image generator did not return an image.")
            self.result("The image generator did not return an image.\n")
            return 0
        if mode == "busy":
            self.say("The image generator answered HTTP 503: No capacity available for the image model.")
            self.result("The image generator answered HTTP 503: No capacity available for the image model.\n")
            return 0
        if mode == "hang_after_image":  # the picture exists, but the turn never ends
            self.save(self.sub_id)
            time.sleep(60)
            return 0
        if mode == "workspace":
            target = Path(os.getcwd()) / "red_gem.jpg"
            target.write_bytes(picture())
        elif mode in ("subagent_folder", "echo_reference", "outside", "unreported"):
            target = self.save(self.sub_id)
        else:
            target = self.save(self.conversation, "PNG" if mode == "png" else "JPEG")
        if os.environ.get("FAKE_AGY_STRANGER"):
            time.sleep(0.05)
            self.save(os.environ["FAKE_AGY_STRANGER"] if len(os.environ["FAKE_AGY_STRANGER"]) > 1 else str(uuid.uuid4()))
        if mode in ("subagent_folder", "unreported"):  # as measured with a reference: the named file is not there
            answer = str(self.brain / self.conversation / target.name)
        elif mode == "echo_reference":
            answer = str(Path(os.getcwd()) / sorted(p for p in os.listdir(os.getcwd()) if p.startswith("reference"))[0])
        elif mode == "outside":
            answer = os.environ["FAKE_AGY_OUTSIDE"]
        elif mode == "no_path":
            answer = "Done: the image is saved."
        else:
            answer = str(target)
        self.say(answer)
        self.result("Generating the image now. I will reply with the saved file path once it is ready.\n"
                    + answer + "\n")
        return 0


def main(argv):
    secretish = sorted(k for k in os.environ if re.search(r"(?:^|_)(?:API_?KEY|TOKEN|SECRET|PASSWORD)(?:_|$)", k, re.I))
    entry = {"cli": "agy", "argv": argv, "cwd": os.getcwd(), "credentialEnv": secretish}
    if argv[:1] == ["--version"]:
        log(**entry)
        print(os.environ.get("FAKE_AGY_VERSION", "1.5.21"))
        return 0
    wanted = ["--input-format", "stream-json", "--output-format", "stream-json", "--mode", "accept-edits"]
    if argv[:6] != wanted or len(argv) not in (6, 8) or (len(argv) == 8 and argv[6] != "--model"):
        log(**entry)
        print(f"fake agy: unsupported arguments {argv}", file=sys.stderr)
        return 2
    lines = [line for line in sys.stdin.read().splitlines() if line.strip()]
    entry.update(files=sorted(os.listdir(os.getcwd())), stdinLines=len(lines))
    try:
        message = json.loads(lines[0]) if len(lines) == 1 else None
        content = message["message"]["content"] if message.get("event") == "user" \
            and message["message"]["role"] == "user" else None
    except (ValueError, KeyError, TypeError, AttributeError):
        content = None
    if not isinstance(content, str):
        log(**entry)
        emit({"event": "init", "conversation_id": str(uuid.uuid4()), "init": {"model": "gemini-4-neon-low"}})
        emit({"event": "result", "result": {"status": "ERROR", "response": "", "num_turns": 0,
                                            "error": "stream input message is missing the \"event\" field",
                                            "finished_reason": "error"}})
        return 1
    marker = re.search(r"\[\[fake:([a-z_]+)\]\]", content)
    mode = marker.group(1) if marker else os.environ.get("FAKE_CLI_MODE", "success")
    log(**entry, mode=mode, content=content)
    return Turn(argv, content, mode).run()


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

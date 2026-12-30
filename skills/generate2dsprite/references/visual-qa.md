# Visual QA Gate — 视觉模型质检门 (`visual_qa.py`)

`skills/generate2dsprite/scripts/visual_qa.py` sends sprite frames or contact
sheets to an OpenAI-compatible **vision** model and returns a strict JSON
verdict. It exists to cover the author's known blind spot: deterministic tools
(`sheet_qc.py`) measure drift, spill and timing, but **cannot judge hands and
faces**. This gate asks a vision model to do exactly that, then applies a
deterministic threshold rule on top so the model cannot silently pass a bad
frame.

> 中文摘要：`visual_qa.py` 把帧图或拼版图发给 OpenAI 兼容的视觉模型，检查
> 手/手指、面部结构、动作连贯性、肢体/道具完整性、帧间漂移，并输出严格 JSON
> 报告。模型只给建议分；是否放行由脚本按 `--threshold` 规则重新判定。
> 视觉模型是**辅助**，最终美术仍需人工复核。

Requirements: Python 3.10+, Pillow (stdlib otherwise; numpy not needed).
No live API calls happen in `--dry-run`.

## Quick start

```bash
# 1) Offline: show exactly what would be sent (no network, no key needed).
python skills/generate2dsprite/scripts/visual_qa.py assets/idle --action idle \
  --dry-run --json --report visual_qa_plan.json

# 2) Real QA against SiliconFlow Qwen2.5-VL (key in SILICONFLOW_API_KEY).
export SILICONFLOW_API_KEY=sk-...
python skills/generate2dsprite/scripts/visual_qa.py assets/idle --action idle \
  --provider siliconflow --fps 12 --expected-frames 8 \
  --report visual_qa_report.json

# 3) CI-friendly: JSON on stdout, non-zero exit on failure.
python skills/generate2dsprite/scripts/visual_qa.py assets/idle --action idle \
  --provider openai --json --report visual_qa_report.json

# 4) Auto-redraw failing frames, then re-run QA on the outputs.
python skills/generate2dsprite/scripts/visual_qa.py assets/idle --action idle \
  --redraw-cmd "python my_regenerator.py --frame {frame} --sheet {sheet} --action {action} --attempt {attempt}" \
  --max-redraws 1 --report visual_qa_report.json
```

Exit codes: `0` = gate pass | `1` = tool/config/transport error (no report
written) | `2` = QA failure (`--fail-on fail|uncertain`, default `fail`).

## Inputs

Positional `INPUT...` accepts any mix of:

- image files (`.png .jpg .jpeg .webp .bmp .gif .tif .tiff`),
- directories (scanned for images, natural sort; add `--recursive` for nested),
- glob patterns (`'assets/idle/frame_*.png'` — quote them in your shell).

Frames are ordered naturally (`frame_2` before `frame_10`). Sheet slicing:
`--rows R --cols C` treats each input image as an R×C grid and expands it into
R·C frames (`--layout auto` then uses a contact sheet per `--max-frames` batch).

Useful options:

| Option | Default | Meaning |
| --- | --- | --- |
| `--action TEXT` | `sprite animation` | Action label sent to the model and used in prompts/redraw. |
| `--fps N` | unset | Target playback rate; adds timing info to the report. |
| `--expected-frames N` | unset | Adds a `frame_count` check (pass/fail). |
| `--max-frames N` | `8` | Frames per request / per contact sheet (bounds cost + image size). |
| `--max-image-side N` | `1536` | Longest side in pixels of any rendered image. |
| `--cell-size N` | `512` | Preferred contact-sheet cell size (auto-shrunk to fit `--max-image-side`). |
| `--layout auto\|contact\|frames` | `auto` | `auto` = single frame image when 1 frame, else contact sheets. `frames` = one image per frame (best for hands/faces). |
| `--reference PATH` | unset | Approved reference still (identity/proportion anchor) sent with every request. |
| `--threshold F` | `0.7` | A frame fails when any score `< threshold` or an issue is high severity. |
| `--fail-on fail\|uncertain` | `fail` | Whether an `uncertain` overall verdict fails the gate (exit 2). |
| `--report PATH` | `visual_qa_report.json` | Report path (and interim report before redraws). |
| `--json` | off | Print the report (or plan) as one compact JSON line on stdout. |
| `--dry-run` | off | Write the request plan (`visual_qa_plan.json` by default when `--report` is unset, else `--report`) and make **zero** network calls. |
| `--redraw-cmd TEMPLATE` | unset | Command run per failing frame/sheet (see contract below). |
| `--max-redraws N` | `1` | Maximum redraw rounds (0 disables the hook even if a command is set). |
| `--timeout S`, `--retries N`, `--retry-backoff S` | `90`, `2`, `1.0` | HTTP timeout, retries for 429/5xx/network errors (exponential backoff; `Retry-After` respected up to 30 s). |

Packing is bounded by construction: at most `--max-frames` frames per request,
and every rendered image (contact sheet or fitted single frame) is at most
`--max-image-side` pixels on its longest side. Ten frames at defaults become
two requests (8 + 2), each ≤ 1536 px. Later batches carry the first batch as a
reference image to spot drift.

## Providers & keys

`--provider` selects a preset; `--base-url` and `--model` override endpoint and
model id; `--api-key-env NAME` reads the key from an arbitrary env var.

| Preset | Base URL | Default model | Key env var(s) |
| --- | --- | --- | --- |
| `openai` | `https://api.openai.com/v1` | `gpt-4o-mini` | `OPENAI_API_KEY` |
| `siliconflow` | `https://api.siliconflow.cn/v1` | `Qwen/Qwen2.5-VL-72B-Instruct` | `SILICONFLOW_API_KEY` |
| `zhipu` | `https://open.bigmodel.cn/api/paas/v4` | `glm-4.6v` | `ZHIPUAI_API_KEY`, then `ZHIPU_API_KEY` |
| `dashscope` | `https://dashscope.aliyuncs.com/compatible-mode/v1` | `qwen-vl-max` | `DASHSCOPE_API_KEY` |
| `openrouter` | `https://openrouter.ai/api/v1` | `qwen/qwen2.5-vl-72b-instruct` | `OPENROUTER_API_KEY` |
| `custom` | (none — pass `--base-url`) | (none — pass `--model`) | `VISUAL_QA_API_KEY` |

`--provider auto` (default) picks the first preset in table order that has a
key configured; with no key it falls back to `openai` (dry-run only warns).
`VISUAL_QA_PROVIDER` and `VISUAL_QA_MODEL` env vars override the preset choice
when the CLI flag is absent. `--auto` never invents a provider that has no
key: a real run without a key exits 1 with a clear message.

Resolution order: CLI flag → environment (`VISUAL_QA_PROVIDER`,
`VISUAL_QA_MODEL`, the key env vars) → user config → preset. Keys are **never**
printed, logged, or written to reports/plans/prompts; any accidental echo is
replaced with `***REDACTED***`. The redraw child process never receives
key-looking environment variables.

### Config file (optional fallback)

Path: `%APPDATA%\agent-sprite-forge\config.json` on Windows, or
`$XDG_CONFIG_HOME/agent-sprite-forge/config.json` (falling back to
`~/.config/agent-sprite-forge/config.json`) on macOS/Linux. Override with
`--config PATH`. Missing file is fine; malformed JSON, a non-object root or a
file larger than 64 KiB is a hard error (contents are never echoed).

```json
{
  "OPENAI_API_KEY": "sk-...",
  "ZHIPU_API_KEY": "sk-...",
  "VISUAL_QA_API_KEY": "sk-...",
  "vision": {
    "provider": "siliconflow",
    "base_url": "https://api.siliconflow.cn/v1",
    "model": "Qwen/Qwen2.5-VL-72B-Instruct",
    "models": {
      "siliconflow": "Qwen/Qwen2.5-VL-72B-Instruct",
      "zhipu": "glm-4.6v",
      "openai": "gpt-4o-mini",
      "dashscope": "qwen-vl-max",
      "openrouter": "qwen/qwen2.5-vl-72b-instruct"
    },
    "threshold": 0.7,
    "fail_on": "fail",
    "max_frames": 8,
    "max_image_side": 1536,
    "cell_size": 512,
    "layout": "auto",
    "image_detail": "auto",
    "timeout": 90,
    "retries": 2,
    "retry_backoff": 1.0,
    "max_redraws": 1,
    "redraw_timeout": 600,
    "temperature": 0.0,
    "max_tokens": 2400
  }
}
```

Keys may live either at the top level under their env-var names (shown above)
or in the environment; environment wins over the config file. `vision.api_key`
is intentionally not supported — use env vars or top-level key fields. Keep the
config file out of version control (it holds secrets). `models` also accepts
`"visual-qa"` / `"visual-qa-<provider>"` aliases; `model` is the last fallback.

## What is checked

The model receives a system prompt (rubric, allowed issue codes, required JSON)
plus the bounded image(s) and a user prompt naming the action, frame count,
fps, expected frames and which image is which. It is asked to return:

- `anatomy` — body/limb/prop structure, proportions, limb count, weapon/prop
  integrity and attachment;
- `hands` — finger count, thumb position, grip, palm/wrist attachment (the
  classic AI failure);
- `face` — eye count/symmetry, mouth, jaw, ears, expression continuity;
- `coherence` — pose matches the action, silhouette continuity, no
  frame-to-frame drift against the reference/contact sheet;
- issues with `code`, `severity` (`high|medium|low`), `detail`, and an optional
  `suggested_fix`.

Parsing is defensive: markdown code fences, prose before/after the JSON,
trailing commas, aliases (`hand`→`hands`, `head`→`face`, `pose`→`coherence`),
percent/0–10/0–100 scores, reordered or extra frame judgments, a `frames`
object keyed by index, and `result/review/data` wrappers are all tolerated.
Unparsable output, missing frames, or missing scores become `uncertain` frames
with a `missing_judgment` issue — never a crash and never a false pass.

### Deterministic rule on top of the model

Per frame: **fail** if any issue is high severity or any score is below
`--threshold`; **pass** only if all four scores are present, none is below
threshold and there is no high-severity issue; otherwise **uncertain**. The
final frame verdict is the stricter of model verdict and rule verdict. Overall
verdict = strictest of frame verdicts, per-dimension checks and the model's
reported overall; plus `frame_count` when `--expected-frames` is set. The gate
fails (`gate_pass: false`, exit `2`) when overall is `fail`, or when overall is
`uncertain` and `--fail-on uncertain`.

## Report schema (`--report`, default `visual_qa_report.json`)

Top-level keys (stable, versioned by `schema`):

```
schema            "generate2dsprite.visual_qa.v1"
tool              {name, version}
created_at        ISO-8601 UTC timestamp
mode              "qa" | "dry-run"
action, fps, expected_frames, timing
input_args, inputs, grid
provider          {name, model, base_url, endpoint, key_source}
settings          resolved options incl. threshold/fail_on/layout/redraw
frames[]          {frame, verdict, scores{anatomy,hands,face,coherence},
                   issues[{code,severity,detail}], suggested_fix,
                   model_verdict, source, cell, cell_index?}
checks[]          {id, status, threshold, min_score, frames_below,
                   issues, high_severity_issues, value?, expected?}
overall           {verdict, gate_pass, fail_on, threshold, exit_code,
                   counts{pass,fail,uncertain}, model_overall, model_summary}
requests[]        {index, round, frames, images[], endpoint, model, status,
                   http_status, attempts, raw, raw_truncated, warnings}
images[]          bounded image metadata (no base64): image_id, role, kind,
                   frames, source_paths, width, height, bytes, sha256, mime
redraw            null, or {enabled, command, max_rounds, attempts_used,
                   fixed, placeholders, rounds[]}
warnings[]        redacted, human-readable notes (retries, remapping, ...)
notProven[]       what this gate does NOT prove (see Limitations)
```

Example `frames[]` entry:

```json
{
  "frame": 1,
  "verdict": "fail",
  "scores": {"anatomy": 0.9, "hands": 0.4, "face": 0.9, "coherence": 0.9},
  "issues": [{"code": "extra_finger", "severity": "high", "detail": "Six fingers on the left hand."}],
  "suggested_fix": "Redraw frame 1 and fix extra_finger: Six fingers on the left hand.",
  "model_verdict": "pass",
  "source": "assets/idle/frame_01.png",
  "cell": null
}
```

The plan written by `--dry-run` (`visual_qa_plan.json` when `--report` is not
given) has `schema: "generate2dsprite.visual_qa.plan.v1"`, `mode: "dry-run"`,
`network_calls: 0`, and for every request the messages with image placeholders
(`image_ref`) plus a `request` preview. It never contains base64 or key values.

## Auto-redraw hook contract

When the gate fails and `--redraw-cmd` is set with `--max-redraws N > 0`, for
each failing frame (or each uncertain frame too when `--fail-on uncertain`) the
script renders the command template with these placeholders and runs it:

| Placeholder | Value |
| --- | --- |
| `{sheet}` | absolute path of the image file holding the failing frame (works even when `--rows/--cols` sliced one sheet into many frames) |
| `{frame}` | frame index (0-based); `-1` for a sheet-level failure with no failing frame |
| `{action}` | the `--action` label |
| `{report}` | absolute path of `--report` (an interim report is written before the child runs) |
| `{attempt}` | 1-based redraw attempt number |

Values are shell-quoted for your platform. The child runs through the shell in
the current working directory, inherits the environment **minus every
secret-looking variable** (all provider key vars, `*_TOKEN`, `*_SECRET`,
`*_PASSWORD`, etc.), and its stdout/stderr are captured (4 KiB kept) and
redacted. Timeout: `--redraw-timeout` (default 600 s).

How outputs are discovered (any of these, in order, from the child's stdout):

1. **In-place overwrite** of `{sheet}` (the script notices the file changed).
2. Printed **image paths**, one per line (relative paths resolve against the
   working directory). Non-existent or non-image paths are ignored with a note.
3. A JSON object/array printed on stdout: keys `outputs`, `output`, `images`,
   `image`, `sheet`, `frames`, `files`, `paths`, `artifacts`, or a `report`
   pointing at a JSON file with the same keys.

Rules: a frame-level target is replaced in order by its outputs (one output
replaces the frame; several replace it in place). A sheet-level target
(`{frame} = -1`, outputs all frames passed) with a single output for a sliced
sheet is re-sliced with the original `--rows/--cols`. If the command produces
no outputs and changes nothing, or only "outputs" the unchanged source files,
QA is **not** re-run (the round records `requalified: false` and a `note`).
Otherwise the script rebuilds the frame set, runs QA again, and records the
round in `redraw.rounds[]` (`targets`, `outputs`, `frame_mapping`,
`verdict_before`, `verdict_after`, `requalified`, ...). `redraw.fixed` is true
only if the gate passes after at least one redraw round. `--max-redraws 0`
disables the hook; the redraw section still appears with `enabled: false`.

## CI usage

```yaml
# Example GitHub Actions step (key in repository secrets).
- name: Visual QA gate
  env:
    OPENAI_API_KEY: ${{ secrets.OPENAI_API_KEY }}
  run: |
    python skills/generate2dsprite/scripts/visual_qa.py assets/idle \
      --action idle --expected-frames 8 --fps 12 \
      --provider openai --fail-on fail --json --report visual_qa_report.json
```

- exit `0` pass, `2` QA failure, `1` error (bad args, missing key, HTTP error).
  `if: always()` + upload `visual_qa_report.json` as an artifact for review.
- `--json` prints the report on stdout (last line if warnings exist); the
  report file is written atomically. `--dry-run` in CI validates config and
  prompt packing without spending money.
- Use `--fail-on uncertain` on release branches to force human review when the
  model is unsure; keep `--fail-on fail` for iterative generation.
- `--layout frames` gives the model one image per frame (best for hand/face
  inspection) at the cost of more image tokens; for >8 frames batch with
  `--max-frames` and keep a `--reference` still.

## Cost & network notes

- Each request carries at most `--max-frames` frames (8 by default) and images
  ≤ `--max-image-side` px (1536), so a 24-frame action is 3 requests at
  defaults. `--layout frames` sends one image per frame per request; lower
  `--max-frames`/`--cell-size` or use `--image-detail low` to cut tokens.
- Real runs cost provider tokens; `--dry-run` and fake/mocked endpoints cost
  nothing. Retries only fire for HTTP 429/5xx and network errors
  (`--retries`, default 2, exponential `--retry-backoff`).
- No response body is logged anywhere except a redacted `raw` excerpt (≤ 6000
  chars) in the report for auditability; keys inside it are redacted.

## Limitations / 限制

- **Vision models are advisory.** Scores and verdicts are probabilistic and can
  be confidently wrong; the deterministic threshold rule catches only what the
  model reports. **Human review is still required for final art** (hands, faces
  and identity in particular). Do not ship unreviewed AI art on a `pass` alone.
- 视觉模型是**辅助工具**，不是最终裁判；最终出图仍需美术/人工复核。报告中的
  `notProven` 字段明确列出了本门禁不证明的内容。
- The gate cannot measure pixel-level facts: alpha spill/halo, palette drift,
  onion-skin registration, loop seamlessness, exact timing or frame count
  beyond what `--expected-frames` checks — keep using `sheet_qc.py` for those.
- `--dry-run` proves config, packing, bounds and prompts only, not model quality.
- Network/model availability, billing and provider-side content filters are out
  of scope; HTTP errors exit `1` with no report (interim reports from earlier
  redraw rounds may exist). Transport uses the system proxy settings.
- The model's claimed `overall` can conflict with its per-frame judgments; the
  script always takes the strictest verdict, so conflicts fail safe.
- Report `raw` excerpts are truncated at 6000 chars; `--layout frames` can be
  expensive for long animations.

# Routes, providers and API keys

[README](../README.md) · English | [繁體中文](./zh-TW/routes-and-keys.md)

Every generated image or clip goes through `generate2dmedia/scripts/route_media.py`. It walks this order and names the route it used:

| Order | Route | Images | Video | Used when |
|---|---|---|---|---|
| 1 | **API**: a key you configured | OpenAI, Google Gemini, xAI, BytePlus Seedream, fal.ai (reference edits), SiliconFlow, Zhipu BigModel, DashScope Wanx, Volcengine Ark China | xAI, BytePlus Seedance, fal.ai (Kling v3, Veo 3.1, Luma, MiniMax, Wan, Vidu, LTX) | A key is configured. The key is your consent, so there is no per-call question |
| 2 | **Local CLI**: your own signed-in Codex, Antigravity or Grok | Codex `image_gen` (up to 8 references), then Antigravity's image generator (references as files; its JPEG is published as PNG), then Grok one-shot image or edit | Grok image-to-video in ACP mode (6 or 10 s) | No key, or every API route refused for an account reason (no key, auth, quota, rate limit). Uses your subscription quota, never an API key |
| 3 | **Code art** (`codeart2d`) | Code-drawn pixel sprites, vector art, FX, tiles | Rigged animation | The last resort: only when no route exists (`no-route`, exit 3) or when you ask for code-drawn art. Always disclosed as code-drawn |

`python "<generate2dmedia>/scripts/route_media.py" resolve --kind image` prints the route that would run, and `forge_doctor.py` lists which keys are configured (yes or no, never the key) and the resolved order. A moderation refusal, or an outcome that may have cost money, is never retried on another route.

## Supported providers

| Provider | Key variable | Images | Video | Pins the last frame | Notes |
|---|---|---|---|---|---|
| OpenAI | `OPENAI_API_KEY` | generate and edit, 16 references, native alpha | none | n/a | `gpt-image-2.5-sunburst` by default |
| Google Gemini | `GOOGLE_API_KEY` or `GEMINI_API_KEY` | generate and edit, 14 references | none | n/a | Pro model for hero masters; SynthID watermark |
| xAI | `XAI_API_KEY` | generate and edit, 5 references | 1–15 s, 480p–1080p | yes (1.5 at 480p or 720p), up to 4 keyframes | Lite model for drafts |
| BytePlus ModelArk | `ARK_API_KEY` | Seedream generate and edit, 10 references | Seedance, 4–15 s | yes | activate the models first; no real faces |
| fal.ai | `FAL_KEY` | reference edits (Nano Banana 2 and Pro, Seedream 5, GPT Image 2) | Kling v3, Veo 3.1, Luma Ray 3.2, MiniMax H3, Wan 3.0, Vidu Q3, LTX-2.5 | yes, on every curated model | Veo and LTX get the still padded to 16:9; the crop box is recorded |
| SiliconFlow | `SILICONFLOW_API_KEY` | Kolors generate and 1-reference edit; Qwen-Image generate; Qwen-Image-Edit up to 3 references | none | n/a | 1 h URLs; explicit AI watermark on by default |
| Zhipu BigModel | `ZHIPUAI_API_KEY` or `ZHIPU_API_KEY` | GLM-Image and CogView-4, text-to-image; 0 references | none | n/a | 30-day URLs; size rules per model; AI watermark on by default |
| DashScope Wanx | `DASHSCOPE_API_KEY` | Wan 2.6-t2i and Wanx 2.1-turbo, text-to-image; 0 references | none | n/a | async create and poll; Wan 2.6 size raised to its pixel range; 24 h URLs |
| Volcengine Ark (China) | `VOLCENGINE_ARK_API_KEY` or shared `ARK_API_KEY` | Seedream 5.5 / 5.0, generate and up to 10 references; native alpha on 5.5 | none | n/a | China endpoint and `doubao-*` ids; shares `ARK_API_KEY` with BytePlus unless `VOLCENGINE_ARK_API_KEY` is set |

Each model's limits are checked against [capabilities.json](../skills/generate2dmedia/references/capabilities.json) before anything is sent; a request the model cannot take is skipped with the reason or adapted with a note (for example a video length snapped to one the model renders). Every clip is published without audio. Details: [route-media.md](../skills/generate2dmedia/references/route-media.md), [api-usage.md](../skills/generate2dmedia/references/api-usage.md), [provider-survey.md](../skills/generate2dmedia/references/provider-survey.md), [cli-routes.md](../skills/generate2dmedia/references/cli-routes.md).

## Setting API keys

Each provider reads only its own key, from the environment or from one JSON file in your user configuration folder (never inside a project); the environment wins.

| System | Config file |
|---|---|
| Windows | `%APPDATA%\agent-sprite-forge\config.json` |
| macOS, Linux | `~/.config/agent-sprite-forge/config.json` (or `$XDG_CONFIG_HOME/agent-sprite-forge/config.json`) |

```json
{
  "OPENAI_API_KEY": "sk-...",
  "GEMINI_API_KEY": "...",
  "XAI_API_KEY": "xai-...",
  "ARK_API_KEY": "...",
  "FAL_KEY": "key-id:key-secret",
  "SILICONFLOW_API_KEY": "sk-...",
  "ZHIPUAI_API_KEY": "...",
  "DASHSCOPE_API_KEY": "sk-...",
  "VOLCENGINE_ARK_API_KEY": "...",
  "providers": {"order": {"image": ["gemini", "openai"], "video": ["byteplus"]}}
}
```

Every field is optional. `providers.order` puts your favourite providers first; `models` picks a model per provider and tier. Keys are read in-process only: never printed, logged, written, passed on a command line or handed to a child process, and a provider never uses another provider's key. On macOS and Linux keep the file private (`chmod 600`).

## Spend records

Every call, paid or local, is a line in `<project>/.forge/ledger.jsonl` with its estimate, the provider's job id and the artifact's sha256, and each output folder keeps a `job.json`. There is no cap unless you set one: `--budget-usd`, `--max-calls`, `FORGE_MAX_PAID_REQUESTS`, and `FORGE_SESSION_IMAGES` / `FORGE_SESSION_VIDEOS` for the local routes. `media_ledger.py summary` shows the totals.

## Antigravity CLI, as an image route and as the agent

Google's Antigravity CLI (`agy`) has an image generator built in, as the Codex CLI has. It is now a local image route, `antigravity-cli`: it runs on your own sign-in and your subscription quota, never on an API key. It makes images and reference edits (a master still, a fix by edit), not video. With no API key, images try Codex, then Antigravity, then Grok; `--route antigravity-cli` picks it by name. Install `agy` and open it once in your own terminal to sign in; `forge_doctor.py` then lists the route. Details: [cli-routes.md](../skills/generate2dmedia/references/cli-routes.md#antigravity-local-cli).

It can also do the whole job itself. With the skills [installed](./tools.md#install) and one request, Antigravity CLI planned, painted, cut out and checked a stone lantern on its own (18x48 pixels, 15 colours, hard edges) in about seven minutes, at the first try. That was one small thing on one Windows PC; its video still comes from Grok or an API key.

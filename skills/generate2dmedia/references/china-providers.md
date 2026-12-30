# China-accessible image providers

Four native image routes were added to `generate2dmedia` for owners who reach Chinese
vendors directly: SiliconFlow (硅基流动), Zhipu BigModel (智谱), Alibaba Cloud DashScope
Wanx (通义万相 / 百炼) and Volcengine Ark China (火山方舟). They sit behind the same
`route_media.py` / `generate_media.py` contract as the existing providers: capability
checks from [capabilities.json](capabilities.json), one request plan, a receipted job
and the shared spend ledger.

**Scope and honesty note.** Image generation is supported; **video is not** added for
these four providers (video routes remain xAI, BytePlus ModelArk and fal.ai). The
request/response mappings and model limits below were written from the vendors'
public documentation on 2026-12-27/29. **No live API call was made** while adding
them: tests mock the HTTP layer, so authentication, account model activation, exact
field acceptance and current pricing have not been exercised against the real
services. Treat the first real call as a smoke test (`--dry-run` first, then one small
image with `--max-calls 1`), and re-check the vendor docs before a large batch. The
capability records keep the existing provider-level `verifiedAt` "2026-10-06" and
model-level "2026-12-27" dates required by the schema tests; they mean "read from
documentation", not "proven by a live call".

## Keys, config and order

| Provider route | Environment / config variables (first set wins) | Get a key |
|---|---|---|
| `siliconflow` | `SILICONFLOW_API_KEY` | cloud.siliconflow.cn |
| `zhipu` | `ZHIPUAI_API_KEY`, then `ZHIPU_API_KEY` | open.bigmodel.cn |
| `dashscope` | `DASHSCOPE_API_KEY` | bailian.console.aliyun.com (Beijing-region key) |
| `volcengine` | `VOLCENGINE_ARK_API_KEY`, then `ARK_API_KEY` | console.volcengine.com/ark |

Keys are read in-process only, from the environment or the user config file
(`%APPDATA%\agent-sprite-forge\config.json`, or
`$XDG_CONFIG_HOME/agent-sprite-forge/config.json` / `~/.config/agent-sprite-forge/config.json`),
never from a project. They are never printed, logged, written to `job.json`, or
passed to child processes. The environment wins over the config file.

`ARK_API_KEY` is the **one deliberate shared variable**: it is the Volcengine Ark key
on both BytePlus ModelArk (international endpoint) and Volcengine Ark China. Setting
only `ARK_API_KEY` therefore marks both `byteplus` and `volcengine` as configured;
setting `VOLCENGINE_ARK_API_KEY` overrides the China route only and leaves BytePlus on
`ARK_API_KEY`. No other provider falls back to another provider's key.

```json
{
  "SILICONFLOW_API_KEY": "sk-...",
  "ZHIPUAI_API_KEY": "...",
  "DASHSCOPE_API_KEY": "sk-...",
  "VOLCENGINE_ARK_API_KEY": "...",
  "models": {
    "siliconflow-image": "Qwen/Qwen-Image",
    "siliconflow-image-hero": "Qwen/Qwen-Image",
    "zhipu-image": "glm-image",
    "zhipu-image-draft": "cogview-4",
    "dashscope-image-draft": "wanx2.1-t2i-turbo",
    "volcengine-image": "doubao-seedream-5-0-pro-260628",
    "volcengine-image-hero": "doubao-seedream-5-5-261028"
  },
  "providers": {"order": {"image": ["siliconflow", "volcengine"]}}
}
```

Model slots are `<provider>-image` (standard), `<provider>-image-draft` and
`<provider>-image-hero`. Explicit `--model <id>` overrides the tier, and `auto` only
tries routes that list that model. `providers.order` moves routes to the front for
images; the four new routes are image-only, so they never appear in video resolution.

Default auto order (after the five existing providers):
`api:siliconflow`, `api:zhipu`, `api:dashscope`, `api:volcengine`, then the local CLI
routes. A route whose key is missing, or that cannot take the request (references,
size, tier), is skipped with a reason. `byteplus` and `volcengine` are distinct routes
with distinct model ids and endpoints; choose one explicitly when both keys exist.

## Model defaults and endpoints

| Route | Base URL (capability record `apiBase`) | Draft | Standard | Hero | Other models |
|---|---|---|---|---|---|
| `siliconflow` | `https://api.siliconflow.cn/v1` | `Kwai-Kolors/Kolors` | `Kwai-Kolors/Kolors` | `Qwen/Qwen-Image` | `Qwen/Qwen-Image-Edit-2509`, `Qwen/Qwen-Image-Edit` |
| `zhipu` | `https://open.bigmodel.cn/api/paas/v4` | `cogview-4-250304` | `glm-image` | `glm-image` | `cogview-4` |
| `dashscope` | `https://dashscope.aliyuncs.com/api/v1` | `wanx2.1-t2i-turbo` | `wan2.6-t2i` | `wan2.6-t2i` | — |
| `volcengine` | `https://ark.cn-beijing.volces.com/api/v3` | `doubao-seedream-5-0-flash-260915` | `doubao-seedream-5-0-pro-260628` | `doubao-seedream-5-5-261028` | — |

All four routes require a listed model (`unknownModels: "none"`): an unlisted model
id is refused before any request. The full per-model records (sizes, references,
transparency, URL lifetime) are in `capabilities.json`; `media_providers.py list`
prints them.

## Request and response mapping

### SiliconFlow — `POST {apiBase}/images/generations`

Synchronous, OpenAI-compatible style. Headers: `Authorization: Bearer <key>`,
`Content-Type: application/json` plus the standard client headers. ASF does not send
SiliconFlow's optional `X-Enable-Watermark` header, so the vendor default applies:
the explicit "AI generated" watermark is **on** and result URLs expire after 1 hour.

```json
{
  "model": "Qwen/Qwen-Image",
  "prompt": "...",
  "image_size": "1328x1328",
  "seed": 7
}
```

- `model`, `prompt` are required; `--provider-option seed=7` adds `seed`.
- `image_size` is sent as `WIDTHxHEIGHT` when `--size` is a concrete size. It is
  omitted for `--size auto` and for the edit-only models `Qwen/Qwen-Image-Edit` and
  `Qwen/Qwen-Image-Edit-2509` (their capability records set `image_size: false`; a
  requested `--size` is ignored with a note because the vendor says the field is not
  supported there). Recommended presets are listed in each record; ASF checks only
  that a provided size has the `WxH` shape, so an unusual preset may still be
  rejected by the vendor.
- References are sent as `"images": [{"url": "<data URI>"}, ...]` (one up to three
  depending on the model). `Qwen/Qwen-Image` and the default Kolors model are
  text-capable; Kolors also takes one reference (edit); the two Edit models require
  at least one and cannot generate from text alone. Unsupported requests are refused
  before the POST.
- Response: `{"images":[{"url":"https://..."}],"timings":{...},"seed":...}`. ASF
  requires exactly one HTTPS URL and downloads it immediately. If the response has
  one item it becomes `generated.<ext>` from the actual bytes.
- Error mapping: insufficient balance/quota words → `quota`; content-policy /
  moderation words → `moderation`; API-key/unauthorized words → `auth`.

### Zhipu BigModel — `POST {apiBase}/images/generations`

Synchronous, text-to-image only (no reference input, no edit fields, no seed).
Headers: `Authorization: Bearer <key>`, JSON body. No `X-...` extras.

```json
{
  "model": "glm-image",
  "prompt": "...",
  "size": "1280x1280",
  "quality": "hd",
  "watermark_enabled": false
}
```

- `model`, `prompt` required; `size` sent when concrete; `quality` comes only from
  `--provider-option quality=hd|standard` (the generic `--quality` switch is refused
  because its values do not match Zhipu's). `glm-image` accepts only `hd`;
  `cogview-4` / `cogview-4-250304` accept `hd` and `standard`. ASF does not send
  `quality` unless asked, so the vendor default applies (GLM-Image `hd`).
- `glm-image` size rule: 1024–2048 px per side, multiples of 32, at most 4,194,304
  pixels; recommended 1280x1280, 1568x1056, 1056x1568, 1472x1088, 1088x1472,
  1728x960, 960x1728. CogView-4 rule: 512–2048 px per side, multiples of 16, at most
  2,097,152 pixels; recommended 1024x1024, 768x1344, 864x1152, 1344x768, 1152x864,
  1440x720, 720x1440. ASF enforces these rules before sending (`--size auto` omits
  the size and uses the vendor default).
- `watermark_enabled` is **not sent by default**, so Zhipu's default (on) applies.
  Pass `--provider-option watermark_enabled=false` only for an account that has
  signed the vendor's disclaimer allowing it. `--provider-option user_id=...` is
  passed through.
- Response: `{"created":...,"data":[{"url":"https://..."}],"content_filter":[...]}`.
  Exactly one HTTPS URL is required. A 200 response with no `data` but a non-empty
  `content_filter` is treated as a moderation refusal (`moderation`, not retried).
  Result URLs expire after 30 days.
- Error mapping: code `1113` / balance / quota / 余额 / 欠费 → `quota`; codes
  `1000`–`1004` / API-key / 令牌 words → `auth`; codes `1301`–`1305` / sensitive /
  审核 words → `moderation`; codes `1211`, `1214` / model-not-open words →
  `entitlement`.

### DashScope Wanx (Alibaba Bailian) — asynchronous task API

Create with `X-DashScope-Async: enable` (required by the vendor; without it the API
rejects the call as unsupported synchronous use), then poll `GET {apiBase}/tasks/{task_id}`
with the same Bearer key. `resume` on the saved `job.json` continues polling and
downloading without a second paid POST. Result URLs expire after 24 hours; per the
vendor docs an unfinished task is kept for 24 hours and an unknown/expired task id is
reported as `UNKNOWN`.

`wan2.6-t2i` (standard/hero) uses the newer protocol:

```json
POST https://dashscope.aliyuncs.com/api/v1/services/aigc/image-generation/generation
{
  "model": "wan2.6-t2i",
  "input": {"messages": [{"role": "user", "content": [{"text": "..."}]}]},
  "parameters": {"n": 1, "size": "1280*1280", "prompt_extend": true, "watermark": false, "seed": 7}
}
```

`wanx2.1-t2i-turbo` (draft) uses the older protocol and endpoint:

```json
POST https://dashscope.aliyuncs.com/api/v1/services/aigc/text2image/image-synthesis
{
  "model": "wanx2.1-t2i-turbo",
  "input": {"prompt": "...", "negative_prompt": "..."},
  "parameters": {"n": 1, "size": "1024*1024", "prompt_extend": true, "watermark": false, "seed": 7}
}
```

- ASF always sets `parameters.n = 1` (Wan 2.6 defaults to 4 otherwise) and treats
  `parameters.size`, `parameters.n`, `input.messages` / `input.prompt` as reserved;
  pass extra fields with `--provider-option`, nesting with dots:
  `parameters.seed=7`, `parameters.prompt_extend=false`, `parameters.watermark=false`;
  for the legacy model a negative prompt is `input.negative_prompt=...`. `--size auto`
  omits the size field.
- Sizes are sent as `WIDTH*HEIGHT` (asterisk, not `x`). Wan 2.6 accepts 1,638,400 to
  2,073,600 total pixels at 1:4 to 4:1; ASF proportionally raises or lowers a size
  outside that range with a note (for example the default 1024x1024 becomes
  1280x1280) and refuses an aspect ratio outside 1:4..4:1. Wanx 2.1 accepts the
  vendor's 512–1440 px range; ASF passes the concrete size through. Text-to-image
  only, no references.
- Create response: `{"request_id":"...","task_id":"...","status":"PENDING",...}`; the
  legacy protocol nests `task_id` under `output`. ASF stores the task id before the
  first poll.
- Poll response: `{"output":{"task_status":"PENDING|RUNNING|SUCCEEDED|FAILED|CANCELED|UNKNOWN",
  "results":[{"url":"https://..."}],"code":...,"message":...},"usage":{...}}`.
  `PENDING`/`RUNNING` stay pending; `SUCCEEDED` downloads the first HTTPS URL from
  `output.results[].url` (also defensively accepts `output.image`, `result.image` or
  chat-style `output.choices[].message.content[].image`); `FAILED`/`CANCELED` fail,
  `UNKNOWN`/`EXPIRED` mark the job expired; neither is regenerated automatically.
- Error mapping: `DataInspectionFailed` / IP-infringement / sensitive words →
  `moderation`; `Arrearage` / quota / balance / free-tier words → `quota`; throttle /
  rate-limit / flow-control words → `rate_limit`; `InvalidApiKey` / unauthorized /
  authentication words → `auth`; `ModelNotOpen` / access-denied / permission words →
  `entitlement`.
- Alibaba regions and API keys are not interchangeable; use a Beijing-region
  `DASHSCOPE_API_KEY` with the default Beijing base. A workspace-specific endpoint
  (`https://{workspace}.cn-beijing.maas.aliyuncs.com`) can be supplied through
  `--base-url` with `--allow-custom-base-url`; the adapter appends the same
  `/api/v1`-style paths relative to the given base, so pass a base ending in `/api/v1`
  (or the workspace equivalent that exposes those paths).

### Volcengine Ark China — `POST {apiBase}/images/generations`

The China sibling of BytePlus ModelArk: the same Seedream adapter is reused with the
`cn-beijing` base URL and `doubao-*` model ids. Headers: `Authorization: Bearer <key>`
(shared `ARK_API_KEY` or `VOLCENGINE_ARK_API_KEY`), JSON body.

```json
{
  "model": "doubao-seedream-5-0-pro-260628",
  "prompt": "...",
  "response_format": "b64_json",
  "output_format": "png",
  "watermark": false,
  "size": "1024x1024",
  "image": "data:image/png;base64,...",
  "seed": 7
}
```

- `response_format: b64_json`, `output_format: png` and `watermark: false` are always
  sent, as on BytePlus. `size` is `WIDTHxHEIGHT`; a size below the model's pixel
  minimum is raised proportionally (with a note; default 1024x1024 is already inside
  the 921,600-pixel minimum); a size above the maximum or an aspect outside 1:16..16:1
  is refused. `doubao-seedream-5-5-261028` allows up to 8,294,400 pixels; the 5.0
  models allow up to 4,624,220.
- Up to 10 references are sent as data URIs: one reference becomes `"image": "<uri>"`,
  several become `"image": ["<uri>", ...]`. Both 5.0 and 5.5 accept references
  (instruct-style editing, no mask). `--provider-option seed=7` (or other provider
  fields not reserved by the adapter) is passed through.
- `--transparent` is accepted on `doubao-seedream-5-5-261028`, which documents native
  RGBA output (ASF adds `"background": "transparent"`); the 5.0 models declare
  transparency only from an RGBA input image and are refused here with a note to key
  a flat backdrop instead. `--quality`, `--resolution` and `--aspect-ratio` are
  refused (Seedream takes `--size` only).
- Response: `{"model":"...","created":...,"data":[{"b64_json":"..."}],"usage":{...}}`.
  ASF decodes the first base64 image locally (it never needs to follow a result URL);
  the returned bytes determine the published extension. The vendor's URL-mode
  results expire after 24 hours; ASF requests base64 and never stores result URLs.
- Error mapping is the BytePlus ModelArk table (`byteplus_code`): authentication →
  `auth`; account overdue / quota / rate-limit codes as documented; `*SensitiveContentDetected*`
  → `moderation`; `ModelNotOpen` / `InvalidEndpointOrModel` / `AccessDenied` →
  `entitlement`; invalid parameters → `invalid_request`.
- BytePlus `dola-*` ids and Volcengine `doubao-*` ids are distinct: passing a BytePlus
  id to `--route volcengine` (or the reverse) is refused because the route only lists
  its own models.

## Pricing

All four vendors publish CNY list prices, but [prices.json](prices.json) currently has
**no verified USD row** for these providers, so `estimateUsd` is `null` and they are
reported as "unpriced". Consequence: `--budget-usd` refuses an unpriced request. Use
`--max-calls` (or `FORGE_MAX_PAID_REQUESTS`) to bound spend, or add a verified USD
row to `prices.json`. Reported vendor list prices at the time of writing (re-check
before relying on them): SiliconFlow `Qwen/Qwen-Image` ¥0.30 per image and
`Kwai-Kolors/Kolors` free; Zhipu, DashScope Wanx and Volcengine Seedream list CNY
per-image prices on their pricing pages (not transcribed here as USD estimates).

## Tests

`tests/test_media_domestic.py` covers all four adapters with mocked HTTP: key
precedence and shared `ARK_API_KEY`, tier defaults and config model slots, strict
unknown-model refusal, capability gating (text-only routes refusing references,
SiliconFlow edit-only models requiring references, Wan 2.6 size raising, Zhipu size
rules, Volcengine pixel ranges and native transparency), request bodies and headers,
response/download parsing, async DashScope create/poll/resume and failed/expired
tasks, Zhipu `content_filter` moderation withholding, and error-code mapping. No test
contacts a real endpoint. Existing provider, route, doctor and documentation tests
were updated for the expanded provider lists.

## Sources

- SiliconFlow: `https://docs.siliconflow.cn/docs/api/images-generations-post`,
  `https://www.siliconflow.cn/pricing`,
  `https://cloud.siliconflow.cn/models?types=to-image`
- Zhipu BigModel: `https://docs.bigmodel.cn/api-reference/模型-api/图像生成`,
  `https://docs.bigmodel.cn/cn/guide/models/image-generation/glm-image`
- DashScope Wanx: `https://www.alibabacloud.com/help/en/model-studio/text-to-image-v2-api-reference`,
  `https://help.aliyun.com/zh/model-studio/text-to-image-v2-api-reference`,
  `https://help.aliyun.com/zh/model-studio/image-model`
- Volcengine Ark: `https://docs.volcengine.com/docs/ark/image-generation-api?lang=zh`,
  `https://docs.volcengine.com/docs/ark/seedream-5-5?lang=zh`,
  `https://docs.volcengine.com/docs/ark/seedream-5-0-pro?lang=zh`,
  `https://docs.volcengine.com/docs/ark/model-list?lang=zh`

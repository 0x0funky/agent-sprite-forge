# ComfyUI 视频生成适配器（comfyui_adapter.py）

`comfyui_adapter.py` 是 generate2dmedia 的独立视频生成适配器：它把 ComfyUI 的 **API Format 工作流**
包装成与 `route_media.py video` / `cli_media.py video` 相同的 media CLI 协议（参数、单行 ASCII JSON 输出、
退出码 0/1/2/3/130）。

`sprite_set.py run` 会在下面任一情况下使用它：

- 用户配置文件的 `comfyui` 段已配置（或 `FORGE_COMFYUI_CONFIG` 指向一个配置文件）：不带 `--media-cli`
  的 `run` 默认就走 ComfyUI 适配器，排在 `route_media.py` 之前，即使同时配置了付费接口的密钥；
  摘要的 `media` 字段为 `generate2dmedia/comfyui_adapter.py`。想临时换回 `route_media.py`，用
  `--media-cli <skill-dir>/scripts/route_media.py`。
- 显式传入 `--media-cli <skill-dir>/scripts/comfyui_adapter.py`（`master_still.py --media-cli` 只支持这一种方式，
  它只生成图片，用不到视频适配器）。

没有配置 `comfyui` 时，`sprite_set.py run` 的行为与以前完全相同。ComfyUI 服务不可达时适配器退出 1，
该动作记为 `error`（下次 `run` 重试），不会转去使用其他生成路线。

模块划分（单一职责）：

| 文件 | 职责 |
|---|---|
| `scripts/comfyui_client.py` | HTTP/WebSocket 客户端：`/upload/image`、`/prompt`、`/history/{id}`、`/queue`、`/view`、`/system_stats`；只用标准库 |
| `scripts/comfyui_workflow.py` | 加载 API Format 工作流 JSON，按配置的 `bindings` 映射正/负提示词、Seed、时长、分辨率、首帧/尾帧、常量；不硬编码节点 ID |
| `scripts/comfyui_config.py` | 配置加载：本地/远程地址、工作流路径、bindings、profiles、负向提示词、超时、认证头 |
| `scripts/comfyui_adapter.py` | CLI 适配层：`video` / `resume` / `doctor` / `run-jobs`，任务记录、去重、超时、中断恢复 |

原有 `route_media.py`、`generate_media.py`、`cli_media.py`、`sprite_set.py`、`video2dsprite.py`、
`register_clip.py`、`finish_frames.py`、`engine_export.py` 的核心流程均未改动；只在 `media_ledger.py`
的 `ROUTES` 与 `media.schema.json` 的 route 枚举中登记了 `comfyui`（不计付费/quota）。

## 配置

配置写在用户配置文件（`~/.config/agent-sprite-forge/config.json`，Windows 为
`%APPDATA%\agent-sprite-forge\config.json`）的 `comfyui` 段；也可用 `--config FILE` 或环境变量
`FORGE_COMFYUI_CONFIG` 指定独立的 JSON 文件（内容可以是 `{"comfyui": {...}}` 或直接是 comfyui 段本身）。
`FORGE_COMFYUI_URL` / `FORGE_COMFYUI_WORKFLOW` 与命令行 `--url` / `--workflow` 可覆盖地址与工作流。

配置示例见 [`examples/comfyui/config.example.json`](../examples/comfyui/config.example.json)（通用）与
[`examples/comfyui/config.minimax_h3.json`](../examples/comfyui/config.minimax_h3.json)（本机 MiniMax H3）。

```json
{
  "comfyui": {
    "url": "http://127.0.0.1:8188",
    "workflow": "/abs/path/to/workflow.api.json",
    "label": "ComfyUI (MiniMax H3)",
    "negativePrompt": "",
    "timeout": 1800,
    "pollInterval": 2.0,
    "httpTimeout": 30,
    "token": "可选：Authorization: Bearer <token>（远程服务认证，绝不写入任何输出文件）",
    "bindings": {
      "prompt": [{"node": "6", "input": "text"}],
      "negative": [{"node": "7", "input": "text"}],
      "seed": [{"node": "3", "input": "seed"}],
      "duration": [{"node": "10", "input": "frames", "unit": "frames", "fps": 24,
                    "grid": {"step": 17, "offset": 5}, "type": "int"}],
      "first_frame": [{"node": "1", "input": "image"}],
      "last_frame": {"create": {"class_type": "LoadImage", "inputs": {"image": ""}, "id": "forge-last-frame"},
                     "targets": [{"node": "11", "input": "end_image"}]},
      "resolution": {"mode": "width_height", "multiple": 32,
                     "width": {"node": "12", "input": "width"}, "height": {"node": "12", "input": "height"}},
      "constants": [{"node": "4", "input": "steps", "value": 20}],
      "output": {"node": "9"}
    },
    "profiles": {
      "draft": {"workflow": "/abs/path/to/workflow-draft.api.json"}
    }
  }
}
```

字段说明：

| 字段 | 说明 |
|---|---|
| `url` | 本地（`http://127.0.0.1:8188`、局域网）或远程（`https://gpu.example.com/comfy`）ComfyUI 地址；不带用户名密码、查询串；重定向一律拒绝，认证头不会被转发 |
| `workflow` | ComfyUI `Save (API Format)` 导出的工作流 JSON；UI Format（含 `nodes`/`links`）会被明确拒绝。相对路径按配置文件所在目录解析 |
| `bindings.prompt` / `negative` | 一个或多个 `{node, input}`；所有节点都写入同一段文本。`negative` 可省略（结果 notes 说明负向提示词未发送） |
| `bindings.seed` | 未给 `--seed` 时每次随机生成并写入报告（避免 ComfyUI 节点缓存返回同一结果）；节点原值是字符串则写字符串 |
| `bindings.duration` | `unit`: `seconds` 直接写秒；`frames` 写 `round(秒 × fps)`。可加 `grid: {step, offset}` 向上对齐到 `offset + k*step`（如 H3 的 17k+5）。`type`: `int`/`float` |
| `bindings.first_frame` | 首帧图片的输入字段（上传后的文件名）；支持 `{"create": {...}, "targets": [...]}` 形式 |
| `bindings.last_frame` | 可选尾帧。用 `create` 克隆一个图片节点（可指定 `id`）并连接到 `targets` 中的可选输入（如 `last_frame`）；未提供 `--last-frame` 时不创建节点、不连接 |
| `bindings.resolution` | `mode: width_height`：按参考图宽高比与档位（480p/720p/1080p 长边 480/720/1080）计算宽高并对齐 `multiple`；`mode: aspect_megapixels`：写 `aspect_ratio`（按 `options` 映射到节点选项，如 `1:1 (Square)`）与 `megapixels`（按 `table` 映射档位，未给出表时按像素数反推）。尺寸报告与 ComfyUI `ResolutionSelector` 算法一致 |
| `bindings.constants` | 固定值覆盖（如步数、开关节点）；也可在命令行用 `--provider-option constants.<node>.<input>=<value>` 临时覆盖 |
| `bindings.output` | 结果节点 ID（优先从它的输出中取视频）；省略时按节点类型与视频扩展名自动选择 |
| `profiles` | 预设覆盖：`--model <名字>` 选择，可替换 `workflow` / `url` / `bindings` 等字段 |
| `token` / `auth` | 只放在内存中的请求头（`Authorization: Bearer ...` 或 `{"header": ..., "value": ...}`），不会写入 `job.json`、ledger、日志或 stderr |

## 命令

```bash
# 检查配置、工作流映射与服务器可达性（只读）
python "<skill-dir>/scripts/comfyui_adapter.py" doctor --config comfyui-config.json --json

# 提交一个视频任务（无需 --execute：本地/自建 ComfyUI 不按次计费）
python "<skill-dir>/scripts/comfyui_adapter.py" video --config comfyui-config.json \
  --prompt-file prompts/idle.txt --reference art/input.png [--last-frame art/input.png] \
  [--negative-prompt-file negative.txt] --duration 5 --resolution 480p [--seed 12345] \
  --out-dir out/idle

# 先看映射计划，不发送、不写文件
python "<skill-dir>/scripts/comfyui_adapter.py" video ... --dry-run

# 超时/被中断的任务：只等待并下载，绝不会重新提交（也可用 resume --job）
python "<skill-dir>/scripts/comfyui_adapter.py" resume --job out/idle/job.json --timeout 600

# 批量动作：jobs.json 是 [{id, prompt_file, reference, last_frame, duration, resolution, seed, out_dir, ...}]
python "<skill-dir>/scripts/comfyui_adapter.py" run-jobs jobs.json [--execute]

# 与 sprite_set.py 结合：comfyui 段写在用户配置文件里时不需要任何额外参数
python "<skill-dir>/../video2dsprite/scripts/sprite_set.py" run --plan sets/hero/set_plan.json --timeout 1200

# 配置放在独立文件里：用环境变量指过去（同样不需要 --media-cli）
FORGE_COMFYUI_CONFIG=/path/comfyui-config.json \
  python "<skill-dir>/../video2dsprite/scripts/sprite_set.py" run --plan sets/hero/set_plan.json

# 显式指定（任何时候都有效，优先于默认选择）
python "<skill-dir>/../video2dsprite/scripts/sprite_set.py" run --plan sets/hero/set_plan.json \
  --media-cli "<skill-dir>/scripts/comfyui_adapter.py"
```

### 与 route_media 兼容的参数与退出码

- 接受 `--prompt-file`、`--reference`、`--last-frame`、`--duration`（1..15 秒）、`--resolution`
  （`480p`/`720p`/`1080p`）、`--out-dir`、`--project-dir`、`--purpose`、`--timeout`、`--provider-option`、
  `--model`（此处为 profile 名）以及兼容参数 `--route`（只接受 `comfyui`/`auto`）、`--tier`、`--budget-usd`、
  `--max-calls`、`--keyframe`（工作流无关键帧绑定时记 note 说明未发送）、`--allow-duplicate`、`--dry-run`。
- 成功：单行 ASCII JSON，前五个键与 `route_media` 一致：
  `{"status":"ok","route":"comfyui","artifact":"<out-dir>/generated.mp4","sha256":...,"estimateUsd":0.0,...}`
  另含 `kind`、`label`、`model`、`job`、`lastFrameUsed`、`durationRequested`、`durationUsed`、`seed`、
  `promptId`、`size`，需要时带 `notes` / `reused` / `reusedFrom`。
- 失败：`error: comfyui: <code>: <message>`，退出 1；用法错误退出 2；
  未配置 ComfyUI（或配置不完整）：`{"status":"no-route","fallback":"codeart2d",...}`，退出 3
  （`sprite_set.py` 据此进入等待片段的流程）；Ctrl+C 退出 130。

## 任务记录、去重与中断恢复

每个任务目录（`--out-dir`）包含：`prompt.txt`、可选 `negative.txt`、`job.json`（media `job_v2` 契约，
`route: "comfyui"`）、`workflow.json`（映射后的完整提交工作流）、`generated.mp4`（已去音轨，
与 `route_media` 一致）与 `provider-download.mp4`（原始下载，仅在去音轨改变了字节时保留）。

- **去重**：请求指纹 = 服务地址（不含凭据）+ 工作流 sha256 + 时长/分辨率/固定 seed/负向提示词哈希 +
  提示词哈希 + 首帧/尾帧字节 sha256。同指纹已有 `done`/`pending`/`pending_timeout`/`interrupted` 任务时，
  换 `--out-dir` 重跑会复用既有结果（`reused: true`）或继续等待该 prompt_id，**不会再次提交**；
  只有 `--allow-duplicate` 才提交新的生成任务。终态失败的同指纹任务需要 `--allow-duplicate` 或新的请求参数。
- **任务超时**：等待超过 `--timeout` 后 `job.json` 记为 `pending_timeout`（ComfyUI 端任务继续运行），
  之后用 `resume --job` 或原命令原 `--out-dir` 继续等待下载，不会重复提交。
- **与 sprite_set 配合的中断恢复**：`sprite_set.py run` 重跑前会把未记录的 `media` 目录改名为
  `media.orphan-N` 再调用媒体 CLI。适配器发现同级目录中存在同指纹的 `*.orphan-N`（状态为
  `done`/`pending`/`pending_timeout`/`interrupted`）时，不重新提交：任务已完成则把视频取回到新的
  `media`，仍在运行则继续等待原 `prompt_id`，随后把旧目录改名为 `*.orphan-N.used`。
- **提交前持久化**：上传并生成 `prompt_id` 后先写入 `job.json` 与账本 `reserved` 行，再发 `POST /prompt`，
  因此进程中断后仅凭 `job.json` 即可恢复。账本行状态流转 `reserved` → `done`/`failed`/`not_sent`，
  `done` 行带 ComfyUI 的 `prompt_id`（`jobId`）与产物 `sha256`。
- **状态获取**：默认 `--poll-mode auto`：先做一次短时 WebSocket `/ws` 监听（标准库实现，无第三方依赖），
  连接失败或不支持的服务器自动回退 `/history/{prompt_id}` 轮询；`--poll-mode poll` 只用 HTTP 轮询；
  `--poll-mode ws` 在 WebSocket 不可用时明确报错。

## 保留的原项目功能

`comfyui_adapter.py` 只负责生成视频；`sprite_set.py run --media-cli` 后续的步骤全部保持不变：
`video2dsprite.py process` 解帧与背景移除（chroma soft matte）、`sprite_set.py` 数值质量门、`register_clip.py`
锚点对齐、`gait_loop.py` / `retime.py` 动作重定时、`finish_frames.py` 颜色锁定与 HD/pixel/hibit 成品、
`engine_export.py` 资产导出与校验。


## 实测记录（MiniMax H3，2027-01-02）

同一张角色图（仓库自带的 `ranger/ref.png`）、同一个 idle 动作、同样的提示词与参数（5 s、480p、钉尾帧），
只换工作流，各跑了一次：

| 工作流 | 生成耗时 | 片段表现 | `sprite_set.py run` 结果 |
|---|---|---|---|
| 20 步正式工作流（`minimax_h3_i2v.api.json`） | 约 2.5 分钟 | 背景全程保持纯品红，角色大小与位置稳定 | 一次通过全部质量门，完成抠像、对齐、颜色锁定、重定时与导出（`verify: pass`） |
| 8 步 turbo 测试工作流（`minimax_h3_i2v.test.api.json`） | 约 2 分钟 | 模型在第 2–10 帧把品红背景改画成青绿色，结尾附近出现红绿色块 | 未通过 `background`、`area`、`edge`、`colour`，并连带判失败 `zoom`、`feet` |

因此示例配置默认使用 20 步工作流，8 步 turbo 仅保留为 `h3-turbo` profile（适合快速测通链路，不适合出片）。
`MiniMaxH3ImageToVideo` 节点没有负向提示词输入，配置里的负向提示词对它不生效。

以上每种工作流只跑了一次，不能据此断定 8 步工作流一定失败或 20 步一定成功；换角色或动作后仍需看评审图，
并按 `sprite_set.py` 的流程执行 `review`、`accept` 或 `retake`。

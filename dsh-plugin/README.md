# Agent Sprite Forge · DeepSeek Harness 插件

把 Agent Sprite Forge（ASF）的 5 个 2D 游戏美术技能和出图/出视频能力封装成 DSH 插件（bundle）：让 DeepSeek 模型当"美术导演"，在 DSH 里用自然语言完成角色母版、精灵表、2D 地图、视频转精灵动画，出图走本机已配置的图像 API。

> 适用：DeepSeek Harness ≥ 0.4.0-rc.1（已在 0.4.x 桌面版实测：Windows + 内置 Python 运行时）。
> 本插件不内置任何 API Key，也不随包分发密钥；密钥只从环境变量或用户配置目录读取。

## 1. 包含内容

| 类型 | 名称 | 说明 |
|---|---|---|
| Skill | `generate2dsprite` | 角色/怪物/道具/图标/特效母版、精灵表、切帧、调色板、引擎导出；含**中文提示词模板库**、**批量 NPC 变体**与**视觉 QA** 入口 |
| Skill | `video2dsprite` | 从一张已确认的角色母版生成整套动作视频，再抠像、注册、循环、打包 |
| Skill | `generate2dmap` | 俯视/横版 2D 地图、瓦片、道具包、视差背景，导出 Tiled / Godot 4 / LDtk |
| Skill | `generate2dmedia` | 图像/视频路由层：`route_media.py` 统一入口，走 API 或本机 CLI |
| Skill | `codeart2d` | 纯代码绘制像素/矢量/骨骼动画（仅在用户明确要求或 `route_media.py` 返回 `no-route` 时使用） |
| Tool | `asf_doctor` | 探测 Python 解释器与依赖（Pillow/numpy/scipy/resvg_py）、已配置的厂商密钥（只显示是/否）、当前可走的图像/视频路由 |
| Tool | `asf_media` | 调用 `route_media.py` 生成一张图或一段视频，写入 `<project>/.forge/`，返回 route/artifact/sha256/estimateUsd |
| Bundle patch | `cordis.patch.yml` | 只向组合插入本插件一行；不覆盖 DSH 的其它 skill 提供者 |

5 个 SKILL.md 是原仓 `skills/` 的打包副本，随插件一起安装。升级原仓脚本后，在仓库根目录运行 `python tools/sync_dsh_plugin.py --write` 重新同步 `dsh-plugin/skills/`；`python tools/sync_dsh_plugin.py --check` 与测试 `tests/test_dsh_plugin_bundle.py` 会在副本漂移时报错。

## 2. 安装

### 2.1 通过 DSH 插件管理器（推荐）

在 DSH 会话里安装本地路径：

```
plugin_manager({ action: "install_bundle", target: "<仓库目录>/dsh-plugin" })
```

或在 DSH 的 设置 → 插件 中安装本地插件（bundle）并启用 `agent-sprite-forge-dsh`。安装后：

1. 重启会话（或新开会话）让 `asf_doctor` / `asf_media` 工具出现；
2. 技能目录里会多出 5 个 ASF 技能（`generate2dsprite` 等），模型可自动触发或由用户点名；
3. 在对话框里说“给一个修仙剑客体型做 8 方向行走精灵表”，DeepSeek 会加载 `generate2dsprite` 并按流程调用 `asf_doctor`、出图、切帧、QA。

**改了插件源码后**（例如重新同步了 skills 或改了 `index.js`），在 DSH 里重新加载插件文件：

```
plugin_manager({ action: "set_plugin", target: "include:agent-sprite-forge", enabled: true })
```

### 2.2 目录结构

```
dsh-plugin/
├─ package.json           # bundle 清单：dsh.bundle.patch → cordis.patch.yml
├─ cordis.patch.yml       # 向 Cordis 组合插入 agent-sprite-forge 行
├─ index.js               # 注册 asf_doctor / asf_media，挂载 skill provider
├─ skill-provider.js      # 从 ./skills/*/SKILL.md 读取技能并提供给 ctx.skills
├─ icon.svg               # 插件图标
├─ locale/{en,zh}.json    # 插件列表页的中英文描述
└─ skills/                # 5 个 ASF skill 的完整副本（脚本 + references + schemas）
```

### 2.3 为什么用独立的 skill provider

DSH 桌面版会把本机视为 agent 唯一可用的机器（`hostIsOnlyMachine`）。DSH 内置的 `skill-filesystem` 在这种模式下只扫描项目目录与用户目录，**不会**扫描插件自带的 `skills/`，且本插件不应覆盖用户其它技能来源。因此插件通过 `ctx.skills.registerProvider()` 直接提供这些技能：

- 每个候选技能的 `resourceBase` 指向插件内绝对路径，并带上当前 `options.host`，满足 DSH 对本机技能的可用性校验；
- rank 300，低于项目/用户技能，高于内置 bundled 技能，用户可用同名技能覆盖；
- 技能名、描述与正文都实时读取 `SKILL.md` 文件，改文档不必改 JS；
- `index.js` 用 `ctx.inject(['skills'], ...)` 可选注入，缺少 skills 服务时工具仍可用；
- 插件不修改、不替换 DSH 自带的 `skill-filesystem`。

## 3. Python 运行环境

ASF 技能脚本需要 **Python 3.10+**（实测 3.12），必需 Pillow，推荐 numpy、scipy、resvg_py（`requirements.txt`）。

```powershell
# 在仓库根目录（或任意被插件探测到的父目录）创建虚拟环境
python -m venv .asf-venv
.asf-venv\Scripts\python.exe -m pip install -r requirements.txt
```

`asf_doctor` / `asf_media` 自动选择解释器的顺序（可用 `asf_doctor` 查看实际结果）：

1. `asf_doctor` 的 `python` 参数（或插件 config 的 `python`、环境变量 `ASF_PYTHON`）——显式指定则只用它，不会静默回退；
2. 插件目录及往上 4 层内的 `.asf-venv` / `.venv` / `venv`（当前仓库的 `.asf-venv` 即在此列）；
3. 环境变量 `VIRTUAL_ENV` 指向的解释器；
4. DSH 内置 Python 运行时（缺 Pillow 时不会选中）；
5. `PATH` 上的 `python` / `python3`。

选中的解释器必须能 `import PIL`；`numpy`、`scipy`、`resvg_py` 缺失会在 `asf_doctor` 的 `missing_optional` 里提示。`route_media.py` 在非 Windows 上也会优先使用 `python3`（Linux/macOS 请把虚拟环境建在仓库根目录）。

若本机 Python 环境缺失 Pillow，也可直接让插件改用 DSH 内置解释器（需自行安装依赖）：

```
plugin_manager 安装时插件 config 可传 {"python": "<解释器路径>"}
或设置环境变量 ASF_PYTHON=<解释器路径>
```

## 4. 出图：国内图像模型 + 海外模型

`asf_media` 与 `route_media.py` 共用一个厂商/路由层，当前支持：

| 类别 | 路由 ID | 环境变量（任一即可） | 能力 |
|---|---|---|---|
| 海外 | `openai` | `OPENAI_API_KEY` | 图像生成/编辑 |
| 海外 | `gemini` | `GOOGLE_API_KEY` / `GEMINI_API_KEY` | 图像生成/编辑 |
| 海外 | `xai` | `XAI_API_KEY` | 图像 + 视频 |
| 海外 | `fal` | `FAL_KEY` | 图像 + 视频（fal 端点） |
| 海外 | `byteplus` | `ARK_API_KEY` | 图像 + 视频（BytePlus ModelArk） |
| 国内 | `siliconflow`（硅基流动） | `SILICONFLOW_API_KEY` | 图像（Kolors、Qwen-Image、Qwen-Image-Edit） |
| 国内 | `zhipu`（智谱 BigModel） | `ZHIPUAI_API_KEY` / `ZHIPU_API_KEY` | 图像（CogView-4、GLM-Image） |
| 国内 | `dashscope`（阿里云百炼） | `DASHSCOPE_API_KEY` | 图像（通义万相 wan2.6-t2i / wanx2.1） |
| 国内 | `volcengine`（火山方舟） | `VOLCENGINE_ARK_API_KEY` / `ARK_API_KEY` | 图像（豆包 Seedream 5.0/5.5，即梦同源模型） |

> `volcengine` 与 `byteplus` 都读 `ARK_API_KEY` 时：若同时配置，请用 `route: "api:volcengine"` / `api:byteplus` 显式指定，或在 `providers.order` 里调整优先级；`volcengine` 默认使用国内方舟域名 `ark.cn-beijing.volces.com`，`byteplus` 使用海外域名。各厂商的默认模型、`--route` 名称、额度与限制见 `skills/generate2dmedia/references/route-media.md`。

### 4.1 密钥放哪

- **环境变量**：在上表对应变量名里设置（推荐在系统环境变量或 DSH 启动环境里设置）。
- **用户配置文件**（不放进项目目录，环境变量优先）：

  | 系统 | 路径 |
  |---|---|
  | Windows | `%APPDATA%\agent-sprite-forge\config.json` |
  | macOS / Linux | `$XDG_CONFIG_HOME/agent-sprite-forge/config.json`，默认 `~/.config/agent-sprite-forge/config.json` |

  ```json
  {
    "SILICONFLOW_API_KEY": "sk-...",
    "DASHSCOPE_API_KEY": "sk-...",
    "ZHIPUAI_API_KEY": "...",
    "VOLCENGINE_ARK_API_KEY": "...",
    "models": {"siliconflow-image": "Qwen/Qwen-Image"},
    "providers": {"order": {"image": ["siliconflow", "zhipu", "dashscope", "volcengine"], "video": ["xai", "byteplus", "fal"]}}
  }
  ```

  所有字段可选。`models` 槽位为 `<provider>-image` / `<provider>-video`（standard 档）及 `-draft` / `-hero` 后缀；`providers.order` 决定 `auto` 路由的尝试顺序。

密钥只在子进程内读取，不打印、不落盘、不传给重画子进程；`asf_doctor` 只列出 `configured: true/false` 与缺失原因。

### 4.2 用法示例

在 DSH 对话里直接用自然语言即可，例如：

- “用硅基流动的 Qwen-Image 给一个 Q 版炼丹炉童子画一张 1024×1024 母版，品红底。”
- “走火山方舟 Seedream 出一张 16:9 的赛博国潮主视觉。”
- “先用 `asf_doctor` 看看本机现在能走哪条出图路由。”

或让模型调用工具：

```
asf_media({
  kind: "image",
  prompt: "……中文提示词……",
  size: "1024x1024",
  route: "api:siliconflow",     // 可省略走 auto
  purpose: "hero idle master still",
  dry_run: true                 // 先看计划与估价，不花钱
})
```

- 产物与账本写入 `<project_dir>/.forge/media/<kind>-<时间戳>/`（含 `generated.png`、`job.json`、`prompt.txt` 与 `.forge/` 账本）；`out_dir` 必须不存在。
- 没有可用密钥时：`asf_media` 返回 `status: "no-route"` / 退出码 3，并提示配置密钥；图像可回退到 `codeart2d`（纯代码绘制，质量与风格不同，需向用户披露“代码绘制，无图像模型”）。
- 视频生成当前仍走 `xai`、`byteplus`、`fal` 与本地 Grok CLI；国内四家厂商暂只支持图像，`video` 路由会自动跳过它们（以 `resolve` 输出为准）。

## 5. 本次增强功能入口

### 5.1 中文提示词模板库（修仙 / 国风 / 武侠等）

- 数据：`skills/generate2dsprite/references/zh-templates.json`（**30 个模板**，8 个题材：修仙/仙侠、武侠/江湖、国风/古风、三国、志怪/山海、赛博国潮、田园/经营、放置卡牌；用途含 sheet/still/map/portrait/video）。
- 文档：`skills/generate2dsprite/references/zh-prompt-templates.md`。
- 命令：`python "<skill-dir>/scripts/zh_templates.py" genres | list --genre 修仙 --use sheet | show <id> | render <id> --set "subject=…" --set "action=…" --style "水墨写意风" --output run/prompt.txt`。
- 只产出提示词文本，不调用模型、不改资产；`--output` 写 UTF-8 无 BOM 文件，可直接交给 `route_media.py --prompt-file`。

### 5.2 批量 NPC 变体（一套骨架 → 多个村民/敌人）

- 工具：`skills/generate2dsprite/scripts/batch_variants.py`（对已有帧/精灵表按预设做调色 LUT 换色，**不改变轮廓、姿势与像素网格**）。
- 预设（`--list-presets`）：villager、guard、cultivator、enemy、merchant 等，数据在 `references/npc-presets.json`；也支持自定义 cast JSON（`generate2dsprite.npc_cast.v1`）。
- 示例：`python "<skill-dir>/scripts/batch_variants.py" --frames frames/idle --preset villager --count 6 --out out/npc-idle`；产物含变体帧、对照表、manifest 与重出提示词。
- 需要“换造型/换服装设计”而非仅换色时，走 `generate2dsprite` 正常母版/重绘流程，本工具只保证配色派生与一致性。

### 5.3 视觉 QA 自动检查（手/脸/结构 + 重画钩子）

- 工具：`skills/generate2dsprite/scripts/visual_qa.py`（`generate2dsprite.visual_qa.v1` 报告）。
- 把帧集/精灵表的联系表发给 OpenAI 兼容的视觉模型，逐帧给出 `pass/fail/uncertain` 与 anatomy / hands / face / coherence 分数、问题代码和修改建议；输出确定性 JSON 报告与门禁退出码（0 通过、2 不通过、1 错误）。
- 内置厂商预设：`openai`、`siliconflow`、`zhipu`、`dashscope`、`openrouter`、`custom`（`--base-url --model --api-key-env`）；密钥同样来自环境变量或 `agent-sprite-forge/config.json`（视觉模型可用 `SILICONFLOW_API_KEY` 等，或单独的 `VISUAL_QA_API_KEY`）。
- 重画：`--redraw-cmd "<命令>" --max-redraws N`，占位符 `{sheet} {frame} {action} {report} {attempt}`；命令可原地覆盖 `{sheet}` 或打印新图路径，QA 会再跑一轮。只对失败帧/整表失败重画。
- 定位：数值 QC（`sheet_qc.py`）管几何/漂移，视觉 QA 补手脸与结构判断；**它是建议性门禁，不能替代人眼终审**，报告里会保留模型原始判断与不确定项。
- 示例：`python "<skill-dir>/scripts/visual_qa.py" frames/ --action run --fps 12 --rows 2 --cols 4 --provider siliconflow --report qa/visual_qa.json --fail-on uncertain`。

## 6. 常见问题

- **`skill "generate2dsprite" is unknown or no longer available`**：插件已安装但技能未加载。确认 `plugin_manager list_plugins` 中 `include:agent-sprite-forge` 为 `active`，然后执行 `plugin_manager({action:"set_plugin", target:"include:agent-sprite-forge", enabled:true})` 重载插件，再新开一轮对话。
- **`asf_doctor` 显示 `ok: false` 且 `python_candidates` 里没有可用解释器**：按第 3 节创建 `.asf-venv` 并安装依赖；或设置 `ASF_PYTHON`。
- **`no-route` / `fallback: codeart2d`**：没有配置任何出图密钥，或本机没有已登录的 Codex/Antigravity/Grok CLI。配置第 4 节任一密钥即可；无密钥时只能走代码绘制或用户提供的现成素材。
- **图片风格不对 / 不像**：优先在 `generate2dsprite` 流程里用 `master_still.py edit` 修正母版（一次只改一处），或代入 `--identity-ref` / `--style-ref`；不要靠反复随机重抽。
- **换机器 / 分享插件**：`dsh-plugin/` 是自包含目录（含 skills 副本）；把整个目录拷走再 `install_bundle` 即可，密钥与虚拟环境不随包携带。

## 7. 测试

- 仓库根目录：`.asf-venv\Scripts\python.exe -m pytest -q`（现有 110 个 Python 测试文件，含本次新增的国内厂商、批量变体、视觉 QA、中文模板和 DSH 插件包测试）；`tests/test_dsh_plugin_bundle.py` 会运行 `tools/sync_dsh_plugin.py --check`，保证 `dsh-plugin/skills/` 与 `skills/` 不漂移。
- 插件技能提供者：用 DSH 自带的 Node（Electron 运行时）跑 `node --test tests/js/dsh-skill-provider.test.mjs`，或直接在 DSH 会话里点 `generate2dsprite` 验证。
- 插件工具：在 DSH 中调用 `asf_doctor`；`asf_media(..., dry_run: true)` 可在不花钱的情况下验证路由选择。

## 8. 许可与归属

插件沿用原仓许可证；技能内容与脚本来自 [Agent Sprite Forge](../README.md)。本插件仅做 DSH 封装与本次增强，不修改原仓的原创声明与第三方归属（见仓库根目录 `LICENSE`、`THIRD_PARTY_NOTICES.md`）。

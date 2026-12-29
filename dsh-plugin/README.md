# Agent Sprite Forge · DeepSeek Harness 插件

把 Agent Sprite Forge（ASF）的 5 个 2D 游戏美术技能和出图/出视频能力封装成 DeepSeek Harness（DSH）插件（bundle）：让 DeepSeek 模型当"美术导演"，在 DSH 里用自然语言完成角色母版、精灵表、2D 地图、视频转精灵动画，出图走本机已配置的图像 API 或已登录的本机 CLI。

> 适用：DeepSeek Harness ≥ 0.4.0-rc.1（已在 0.4.x 桌面版实测：Windows + 内置 Python 运行时）。
> 插件不内置任何 API Key，也不随包分发密钥；密钥只从环境变量或用户配置目录读取。
> 插件不带技能副本：技能直接读取本仓库的 `skills/`，脚本和文档只维护一份。

## 1. 包含内容

| 类型 | 名称 | 说明 |
|---|---|---|
| Skill | `generate2dsprite` | 角色/怪物/道具/图标/特效母版、精灵表、切帧、调色板、引擎导出 |
| Skill | `video2dsprite` | 从一张已确认的角色母版生成整套动作视频，再抠像、注册、循环、打包 |
| Skill | `generate2dmap` | 俯视/横版 2D 地图、瓦片、道具包、视差背景，导出 Tiled / Godot 4 / LDtk |
| Skill | `generate2dmedia` | 图像/视频路由层：`route_media.py` 统一入口，走 API 或本机 CLI |
| Skill | `codeart2d` | 纯代码绘制像素/矢量/骨骼动画（仅在用户明确要求或 `route_media.py` 返回 `no-route` 时使用） |
| Tool | `asf_doctor` | 探测 Python 解释器与依赖（Pillow/numpy/scipy/resvg_py）、已配置的厂商密钥（只显示是/否）、当前可走的图像/视频路由 |
| Tool | `asf_media` | 调用 `route_media.py` 生成一张图或一段视频，写入 `<project>/.forge/`，返回 route/artifact/sha256/estimateUsd |
| Bundle patch | `cordis.patch.yml` | 只向组合插入本插件一行；不覆盖 DSH 的其它 skill 提供者 |

5 个 `SKILL.md` 与脚本都留在仓库的 `skills/` 里，由插件在运行时读取；仓库的 Python 测试、命令行和 DSH 里看到的是同一份内容。

## 2. 安装

### 2.1 从仓库检出安装（推荐）

先准备完整仓库（包含根目录的 `skills/`），在 DSH 会话里安装本地路径：

```
plugin_manager({ action: "install_bundle", target: "<仓库目录>/dsh-plugin" })
```

或在 DSH 的 设置 → 插件 中安装本地插件（bundle）并启用 `agent-sprite-forge-dsh`。安装后：

1. 重启会话（或新开会话）让 `asf_doctor` / `asf_media` 工具出现；
2. 技能目录里会多出 5 个 ASF 技能（`generate2dsprite` 等），模型可自动触发或由用户点名；
3. 在对话框里说“给一个修仙剑客体型做 8 方向行走精灵表”，DeepSeek 会加载 `generate2dsprite` 并按流程调用 `asf_doctor`、出图、切帧、QA。

请从完整仓库安装 `dsh-plugin/`，不要只复制 `dsh-plugin` 目录；插件默认从同级 `../skills` 读取技能（见 2.3）。

**改了插件源码后**（例如改了 `index.js` 或 `skill-provider.js`），在 DSH 里重新加载插件文件：

```
plugin_manager({ action: "set_plugin", target: "include:agent-sprite-forge", enabled: true })
```

### 2.2 目录结构

```
dsh-plugin/
├─ package.json           # bundle 清单：dsh.bundle.patch → cordis.patch.yml
├─ cordis.patch.yml       # 向 Cordis 组合插入 agent-sprite-forge 行
├─ index.js               # 注册 asf_doctor / asf_media，挂载 skill provider
├─ skill-provider.js      # 从仓库 skills/*/SKILL.md 读取技能并提供给 ctx.skills
├─ icon.svg               # 插件图标
├─ locale/{en,zh}.json    # 插件列表页的中英文描述
└─ README.md              # 本文件
```

仓库根目录的 `skills/` 是技能与脚本的唯一来源；`dsh-plugin/` 里没有它们。

### 2.3 技能目录解析

`index.js` 按以下顺序确定技能目录：

1. 插件 config 的 `skillsDir`（相对路径相对 `dsh-plugin/` 解析；显式指定后不会静默回退）；
2. 环境变量 `ASF_SKILLS_DIR`；
3. 仓库检出目录的 `../skills`（本地 bundle 安装或 profile junction 都指向这里）；
4. 旧版放在插件目录内的 `skills` 副本（仅在含 `generate2dmedia/scripts/route_media.py` 时采用）。

`asf_doctor` 的 `plugin.skills_dir` 和 `plugin.skills_dir_source` 会显示最终解析结果。如果只想单独拷贝 `dsh-plugin/` 到别处，请把 `skillsDir` 或 `ASF_SKILLS_DIR` 指向任一完整 ASF 检出的 `skills/` 目录。

### 2.4 为什么用独立的 skill provider

DSH 桌面版会把本机视为 agent 唯一可用的机器（`hostIsOnlyMachine`）。DSH 内置的 `skill-filesystem` 在这种模式下只扫描项目目录与用户目录，**不会**扫描仓库或插件目录，且本插件不应覆盖用户其它技能来源。因此插件通过 `ctx.skills.registerProvider()` 直接提供这些技能：

- 每个候选技能的 `resourceBase` 指向仓库 `skills/<name>` 的绝对路径，并带上当前 `options.host`，满足 DSH 对本机技能的可用性校验；
- rank 300，低于项目/用户技能，高于内置 bundled 技能，用户可用同名技能覆盖；
- 技能名、描述与正文都实时读取 `SKILL.md` 文件，改文档不必改 JS；
- `index.js` 用 `ctx.inject(['skills'], ...)` 可选注入，缺少 skills 服务时工具仍可用；
- 插件不修改、不替换 DSH 自带的 `skill-filesystem`。

## 3. Python 运行环境

ASF 技能脚本需要 **Python 3.10+**（实测 3.12），必需 Pillow，推荐 numpy、scipy、resvg_py（`requirements.txt`）。

```powershell
# 在仓库根目录（插件会向上查找 4 层）创建虚拟环境
python -m venv .asf-venv
.asf-venv\Scripts\python.exe -m pip install -r requirements.txt
```

`asf_doctor` / `asf_media` 自动选择解释器的顺序（可用 `asf_doctor` 查看实际结果）：

1. `asf_doctor` 的 `python` 参数、插件 config 的 `python` 或环境变量 `ASF_PYTHON`——显式指定优先，不再静默回退到自动探测；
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

## 4. 出图与视频路由

`asf_media` 与 `route_media.py` 共用仓库的厂商/路由层。当前支持的 API 厂商（包括 OpenAI、Gemini、xAI、fal.ai、BytePlus ModelArk）、本机 CLI 路由、环境变量、默认模型、额度与限制，以仓库文档为准：

- [生成路线与 API Key](../docs/routes-and-keys.md)
- [generate2dmedia 路由说明](../skills/generate2dmedia/references/route-media.md)

本插件不重复维护厂商列表，也不内置任何密钥。密钥可放在：

- **环境变量**：按上表/文档中的变量名设置（推荐在系统环境变量或 DSH 启动环境里设置）。
- **用户配置文件**（不放进项目目录，环境变量优先）：

  | 系统 | 路径 |
  |---|---|
  | Windows | `%APPDATA%\agent-sprite-forge\config.json` |
  | macOS / Linux | `$XDG_CONFIG_HOME/agent-sprite-forge/config.json`，默认 `~/.config/agent-sprite-forge/config.json` |

  所有字段可选；`models` 槽位为 `<provider>-image` / `<provider>-video` 及档位后缀；`providers.order` 决定 `auto` 路由的尝试顺序。完整字段见 [routes-and-keys.md](../docs/routes-and-keys.md)。

密钥只在子进程内读取，不打印、不落盘、不传给重画子进程；`asf_doctor` 只列出 `configured: true/false` 与缺失原因。

### 用法示例

在 DSH 对话里直接用自然语言即可，例如：

- “先用 `asf_doctor` 看看本机现在能走哪条出图路由。”
- “用我配置好的图像模型给一个 Q 版炼丹炉童子画一张 1024×1024 母版，品红底。”

或让模型调用工具：

```
asf_media({
  kind: "image",
  prompt: "……提示词……",
  size: "1024x1024",
  purpose: "hero idle master still",
  dry_run: true                 // 先看计划与估价，不花钱
})
```

- 产物与账本写入 `<project_dir>/.forge/media/<kind>-<时间戳>/`（含 `generated.png`、`job.json`、`prompt.txt` 与 `.forge/` 账本）；`out_dir` 必须不存在。
- 没有可用密钥、也没有已登录的本机 CLI 时：`asf_media` 返回 `status: "no-route"` / 退出码 3，并提示配置密钥；图像可回退到 `codeart2d`（纯代码绘制，质量与风格不同，需向用户披露“代码绘制，无图像模型”）。
- 视频生成所需的路由与参数以 `route_media.py resolve --kind video` 的输出为准。

## 5. 常见问题

- **`skill "generate2dsprite" is unknown or no longer available`**：插件已安装但技能未加载。先看 `asf_doctor` 的 `plugin.skills_dir` 是否存在、是否指向含 5 个技能目录的 `skills/`；再确认 `plugin_manager list_plugins` 中 `include:agent-sprite-forge` 为 `active`，执行 `plugin_manager({action:"set_plugin", target:"include:agent-sprite-forge", enabled:true})` 重载插件，然后新开一轮对话。
- **`asf_doctor` 显示 `ok: false` 且 `plugin.skills_dir` 下没有 `route_media.py`**：插件没有从完整仓库安装，或 `skillsDir` / `ASF_SKILLS_DIR` 指错了目录。请安装完整仓库的 `dsh-plugin/`，或修正路径。
- **`asf_doctor` 显示 `ok: false` 且 `python_candidates` 里没有可用解释器**：按第 3 节创建 `.asf-venv` 并安装依赖；或设置 `ASF_PYTHON`。
- **`no-route` / `fallback: codeart2d`**：没有配置任何出图密钥，或本机没有已登录的 Codex/Antigravity/Grok CLI。配置任一密钥即可；无密钥时只能走代码绘制或用户提供的现成素材。
- **图片风格不对 / 不像**：优先在 `generate2dsprite` 流程里用 `master_still.py edit` 修正母版（一次只改一处），或代入 `--identity-ref` / `--style-ref`；不要靠反复随机重抽。
- **换机器 / 分享插件**：分享整个仓库（至少 `dsh-plugin/` 与 `skills/`），或把 `skillsDir` 指向一个完整仓库的 `skills/`；密钥与虚拟环境不随包携带。

## 6. 测试

- 仓库根目录：`.asf-venv\Scripts\python.exe -m pytest -q tests/test_dsh_plugin_bundle.py` 检查 manifest、bundle patch、本地化文案与“不复制 skills”的约定。
- 插件技能提供者：用 DSH 自带的 Node 或任意 Node.js 20+ 跑 `node --test tests/js/dsh-skill-provider.test.mjs`；测试覆盖技能列表、host resourceBase、frontmatter 解析、`skillsDir` / `ASF_SKILLS_DIR` 解析和 `apply()` 挂载。
- 插件工具：在 DSH 中调用 `asf_doctor`；`asf_media(..., dry_run: true)` 可在不花钱的情况下验证路由选择。

## 7. 许可与归属

插件沿用原仓许可证；技能内容与脚本来自 [Agent Sprite Forge](../README.md)。本插件只做 DSH 封装，不修改原仓的原创声明与第三方归属（见仓库根目录 `LICENSE`、`THIRD_PARTY_NOTICES.md`）。

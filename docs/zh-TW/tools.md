# 安裝、skills、工具、需求

[README](../../README.zh-TW.md) · [English](../tools.md) | 繁體中文

## 安裝

**Claude Code、Codex、Grok、Antigravity 一次裝好**（需要 [Node.js](https://nodejs.org/)）

```bash
npx skills add 0x0funky/agent-sprite-forge -g --skill "*" -a claude-code codex
python -m pip install "numpy>=1.26" "Pillow>=10.1" "scipy>=1.11"
```

這會把五個 skills 裝到 `~/.agents/skills`（Codex、Grok、Antigravity 都讀這裡），再連結到 Claude Code 用的 `~/.claude/skills`。只想裝在一個專案裡：到那個專案的資料夾執行，拿掉 `-g`。之後要更新：`npx skills update -g`。

**Claude Code（plugin）**

```bash
claude plugin marketplace add 0x0funky/agent-sprite-forge --sparse .claude-plugin skills
claude plugin install agent-sprite-forge@agent-sprite-forge
python -m pip install "numpy>=1.26" "Pillow>=10.1" "scipy>=1.11"
```

**Codex（plugin）**

```bash
codex plugin marketplace add 0x0funky/agent-sprite-forge --sparse .agents/plugins --sparse skills
codex plugin add agent-sprite-forge@agent-sprite-forge
python -m pip install "numpy>=1.26" "Pillow>=10.1" "scipy>=1.11"
```

兩組指令的 `--sparse` 都只下載 plugin 需要的檔案；Git 會自動 checkout 根目錄的 `plugin.json`。

**Codex（手動安裝）**

```bash
git clone --depth 1 https://github.com/0x0funky/agent-sprite-forge.git
cd agent-sprite-forge
python -m pip install -r requirements.txt
python tools/install_skills.py --apply --host codex
```

**Grok**：在同一個 clone 裡執行 `python tools/install_skills.py --apply --host grok`（裝到 `~/.grok/skills`）。

**Antigravity CLI**（1.5.16 以上）：在同一個 clone 裡執行 `python tools/install_skills.py --apply --host agents`（裝到 `~/.agents/skills`）。只給一個專案用：`--dest <你的專案>/.agents/skills`。

手動安裝時，`--apply` 會先備份已安裝的版本，再寫入 sha256 manifest；之後用 `python tools/install_skills.py --check --host codex` 檢查 drift；只裝了其中幾個 skill 時，它只檢查那幾個，其他的用一行提示列出來。用 `--dest <資料夾>` 取代 `--host codex` 可裝到任何其他的 skills 資料夾。

安裝後開一個新的 agent session，skills 才會載入。影片功能需要 `PATH` 上有 ffmpeg 5.1+。

可選：設定一把 API key（見 [設定 API key](./routes-and-keys.md#設定-api-key)）。沒有 key 時，agent 會用你已登入的 Codex、Antigravity 或 Grok CLI。

## 包含的 skills

五個 skill 資料夾請放在一起：它們用相對路徑呼叫彼此的腳本。

| Skill | 用途 | 主要輸出 |
| --- | --- | --- |
| [`generate2dsprite`](../../skills/generate2dsprite) | 原畫、角色、生物、道具、圖示與特效；特效、圖示與道具的 sheet；把任何來源的幀打包 | `master.json`、對位好的幀、含 tick 與事件的 clip、調色盤、QA、Aseprite/Godot 匯出 |
| [`video2dsprite`](../../skills/video2dsprite) | 從一張原畫做出整套 sprite（`sprite_set.py`），或處理一支現成影片 | 經過把關、soft matte 去背、對位、挑循環或重新計時、後製好的幀；animation.json 3.0、WebM alpha、packed MP4、PNG 備援 |
| [`generate2dmap`](../../skills/generate2dmap) | 俯視與橫向捲軸地圖、tiles、道具組、視差、HD-2D 背景 | map_bundle.v2、碰撞與導航檢查、Tiled/Godot/LDtk 匯出、HTML 預覽、場景循環 |
| [`generate2dmedia`](../../skills/generate2dmedia) | 所有生成圖片與影片的路徑（`route_media.py`）、五家 API 供應商、本機 Codex/Antigravity/Grok CLI 路徑、能力檢查 | 附收據的媒體、ledger 紀錄、路徑驗證紀錄 |
| [`codeart2d`](../../skills/codeart2d) | 程式繪製的像素 sprite、扁平向量圖、特效、autotiles、layout、視差：最後手段，或你要求時才用 | 調色盤精確的幀、clip、fx.v1 runtime、seam 證明過的 tileset、可玩 bundle、`codeart-meta.json` |

Codex 會自動選用 sprite、video 與 map skills，再由它們轉給只能被明確呼叫的 `codeart2d` 與 `generate2dmedia`。用 plugin 安裝時，直接呼叫 skill 要帶上 plugin 名稱，例如 `$agent-sprite-forge:codeart2d` 或 `$agent-sprite-forge:generate2dmedia`。

## 工具

在專案根目錄用 `python "<skill-dir>/scripts/<tool>.py" ...` 執行。每個工具都有 `--help`、輸出到新的資料夾（絕不覆蓋）、印出一行 JSON，失敗時 exit 1（已發布、但 QA 未通過的結果供檢查時 exit 4；沒有可用的生成路由時 exit 3）。路由表在各 SKILL.md 裡。

| Skill | 工具 | 功能 |
| --- | --- | --- |
| generate2dsprite | `master_still.py` | `prompt`、`generate --takes N`、`edit`、`pad`、`approve`：每個角色一張核准的原畫，`master.json` |
| | `generate2dsprite.py process` | 去背（soft 或 hard）、切格，並在同一個取樣網格上對位 sheet；含 QA 的 pipeline-meta v2 |
| | `sheet_qc.py` | `spill` 在切格前找出跨格的部件；`frames` 檢查身分、遠近腿交替與漂移 |
| | `scale_frames.py` | 每個動作一個尺度與根點；畫布會擴大，不會截掉 |
| | `plan_guide.py`、`make_anchor_layout.py`、`make_layout_guide.py` | 給生圖工具用的 sheet 規劃、姿勢指引與固定尺度範本 |
| | `build_animation_clips.py` | Clips v2：60 Hz tick、事件、轉場、hit-stop、review sheet 與 lint |
| | `assemble_frames.py` | 無損打包整幀；ownership 切格、循環接縫、環境淡入淡出 |
| | `palette_tool.py`、`pixel_reduce.py` | OKLab 調色盤、鎖色、變體、不閃爍的 clip 量化；整數像素網格縮減 |
| | `export_engine.py` | Aseprite JSON、Godot SpriteFrames、AnimatedSprite3D 與 Unity sprite 中繼資料，附 Unity 匯入腳本（已在 Unity 6000.4.4f1 試過；其他尚未在編輯器驗證匯入） |
| | `fx_pixelfx.py`、`hibit_fx.py` | hibit 特效：`check` 選 A 路徑（有裝 pixelfx）或 B 路徑；`render` 產生 pixelfx 特效並附出處；`pixelize` 把生圖特效 sheet 轉成 hibit 像素 |
| | `pixel_look.py` | pixel looks（需指定）：`ask-master`/`master`、`ask-cast`/`cast`、`ask-pose`/`pose`、`ask-view`/`view`、`lineup`：照著參考圖的 1x 像素小人，照圖裡自己的格線讀出來；整組角色、姿勢與視角都從一張母圖出發 |
| | `key_poses.py` | 動作的每個姿勢都在核准的設計圖旁邊重畫，再讀到同一組格線上：`design`、`sheet`、`ask`、`read`；`sway` 讓定格姿勢的頭髮、尾巴、布料從不動的根部彎曲 |
| | `painted_motion.py` | 由生圖模型設計動作，不用影片：`ask`、`read`、`check`、`hands`、`join`；關鍵姿勢、畫在 sprite 自己格子上的乾淨版、中間的畫、單張修補、手、時間和事件 |
| | `living_idle.py` | 站著也活著的角色：`parts`、`join`、`measure`；呼吸由生圖模型畫，頭和腳保留 sprite 自己的格子，圍巾、尾巴慢半拍跟上，會眨眼；石頭、盔甲這種硬的角色改成搬動每一塊；也能量任何一組待機有多少地方在動 |
| | `solid_forms.py` | 會轉、會受光、會散架的東西：`show`、`ask`、`read`、`turn`、`slices`、`break`、`page` |
| | `eight_ways.py` | 八個方向的小角色，附法線貼圖：`show`、`ask`、`read`、`join`；`top_down.py` 可以把整組放上地圖 |
| | `breakable_parts.py`、`pixel_edit.py` | Boss 可以打斷的部位（每一種組合）；一格一格修圖 |
| video2dsprite | `sprite_set.py` | `plan`、`run`、`review`、`accept`、`retake`、`report`：從一張原畫為每個動作做一支影片，把關、重拍、後製與打包 |
| | `finish_frames.py`、`colour_lock.py` | HD（預設）、像素或 hibit 後製、共用調色盤、角色身高對照；顏色鎖定到原畫與其量測 |
| | `pixel_motion.py` | pixel looks 的動作：`prepare`、`frames`、`finish`、`measure`、`breath`：影片每一格讀回 sprite 的格線與調色盤，以 nearest 取樣打包動作組；標出破掉的格子，`finish --again` 把重畫的放回原位 |
| | `video2dsprite.py` | `key-plan`、`triage`、soft matte `process`/`clean`、`package`、`verify`、`doctor` |
| | `prepare_i2v_input.py`、`register_clip.py` | 建構式對位：以記錄的轉換放置輸入，再用一次反向轉換拉回，並做 take QC |
| | `gait_loop.py`、`retime.py`、`animation_review.py` | 量測挑選走路／跑步／idle 循環與步幅；單次動作自動重新計時，以及 tick 上的 impact/hold 計時；分類候選 |
| | `engine_export.py`、`validate_animation.py` | animation.json 3.0 加 WebM alpha、packed MP4 與行動裝置分級，前面有殘留閘門；解碼驗證；契約檢查 |
| | `preview_gif.py` | 把完成的 PNG 幀或 animation.json 動作包做成循環播放的預覽 GIF；沿用每幀的時間，可用整數倍放大，也可加純色底 |
| | `references/runtime/forge-runtime.mjs`、`packed-alpha-webgl.mjs` | 依距離驅動的走路、hit-stop、轉場；WebGL packed-alpha compositor |
| generate2dmap | `extract_prop_pack.py` | 有錨點、腳印與 despill 的透明道具（prop_pack.v2） |
| | `extract_terrain_tiles.py`、`extract_platform_strip.py` | 地形填充、覆蓋層、等角／六角與 Wang 列；平台頂部的表面與接縫 QC |
| | `compose_layered_preview.py`、`validate_parallax.py`、`conform_background.py` | 依地面線排序的預覽與稽核疊圖；視差覆蓋與接縫；把畫作配合螢幕 |
| | `hibit_plate.py` | hibit 背景：480x270、一套調色盤、多數決縮圖、紙雕平滑、shade map |
| | `map_bundle.py`、`map_nav.py` | map_bundle.v2 驗證；由資料推導碰撞、可達性與傳送點 |
| | `export_tiled.py`、`export_godot.py`、`export_ldtk.py` | Tiled 1.10（重新算繪驗證）、Godot 4.3+ 與 LDtk 1.5.3（僅解析層級） |
| | `validate_chunks.py`、`validate_layout.py` | 房間區塊接口；橫向捲軸的跳躍、斜坡與平台 |
| | `build_scene_preview.py`、`references/runtime/map-runtime.mjs` | 含路線檢查的可走動單檔 HTML 預覽；與 map_nav 一致的 JS 碰撞 |
| | `scene_layout_guide.py`、`validate_stage.py`、`extract_scene_lights.py`、`edit_locality_check.py` | HD-2D 舞台指引、可適應長寬比的戰鬥站位、光源與氛圍、變體局部修改檢查 |
| | `build_motion_mask.py`、`scene_motion.py` | 靜態背景上的遮罩動態；GOP 對齊且解碼後檢查接縫的循環 |
| | `hd2d_pictures.py`、`hd2d_stage.py` | HD-2D 戰鬥：把畫變成帶深度圖與光圖的真像素格；舞台腳本在 Blender 裡渲染、檢查破洞、拍成影片（`render`、`check`、`film`；`blender` 會說找到哪一個） |
| | `hd2d_page.py`、`hd2d_boards.py` | 同一個舞台變成可以玩的戰鬥：`layers`、`figures`、`sounds`、`build` 做出一個 HTML 檔，`play` 不開視窗自動測試，`film` 錄影；介面的文字與面板 |
| | `side_view.py` | 有真深度和光影的橫向捲軸關卡：`ask`、`cut`、`bake`、`pack`、`build`、`play`、`film` |
| | `top_down.py` | 會動的俯視地圖：`plan`、`things`、`ground`、`pack`、`build`、`play`、`film`；`bundle` 把同一張地圖交給 `map_bundle.py` 和匯出工具 |
| | `scene_words.py` | 寫出這類場景每一張畫的指示：`draw`（你沒說的，從 agent 自己列的點子裡抽籤）、`manners`（同一個地方的幾種畫法）、`lay`（並排）、`ask`（視角、底色、均勻光線和格子由工具寫；畫什麼、怎麼畫由你說，沒說就停下來） |
| generate2dmedia | `route_media.py` | `image`、`video`、`resolve`：先 API key，再本機 CLI，最後 `no-route` |
| | `media_providers.py` | 五家 API adapter（OpenAI、Gemini、xAI、BytePlus、fal.ai）共用一個介面；`list` 列出模型 |
| | `forge_doctor.py` | 能力檢查、已設定的 key（有／沒有）與路徑順序；`--verify-route` |
| | `cli_media.py` | 本機 Codex、Antigravity 與 Grok CLI 的生圖與改圖路徑，以及 Grok 影片；`resume`、`adopt --codex-thread`、`batch` |
| | `generate_media.py`、`media_ledger.py` | 單次付費 API 呼叫，含 dry run、上限與收據；ledger 總計與結算 |
| codeart2d | `render_pixelspec.py`、`pixel_qa.py` | PixelSpec 轉成調色盤精確的幀與 clip；像素圖 QA |
| | `svg_render.py`、`rig_animate.py` | 可攜 SVG 的 `render`、`lint` 與渲染器 `doctor`；含 FK、雙骨 IK 與地面約束的 SVG 骨架 |
| | `fx_build.py`、`fx_verify.mjs` | 六種含命中事件的特效預設與 fx.v1 runtime；runtime 檢查器 |
| | `autotile_build.py`、`layout_build.py`、`parallax_build.py`、`ambient_bake.py` | Seam 證明過的 tileset；可玩的俯視 layout；週期性視差層；背景上的環境循環 |
| repository | `tools/install_skills.py`、`tools/vendor_sync.py`、`tools/check_links.py` | 有防護的安裝與 drift 檢查；共用模組副本同步；README/文件連結檢查 |

## 需求

| 需要 | 安裝 |
| --- | --- |
| 所有 skills | Python 3.10+，`python -m pip install -r requirements.txt`（numpy>=1.26、Pillow>=10.1、scipy>=1.11；大部分工具沒有 scipy 也能跑；可以玩的頁面、關鍵姿勢、可打斷的部位、畫出來的動作、會轉的東西和八方向角色一定要有） |
| 影片、整套 sprite、打包與場景循環 | `PATH` 上的 ffmpeg 5.1+，需含 libvpx-vp9 與 libx264 |
| 生圖與生影片（擇一） | OpenAI、Gemini、xAI、BytePlus 或 fal.ai 的 API key（見 [設定 API key](./routes-and-keys.md#設定-api-key)），或你自己已登入的 Codex CLI、Antigravity CLI（只生圖）或 Grok CLI |
| codeart2d 的 SVG 圖 | `python -m pip install -r requirements-codeart.txt`（resvg-py>=0.5,<0.6），或 resvg-js CLI，或 Chrome/Edge。PixelSpec sprite 不需要額外安裝 |
| HD-2D 戰鬥與有真深度的橫向捲軸 | [Blender](https://www.blender.org/download/) 4.2 以上，免費，用來算光影（找不到時設 `FORGE_BLENDER`）；Chrome、Edge 或 Chromium（`FORGE_BROWSER`），用來測試與錄影。俯視地圖只需要瀏覽器 |
| JS runtime、`fx_verify.mjs`、場景預覽檢查 | node 22（選用）；`build_scene_preview.py --verify` 有 playwright 時也會用到 |
| hibit 特效 A 路徑（選用、推薦） | node 18+ 與你自己 clone 的 [pixelfx](https://github.com/patch-gg/pixelfx)（`git clone https://github.com/patch-gg/pixelfx`，再用 `--pixelfx <dir>` 或 `PIXELFX_DIR`）；沒有的話 hibit 特效走生圖路徑 |
| 貢獻者 | `python -m pip install -r requirements-dev.txt`，再執行 `python -m pytest -q` 與 `node --test "tests/js/*.test.mjs"` |

## Repository 結構

```text
agent-sprite-forge/
  plugin.json            Agent Plugins 1.0.0 manifest
  .agents/plugins/       marketplace.json (Codex)
  .claude-plugin/        plugin.json, marketplace.json (Claude Code)
  skills/
    generate2dsprite/    SKILL.md, agents/openai.yaml, references/, scripts/
    video2dsprite/
    generate2dmap/
    generate2dmedia/
    codeart2d/           examples/ with every spec of the showcase page
  shared/                canonical shared modules and JSON schemas (vendored into skills)
  tools/                 install_skills.py, vendor_sync.py, check_links.py
  tests/                 pytest and node suites, fixtures with provenance
  docs/                  the pages of the README, live tests, known limitations
  src/                   README 的橫幅和徽章；其他圖片都在 `media` 分支
  CHANGELOG.md
```

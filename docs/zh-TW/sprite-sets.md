# 一張原畫，做出整套動作

[README](../../README.zh-TW.md) · [English](../sprite-sets.md) | 繁體中文

<p align="center">
  <strong>核准一張生成的原畫，就拿到角色的每一個動作：去背、循環、計時都做好，直接匯出給你的引擎。</strong>
</p>

<p align="center">
  給 <strong>Claude Code</strong>（plugin）、<strong>Codex</strong>、<strong>Grok</strong> 與 <strong>Antigravity</strong> 用的 agent skills。Agent 用你手上最好的生圖路徑做出一張原畫（master still），再從這張原畫為每個動作各生成一支圖生影片（image-to-video），接著由 deterministic Python 工具逐一把關、去背、對位、挑循環、重新計時、後製（finish）並打包，交給 Godot、Aseprite 或網頁遊戲。
</p>

<table>
  <tr>
    <td align="center" width="30%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/v040/aria-master.png" alt="Aria 的核准原畫：短黑髮、青綠斗篷、紅色長圍巾的年輕女劍士，側面朝右" width="250" />
      <br />
      <strong>1. 一張核准的原畫</strong>
      <br />
      <sub>由本機 Codex CLI（<code>image_gen</code>）生成，三張候選中的第 1 張。</sub>
    </td>
    <td align="center" width="70%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/v040/aria-set.gif" alt="Aria 的六個動作以真實時間播放：idle、走路、跑步循環，攻擊、跳躍、受擊單次動作" width="600" />
      <br />
      <strong>2. 六個動作，每個動作一支圖生影片</strong>
      <br />
      <sub>Grok 圖生影片（本機 CLI）→ soft matte 去背 → 對位 → 用量測挑循環 → 單次動作重新計時到遊戲速度 → HD 後製加顏色鎖定。真實時間播放。</sub>
    </td>
  </tr>
</table>

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/v040/aria-in-scene.gif" alt="Aria 跑過生成的草原背景，停下來刺出一劍，再繼續往前跑" width="860" />
  <br />
  <em>3. 放進場景：打包好的跑步、攻擊與 idle，疊在生成的背景上。跑速是從著地腳量出來的，所以腳不會滑。每一幀都來自 2026-10-06 的實機執行，沒有任何示意圖。</em>
</p>

## 做出原畫（master still）

```text
Use $generate2dsprite to make a master still of Aria, a young swordswoman hero: short dark hair, a teal hooded cloak, a long red scarf and one steel sword. Side view, facing right, HD.
```

Agent 會執行 `master_still.py generate --takes 3`（每張候選都經過 `route_media.py`），把候選並排給你看，用 `master_still.py edit`（「THE ONLY CHANGE: ...」）修好差一點的那張，再核准其中一張：原畫會被去背、依角色類別補邊到固定構圖（hero 在 1024x1024 上身高 788 px），並記錄在 `master.json`。

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/v040/aria-master-takes.png" alt="Aria 的三張原畫候選並排在洋紅色 key 背景上，核准的是第 1 張" width="720" />
</p>

## 做出整套 sprite

```text
Use $video2dsprite to animate the approved Aria master: idle, walk, run, attack, jump and hurt. Package them for Godot and the web.
```

背後實際執行的是（`<skill-dir>` 是安裝好的 `video2dsprite` 資料夾）：

```bash
python "<skill-dir>/scripts/sprite_set.py" plan --master art/aria-master/master.json --output-dir art/aria-set
python "<skill-dir>/scripts/sprite_set.py" run --plan art/aria-set/set_plan.json
python "<skill-dir>/scripts/sprite_set.py" review --plan art/aria-set/set_plan.json
python "<skill-dir>/scripts/sprite_set.py" accept --plan art/aria-set/set_plan.json --action run --take 2
python "<skill-dir>/scripts/sprite_set.py" report --plan art/aria-set/set_plan.json
```

`run` 中斷後可以接著跑，同一支影片絕不重複生成。Agent 會先看過每一張 review sheet 才核准動作，因為數字看不出武器變了或臉被遮住。每個動作最後都是一個驗證過的 package；`export_engine.py` 再加上 Godot 與 Aseprite 檔案。

## 流程：原畫 → 整套動作 → 後製 → 匯出

```text
master still        one clip per action      cut                     finish                 package and export
master_still.py --> sprite_set.py run    --> gait_loop.py select --> finish_frames.py   --> engine_export.py package + verify
generate, edit,     route_media.py video,    (loops), retime.py      hd (default) or        export_engine.py (Godot, Aseprite)
approve             gates, retakes, soft     --auto-oneshot          pixel, colour lock
                    matte, registration      (one-shots)             to the master
```

| 步驟 | 工具 | 做什麼 |
|---|---|---|
| 原畫 | `master_still.py` | 候選經過 `route_media.py`、用修改修正，再 `approve`：去背、補邊到固定構圖，產生 `master.json`，裡面的身分描述會被每一個動作 prompt 重複使用 |
| 影片 | `sprite_set.py run` | 每個動作從原畫生成一支圖生影片，畫布依動作而定（跳躍 3:4 留頭頂空間，攻擊 16:9）；路徑支援時，idle 與攻擊會固定最後一幀 |
| 把關 | `sprite_set.py` | 面積、腳、身分、縮放、轉身、出框、背景、多餘物件、動作量、結束姿勢、滲色、時間長度；最多 3 次 take，每次帶修正條款，全部不合格時保留最好的可用片段 |
| 去背與對位 | `video2dsprite.py process`、`register_clip.py` | 每個角色一份 matte profile 的 soft matte；用記錄下來的輸入轉換反推回去，身體尺度不會忽大忽小 |
| 剪輯 | `gait_loop.py`、`retime.py` | 走路、跑步、idle 循環由量測挑選；單次動作重新計時到遊戲長度並釘住命中點（攻擊 0.7 秒、跳躍 0.9 秒、受擊 0.5 秒） |
| 後製 | `finish_frames.py` | HD：每個角色一個尺度、premultiplied 面積縮圖、乾淨的 alpha、顏色鎖定。像素：清晰縮圖、共用且色階拉開的調色盤、選擇性描邊、二值 alpha，可選固定格（`--canvas 48x64`） |
| 打包 | `engine_export.py` | animation.json 3.0、PNG atlas、WebM alpha、packed MP4、poster；`verify` 會解碼每一個檔案 |
| 審閱 | `sprite_set.py review`、`accept`、`report` | 給 agent 看的 contact sheet、成品條與角色身高對照；報告列出路徑、take、QC 數字、循環與時間 |

### 引擎匯出

| 目標 | 拿到什麼 | 工具 |
|---|---|---|
| 網頁與任何引擎 | `animation.json` 3.0（整數 ms 的時長、事件、錨點）、PNG atlas、VP9-alpha WebM、給 iPhone 的 packed-alpha H.264 MP4、poster；`forge-runtime.mjs` 與 WebGL packed-alpha compositor | `engine_export.py package`（怎麼檢查見下方） |
| Godot 4 | SpriteFrames `.tres` 搭配 AnimatedSprite2D `.tscn`；AnimatedSprite3D package | `export_engine.py --target godot-spriteframes`、`godot-sprite3d` |
| Aseprite、Phaser、PixiJS | 含 frame tag、事件與 pivot 的 Aseprite JSON array atlas | `export_engine.py --target aseprite-json` |
| 地圖 | Tiled 1.10、Godot 4.3+（TileMapLayer 場景）、LDtk 1.5.3 | `export_tiled.py`、`export_godot.py`、`export_ldtk.py` |

**檢查 PNG atlas。** `engine_export.py package` 預設只輸出 PNG。只有 PNG 的 package，在 `skills/video2dsprite/scripts/` 裡執行 `python validate_animation.py <package-dir>` 檢查 manifest；atlas 和播放要另外看。這個檢查不會產生 `verify-qa.json`。

**檢查編碼後的影片。** 打包時要指定編碼格式（例如 `--formats png,webm`），再執行 `python engine_export.py verify --package <package-dir>`，把解碼後的影片和 atlas 比對；接著用 `python validate_animation.py <package-dir> --require-verify` 檢查報告。重新打包時請用新的輸出資料夾。

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/v040/fox-new-sheet-4x.png" alt="新版像素狐狸跑步的 8 幀 sprite sheet，每格 48x64，以 4 倍顯示" width="768" />
  <br />
  <em>像素狐狸的實際交付：8 幀、每格 48x64、每幀 80 ms，附 Godot、Aseprite 與網頁 package（sheet 以 4 倍顯示）。</em>
</p>

> **尚未在編輯器裡驗證匯入。** 匯出工具證明的是解析層級的來回一致，Tiled 匯出會重新算繪並比對到 0 px 差異；還沒有人在編輯器裡開過 0.4.0 的 Godot、LDtk 或 Aseprite 匯出檔。做 1.1 時，有五組 Godot SpriteFrames 在沒有視窗的 Godot 4.5.1 裡讀進去過：張數、時間和循環都對。

## 前後對照：0.4 改了什麼

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/v040/asf-v040-teaser.gif" alt="Agent Sprite Forge 0.4 teaser" width="720" />
  <br />
  <em>0.4 宣傳預告：每一幀都是 ASF 的真實輸出。</em>
</p>

0.4 以前，角色動畫要從生圖產生的 sprite sheet 把幀切出來，或手動把單一支影片去背。0.4 把一張核准的原畫變成整套動作：每個動作一支圖生影片，再加上一條從每支影片到引擎、每一步都有量測的流程。用真實輸出量測的升級前後：

<table>
  <tr>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/v040/fox-old-vs-new-4x.gif" alt="舊版從一張生圖 sheet 切出來的像素狐狸跑步，旁邊是 0.4 新版像素狐狸跑步，4 倍 nearest 放大，每幀 80 ms" width="420" />
      <br />
      <strong>像素後製：48x64 的狐狸跑步</strong>
      <br />
      舊版：一張生圖 sheet 切成 8 格（每幀 594–709 色，半透明 alpha）。新版：原畫 → Grok 影片 → 像素後製（每幀 16–19 色、二值 alpha、選擇性描邊）。4 倍 nearest 放大，兩邊都是 80 ms。
    </td>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/validation/grok-old-vs-new-fringe-2x.png" alt="同一支 Grok 影片同一幀的 2 倍放大：舊 keyer 留下洋紅色外框，0.4 的 soft matte 邊緣乾淨" width="420" />
      <br />
      <strong>Soft matte 去背：沒有紫邊</strong>
      <br />
      同一支 Grok 影片、同一幀、2 倍放大。紫邊 0.704 → 0，漏出的 key 像素 7,780 → 0，145 幀去背時間 271 秒 → 44 秒。
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/v040/attack-before-after.gif" alt="Aria 的攻擊：左邊是生成器的慢動作速度，右邊是自動重新計時後的遊戲速度" width="420" />
      <br />
      <strong>單次動作重新計時到遊戲速度</strong>
      <br />
      圖生影片會把一個快速攻擊拍成慢動作。<code>retime --auto-oneshot</code> 剪掉停格、釘住命中點：4.1 秒 → 0.7 秒，命中點在 292 ms。
    </td>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/v040/colourlock-before-after.gif" alt="Aria 的跑步循環，左邊沒有顏色鎖定、右邊有；沒鎖定時靴子在橄欖綠與暗紅之間閃爍" width="420" />
      <br />
      <strong>HD 顏色鎖定</strong>
      <br />
      影片模型在快速擺動的四肢上會讓顏色漂移。顏色鎖定把每個設計色固定在原畫的顏色上（OKLab 色度，亮度不動）：色相翻轉減半，靴子的閃色大多消失。
    </td>
  </tr>
</table>

| 實機量測 | 升級前 | 0.4 |
|---|---:|---:|
| 像素狐狸（48x64，8 幀）：每幀顏色數 | 594–709 | **16–19** |
| 像素狐狸：alpha 階數 | 199 | **2** |
| 像素狐狸：每幀孤立像素（平均） | 732 | **75** |
| 去背：紫邊（外圈溢色，平均） | 0.704 | **0** |
| 去背：145 幀中漏出的 key 像素 | 7,780 | **0** |
| 去背：145 幀所需時間 | 271 秒 | **44 秒** |
| 攻擊：單次動作長度 | 4.1 秒 | **0.7 秒** |
| 顏色鎖定：每對相鄰幀的色相翻轉（跑步循環） | 352 | **170** |
| QC：被誤判淘汰的好 take | 24 支中 18 支 | **24 支中 0 支** |

改了什麼：

- **生圖優先。** 每張圖、每支影片都走同一個指令 `route_media.py`：有設定 API key 就用（OpenAI、Google Gemini、xAI、BytePlus、fal.ai），沒有就用你已登入的 Codex 或 Grok CLI，最後才是程式繪圖（code art）。見 [生成路徑與供應商](./routes-and-keys.md)。
- **每個角色一張原畫。** `master_still.py` 寫 prompt、生成多張候選、用「修改」修好差一點的那張，再核准成一張原畫（`master.json`）。
- **從這張原畫做出整套動作。** `sprite_set.py` 為每個動作生成一支圖生影片，逐支檢查（面積、腳、身分、縮放、轉身、出框、背景、多餘物件、動作量、結束姿勢、滲色、時間長度），不合格就帶修正條款重拍，然後 soft matte 去背、對位、挑循環、單次動作重新計時、後製並打包。
- **預設 HD 後製，需要時可選清晰的像素後製。** 每個角色只有一個身體尺度，取自原畫。像素後製另外做清晰縮圖、最多 32 色且色階拉開的調色盤、選擇性描邊與二值 alpha。
- 整套動作都套 **顏色鎖定**，**QC 依 42 支實機標記 take 重新校正**。
- **引擎匯出。** animation.json 3.0 加 PNG atlas、VP9-alpha WebM、packed-alpha MP4，並全部解碼驗證；Godot SpriteFrames 與 Sprite3D；Aseprite JSON；地圖匯出 Tiled、Godot、LDtk。
- **Claude Code plugin**，以及 Codex、Grok 安裝。Windows 上的問題也修好了：Codex 沙箱讀得到的執行資料夾、被鎖住檔案的清理、cp1252/cp950 主控台。

完整清單見 [CHANGELOG](../../CHANGELOG.md)。實機紀錄（包含弱點）：[docs/validation-2026-10-06.md](../validation-2026-10-06.md)。

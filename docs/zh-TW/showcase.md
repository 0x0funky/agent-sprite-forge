# 早期版本做的遊戲和素材

[README](../../README.zh-TW.md) · [English](../showcase.md) | 繁體中文

以下是用 Codex 搭配先前版本的 skills 組出來的原創遊戲與角色，展示完整閉環：生成素材、結構化的場景資料，以及可玩的 prototype。

<table>
  <tr>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/summon-survivors-game-preview1.png" alt="Summon Survivors Unity WebGL 遊戲畫面" width="420" />
      <br />
      <strong>Summon Survivors — Unity WebGL</strong>
      <br />
      生成的地圖、主角 sheet、召喚獸與進化、敵人、Boss、掉落物、HUD、特效、升級選項，以及 WebGL 版本。
      <br />
      <a href="https://summon-survivors.vercel.app/">試玩</a> · <a href="https://drive.google.com/file/d/1TL7qRX95przTToZILVQ1EFwEXm3flB6t/view?usp=sharing">製作過程對話</a>
    </td>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/kingdomrush-forest-pass.png" alt="Forest Pass Defense Godot 塔防地圖" width="420" />
      <br />
      <strong>Forest Pass Defense — Godot 塔防</strong>
      <br />
      Godot 4 prototype：地圖、分離的道具、塔位、塔、敵人 sheet、Boss 與飛行敵人、波次、HUD、建造／升級／出售流程、投射物與鎖定規則。
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/godot-editor.png" alt="Generate2DMap 的 Godot 編輯器場景" width="420" />
      <br />
      <strong>可編輯的 RPG 地圖 — Godot TileMap</strong>
      <br />
      生成的 tileset 與 prop sheet 接成可編輯的 <code>TileMapLayer</code>、<code>Sprite2D</code> 道具、遇敵草叢 <code>Area2D</code>、<code>StaticBody2D</code> 碰撞、出口、metadata，以及除錯用的玩家與攝影機。
    </td>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/neon-breach.png" alt="Neon Breach 賽博龐克橫向捲軸" width="420" />
      <br />
      <strong>Neon Breach — 賽博龐克橫向捲軸</strong>
      <br />
      以生成的角色、攻擊、地圖與遊戲素材做成的可玩橫向捲軸 prototype。
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/pokemonlike2.png" alt="Sengoku Era JavaScript RPG 初始夥伴選擇" width="420" />
      <br />
      <strong>Sengoku Era — JavaScript 怪獸 RPG</strong>
      <br />
      瀏覽器 RPG prototype，有生成的角色、初始夥伴選擇、地圖流程與戰鬥 UI。
      <br />
      <a href="https://sengoku-era.vercel.app/">試玩</a>
    </td>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/pokemonlike.png" alt="Sengoku Era JavaScript RPG 戰鬥畫面" width="420" />
      <br />
      <strong>初始夥伴選擇與戰鬥循環</strong>
      <br />
      用 skills 做出的 sprite、怪獸、戰鬥與地圖素材組成的小型 JavaScript 遊戲。
    </td>
  </tr>
</table>

<details>
<summary>更多 Godot 塔防輸出</summary>

<table>
  <tr>
    <td align="center" width="40%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/kingdomrush-enemy-roster.png" alt="Forest Pass Defense 敵人一覽" width="320" />
      <br />
      <strong>敵人一覽，含飛行與 Boss 單位</strong>
    </td>
    <td align="center" width="30%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/kingdomrush-tower-icons.png" alt="Forest Pass Defense 塔的圖示" width="260" />
      <br />
      <strong>塔的陣容</strong>
    </td>
    <td align="center" width="30%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/kingdomrush-hud-icons.png" alt="Forest Pass Defense HUD 圖示" width="260" />
      <br />
      <strong>HUD 與遊戲圖示</strong>
    </td>
  </tr>
</table>

- `scenes/ForestPass.tscn`：底圖、分離的道具、敵人路徑、塔位與 HUD 節點。
- 六個塔系，各有生成的塔圖與升級階段。
- 地面單位、飛行單位與 Boss 的敵人動畫 sheet。
- 波次、難度、塔目錄、碰撞、路線與塔位 metadata。
- 在 Godot 中接好建造、升級、出售、投射物與鎖定行為。

</details>

<details>
<summary>更多 Unity survivors-like 輸出</summary>

<table>
  <tr>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/summon-survivors-game-preview1.png" alt="Summon Survivors Unity WebGL 畫面：召喚獸、敵人、掉落物、HUD 與目標" width="420" />
      <br />
      <strong>召喚獸、敵人、掉落物、HUD 與目標流程</strong>
    </td>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/summon-survivors-game-preview2-levelup.png" alt="Summon Survivors Unity WebGL 升級選單" width="420" />
      <br />
      <strong>升級選項：解鎖召喚獸、訓練、屬性與回復</strong>
    </td>
  </tr>
</table>

- 可玩場景：`Assets/Survivors/Scenes/SummonSurvivors.unity`。
- `SurvivorContentDatabase.asset` 連結生成的主角、召喚獸、敵人、掉落物、HUD 與特效 sprite。
- 初始召喚獸選擇、生存目標、經驗與金幣掉落、升級選項、召喚獸訓練與進化流程。
- 敵人生成壓力、Boss 時機、投射物攻擊、範圍傷害、血條與計分。
- `Builds/WebGL` 下的 WebGL 輸出與 Vercel 部署設定。

</details>

<details>
<summary>Godot 可編輯 TileMap：草原的各個圖層</summary>

<table>
  <tr>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/godot-meadow-layered-preview.png" alt="Godot 草原分層 RPG 地圖預覽" width="360" />
      <br />
      <strong>分層地圖預覽</strong>
    </td>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/godot-meadow-debug-preview.png" alt="Godot 草原除錯預覽，含碰撞與區域" width="360" />
      <br />
      <strong>碰撞與區域除錯疊圖</strong>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/godot-meadow-tileset.png" alt="生成的 Godot 草原 tileset atlas" width="360" />
      <br />
      <strong>生成的 tileset atlas</strong>
    </td>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/godot-meadow-prop-pack.png" alt="生成的 3x3 草原 prop pack" width="360" />
      <br />
      <strong>生成的 3x3 prop pack</strong>
    </td>
  </tr>
</table>

</details>

## 特效與 sheet sprite

特效、圖示與道具仍然走 sprite sheet：施法、投射物與命中特效都來自 `$generate2dsprite` 的 sheet。

<table>
  <tr>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/cast.gif" alt="火法師施法動畫" width="150" />
      <br />
      <strong>施法</strong>
    </td>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/projectile.gif" alt="火法師投射物動畫" width="150" />
      <br />
      <strong>投射物</strong>
    </td>
  </tr>
</table>

<details>
<summary>較早的角色輸出（0.3）：四方向走路 sheet 與 Ryo 影片案例</summary>

0.4 之前，角色是從生圖 sheet 切出來的；0.4 改成從一張原畫讓角色動起來。

<table>
  <tr>
    <td align="center" width="25%"><img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/down.gif" alt="武士往下走" width="132" /><br /><strong>下</strong></td>
    <td align="center" width="25%"><img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/left.gif" alt="武士往左走" width="132" /><br /><strong>左</strong></td>
    <td align="center" width="25%"><img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/right.gif" alt="武士往右走" width="132" /><br /><strong>右</strong></td>
    <td align="center" width="25%"><img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/up.gif" alt="武士往上走" width="132" /><br /><strong>上</strong></td>
  </tr>
</table>

0.3 的影片流程用在 Ryo 身上（原畫 → 6 秒圖生影片 → chroma key → 16 幀 strip）；0.4 keyer 在這支影片上的數字見 [CHANGELOG](../../CHANGELOG.md)。

| 原畫 | 動態（圖生影片） | Sprite 結果（16 幀） |
| --- | --- | --- |
| <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/video2dsprite-ryo/base.png" alt="洋紅背景上的 Ryo 原畫" width="200" /> | <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/video2dsprite-ryo/run-6s-preview.gif" alt="Ryo 6 秒跑步影片預覽" width="220" /><br />[下載 MP4](https://github.com/0x0funky/agent-sprite-forge/blob/media/src/video2dsprite-ryo/run-6s.mp4) | <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/video2dsprite-ryo/preview-16.gif" alt="Ryo 16 幀跑步循環" width="150" /> |

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/video2dsprite-ryo/strip-16.png" alt="Ryo 16 幀跑步 strip" width="720" />
  <br />
  Skill 簡介短片（MP4）：<a href="https://github.com/0x0funky/agent-sprite-forge/blob/media/src/video2dsprite-ryo/intro.mp4">intro.mp4</a>
</p>

</details>

## 程式繪圖：最後手段的備援

完全沒有生圖路徑、或你明確要求程式繪圖時，`codeart2d` 會依 spec 用程式畫出來，不用任何生圖模型、不耗額度，並會明確標示。下面這些由 [`skills/codeart2d/examples`](../../skills/codeart2d/examples) 算繪而成。

<table>
  <tr>
    <td align="center" width="25%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/codeart/hero-walk.gif" alt="程式繪製的像素主角走路循環" width="160" />
      <br />
      <sub><code>rig_animate.py</code>：FK/IK 走路，腳步踩實</sub>
    </td>
    <td align="center" width="45%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/codeart/fx-set.gif" alt="程式繪製的斬擊、命中環、塵土與投射物特效" width="360" />
      <br />
      <sub><code>fx_build.py</code>：斬擊、命中、塵土與投射物，含命中事件</sub>
    </td>
    <td align="center" width="30%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/codeart/meadow-layout.png" alt="程式產生的俯視草原地圖，有道路、池塘、房屋與樹" width="260" />
      <br />
      <sub><code>autotile_build.py</code> + <code>layout_build.py</code>：seam 證明過的 tiles，每個出口都走得到</sub>
    </td>
  </tr>
</table>

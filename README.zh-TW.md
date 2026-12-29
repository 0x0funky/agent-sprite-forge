# Agent Sprite Forge

語言：[English](./README.md) | [繁體中文](./README.zh-TW.md) | [简体中文](./README.zh-CN.md) | [日本語](./README.ja.md) | [한국어](./README.ko.md)

<p align="center">
  <img src="./src/banner.png" alt="Agent Sprite Forge banner" width="900" />
</p>

<p align="center">
  <a href="https://trendshift.io/repositories/42911?utm_source=repository-badge&amp;utm_medium=badge&amp;utm_campaign=badge-repository-42911" target="_blank" rel="noopener noreferrer"><img src="https://trendshift.io/api/badge/repositories/42911" alt="0x0funky%2Fagent-sprite-forge | Trendshift" width="250" height="55"/></a>
</p>

<p align="center">
  <strong>讓 AI agent 做 2D 遊戲美術的 skills：角色、動作、地圖，還有用瀏覽器就能玩的遊戲。</strong>
  <br />
  Claude Code、Codex、Grok、Antigravity 都能用。<a href="#只訂一家-ai-就能做">只訂一家 AI 就能做</a>，不用 API key。
</p>

<p align="center">
  <a href="#只訂一家-ai-就能做">要用哪家 AI？</a> ·
  <a href="#快速開始">快速開始</a> ·
  <a href="#能做什麼">能做什麼</a> ·
  <a href="#怎麼開口">怎麼開口</a> ·
  <a href="#用它做的遊戲">做出來的遊戲</a> ·
  <a href="#所有頁面">所有頁面</a> ·
  <a href="./CHANGELOG.md">更新紀錄</a>
</p>

https://github.com/user-attachments/assets/291156b2-5cc5-48bb-abd3-f28af9187d18

<p align="center">
  影片裡的場景、主角、魔王、裝備和特效，都是用 ASF 做的（1 分 52 秒，有聲音）。
  <br />
  Claude 指揮、Codex 作畫，部分動作參考 Grok 影片。
</p>

<p align="center">
  <a href="https://bones.suixu.ai/?lang=zh&amp;from=readme-zh-tw"><img src="./src/bones/giant.webp" alt="遊戲畫面：框框選中石頭巨人的手臂，一把和舞台一樣長的光劍把它打斷，小鐵匠把它打成武器，再問玩家要不要換上新的刀" width="410" /></a>
  <a href="https://bones.suixu.ai/?lang=zh&amp;from=readme-zh-tw"><img src="./src/bones/beetle.webp" alt="第二隻魔王是背著書櫃的甲蟲，在沙漠裡的圖書館廢墟掀起發光的墨水浪；接著一陣書頁風暴把牠打散" width="410" /></a>
  <br />
  <a href="https://bones.suixu.ai/?lang=zh&amp;from=readme-zh-tw"><strong>▶ 影片裡的遊戲《百骸》，用瀏覽器就能試玩</strong></a>
  <br />
  免費試玩，有兩隻魔王，中英文都有。這是我們自己還在開發的遊戲，程式和美術不屬於這個 repository，也不在它的授權範圍裡。
</p>

<p align="center">
  <strong>不想裝東西？</strong>我們在考慮做網頁版：打一句話，拿到一個動作齊全的角色。<a href="https://asf.suixu.ai/?lang=zh&amp;from=readme-zh-tw"><strong>你會用嗎？3 個問題 →</strong></a>
  <br />
  <strong>想把 ASF 放進你的產品？</strong>我們可以幫你調整和維護。<a href="https://x.com/0x0funky"><strong>在 X 上找我們聊</strong></a>，或寫信到 <a href="mailto:hello@suixu.ai"><strong>hello@suixu.ai</strong></a>。
</p>

## 只訂一家 AI 就能做

Codex、Grok、Antigravity，任何一家單獨就能做。Claude Code 很會指揮，但不會畫圖，所以要再配其中一家。

下面四種組合拿到同一張做好的 sprite 和同一個需求（飛踢），手上只有 ASF 的說明書：

<p align="center">
  <img src="./src/which-ai/fighters.webp" alt="綁著青綠色長辮子的格鬥家躍起，把稻草樁踢成兩截，同一招四個版本：Codex、Grok、Claude 加 Codex、Claude 加 Codex 加 Grok；先是遊戲速度，再慢慢放一次" width="820" />
</p>

| 你有的 AI | 誰做什麼 | 這個飛踢加上跑步，花了 |
|---|---|---|
| **Codex** | 自己指揮，自己畫。 | 6 張圖，13 分鐘 |
| **Grok** | 自己指揮，用它的影片模型做動作。 | 3 段影片，22 分鐘 |
| **Claude Code + Codex** | Claude 指揮，Codex 畫。 | 12 張圖，101 分鐘 |
| **Claude Code + Codex + Grok**<br />我們最推薦 | 動作看 Grok 的影片，每一格由 Codex 畫，Claude 指揮和檢查。 | 13 張圖加 2 段影片，65 分鐘 |
| **Antigravity** | 自己指揮，自己畫。我們試的是[另一個角色](./docs/zh-TW/which-ai.md#同一台機器人)。 | 2 張圖，23 分鐘；之後它的生圖額度就用完了 |

只給一句話也可以。下面兩隻水獺，從角色到揮斧，各由一家 AI 單獨做完，給的就是這一句：*"A stout otter lumberjack in a checked shirt with a big axe, true pixel art for a side-view action game: standing and breathing, and one heavy blow with the axe."*

<p align="center">
  <img src="./src/which-ai/otters.webp" alt="兩隻穿格子襯衫的水獺伐木工用斧頭劈開木頭：Codex 做的比較壯、戴黃帽子，Grok 做的比較瘦、沒戴帽子" width="820" />
  <br />
  <sub>Codex：5 張圖，13 分鐘。Grok：6 張圖加 1 段影片，30 分鐘。</sub>
</p>

<sub>每一組只做一次，只是讓你看看各自做得到什麼，不是排名。舞台、木樁和木頭、燈光、打擊特效、慢動作是我們加的。</sub>

**想用我們推薦的組合**：在同一台電腦登入 Codex 和 Grok 的 CLI，然後在 Claude Code 裡說：

```text
Use $video2dsprite and $generate2dsprite on my finished sprite hero.png: [the move, from the
wind-up to the way back to standing]. Take the movement from a Grok clip, then have Codex paint
every drawing clean on the sprite's own dots. Show me the frames you chose before you paint.
```

[每一家會什麼、不會什麼，推薦的組合怎麼運作，每一次的數字和缺點 →](./docs/zh-TW/which-ai.md)

## 快速開始

**1. 安裝。** Claude Code 用 plugin：

```bash
claude plugin marketplace add 0x0funky/agent-sprite-forge --sparse .claude-plugin skills
claude plugin install agent-sprite-forge@agent-sprite-forge
python -m pip install "numpy>=1.26" "Pillow>=10.1" "scipy>=1.11"
```

Codex、Grok、Antigravity：

```bash
git clone https://github.com/0x0funky/agent-sprite-forge.git
cd agent-sprite-forge
python -m pip install -r requirements.txt
python tools/install_skills.py --apply --host codex    # Grok 用 --host grok，Antigravity 用 --host agents
```

**2. 開一個新的 session**，直接說你要什麼。Agent 會用你已經登入的 Codex、Antigravity 或 Grok CLI 來畫；[API key](./docs/zh-TW/routes-and-keys.md#設定-api-key) 可以不設。

**3. 做某些東西才需要**：影片要 [ffmpeg](https://ffmpeg.org/) 5.1 以上；HD-2D 戰鬥和橫向捲軸要 [Blender](https://www.blender.org/download/) 4.2 以上（免費）。[所有需求](./docs/zh-TW/tools.md#需求)

## 能做什麼

<table>
  <tr>
    <td align="center" width="50%">
      <img src="./src/motion/fox.webp" alt="白髮狐耳的女劍士在滿月下的竹林棧道上蹲低、躍起、揮刀劈下；接著同一個跳劈再慢慢放一次" width="400" />
      <br />
      <strong><a href="./docs/zh-TW/moves-things-directions.md#一個動作是怎麼畫出來的">用說的做動作</a></strong>
      <br />
      <sub>說出會發生什麼事，生圖模型就把關鍵姿勢和中間的格子畫出來。不用影片，也不用骨架。</sub>
    </td>
    <td align="center" width="50%">
      <img src="./src/motion/things.webp" alt="條紋棚子的小吃推車和紅屋頂的水井在石板廣場上旋轉，一盞燈繞著它們走；兩樣東西都散成碎片，又合起來" width="400" />
      <br />
      <strong><a href="./docs/zh-TW/moves-things-directions.md#一個東西是怎麼做出來的">會轉、能打光、能打碎的東西</a></strong>
      <br />
      <sub>一張圖變成 32 個角度，加上一堆碎片。</sub>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="./src/motion/ways.webp" alt="同一個戴紅頭巾的小鐵匠圍成一圈，同時往八個方向走，一盞燈在中間繞" width="400" />
      <br />
      <strong><a href="./docs/zh-TW/moves-things-directions.md">八個方向</a></strong>
      <br />
      <sub>給俯視地圖用的小角色，站著和走路。</sub>
    </td>
    <td align="center" width="50%">
      <img src="./src/playable/painter-grass.webp" alt="小畫師在長草裡追水獺，草往兩旁讓開；旁邊有乾草捲、羽扇豆，還有一棵卡著風箏的樹" width="400" />
      <br />
      <strong><a href="./docs/zh-TW/playable-games.md">會動的地圖，能玩的遊戲</a></strong>
      <br />
      <sub>HD-2D 戰鬥、有真深度的橫向捲軸、有風有水有燈的地圖。成品都是一個 HTML 檔。</sub>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="./src/v040/aria-in-scene.gif" alt="Aria 跑過生成的草原背景，停下來刺出一劍，再繼續往前跑" width="400" />
      <br />
      <strong><a href="./docs/zh-TW/sprite-sets.md">一張原畫，做出整套動作</a></strong>
      <br />
      <sub>你核准一張圖，接著做出待機、走路、跑步、攻擊、跳躍、受擊，一個動作一支影片。HD 或像素都行。</sub>
    </td>
    <td align="center" width="50%">
      <img src="./src/pixel-v07/cast.gif" alt="神社護衛劍士、流浪女劍士、拿著槌子的 Forge Bot 和戴斗笠的狸貓妖站在夕陽下的戰場上待機：身體上下起伏一個像素，頭髮、緞帶、天線和尾巴輕輕飄動" width="400" />
      <br />
      <strong><a href="./docs/zh-TW/pixel-styles.md">AI 圖轉真像素</a></strong>
      <br />
      <sub>真正的 1x sprite，全部對齊同一個網格，畫風可以照一張你喜歡的圖。</sub>
    </td>
  </tr>
</table>

還有：[地圖](./docs/zh-TW/maps.md)（含碰撞，可匯出到 Tiled、Godot 4、LDtk）、圖示、道具和特效。

## 怎麼開口

把方括號換成你自己的世界，缺什麼 agent 會問。

```text
Use $generate2dsprite to make a master still of [who] for a 2D [kind of game], side view, facing
right. Show me three takes. Then use $video2dsprite to turn the one I approve into idle, run,
attack and hurt, and export it for Godot.
```

```text
Use $generate2dsprite on my finished sprite hero.png and let the image model design an attack
from key drawings, no video clip: [what happens, from the wind-up to the way back to standing,
and what each hand does]. Show me the six key drawings before you go on.
```

```text
Use $generate2dsprite to make [two or three things] that turn, take light and break, in the
manner of style.png, as my game sees them from above at a slant.
```

```text
Use $generate2dmap to make a living map from above that I can walk through in the browser: [a
place], [when], made of [two or three materials]. Only there one finds [three things].
```

```text
Use $generate2dmap to make an HD-2D boss battle I can play in the browser: [who] against [what],
in [where and when]. [Which parts of it] can break off, and then it fights in another way. First
show me four manners to choose from.
```

[更多 prompt →](./docs/zh-TW/prompts.md)

## 怎麼運作

1. **你說想要什麼。** 缺什麼 agent 會問，再規劃大小、視角和動作。
2. **AI 畫出來**，就用你本來有的那一家。第一張圖你點頭了，才往下做。
3. **工具負責量和修**：去背、像素網格、大小、顏色、時間，還有腳不能滑。只有畫壞的那一格重畫。
4. **你拿到引擎能用的檔案**：PNG 和 sprite sheet（含時間）、Aseprite、Godot 4、網頁用的 WebM 和 MP4；地圖有 Tiled 和 LDtk；能玩的頁面是一個 HTML 檔。

三件事先知道。手和臉請自己看，工具判斷不了。能玩的頁面是網頁，不是引擎專案，目前只在一台 Windows 電腦的 Chrome 和 Edge 上試過。哪些證明過、哪些還沒有，寫在[已知限制](./docs/known-limitations.md)（英文）。

## 用它做的遊戲

影片裡的[《百骸》](https://bones.suixu.ai/?lang=zh&from=readme-zh-tw)是我們自己做的：選要打斷魔王的哪個部位，拿去打造，再帶著它打下一隻。下面三個也是：HD-2D Boss 戰、雨夜港口的橫向捲軸、有一小段故事的俯視地圖（[怎麼做的](./docs/zh-TW/playable-games.md)）。你做出來的不會長得像它們，因為 ASF [沒有自己的畫風](./docs/zh-TW/playable-games.md#做出來的是你的世界不是我們的)。

<p align="center">
  <img src="./src/playable/giant.webp" alt="狐狸女劍士對石燈籠巨人射出三發狐火；巨人的手臂連同手上的柱子一起斷掉，於是改吐藍色火焰，她跳過火焰反擊" width="410" />
  <img src="./src/playable/street.webp" alt="穿黃色雨衣的少年信差在雨夜的港口街上奔跑，用雨傘對付青蛙和燈籠鬼，經過茶館和有條紋遮陽棚的商店" width="410" />
  <br />
  <img src="./src/playable/painter-day.webp" alt="戴草帽、揹大畫筆的小畫師走過瀑布下的木橋，在草原小路上邊走邊畫，再鑽進會往兩旁讓開的長草" width="410" />
  <img src="./src/playable/painter-night.webp" alt="黑暗的森林裡，小畫師在燈籠花腳邊畫上光；花一朵朵打開發亮，周圍的顏色也回來了" width="410" />
  <br />
  ▶ 更多影片：<a href="https://github.com/0x0funky/agent-sprite-forge/releases/tag/v1.1.0">v1.1 新在哪裡（75 秒）</a> · <a href="https://github.com/0x0funky/agent-sprite-forge/releases/tag/v1.1.2">各家 AI 做得到什麼（66 秒）</a> · <a href="https://github.com/0x0funky/agent-sprite-forge/releases/tag/v1.0.0">這三個遊戲（1 分 43 秒）</a>
</p>

<p align="center">
  <a href="./docs/zh-TW/showcase.md"><img src="./src/which-ai/earlier.webp" alt="三個早期作品：站在熔岩石之間的狐狸法師、有河流的塔防地圖、在城堡廢墟裡面對冰龍的小隊" width="820" /></a>
  <br />
  <a href="./docs/zh-TW/showcase.md">更早的遊戲和素材 →</a>
</p>

## 所有頁面

| 頁面 | 裡面有什麼 |
|---|---|
| [你有哪家 AI？](./docs/zh-TW/which-ai.md) | 所有比較，附數字和缺點 |
| [用說的做動作、會呼吸的待機、會轉的東西、八個方向](./docs/zh-TW/moves-things-directions.md) | v1.1 的新功能；待機是 v1.2 新加的 |
| [從一個角色，到能玩的遊戲](./docs/zh-TW/playable-games.md) | v1.0 的新功能：HD-2D 戰鬥、橫向捲軸、會動的地圖 |
| [像素風格](./docs/zh-TW/pixel-styles.md) | 真像素（v0.7）、pixel looks（v0.6）、hibit 和它的特效（v0.5） |
| [一張原畫，做出整套動作](./docs/zh-TW/sprite-sets.md) | 用影片的做法（v0.4），一步一步來，還有引擎匯出 |
| [地圖](./docs/zh-TW/maps.md) | 地圖種類、檢查、匯出 |
| [生成路徑、供應商與 API key](./docs/zh-TW/routes-and-keys.md) | 用哪些生圖和影片模型、先後順序、key、花費 |
| [安裝、skills、工具、需求](./docs/zh-TW/tools.md) | 整包裡有什麼 |
| [建議 prompt](./docs/zh-TW/prompts.md) | 直接複製 |
| [早期版本做的遊戲和素材](./docs/zh-TW/showcase.md) | 遊戲原型、特效圖、用程式畫的素材 |
| [實測紀錄](./docs/validation-2026-12-27.md)、[更早的](./docs/validation-2026-10-06.md)、[已知限制](./docs/known-limitations.md) | 試過什麼、沒試過什麼（英文） |

## 授權和致謝

**授權：** MIT，見 [LICENSE](./LICENSE)。它涵蓋這個 repository 的程式和文件，不涵蓋你用它生成的東西：AI 模型做的圖和影片，照該供應商的條款。請不要描摹、也不要用 prompt 生成不屬於你的角色或真人。

**第三方：** 選用的像素特效會執行 Patch 做的 [pixelfx](https://github.com/patch-gg/pixelfx)，那是獨立的 MIT 專案，要自己 clone，這裡沒有內含。每次輸出都會寫一份 `CREDITS.txt`：請和圖放在一起，並在遊戲裡標示 pixelfx。pixelfx 本身另外致謝 Hugo Duprez 的 Sprite Fusion 像素特效（MIT）和 rehan-remade 的 Hollow Crown（MIT）。我們 hibit 圖片裡的特效出處在 [CREDITS-pixelfx.txt](./src/hibit/CREDITS-pixelfx.txt)。完整說明見 [THIRD_PARTY_NOTICES.md](./THIRD_PARTY_NOTICES.md)。

## Star 歷史

<a href="https://www.star-history.com/?repos=0x0funky%2Fagent-sprite-forge&type=date&legend=top-left">
 <picture>
   <source media="(prefers-color-scheme: dark)" srcset="https://api.star-history.com/chart?repos=0x0funky/agent-sprite-forge&type=date&theme=dark&legend=top-left" />
   <source media="(prefers-color-scheme: light)" srcset="https://api.star-history.com/chart?repos=0x0funky/agent-sprite-forge&type=date&legend=top-left" />
   <img alt="Star History Chart" src="https://api.star-history.com/chart?repos=0x0funky/agent-sprite-forge&type=date&legend=top-left" />
 </picture>
</a>

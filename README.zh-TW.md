語言：[English](./README.md) | [繁體中文](./README.zh-TW.md) | [简体中文](./README.zh-CN.md) | [日本語](./README.ja.md) | [한국어](./README.ko.md) | [Français](./README.fr.md) | [Tiếng Việt](./README.vi.md) | [Türkçe](./README.tr.md)

<p align="center">
  <img src="./src/banner.png" alt="Agent Sprite Forge" width="840" />
</p>

<p align="center">
  <a href="https://trendshift.io/repositories/42911?utm_source=repository-badge&amp;utm_medium=badge&amp;utm_campaign=badge-repository-42911" target="_blank" rel="noopener noreferrer"><img src="https://trendshift.io/api/badge/repositories/42911" alt="0x0funky%2Fagent-sprite-forge | Trendshift" width="250" height="55"/></a>
  <img src="./src/trending/week-1.svg" alt="GitHub Trending: #1 repository of the week (1 January 2027)" width="250" height="55"/>
</p>

<p align="center">
  <strong>讓 AI agent 做 2D 遊戲美術的 skills，畫風你決定：角色、動作、地圖，還有用瀏覽器就能玩的遊戲。</strong>
  <br />
  Claude Code、Codex、Grok、Antigravity 都能用。<a href="#只訂一家-ai-就能做">只訂一家 AI 就能做</a>，不用 API key。
  <br />
  <strong>安裝</strong>，再開一個新的對話，說出你要什麼。<a href="#快速開始">Plugin 和其他裝法</a>
</p>

```bash
npx skills add 0x0funky/agent-sprite-forge -g --skill "*" -a claude-code codex
```

https://github.com/user-attachments/assets/291156b2-5cc5-48bb-abd3-f28af9187d18

<p align="center">
  影片裡的場景、主角、魔王、裝備和特效，都是用 ASF 做的（1 分 52 秒，有聲音）。
  <br />
  Claude 指揮、Codex 作畫，部分動作參考 Grok 影片。
</p>

<p align="center">
  <a href="https://www.spritefusion.com/claude-pixel-art-skill?utm_source=github&amp;utm_medium=display&amp;utm_campaign=agent-sprite-forge">
    <img src="./src/sponsors/spritefusion.png" width="720" alt="Sprite Fusion: pixel art models for sprites and animations" />
  </a>
  <br />
  <sub>Sponsored · <a href="https://www.spritefusion.com/claude-pixel-art-skill?utm_source=github&amp;utm_medium=display&amp;utm_campaign=agent-sprite-forge">Sprite Fusion</a></sub>
</p>

<p align="center">
  <a href="https://bones.suixu.ai/?lang=zh&amp;from=readme-zh-tw"><img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/bones/giant.webp" alt="遊戲畫面：框框選中石頭巨人的手臂，一把和舞台一樣長的光劍把它打斷，小鐵匠把它打成武器，再問玩家要不要換上新的刀" width="410" /></a>
  <a href="https://bones.suixu.ai/?lang=zh&amp;from=readme-zh-tw"><img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/bones/beetle.webp" alt="第二隻魔王是背著書櫃的甲蟲，在沙漠裡的圖書館廢墟掀起發光的墨水浪；接著一陣書頁風暴把牠打散" width="410" /></a>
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

<p align="center">
  <a href="#一場戰鬥八種畫風">八種畫風</a> ·
  <a href="#影片裡的每一樣分開看">動圖展示</a> ·
  <a href="#只訂一家-ai-就能做">要用哪家 AI？</a> ·
  <a href="#怎麼開口">怎麼開口</a> ·
  <a href="#用它做的遊戲">做出來的遊戲</a> ·
  <a href="#所有頁面">所有頁面</a>
</p>

## 一場戰鬥，八種畫風

想要什麼畫風，用說的，或給一張圖。下面是同一個獵人打同一隻魔獸，做成八種畫風：人物、場景、動作、特效，每一種都重新畫過。

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/styles/fight-zh.webp" alt="拿長刀的獵人在結冰的瀑布前，衝向一隻頂著鹿頭骨和冰角的巨熊。每砍一刀就打開一個圓圈，圈裡同一場戰鬥換成下一種畫風：8 位元、16 位元、掌機可愛風、Hi-bit、HD-2D、精緻手遊、黑白兩色、水墨" width="820" />
  <br />
  <strong>每砍一刀，就打開下一種畫風</strong>
  <br />
  Claude 指揮、修圖，Codex 作畫，沒用影片模型。
</p>

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/styles/8-bit.webp" alt="8 位元的戰鬥：黑色天空、紫色山壁、亮藍色冰瀑；魔獸揮爪，獵人跳開後一刀砍回去" width="410" />
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/styles/16-bit.webp" alt="同一場戰鬥，16 位元：傍晚的天空、積雪的褐色山壁、深深淺淺的藍色冰瀑" width="410" />
  <br />
  <strong>8 位元、16 位元</strong>
  <br />
  8 位元的獵人只有 29 像素高、8 種顏色；16 位元的 48 像素高、44 種顏色。
</p>

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/styles/handheld.webp" alt="同一場戰鬥，掌機可愛風：獵人的頭很大，魔獸圓滾滾的，毛是奶油色" width="410" />
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/styles/hi-bit.webp" alt="同一場戰鬥，大顆而安靜的像素；營火的光在岩石、雪地和人物身上移動" width="410" />
  <br />
  <strong>掌機可愛風、Hi-bit</strong>
  <br />
  一張頭大、顏色清爽，小螢幕也看得清楚；一張是大顆的像素，火光會在人身上移動。
</p>

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/styles/hd-2d.webp" alt="同一場戰鬥，站在有景深的舞台上：發亮的冰瀑、深色的松樹，最前面的雪微微模糊" width="410" />
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/styles/mobile-rpg.webp" alt="同一場戰鬥，像素更小：一束一束的長毛、皮帶，冰瀑上滿是細線" width="410" />
  <br />
  <strong>HD-2D、精緻手遊</strong>
  <br />
  一張是像素人物站上有真實景深的舞台；一張像素更小，每條皮帶、每撮毛都畫出來。
</p>

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/styles/1-bit.webp" alt="同一場戰鬥，只有兩種顏色：米白和很深的藍黑" width="410" />
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/styles/ink.webp" alt="同一場戰鬥，像畫在紙上的水墨，只有黑和灰；火、腰帶和刀光是紅色" width="410" />
  <br />
  <strong>黑白兩色、水墨</strong>
  <br />
  一張只有兩種顏色，中間沒有灰；一張用像素畫出筆觸，全圖只有一種紅。
</p>

這是我們試過的八種，不是選單：ASF [沒有自己的畫風](./docs/zh-TW/playable-games.md#做出來的是你的世界不是我們的)。agent 會先把你遊戲裡的一個小場景畫成三、四種畫風，你挑一種，之後都照它畫。[八種是怎麼做的](./docs/zh-TW/pixel-styles.md#一場戰鬥八種畫風)。運鏡，還有 Hi-bit 那張會動的光，是我們另外寫的小程式，不是 ASF 的功能。

https://github.com/user-attachments/assets/3a7fe5c2-d9a4-46ab-bc50-c9b7d0e7fcdd

<p align="center">
  整場戰鬥的影片（1 分 1 秒，有聲音）。
</p>

## 影片裡的每一樣，分開看

最上面那支影片裡的東西，一樣一樣拆開放在這裡，圖會自己動，不用按播放。美術取自我們開發中的遊戲《百骸》，由程式安排演出。

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/film/layers-zh.webp" alt="滿月下的魔王戰像扇子一樣展開成十一片，每一片輪流亮起並標出名字，從遠景到特效，最後又合成一張圖" width="820" />
  <br />
  <strong>一場戰鬥，11 層</strong>
  <br />
  遠景、地面、鳥居、神木、石燈、花草、月亮、魔王、夥伴、主角、特效，拆開再合起來。 <a href="./docs/zh-TW/playable-games.md">怎麼做的</a>
</p>

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/film/shrine-zh.webp" alt="同一座有紅色鳥居的神社出現四次：原畫、灰階的深度、彩色的凹凸，最後是月光和石燈照亮的樣子" width="410" />
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/film/library.webp" alt="夕陽下沙漠裡的圖書館廢墟，鏡頭慢慢往三座拱門靠近" width="410" />
  <br />
  <strong>平面的畫，也能打光</strong>
  <br />
  神社：先是原畫，再來是深度、凹凸，最後打光。第二個場景是沙漠裡的圖書館。 <a href="./docs/zh-TW/playable-games.md#一張畫變出真的深度">怎麼做的</a>
</p>

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/film/idle.webp" alt="主角站在水面上，身後是巨大的月亮，肩上扛著發光的刀；胸口、腰、外套和頭髮都隨著呼吸起伏" width="410" />
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/film/outfits.webp" alt="十五個主角排成三排，三套衣服各配五把武器，全部都在呼吸" width="410" />
  <br />
  <strong>站著，也在呼吸</strong>
  <br />
  整個身體都在動，不是只有圍巾。3 套衣服配 5 把武器，共 15 種待機。 <a href="./docs/zh-TW/moves-things-directions.md#會呼吸的待機">怎麼做的</a>
</p>

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/film/blows.webp" alt="十五個主角依武器輪流出招，最後一起躍上夜空，落地時炸開金色和藍色的火光" width="410" />
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/film/effects.webp" alt="水面上只有特效：火環、月牙形的光、藍色火柱、爆炸、書頁扇形，還有墜落的太陽" width="410" />
  <br />
  <strong>每把武器，打法都不同</strong>
  <br />
  劍、刀、錘、槍、扇輪流出招，最後 15 個人一起躍起。火、光、書頁都是獨立的特效。
</p>

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/film/drawings.webp" alt="拿刀躍起的八格排成一道弧線，主角接著照順序跑過去、揮下；拿錘子重擊的八格也一樣" width="820" />
  <br />
  <strong>一個動作，一格一格看</strong>
  <br />
  先挑八格並排，再連起來播。每一格都是 AI 畫的。 <a href="./docs/zh-TW/moves-things-directions.md#一個動作是怎麼畫出來的">怎麼做的</a>
</p>

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/film/great-1.webp" alt="在神社對石頭巨人的六個大招：和舞台一樣長的火焰劍、一瞬間的連斬、火焰旋風、從天而降的劍、劃過月亮的一刀，以及墜落的太陽" width="410" />
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/film/great-2.webp" alt="在圖書館對甲蟲的四個大招：兩道交叉的光、書頁組成的刃、一記明亮的突刺，以及書頁風暴" width="410" />
  <br />
  <strong>10 種大招</strong>
  <br />
  神社 6 招、圖書館 4 招，光和特效各不相同。
</p>

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/film/colossus.webp" alt="石頭巨人先是睡著，接著醒來站起；握著柱子的手、石燈的屋頂和一條腿先後被打斷，每斷一次站姿就不一樣" width="410" />
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/film/colossus-attacks.webp" alt="巨人揮下柱子、踏出一路藍火、射出光束、衝撞，最後召喚藍色火柱" width="410" />
  <br />
  <strong>石燈巨像</strong>
  <br />
  睡著也在呼吸。打斷手、燈或腳，待機就跟著變。牠有 5 種攻擊。
</p>

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/film/beetle.webp" alt="背著書櫃的甲蟲先後失去角、一隻前腳和一扇書櫃門" width="410" />
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/film/beetle-attacks.webp" alt="甲蟲用角突刺、踏起沙塵、打開書櫃吞書、衝撞，最後掀起發光的墨水浪" width="410" />
  <br />
  <strong>墨甲書蟲</strong>
  <br />
  角、前腳、書櫃門都打得斷，斷了待機就跟著變。牠也有 5 種攻擊，最後一招是墨海。
</p>

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/film/gear.webp" alt="五把武器一把接一把直立落在水面，接著二十四個小圖示在上方出現" width="410" />
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/film/companions.webp" alt="九個小夥伴站在水面上，有石狐、石鷹、小燈靈、紙龍和小鐵匠等，一個接一個出招" width="410" />
  <br />
  <strong>裝備和夥伴</strong>
  <br />
  5 把武器、24 個圖示。9 個夥伴，各有自己的待機和招式。
</p>

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/film/everyone.webp" alt="四十六個角色在水面上排成好幾排，有甲蟲、石頭巨人、主角和夥伴，全部都在呼吸；燈光熄滅後又一排一排亮起" width="820" />
  <br />
  <strong>46 種待機，同時呼吸</strong>
  <br />
  影片裡的角色，全部在這張。
</p>

## 只訂一家 AI 就能做

Codex、Grok、Antigravity，任何一家單獨就能做。Claude Code 很會指揮，但不會畫圖，所以要再配其中一家。

下面四種組合拿到同一張做好的 sprite 和同一個需求（飛踢），手上只有 ASF 的說明書：

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/which-ai/fighters.webp" alt="綁著青綠色長辮子的格鬥家躍起，把稻草樁踢成兩截，同一招四個版本：Codex、Grok、Claude 加 Codex、Claude 加 Codex 加 Grok；先是遊戲速度，再慢慢放一次" width="820" />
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
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/which-ai/otters.webp" alt="兩隻穿格子襯衫的水獺伐木工用斧頭劈開木頭：Codex 做的比較壯、戴黃帽子，Grok 做的比較瘦、沒戴帽子" width="820" />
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

**1. 安裝。** 選一種方式。

**四家 agent 一次裝好**（需要 [Node.js](https://nodejs.org/)）

```bash
npx skills add 0x0funky/agent-sprite-forge -g --skill "*" -a claude-code codex
python -m pip install "numpy>=1.26" "Pillow>=10.1" "scipy>=1.11"
```

Grok 和 Antigravity 讀的是和 Codex 同一個資料夾（`~/.agents/skills`）。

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

沒有 Node.js，或只想裝在一個專案裡：[其他裝法](./docs/zh-TW/tools.md#安裝)。

**2. 開一個新的 session**，直接說你要什麼。Agent 會用你已經登入的 Codex、Antigravity 或 Grok CLI 來畫；[API key](./docs/zh-TW/routes-and-keys.md#設定-api-key) 可以不設。

**3. 做某些東西才需要**：影片要 [ffmpeg](https://ffmpeg.org/) 5.1 以上；HD-2D 戰鬥和橫向捲軸要 [Blender](https://www.blender.org/download/) 4.2 以上（免費）。[所有需求](./docs/zh-TW/tools.md#需求)

## 能做什麼

<table>
  <tr>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/motion/fox.webp" alt="白髮狐耳的女劍士在滿月下的竹林棧道上蹲低、躍起、揮刀劈下；接著同一個跳劈再慢慢放一次" width="400" />
      <br />
      <strong><a href="./docs/zh-TW/moves-things-directions.md#一個動作是怎麼畫出來的">用說的做動作</a></strong>
      <br />
      <sub>說出會發生什麼事，生圖模型就把關鍵姿勢和中間的格子畫出來。不用影片，也不用骨架。</sub>
    </td>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/motion/things.webp" alt="條紋棚子的小吃推車和紅屋頂的水井在石板廣場上旋轉，一盞燈繞著它們走；兩樣東西都散成碎片，又合起來" width="400" />
      <br />
      <strong><a href="./docs/zh-TW/moves-things-directions.md#一個東西是怎麼做出來的">會轉、能打光、能打碎的東西</a></strong>
      <br />
      <sub>一張圖變成 32 個角度，加上一堆碎片。</sub>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/motion/ways.webp" alt="同一個戴紅頭巾的小鐵匠圍成一圈，同時往八個方向走，一盞燈在中間繞" width="400" />
      <br />
      <strong><a href="./docs/zh-TW/moves-things-directions.md">八個方向</a></strong>
      <br />
      <sub>給俯視地圖用的小角色，站著和走路。</sub>
    </td>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/painter-grass.webp" alt="小畫師在長草裡追水獺，草往兩旁讓開；旁邊有乾草捲、羽扇豆，還有一棵卡著風箏的樹" width="400" />
      <br />
      <strong><a href="./docs/zh-TW/playable-games.md">會動的地圖，能玩的遊戲</a></strong>
      <br />
      <sub>HD-2D 戰鬥、有真深度的橫向捲軸、有風有水有燈的地圖。成品都是一個 HTML 檔。</sub>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/v040/aria-in-scene.gif" alt="Aria 跑過生成的草原背景，停下來刺出一劍，再繼續往前跑" width="400" />
      <br />
      <strong><a href="./docs/zh-TW/sprite-sets.md">一張原畫，做出整套動作</a></strong>
      <br />
      <sub>你核准一張圖，接著做出待機、走路、跑步、攻擊、跳躍、受擊，一個動作一支影片。HD 或像素都行。</sub>
    </td>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/pixel-v07/cast.gif" alt="神社護衛劍士、流浪女劍士、拿著槌子的 Forge Bot 和戴斗笠的狸貓妖站在夕陽下的戰場上待機：身體上下起伏一個像素，頭髮、緞帶、天線和尾巴輕輕飄動" width="400" />
      <br />
      <strong><a href="./docs/zh-TW/pixel-styles.md">AI 圖轉真像素</a></strong>
      <br />
      <sub>真正的 1x sprite，全部對齊同一個網格，畫風可以照一張你喜歡的圖。</sub>
    </td>
  </tr>
</table>

還有：[地圖](./docs/zh-TW/maps.md)（含碰撞，可匯出到 Tiled、Godot 4、LDtk）、圖示、道具和特效。

**放進引擎**：角色和特效可以連同動畫匯出到 Godot 4 和 Unity（[做法](./skills/generate2dsprite/references/engine-export.md#manual-import-checklist)，英文）。Unity 附匯入腳本，選單按一下，圖就切好、動畫也做好（在 Unity 6000.4.4f1 試過）。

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
4. **你拿到引擎能用的檔案**：PNG 和 sprite sheet（含時間）、Aseprite、Godot 4、Unity、網頁用的 WebM 和 MP4；地圖有 Tiled 和 LDtk；能玩的頁面是一個 HTML 檔。

三件事先知道。手和臉請自己看，工具判斷不了。能玩的頁面是網頁，不是引擎專案，目前只在一台 Windows 電腦的 Chrome 和 Edge 上試過。哪些證明過、哪些還沒有，寫在[已知限制](./docs/known-limitations.md)（英文）。

## 用它做的遊戲

影片裡的[《百骸》](https://bones.suixu.ai/?lang=zh&from=readme-zh-tw)是我們自己做的：選要打斷魔王的哪個部位，拿去打造，再帶著它打下一隻。下面三個也是：HD-2D Boss 戰、雨夜港口的橫向捲軸、有一小段故事的俯視地圖（[怎麼做的](./docs/zh-TW/playable-games.md)）。你做出來的不會長得像它們，因為 ASF [沒有自己的畫風](./docs/zh-TW/playable-games.md#做出來的是你的世界不是我們的)。

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/giant.webp" alt="狐狸女劍士對石燈籠巨人射出三發狐火；巨人的手臂連同手上的柱子一起斷掉，於是改吐藍色火焰，她跳過火焰反擊" width="410" />
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/street.webp" alt="穿黃色雨衣的少年信差在雨夜的港口街上奔跑，用雨傘對付青蛙和燈籠鬼，經過茶館和有條紋遮陽棚的商店" width="410" />
  <br />
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/painter-day.webp" alt="戴草帽、揹大畫筆的小畫師走過瀑布下的木橋，在草原小路上邊走邊畫，再鑽進會往兩旁讓開的長草" width="410" />
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/painter-night.webp" alt="黑暗的森林裡，小畫師在燈籠花腳邊畫上光；花一朵朵打開發亮，周圍的顏色也回來了" width="410" />
  <br />
  ▶ 更多影片：<a href="https://github.com/0x0funky/agent-sprite-forge/releases/tag/v1.1.0">v1.1 新在哪裡（75 秒）</a> · <a href="https://github.com/0x0funky/agent-sprite-forge/releases/tag/v1.1.2">各家 AI 做得到什麼（66 秒）</a> · <a href="https://github.com/0x0funky/agent-sprite-forge/releases/tag/v1.0.0">這三個遊戲（1 分 43 秒）</a>
</p>

<p align="center">
  <a href="./docs/zh-TW/showcase.md"><img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/which-ai/earlier.webp" alt="三個早期作品：站在熔岩石之間的狐狸法師、有河流的塔防地圖、在城堡廢墟裡面對冰龍的小隊" width="820" /></a>
  <br />
  <a href="./docs/zh-TW/showcase.md">更早的遊戲和素材 →</a>
</p>

## 所有頁面

| 頁面 | 裡面有什麼 |
|---|---|
| [你有哪家 AI？](./docs/zh-TW/which-ai.md) | 所有比較，附數字和缺點 |
| [用說的做動作、會呼吸的待機、會轉的東西、八個方向](./docs/zh-TW/moves-things-directions.md) | v1.1 的新功能；待機是 v1.2 新加的 |
| [從一個角色，到能玩的遊戲](./docs/zh-TW/playable-games.md) | v1.0 的新功能：HD-2D 戰鬥、橫向捲軸、會動的地圖 |
| [像素風格](./docs/zh-TW/pixel-styles.md) | 八種畫風的做法、真像素（v0.7）、pixel looks（v0.6）、hibit 和它的特效（v0.5） |
| [一張原畫，做出整套動作](./docs/zh-TW/sprite-sets.md) | 用影片的做法（v0.4），一步一步來，還有引擎匯出 |
| [地圖](./docs/zh-TW/maps.md) | 地圖種類、檢查、匯出 |
| [生成路徑、供應商與 API key](./docs/zh-TW/routes-and-keys.md)、[隱私說明（英文）](./docs/privacy.md) | 用哪些生圖和影片模型、先後順序、key、花費 |
| [安裝、skills、工具、需求](./docs/zh-TW/tools.md) | 整包裡有什麼 |
| [建議 prompt](./docs/zh-TW/prompts.md) | 直接複製 |
| [早期版本做的遊戲和素材](./docs/zh-TW/showcase.md) | 遊戲原型、特效圖、用程式畫的素材 |
| [實測紀錄](./docs/validation-2026-12-27.md)、[更早的](./docs/validation-2026-10-06.md)、[已知限制](./docs/known-limitations.md) | 試過什麼、沒試過什麼（英文） |

## 授權和致謝

**授權：** MIT，見 [LICENSE](./LICENSE)。它涵蓋這個 repository 的程式和文件，不涵蓋你用它生成的東西：AI 模型做的圖和影片，照該供應商的條款。請不要描摹、也不要用 prompt 生成不屬於你的角色或真人。

**第三方：** 選用的像素特效會執行 Patch 做的 [pixelfx](https://github.com/patch-gg/pixelfx)，那是獨立的 MIT 專案，要自己 clone，這裡沒有內含。每次輸出都會寫一份 `CREDITS.txt`：請和圖放在一起，並在遊戲裡標示 pixelfx。pixelfx 本身另外致謝 Hugo Duprez 的 Sprite Fusion 像素特效（MIT）和 rehan-remade 的 Hollow Crown（MIT）。我們 hibit 圖片裡的特效出處在 [CREDITS-pixelfx.txt](https://github.com/0x0funky/agent-sprite-forge/blob/media/src/hibit/CREDITS-pixelfx.txt)。完整說明見 [THIRD_PARTY_NOTICES.md](./THIRD_PARTY_NOTICES.md)。

## Star 歷史

<a href="https://www.star-history.com/?repos=0x0funky%2Fagent-sprite-forge&type=date&legend=top-left">
 <picture>
   <source media="(prefers-color-scheme: dark)" srcset="https://api.star-history.com/chart?repos=0x0funky/agent-sprite-forge&type=date&theme=dark&legend=top-left" />
   <source media="(prefers-color-scheme: light)" srcset="https://api.star-history.com/chart?repos=0x0funky/agent-sprite-forge&type=date&legend=top-left" />
   <img alt="Star History Chart" src="https://api.star-history.com/chart?repos=0x0funky/agent-sprite-forge&type=date&legend=top-left" />
 </picture>
</a>

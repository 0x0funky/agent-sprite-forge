语言：[English](./README.md) | [繁體中文](./README.zh-TW.md) | [简体中文](./README.zh-CN.md) | [日本語](./README.ja.md) | [한국어](./README.ko.md) | [Français](./README.fr.md) | [Tiếng Việt](./README.vi.md) | [Türkçe](./README.tr.md)

<p align="center">
  <img src="./src/banner.png" alt="Agent Sprite Forge" width="840" />
</p>

<p align="center">
  <a href="https://trendshift.io/repositories/42911?utm_source=repository-badge&amp;utm_medium=badge&amp;utm_campaign=badge-repository-42911" target="_blank" rel="noopener noreferrer"><img src="https://trendshift.io/api/badge/repositories/42911" alt="0x0funky%2Fagent-sprite-forge | Trendshift" width="250" height="55"/></a>
  <img src="./src/trending/week-1.svg" alt="GitHub Trending: #1 repository of the week (1 January 2027)" width="250" height="55"/>
</p>

<p align="center">
  <strong>让 AI agent 做 2D 游戏美术的 skills，画风你决定：角色、动作、地图，还有用浏览器就能玩的游戏。</strong>
  <br />
  Claude Code、Codex、Grok、Antigravity 都能用。<a href="#只订一家-ai-就能做">只订一家 AI 就能做</a>，不用 API key。
  <br />
  <strong>安装</strong>，再开一个新的对话，说出你要什么。<a href="#快速开始">插件和其他装法</a>
</p>

```bash
npx skills add 0x0funky/agent-sprite-forge -g --skill "*" -a claude-code codex
```

https://github.com/user-attachments/assets/291156b2-5cc5-48bb-abd3-f28af9187d18

<p align="center">
  视频里的场景、主角、魔王、装备和特效，都是用 ASF 做的（1 分 52 秒，有声音）。
  <br />
  Claude 指挥、Codex 作画，部分动作参考 Grok 视频。
</p>

<p align="center">
  <a href="https://www.spritefusion.com/claude-pixel-art-skill?utm_source=github&amp;utm_medium=display&amp;utm_campaign=agent-sprite-forge">
    <img src="./src/sponsors/spritefusion.png" width="720" alt="Sprite Fusion: pixel art models for sprites and animations" />
  </a>
  <br />
  <sub>Sponsored · <a href="https://www.spritefusion.com/claude-pixel-art-skill?utm_source=github&amp;utm_medium=display&amp;utm_campaign=agent-sprite-forge">Sprite Fusion</a></sub>
</p>

<p align="center">
  <a href="https://bones.suixu.ai/?lang=zh&amp;from=readme-zh-cn"><img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/bones/giant.webp" alt="游戏画面：框框选中石头巨人的手臂，一把和舞台一样长的光剑把它打断，小铁匠把它打成武器，再问玩家要不要换上新的刀" width="410" /></a>
  <a href="https://bones.suixu.ai/?lang=zh&amp;from=readme-zh-cn"><img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/bones/beetle.webp" alt="第二只魔王是背着书柜的甲虫，在沙漠里的图书馆废墟掀起发光的墨水浪；接着一阵书页风暴把它打散" width="410" /></a>
  <br />
  <a href="https://bones.suixu.ai/?lang=zh&amp;from=readme-zh-cn"><strong>▶ 视频里的游戏《百骸》，用浏览器就能试玩</strong></a>
  <br />
  免费试玩，有两只魔王，界面是繁体中文和英文。这是我们自己还在开发的游戏，代码和美术不属于这个 repository，也不在它的许可证范围里。
</p>

<p align="center">
  <strong>不想装东西？</strong>我们在考虑做网页版：打一句话，拿到一个动作齐全的角色。<a href="https://asf.suixu.ai/?lang=zh&amp;from=readme-zh-cn"><strong>你会用吗？3 个问题 →</strong></a>
  <br />
  <strong>想把 ASF 放进你的产品？</strong>我们可以帮你调整和维护。<a href="https://x.com/0x0funky"><strong>在 X 上找我们聊</strong></a>，或写信到 <a href="mailto:hello@suixu.ai"><strong>hello@suixu.ai</strong></a>。
</p>

<p align="center">
  <a href="#一场战斗八种画风">八种画风</a> ·
  <a href="#视频里的每一样分开看">动图展示</a> ·
  <a href="#只订一家-ai-就能做">要用哪家 AI？</a> ·
  <a href="#怎么开口">怎么开口</a> ·
  <a href="#用它做的游戏">做出来的游戏</a> ·
  <a href="#所有页面">所有页面</a>
</p>

## 一场战斗，八种画风

想要什么画风，用说的，或给一张图。下面是同一个猎人打同一只魔兽，做成八种画风：人物、场景、动作、特效，每一种都重新画过。

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/styles/fight-zh.webp" alt="拿长刀的猎人在结冰的瀑布前，冲向一只顶着鹿头骨和冰角的巨熊。每砍一刀就打开一个圆圈，圈里同一场战斗换成下一种画风：8 位、16 位、掌机可爱风、Hi-bit、HD-2D、精致手游、黑白两色、水墨" width="820" />
  <br />
  <strong>每砍一刀，就打开下一种画风</strong>
  <br />
  Claude 指挥、修图，Codex 作画，没用视频模型。
</p>

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/styles/8-bit.webp" alt="8 位的战斗：黑色天空、紫色山壁、亮蓝色冰瀑；魔兽挥爪，猎人跳开后一刀砍回去" width="410" />
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/styles/16-bit.webp" alt="同一场战斗，16 位：傍晚的天空、积雪的褐色山壁、深深浅浅的蓝色冰瀑" width="410" />
  <br />
  <strong>8 位、16 位</strong>
  <br />
  8 位的猎人只有 29 像素高、8 种颜色；16 位的 48 像素高、44 种颜色。
</p>

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/styles/handheld.webp" alt="同一场战斗，掌机可爱风：猎人的头很大，魔兽圆滚滚的，毛是奶油色" width="410" />
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/styles/hi-bit.webp" alt="同一场战斗，大颗而安静的像素；营火的光在岩石、雪地和人物身上移动" width="410" />
  <br />
  <strong>掌机可爱风、Hi-bit</strong>
  <br />
  一张头大、颜色清爽，小屏幕也看得清楚；一张是大颗的像素，火光会在人身上移动。
</p>

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/styles/hd-2d.webp" alt="同一场战斗，站在有景深的舞台上：发亮的冰瀑、深色的松树，最前面的雪微微模糊" width="410" />
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/styles/mobile-rpg.webp" alt="同一场战斗，像素更小：一束一束的长毛、皮带，冰瀑上满是细线" width="410" />
  <br />
  <strong>HD-2D、精致手游</strong>
  <br />
  一张是像素人物站上有真实景深的舞台；一张像素更小，每条皮带、每撮毛都画出来。
</p>

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/styles/1-bit.webp" alt="同一场战斗，只有两种颜色：米白和很深的蓝黑" width="410" />
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/styles/ink.webp" alt="同一场战斗，像画在纸上的水墨，只有黑和灰；火、腰带和刀光是红色" width="410" />
  <br />
  <strong>黑白两色、水墨</strong>
  <br />
  一张只有两种颜色，中间没有灰；一张用像素画出笔触，全图只有一种红。
</p>

这是我们试过的八种，不是菜单：ASF [没有自己的画风](./docs/playable-games.md#your-world-not-ours)。agent 会先把你游戏里的一个小场景画成三、四种画风，你挑一种，之后都照它画。[八种是怎么做的](./docs/pixel-styles.md#eight-styles-of-one-fight)（英文）。运镜，还有 Hi-bit 那张会动的光，是我们另外写的小程序，不是 ASF 的功能。

https://github.com/user-attachments/assets/3a7fe5c2-d9a4-46ab-bc50-c9b7d0e7fcdd

<p align="center">
  整场战斗的视频（1 分 1 秒，有声音）。
</p>

## 视频里的每一样，分开看

最上面那支视频里的东西，一样一样拆开放在这里，图会自己动，不用点播放。美术取自我们开发中的游戏《百骸》，由程序安排演出。

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/film/layers-zh.webp" alt="满月下的魔王战像扇子一样展开成十一片，每一片轮流亮起并标出名字，从远景到特效，最后又合成一张图" width="820" />
  <br />
  <strong>一场战斗，11 层</strong>
  <br />
  远景、地面、鸟居、神木、石灯、花草、月亮、魔王、伙伴、主角、特效，拆开再合起来。 <a href="./docs/zh-CN/more.md#v10-新功能从一个角色到能玩的游戏">怎么做的</a>
</p>

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/film/shrine-zh.webp" alt="同一座有红色鸟居的神社出现四次：原画、灰阶的深度、彩色的凹凸，最后是月光和石灯照亮的样子" width="410" />
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/film/library.webp" alt="夕阳下沙漠里的图书馆废墟，镜头慢慢往三座拱门靠近" width="410" />
  <br />
  <strong>平面的画，也能打光</strong>
  <br />
  神社：先是原画，再来是深度、凹凸，最后打光。第二个场景是沙漠里的图书馆。
</p>

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/film/idle.webp" alt="主角站在水面上，身后是巨大的月亮，肩上扛着发光的刀；胸口、腰、外套和头发都随着呼吸起伏" width="410" />
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/film/outfits.webp" alt="十五个主角排成三排，三套衣服各配五把武器，全部都在呼吸" width="410" />
  <br />
  <strong>站着，也在呼吸</strong>
  <br />
  整个身体都在动，不是只有围巾。3 套衣服配 5 把武器，共 15 种待机。 <a href="./docs/zh-CN/more.md#会呼吸的待机">怎么做的</a>
</p>

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/film/blows.webp" alt="十五个主角依武器轮流出招，最后一起跃上夜空，落地时炸开金色和蓝色的火光" width="410" />
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/film/effects.webp" alt="水面上只有特效：火环、月牙形的光、蓝色火柱、爆炸、书页扇形，还有坠落的太阳" width="410" />
  <br />
  <strong>每把武器，打法都不同</strong>
  <br />
  剑、刀、锤、枪、扇轮流出招，最后 15 个人一起跃起。火、光、书页都是独立的特效。
</p>

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/film/drawings.webp" alt="拿刀跃起的八帧排成一道弧线，主角接着按顺序跑过去、挥下；拿锤子重击的八帧也一样" width="820" />
  <br />
  <strong>一个动作，一帧一帧看</strong>
  <br />
  先挑八帧并排，再连起来播。每一帧都是 AI 画的。 <a href="./docs/zh-CN/more.md#一个动作是怎么画出来的">怎么做的</a>
</p>

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/film/great-1.webp" alt="在神社对石头巨人的六个大招：和舞台一样长的火焰剑、一瞬间的连斩、火焰旋风、从天而降的剑、划过月亮的一刀，以及坠落的太阳" width="410" />
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/film/great-2.webp" alt="在图书馆对甲虫的四个大招：两道交叉的光、书页组成的刃、一记明亮的突刺，以及书页风暴" width="410" />
  <br />
  <strong>10 种大招</strong>
  <br />
  神社 6 招、图书馆 4 招，光和特效各不相同。
</p>

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/film/colossus.webp" alt="石头巨人先是睡着，接着醒来站起；握着柱子的手、石灯的屋顶和一条腿先后被打断，每断一次站姿就不一样" width="410" />
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/film/colossus-attacks.webp" alt="巨人挥下柱子、踏出一路蓝火、射出光束、冲撞，最后召唤蓝色火柱" width="410" />
  <br />
  <strong>石灯巨像</strong>
  <br />
  睡着也在呼吸。打断手、灯或脚，待机就跟着变。它有 5 种攻击。
</p>

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/film/beetle.webp" alt="背着书柜的甲虫先后失去角、一只前脚和一扇书柜门" width="410" />
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/film/beetle-attacks.webp" alt="甲虫用角突刺、踏起沙尘、打开书柜吞书、冲撞，最后掀起发光的墨水浪" width="410" />
  <br />
  <strong>墨甲书虫</strong>
  <br />
  角、前脚、书柜门都打得断，断了待机就跟着变。它也有 5 种攻击，最后一招是墨海。
</p>

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/film/gear.webp" alt="五把武器一把接一把直立落在水面，接着二十四个小图标在上方出现" width="410" />
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/film/companions.webp" alt="九个小伙伴站在水面上，有石狐、石鹰、小灯灵、纸龙和小铁匠等，一个接一个出招" width="410" />
  <br />
  <strong>装备和伙伴</strong>
  <br />
  5 把武器、24 个图标。9 个伙伴，各有自己的待机和招式。
</p>

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/film/everyone.webp" alt="四十六个角色在水面上排成好几排，有甲虫、石头巨人、主角和伙伴，全部都在呼吸；灯光熄灭后又一排一排亮起" width="820" />
  <br />
  <strong>46 种待机，同时呼吸</strong>
  <br />
  视频里的角色，全部在这张。
</p>

## 只订一家 AI 就能做

Codex、Grok、Antigravity，任何一家单独就能做。Claude Code 很会指挥，但不会画图，所以要再配其中一家。

下面四种组合拿到同一张做好的 sprite 和同一个需求（飞踢），手上只有 ASF 的说明书：

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/which-ai/fighters.webp" alt="绑着青绿色长辫子的格斗家跃起，把稻草桩踢成两截，同一招四个版本：Codex、Grok、Claude 加 Codex、Claude 加 Codex 加 Grok；先是游戏速度，再慢慢放一次" width="820" />
</p>

| 你有的 AI | 谁做什么 | 这个飞踢加上跑步，花了 |
|---|---|---|
| **Codex** | 自己指挥，自己画。 | 6 张图，13 分钟 |
| **Grok** | 自己指挥，用它的视频模型做动作。 | 3 段视频，22 分钟 |
| **Claude Code + Codex** | Claude 指挥，Codex 画。 | 12 张图，101 分钟 |
| **Claude Code + Codex + Grok**<br />我们最推荐 | 动作看 Grok 的视频，每一格由 Codex 画，Claude 指挥和检查。 | 13 张图加 2 段视频，65 分钟 |
| **Antigravity** | 自己指挥，自己画。我们试的是[另一个角色](./docs/zh-CN/more.md#同一台机器人三种组合)。 | 2 张图，23 分钟；之后它的生图额度就用完了 |

只给一句话也可以。下面两只水獭，从角色到挥斧，各由一家 AI 单独做完，给的就是这一句：*"A stout otter lumberjack in a checked shirt with a big axe, true pixel art for a side-view action game: standing and breathing, and one heavy blow with the axe."*

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/which-ai/otters.webp" alt="两只穿格子衬衫的水獭伐木工用斧头劈开木头：Codex 做的比较壮、戴黄帽子，Grok 做的比较瘦、没戴帽子" width="820" />
  <br />
  <sub>Codex：5 张图，13 分钟。Grok：6 张图加 1 段视频，30 分钟。</sub>
</p>

<sub>每一组只做一次，只是让你看看各自做得到什么，不是排名。舞台、木桩和木头、灯光、打击特效、慢动作是我们加的。</sub>

**想用我们推荐的组合**：在同一台电脑登录 Codex 和 Grok 的 CLI，然后在 Claude Code 里说：

```text
Use $video2dsprite and $generate2dsprite on my finished sprite hero.png: [the move, from the
wind-up to the way back to standing]. Take the movement from a Grok clip, then have Codex paint
every drawing clean on the sprite's own dots. Show me the frames you chose before you paint.
```

[每一家会什么、不会什么，推荐的组合怎么运作，每一次的数字和缺点（英文） →](./docs/which-ai.md)

## 快速开始

**1. 安装。** 选一种方式。

**四家 agent 一次装好**（需要 [Node.js](https://nodejs.org/)）

```bash
npx skills add 0x0funky/agent-sprite-forge -g --skill "*" -a claude-code codex
python -m pip install "numpy>=1.26" "Pillow>=10.1" "scipy>=1.11"
```

Grok 和 Antigravity 读的是和 Codex 同一个文件夹（`~/.agents/skills`）。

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

没有 Node.js，或只想装在一个项目里：[其他装法](./docs/tools.md#install)（英文）。

**2. 开一个新的 session**，直接说你要什么。Agent 会用你已经登录的 Codex、Antigravity 或 Grok CLI 来画；[API key](./docs/zh-CN/more.md#生成路径与-api-key) 可以不设。

**3. 做某些东西才需要**：视频要 [ffmpeg](https://ffmpeg.org/) 5.1 以上；HD-2D 战斗和横版卷轴要 [Blender](https://www.blender.org/download/) 4.2 以上（免费）。[所有需求](./docs/tools.md#requirements)（英文）

## 能做什么

<table>
  <tr>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/motion/fox.webp" alt="白发狐耳的女剑士在满月下的竹林栈道上蹲低、跃起、挥刀劈下；接着同一个跳劈再慢慢放一次" width="400" />
      <br />
      <strong><a href="./docs/zh-CN/more.md#一个动作是怎么画出来的">用说的做动作</a></strong>
      <br />
      <sub>说出会发生什么事，生图模型就把关键姿势和中间的格子画出来。不用视频，也不用骨架。</sub>
    </td>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/motion/things.webp" alt="条纹棚子的小吃推车和红屋顶的水井在石板广场上旋转，一盏灯绕着它们走；两样东西都散成碎片，又合起来" width="400" />
      <br />
      <strong><a href="./docs/zh-CN/more.md#一个东西是怎么做出来的">会转、能打光、能打碎的东西</a></strong>
      <br />
      <sub>一张图变成 32 个角度，加上一堆碎片。</sub>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/motion/ways.webp" alt="同一个戴红头巾的小铁匠围成一圈，同时往八个方向走，一盏灯在中间绕" width="400" />
      <br />
      <strong><a href="./docs/zh-CN/more.md#v11-新功能用说的做动作会转的东西八个方向">八个方向</a></strong>
      <br />
      <sub>给俯视地图用的小角色，站着和走路。</sub>
    </td>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/painter-grass.webp" alt="小画师在长草里追水獭，草往两旁让开；旁边有干草卷、羽扇豆，还有一棵卡着风筝的树" width="400" />
      <br />
      <strong><a href="./docs/zh-CN/more.md#v10-新功能从一个角色到能玩的游戏">会动的地图，能玩的游戏</a></strong>
      <br />
      <sub>HD-2D 战斗、有真深度的横版卷轴、有风有水有灯的地图。成品都是一个 HTML 文件。</sub>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/v040/aria-in-scene.gif" alt="Aria 跑过生成的草原背景，刺出一剑后继续奔跑" width="400" />
      <br />
      <strong><a href="./docs/zh-CN/more.md#一张原画--整套可进游戏的-sprite">一张原画，做出整套动作</a></strong>
      <br />
      <sub>你核准一张图，接着做出待机、走路、跑步、攻击、跳跃、受击，一个动作一段视频。HD 或像素都行。</sub>
    </td>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/pixel-v07/cast.gif" alt="神社护卫剑士、流浪女剑士、拿着锤子的 Forge Bot 和戴斗笠的狸猫妖站在夕阳下的战场上待机" width="400" />
      <br />
      <strong><a href="./docs/zh-CN/more.md#v07-新功能ai-图转真像素比-v06-更好">AI 图转真像素</a></strong>
      <br />
      <sub>真正的 1x sprite，全部对齐同一个网格，画风可以照一张你喜欢的图。</sub>
    </td>
  </tr>
</table>

还有：[地图](./docs/maps.md)（含碰撞，可导出到 Tiled、Godot 4、LDtk）、图标、道具和特效。

**放进引擎**：角色和特效可以连同动画导出到 Godot 4 和 Unity（[做法](./skills/generate2dsprite/references/engine-export.md#manual-import-checklist)，英文）。Unity 附导入脚本，菜单点一下，图就切好、动画也做好（在 Unity 6000.4.4f1 试过）。

## 怎么开口

把方括号换成你自己的世界，缺什么 agent 会问。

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

[更多 prompt →](./docs/prompts.md)

## 怎么运作

1. **你说想要什么。** 缺什么 agent 会问，再规划大小、视角和动作。
2. **AI 画出来**，就用你本来有的那一家。第一张图你点头了，才往下做。
3. **工具负责量和修**：去背景、像素网格、大小、颜色、时间，还有脚不能滑。只有画坏的那一格重画。
4. **你拿到引擎能用的文件**：PNG 和 sprite sheet（含时间）、Aseprite、Godot 4、Unity、网页用的 WebM 和 MP4；地图有 Tiled 和 LDtk；能玩的页面是一个 HTML 文件。

三件事先知道。手和脸请自己看，工具判断不了。能玩的页面是网页，不是引擎项目，目前只在一台 Windows 电脑的 Chrome 和 Edge 上试过。哪些证明过、哪些还没有，写在[已知限制](./docs/known-limitations.md)（英文）。

## 用它做的游戏

视频里的[《百骸》](https://bones.suixu.ai/?lang=zh&from=readme-zh-cn)是我们自己做的：选要打断魔王的哪个部位，拿去打造，再带着它打下一只。下面三个也是：HD-2D Boss 战、雨夜港口的横版卷轴、有一小段故事的俯视地图（[怎么做的](./docs/zh-CN/more.md#v10-新功能从一个角色到能玩的游戏)）。你做出来的不会长得像它们，因为 ASF 没有自己的画风。

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/giant.webp" alt="狐狸女剑士向石灯笼巨人射出三发狐火；巨人的手臂连同手上的柱子一起断掉，于是改吐蓝色火焰，她跳过火焰反击" width="410" />
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/street.webp" alt="穿黄色雨衣的少年信差在雨夜的港口街上奔跑，用雨伞对付青蛙和灯笼鬼" width="410" />
  <br />
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/painter-day.webp" alt="戴草帽、背大画笔的小画师走过瀑布下的木桥，在草原小路上边走边画，再钻进会往两旁让开的长草" width="410" />
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/painter-night.webp" alt="黑暗的森林里，小画师在灯笼花脚边画上光；花一朵朵打开发亮，周围的颜色也回来了" width="410" />
  <br />
  ▶ 更多视频：<a href="https://github.com/0x0funky/agent-sprite-forge/releases/tag/v1.1.0">v1.1 新在哪里（75 秒）</a> · <a href="https://github.com/0x0funky/agent-sprite-forge/releases/tag/v1.1.2">各家 AI 做得到什么（66 秒）</a> · <a href="https://github.com/0x0funky/agent-sprite-forge/releases/tag/v1.0.0">这三个游戏（1 分 43 秒）</a>
</p>

<p align="center">
  <a href="./docs/showcase.md"><img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/which-ai/earlier.webp" alt="三个早期作品：站在熔岩石之间的狐狸法师、有河流的塔防地图、在城堡废墟里面对冰龙的小队" width="820" /></a>
  <br />
  <a href="./docs/showcase.md">更早的游戏和素材 →</a>
</p>

## 所有页面

| 页面 | 里面有什么 |
|---|---|
| [更多：各版本的新功能](./docs/zh-CN/more.md) | 简体中文：v1.2、v1.1、v1.0、v0.7、v0.6、v0.5、v0.4 的做法和图，生成路径与 API key |
| [Which AI do you have?](./docs/which-ai.md) | 所有比较，附数字和缺点（英文，以下同） |
| [Moves from words, idles that breathe, things that turn, eight directions](./docs/moves-things-directions.md) | v1.1 的新功能；待机是 v1.2 新加的 |
| [From one hero to a playable game](./docs/playable-games.md) | v1.0 的新功能：HD-2D 战斗、横版卷轴、会动的地图 |
| [Pixel styles](./docs/pixel-styles.md) | 八种画风的做法、真像素、pixel looks、hibit 和它的特效 |
| [One still, a whole set of actions](./docs/sprite-sets.md) | 用视频的做法，一步一步来，还有引擎导出 |
| [Maps](./docs/maps.md)、[Routes and API keys](./docs/routes-and-keys.md)、[Privacy](./docs/privacy.md)、[Tools](./docs/tools.md)、[Prompts](./docs/prompts.md) | 地图、生成路径与 key、工具与需求、可以直接复制的 prompt |
| [Games and pieces from earlier releases](./docs/showcase.md) | 游戏原型、特效图、用代码画的素材 |
| [Live tests](./docs/validation-2026-12-27.md)、[Known limitations](./docs/known-limitations.md) | 试过什么、没试过什么 |

## 授权和致谢

**授权：** MIT，见 [LICENSE](./LICENSE)。它涵盖这个 repository 的代码和文档，不涵盖你用它生成的东西：AI 模型做的图和视频，按该供应商的条款。请不要描摹、也不要用 prompt 生成不属于你的角色或真人。

**第三方：** 可选的像素特效会调用 Patch 做的 [pixelfx](https://github.com/patch-gg/pixelfx)，那是独立的 MIT 项目，要自己 clone，这里没有内置。每次输出都会写一份 `CREDITS.txt`：请和图放在一起，并在游戏里注明 pixelfx。pixelfx 本身另外致谢 Hugo Duprez 的 Sprite Fusion 像素特效（MIT）和 rehan-remade 的 Hollow Crown（MIT）。我们 hibit 图片里的特效出处在 [CREDITS-pixelfx.txt](https://github.com/0x0funky/agent-sprite-forge/blob/media/src/hibit/CREDITS-pixelfx.txt)。完整说明见 [THIRD_PARTY_NOTICES.md](./THIRD_PARTY_NOTICES.md)。

## Star 历史

<a href="https://www.star-history.com/?repos=0x0funky%2Fagent-sprite-forge&type=date&legend=top-left">
 <picture>
   <source media="(prefers-color-scheme: dark)" srcset="https://api.star-history.com/chart?repos=0x0funky/agent-sprite-forge&type=date&theme=dark&legend=top-left" />
   <source media="(prefers-color-scheme: light)" srcset="https://api.star-history.com/chart?repos=0x0funky/agent-sprite-forge&type=date&legend=top-left" />
   <img alt="Star History Chart" src="https://api.star-history.com/chart?repos=0x0funky/agent-sprite-forge&type=date&legend=top-left" />
 </picture>
</a>

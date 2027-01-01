# 更多：各版本的新功能

[README](../../README.zh-CN.md) · 这一页是从 README 搬过来的，内容没有改。

## 一张原画 → 整套可进游戏的 sprite

面向 **Claude Code**（插件）、**Codex**、**Grok** 与 **Antigravity** 的 agent 技能。Agent 用你手上最好的生图路径做出一张原画（master still），再从这张原画为每个动作各生成一段图生视频（image-to-video），然后由确定性的 Python 工具逐一把关、抠图、对位、挑循环、重新计时、后期处理（finish）并打包，交给 Godot、Aseprite 或网页游戏。

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/v040/aria-set.gif" alt="Aria 的六个动作按真实时间播放：idle、走、跑循环，攻击、跳跃、受击单次动作" width="600" />
  <br />
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/v040/aria-in-scene.gif" alt="Aria 跑过生成的草原背景，刺出一剑后继续奔跑" width="760" />
  <br />
  <em>一张原画（本机 Codex CLI 生成）→ 每个动作一段 Grok 图生视频 → 六个动作。每一帧都来自 2026-10-06 的实机运行。</em>
</p>

## v1.1 新功能：用说的做动作、会转的东西、八个方向

以前角色的每个动作都从一段视频开始。现在可以让**生图模型自己设计动作**：你说会发生什么事，它先画几个关键姿势，再补上中间的画，工具把这些全部变成你的 sprite 自己的大小、颜色和像素。不用视频，也不用骨架。另外有两种东西光靠画做不好，现在各有自己的工具：**会转、会受光、会散架的推车、水井或宝箱**，以及**能走八个方向的小角色**。

<table>
  <tr>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/motion/lion.webp" alt="一只长了青苔、戴红项圈和金铃铛的石狮，黄昏时走进神社的院子，抬起前脚用力踏下，扬起尘土" width="410" />
      <br />
      <strong>四条腿，永远是那四条</strong>
      <br />
      <sub>画走路的时候，每条腿各涂一种记号色，画完再换回原本的颜色，所以近的腿和远的腿不会换来换去。</sub>
    </td>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/motion/fox.webp" alt="白发狐耳的女剑士在满月下的竹林栈道上蹲低、跃起、挥刀劈下；接着同一个跳劈再慢慢放一次" width="410" />
      <br />
      <strong>13 张画的跳劈</strong>
      <br />
      <sub>先看游戏里的速度，再看慢四倍的。画的时候手先戴上彩色手套，之后每只手再放大重画一次。</sub>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/motion/things.webp" alt="条纹棚子的小吃推车和红屋顶的水井在石板广场上旋转，一盏灯绕着它们走；两样东西都散成碎片，又合起来" width="410" />
      <br />
      <strong>会转、会受光、会散架</strong>
      <br />
      <sub>两样东西只用了一张图。每一个角度、光影和碎片都从形状算出来。</sub>
    </td>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/motion/ways.webp" alt="同一个戴红头巾的小铁匠围成一圈，同时往八个方向走，一盏灯在中间绕" width="410" />
      <br />
      <strong>一个角色，八个方向</strong>
      <br />
      <sub>画五面，另外三面左右翻转。每一步的头和脸都是同一个。</sub>
    </td>
  </tr>
</table>

<sub>后面的场景各是一张图；尘土、灯和影子是为了这几张展示图用脚本加上去的。</sub>

▶ [看 v1.1 视频](https://github.com/0x0funky/agent-sprite-forge/releases/tag/v1.1.0)（75 秒，有声音）

| 你想要 | 以前 | 现在 |
|---|---|---|
| 一个攻击或跳跃 | 一段视频，破掉的几张再重画 | 你用文字说，先画六个关键姿势，再补中间的；不用视频 |
| 四只脚的怪物 | 视频把腿画成怎样就是怎样 | 画的时候每条腿有自己的颜色，近的那条从头到尾都是近的 |
| 推车、水井、宝箱 | 从一个角度看的一张图 | 一张图变成 32 个角度，游戏里的灯照得到，还会碎成一块块 |
| 地图上的人 | 正面、背面和侧面 | 八个方向，v1.0 会动的俯视地图也能用 |

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/motion/map.webp" alt="小铁匠在海底小镇里上下左右斜着走，旁边是刷了石灰的房子和装着发光海水的灯" width="640" />
  <br />
  <em>把小铁匠放进 v1.0 时另一个 agent 做的海底小镇，地图文件只要改一行。</em>
</p>

### 一个动作是怎么画出来的

<table>
  <tr>
    <td align="center" width="33%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/motion/move-1.webp" alt="绿底上的一张图：狐狸女剑士从蹲低到落地的六个姿势，袖子一蓝一黄，手套一紫一青" width="270" />
      <br />
      <strong>1. 照文字画出六个关键姿势</strong>
      <br />
      <sub>生图模型看着做好的 sprite，读你写的动作。手套和袖子涂上记号色，两只手就不会搞混。</sub>
    </td>
    <td align="center" width="33%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/motion/move-2.webp" alt="同样六个姿势再画一次，比较大，像素方正干净" width="270" />
      <br />
      <strong>2. 同样六张，画在 sprite 自己的格子上</strong>
      <br />
      <sub>工具先调到正确的大小，生图模型再画干净。</sub>
    </td>
    <td align="center" width="33%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/motion/move-3.webp" alt="二十四个小窗格，每格一只手，大多握着刀柄" width="270" />
      <br />
      <strong>3. 每只手放大，再画一次</strong>
      <br />
      <sub>手套变成真的握住东西的手。</sub>
    </td>
  </tr>
</table>

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/motion/move-4.webp" alt="完成的跳劈共十三张：站着、蹲低、起跳、在半空把刀举过头、劈下、低身落地、再站起来；衣服也变回红色" width="820" />
  <br />
  <em><strong>4. 完成：13 张画。</strong> 工具把记号色换回原本的颜色、让脚踩在地上，也排好每张停多久。</em>
</p>

agent 会把每张画放大来看，有问题的只重画那一张。工具负责量眼睛容易漏掉的：脚有没有滑、角色是不是大了 15%、是不是多出一只手。

### 会呼吸的待机

v1.2 的新功能。以前的待机是整个人上下一格，或者只有围巾在飘，身体却不动。现在由生图模型画一次深呼吸，膝盖、腰、胸口、肩膀、手臂都会动；工具再把做好的头和脚放回去，所以每一张的脸都是同样的格子。石头巨像则是每一块石头都保留原样，生图模型只告诉我们每一块往哪里走。

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/motion/idle.webp" alt="同一只戴木面具、鬃毛着火的灰狼，在夜里的雪路上站了两次：左边只有火在动，右边整个身体都在呼吸" width="768" />
  <br />
  <em>左边是以前，只有火在动。右边是现在。四张图，全部照文字画。</em>
</p>

下半身会动的地方：女战士从 0 到 82%，石头巨像从 12% 到 80%，四只脚的狼从 0 到 87%。适合主角、伙伴、Boss；小角色用原本不花图的呼吸就够了。说明：[living-idle.md](../../skills/generate2dsprite/references/living-idle.md)（英文）。

### 一个东西是怎么做出来的

<table>
  <tr>
    <td align="center" width="33%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/motion/thing-1.webp" alt="推车和水井的素面形状：正面、侧面和上面" width="270" />
      <br />
      <strong>1. 形状由 agent 搭出来</strong>
      <br />
      <sub>都是简单的立体：推车 22 个，水井 8 个。</sub>
    </td>
    <td align="center" width="33%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/motion/thing-2.webp" alt="同样几个角度画好的样子：木板、铁钉、条纹棚子、屋瓦、长青苔的石头、铜壶" width="270" />
      <br />
      <strong>2. 生图模型画上一张</strong>
      <br />
      <sub>木板、条纹和青苔都是它画的。</sub>
    </td>
    <td align="center" width="33%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/motion/thing-3.webp" alt="完成的推车和水井，各从四个方向看" width="270" />
      <br />
      <strong>3. 想看哪一面都行</strong>
      <br />
      <sub>每一格都知道自己朝哪个方向，所以一盏灯就照得到全部。</sub>
    </td>
  </tr>
</table>

八个方向的角色也是同样的做法：先搭一个有关节的简单身体，请生图模型画站着和走路的样子，再照身体的部位一格一格读回来。

### 同一台机器人，三种组合

同一张 sprite、同一个需求（双手举起铁锤，一锤砸下），交给三个只拿到说明书的 agent，各做一次。只是让你看看差别，不是排名。

<table>
  <tr>
    <td align="center" width="33%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/motion/robot-1.webp" alt="生锈的机器人双手举起大铁锤，砸在地上" width="270" />
      <br />
      <strong>Claude Opus 5.6 指挥，Codex 画</strong>
      <br />
      <sub>17 格，10 张图，64 分钟。动作最大，时间大多花在修图。</sub>
    </td>
    <td align="center" width="33%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/motion/robot-2.webp" alt="生锈的机器人双手举起大铁锤，砸在地上" width="270" />
      <br />
      <strong>只用 Codex</strong>
      <br />
      <sub>10 格，4 张图，8 分钟。画面干净，两脚一直踩在地上。</sub>
    </td>
    <td align="center" width="33%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/motion/robot-3.webp" alt="生锈的机器人双手举起大铁锤，砸在地上" width="270" />
      <br />
      <strong>只用 Antigravity</strong>
      <br />
      <sub>8 格，2 张图，23 分钟。之后它的生图额度用完，关键姿势之间没有补画。</sub>
    </td>
  </tr>
</table>

### 只用 Codex，三种新做法都做得出来

再找三个新的 agent，都是 Codex（GPT-6.3 Astra），只给说明书和一个需求，各做一次。指挥和画图都是 Codex，所以只有这一个订阅，三种都做得到。

<table>
  <tr>
    <td align="center" width="33%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/motion/codex-1.webp" alt="女巫把扫把往后举过帽子，跨步向右用力挥出去" width="270" />
      <br />
      <strong>女巫的扫把</strong>
      <br />
      <sub>13 格，5 张图，11 分钟。收招时扫把会短一点。</sub>
    </td>
    <td align="center" width="33%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/motion/codex-2.webp" alt="有黄铜箍的船用大炮转了一圈，碎成一块块，又合起来" width="270" />
      <br />
      <strong>船上的大炮</strong>
      <br />
      <sub>一张图变成 32 个角度和 16 块碎片，6 分钟。炮管上留了几个小黑点。</sub>
    </td>
    <td align="center" width="33%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/motion/codex-3.webp" alt="橙色面罩的太空人排成两排共八个，同时往八个方向走" width="270" />
      <br />
      <strong>太空人</strong>
      <br />
      <sub>八个方向，站着和走路，6 张图，8 分钟。头盔的反光左右会换边。</sub>
    </td>
  </tr>
</table>

### 新做法需要什么

- **你需要**：一条生图路径，我们用的是 Codex CLI（订阅）。不用视频路径，也不用 Blender。
- **图和时间**：石狮，走路加踏地：17 张。跳劈：13 张，成品用了其中 7 张。推车加水井：3 张。小铁匠：7 张。丢掉的和试画的都算进去了。每张大约画一分钟。
- **你会拿到**：一张张的画，时间和事件写在跟视频做法一样的 `clips.json`，所以后面全部照旧：检查页、Aseprite、Godot（这样做出来的五组实际在 Godot 4.5.1 读进去过）、网页游戏、v1.0 的可玩页面。会转的东西和八方向角色还附法线贴图。
- **没有变的**：要一整套动作，默认还是一个动作一段视频；只有 Grok 的人也请用视频：我们试过，它不会照着形状图画。Pixel looks、hibit 和 HD 都照旧。
- **会出什么错**：生图模型会走样：第一版关键姿势的腿比 sprite 长，有一张多了一只手，有一排整个画小了。大小、格线和滑步，工具会讲；手和脸要自己看。[所有数字](../validation-2026-12-27.md)、[限制](../known-limitations.md)（英文）。
- **不是我们发明的**：先画关键姿势再补中间，跟动画一样老；把东西切成一片片叠起来是老技巧；拿摆好姿势的人偶给生图模型照着画也是常见做法（[说明](../../THIRD_PARTY_NOTICES.md)）。这里的程序、文字和角色都是我们自己做的。
- **在哪里试过**：一台 Windows 电脑，agent 是 Claude Opus 5.6。之后找了九个新的 agent，只给说明书：三个 Claude Sonnet 5.6 做出厨师、养蜂人、小船加信箱，另外六个做的就是上面的机器人、女巫、大炮和太空人。他们卡住的地方都改过了。

可以直接拿来用的 prompt 见 [English README](../prompts.md#painted-moves-turning-things-eight-directions)。指南（英文）：[画出来的动作](../../skills/generate2dsprite/references/painted-motion.md)、[会转的东西](../../skills/generate2dsprite/references/turning-things.md)、[八个方向](../../skills/generate2dsprite/references/eight-directions.md)。顺手修好的小毛病写在[更新记录](../../CHANGELOG.md)。

## v1.0 新功能：从一个角色，到能玩的游戏

ASF 以前给你的是零件：sprite、地图、循环动画。现在你的 agent 还会做三种完整的东西：**HD-2D Boss 战**、**有真深度的横向卷轴关卡**，以及**会动的俯视地图**。成品是一个 HTML 文件，用浏览器打开就能玩；要发布的视频也从同一页直接录制。下面三个游戏是我们自己做的，让你看看这条路能走到哪里；工具就是从它们整理出来的。

<p align="center">
  <a href="https://github.com/0x0funky/agent-sprite-forge/releases/tag/v1.0.0"><img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/film-poster-zh.webp" alt="视频的最后一张：夜晚神社前金色的 1.0，两旁是石灯笼巨人、长着树的熊、三个游戏的主角和机器人铁匠" width="820" /></a>
  <br />
  <em>▶ <a href="https://github.com/0x0funky/agent-sprite-forge/releases/tag/v1.0.0">看 v1.0 视频</a>（1 分 43 秒，中文为繁体）。里面的游戏画面都是实机录制的。</em>
</p>

| 你想要 | 以前 | 现在 |
|---|---|---|
| 一场战斗 | sprite 站在一张平的背景图前面 | 用画搭起来的 3D 舞台，打上真的灯光；Boss 的手或脚会被打断，之后的打法也跟着变 |
| 横向卷轴 | 几层平面的背景互相滑动 | 房子有真的深度：阳台、屋檐、灯笼会凸出来、投下影子，光也会照在走过的人身上 |
| 一张俯视地图 | 一格格的图块，或一张什么都不会动的画 | 草、树、布和水在同一阵风里动，有人走过草会让开；夜里由灯照亮；人可以走到东西后面和树下 |
| 一个攻击动作 | 视频给什么就用什么：实测 12 张里有 4 张破掉 | 自动找出破掉的那几张，只重画它们：12 张全部完整 |

<table>
  <tr>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/nine-tails.webp" alt="狐狸女剑士召唤出全身是火的巨大九尾狐，冲过石头巨人，把它击倒" width="410" />
      <br />
      <strong>大招收尾</strong>
    </td>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/library.webp" alt="夕阳下的沙漠图书馆废墟里，狐火炸开巨大甲虫背上的书柜门" width="410" />
      <br />
      <strong>第二场战斗：沙漠里的图书馆</strong>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/rooftops.webp" alt="信差撑开雨伞，在满月前滑翔过漆黑的水面，落在屋顶上，砍向灯笼鬼" width="410" />
      <br />
      <strong>越过水面</strong>
    </td>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/boss.webp" alt="信差在老城门前的码头上对战巨大的鮟鱇鱼" width="410" />
      <br />
      <strong>街道尽头的 Boss</strong>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/painter-grass.webp" alt="小画师在长草里追水獭，草往两旁让开；旁边有干草卷、羽扇豆，还有一棵卡着风筝的树" width="410" />
      <br />
      <strong>钻进长草</strong>
    </td>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/painter-home.webp" alt="夜里的村子：窗户和路灯亮着，大家围在井边，瀑布在黑暗里落下" width="410" />
      <br />
      <strong>同一个村子的夜晚</strong>
    </td>
  </tr>
</table>

**做出来的是你的世界，不是我们的。** 上面的游戏不是模板。ASF 没有自己的画风：指南里没有可以照抄的颜色和句子，只有要由你回答的问题；工具的起点是普通的白天、白光。所以 agent 做的第一件事，是把你游戏里的一个小地方，用三、四种差很远的画法各画一张。你挑一种，之后每一张图都跟着它走。

<table>
  <tr>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/yours-manner-poster.webp" alt="船屋和吊臂用柔和的灰调画成，没有描边，奔跑的人穿藏红花色外套" width="410" />
      <br />
      <strong>广告颜料</strong>
    </td>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/yours-manner-linocut.webp" alt="同一个地方变成版画：黑色的接缝、刻痕、留白当雪，只有一件橙色外套" width="410" />
      <br />
      <strong>三色木刻版画</strong>
      <br />
      <sub>最后选的是这个</sub>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/yours-manner-toy.webp" alt="同一个地方变成钴蓝底上的胖胖木头玩具" width="410" />
      <br />
      <strong>上色的木头玩具</strong>
    </td>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/yours-manner-wool.webp" alt="同一个地方用一排排毛线绣成" width="410" />
      <br />
      <strong>毛线刺绣</strong>
    </td>
  </tr>
</table>

真的不会都一样吗？我们找了三个全新的 agent，每个只给一个简短的要求和这些指南，过程没有人帮忙：

<table>
  <tr>
    <td align="center" width="33%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/yours-desert.webp" alt="晒到发白的正午沙漠市集：穿石榴红长袍、头上停着白鸽的女孩，走过漂着西瓜的水渠、骆驼和西瓜摊" width="270" />
      <br />
      <strong>“正午的沙漠市集”</strong>
      <br />
      <sub>22 张图，36 分钟</sub>
    </td>
    <td align="center" width="33%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/yours-snow.webp" alt="像木刻版画的雪中港口：穿橙色外套的女孩跑过翻过来当房子的旧船、冻在冰块里的灯和吊臂" width="270" />
      <br />
      <strong>“雪中的港口”</strong>
      <br />
      <sub>26 张图，35 分钟</sub>
    </td>
    <td align="center" width="33%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/yours-sea.webp" alt="深蓝绿色的海底城市：背着朱红浮球的小潜水员，走在白灰房子、被海流推动的风车和沙地的水光之间" width="270" />
      <br />
      <strong>“海底的城市”</strong>
      <br />
      <sub>22 张图，37 分钟</sub>
    </td>
  </tr>
</table>

那同一句话给三次呢？第一轮，三个村子里有两个像同一款游戏。现在你没说的部分改用抽签决定，再做三次，三个完全不像。

再换一句话：“做一座可以在浏览器里走的小岛”，同样给三个全新的 agent，一行是一个 agent。真正动手做之前，你就是从这样的四张图里挑一张：

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/yours-islands.webp" alt="十二张小图排成三行。第一行：海鸟的岛，木板小屋上盖着厚厚的干海草；第二行：整座用屋瓦盖的岛，有一座没盖完的桥；第三行：用拆船铁板盖的墓园岛。同一行的四张是同一个地方的四种画法" width="820" />
</p>

还是有一样的地方：风、水和灯在每个项目里都是同一套代码，画也来自同一个生图模型。每个 agent 收到什么要求、做了什么、挑出工具哪些毛病（都已修好），记在[这里](../worlds-2026-12-24.md)。

**从一张平面图，到可以走进去的地图。** 平面图不花钱，所以 agent 会先改到路线对了才开始画。接着生图模型一块一块画出地面，站着的、长着的东西都单独画。`top_down.py` 把它们全部读成真正的像素格，组成地图，指出哪些地方走不到，再做成网页；这条路不需要 Blender。同一张地图也能导出成 Tiled、Godot、LDtk 用的数据，只是那边没有风和光。

<table>
  <tr>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/map-plan.png" alt="用五种纯色画的地图：小路、广场、崖壁、菜圃，小溪是纯蓝色" width="410" />
      <br />
      <strong>1. 平面图，由 agent 画</strong>
    </td>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/map-ground.webp" alt="同一张地图画成地面：草地、泥土路、石板广场、崖壁，小溪还是蓝色" width="410" />
      <br />
      <strong>2. 照着它画出地面</strong>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/map-things.webp" alt="洋红色底上的十八样小东西：木桶、木箱、篮子、花盆、蜂箱、鸟屋、稻草人" width="410" />
      <br />
      <strong>3. 站在上面的东西，一样一样画</strong>
    </td>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/map-in-the-game.webp" alt="游戏画面：小画师走过木桥，桥下的水在流，阳光穿过树落在小路上" width="410" />
      <br />
      <strong>4. 在游戏里</strong>
    </td>
  </tr>
</table>

**一张画，变出真的深度。** 同一个生图模型画三张：房子的正面、它的深度图、只留下发光处的光图。三张完全对得上，不用手动建模：`side_view.py` 按深度把画切成真正的像素格，Blender 把整条街的光算一次，你玩的时候网页把结果组合起来。

<table>
  <tr>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/front-painting.png" alt="灯笼店的正面，光线均匀，画在洋红色底上" width="410" />
      <br />
      <strong>1. 房子的正面，用均匀的光线画</strong>
    </td>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/front-depth.png" alt="同一间店的灰阶图：灯笼和屋檐边缘接近白色，后面的房间接近黑色" width="410" />
      <br />
      <strong>2. 它的深度：越亮越靠近你</strong>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/front-light.png" alt="同一张图，全黑，只留下窗格和灯笼" width="410" />
      <br />
      <strong>3. 只留下会发光的地方</strong>
    </td>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/front-in-the-game.webp" alt="游戏里夜晚的灯笼店：灯笼在昏暗的店面前发光，照在湿木板上，下着雨" width="410" />
      <br />
      <strong>4. 在游戏里</strong>
    </td>
  </tr>
</table>

**攻击动作不再破图。** `pixel_motion.py` 会自己标出视频模型弄坏的帧，只重画那几张，其余仍是视频原本的。现在这是一般像素角色的默认做法；目前只在攻击动作上试过，走路和待机还没有。

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/strike-torn.png" alt="雨伞攻击的四帧，上下两排。上排脸糊掉、大衣烂成褐色块、多出白色弧线；下排是同样的四个瞬间，完整干净" width="820" />
  <br />
  <em>同一个攻击的四帧。上排是视频模型给的，下排是重画之后读回 sprite 自己的像素网格。</em>
</p>

- **需要：** 一条生图路径、一条做动作用的视频路径、Chrome 或 Edge；战斗和横向卷轴另外需要 [Blender](https://www.blender.org/download/) 4.2 以上（免费），没有它这两种就和以前一样用平的背景图或平的分层。俯视地图不需要 Blender。
- **得到：** 一个 14 到 21 MB 的 HTML 文件和一段视频。它是网页，不是 Godot 或 Unity 项目：图可以搬过去，俯视地图能以数据搬过去，光影和风还不行。
- **时间与花费：** 港口街景加 Boss 约 2 小时、136 张图、19 段视频；图书馆那场不到 3 小时；小画师（四张地图加四分半钟的故事）4 小时 20 分、112 张图、15 段视频。另一个全新的 agent 只看指南，用 29 分钟、12 张图做出第三条街（秋天的山村，没有 Boss）。没有 API 费用，用的是我们自己的 Codex 和 Grok 订阅。
- **谁做了什么：** Claude Opus 5.6：设计、舞台、光影、游戏和音效。Codex CLI 背后的生图模型：所有的画。Grok：动作所依据的视频。GPT-6.3 Astra：三个游戏的配乐和小画师的音效，ASF 本身不做这些。
- **只在一台 Windows 电脑（RTX 4090）的 Chrome 和 Edge 上试过，agent 是 Claude Opus 5.6。** 石灯笼巨人、信差和小画师先用各自的脚本做出来，工具再从中整理出来；图书馆那场接着就用这些工具做，港口街景和小画师的村子也用工具重做过一次。敌人、Boss、对话和故事是每个游戏自己的脚本：ASF 做的是场景、光和动态。
- 详见 [English README](../playable-games.md)、[hd2d-battle.md](../../skills/generate2dmap/references/hd2d-battle.md)、[side-view.md](../../skills/generate2dmap/references/side-view.md)、[top-down.md](../../skills/generate2dmap/references/top-down.md) 与 [own-look.md](../../skills/generate2dmap/references/own-look.md)（找出自己的样子）。

## v1.0 新功能：Antigravity CLI，能生图，也能当 agent

Google 的 Antigravity CLI（`agy`）和 Codex CLI 一样内置生图模型，现在它是一条本机生图路径 `antigravity-cli`：使用你自己的登录和订阅额度，从不使用 API key。它能生图，也能用参考图改图，不生成视频。没有 API key 时，生图依次尝试 Codex、Antigravity、Grok；`--route antigravity-cli` 可以直接指定。安装 `agy` 后在你自己的终端里打开一次 `agy` 完成登录，`forge_doctor.py` 就会列出这条路径。详见 [cli-routes.md](../../skills/generate2dmedia/references/cli-routes.md#antigravity-local-cli)。

它也能自己做完整件事：装好 skills、给一个要求，Antigravity CLI 就自己规划、生图、抠图、检查，做出一座石灯笼（18x48 像素、15 色、边缘利落），大约七分钟，一次成功。这是在一台 Windows 电脑上做的一个小物件；视频仍然要靠 Grok 或 API key。

## v0.7 新功能：AI 图转真像素，比 v0.6 更好

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/pixel-v07/cast.gif" alt="神社护卫剑士、流浪女剑士、拿着锤子的 Forge Bot 和戴斗笠的狸猫妖站在夕阳下的战场上待机" width="800" />
  <br />
  <em>四个用 v0.7 做出来的角色，以 1x 渲染、2 倍显示：每个约 80 px 高、48 色。待机时身体用 sprite 自己的像素呼吸，头发、缎带、天线和尾巴的飘动来自图生视频。背景是一张生成的图，缩成 480x270、64 色。</em>
</p>

v0.7 是 v0.6 pixel looks 的升级。同一张设计图、同一个 AI，用 v0.6.0 和 v0.7.0 各做一次：80 px 弓箭手的眼睛，v0.6.0 没有，v0.7.0 是整格的眼睛；读 AI 画的像素图，v0.6.0 4 张读对 2 张（读错的一张变成一半大小、脸糊掉），v0.7.0 4 张全对；护卫剑士的待机和原图不一样的格子，v0.6.0 44%，v0.7.0 10%；大小 v0.6.0 由图决定（这次 100 px），v0.7.0 就是规划的 80 px。

**为什么比较好：** AI 画不出真正的像素：直接缩小会糊、颜色上千种、小眼睛会不见；直接让 AI 画「像素图」，放大后网格大小不一、一格里混着好几种颜色。v0.7 让 AI 在**角色自己的像素网格上**重画一次（旁边放一把用你的设计图做的尺规），再一格一格读回来：每格一种颜色，脸和细节留着，大小就是你规划的。同一个弓箭手：直接缩小 1,419 色、眼睛不见；AI 直接画 75,873 色、38% 的格子不止一种颜色；ASF v0.7 48 色、每格一种颜色、整格的眼睛。

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/pixel-v07/steps-design.png" alt="设计图" width="200" />
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/pixel-v07/steps-ruler.png" alt="80 px 的尺规，3 倍显示" width="198" />
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/pixel-v07/steps-redraw.png" alt="图像模型在尺规旁边重画的图，缩小成 3/8" width="196" />
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/pixel-v07/steps-master.png" alt="读回的 1x 母图，3 倍显示" width="198" />
  <br />
  <em>左起：你确认的设计图 → 尺规（hibit 后期做成 80 px，不用生成）→ 按网格重画 → 读回的母图（66x81、48 色）。</em>
</p>

- **`pixel_look.py ask-redraw` / `redraw`**（generate2dsprite）：设计图做成规划高度的尺规，再在旁边重画；7 px 网格都放不下的宽角色会自动降低高度。眼睛要求用整格像素（同一把尺规、同样的描述，80 px 弓箭手的眼睛：v0.6.0 没有，v0.7.0 一格白、两格绿）；网格最小时整张脸都是。
- **先定大小**：用 `lineup` 在生成前把尺规排在一起看。按大小做一个像素角色要两张图：设计图和重画。自由画的图改用 FFT 加梳子找网格（测试图找对：v0.6.0 4 张中 2 张，读错的一张变成一半大小；v0.7.0 4 张）。
- **`pixel_motion.py`**（video2dsprite）：动作自动留足空间（60x57 的攻击：头上 11 格 → 37 格），挑帧避开被切到或糊掉的帧（刀被切到：6 张中 3 张 → 0 张）；待机至少 1 秒、身体锁回 sprite、用自己的像素呼吸（同一个角色的待机和原图不一样的格子：v0.6.0 44% → v0.7.0 10%）。Forge Bot 也用新做法重做了。
- 详见 [English README](../pixel-styles.md#real-pixels-from-ai-pictures-v07) 与 [references/pixel-looks.md](../../skills/generate2dsprite/references/pixel-looks.md)。

## v0.6 新功能：pixel looks，照着一张参考图做出 1x 像素小人

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/pixel-looks/battle.gif" alt="384x216 背景上的一场战斗：剑士进场被骷髅骑士砍中、反击，法师施法后骑士倒下，冰龙咆哮、扑咬，最后一击后冰龙倒下，剑士举剑" width="768" />
  <br />
  <em>这场战斗的角色和动作都是 pixel looks 的产出，以 1x 渲染、2 倍显示：四个 1x 角色（母图 33x55 到 87x86）、14 组动作共 168 张图（从图生视频读回来）。后面的背景是一张生成的图，缩成 384x216、40 色。白色的受击闪光和骷髅骑士的淡出是 demo 加的。</em>
</p>

让图像模型画“像素画”，它画出来的是一张“长得像像素”的图：方块大小不一（15 到 30 px）、一个小角色就有 88,410 种颜色、边缘发糊；直接缩小到 sprite 的尺寸，还是有 1,033 种颜色。hibit 的做法是根本不让模型画像素；**pixel looks** 反过来，专门做“照着你喜欢的风格”的经典像素小人：风格不用文字描述，由一张你喜欢的 sprite 作为整组角色的参考，再把模型画的图读回真正的网格：找出图里自己的网格、每个方块取一个平涂色、保留角色比例、把颜色收敛成调色板、按规则封闭描边。结果数得出来：33x55 格、48 色、alpha 只有 0 或 255。

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/pixel-looks/kael-picture.png" alt="图像模型画的银发剑士" width="340" />
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/pixel-looks/kael-plain-resize.png" alt="同一张图直接缩成 33x55，7 倍显示" width="259" />
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/pixel-looks/kael-master.png" alt="同一张图做出的 1x sprite，7 倍显示" width="259" />
  <br />
  <em>左：模型画的图（1254x1254，角色本身 88,410 色）。中：直接缩成 33x55（1,033 色）。右：<code>pixel_look.py master</code>（33x55、48 色、没有半透明像素）。</em>
</p>

- **`pixel_look.py`**（generate2dsprite）：`ask-master` / `master` 做出 1x 母图；`ask-cast` / `cast` 让其他角色站在母图旁边画，像素大小与身高一致；`ask-pose` / `pose`、`ask-view` / `view` 从母图做出姿势与侧面、背面；`lineup` 核对身高。
- **`pixel_motion.py`**（video2dsprite）：`prepare`、`frames`、`finish`、`measure`、`breath`：把图生视频的每一帧读回 sprite 的网格与调色板（攻击：从 145 帧视频挑出 21 张），导出 nearest 采样的 `animation.json` 3.0。
- **需要你指定才会运行**。其他都不变：HD、像素、hibit 三种后期及其默认值没有改动。参考图只决定风格，角色必须是你自己的。详见 [English README](../pixel-styles.md#pixel-looks-1x-sprites-that-follow-a-reference-v06) 与 [references/pixel-looks.md](../../skills/generate2dsprite/references/pixel-looks.md)。

## v0.5 新功能：hibit，把平涂 AI 图变成真正的像素画

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/hibit/hibit-gameplay.gif" alt="Pip's Star Grove：狐狸法师 Pip 对两侧爬来的熔岩史莱姆施放落星，金币掉落" width="960" />
  <br />
  <em>Pip's Star Grove：完全用 hibit 产出做的单画面小游戏，自动驾驶实机游玩（原生 480x270，2 倍显示）。特效：Patch 制作的 <a href="https://github.com/patch-gg/pixelfx">pixelfx</a>（MIT）。</em>
</p>

不要让图像模型画“像素画”。**hibit** 风格让模型画干净的平涂无线稿图，像素在后期才产生：每个角色从原始像素学一套调色板，8x8 多数决缩图（绝不混色），迟滞（hysteresis）压闪烁，保留眼睛，二值 alpha，再加一圈颜色取自角色本身的 1 px 描边（`--outline auto`，不会固定用橙色）。

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/hibit/hibit-master-to-pixels.png" alt="Pip 的平涂原画、80 px hibit 后期（4 倍显示）与 17 色调色板" width="520" />
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/hibit/hibit-cast.gif" alt="Pip 与熔岩史莱姆的各个动作，2 倍、真实时间" width="360" />
</p>

- **`master_still.py --finish hibit`**：平涂无线稿原画。**`finish_frames.py hibit`** / **`sprite_set.py plan --finish hibit`**：调色板、多数决缩图、迟滞与描边（80 px、12 fps）。**`hibit_plate.py`**：480x270 背景，14 色，附 shade map。
- **特效两条路径**（`fx_pixelfx.py check` 自动选择，你指定的优先）：**A：推荐 Patch 制作的 [pixelfx](https://github.com/patch-gg/pixelfx)**（独立 MIT 项目，请自行 `git clone`，需要 Node 18+；每个特效 16-91 帧、免费，`render` 附 `CREDITS.txt`）；**B：生图路径**（2x2 特效 sheet → `process --scale-strategy registered` → `hibit_fx.py pixelize`，每个特效 4 帧，风格与配色和游戏一致）。

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/hibit/hibit-fx-pixelfx.gif" alt="A 路径：pixelfx 特效" width="420" />
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/hibit/hibit-fx-imagegen.gif" alt="B 路径：生图特效" width="420" />
  <br />
  <em>左：A（pixelfx）；右：B（生图）。完整 50 秒游玩：<a href="https://github.com/0x0funky/agent-sprite-forge/blob/media/src/hibit/pip-star-grove-pixelfx.mp4">pixelfx 版 MP4</a> · <a href="https://github.com/0x0funky/agent-sprite-forge/blob/media/src/hibit/pip-star-grove-imagegen.mp4">生图版 MP4</a>。详见 <a href="../pixel-styles.md#hibit-real-pixel-art-from-flat-ai-art-v05">English README</a>。</em>
</p>

## 0.4 新功能：大升级

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/v040/asf-v040-teaser.gif" alt="Agent Sprite Forge 0.4 teaser" width="720" />
  <br />
  <em>0.4 宣传预告：每一帧都是 ASF 的真实输出。</em>
</p>

| 实机测量 | 升级前 | 0.4 |
|---|---:|---:|
| 像素狐狸（48x64，8 帧）：每帧颜色数 | 594–709 | **16–19** |
| 像素狐狸：alpha 阶数 / 每帧孤立像素（平均） | 199 / 732 | **2 / 75** |
| 抠图：紫边（外圈溢色，平均） | 0.704 | **0** |
| 抠图：145 帧中漏出的 key 像素 / 用时 | 7,780 / 271 秒 | **0 / 44 秒** |
| 攻击：单次动作长度 | 4.1 秒 | **0.7 秒** |
| 颜色锁定：每对相邻帧的色相翻转（跑步循环） | 352 | **170** |
| QC：被误判淘汰的好 take | 24 段中 18 段 | **24 段中 0 段** |

- **生图优先：** 所有图片和视频都经过 `route_media.py`：已配置的 API key（OpenAI、Google Gemini、xAI、BytePlus、fal.ai）→ 你已登录的本机 Codex / Antigravity / Grok CLI → 最后才是代码绘制（codeart2d）。
- **一张原画：** `master_still.py` 生成候选、用编辑修正、核准为 `master.json`。
- **整套动作：** `sprite_set.py` 为每个动作生成一段视频，自动 QC 与重拍、soft matte 抠图（无紫边）、对位、自动挑循环、单次动作自动重新计时、HD 颜色锁定，默认 HD 后期，可选清晰的像素后期，并导出引擎文件。
- **引擎导出：** animation.json 3.0、PNG atlas、WebM alpha、packed MP4；Godot SpriteFrames / Sprite3D；Aseprite JSON；地图导出 Tiled、Godot、LDtk。

前后对比图与完整说明：[What's new](../sprite-sets.md#before-and-after-what-changed-in-04)、[CHANGELOG](../../CHANGELOG.md)、[实机记录](../validation-2026-10-06.md)。

## 生成路径与 API key

| 顺序 | 路径 | 何时使用 |
|---|---|---|
| 1 | API：已配置的 key（OpenAI、Gemini、xAI、BytePlus、fal.ai：Kling v3、Veo 3.1、Luma、MiniMax、Wan、Vidu、LTX） | 配置了 key 即视为同意，不再逐次询问 |
| 2 | 本机 CLI：你已登录的 Codex（`image_gen`）、Antigravity（图片、参考图改图）或 Grok（图片、ACP 模式视频） | 没有 key 或 API 因账号原因拒绝时；使用订阅额度 |
| 3 | 代码绘制（codeart2d） | 最后手段：没有任何路径或你明确要求时 |

Key 放在环境变量（`OPENAI_API_KEY`、`GEMINI_API_KEY`、`XAI_API_KEY`、`ARK_API_KEY`、`FAL_KEY`）或用户配置文件（Windows：`%APPDATA%\agent-sprite-forge\config.json`；macOS／Linux：`~/.config/agent-sprite-forge/config.json`）。详见 [Routes and providers](../routes-and-keys.md)。

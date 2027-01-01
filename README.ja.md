言語：[English](./README.md) | [繁體中文](./README.zh-TW.md) | [简体中文](./README.zh-CN.md) | [日本語](./README.ja.md) | [한국어](./README.ko.md) | [Français](./README.fr.md) | [Tiếng Việt](./README.vi.md) | [Türkçe](./README.tr.md)

<p align="center">
  <img src="./src/banner.png" alt="Agent Sprite Forge" width="840" />
</p>

<p align="center">
  <a href="https://trendshift.io/repositories/42911?utm_source=repository-badge&amp;utm_medium=badge&amp;utm_campaign=badge-repository-42911" target="_blank" rel="noopener noreferrer"><img src="https://trendshift.io/api/badge/repositories/42911" alt="0x0funky%2Fagent-sprite-forge | Trendshift" width="250" height="55"/></a>
  <img src="./src/trending/week-1.svg" alt="GitHub Trending: #1 repository of the week (1 January 2027)" width="250" height="55"/>
</p>

<p align="center">
  <strong>AI エージェントに、好きな画風で 2D ゲームの絵を作らせる skills。キャラクター、動き、マップ、そしてブラウザーで遊べるゲームまで。</strong>
  <br />
  Claude Code、Codex、Grok、Antigravity で使えます。<a href="#ai-のサブスクリプションは一つで足ります">AI のサブスクリプションは一つで足ります</a>。API キーも要りません。
  <br />
  <strong>インストール</strong>して、新しいセッションで作りたいものを伝えるだけ。<a href="#クイックスタート">プラグインなどの方法</a>
</p>

```bash
npx skills add 0x0funky/agent-sprite-forge -g --skill "*" -a claude-code codex
```

https://github.com/user-attachments/assets/bb634632-095b-49b0-a449-2b556d8c60c4

<p align="center">
  この動画の場面、主人公、ボス、装備、エフェクトは ASF で作りました（1 分 52 秒、音あり）。
  <br />
  指揮は Claude、絵は Codex、一部の動きは Grok の動画を参考にしています。
</p>

<p align="center">
  <a href="https://www.spritefusion.com/claude-pixel-art-skill?utm_source=github&amp;utm_medium=display&amp;utm_campaign=agent-sprite-forge">
    <img src="./src/sponsors/spritefusion.png" width="720" alt="Sprite Fusion: pixel art models for sprites and animations" />
  </a>
  <br />
  <sub>Sponsored · <a href="https://www.spritefusion.com/claude-pixel-art-skill?utm_source=github&amp;utm_medium=display&amp;utm_campaign=agent-sprite-forge">Sprite Fusion</a></sub>
</p>

<p align="center">
  <a href="https://bones.suixu.ai/?lang=en&amp;from=readme-ja"><img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/bones/giant.webp" alt="ゲーム画面：枠が石の巨人の腕を選び、舞台の端まで届く光の剣がそれを折る。小さな鍛冶屋が武器に鍛え、新しい刀に持ち替えるかどうかをプレイヤーに尋ねる" width="410" /></a>
  <a href="https://bones.suixu.ai/?lang=en&amp;from=readme-ja"><img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/bones/beetle.webp" alt="二体目のボスは、本棚を甲羅にした甲虫。砂漠の図書館の廃墟に光るインクの波を起こし、続いてページの嵐がその体をばらばらにする" width="410" /></a>
  <br />
  <a href="https://bones.suixu.ai/?lang=en&amp;from=readme-ja"><strong>▶ 動画のゲーム HUNDRED BONES（百骸）をブラウザーで遊ぶ</strong></a>
  <br />
  無料の体験版です。ボスは二体、表示は英語と繁体字中国語。私たちが開発中のゲームで、コードとアートはこのリポジトリにもそのライセンスにも含まれません。
</p>

<p align="center">
  <strong>インストールせずに使いたい方へ。</strong>ブラウザー版を検討中です。キャラクターを一文で頼むと、動きがそろった状態で届きます。<a href="https://asf.suixu.ai/?from=readme-ja"><strong>使ってみたいですか？ 質問は 3 つ →</strong></a>
  <br />
  <strong>製品に ASF を組み込みたい方へ。</strong>調整と保守を引き受けます。<a href="https://x.com/0x0funky"><strong>X</strong></a> か <a href="mailto:hello@suixu.ai"><strong>hello@suixu.ai</strong></a> までご連絡ください。
</p>

<p align="center">
  <a href="#ひとつの戦い八つの画風">八つの画風</a> ·
  <a href="#動画の中身をひとつずつ">動く見本</a> ·
  <a href="#ai-のサブスクリプションは一つで足ります">どの AI で？</a> ·
  <a href="#頼み方">頼み方</a> ·
  <a href="#作ったゲーム">作ったゲーム</a> ·
  <a href="#全ページ">全ページ</a>
</p>

## ひとつの戦い、八つの画風

どんな画風にしたいかを言葉で伝えるか、絵を一枚見せてください。ここでは同じ狩人が同じ獣と、八つの画風で戦います。人物も、場所も、動きも、エフェクトも、画風ごとに描き直しました。

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/styles/fight-en.webp" alt="長い刀を持った狩人が、凍った滝の前で、鹿の頭骨と氷の角を持つ巨大な熊に走り込む。一太刀ごとに輪が開き、その中で同じ戦いが次の画風で続く：8 ビット、16 ビット、かわいい携帯機風、Hi-bit、HD-2D、スマホ RPG、白黒二色、水墨" width="820" />
  <br />
  <strong>一太刀ごとに、次の画風が開く</strong>
  <br />
  指揮とピクセルの手直しは Claude、絵は Codex。動画モデルは使っていません。
</p>

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/styles/8-bit.webp" alt="8 ビットの戦い：黒い空、紫の崖、水色の氷の滝。獣が爪を振るい、狩人は跳びのいて斬り返す" width="410" />
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/styles/16-bit.webp" alt="同じ戦いを 16 ビットで：夕暮れの空、雪をかぶった茶色の崖、濃淡さまざまな青の氷の滝" width="410" />
  <br />
  <strong>8 ビットと 16 ビット</strong>
  <br />
  8 ビットの狩人は高さ 29 ピクセルで 8 色。16 ビットは 48 ピクセルで 44 色です。
</p>

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/styles/handheld.webp" alt="同じ戦いを小さな画面向けに：狩人は頭が大きく、獣は丸くてクリーム色" width="410" />
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/styles/hi-bit.webp" alt="同じ戦いを、大きく静かなピクセルで。焚き火の光が岩や雪や人物の上を動く" width="410" />
  <br />
  <strong>かわいい携帯機風と Hi-bit</strong>
  <br />
  小さな画面でも見やすい、大きな頭と明るい色。もう一枚は、大きなピクセルの上を火の光が動きます。
</p>

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/styles/hd-2d.webp" alt="同じ戦いを、奥行きのある舞台で：光る氷の滝、暗い松、手前でぼける雪" width="410" />
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/styles/mobile-rpg.webp" alt="同じ戦いを、細かなピクセルで：長い毛の房、革紐、細い線で埋まった氷の滝" width="410" />
  <br />
  <strong>HD-2D とスマホ RPG</strong>
  <br />
  ピクセルの人物が、本物の奥行きを持つ舞台に立ちます。もう一枚は細かなピクセルで、革紐の一本、毛の一房まで描きました。
</p>

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/styles/1-bit.webp" alt="同じ戦いを二色だけで：クリーム色と、とても濃い紺" width="410" />
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/styles/ink.webp" alt="同じ戦いを、紙に描いた水墨のように。黒と灰色の中で、火と帯と太刀筋だけが赤い" width="410" />
  <br />
  <strong>白黒二色と水墨</strong>
  <br />
  使うのは二色だけで、中間の色はありません。もう一枚はピクセルで描いた筆の跡に、赤がひとつだけ。
</p>

この八つは私たちが試したもので、選択肢の一覧ではありません。ASF には[決まった画風がありません](./docs/playable-games.md#your-world-not-ours)。エージェントはまず、あなたのゲームの小さな場所を三つか四つの画風で描きます。ひとつ選べば、その後の絵はすべてそれに合わせます。[八つの作り方](./docs/pixel-styles.md#eight-styles-of-one-fight)（英語）。カメラの動きと、Hi-bit の動く光は、ASF ではなく私たちの小さなスクリプトによるものです。

https://github.com/user-attachments/assets/2452fae0-4704-4f11-8a1f-2895732bad3b

<p align="center">
  戦い全体の動画です（1 分 1 秒、音あり、文字は英語）。
</p>

## 動画の中身を、ひとつずつ

ページの一番上の動画で見せているものを、ひとつずつ分けて並べました。絵はひとりでに動くので、再生ボタンは要りません。素材は開発中のゲーム HUNDRED BONES（百骸）のもので、見せ方はスクリプトで組みました。

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/film/layers-en.webp" alt="満月の下のボス戦が扇のように十一枚に開き、遠景からエフェクトまで順に名前とともに光り、また一枚の絵に戻る" width="820" />
  <br />
  <strong>ひとつの戦いを、11 の層に</strong>
  <br />
  遠景、地面、鳥居、木、石灯籠、草花、月、ボス、仲間、主人公、エフェクト。ばらしてから、また一枚に戻します。 <a href="./docs/ja/more.md#v10-の新機能一人のキャラクターから遊べるゲームへ">作り方</a>
</p>

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/film/shrine-en.webp" alt="赤い鳥居の神社が四度あらわれる：絵、灰色の深度、色のついた凹凸、そして月と灯籠に照らされた姿" width="410" />
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/film/library.webp" alt="夕日の砂漠にある図書館の廃墟。カメラが三つのアーチへゆっくり近づく" width="410" />
  <br />
  <strong>平らな絵に、本物の光を</strong>
  <br />
  神社は、絵、深度、凹凸、そして光の順に。二つ目の舞台は砂漠の図書館です。
</p>

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/film/idle.webp" alt="大きな月を背に、主人公が光る刀を肩にかついで水の上に立つ。胸、腰、上着、髪が呼吸に合わせて動く" width="410" />
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/film/outfits.webp" alt="主人公が十五人、三列に並ぶ。三着の衣装にそれぞれ五つの武器。全員が息をしている" width="410" />
  <br />
  <strong>立っているだけでも、息をする</strong>
  <br />
  動くのはスカーフだけでなく、体全体です。衣装 3 着と武器 5 本で、待機は 15 種類。 <a href="./docs/ja/more.md#息をする待機">作り方</a>
</p>

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/film/blows.webp" alt="十五人が武器ごとに順に打ち、最後にそろって夜空へ跳び、金と青の炎の中に降り立つ" width="410" />
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/film/effects.webp" alt="暗い水の上にエフェクトだけ：炎の輪、三日月の光、青い火柱、爆発、扇形のページ、落ちてくる太陽" width="410" />
  <br />
  <strong>武器ごとに、違う一撃</strong>
  <br />
  剣、刀、槌、槍、扇が順に打ち、最後は 15 人がそろって跳びます。炎、光、舞うページは、それぞれ独立したエフェクトです。
</p>

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/film/drawings.webp" alt="刀で跳ぶ八枚の絵が弧を描いて並び、主人公がその順に駆け抜けて斬る。槌の一撃も八枚で同じように" width="820" />
  <br />
  <strong>動きを、一枚ずつ</strong>
  <br />
  まず八枚を並べ、それから続けて再生します。どのコマも AI が描きました。 <a href="./docs/ja/more.md#動きはこう描かれる">作り方</a>
</p>

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/film/great-1.webp" alt="神社で石の巨人に放つ六つの大技：舞台ほど長い炎の剣、一瞬の連続斬り、炎の旋風、空から落ちる剣、月を横切る一太刀、落ちる太陽" width="410" />
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/film/great-2.webp" alt="図書館で甲虫に放つ四つの大技：交差する二筋の光、ページの刃、まぶしい一突き、ページの嵐" width="410" />
  <br />
  <strong>大技は 10 種類</strong>
  <br />
  神社で 6 つ、図書館で 4 つ。光もエフェクトもそれぞれ違います。
</p>

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/film/colossus.webp" alt="石の巨人が眠り、目を覚まして立つ。柱を握った腕、灯籠の屋根、脚が次々に折れ、そのたびに立ち姿が変わる" width="410" />
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/film/colossus-attacks.webp" alt="巨人が柱を振り下ろし、地面に青い炎を走らせ、光線を放ち、体当たりし、最後に青い火柱を呼ぶ" width="410" />
  <br />
  <strong>石灯籠の巨像</strong>
  <br />
  眠っていても息をします。腕、灯籠、脚を壊すと、待機も変わります。攻撃は 5 種類。
</p>

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/film/beetle.webp" alt="本棚を甲羅にした甲虫が、角、前脚、本棚の扉を順に失う" width="410" />
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/film/beetle-attacks.webp" alt="甲虫が角で突き、砂を踏み上げ、本棚を開いて本を飲み込み、突進し、最後に光るインクの波を起こす" width="410" />
  <br />
  <strong>本棚を背負った甲虫</strong>
  <br />
  角、前脚、本棚の扉を壊すと、そのたびに待機も変わります。攻撃は 5 種類、最後はインクの海です。
</p>

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/film/gear.webp" alt="五つの武器が次々に水面へまっすぐ降り立ち、その上に小さなアイコンが二十四個あらわれる" width="410" />
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/film/companions.webp" alt="九体の小さな仲間が水の上に並ぶ。石の狐、石の鷹、灯籠の精、紙の竜、小さな鍛冶屋など。順番に攻撃する" width="410" />
  <br />
  <strong>装備と仲間</strong>
  <br />
  武器 5 本とアイコン 24 個。仲間は 9 体、それぞれに待機と攻撃があります。
</p>

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/film/everyone.webp" alt="甲虫、石の巨人、主人公、仲間、合わせて四十六体が水の上に並んで息をする。灯りが消え、一列ずつまた灯る" width="820" />
  <br />
  <strong>46 の待機が、いっせいに息をする</strong>
  <br />
  動画に出てくるキャラクターを、すべて一枚に。
</p>

## AI のサブスクリプションは一つで足ります

Codex、Grok、Antigravity は、どれか一つだけで作れます。Claude Code は指揮はとても得意ですが絵は描けないので、このうち一つを組み合わせます。

下の四組には、同じ完成スプライトと同じ依頼（飛び蹴り）を渡しました。手がかりは ASF のガイドだけです。

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/which-ai/fighters.webp" alt="長い青緑の三つ編みの格闘家が跳び上がり、わら柱を蹴って真っ二つにする。同じ技の四つの版：Codex、Grok、Claude と Codex、Claude と Codex と Grok。はじめはゲームの速さで、次にゆっくり" width="820" />
</p>

| 持っている AI | 役割 | この飛び蹴りと走りにかかったもの |
|---|---|---|
| **Codex** | 指揮も絵も自分で。 | 6 枚、13 分 |
| **Grok** | 指揮は自分で、動きは自分の動画モデルで。 | 動画 3 本、22 分 |
| **Claude Code + Codex** | 指揮は Claude、絵は Codex。 | 12 枚、101 分 |
| **Claude Code + Codex + Grok**<br />いちばんのおすすめ | 動きは Grok の動画を手本に、一コマずつ Codex が描き、Claude が指揮と確認。 | 13 枚と動画 2 本、65 分 |
| **Antigravity** | 指揮も絵も自分で。試したのは[別のキャラクター](./docs/ja/more.md#同じロボットを三通りの組み合わせで)です。 | 2 枚、23 分。そのあと画像の利用枠がなくなりました |

一文だけでも作れます。下の二匹のカワウソは、キャラクターから斧の一撃まで、それぞれ一つの AI だけで作りました。渡したのはこの一文です：*"A stout otter lumberjack in a checked shirt with a big axe, true pixel art for a side-view action game: standing and breathing, and one heavy blow with the axe."*

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/which-ai/otters.webp" alt="格子柄のシャツを着た二匹のカワウソのきこりが斧で丸太を割る。Codex の作はがっしりして黄色い帽子、Grok の作はほっそりして帽子なし" width="820" />
  <br />
  <sub>Codex：5 枚、13 分。Grok：6 枚と動画 1 本、30 分。</sub>
</p>

<sub>どれも一回ずつです。それぞれに何ができるかを見せるためのもので、順位ではありません。舞台、わら柱と丸太、光、打撃の効果、スローモーションは私たちが加えました。</sub>

**おすすめの組み合わせを使うには**、同じパソコンで Codex と Grok の CLI にサインインし、Claude Code でこう頼みます：

```text
Use $video2dsprite and $generate2dsprite on my finished sprite hero.png: [the move, from the
wind-up to the way back to standing]. Take the movement from a Grok clip, then have Codex paint
every drawing clean on the sprite's own dots. Show me the frames you chose before you paint.
```

[それぞれの AI にできること・できないこと、おすすめの組み合わせの仕組み、全部の数字と弱点（英語） →](./docs/which-ai.md)

## クイックスタート

**1. インストール。** どれかひとつを選びます。

**四つのエージェントにまとめて**（[Node.js](https://nodejs.org/) が必要）

```bash
npx skills add 0x0funky/agent-sprite-forge -g --skill "*" -a claude-code codex
python -m pip install "numpy>=1.26" "Pillow>=10.1" "scipy>=1.11"
```

Grok と Antigravity は、Codex と同じフォルダー（`~/.agents/skills`）を読みます。

**Claude Code（プラグイン）**

```bash
claude plugin marketplace add 0x0funky/agent-sprite-forge --sparse .claude-plugin skills
claude plugin install agent-sprite-forge@agent-sprite-forge
python -m pip install "numpy>=1.26" "Pillow>=10.1" "scipy>=1.11"
```

**Codex（プラグイン）**

```bash
codex plugin marketplace add 0x0funky/agent-sprite-forge --sparse .agents/plugins --sparse skills
codex plugin add agent-sprite-forge@agent-sprite-forge
python -m pip install "numpy>=1.26" "Pillow>=10.1" "scipy>=1.11"
```

Node.js がない場合や、ひとつのプロジェクトだけに入れる場合：[その他の方法](./docs/tools.md#install)（英語）

**2. 新しいセッションを開いて**、作りたいものを言います。エージェントは、サインイン済みの Codex、Antigravity、Grok の CLI で描きます。[API キー](./docs/ja/more.md#生成経路と-api-キー)はなくてもかまいません。

**3. 物によって必要なもの**：動画には [ffmpeg](https://ffmpeg.org/) 5.1 以降、HD-2D の戦闘と横スクロールには [Blender](https://www.blender.org/download/) 4.2 以降（無料）。[必要環境の一覧](./docs/tools.md#requirements)（英語）

## 作れるもの

<table>
  <tr>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/motion/fox.webp" alt="白い髪に狐の耳の女剣士が、満月の竹林の木道で身を沈め、跳び上がって刀を振り下ろす。続けて同じ動きをゆっくりもう一度" width="400" />
      <br />
      <strong><a href="./docs/ja/more.md#動きはこう描かれる">言葉から作る動き</a></strong>
      <br />
      <sub>何が起きるかを言うと、画像モデルがキーポーズと、その間の絵を描きます。動画も骨組みも使いません。</sub>
    </td>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/motion/things.webp" alt="縞の日よけの屋台と赤い屋根の井戸が石畳の広場で回り、灯りがまわりを巡る。二つともばらばらに壊れ、また元に戻る" width="400" />
      <br />
      <strong><a href="./docs/ja/more.md#物はこう作られる">回る、光を受ける、壊れる物</a></strong>
      <br />
      <sub>一枚の絵が、32 の向きと、ばらばらの破片になります。</sub>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/motion/ways.webp" alt="赤い頭巾の小さな鍛冶屋が八人、輪になって同時に八方向へ歩き、一つの灯りがその中を回る" width="400" />
      <br />
      <strong><a href="./docs/ja/more.md#v11-の新機能言葉から作る動き回る物八方向">八方向</a></strong>
      <br />
      <sub>見下ろしマップ用の小さなキャラクター。立つ姿と歩く姿。</sub>
    </td>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/painter-grass.webp" alt="絵描きが背の高い草の中でカワウソを追い、草が左右に分かれる。干し草のロール、ルピナス、凧が引っかかった木" width="400" />
      <br />
      <strong><a href="./docs/ja/more.md#v10-の新機能一人のキャラクターから遊べるゲームへ">動きのあるマップと、遊べるゲーム</a></strong>
      <br />
      <sub>HD-2D の戦闘、本当の奥行きがある横スクロール、風と水と灯りのあるマップ。どれも HTML ファイル一つです。</sub>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/v040/aria-in-scene.gif" alt="生成した草原の背景を Aria が走り、剣を突き出してまた走り出す" width="400" />
      <br />
      <strong><a href="./docs/ja/more.md#一枚の原画--ゲームで使えるスプライト一式">一枚の原画から、アクション一式</a></strong>
      <br />
      <sub>一枚を承認すると、待機、歩き、走り、攻撃、ジャンプ、被弾が、動画一本ずつで続きます。HD でもピクセルでも。</sub>
    </td>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/pixel-v07/cast.gif" alt="神社の護衛剣士、旅の女剣士、ハンマーを持つ Forge Bot、笠をかぶった狸の妖怪が夕暮れの戦場で待機している" width="400" />
      <br />
      <strong><a href="./docs/ja/more.md#v07-の新機能ai-の絵を本物のピクセルにv06-より良く">AI の絵を本物のピクセルに</a></strong>
      <br />
      <sub>すべて同じ格子にそろった本物の 1x スプライト。画風は好きな一枚に合わせられます。</sub>
    </td>
  </tr>
</table>

ほかに：当たり判定つきの[マップ](./docs/maps.md)（Tiled、Godot 4、LDtk へ書き出し）、アイコン、小物、エフェクト。

**エンジンへ**：キャラクターとエフェクトは、アニメーションごと Godot 4 と Unity に書き出せます（[手順](./skills/generate2dsprite/references/engine-export.md#manual-import-checklist)、英語）。Unity には取り込み用スクリプトがあり、メニューを一つ選ぶとシートが切り分けられ、クリップもできます（Unity 6000.4.4f1 で確認）。

## 頼み方

角かっこの中を自分の世界に置き換えてください。足りないことはエージェントが聞きます。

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

[ほかのプロンプト →](./docs/prompts.md)

## 仕組み

1. **作りたいものを言う。** 足りないことはエージェントが聞き、大きさ、視点、動きを決めます。
2. **AI が描く。** すでに使っている AI でかまいません。最初の一枚を承認してから先へ進みます。
3. **ツールが測って直す。** 背景、ピクセルの格子、大きさ、色、タイミング、足の滑り。描き直すのは悪い一コマだけです。
4. **エンジンで使えるファイルになる。** タイミングつきの PNG とシート、Aseprite、Godot 4、Unity、Web 用の WebM と MP4、マップは Tiled と LDtk、遊べるページは HTML ファイル一つ。

先に知っておいてほしいことが三つあります。手と顔は自分の目で見てください。ツールには判断できません。遊べるページは Web ページで、エンジンのプロジェクトではなく、Windows PC 一台の Chrome と Edge でしか試していません。何が確かで何がまだかは、[既知の制限](./docs/known-limitations.md)（英語）に書いてあります。

## 作ったゲーム

動画のゲーム [HUNDRED BONES](https://bones.suixu.ai/?lang=en&from=readme-ja) は私たちの作品です。ボスのどこを折るかを選び、折った部位を鍛えて、次のボスに持っていきます。下の三つも私たちが作りました：HD-2D のボス戦、雨の夜の港町の横スクロール、小さな物語のある見下ろしマップ（[作り方](./docs/ja/more.md#v10-の新機能一人のキャラクターから遊べるゲームへ)）。あなたが作るものは、これらに似ません。ASF には決まった画風がないからです。

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/giant.webp" alt="狐の女剣士が石灯籠の巨人に狐火を三発放つ。巨人の腕は持っていた柱ごと折れ、代わりに青い炎を吐き、彼女はそれを跳び越えて反撃する" width="410" />
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/street.webp" alt="黄色いレインコートの少年配達人が雨の夜の港町を走り、傘でカエルや提灯のお化けと戦う" width="410" />
  <br />
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/painter-day.webp" alt="麦わら帽子に大きな絵筆を背負った小さな絵描きが、滝の下の木の橋を渡り、草原の道に絵を描きながら歩き、左右に分かれる背の高い草へ入っていく" width="410" />
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/painter-night.webp" alt="暗い森で、絵描きがランタンの花の足元に光を描くと、花がひらいて灯り、まわりの色が戻ってくる" width="410" />
  <br />
  ▶ ほかの動画：<a href="https://github.com/0x0funky/agent-sprite-forge/releases/tag/v1.1.0">v1.1 の新しいところ（75 秒）</a> · <a href="https://github.com/0x0funky/agent-sprite-forge/releases/tag/v1.1.2">AI ごとの出来ばえ（66 秒）</a> · <a href="https://github.com/0x0funky/agent-sprite-forge/releases/tag/v1.0.0">この三つのゲーム（1 分 43 秒）</a>
</p>

<p align="center">
  <a href="./docs/showcase.md"><img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/which-ai/earlier.webp" alt="以前の三作品：溶岩の岩の間に立つ狐の魔法使い、川の流れるタワーディフェンスのマップ、城の廃墟で氷の竜と向き合う一行" width="820" /></a>
  <br />
  <a href="./docs/showcase.md">以前のゲームと素材 →</a>
</p>

## 全ページ

| ページ | 内容 |
|---|---|
| [もっと詳しく：各バージョンの新機能](./docs/ja/more.md) | 日本語：v1.2、v1.1、v1.0、v0.7、v0.6、v0.5、v0.4 の作り方と絵、生成経路と API キー |
| [Which AI do you have?](./docs/which-ai.md) | すべての比較、数字と弱点（ここから下は英語） |
| [Moves from words, idles that breathe, things that turn, eight directions](./docs/moves-things-directions.md) | v1.1 の新機能。待機は v1.2 から |
| [From one hero to a playable game](./docs/playable-games.md) | v1.0 の新機能：HD-2D の戦闘、横スクロール、動きのあるマップ |
| [Pixel styles](./docs/pixel-styles.md) | 八つの画風の作り方、本物のピクセル、pixel looks、hibit とそのエフェクト |
| [One still, a whole set of actions](./docs/sprite-sets.md) | 動画を使う作り方を順に、そしてエンジンへの書き出し |
| [Maps](./docs/maps.md)、[Routes and API keys](./docs/routes-and-keys.md)、[Privacy](./docs/privacy.md)、[Tools](./docs/tools.md)、[Prompts](./docs/prompts.md) | マップ、生成経路とキー、ツールと必要環境、そのまま使えるプロンプト |
| [Games and pieces from earlier releases](./docs/showcase.md) | 試作ゲーム、エフェクトのシート、コードで描いた素材 |
| [Live tests](./docs/validation-2026-12-27.md)、[Known limitations](./docs/known-limitations.md) | 試したことと、試していないこと |

## ライセンスとクレジット

**ライセンス：** MIT。[LICENSE](./LICENSE) を参照。対象はこのリポジトリのコードと文書で、これを使って生成したものは含みません。AI モデルが作った画像と動画は、その提供元の規約に従います。自分のものではないキャラクターや実在の人物をなぞったり、プロンプトで作ったりしないでください。

**サードパーティ：** オプションのピクセルエフェクト経路は、Patch による [pixelfx](https://github.com/patch-gg/pixelfx) を実行します。MIT ライセンスの独立したプロジェクトで、各自で clone して使います（ここには同梱していません）。書き出すたびに `CREDITS.txt` ができるので、フレームと一緒に保管し、ゲーム内で pixelfx をクレジットしてください。pixelfx 自身も Hugo Duprez の Sprite Fusion ピクセルアート VFX（MIT）と rehan-remade の Hollow Crown（MIT）をクレジットしています。hibit の画像で使ったエフェクトの出典は [CREDITS-pixelfx.txt](https://github.com/0x0funky/agent-sprite-forge/blob/media/src/hibit/CREDITS-pixelfx.txt)。詳細は [THIRD_PARTY_NOTICES.md](./THIRD_PARTY_NOTICES.md)。

## スターの推移

<a href="https://www.star-history.com/?repos=0x0funky%2Fagent-sprite-forge&type=date&legend=top-left">
 <picture>
   <source media="(prefers-color-scheme: dark)" srcset="https://api.star-history.com/chart?repos=0x0funky/agent-sprite-forge&type=date&theme=dark&legend=top-left" />
   <source media="(prefers-color-scheme: light)" srcset="https://api.star-history.com/chart?repos=0x0funky/agent-sprite-forge&type=date&legend=top-left" />
   <img alt="Star History Chart" src="https://api.star-history.com/chart?repos=0x0funky/agent-sprite-forge&type=date&legend=top-left" />
 </picture>
</a>

# Agent Sprite Forge

言語：[English](./README.md) | [繁體中文](./README.zh-TW.md) | [简体中文](./README.zh-CN.md) | [日本語](./README.ja.md) | [한국어](./README.ko.md)

<p align="center">
  <img src="./src/banner.png" alt="Agent Sprite Forge banner" width="900" />
</p>

<p align="center">
  <a href="https://trendshift.io/repositories/42911?utm_source=repository-badge&amp;utm_medium=badge&amp;utm_campaign=badge-repository-42911" target="_blank" rel="noopener noreferrer"><img src="https://trendshift.io/api/badge/repositories/42911" alt="0x0funky%2Fagent-sprite-forge | Trendshift" width="250" height="55"/></a>
</p>

<p align="center">
  <strong>AI エージェントに 2D ゲームの絵を作らせる skills。キャラクター、動き、マップ、そしてブラウザーで遊べるゲームまで。</strong>
  <br />
  Claude Code、Codex、Grok、Antigravity で使えます。<a href="#ai-のサブスクリプションは一つで足ります">AI のサブスクリプションは一つで足ります</a>。API キーも要りません。
</p>

<p align="center">
  <a href="#ai-のサブスクリプションは一つで足ります">どの AI で？</a> ·
  <a href="#クイックスタート">クイックスタート</a> ·
  <a href="#作れるもの">作れるもの</a> ·
  <a href="#頼み方">頼み方</a> ·
  <a href="#作ったゲーム">作ったゲーム</a> ·
  <a href="#全ページ">全ページ</a> ·
  <a href="./CHANGELOG.md">変更履歴</a>
</p>

https://github.com/user-attachments/assets/bb634632-095b-49b0-a449-2b556d8c60c4

<p align="center">
  この動画の場面、主人公、ボス、装備、エフェクトは ASF で作りました（1 分 52 秒、音あり）。
  <br />
  指揮は Claude、絵は Codex、一部の動きは Grok の動画を参考にしています。
</p>

<p align="center">
  <a href="https://bones.suixu.ai/?lang=en&amp;from=readme-ja"><img src="./src/bones/giant.webp" alt="ゲーム画面：枠が石の巨人の腕を選び、舞台の端まで届く光の剣がそれを折る。小さな鍛冶屋が武器に鍛え、新しい刀に持ち替えるかどうかをプレイヤーに尋ねる" width="410" /></a>
  <a href="https://bones.suixu.ai/?lang=en&amp;from=readme-ja"><img src="./src/bones/beetle.webp" alt="二体目のボスは、本棚を甲羅にした甲虫。砂漠の図書館の廃墟に光るインクの波を起こし、続いてページの嵐がその体をばらばらにする" width="410" /></a>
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

## AI のサブスクリプションは一つで足ります

Codex、Grok、Antigravity は、どれか一つだけで作れます。Claude Code は指揮はとても得意ですが絵は描けないので、このうち一つを組み合わせます。

下の四組には、同じ完成スプライトと同じ依頼（飛び蹴り）を渡しました。手がかりは ASF のガイドだけです。

<p align="center">
  <img src="./src/which-ai/fighters.webp" alt="長い青緑の三つ編みの格闘家が跳び上がり、わら柱を蹴って真っ二つにする。同じ技の四つの版：Codex、Grok、Claude と Codex、Claude と Codex と Grok。はじめはゲームの速さで、次にゆっくり" width="820" />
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
  <img src="./src/which-ai/otters.webp" alt="格子柄のシャツを着た二匹のカワウソのきこりが斧で丸太を割る。Codex の作はがっしりして黄色い帽子、Grok の作はほっそりして帽子なし" width="820" />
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

**1. インストール。** Claude Code ではプラグインとして：

```bash
claude plugin marketplace add 0x0funky/agent-sprite-forge --sparse .claude-plugin skills
claude plugin install agent-sprite-forge@agent-sprite-forge
python -m pip install "numpy>=1.26" "Pillow>=10.1" "scipy>=1.11"
```

Codex、Grok、Antigravity では：

```bash
git clone https://github.com/0x0funky/agent-sprite-forge.git
cd agent-sprite-forge
python -m pip install -r requirements.txt
python tools/install_skills.py --apply --host codex    # Grok は --host grok、Antigravity は --host agents
```

**2. 新しいセッションを開いて**、作りたいものを言います。エージェントは、サインイン済みの Codex、Antigravity、Grok の CLI で描きます。[API キー](./docs/ja/more.md#生成経路と-api-キー)はなくてもかまいません。

**3. 物によって必要なもの**：動画には [ffmpeg](https://ffmpeg.org/) 5.1 以降、HD-2D の戦闘と横スクロールには [Blender](https://www.blender.org/download/) 4.2 以降（無料）。[必要環境の一覧](./docs/tools.md#requirements)（英語）

## 作れるもの

<table>
  <tr>
    <td align="center" width="50%">
      <img src="./src/motion/fox.webp" alt="白い髪に狐の耳の女剣士が、満月の竹林の木道で身を沈め、跳び上がって刀を振り下ろす。続けて同じ動きをゆっくりもう一度" width="400" />
      <br />
      <strong><a href="./docs/ja/more.md#動きはこう描かれる">言葉から作る動き</a></strong>
      <br />
      <sub>何が起きるかを言うと、画像モデルがキーポーズと、その間の絵を描きます。動画も骨組みも使いません。</sub>
    </td>
    <td align="center" width="50%">
      <img src="./src/motion/things.webp" alt="縞の日よけの屋台と赤い屋根の井戸が石畳の広場で回り、灯りがまわりを巡る。二つともばらばらに壊れ、また元に戻る" width="400" />
      <br />
      <strong><a href="./docs/ja/more.md#物はこう作られる">回る、光を受ける、壊れる物</a></strong>
      <br />
      <sub>一枚の絵が、32 の向きと、ばらばらの破片になります。</sub>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="./src/motion/ways.webp" alt="赤い頭巾の小さな鍛冶屋が八人、輪になって同時に八方向へ歩き、一つの灯りがその中を回る" width="400" />
      <br />
      <strong><a href="./docs/ja/more.md#v11-の新機能言葉から作る動き回る物八方向">八方向</a></strong>
      <br />
      <sub>見下ろしマップ用の小さなキャラクター。立つ姿と歩く姿。</sub>
    </td>
    <td align="center" width="50%">
      <img src="./src/playable/painter-grass.webp" alt="絵描きが背の高い草の中でカワウソを追い、草が左右に分かれる。干し草のロール、ルピナス、凧が引っかかった木" width="400" />
      <br />
      <strong><a href="./docs/ja/more.md#v10-の新機能一人のキャラクターから遊べるゲームへ">動きのあるマップと、遊べるゲーム</a></strong>
      <br />
      <sub>HD-2D の戦闘、本当の奥行きがある横スクロール、風と水と灯りのあるマップ。どれも HTML ファイル一つです。</sub>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="./src/v040/aria-in-scene.gif" alt="生成した草原の背景を Aria が走り、剣を突き出してまた走り出す" width="400" />
      <br />
      <strong><a href="./docs/ja/more.md#一枚の原画--ゲームで使えるスプライト一式">一枚の原画から、アクション一式</a></strong>
      <br />
      <sub>一枚を承認すると、待機、歩き、走り、攻撃、ジャンプ、被弾が、動画一本ずつで続きます。HD でもピクセルでも。</sub>
    </td>
    <td align="center" width="50%">
      <img src="./src/pixel-v07/cast.gif" alt="神社の護衛剣士、旅の女剣士、ハンマーを持つ Forge Bot、笠をかぶった狸の妖怪が夕暮れの戦場で待機している" width="400" />
      <br />
      <strong><a href="./docs/ja/more.md#v07-の新機能ai-の絵を本物のピクセルにv06-より良く">AI の絵を本物のピクセルに</a></strong>
      <br />
      <sub>すべて同じ格子にそろった本物の 1x スプライト。画風は好きな一枚に合わせられます。</sub>
    </td>
  </tr>
</table>

ほかに：当たり判定つきの[マップ](./docs/maps.md)（Tiled、Godot 4、LDtk へ書き出し）、アイコン、小物、エフェクト。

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
4. **エンジンで使えるファイルになる。** タイミングつきの PNG とシート、Aseprite、Godot 4、Web 用の WebM と MP4、マップは Tiled と LDtk、遊べるページは HTML ファイル一つ。

先に知っておいてほしいことが三つあります。手と顔は自分の目で見てください。ツールには判断できません。遊べるページは Web ページで、エンジンのプロジェクトではなく、Windows PC 一台の Chrome と Edge でしか試していません。何が確かで何がまだかは、[既知の制限](./docs/known-limitations.md)（英語）に書いてあります。

## 作ったゲーム

動画のゲーム [HUNDRED BONES](https://bones.suixu.ai/?lang=en&from=readme-ja) は私たちの作品です。ボスのどこを折るかを選び、折った部位を鍛えて、次のボスに持っていきます。下の三つも私たちが作りました：HD-2D のボス戦、雨の夜の港町の横スクロール、小さな物語のある見下ろしマップ（[作り方](./docs/ja/more.md#v10-の新機能一人のキャラクターから遊べるゲームへ)）。あなたが作るものは、これらに似ません。ASF には決まった画風がないからです。

<p align="center">
  <img src="./src/playable/giant.webp" alt="狐の女剣士が石灯籠の巨人に狐火を三発放つ。巨人の腕は持っていた柱ごと折れ、代わりに青い炎を吐き、彼女はそれを跳び越えて反撃する" width="410" />
  <img src="./src/playable/street.webp" alt="黄色いレインコートの少年配達人が雨の夜の港町を走り、傘でカエルや提灯のお化けと戦う" width="410" />
  <br />
  <img src="./src/playable/painter-day.webp" alt="麦わら帽子に大きな絵筆を背負った小さな絵描きが、滝の下の木の橋を渡り、草原の道に絵を描きながら歩き、左右に分かれる背の高い草へ入っていく" width="410" />
  <img src="./src/playable/painter-night.webp" alt="暗い森で、絵描きがランタンの花の足元に光を描くと、花がひらいて灯り、まわりの色が戻ってくる" width="410" />
  <br />
  ▶ ほかの動画：<a href="https://github.com/0x0funky/agent-sprite-forge/releases/tag/v1.1.0">v1.1 の新しいところ（75 秒）</a> · <a href="https://github.com/0x0funky/agent-sprite-forge/releases/tag/v1.1.2">AI ごとの出来ばえ（66 秒）</a> · <a href="https://github.com/0x0funky/agent-sprite-forge/releases/tag/v1.0.0">この三つのゲーム（1 分 43 秒）</a>
</p>

<p align="center">
  <a href="./docs/showcase.md"><img src="./src/which-ai/earlier.webp" alt="以前の三作品：溶岩の岩の間に立つ狐の魔法使い、川の流れるタワーディフェンスのマップ、城の廃墟で氷の竜と向き合う一行" width="820" /></a>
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
| [Pixel styles](./docs/pixel-styles.md) | 本物のピクセル、pixel looks、hibit とそのエフェクト |
| [One still, a whole set of actions](./docs/sprite-sets.md) | 動画を使う作り方を順に、そしてエンジンへの書き出し |
| [Maps](./docs/maps.md)、[Routes and API keys](./docs/routes-and-keys.md)、[Tools](./docs/tools.md)、[Prompts](./docs/prompts.md) | マップ、生成経路とキー、ツールと必要環境、そのまま使えるプロンプト |
| [Games and pieces from earlier releases](./docs/showcase.md) | 試作ゲーム、エフェクトのシート、コードで描いた素材 |
| [Live tests](./docs/validation-2026-12-27.md)、[Known limitations](./docs/known-limitations.md) | 試したことと、試していないこと |

## ライセンスとクレジット

**ライセンス：** MIT。[LICENSE](./LICENSE) を参照。対象はこのリポジトリのコードと文書で、これを使って生成したものは含みません。AI モデルが作った画像と動画は、その提供元の規約に従います。自分のものではないキャラクターや実在の人物をなぞったり、プロンプトで作ったりしないでください。

**サードパーティ：** オプションのピクセルエフェクト経路は、Patch による [pixelfx](https://github.com/patch-gg/pixelfx) を実行します。MIT ライセンスの独立したプロジェクトで、各自で clone して使います（ここには同梱していません）。書き出すたびに `CREDITS.txt` ができるので、フレームと一緒に保管し、ゲーム内で pixelfx をクレジットしてください。pixelfx 自身も Hugo Duprez の Sprite Fusion ピクセルアート VFX（MIT）と rehan-remade の Hollow Crown（MIT）をクレジットしています。hibit の画像で使ったエフェクトの出典は [CREDITS-pixelfx.txt](./src/hibit/CREDITS-pixelfx.txt)。詳細は [THIRD_PARTY_NOTICES.md](./THIRD_PARTY_NOTICES.md)。

## スターの推移

<a href="https://www.star-history.com/?repos=0x0funky%2Fagent-sprite-forge&type=date&legend=top-left">
 <picture>
   <source media="(prefers-color-scheme: dark)" srcset="https://api.star-history.com/chart?repos=0x0funky/agent-sprite-forge&type=date&theme=dark&legend=top-left" />
   <source media="(prefers-color-scheme: light)" srcset="https://api.star-history.com/chart?repos=0x0funky/agent-sprite-forge&type=date&legend=top-left" />
   <img alt="Star History Chart" src="https://api.star-history.com/chart?repos=0x0funky/agent-sprite-forge&type=date&legend=top-left" />
 </picture>
</a>

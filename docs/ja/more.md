# もっと詳しく：各バージョンの新機能

[README](../../README.ja.md) · このページは README から移したものです。内容は変えていません。

## 一枚の原画 → ゲームで使えるスプライト一式

**Claude Code**（プラグイン）、**Codex**、**Grok**、**Antigravity** 向けのエージェント skills です。エージェントが手元で最良の画像生成経路で原画（master still）を一枚作り、その原画からアクションごとに一本の image-to-video 動画を生成します。決定的な Python ツールが各アクションを検査、キー抜き、位置合わせ、ループ選択、リタイム、仕上げ（finish）、パッケージ化し、Godot、Aseprite、Web ゲームに渡します。

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/v040/aria-set.gif" alt="Aria の 6 アクションを実時間で再生：idle、歩き、走りのループと、攻撃、ジャンプ、被ダメージのワンショット" width="600" />
  <br />
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/v040/aria-in-scene.gif" alt="生成した草原の背景を Aria が走り、剣を突き出してまた走り出す" width="760" />
  <br />
  <em>原画一枚（ローカル Codex CLI で生成）→ アクションごとに Grok の image-to-video → 6 アクション。すべてのフレームは 2026-10-06 の実機実行の出力です。</em>
</p>

## v1.1 の新機能：言葉から作る動き、回る物、八方向

これまでキャラクターの動きは、どれも一本の動画から始まっていました。これからは**画像モデルが動きそのものを設計**できます。何が起きるかを言葉で伝えると、まずキーになる絵を描き、次にその間の絵を描きます。ツールはそのすべてを、あなたのスプライトの大きさ、色、ピクセルに合わせます。動画もスケルトンも要りません。絵だけでは苦手だった二つのものには、専用のツールができました：**回って、光を受けて、壊れる荷車や井戸や宝箱**と、**八方向に歩く小さなキャラクター**です。

<table>
  <tr>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/motion/lion.webp" alt="苔むした石の獅子が赤い首輪と金の鈴をつけ、夕暮れの神社の庭に歩いて入り、前脚を上げて踏みつけ、土ぼこりが上がる" width="410" />
      <br />
      <strong>入れ替わらない四本の脚</strong>
      <br />
      <sub>歩きを描くあいだ、脚は一本ずつ別の目印の色になり、あとで元の色に戻ります。手前の脚と奥の脚が入れ替わりません。</sub>
    </td>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/motion/fox.webp" alt="白い髪に狐の耳の女剣士が、満月の竹林の木道で身を沈め、跳び上がって刀を振り下ろす。続けて同じ動きをゆっくりもう一度" width="410" />
      <br />
      <strong>13 枚で跳んで斬る</strong>
      <br />
      <sub>最初はゲームの速さ、次は四倍ゆっくり。手はまず色付きの手袋で描き、そのあと一つずつ大きく描き直しました。</sub>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/motion/things.webp" alt="縞の日よけの屋台と赤い屋根の井戸が石畳の広場で回り、灯りがまわりを巡る。二つともばらばらに壊れ、また元に戻る" width="410" />
      <br />
      <strong>回って、光を受けて、壊れる</strong>
      <br />
      <sub>二つで絵は一枚だけ。どの向きも、光も、破片も、形から計算します。</sub>
    </td>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/motion/ways.webp" alt="赤い頭巾の小さな鍛冶屋が八人、輪になって同時に八方向へ歩き、一つの灯りがその中を回る" width="410" />
      <br />
      <strong>一人を、八方向に</strong>
      <br />
      <sub>描くのは五方向、残り三つは左右反転。頭と顔はどの一歩でも同じです。</sub>
    </td>
  </tr>
</table>

<sub>うしろの場所はそれぞれ一枚の絵です。土ぼこり、灯り、影は、この紹介用にスクリプトで加えました。</sub>

▶ [v1.1 の映像を見る](https://github.com/0x0funky/agent-sprite-forge/releases/tag/v1.1.0)（75 秒、音あり）

| 頼むもの | これまで | これから |
|---|---|---|
| 攻撃やジャンプ | 動画を作り、崩れたコマを描き直す | 言葉からキーの絵を六枚、それから間の絵。動画は不要 |
| 四本脚のモンスター | 脚は動画まかせ | 描くあいだ脚ごとに色があり、手前の脚は最後まで手前のまま |
| 荷車、井戸、宝箱 | 一方向から見た絵が一枚 | 一枚の絵から 32 方向。ゲームの灯りを受け、ばらばらに壊れる |
| マップの上の人 | 正面、背中、横 | 八方向。v1.0 の動きのある見下ろしマップでも使える |

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/motion/map.webp" alt="小さな鍛冶屋が、石灰を塗った家と光る水の灯りのあいだを抜け、海底の町を上下左右と斜めに歩く" width="640" />
  <br />
  <em>v1.0 のときに別のエージェントが作った海底の町を歩く鍛冶屋。マップのファイルを一行変えるだけです。</em>
</p>

### 動きはこう描かれる

<table>
  <tr>
    <td align="center" width="33%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/motion/move-1.webp" alt="緑の地に描かれた六つのポーズ：身を沈めてから着地するまでの狐の女剣士。袖は青と黄、手袋は紫と水色" width="270" />
      <br />
      <strong>1. 言葉から、キーの絵を六枚</strong>
      <br />
      <sub>画像モデルは完成したスプライトを見ながら、何が起きるかを読みます。手袋と袖を目印の色にして、両手を見分けます。</sub>
    </td>
    <td align="center" width="33%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/motion/move-2.webp" alt="同じ六つのポーズをもう一度、少し大きく、四角いピクセルできれいに" width="270" />
      <br />
      <strong>2. 同じ六枚を、スプライトのマス目で</strong>
      <br />
      <sub>ツールが大きさを合わせ、画像モデルがきれいに描き直します。</sub>
    </td>
    <td align="center" width="33%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/motion/move-3.webp" alt="二十四の小さな窓に手が一つずつ。ほとんどが刀の柄を握っている" width="270" />
      <br />
      <strong>3. 手を一つずつ、大きくもう一度</strong>
      <br />
      <sub>手袋が、物を握る手になります。</sub>
    </td>
  </tr>
</table>

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/motion/move-4.webp" alt="完成した跳び斬りの十三枚：立ち、沈み、踏み切り、刀を頭上に構えた空中、振り下ろし、低い着地、立ち直り。服は赤に戻っている" width="820" />
  <br />
  <em><strong>4. できあがり：13 枚。</strong> ツールが目印の色を元に戻し、足を地面にそろえ、一枚ごとの時間を決めました。</em>
</p>

エージェントはすべての絵を拡大して見て、おかしいものだけを描き直させます。ツールは目が見落とすものを測ります：足のすべり、15 % 大きくなった体、二つある腕。

### 息をする待機

v1.2 の新機能です。これまでの待機は、全体が一段上下するか、マフラーだけが揺れて体は止まったままでした。いまは画像モデルが深い呼吸を一つ描きます。膝、腰、胸、肩、腕がすべて動きます。ツールが完成済みの頭と足をその上に戻すので、顔はどの絵でも同じピクセルです。石の巨像では石をひとつも描き直さず、画像モデルの絵からそれぞれの行き先だけを読み取ります。

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/motion/idle.webp" alt="木の面をつけ、たてがみが燃える灰色の狼が、夜の雪道に二度立っている。左は火だけが動き、右は全身で息をしている" width="768" />
  <br />
  <em>左がこれまで、動くのは火だけ。右がいま。絵は四枚、すべて言葉から。</em>
</p>

下半身で動く部分：女戦士は 0 から 82 %、石の巨像は 12 から 80 %、四つ足の狼は 0 から 87 %。主人公、仲間、ボスのためのものです。小さなキャラクターには、絵を使わないこれまでの呼吸で十分です。ガイド：[living-idle.md](../../skills/generate2dsprite/references/living-idle.md)（英語）。

### 物はこう作られる

<table>
  <tr>
    <td align="center" width="33%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/motion/thing-1.webp" alt="荷車と井戸の素の形：正面、横、上から" width="270" />
      <br />
      <strong>1. 形はエージェントが組む</strong>
      <br />
      <sub>単純な立体だけです。荷車は 22 個、井戸は 8 個。</sub>
    </td>
    <td align="center" width="33%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/motion/thing-2.webp" alt="同じ向きを描いた絵：板、釘、縞の日よけ、屋根板、苔のついた石、銅のやかん" width="270" />
      <br />
      <strong>2. その上に絵を一枚</strong>
      <br />
      <sub>板も縞も苔も、画像モデルが描きます。</sub>
    </td>
    <td align="center" width="33%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/motion/thing-3.webp" alt="完成した荷車と井戸を、それぞれ四つの向きから" width="270" />
      <br />
      <strong>3. どの向きからでも</strong>
      <br />
      <sub>どのマスも自分の向きを知っているので、一つの灯りが全体を照らします。</sub>
    </td>
  </tr>
</table>

八方向のキャラクターも同じやり方です。関節のある単純な体を作り、立つ姿と歩く姿を描いてもらい、体の部位ごとに読み戻します。

### 同じロボットを三通りの組み合わせで

同じスプライト、同じ依頼（両手でハンマーを振り上げ、一撃でたたきつける）を、ガイドだけを渡した三つのエージェントに一回ずつ。違いを見るためのもので、順位ではありません。

<table>
  <tr>
    <td align="center" width="33%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/motion/robot-1.webp" alt="さびたロボットが両手で大きなハンマーを振り上げ、地面にたたきつける" width="270" />
      <br />
      <strong>指揮は Claude Opus 5.6、絵は Codex</strong>
      <br />
      <sub>17 コマ、10 枚、64 分。動きはいちばん大きく、時間の多くは修正に使いました。</sub>
    </td>
    <td align="center" width="33%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/motion/robot-2.webp" alt="さびたロボットが両手で大きなハンマーを振り上げ、地面にたたきつける" width="270" />
      <br />
      <strong>Codex だけ</strong>
      <br />
      <sub>10 コマ、4 枚、8 分。きれいで、両足はずっと地面についています。</sub>
    </td>
    <td align="center" width="33%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/motion/robot-3.webp" alt="さびたロボットが両手で大きなハンマーを振り上げ、地面にたたきつける" width="270" />
      <br />
      <strong>Antigravity だけ</strong>
      <br />
      <sub>8 コマ、2 枚、23 分。そこで画像の利用枠がなくなり、キーポーズの間の絵はありません。</sub>
    </td>
  </tr>
</table>

### Codex だけで、三つの新しいやり方すべて

さらに三つの新しいエージェントで試しました。どれも Codex（GPT-6.3 Astra）で、渡したのはガイドと依頼一つだけ、一回ずつです。指揮も絵も Codex なので、このサブスクリプション一つで三つとも作れます。

<table>
  <tr>
    <td align="center" width="33%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/motion/codex-1.webp" alt="魔女がほうきを帽子の上まで振りかぶり、大きく踏み込んで右へ打ち込む" width="270" />
      <br />
      <strong>魔女のほうき</strong>
      <br />
      <sub>13 コマ、5 枚、11 分。戻りの動きで、ほうきが少し短くなります。</sub>
    </td>
    <td align="center" width="33%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/motion/codex-2.webp" alt="真ちゅうの帯が付いた船の大砲が一回転し、ばらばらに砕けて、また元に戻る" width="270" />
      <br />
      <strong>船の大砲</strong>
      <br />
      <sub>一枚の絵から 32 方向と 16 個の破片、6 分。砲身に小さな黒い点が残っています。</sub>
    </td>
    <td align="center" width="33%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/motion/codex-3.webp" alt="オレンジ色のバイザーの宇宙飛行士が二列に八人、同時に八方向へ歩く" width="270" />
      <br />
      <strong>宇宙飛行士</strong>
      <br />
      <sub>八方向、立ちと歩き、6 枚、8 分。ヘルメットの光は左右で入れ替わります。</sub>
    </td>
  </tr>
</table>

### 新しいやり方に必要なもの

- **必要なもの**：画像の経路。私たちは Codex CLI（サブスクリプション）を使いました。動画の経路も Blender も不要です。
- **枚数と時間**：石の獅子、歩きと踏みつけ：17 枚。跳び斬り：13 枚、うち 7 枚を使用。荷車と井戸：合わせて 3 枚。鍛冶屋：7 枚。捨てた絵や試しの絵も数えています。一枚は約一分で描けました。
- **手に入るもの**：一枚ずつの絵と、動画のやり方と同じ `clips.json`（時間とイベント）。だから後の工程はこれまで通りです：確認ページ、Aseprite、Godot（こうして作った五組を Godot 4.5.1 で読み込んで確認）、Web ゲーム、v1.0 の遊べるページ。回る物と八方向のキャラクターには法線マップも付きます。
- **変わらないもの**：アクション一式は、これまで通り一アクション一動画が既定です。Grok だけを使う方も動画のままにしてください。試したところ、形の絵に従いませんでした。Pixel looks、hibit、HD はそのままです。
- **起きる失敗**：画像モデルはずれます：最初のキーの絵は脚が長すぎ、手が三本の絵が一枚あり、一段まるごと小さく描かれたこともありました。大きさ、マス目、足のすべりはツールが知らせます。手と顔は目で見てください。[数字のすべて](../validation-2026-12-27.md)、[制限](../known-limitations.md)（英語）。
- **私たちの発明ではないもの**：キーの絵から描くのはアニメーションと同じくらい古い方法、物を薄切りにして重ねるのも昔からの技、ポーズを付けた人形を手本に渡すのもよくあるやり方です（[説明](../../THIRD_PARTY_NOTICES.md)）。ここにあるコード、文章、キャラクターは私たちのものです。
- **試した環境**：Windows PC 一台、エージェントは Claude Opus 5.6。そのあと、ガイドだけを渡した新しいエージェント九つで試しました。Claude Sonnet 5.6 三つが料理人、養蜂家、小舟と郵便受けを、残りの六つが上のロボット、魔女、大砲、宇宙飛行士を作っています。つまずいた箇所は直してあります。

そのまま使えるプロンプトは [English README](../prompts.md#painted-moves-turning-things-eight-directions) に。ガイド（英語）：[描いて作る動き](../../skills/generate2dsprite/references/painted-motion.md)、[回る物](../../skills/generate2dsprite/references/turning-things.md)、[八方向](../../skills/generate2dsprite/references/eight-directions.md)。ついでに直した小さな不具合は[変更履歴](../../CHANGELOG.md)にあります。

## v1.0 の新機能：一人のキャラクターから、遊べるゲームへ

ASF がこれまで渡してきたのは部品でした：スプライト、マップ、ループ。これからはエージェントが、まるごと遊べるものを三つ作れます：**HD-2D のボス戦**、**本当の奥行きがある横スクロールのステージ**、そして**動きのある見下ろしマップ**。できあがりは HTML ファイル 1 つで、ブラウザーで開けばすぐ遊べます。投稿用の動画も同じページから録画します。下の三つのゲームは私たちが作ったもので、このやり方でどこまで行けるかを示します。ツールはここからまとめました。

<p align="center">
  <a href="https://github.com/0x0funky/agent-sprite-forge/releases/tag/v1.0.0"><img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/film-poster-en.webp" alt="動画の最後の一枚：夜の神社の前に金色の 1.0。石灯籠の巨人、木の生えた熊、三つのゲームの主人公、鍛冶屋のロボット" width="820" /></a>
  <br />
  <em>▶ <a href="https://github.com/0x0funky/agent-sprite-forge/releases/tag/v1.0.0">v1.0 の動画を見る</a>（1 分 43 秒、英語版と中国語版）。ゲームの場面はすべて実際に動いているゲームの録画です。</em>
</p>

| 頼むもの | これまで | これから |
|---|---|---|
| 戦闘 | 平らな背景画の前に立つスプライト | 絵から組み立てた 3D の舞台に本物の光源。ボスは腕や脚を壊され、その後は戦い方が変わる |
| 横スクロール | 重なって流れる平らなレイヤー | 本当に奥行きのある家並み。バルコニー、軒、提灯が前に出て影を落とし、通る人にも光が当たる |
| 見下ろしマップ | タイル、または何も動かない一枚の絵 | 草、木、布、水が一つの風で動き、人が通ると草が分かれる。夜は灯りが照らす。物の後ろや木の下も歩ける |
| 攻撃の動き | 動画のコマをそのまま使う：テストでは 12 枚中 4 枚が崩れていた | 崩れたコマを自動で見つけ、そこだけ描き直す：12 枚すべて無傷 |

<table>
  <tr>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/nine-tails.webp" alt="狐の女剣士が炎をまとった巨大な九尾の狐を呼び、石の巨人を駆け抜けて倒す" width="410" />
      <br />
      <strong>とどめの大技</strong>
    </td>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/library.webp" alt="夕暮れの砂漠の図書館跡で、狐火が巨大な甲虫の背中の本棚の扉を吹き飛ばす" width="410" />
      <br />
      <strong>二つ目の戦闘：砂漠の図書館</strong>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/rooftops.webp" alt="配達人が開いた傘で満月の前の暗い水面を滑空し、屋根に降りて提灯のお化けに斬りかかる" width="410" />
      <br />
      <strong>水の上を越えて</strong>
    </td>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/boss.webp" alt="古い門の前の桟橋で、配達人が巨大なアンコウと戦う" width="410" />
      <br />
      <strong>街の終わりのボス</strong>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/painter-grass.webp" alt="絵描きが背の高い草の中でカワウソを追い、草が左右に分かれる。干し草のロール、ルピナス、凧が引っかかった木" width="410" />
      <br />
      <strong>背の高い草の中へ</strong>
    </td>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/painter-home.webp" alt="夜の村：窓と街灯が灯り、みんなが井戸を囲み、暗がりに滝が落ちる" width="410" />
      <br />
      <strong>同じ村の夜</strong>
    </td>
  </tr>
</table>

**できるのはあなたの世界で、私たちのものではありません。** 上のゲームはテンプレートではありません。ASF には決まった画風がありません。ガイドには写せる色も文章もなく、あなたが答える質問だけがあり、ツールはただの白い昼の光から始まります。だからエージェントが最初に作るのは、あなたのゲームの小さな場所を、まったく違う三、四通りの描き方で描いた絵です。あなたが選び、その後の絵はすべてそれに従います。

<table>
  <tr>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/yours-manner-poster.webp" alt="輪郭線のない柔らかな灰色で描いた船の家とクレーン、サフラン色のコートの走者" width="410" />
      <br />
      <strong>ポスターカラー</strong>
    </td>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/yours-manner-linocut.webp" alt="同じ場所を版画に：黒い継ぎ目、彫り跡、紙の白が雪、オレンジのコートだけが色" width="410" />
      <br />
      <strong>三色の版画</strong>
      <br />
      <sub>選ばれたのはこれ</sub>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/yours-manner-toy.webp" alt="同じ場所をコバルトブルーの上の丸い木のおもちゃに" width="410" />
      <br />
      <strong>塗った木のおもちゃ</strong>
    </td>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/yours-manner-wool.webp" alt="同じ場所を毛糸の縫い目で" width="410" />
      <br />
      <strong>毛糸の刺しゅう</strong>
    </td>
  </tr>
</table>

本当に同じにならないか。まっさらなエージェント三つに、短い依頼を一つずつとこのガイドだけを渡し、誰も手伝いませんでした：

<table>
  <tr>
    <td align="center" width="33%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/yours-desert.webp" alt="真昼の砂漠の市場：ざくろ色の上着を着て白い鳩を頭にのせた少女が、スイカの浮かぶ水路とラクダとスイカの屋台のそばを歩く" width="270" />
      <br />
      <strong>「正午の砂漠の市場」</strong>
      <br />
      <sub>画像 22 枚、36 分</sub>
    </td>
    <td align="center" width="33%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/yours-snow.webp" alt="版画のような雪の港：オレンジのコートの少女が、伏せた船の家、氷に閉じ込めた灯り、クレーンの前を走る" width="270" />
      <br />
      <strong>「雪の港」</strong>
      <br />
      <sub>画像 26 枚、35 分</sub>
    </td>
    <td align="center" width="33%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/yours-sea.webp" alt="深い青緑の海底の街：朱色の浮きを背負った小さな潜水士が、しっくいの家、海流で回る風車、砂にゆれる光の網の間を歩く" width="270" />
      <br />
      <strong>「海の底の街」</strong>
      <br />
      <sub>画像 22 枚、37 分</sub>
    </td>
  </tr>
</table>

同じ一文を三回渡したら？最初は、三つの村のうち二つが同じゲームのようでした。今は、あなたが言わなかった部分をくじで決めます。もう三回試すと、三つはまったく似ていませんでした。

別の一文「ブラウザで歩ける小さな島を作って」も、新しい三つのエージェントに渡しました。一段が一つのエージェントです。作り始める前に、このような四枚の絵から一枚を選びます：

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/yours-islands.webp" alt="三段に並んだ十二枚の小さな絵。一段目：海鳥の島、板の小屋に厚い海草の屋根。二段目：屋根瓦だけでできた島と、途中で終わった橋。三段目：船の鉄板で作られた墓の島。同じ段の四枚は、同じ場所を四通りの描き方で描いたもの" width="820" />
</p>

それでも同じところはあります。風、水、灯りはどのプロジェクトでも同じコードで、絵は同じ画像モデルから来ます。何を頼まれ、何を作り、ツールのどの欠点を見つけたか（すべて修正済み）は[ここ](../worlds-2026-12-24.md)に書いてあります。

**一枚の平面図から、歩いて入れるマップへ。** 平面図に費用はかからないので、エージェントは道筋が決まるまで描き直します。その後、画像モデルが地面を一枚ずつ重ねて描き、立つ物と生える物は一つずつ別に描きます。`top_down.py` がすべてを本物のピクセルに読み取り、組み立て、たどり着けない場所を知らせ、ページにします。Blender は要りません。同じマップは Tiled、Godot、LDtk 用のデータとしても出せますが、そこには風と光はありません。

<table>
  <tr>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/map-plan.png" alt="五色の平らな地図：道、広場、崖、畑、小川は純粋な青" width="410" />
      <br />
      <strong>1. 平面図はエージェントが描く</strong>
    </td>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/map-ground.webp" alt="同じ地図を地面として描いたもの：草地、土の道、石畳の広場、崖。小川はまだ青" width="410" />
      <br />
      <strong>2. その上に地面を描く</strong>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/map-things.webp" alt="マゼンタの地に十八個の小物：樽、木箱、かご、植木鉢、蜂の巣箱、巣箱、かかし" width="410" />
      <br />
      <strong>3. 上に立つ物は一つずつ描く</strong>
    </td>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/map-in-the-game.webp" alt="ゲーム画面：絵描きが橋を渡り、下を水が流れ、木漏れ日が道に落ちる" width="410" />
      <br />
      <strong>4. ゲームの中で</strong>
    </td>
  </tr>
</table>

**一枚の絵から、本当の奥行きを。** 同じ画像モデルが三枚を描きます：家の正面、その奥行き、光る所だけを残した絵。三枚はぴったり重なるので、手作業のモデリングは要りません。`side_view.py` が絵を奥行きどおりに本物のピクセルへ切り分け、Blender が街全体の光を一度だけ計算し、遊んでいる間はページがそれを組み合わせます。

<table>
  <tr>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/front-painting.png" alt="提灯屋の正面。均一な光で、マゼンタの地に描かれている" width="410" />
      <br />
      <strong>1. 家の正面を、均一な光で描く</strong>
    </td>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/front-depth.png" alt="同じ店のグレーの絵：提灯と屋根の縁はほぼ白、奥の部屋はほぼ黒" width="410" />
      <br />
      <strong>2. 奥行き：明るいほど手前</strong>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/front-light.png" alt="同じ絵を黒くし、窓と提灯だけを残したもの" width="410" />
      <br />
      <strong>3. 光る所だけ</strong>
    </td>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/front-in-the-game.webp" alt="ゲーム中の夜の提灯屋：暗い店先で提灯が光り、濡れた板を照らし、雨が降っている" width="410" />
      <br />
      <strong>4. ゲームの中で</strong>
    </td>
  </tr>
</table>

**攻撃の絵が崩れません。** `pixel_motion.py` が動画モデルの崩したコマに印を付け、その分だけ描き直します。残りは動画のコマのままです。普通のピクセルキャラクターではこれが既定になりました。試したのは攻撃だけで、歩きと待機はまだです。

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/strike-torn.png" alt="傘の攻撃の 4 コマを上下二段で。上は顔がぼやけ、コートが茶色い塊に崩れ、白い弧が付いている。下は同じ 4 つの瞬間がきれいに揃っている" width="820" />
  <br />
  <em>一つの攻撃の 4 コマ。上は動画モデルのまま、下は描き直してスプライト自身のピクセル格子に読み戻したもの。</em>
</p>

- **必要なもの：** 画像生成の経路、動き用の動画生成の経路、Chrome または Edge。戦闘と横スクロールには [Blender](https://www.blender.org/download/) 4.2 以降（無料）も必要で、なければこの二つはこれまでどおり平らな背景画や平らなレイヤーになります。見下ろしマップに Blender は要りません。
- **できるもの：** 14〜21 MB の HTML ファイル 1 つと動画。Web ページであり、Godot や Unity のプロジェクトではありません。絵は持っていけ、見下ろしマップはデータとして持っていけますが、光と風はまだです。
- **時間と費用：** 港町とボスは約 2 時間、画像 136 枚、動画 19 本。図書館の戦闘は 3 時間未満。小さな絵描き（マップ 4 枚と 4 分半の物語）は 4 時間 20 分、画像 112 枚、動画 15 本。ガイドだけを渡した新しいエージェントは、3 つ目の通り（秋の山村、ボスなし）を 29 分、画像 12 枚で作りました。API の費用はかからず、自分たちの Codex と Grok のサブスクリプションを使いました。
- **誰が何を作ったか：** Claude Opus 5.6 が設計、舞台、光、ゲーム、効果音。Codex CLI の画像モデルがすべての絵。Grok が動きの元になる動画。GPT-6.3 Astra が三つのゲームの音楽と絵描きのゲームの効果音で、これらは ASF では作りません。
- **試したのは Windows PC 1 台（RTX 4090）の Chrome と Edge、エージェントは Claude Opus 5.6 だけです。** 石灯籠の巨人、配達人、絵描きは先に専用のスクリプトで作り、そこからツールをまとめました。図書館の戦闘はそのツールで作り、港町と絵描きの村もツールで作り直しています。敵、ボス、会話、物語はゲームごとのスクリプトで、ASF が作るのは場所と光と動きです。
- 詳しくは [English README](../playable-games.md)、[hd2d-battle.md](../../skills/generate2dmap/references/hd2d-battle.md)、[side-view.md](../../skills/generate2dmap/references/side-view.md)、[top-down.md](../../skills/generate2dmap/references/top-down.md)、[own-look.md](../../skills/generate2dmap/references/own-look.md)（自分だけの見た目を決める）。

## v1.0 の新機能：Antigravity CLI を画像生成の経路に、そしてエージェントに

Google の Antigravity CLI（`agy`）は Codex CLI と同じく画像生成モデルを内蔵しています。これがローカルの画像生成経路 `antigravity-cli` になりました。ご自身のサインインとサブスクリプションの枠で動き、API キーは使いません。画像の生成と参考画像による編集ができ、動画は作りません。API キーがない場合、画像は Codex、Antigravity、Grok の順に試します。`--route antigravity-cli` で直接指定することもできます。`agy` をインストールし、ご自身のターミナルで一度 `agy` を開いてサインインすると、`forge_doctor.py` にこの経路が表示されます。詳細は [cli-routes.md](../../skills/generate2dmedia/references/cli-routes.md#antigravity-local-cli)。

作業全体を任せることもできます。skills をインストールして一つ頼むだけで、Antigravity CLI は計画、描画、切り抜き、検査を自分で行い、石灯籠（18x48 ピクセル、15 色、くっきりした輪郭）を約 7 分、一度目で仕上げました。Windows PC 一台での小さな一点の例です。動画には引き続き Grok または API キーが必要です。

## v0.7 の新機能：AI の絵を本物のピクセルに、v0.6 より良く

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/pixel-v07/cast.gif" alt="神社の護衛剣士、旅の女剣士、ハンマーを持つ Forge Bot、笠をかぶった狸の妖怪が夕暮れの戦場で待機している" width="800" />
  <br />
  <em>v0.7 で作った 4 体を 1x で描画し 2 倍で表示：それぞれ約 80 px、48 色。待機では体はスプライト自身のピクセルで呼吸し、髪・リボン・アンテナ・しっぽの揺れは画像から動画への生成クリップから。背景は生成画像を 480x270・64 色に落としたもの。</em>
</p>

v0.7 は v0.6 の pixel looks のアップグレードです。同じデザイン・同じ画像モデルを v0.6.0 と v0.7.0 で 1 回ずつ：80 px の弓使いの目は v0.6.0 ではなく、v0.7.0 は整数ピクセルの目。AI のピクセル画像の読み取りは v0.6.0 が 4 枚中 2 枚正解（誤読の 1 枚は半分のサイズで顔が崩れる）、v0.7.0 は 4 枚すべて正解。護衛剣士の待機で元画像と違うマスは v0.6.0 で 44%、v0.7.0 で 10%。サイズは v0.6.0 では画像任せ（今回 100 px）、v0.7.0 は計画どおり 80 px。

**良くなった理由：** 画像モデルは本物のピクセルを置けません。絵をそのまま縮小すると輪郭がぼやけ、色は千を超え、小さな目は消えます。「ピクセルアート」を頼むと、ブロックの大きさがばらばらで、1 マスに何色も混ざります。v0.7 は承認済みのキャラクターを、デザインから作った定規の隣で、**キャラクター自身のピクセルグリッドの上に**もう一度描かせ、1 マスずつ読み戻します。1 マス 1 色、顔と細部はデザインのまま、高さは計画どおりです。同じ弓使いで比べると、縮小は 1,419 色で目が消え、AI に直接描かせると 75,873 色で 38% のマスに複数の色、ASF v0.7 は 48 色・1 マス 1 色・整数ピクセルの目。

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/pixel-v07/steps-design.png" alt="デザイン" width="200" />
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/pixel-v07/steps-ruler.png" alt="80 px の定規（3 倍表示）" width="198" />
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/pixel-v07/steps-redraw.png" alt="定規の隣で描き直した画像（3/8 に縮小）" width="196" />
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/pixel-v07/steps-master.png" alt="読み戻した 1x マスター（3 倍表示）" width="198" />
  <br />
  <em>左から：承認したデザイン → 定規（hibit で 80 px、生成なし）→ グリッドに沿った描き直し → 読み戻したマスター（66x81、48 色）。</em>
</p>

- **`pixel_look.py ask-redraw` / `redraw`**（generate2dsprite）：デザインを計画した高さの定規にし、その隣で描き直します。7 px のセルにも収まらない横長のキャラクターは高さを自動で下げます。目は整数ピクセルで描くよう求めます（同じ定規と同じ説明で、80 px の弓使いの目：v0.6.0 はなし、v0.7.0 は白 1・緑 2）。最小のセルでは顔全体も同様です。
- **まずサイズ**：生成前に `lineup` で定規を並べて確認できます。サイズから作るキャラクター 1 体に画像は 2 枚（デザインと描き直し）。自由に描かれた画像のグリッドは FFT とコームで探します（テスト画像で正解：v0.6.0 は 4 枚中 2 枚、誤読の 1 枚は半分のサイズに。v0.7.0 は 4 枚）。
- **`pixel_motion.py`**（video2dsprite）：アクションに必要な余白を自動で確保（60x57 の攻撃：頭上 11 セル → 37 セル）、切れたりぼやけたフレームを避けて選びます（刀が切れたフレーム：6 枚中 3 枚 → 0 枚）。待機は 1 秒以上、体をスプライトに固定して自分のピクセルで呼吸します（同じキャラクターの待機で元画像と違うマス：v0.6.0 44% → v0.7.0 10%）。Forge Bot も新しい方法で作り直しました。
- 詳しくは [English README](../pixel-styles.md#real-pixels-from-ai-pictures-v07) と [references/pixel-looks.md](../../skills/generate2dsprite/references/pixel-looks.md)。

## v0.6 の新機能：pixel looks、参考画像に沿った 1x ピクセルスプライト

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/pixel-looks/battle.gif" alt="384x216 の背景での戦闘：剣士が登場してスケルトンナイトに斬られ、反撃し、魔法使いの魔法でナイトが倒れ、フロストドラゴンが吠えて飛びかかり、最後の一撃で倒れ、剣士が剣を掲げる" width="768" />
  <br />
  <em>この戦闘のキャラクターと動作は pixel looks の出力です（1x でレンダリング、2 倍表示）：1x キャラクター 4 体（マスターは 33x55〜87x86）、image-to-video から読み戻した 14 セット・168 枚の動作。背後の背景は、生成した絵を 384x216・40 色に落としたものです。白いヒットフラッシュとスケルトンナイトのフェードはデモ側の演出です。</em>
</p>

画像モデルに「ピクセルアート」を頼むと、描かれるのは「ピクセルのように見える絵」です。ブロックの大きさは不揃い（この絵では 15〜30 px）、小さなキャラクター 1 体に 88,410 色、輪郭はぼやけています。スプライトのサイズにそのまま縮小しても 1,033 色が残ります。hibit はそもそもピクセルアートを頼みません。**pixel looks** はその逆で、「好きなルックに沿った」クラシックな小さなスプライトのための経路です。ルックは言葉で説明せず、気に入ったスプライト 1 枚をキャスト全体の参考にして、モデルが描いた絵を本物のグリッドに読み戻します：絵自身のグリッドを見つけ、ブロックごとにフラットな 1 色を取り、キャラクターの比率を保ち、色数をパレットにまとめ、輪郭線をルールで閉じます。結果は数えられます：33x55 ピクセル、48 色、アルファは 0 か 255 のみ。

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/pixel-looks/kael-picture.png" alt="画像モデルが描いた銀髪の剣士" width="340" />
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/pixel-looks/kael-plain-resize.png" alt="同じ絵をそのまま 33x55 に縮小、7 倍表示" width="259" />
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/pixel-looks/kael-master.png" alt="同じ絵から作った 1x スプライト、7 倍表示" width="259" />
  <br />
  <em>左：モデルが描いた絵（1254x1254、キャラクターだけで 88,410 色）。中：そのまま 33x55 に縮小（1,033 色）。右：<code>pixel_look.py master</code>（33x55、48 色、半透明ピクセルなし）。</em>
</p>

- **`pixel_look.py`**（generate2dsprite）：`ask-master` / `master` で 1x のマスタースプライトを作り、`ask-cast` / `cast` で他のキャラクターをマスターの隣に描かせてピクセルサイズと身長を揃え、`ask-pose` / `pose` と `ask-view` / `view` でマスターからポーズと横・後ろ向きを作り、`lineup` で高さを確認します。
- **`pixel_motion.py`**（video2dsprite）：`prepare`、`frames`、`finish`、`measure`、`breath`。image-to-video の各フレームをスプライトのグリッドとパレットに読み戻し（攻撃：145 フレームから 21 枚）、nearest サンプリングの `animation.json` 3.0 を出力します。
- **指定したときだけ動きます**。他は何も変わりません：HD・ピクセル・hibit の各 finish と既定値はそのままです。参考画像が決めるのはルックだけで、キャラクターは自分のものを使ってください。詳細は [English README](../pixel-styles.md#pixel-looks-1x-sprites-that-follow-a-reference-v06) と [references/pixel-looks.md](../../skills/generate2dsprite/references/pixel-looks.md)。

## v0.5 の新機能：hibit、フラットな AI 画を本物のピクセルアートに

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/hibit/hibit-gameplay.gif" alt="Pip's Star Grove：キツネの魔法使い Pip が両側から這い寄る溶岩スライムに流れ星を落とし、コインが落ちる" width="960" />
  <br />
  <em>Pip's Star Grove：hibit の出力だけで作った 1 画面のデモ。オートパイロットの実機プレイ（ネイティブ 480x270、2 倍表示）。エフェクト：Patch による <a href="https://github.com/patch-gg/pixelfx">pixelfx</a>（MIT）。</em>
</p>

画像モデルに「ピクセルアート」を描かせないでください。**hibit** スタイルはモデルにフラットな線なしの絵を描かせ、ピクセルは後処理で作ります。キャラクターごとに元画素から学習した 1 つのパレット、8x8 の多数決縮小（混色しない）、ちらつきを抑えるヒステリシス、目のハイライトを残す掃除、二値アルファ、そしてキャラクター自身の色から取る 1 px のアウトライン（`--outline auto`、固定のオレンジは使いません）。

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/hibit/hibit-master-to-pixels.png" alt="Pip のフラットな原画、80 px の hibit 仕上げ（4 倍表示）と 17 色パレット" width="520" />
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/hibit/hibit-cast.gif" alt="Pip と溶岩スライムの各アクション、2 倍・実時間" width="360" />
</p>

- **`master_still.py --finish hibit`**：フラットな線なしの原画。**`finish_frames.py hibit`** / **`sprite_set.py plan --finish hibit`**：パレット、多数決縮小、ヒステリシス、アウトライン（80 px、12 fps）。**`hibit_plate.py`**：480x270 の背景、14 色、シェードマップ付き。
- **エフェクトは 2 ルート**（`fx_pixelfx.py check` が選択、指定があればそれが優先）：**A：Patch による [pixelfx](https://github.com/patch-gg/pixelfx) を推奨**（独立した MIT プロジェクト。各自 `git clone`、Node 18+ が必要。エフェクトごとに 16-91 フレーム、無料、`render` は `CREDITS.txt` を同梱）。**B：画像生成ルート**（2x2 のエフェクトシート → `process --scale-strategy registered` → `hibit_fx.py pixelize`、エフェクトごとに 4 フレーム、ゲームと同じ画風と配色）。

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/hibit/hibit-fx-pixelfx.gif" alt="ルート A：pixelfx のエフェクト" width="420" />
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/hibit/hibit-fx-imagegen.gif" alt="ルート B：画像生成のエフェクト" width="420" />
  <br />
  <em>左：A（pixelfx）、右：B（画像生成）。50 秒のフルプレイ：<a href="https://github.com/0x0funky/agent-sprite-forge/blob/media/src/hibit/pip-star-grove-pixelfx.mp4">pixelfx 版 MP4</a> · <a href="https://github.com/0x0funky/agent-sprite-forge/blob/media/src/hibit/pip-star-grove-imagegen.mp4">画像生成版 MP4</a>。詳細は <a href="../pixel-styles.md#hibit-real-pixel-art-from-flat-ai-art-v05">English README</a>。</em>
</p>

## 0.4 の新機能：大型アップグレード

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/v040/asf-v040-teaser.gif" alt="Agent Sprite Forge 0.4 teaser" width="720" />
  <br />
  <em>0.4 ティザー：すべてのフレームが ASF の実際の出力です。</em>
</p>

| 実機での計測 | 以前 | 0.4 |
|---|---:|---:|
| ピクセルの狐（48x64、8 フレーム）：フレームあたりの色数 | 594–709 | **16–19** |
| ピクセルの狐：アルファ段階 / フレームあたりの孤立ピクセル（平均） | 199 / 732 | **2 / 75** |
| キー抜き：紫フリンジ（外周の色漏れ、平均） | 0.704 | **0** |
| キー抜き：145 フレームで漏れたキー画素 / 処理時間 | 7,780 / 271 秒 | **0 / 44 秒** |
| 攻撃：ワンショットの長さ | 4.1 秒 | **0.7 秒** |
| カラーロック：隣接フレーム間の色相反転（走りループ） | 352 | **170** |
| QC：誤って却下された良いテイク | 24 本中 18 本 | **24 本中 0 本** |

- **画像生成が最優先：** すべての画像と動画は `route_media.py` を通ります。設定済みの API キー（OpenAI、Google Gemini、xAI、BytePlus、fal.ai）→ サインイン済みのローカル Codex / Antigravity / Grok CLI → 最後の手段としてコードアート（codeart2d）。
- **原画一枚：** `master_still.py` が候補を生成し、編集で直し、`master.json` として承認します。
- **アクション一式：** `sprite_set.py` がアクションごとに動画を生成し、自動 QC とリテイク、ソフトマット（紫フリンジなし）、位置合わせ、ループの自動選択、ワンショットの自動リタイム、HD カラーロック、既定の HD 仕上げ（依頼があればくっきりしたピクセル仕上げ）、エンジン書き出しまで行います。
- **エンジン書き出し：** animation.json 3.0、PNG アトラス、WebM alpha、packed MP4、Godot SpriteFrames / Sprite3D、Aseprite JSON。マップは Tiled、Godot、LDtk。

ビフォー・アフターの画像と詳細：[What's new](../sprite-sets.md#before-and-after-what-changed-in-04)、[CHANGELOG](../../CHANGELOG.md)、[実機記録](../validation-2026-10-06.md)。

## 生成経路と API キー

| 順序 | 経路 | 使う場面 |
|---|---|---|
| 1 | API：設定済みのキー（OpenAI、Gemini、xAI、BytePlus、fal.ai：Kling v3、Veo 3.1、Luma、MiniMax、Wan、Vidu、LTX） | キーの設定が同意とみなされ、毎回の確認はありません |
| 2 | ローカル CLI：サインイン済みの Codex（`image_gen`）、Antigravity（画像、参考画像による編集）または Grok（画像、ACP モードの動画） | キーがない、またはアカウント理由で API が拒否したとき。サブスクリプションの枠を使用 |
| 3 | コードアート（codeart2d） | 最後の手段：経路がまったくないとき、または明示的に依頼されたとき |

キーは環境変数（`OPENAI_API_KEY`、`GEMINI_API_KEY`、`XAI_API_KEY`、`ARK_API_KEY`、`FAL_KEY`）またはユーザー設定ファイル（Windows：`%APPDATA%\agent-sprite-forge\config.json`、macOS／Linux：`~/.config/agent-sprite-forge/config.json`）に置きます。詳細は [Routes and providers](../routes-and-keys.md)。

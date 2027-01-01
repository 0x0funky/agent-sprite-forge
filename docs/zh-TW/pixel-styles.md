# 像素風格：真像素、pixel looks、hibit

[README](../../README.zh-TW.md) · [English](../pixel-styles.md) | 繁體中文

## 一場戰鬥，八種畫風

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/styles/fight-zh.webp" alt="拿長刀的獵人在結冰的瀑布前，衝向一隻頂著鹿頭骨和冰角的巨熊。每砍一刀就打開一個圓圈，圈裡同一場戰鬥換成下一種畫風：8 位元、16 位元、掌機可愛風、Hi-bit、HD-2D、精緻手遊、黑白兩色、水墨" width="800" />
  <br />
  <em>同一個獵人、同一隻魔獸、同一座冰瀑，做成八種畫風（2026-12-31，用 v1.2.1）。這不是套濾鏡：每一種畫風的人物、場景、動作和特效，都各自畫過。</em>
</p>

每一種單獨的動圖在 [README](../../README.zh-TW.md#一場戰鬥八種畫風)。下面的數字是從成品量出來的，大小以像素計：

| 畫風 | 畫面 | 獵人：高、色數 | 魔獸：高、色數 |
|---|---|---|---|
| 8 位元 | 192 × 108 | 29、8 | 52、5 |
| 16 位元 | 320 × 180 | 48、44 | 82、27 |
| 掌機可愛風 | 320 × 180 | 49、29 | 70、27 |
| Hi-bit | 320 × 180 | 48、29 | 91、23 |
| HD-2D | 3D 舞台 | 79、36 | 110、28 |
| 精緻手遊 | 480 × 270 | 76、70 | 141、33 |
| 黑白兩色 | 384 × 216 | 60、2 | 101、2 |
| 水墨 | 480 × 270 | 72、10 | 117、12 |

1. **一個場景，八段描述。** 場景只描述一次，每種畫風各寫一段話，生圖模型就把同一個場景各畫一次（`scene_words.py manners`，[指南](../../skills/generate2dmap/references/own-look.md)）。那段話要講清楚：一顆像素多大、一種材質用幾個色階、東西的邊緣怎麼收、光怎麼表現。黑白兩色那段是這樣寫的：

   > Pixel art with exactly two colours, a warm off-white and a very dark blue-black, and nothing between them. The whole picture is about 300 squares wide. Tone is made only by patterns of single squares: evenly spaced dots, short slanting strokes, checkers. Dark things are filled dark and drawn inside with thin light lines; light things are left empty with a dark contour.

2. **兩個角色單獨再畫一次。** 拿剛才那張圖當範例，把獵人和魔獸畫在純洋紅底上，再把畫出來的方格讀成真正的像素。
3. **動作和待機從文字開始**，用 [`painted_motion.py`](../../skills/generate2dsprite/references/painted-motion.md) 和 [`living_idle.py`](../../skills/generate2dsprite/references/living-idle.md)；特效另外畫。都沒有用影片。
4. **HD-2D 那一張**站在真的立體舞台上，用 [`hd2d_stage.py`](../../skills/generate2dmap/references/hd2d-stage.md) 算出來。

八種加起來，Codex 畫了大約 240 張圖，包含被退掉的。Claude 負責指揮，也自己動手修像素，主要是手和手臂：這兩處請你親眼看過，工具判斷不出來。運鏡、前後景錯開的移動，還有 Hi-bit 那張會動的光，是我們另外寫的小程式，不屬於 ASF。

想看你自己的遊戲有哪些畫風可以選，可以這樣說：

```text
用 $generate2dmap 把我遊戲裡的一個小場景畫成四種差很多的畫風：[什麼地方]、[誰在那裡]、
[只有那裡才有的東西]。我挑一種，之後全部照它畫。
```

## AI 圖轉真像素（v0.7）

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/pixel-v07/cast.gif" alt="神社護衛劍士、流浪女劍士、拿著槌子的 Forge Bot 和戴斗笠的狸貓妖站在夕陽下的戰場上待機：身體上下起伏一個像素，頭髮、緞帶、天線和尾巴輕輕飄動" width="800" />
  <br />
  <em>四個用 v0.7 做出來的角色，以 1x 渲染、2 倍顯示：每個約 80 px 高、48 色。待機時身體用 sprite 自己的像素呼吸，頭髮、緞帶、天線和尾巴的飄動來自圖生影片。背景是一張生成的圖，縮成 480x270、64 色。</em>
</p>

v0.7 是 v0.6 pixel looks 的升級。同一張設計圖、同一個 AI，一次用正式發布的 v0.6.0 程式、一次用 v0.7.0（2026-12-05）：

<table>
  <tr>
    <th width="22%"></th>
    <th align="center" width="39%">v0.6.0</th>
    <th align="center" width="39%">v0.7.0</th>
  </tr>
  <tr>
    <td><strong>臉</strong><br />同一把 80 px 尺規、同樣的描述；10 倍</td>
    <td align="center"><img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/pixel-v07/eyes-v06.png" alt="v0.6.0 的弓箭手臉部 10 倍：沒有眼睛" width="200" /><br />沒有眼睛。</td>
    <td align="center"><img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/pixel-v07/eyes-now.png" alt="v0.7.0 的弓箭手臉部 10 倍：一格白、兩格綠的眼睛" width="200" /><br />整格的眼睛：一格白、兩格綠。</td>
  </tr>
  <tr>
    <td><strong>讀 AI 的像素圖</strong><br />同一張圖，都是 4 倍</td>
    <td align="center"><img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/pixel-v07/grid-v06.png" alt="v0.6.0 把格子抓成兩倍大：讀成 39 px、臉糊掉" width="255" /><br />格子抓成兩倍大：39 px、臉糊掉。測試圖 4 張讀對 2 張。</td>
    <td align="center"><img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/pixel-v07/grid-v07.png" alt="v0.7.0 讀對同一張圖：82 px、臉清楚" width="255" /><br />讀對：82 px（FFT 加梳子）。4 張全對。</td>
  </tr>
  <tr>
    <td><strong>待機</strong><br />護衛劍士，都是 3 倍</td>
    <td align="center"><img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/pixel-v07/idle-v06.gif" alt="v0.6.0 的護衛劍士待機：影片把他重畫，臉往上抬" width="261" /><br />影片把他重畫：44% 的格子跟原圖不一樣。</td>
    <td align="center"><img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/pixel-v07/idle-v07.gif" alt="v0.7.0 的護衛劍士待機：身體保持原圖的像素在呼吸" width="261" /><br />身體保持原圖的像素在呼吸：10%。</td>
  </tr>
  <tr>
    <td><strong>大小</strong><br />都是 3 倍，虛線是規劃的 80 px</td>
    <td align="center"><img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/pixel-v07/size-v06.png" alt="v0.6.0 的弓箭手：100 px，超過虛線" width="237" /><br />圖決定大小：這次 100 px，其中 13 列是複製的。</td>
    <td align="center"><img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/pixel-v07/size-v07.png" alt="v0.7.0 的弓箭手：80 px，剛好到虛線" width="237" /><br />規劃的 80 px。</td>
  </tr>
</table>

| v0.6.0 對 v0.7.0：同一張設計圖、同一個 AI，兩版各用自己的程式 | v0.6.0 | v0.7.0 |
|---|---:|---:|
| 弓箭手的高度 | AI 決定：這次 100 px（13 列是複製的） | 規劃的 80 px |
| 80 px 弓箭手的眼睛（同一把尺規、同樣的描述） | 沒有 | 一格白、兩格綠 |
| 自由畫的「像素圖」找對格子的 | 4 張中 2 張（一張讀成一半大小） | 4 張中 4 張 |
| 護衛劍士的待機：和原圖不一樣的格子 | 44% | 10% |

| 其他實測（2026-12-04、05） | 以前 | 現在 |
|---|---:|---:|
| 待機時身體在兩張之間變動的格子（盤著的龍） | 12.9% | 4.6% |
| 攻擊時頭上的空間（60x57 的 sprite） | 11 格：刀跑出畫面 | 37 格 |
| 挑到的攻擊格裡刀被切到的 | 6 張中 3 張 | 6 張中 0 張 |

**為什麼比較好：AI 畫不出真正的像素**。把 AI 的圖直接縮小，邊緣會糊、顏色上千種、小小的眼睛會不見；請 AI 直接畫「像素圖」，看起來像，放大後格子大小不一、一格裡混著好幾種顏色。v0.7 讓 AI 在**你的角色自己的像素格上**重畫一次（旁邊放一把用你的設計圖做的尺規），再一格一格讀回來：每一格只有一種顏色，臉和細節照你的設計圖留下來，大小就是你規劃的。

<table>
  <tr>
    <td align="center" width="33%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/pixel-v07/three-shrink.png" alt="弓箭手的設計圖直接縮成 80 px，頭部 12 倍加格線：顏色糊、沒有眼睛" width="260" />
      <br />
      <strong>直接縮小成 80 px</strong>
      <br />
      1,419 色，31% 的像素是半透明的邊，眼睛不見了。
    </td>
    <td align="center" width="33%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/pixel-v07/three-ai.png" alt="同一個 AI 直接畫的像素圖，頭部疊上它自己的格子：紅框的格子不只一種顏色" width="260" />
      <br />
      <strong>請 AI 直接畫像素圖</strong>
      <br />
      75,873 色；照它自己的格子看，38% 的格子不只一種顏色（紅框）。
    </td>
    <td align="center" width="33%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/pixel-v07/three-asf.png" alt="ASF v0.7 的弓箭手頭部 12 倍加格線：一格一種顏色，眼睛是一格白、兩格綠" width="260" />
      <br />
      <strong>ASF v0.7</strong>
      <br />
      48 色，每一格都只有一種顏色，眼睛是整格的像素。
    </td>
  </tr>
</table>

<p align="center"><em>同一個弓箭手、同一個 AI；頭部同樣比例放大，各自的格子疊在上面（2026-12-05）。</em></p>

做法分四步，以護衛劍士為例。之後的姿勢、側面和動作，都跟以前一樣從母圖做出來。

<table>
  <tr>
    <td align="center" width="25%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/pixel-v07/steps-design.png" alt="神社護衛劍士的設計圖：一張平滑的插畫" width="200" />
      <br />
      <strong>1. 你核准的設計圖</strong>
      <br />
      和其他角色一樣的 master still。
    </td>
    <td align="center" width="25%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/pixel-v07/steps-ruler.png" alt="同一張設計圖做成 66x80 的像素尺規，3 倍顯示：大小對，細節糊" width="198" />
      <br />
      <strong>2. 尺規</strong>
      <br />
      設計圖用 hibit 後製做成 80 px，3 倍顯示。不用生成。
    </td>
    <td align="center" width="25%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/pixel-v07/steps-redraw.png" alt="圖像模型在尺規旁邊畫的護衛劍士：清楚的像素畫，臉很清楚" width="196" />
      <br />
      <strong>3. 照格子重畫</strong>
      <br />
      圖像模型在尺規旁邊畫的圖，縮小成 3/8。
    </td>
    <td align="center" width="25%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/pixel-v07/steps-master.png" alt="從這張圖讀回的 1x 母圖，3 倍顯示：66x81，臉清楚，外框完整" width="198" />
      <br />
      <strong>4. 讀回：母圖</strong>
      <br />
      66x81、48 色，3 倍顯示。
    </td>
  </tr>
</table>

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/pixel-v07/motion.gif" alt="女劍士待機、走路、受傷；護衛劍士揮刀攻擊；Forge Bot 舉起槌子停在勝利姿勢" width="760" />
  <br />
  <em>動作也是真像素：圖生影片的每一格都讀回 sprite 自己的格子和調色盤。2 倍顯示：女劍士的待機、走路（張數和時間由她的腳步量出來）和受傷，護衛劍士的攻擊，Forge Bot 的勝利（停在勝利姿勢）。</em>
</p>

新的地方：

- **`pixel_look.py ask-redraw` 和 `redraw`**（generate2dsprite）：核准的設計圖做成規劃高度的尺規（`--ruler hibit|pixel`，`--line #rrggbb` 讓一整組角色同一個描邊色），再在旁邊重畫。7 px 的格子都放不下的寬角色會自動降低高度並說明。眼睛要求用整格的像素；格子最小時（比高還寬的角色）整張臉都是。
- **找格子更準。** 自由畫的圖（`master`，照參考圖）改用 FFT 加梳子找格子：大部分形狀兩格寬的圖，不會再被讀成一半大小。
- **`pixel_motion.py`**（video2dsprite）：動作自動留足空間（頭上留角色一半的高度、腳放低、工作範圍和畫面一樣寬）；挑格會避開被切到或糊掉的格，動作的結尾停在最接近架式的那張（勝利停在勝利姿勢）；待機至少循環 1 秒，請影片保持角色原樣（只讓角色本來就有的東西飄，不加任何東西），身體鎖回 sprite、用 sprite 自己的像素呼吸，末端照影片飄；每一格都量和 sprite 差多少，影片把待機畫走樣時會提醒；打包時如果唯一的「去背殘留」其實是角色自己的顏色，會記錄例外後照常打包。
- **也能照你規劃的大小。** 每個角色的高度用「畫面高度 × 角色佔畫面的比例」規劃，生成前先用 `lineup` 把尺規排在一起看。照大小做一個像素角色要兩張圖：設計圖和重畫。
- **Forge Bot 也重做了。** 吉祥物用新做法照大小重畫，再用新的預設做了待機、攻擊和勝利。
- 完整流程、每一步要確認什麼：[references/pixel-looks.md](../../skills/generate2dsprite/references/pixel-looks.md)。

## Pixel looks：照著一張參考圖做出 1x 像素小人（v0.6）

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/pixel-looks/battle.gif" alt="384x216 背景上的一場戰鬥：劍士走進場被骷髏騎士砍中、反擊，法師施法後騎士倒下，冰龍咆哮、撲咬，最後一擊後冰龍倒下，劍士舉劍" width="768" />
  <br />
  <em>這場戰鬥的角色和動作都是 pixel looks 的產出，以 1x 算圖、2 倍顯示：四個 1x 角色（母圖 33x55 到 87x86）、14 組動作共 168 張圖（從圖生影片讀回來）。後面的背景是一張生成的圖，縮成 384x216、40 色。白色的受擊閃光和骷髏騎士的淡出是 demo 加的，其他什麼都沒加。</em>
</p>

叫圖像模型畫「像素圖」，它畫出來的是一張「長得像像素」的圖：方塊大小不一（下面這張是 15 到 30 px）、一個小小的角色就有 88,410 種顏色、邊緣是糊的。直接縮小也沒用：照 sprite 的尺寸硬縮，還是有 1,033 種顏色。hibit 的做法是根本不叫模型畫像素；**pixel looks** 反過來，專門做「照著你喜歡的風格」的經典像素小人：風格從不用文字描述，由一張你喜歡的 sprite 當整組角色的參考，再把模型畫出來的圖讀回真正的格線上。`pixel_look.py master` 會找出圖裡自己的格線、每個方塊取一個平塗色、保留角色的比例、把顏色收斂成調色盤，並用規則把描邊封起來。結果數得出來：33x55 格、48 色、alpha 只有 0 或 255、一張 2.5 KB 的 PNG。

<table>
  <tr>
    <td align="center" width="40%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/pixel-looks/kael-picture.png" alt="圖像模型畫的銀髮劍士，深色大衣，平塗綠底：看起來像像素圖" width="340" />
      <br />
      <strong>圖像模型畫出來的圖</strong>
      <br />
      1254x1254 px。光是角色就有 88,410 種顏色，方塊是 15 到 30 px：沒有任何格線對得上。
    </td>
    <td align="center" width="30%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/pixel-looks/kael-plain-resize.png" alt="同一張圖直接縮成 33x55、7 倍顯示：眼睛糊成一團、邊緣不整齊、頭髮旁有綠色雜點" width="259" />
      <br />
      <strong>直接縮成 33x55</strong>
      <br />
      最近鄰取樣，7 倍顯示：1,033 種顏色，還有 3 格留著背景的綠。雙線性則是 1,275 種顏色、413 個半透明像素。
    </td>
    <td align="center" width="30%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/pixel-looks/kael-master.png" alt="同一張圖做出的 1x sprite、7 倍顯示：格子乾淨、描邊封閉、臉清楚" width="259" />
      <br />
      <strong><code>pixel_look.py master</code></strong>
      <br />
      同一張圖照它自己的格線讀出來，7 倍顯示：33x55、48 色、沒有半透明像素。
    </td>
  </tr>
</table>

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/pixel-looks/closeup.png" alt="臉上的同一塊畫兩次：模型畫的圖方塊大小不一、邊緣糊且沾色；sprite 每一格都是一個平塗色" width="742" />
  <br />
  <em>臉上的同一塊：左邊是模型畫的圖（2 倍），右邊是 sprite（40 倍）。</em>
</p>

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/pixel-looks/cast.gif" alt="劍士、法師、骷髏騎士和冰龍站在同一條地平線上，輪流待機並各做一個動作：揮劍、施法、揮砍、咆哮" width="808" />
  <br />
  <em><strong>整組角色都跟著第一張走。</strong>之後的每個角色都和第一張 sprite 畫在同一張圖裡（<code>ask-cast</code>、<code>cast</code>），像素大小和身高才會一致：法師、骷髏騎士、冰龍，各 48 色。</em>
</p>

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/pixel-looks/sets.gif" alt="劍士的待機、走路、攻擊、受擊、勝利，以及冰龍的咆哮、撲咬、倒下，各標出張數" width="812" />
  <br />
  <em><strong>姿勢、視角和動作都從母圖出發。</strong>姿勢是「母圖只改一處」（拿劍的姿勢：改了 217 格，母圖保留 91%），視角是和母圖畫在同一張圖裡。動作來自這張 sprite 的圖生影片：<code>pixel_motion.py</code> 把每一格讀回 sprite 自己的格線和調色盤（攻擊：從 145 格影片挑出 21 張）。數字是每組動作的張數。</em>
</p>

| 實機量測（2026-11-12） | |
|---|---:|
| 劍士的生成圖（角色本身） | 1254x1254、88,410 色、方塊 15-30 px |
| 同一張圖縮成 33x55：最近鄰 / 雙線性 | 1,033 色 / 1,275 色與 413 個半透明像素 |
| `pixel_look.py master` | 33x55、48 色、0 個半透明像素、2.5 KB |
| 其他角色：法師 / 骷髏騎士 / 冰龍 | 45x56 / 50x55 / 87x86，各 48 色 |
| 從母圖做拿劍姿勢 | 改 217 格，母圖保留 91% |
| 一段影片做出攻擊動作 | 從 145 格影片挑出 21 張 |
| 整場戰鬥 | 14 組動作、168 張圖；每張都只用自己那張 sprite 的顏色，沒有半透明像素 |

新增內容：

- **`pixel_look.py`**（generate2dsprite）：`ask-master` 與 `master` 把你喜歡的角色單獨、放大重畫一次，再讀成 1x 母圖；`ask-cast` 與 `cast` 讓之後的角色都站在母圖旁邊畫；`ask-pose`、`pose`、`ask-view`、`view` 從母圖做出姿勢與側面、背面；`lineup` 把所有圖排在同一條地平線上並回報身高。
- **`pixel_motion.py`**（video2dsprite）：`prepare`、`frames`、`finish`、`measure`、`breath`：把圖生影片的每一格讀回 sprite 的格線與調色盤，從中挑出循環或動作，輸出 nearest 取樣的 `animation.json` 3.0。
- **要你指定才會跑**。其他都不變：HD、像素、hibit 三種後製與它們的預設值完全沒動。
- 參考圖只決定風格（像素大小、上色方式、描邊）；角色要是你自己的。完整流程、你在哪幾步點頭、以及限制：[references/pixel-looks.md](../../skills/generate2dsprite/references/pixel-looks.md)。

## Hibit：把平塗 AI 圖變成真正的像素畫（v0.5）

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/hibit/hibit-gameplay.gif" alt="Pip's Star Grove：狐狸法師 Pip 對兩側爬來的岩漿史萊姆施放落星，金幣掉落" width="960" />
  <br />
  <em>Pip's Star Grove：完全用 hibit 產出做的單畫面小遊戲。自動駕駛實機遊玩，畫面直接取自遊戲 canvas（原生 480x270，此處 2 倍顯示）。特效：Patch 製作的 <a href="https://github.com/patch-gg/pixelfx">pixelfx</a>（MIT）。</em>
</p>

不要叫圖像模型畫「像素畫」：它只會畫出假的、大小不一的像素。**hibit** 風格請模型畫乾淨的平塗無線稿圖（每種材質最多 3 個色階、沒有外框線），像素在後製才產生：每個角色從原始像素學一套調色盤，8x8 多數決縮圖（每個像素都是在格子裡佔最多的調色盤顏色，絕不混色），用遲滯（hysteresis）壓閃爍，保留眼睛與高光，二值 alpha，再加一圈顏色取自角色本身的 1 px 描邊。

<table>
  <tr>
    <td align="center" width="58%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/hibit/hibit-master-to-pixels.png" alt="Pip 的平塗無線稿原畫、她 idle 的 80 px hibit 後製（4 倍顯示），以及含描邊色的 17 色調色盤" width="520" />
      <br />
      <strong>平塗圖進、像素畫出</strong>
      <br />
      核可的原畫（Codex）與 idle 的 80 px hibit 後製：從原圖學出 16 色，再加一個描邊色。<code>--outline auto</code> 從角色的主要色相取描邊色（#380500，取自橘色毛髮的深紅褐），不會固定用橘色。
    </td>
    <td align="center" width="42%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/hibit/hibit-cast.gif" alt="Pip 的 idle、walk、cast、hurt，以及岩漿史萊姆的 idle、爬行、attack，2 倍、實際時間" width="360" />
      <br />
      <strong>整套動作，一個角色一套調色盤</strong>
      <br />
      Pip（idle、walk、cast、hurt）與岩漿史萊姆（idle、爬行、attack）：Grok 圖生影片，經 <code>sprite_set.py --finish hibit</code>，12 fps。每個動作都沿用第一個動作的調色盤與描邊色。
    </td>
  </tr>
</table>

### 特效：pixelfx（推薦）或生圖路徑

hibit 特效我們推薦 Patch 製作的 **[pixelfx](https://github.com/patch-gg/pixelfx)**：一套用程式產生的像素特效庫（火焰、魔法、打擊、天氣、道具、UI），風格很搭，而且在你自己的電腦上免費 render。它是獨立的 MIT 專案，請自行 clone（`git clone https://github.com/patch-gg/pixelfx`，需要 Node 18+），skill 會自動找到它。`fx_pixelfx.py check` 決定走哪條路；你指定的路徑優先。

| | A：有裝 pixelfx（推薦） | B：生圖路徑（一定可用） |
|---|---|---|
| 每個特效的幀數 | 16-91 幀、30 fps | 4 幀（一張 2x2 sheet） |
| 成本 | 免費（本機 Node） | 每個特效一張生成圖 |
| 風格 | pixelfx 自己的風格，可用 `--ramp`、`--snap` 換成遊戲配色 | 你遊戲本身的平塗風格與調色盤 |
| 標示出處 | 每次 render 都附 `CREDITS.txt`（pixelfx 的 MIT 授權與聲明） | 與其他 sprite 一樣是生圖路徑 |

<table>
  <tr>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/hibit/hibit-fx-pixelfx.gif" alt="A 路徑：pixelfx 的落星（換成 Pip 的調色盤）打中史萊姆，接著受擊火花、煙霧 poof 與散落的金幣" width="420" />
      <br />
      <strong>A：pixelfx</strong>
      <br />
      <code>arcane/star-fall</code>（換成 Pip 的調色盤）、<code>impacts/hit-spark</code>、<code>spawn/poof</code>、<code>spawn/coin-drop</code>。
    </td>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/hibit/hibit-fx-imagegen.gif" alt="B 路徑：生圖做的落星打中史萊姆，地面爆發，接著白色煙團與彈跳金幣" width="420" />
      <br />
      <strong>B：生圖路徑</strong>
      <br />
      Codex 生成 2x2 特效 sheet，經 <code>process</code> 去背對位，再由 <code>hibit_fx.py</code> 這一步轉成像素（星星與金幣用 Pip 的調色盤，火花與煙團各學 6 色）。
    </td>
  </tr>
</table>

自動駕駛完整遊玩 50 秒，同一個 seed：[pixelfx 特效版（MP4）](https://github.com/0x0funky/agent-sprite-forge/blob/media/src/hibit/pip-star-grove-pixelfx.mp4) · [生圖特效版（MP4）](https://github.com/0x0funky/agent-sprite-forge/blob/media/src/hibit/pip-star-grove-imagegen.mp4)。

| 實測（2026-11-06） | |
|---|---:|
| Pip：調色盤（從原始像素學出） | 16 + 描邊 |
| 遲滯消除的雜訊閃爍（對比沒有遲滯的同一套多數決）：Pip 的 4 支 / 史萊姆的 3 支 | 32-40% / 10-24% |
| 自動描邊色：Pip / 岩漿史萊姆 / Forge Bot | #380500 / #380500 / #002131 |
| 整個遊戲畫面的顏色數：B 路徑 / A 路徑（pixelfx 的光線混色；只有落星做了 snap） | 65 / 約 6,700 |
| 每個特效的幀數：B 路徑 / A 路徑 | 4 / 16-91 |

新增內容：

- **`master_still.py --finish hibit`**：原畫改畫成平塗無線稿的 cel-shading，這正是 hibit 後製要的輸入。
- **`finish_frames.py hibit`** 與 **`sprite_set.py plan --finish hibit`**：調色盤、8x8 多數決縮圖、遲滯、孤立像素清理與描邊（`auto`、`#RRGGBB`、`selective`、`dark` 或 `none`）；主角 80 px、12 fps，引擎匯出用 nearest 取樣。
- **`hibit_plate.py`**（generate2dmap）：480x270 背景（4 倍即 1080p），14 色調色盤、一次紙雕平滑，並附 shade map，不加新顏色也能打光與受擊閃光。
- **`fx_pixelfx.py`**（`check`、`list`、`render`）負責 A 路徑，**`hibit_fx.py pixelize`** 負責 B 路徑。

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/hibit/hibit-outline-auto.png" alt="Forge Bot idle：先前的粗線像素後製，旁邊是 hibit 的 auto、selective 與固定橘色描邊" width="760" />
  <br />
  <em>Forge Bot：先前的粗線像素後製，接著是 hibit 的描邊取自圖片（auto）、取自調色盤暗色（selective），以及固定的工作室橘色。</em>
</p>

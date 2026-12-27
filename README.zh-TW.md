# Agent Sprite Forge

語言：[English](./README.md) | [繁體中文](./README.zh-TW.md) | [简体中文](./README.zh-CN.md) | [日本語](./README.ja.md) | [한국어](./README.ko.md)

<p align="center">
  <img src="./src/banner.png" alt="Agent Sprite Forge banner" width="900" />
</p>

<p align="center">
  <a href="https://trendshift.io/repositories/42911?utm_source=repository-badge&amp;utm_medium=badge&amp;utm_campaign=badge-repository-42911" target="_blank" rel="noopener noreferrer"><img src="https://trendshift.io/api/badge/repositories/42911" alt="0x0funky%2Fagent-sprite-forge | Trendshift" width="250" height="55"/></a>
</p>

<p align="center">
  <strong>讓 AI agent 做 2D 遊戲美術的 skills：角色、動作、地圖，現在連可以玩的遊戲也做得出來。</strong>
  <br />
  Claude Code、Codex、Grok 和 Antigravity 都能用。
</p>

<p align="center">
  <strong>不想裝東西？</strong>我們在考慮做網頁版：打一句話，拿到一個動作齊全的角色。<a href="https://asf.suixu.ai/?lang=zh&amp;from=readme-zh-tw"><strong>你會用嗎？3 個問題 →</strong></a>
  <br />
  <strong>想把 ASF 放進你的產品？</strong>我們可以幫你調整和維護。<a href="https://x.com/0x0funky"><strong>在 X 上找我們聊 →</strong></a>
</p>

<p align="center">
  <img src="./src/playable/giant.webp" alt="狐狸女劍士對石燈籠巨人射出三發狐火；巨人的手臂連同手上的柱子一起斷掉，於是改吐藍色火焰，她跳過火焰反擊" width="410" />
  <img src="./src/playable/street.webp" alt="穿黃色雨衣的少年信差在雨夜的港口街上奔跑，用雨傘對付青蛙和燈籠鬼，經過茶館和有條紋遮陽棚的商店" width="410" />
  <br />
  <img src="./src/playable/painter-day.webp" alt="戴草帽、揹大畫筆的小畫師走過瀑布下的木橋，在草原小路上邊走邊畫，再鑽進會往兩旁讓開的長草" width="410" />
  <img src="./src/playable/painter-night.webp" alt="黑暗的森林裡，小畫師在燈籠花腳邊畫上光；花一朵朵打開發亮，周圍的顏色也回來了" width="410" />
  <br />
  <em><strong>v1.1 新功能：用說的做動作、會轉的東西、八個方向。</strong>說出會發生什麼事，生圖模型就把動作設計出來，不用影片。<a href="#v11-新功能用說的做動作會轉的東西八個方向">看怎麼做的</a></em>
  <br />
  <em><strong>v1.0 新功能：從一個角色，到能玩的遊戲。</strong>三種遊戲都從畫做出來，用瀏覽器就能玩：HD-2D Boss 戰、有真深度的橫向捲軸、可以走進去的俯視地圖。<a href="#v10-新功能從一個角色到能玩的遊戲">看怎麼做的</a> · <a href="https://github.com/0x0funky/agent-sprite-forge/releases/tag/v1.0.0">▶ 看影片</a></em>
</p>

<p align="center">
  <a href="#快速開始">快速開始</a> ·
  <a href="#v11-新功能用說的做動作會轉的東西八個方向">畫出來的動作</a> ·
  <a href="#v10-新功能從一個角色到能玩的遊戲">可以玩的遊戲</a> ·
  <a href="#v07-新功能ai-圖轉真像素比-v06-更好">真像素</a> ·
  <a href="#v06-新功能pixel-looks照著一張參考圖做出-1x-像素小人">Pixel looks</a> ·
  <a href="#v05-新功能hibit把平塗-ai-圖變成真正的像素畫">Hibit 風格</a> ·
  <a href="#建議-prompt">建議 prompt</a> ·
  <a href="#生成路徑與供應商">生成路徑與供應商</a> ·
  <a href="#流程原畫--整套動作--後製--匯出">流程</a> ·
  <a href="#地圖">地圖</a> ·
  <a href="#showcase用-agent-sprite-forge-做的遊戲">Showcase</a> ·
  <a href="#工具">工具</a> ·
  <a href="./CHANGELOG.md">更新紀錄</a>
</p>

## 一張原畫 → 整套可進遊戲的 sprite

<p align="center">
  <strong>核准一張生成的原畫，就拿到角色的每一個動作：去背、循環、計時都做好，直接匯出給你的引擎。</strong>
</p>

<p align="center">
  給 <strong>Claude Code</strong>（plugin）、<strong>Codex</strong>、<strong>Grok</strong> 與 <strong>Antigravity</strong> 用的 agent skills。Agent 用你手上最好的生圖路徑做出一張原畫（master still），再從這張原畫為每個動作各生成一支圖生影片（image-to-video），接著由 deterministic Python 工具逐一把關、去背、對位、挑循環、重新計時、後製（finish）並打包，交給 Godot、Aseprite 或網頁遊戲。
</p>

<table>
  <tr>
    <td align="center" width="30%">
      <img src="./src/v040/aria-master.png" alt="Aria 的核准原畫：短黑髮、青綠斗篷、紅色長圍巾的年輕女劍士，側面朝右" width="250" />
      <br />
      <strong>1. 一張核准的原畫</strong>
      <br />
      <sub>由本機 Codex CLI（<code>image_gen</code>）生成，三張候選中的第 1 張。</sub>
    </td>
    <td align="center" width="70%">
      <img src="./src/v040/aria-set.gif" alt="Aria 的六個動作以真實時間播放：idle、走路、跑步循環，攻擊、跳躍、受擊單次動作" width="600" />
      <br />
      <strong>2. 六個動作，每個動作一支圖生影片</strong>
      <br />
      <sub>Grok 圖生影片（本機 CLI）→ soft matte 去背 → 對位 → 用量測挑循環 → 單次動作重新計時到遊戲速度 → HD 後製加顏色鎖定。真實時間播放。</sub>
    </td>
  </tr>
</table>

<p align="center">
  <img src="./src/v040/aria-in-scene.gif" alt="Aria 跑過生成的草原背景，停下來刺出一劍，再繼續往前跑" width="860" />
  <br />
  <em>3. 放進場景：打包好的跑步、攻擊與 idle，疊在生成的背景上。跑速是從著地腳量出來的，所以腳不會滑。每一幀都來自 2026-10-06 的實機執行，沒有任何示意圖。</em>
</p>

## v1.1 新功能：用說的做動作、會轉的東西、八個方向

以前角色的每個動作都從一支影片開始。現在可以讓**生圖模型自己設計動作**：你說會發生什麼事，它先畫幾個關鍵姿勢，再補上中間的畫，工具把這些全部變成你的 sprite 自己的大小、顏色和像素。不用影片，也不用骨架。另外有兩種東西光靠畫做不好，現在各有自己的工具：**會轉、會受光、會散架的推車、水井或寶箱**，以及**能走八個方向的小角色**。

<table>
  <tr>
    <td align="center" width="50%">
      <img src="./src/motion/lion.webp" alt="一隻長了青苔、戴紅項圈和金鈴鐺的石獅，黃昏時走進神社的院子，抬起前腳用力踏下，揚起塵土" width="410" />
      <br />
      <strong>四條腿，永遠是那四條</strong>
      <br />
      <sub>畫走路的時候，每條腿各塗一種記號色，畫完再換回原本的顏色，所以近的腿和遠的腿不會換來換去。</sub>
    </td>
    <td align="center" width="50%">
      <img src="./src/motion/fox.webp" alt="白髮狐耳的女劍士在滿月下的竹林棧道上蹲低、躍起、揮刀劈下；接著同一個跳劈再慢慢放一次" width="410" />
      <br />
      <strong>13 張畫的跳劈</strong>
      <br />
      <sub>先看遊戲裡的速度，再看慢四倍的。畫的時候手先戴上彩色手套，之後每隻手再放大重畫一次。</sub>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="./src/motion/things.webp" alt="條紋棚子的小吃推車和紅屋頂的水井在石板廣場上旋轉，一盞燈繞著它們走；兩樣東西都散成碎片，又合起來" width="410" />
      <br />
      <strong>會轉、會受光、會散架</strong>
      <br />
      <sub>兩樣東西只用了一張圖。每一個角度、光影和碎片都從形狀算出來。</sub>
    </td>
    <td align="center" width="50%">
      <img src="./src/motion/ways.webp" alt="同一個戴紅頭巾的小鐵匠圍成一圈，同時往八個方向走，一盞燈在中間繞" width="410" />
      <br />
      <strong>一個角色，八個方向</strong>
      <br />
      <sub>畫五面，另外三面左右翻轉。每一步的頭和臉都是同一個。</sub>
    </td>
  </tr>
</table>

<sub>後面的場景各是一張圖；塵土、燈和影子是為了這幾張展示圖用腳本加上去的。</sub>

▶ [看 v1.1 影片](https://github.com/0x0funky/agent-sprite-forge/releases/tag/v1.1.0)（75 秒，有聲音）

| 你想要 | 以前 | 現在 |
|---|---|---|
| 一個攻擊或跳躍 | 一支影片，破掉的幾張再重畫 | 你用文字說，先畫六個關鍵姿勢，再補中間的；不用影片 |
| 四隻腳的怪物 | 影片把腿畫成怎樣就是怎樣 | 畫的時候每條腿有自己的顏色，近的那條從頭到尾都是近的 |
| 推車、水井、寶箱 | 從一個角度看的一張圖 | 一張圖變成 32 個角度，遊戲裡的燈照得到，還會碎成一塊塊 |
| 地圖上的人 | 正面、背面和側面 | 八個方向，v1.0 會動的俯視地圖也能用 |

<p align="center">
  <img src="./src/motion/map.webp" alt="小鐵匠在海底小鎮裡上下左右斜著走，旁邊是刷了石灰的房子和裝著發光海水的燈" width="640" />
  <br />
  <em>把小鐵匠放進 v1.0 時另一個 agent 做的海底小鎮，地圖檔只要改一行。</em>
</p>

### 一個動作是怎麼畫出來的

<table>
  <tr>
    <td align="center" width="33%">
      <img src="./src/motion/move-1.webp" alt="綠底上的一張圖：狐狸女劍士從蹲低到落地的六個姿勢，袖子一藍一黃，手套一紫一青" width="270" />
      <br />
      <strong>1. 照文字畫出六個關鍵姿勢</strong>
      <br />
      <sub>生圖模型看著做好的 sprite，讀你寫的動作。手套和袖子塗上記號色，兩隻手就不會搞混。</sub>
    </td>
    <td align="center" width="33%">
      <img src="./src/motion/move-2.webp" alt="同樣六個姿勢再畫一次，比較大，像素方正乾淨" width="270" />
      <br />
      <strong>2. 同樣六張，畫在 sprite 自己的格子上</strong>
      <br />
      <sub>工具先調到正確的大小，生圖模型再畫乾淨。</sub>
    </td>
    <td align="center" width="33%">
      <img src="./src/motion/move-3.webp" alt="二十四個小窗格，每格一隻手，大多握著刀柄" width="270" />
      <br />
      <strong>3. 每隻手放大，再畫一次</strong>
      <br />
      <sub>手套變成真的握住東西的手。</sub>
    </td>
  </tr>
</table>

<p align="center">
  <img src="./src/motion/move-4.webp" alt="完成的跳劈共十三張：站著、蹲低、起跳、在半空把刀舉過頭、劈下、低身落地、再站起來；衣服也變回紅色" width="820" />
  <br />
  <em><strong>4. 完成：13 張畫。</strong> 工具把記號色換回原本的顏色、讓腳踩在地上，也排好每張停多久。</em>
</p>

agent 會把每張畫放大來看，有問題的只重畫那一張。工具負責量眼睛容易漏掉的：腳有沒有滑、角色是不是大了 15%、是不是多出一隻手。

### 一個東西是怎麼做出來的

<table>
  <tr>
    <td align="center" width="33%">
      <img src="./src/motion/thing-1.webp" alt="推車和水井的素面形狀：正面、側面和上面" width="270" />
      <br />
      <strong>1. 形狀由 agent 搭出來</strong>
      <br />
      <sub>都是簡單的立體：推車 22 個，水井 8 個。</sub>
    </td>
    <td align="center" width="33%">
      <img src="./src/motion/thing-2.webp" alt="同樣幾個角度畫好的樣子：木板、鐵釘、條紋棚子、屋瓦、長青苔的石頭、銅壺" width="270" />
      <br />
      <strong>2. 生圖模型畫上一張</strong>
      <br />
      <sub>木板、條紋和青苔都是它畫的。</sub>
    </td>
    <td align="center" width="33%">
      <img src="./src/motion/thing-3.webp" alt="完成的推車和水井，各從四個方向看" width="270" />
      <br />
      <strong>3. 想看哪一面都行</strong>
      <br />
      <sub>每一格都知道自己朝哪個方向，所以一盞燈就照得到全部。</sub>
    </td>
  </tr>
</table>

八個方向的角色也是同樣的做法：先搭一個有關節的簡單身體，請生圖模型畫站著和走路的樣子，再照身體的部位一格一格讀回來。

### 同一台機器人，三種組合

同一張 sprite、同一個需求（雙手舉起鐵鎚，一鎚砸下），交給三個只拿到說明書的 agent，各做一次。只是讓你看看差別，不是排名。

<table>
  <tr>
    <td align="center" width="33%">
      <img src="./src/motion/robot-1.webp" alt="生鏽的機器人雙手舉起大鐵鎚，砸在地上" width="270" />
      <br />
      <strong>Claude Opus 5.6 指揮，Codex 畫</strong>
      <br />
      <sub>17 格，10 張圖，64 分鐘。動作最大，時間大多花在修圖。</sub>
    </td>
    <td align="center" width="33%">
      <img src="./src/motion/robot-2.webp" alt="生鏽的機器人雙手舉起大鐵鎚，砸在地上" width="270" />
      <br />
      <strong>只用 Codex</strong>
      <br />
      <sub>10 格，4 張圖，8 分鐘。畫面乾淨，兩腳一直踩在地上。</sub>
    </td>
    <td align="center" width="33%">
      <img src="./src/motion/robot-3.webp" alt="生鏽的機器人雙手舉起大鐵鎚，砸在地上" width="270" />
      <br />
      <strong>只用 Antigravity</strong>
      <br />
      <sub>8 格，2 張圖，23 分鐘。之後它的生圖額度用完，關鍵姿勢之間沒有補畫。</sub>
    </td>
  </tr>
</table>

### 只用 Codex，三種新做法都做得出來

再找三個新的 agent，都是 Codex（GPT-6.3 Astra），只給說明書和一個需求，各做一次。指揮和畫圖都是 Codex，所以只有這一個訂閱，三種都做得到。

<table>
  <tr>
    <td align="center" width="33%">
      <img src="./src/motion/codex-1.webp" alt="女巫把掃把往後舉過帽子，跨步向右用力揮出去" width="270" />
      <br />
      <strong>女巫的掃把</strong>
      <br />
      <sub>13 格，5 張圖，11 分鐘。收招時掃把會短一點。</sub>
    </td>
    <td align="center" width="33%">
      <img src="./src/motion/codex-2.webp" alt="有黃銅箍的船用大砲轉了一圈，碎成一塊塊，又合起來" width="270" />
      <br />
      <strong>船上的大砲</strong>
      <br />
      <sub>一張圖變成 32 個角度和 16 塊碎片，6 分鐘。砲管上留了幾個小黑點。</sub>
    </td>
    <td align="center" width="33%">
      <img src="./src/motion/codex-3.webp" alt="橘色面罩的太空人排成兩排共八個，同時往八個方向走" width="270" />
      <br />
      <strong>太空人</strong>
      <br />
      <sub>八個方向，站著和走路，6 張圖，8 分鐘。頭盔的反光左右會換邊。</sub>
    </td>
  </tr>
</table>

### 新做法需要什麼

- **你需要**：一條生圖路徑，我們用的是 Codex CLI（訂閱）。不用影片路徑，也不用 Blender。
- **圖和時間**：石獅，走路加踏地：17 張。跳劈：13 張，成品用了其中 7 張。推車加水井：3 張。小鐵匠：7 張。丟掉的和試畫的都算進去了。每張大約畫一分鐘。
- **你會拿到**：一張張的畫，時間和事件寫在跟影片做法一樣的 `clips.json`，所以後面全部照舊：檢查頁、Aseprite、Godot（這樣做出來的五組實際在 Godot 4.5.1 讀進去過）、網頁遊戲、v1.0 的可玩頁面。會轉的東西和八方向角色還附法線貼圖。
- **沒有變的**：要一整套動作，預設還是一個動作一支影片；只有 Grok 的人也請用影片：我們試過，它不會照著形狀圖畫。Pixel looks、hibit 和 HD 都照舊。
- **會出什麼錯**：生圖模型會走樣：第一版關鍵姿勢的腿比 sprite 長，有一張多了一隻手，有一排整個畫小了。大小、格線和滑步，工具會講；手和臉要自己看。[所有數字](./docs/validation-2026-12-27.md)、[限制](./docs/known-limitations.md)（英文）。
- **不是我們發明的**：先畫關鍵姿勢再補中間，跟動畫一樣老；把東西切成一片片疊起來是老技巧；拿擺好姿勢的人偶給生圖模型照著畫也是常見做法（[說明](./THIRD_PARTY_NOTICES.md)）。這裡的程式、文字和角色都是我們自己做的。
- **在哪裡試過**：一台 Windows 電腦，agent 是 Claude Opus 5.6。之後找了九個新的 agent，只給說明書：三個 Claude Sonnet 5.6 做出廚師、養蜂人、小船加信箱，另外六個做的就是上面的機器人、女巫、大砲和太空人。他們卡住的地方都改過了。

可以直接拿來用的 prompt 在[畫出來的動作、會轉的東西、八個方向](#畫出來的動作會轉的東西八個方向)。指南（英文）：[畫出來的動作](./skills/generate2dsprite/references/painted-motion.md)、[會轉的東西](./skills/generate2dsprite/references/turning-things.md)、[八個方向](./skills/generate2dsprite/references/eight-directions.md)。順手修好的小毛病寫在[更新紀錄](./CHANGELOG.md)。

## v1.0 新功能：從一個角色，到能玩的遊戲

ASF 以前給你的是零件：sprite、地圖、循環動畫。現在你的 agent 還會做三種完整的東西：**HD-2D Boss 戰**、**有真深度的橫向捲軸關卡**，以及**會動的俯視地圖**。成品是一個 HTML 檔，用瀏覽器打開就能玩；要 PO 的影片也從同一頁直接錄下來。下面三個遊戲是我們自己做的，讓你看看這條路能走到哪裡；工具就是從它們整理出來的。

<p align="center">
  <a href="https://github.com/0x0funky/agent-sprite-forge/releases/tag/v1.0.0"><img src="./src/playable/film-poster-zh.webp" alt="影片的最後一張：夜晚神社前金色的 1.0，兩旁是石燈籠巨人、長著樹的熊、三個遊戲的主角和機器人鐵匠" width="820" /></a>
  <br />
  <em>▶ <a href="https://github.com/0x0funky/agent-sprite-forge/releases/tag/v1.0.0">看 v1.0 影片</a>（1 分 43 秒）。裡面的遊戲畫面都是實機錄的。</em>
</p>

| 你想要 | 以前 | 現在 |
|---|---|---|
| 一場戰鬥 | sprite 站在一張平的背景圖前面 | 用畫搭起來的 3D 舞台，打上真的燈光；Boss 的手或腳會被打斷，之後的打法也跟著變 |
| 橫向捲軸 | 幾層平面的背景互相滑動 | 房子有真的深度：陽台、屋簷、燈籠會凸出來、投下影子，光也會照在走過的人身上 |
| 一張俯視地圖 | 一格格的圖塊，或一張什麼都不會動的畫 | 草、樹、布和水在同一陣風裡動，有人走過草會讓開；夜裡由燈照亮；人可以走到東西後面和樹下 |
| 一個攻擊動作 | 影片給什麼就用什麼：實測 12 張裡有 4 張破掉 | 自動找出破掉的那幾張，只重畫它們：12 張全部完整 |

<table>
  <tr>
    <td align="center" width="50%">
      <img src="./src/playable/nine-tails.webp" alt="狐狸女劍士召喚出全身是火的巨大九尾狐，衝過石頭巨人，把它擊倒" width="410" />
      <br />
      <strong>大招收尾</strong>
      <br />
      <sub>大動作的每個姿勢都單獨畫一張，依據是影片裡真正撐起動作的那幾格。</sub>
    </td>
    <td align="center" width="50%">
      <img src="./src/playable/library.webp" alt="夕陽下的沙漠圖書館廢墟裡，狐火炸開巨大甲蟲背上的書櫃門" width="410" />
      <br />
      <strong>第二場戰鬥：沙漠裡的圖書館</strong>
      <br />
      <sub>用同一套工具做的，不到三小時。火把甲蟲背上的書櫃炸開，露出牠的心臟。</sub>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="./src/playable/rooftops.webp" alt="信差撐開雨傘，在滿月前滑翔過漆黑的水面，落在屋頂上，砍向燈籠鬼" width="410" />
      <br />
      <strong>越過水面</strong>
      <br />
      <sub>跑、跳、撐傘滑翔。城鎮、山丘、月亮和雲各有自己的遠近。</sub>
    </td>
    <td align="center" width="50%">
      <img src="./src/playable/boss.webp" alt="信差在老城門前的碼頭上對戰巨大的鮟鱇魚；魚咬上雨傘時迸出一陣光" width="410" />
      <br />
      <strong>街道盡頭的 Boss</strong>
      <br />
      <sub>牠的釣燈照亮碼頭；每次咬下來之前都有夠長的預備動作，看得出來、來得及躲。</sub>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="./src/playable/painter-grass.webp" alt="小畫師在長草裡追水獺，草往兩旁讓開；旁邊有乾草捲、羽扇豆，還有一棵卡著風箏的樹" width="410" />
      <br />
      <strong>鑽進長草</strong>
      <br />
      <sub>每一叢草都從自己的根彎，跟著風，也讓開走過的人。</sub>
    </td>
    <td align="center" width="50%">
      <img src="./src/playable/painter-home.webp" alt="夜裡的村子：窗戶和路燈亮著，大家圍在井邊，瀑布在黑暗裡落下" width="410" />
      <br />
      <strong>同一個村子的夜晚</strong>
      <br />
      <sub>同一張地圖換一種光：太陽變成微弱的藍色天光，其他交給燈。</sub>
    </td>
  </tr>
</table>

### 做出來的是你的世界，不是我們的

上面的遊戲不是範本。ASF 沒有自己的畫風：指南裡沒有可以照抄的顏色和句子，只有要由你回答的問題；工具的起點是普通的白天、白光。所以 agent 做的第一件事，是把你遊戲裡的一個小地方，用三、四種差很遠的畫法各畫一張。你挑一種，之後每一張圖都跟著它走。

<table>
  <tr>
    <td align="center" width="50%">
      <img src="./src/playable/yours-manner-poster.webp" alt="船屋和吊臂用柔和的灰調畫成，沒有描邊，奔跑的人穿番紅花色外套" width="410" />
      <br />
      <strong>廣告顏料</strong>
    </td>
    <td align="center" width="50%">
      <img src="./src/playable/yours-manner-linocut.webp" alt="同一個地方變成版畫：黑色的接縫、刻痕、留白當雪，只有一件橘色外套" width="410" />
      <br />
      <strong>三色木刻版畫</strong>
      <br />
      <sub>最後選的是這個</sub>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="./src/playable/yours-manner-toy.webp" alt="同一個地方變成鈷藍底上的胖胖木頭玩具" width="410" />
      <br />
      <strong>上色的木頭玩具</strong>
    </td>
    <td align="center" width="50%">
      <img src="./src/playable/yours-manner-wool.webp" alt="同一個地方用一排排毛線繡成" width="410" />
      <br />
      <strong>毛線刺繡</strong>
    </td>
  </tr>
</table>

真的不會都一樣嗎？我們找了三個全新的 agent，每個只給一個簡短的要求和這些指南，過程沒有人幫忙：

<table>
  <tr>
    <td align="center" width="33%">
      <img src="./src/playable/yours-desert.webp" alt="曬到發白的正午沙漠市集：穿石榴紅長袍、頭上停著白鴿的女孩，走過漂著西瓜的水渠、駱駝和西瓜攤" width="270" />
      <br />
      <strong>「正午的沙漠市集」</strong>
      <br />
      <sub>22 張圖，36 分鐘</sub>
    </td>
    <td align="center" width="33%">
      <img src="./src/playable/yours-snow.webp" alt="像木刻版畫的雪中港口：穿橘色外套的女孩跑過翻過來當房子的舊船、凍在冰塊裡的燈和吊臂" width="270" />
      <br />
      <strong>「雪中的港口」</strong>
      <br />
      <sub>26 張圖，35 分鐘</sub>
    </td>
    <td align="center" width="33%">
      <img src="./src/playable/yours-sea.webp" alt="深藍綠色的海底城市：背著朱紅浮球的小潛水員，走在白灰房子、被海流推動的風車和沙地的水光之間" width="270" />
      <br />
      <strong>「海底的城市」</strong>
      <br />
      <sub>22 張圖，37 分鐘</sub>
    </td>
  </tr>
</table>

那同一句話給三次呢？第一輪，三個村子裡有兩個像同一款遊戲。現在你沒說的部分改用抽籤決定，再做三次，三個完全不像。

再換一句話：「做一座可以在瀏覽器裡走的小島」，一樣給三個全新的 agent，一列是一個 agent。真正動手做之前，你就是從這樣的四張圖裡挑一張：

<p align="center">
  <img src="./src/playable/yours-islands.webp" alt="十二張小圖排成三列。第一列：海鳥的島，木板小屋上蓋著厚厚的乾海草；第二列：整座用屋瓦蓋的島，有一座沒蓋完的橋；第三列：用拆船鐵板蓋的墓園島。同一列的四張是同一個地方的四種畫法" width="820" />
</p>

還是有一樣的地方：風、水和燈在每個專案裡都是同一套程式，畫也來自同一個生圖模型。每個 agent 收到什麼要求、做了什麼、挑出工具哪些毛病（都已修好），記在[這裡](./docs/worlds-2026-12-24.md)。

### 從一張平面圖，到可以走進去的地圖

<table>
  <tr>
    <td align="center" width="50%">
      <img src="./src/playable/map-plan.png" alt="用五種純色畫的地圖：小路、廣場、崖壁、菜圃，小溪是純藍色" width="410" />
      <br />
      <strong>1. 平面圖，由 agent 畫</strong>
    </td>
    <td align="center" width="50%">
      <img src="./src/playable/map-ground.webp" alt="同一張地圖畫成地面：草地、泥土路、石板廣場、崖壁，小溪還是藍色" width="410" />
      <br />
      <strong>2. 照著它畫出地面</strong>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="./src/playable/map-things.webp" alt="洋紅色底上的十八樣小東西：木桶、木箱、籃子、花盆、蜂箱、鳥屋、稻草人" width="410" />
      <br />
      <strong>3. 站在上面的東西，一樣一樣畫</strong>
    </td>
    <td align="center" width="50%">
      <img src="./src/playable/map-in-the-game.webp" alt="遊戲畫面：小畫師走過木橋，橋下的水在流，陽光穿過樹落在小路上" width="410" />
      <br />
      <strong>4. 在遊戲裡</strong>
    </td>
  </tr>
</table>

平面圖不花錢，所以 agent 會先改到路線對了才開始畫。接著生圖模型一塊一塊畫出地面，站著的、長著的東西都單獨畫。`top_down.py` 把它們全部讀成真正的像素格，組成地圖，指出哪些地方走不到，再做成網頁；這條路不需要 Blender。同一張地圖也能匯出成 Tiled、Godot、LDtk 用的資料，只是那邊沒有風和光。

### 一張畫，變出真的深度

<table>
  <tr>
    <td align="center" width="50%">
      <img src="./src/playable/front-painting.png" alt="燈籠店的正面，光線均勻，畫在洋紅色底上" width="410" />
      <br />
      <strong>1. 房子的正面，用均勻的光線畫</strong>
    </td>
    <td align="center" width="50%">
      <img src="./src/playable/front-depth.png" alt="同一間店的灰階圖：燈籠和屋簷邊緣接近白色，後面的房間接近黑色" width="410" />
      <br />
      <strong>2. 它的深度：越亮越靠近你</strong>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="./src/playable/front-light.png" alt="同一張圖，全黑，只留下窗格和燈籠" width="410" />
      <br />
      <strong>3. 只留下會發光的地方</strong>
    </td>
    <td align="center" width="50%">
      <img src="./src/playable/front-in-the-game.webp" alt="遊戲裡夜晚的燈籠店：燈籠在昏暗的店面前發光，照在濕木板上，下著雨，前面擺著木箱和一缸雨傘" width="410" />
      <br />
      <strong>4. 在遊戲裡</strong>
    </td>
  </tr>
</table>

三張都由同一個生圖模型畫，而且完全對得上，所以不用手動建模。`side_view.py` 照這些深度把畫切成真正的像素格，Blender 把整條街的光算一次，遊玩時網頁只要把結果組起來（在我們的電腦上，1920x1080 每張 1.0 到 1.4 毫秒）。HD-2D 舞台的牆也是用同樣的方法得到深度。

### 攻擊動作不再破圖

<p align="center">
  <img src="./src/playable/strike-torn.png" alt="雨傘攻擊的四格，上下兩排。上排臉糊掉、大衣爛成一塊塊褐色、多出白色弧線；下排是同樣的四個瞬間，完整乾淨" width="820" />
  <br />
  <em>同一個攻擊的四格。上排是影片模型給的：臉糊掉、包包融掉、多出沒人要的白色弧線。下排是同樣的瞬間，重畫之後讀回 sprite 自己的像素格。</em>
</p>

<p align="center">
  <img src="./src/playable/strike.webp" alt="整個攻擊左右對照：左邊只用影片，右邊修好了" width="640" />
  <br />
  <em>整個攻擊，半速播放：左邊只用影片，右邊修好了。另外八格就是影片原本的。</em>
</p>

`pixel_motion.py` 會自己標出破掉的格子，並寫好要交給生圖模型的指示；這個攻擊用了四張圖。現在這是一般像素角色的預設做法。目前只在攻擊動作上試過，走路和待機還沒有。

### 需要什麼

| | |
|---|---|
| 你需要 | 一條生圖路徑、一條做動作用的影片路徑、Chrome 或 Edge；戰鬥和橫向捲軸另外需要 [Blender](https://www.blender.org/download/) 4.2 以上（免費）。沒有 Blender，這兩種就跟以前一樣用平的背景圖或平的分層；俯視地圖不需要它 |
| 你會拿到 | 一個 14 到 21 MB 的 HTML 檔，加上一支影片。它是網頁，不是 Godot 或 Unity 專案：圖可以搬過去，俯視地圖能以資料搬過去，光影和風還不行 |
| 時間 | 港口街景加 Boss，從第一個點子到影片：約 2 小時、136 張圖、19 支影片。圖書館那場：不到 3 小時。小畫師，四張地圖加上四分半鐘的故事：4 小時 20 分、112 張圖、15 支影片。另一個全新的 agent 只看指南：第三條街（秋天的山村，沒有 Boss），29 分鐘、12 張圖 |
| 花費 | 沒有 API 費用，用的是我們自己的 Codex 和 Grok 訂閱 |
| 誰做了什麼 | Claude Opus 5.6：設計、舞台、光影、遊戲和音效。Codex CLI 背後的生圖模型：所有的畫。Grok：動作所依據的影片。GPT-6.3 Astra：三個遊戲的配樂和小畫師的音效，ASF 本身不做這些 |
| 工具怎麼來的 | 石燈籠巨人、信差和小畫師是先用各自的腳本做出來的，工具再從裡面整理出來。圖書館那場接著就用這些工具做，港口街景和小畫師的村子也用工具重做過一次。敵人、Boss、對話和故事是每個遊戲自己的腳本：ASF 做的是場景、光和動態 |
| 在哪裡試過 | 一台 Windows 電腦（RTX 4090），Chrome 和 Edge，agent 是 Claude Opus 5.6。還沒用別的模型試過，也沒在真的手機、Safari、Firefox、macOS 或 Linux 上試過 |

過程中 agent 會停下來三次，拿圖給你看：這個世界的樣子、真正做出來的一角、一支短片。可以直接拿來用的 prompt 在[可以玩的遊戲](#可以玩的遊戲)。指南（英文）：[HD-2D 戰鬥](./skills/generate2dmap/references/hd2d-battle.md)、[橫向捲軸](./skills/generate2dmap/references/side-view.md)、[俯視地圖](./skills/generate2dmap/references/top-down.md)、[找出自己的樣子](./skills/generate2dmap/references/own-look.md)、[遊戲頁面、規則與聲音](./skills/generate2dmap/references/hd2d-game.md)、[戰鬥角色](./skills/generate2dsprite/references/battle-figures.md)、[破掉的格子](./skills/generate2dsprite/references/pixel-looks.md)。

## v1.0 新功能：Antigravity CLI，能生圖，也能當 agent

Google 的 Antigravity CLI（`agy`）跟 Codex CLI 一樣內建生圖模型，現在它是一條本機生圖路徑 `antigravity-cli`：用你自己的登入與訂閱額度，從不用 API key。它能生圖，也能吃參考圖改圖（原畫、用改圖修掉小問題），不做影片。沒有 API key 時，生圖依序試 Codex、Antigravity、Grok；用 `--route antigravity-cli` 可以直接指定。安裝 `agy` 後在你自己的終端機開一次 `agy` 登入，`forge_doctor.py` 就會列出這條路徑。細節見 [cli-routes.md](./skills/generate2dmedia/references/cli-routes.md#antigravity-local-cli)。

它也能自己做完整件事。[裝好](#1-安裝) skills、給一個要求，Antigravity CLI 就自己規劃、生圖、去背、檢查，做出一座石燈籠（18x48 像素、15 色、邊緣俐落），大約七分鐘，一次就成。這是在一台 Windows 電腦上做的一個小物件；影片還是要靠 Grok 或 API key。

## v0.7 新功能：AI 圖轉真像素，比 v0.6 更好

<p align="center">
  <img src="./src/pixel-v07/cast.gif" alt="神社護衛劍士、流浪女劍士、拿著槌子的 Forge Bot 和戴斗笠的狸貓妖站在夕陽下的戰場上待機：身體上下起伏一個像素，頭髮、緞帶、天線和尾巴輕輕飄動" width="800" />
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
    <td align="center"><img src="./src/pixel-v07/eyes-v06.png" alt="v0.6.0 的弓箭手臉部 10 倍：沒有眼睛" width="200" /><br />沒有眼睛。</td>
    <td align="center"><img src="./src/pixel-v07/eyes-now.png" alt="v0.7.0 的弓箭手臉部 10 倍：一格白、兩格綠的眼睛" width="200" /><br />整格的眼睛：一格白、兩格綠。</td>
  </tr>
  <tr>
    <td><strong>讀 AI 的像素圖</strong><br />同一張圖，都是 4 倍</td>
    <td align="center"><img src="./src/pixel-v07/grid-v06.png" alt="v0.6.0 把格子抓成兩倍大：讀成 39 px、臉糊掉" width="255" /><br />格子抓成兩倍大：39 px、臉糊掉。測試圖 4 張讀對 2 張。</td>
    <td align="center"><img src="./src/pixel-v07/grid-v07.png" alt="v0.7.0 讀對同一張圖：82 px、臉清楚" width="255" /><br />讀對：82 px（FFT 加梳子）。4 張全對。</td>
  </tr>
  <tr>
    <td><strong>待機</strong><br />護衛劍士，都是 3 倍</td>
    <td align="center"><img src="./src/pixel-v07/idle-v06.gif" alt="v0.6.0 的護衛劍士待機：影片把他重畫，臉往上抬" width="261" /><br />影片把他重畫：44% 的格子跟原圖不一樣。</td>
    <td align="center"><img src="./src/pixel-v07/idle-v07.gif" alt="v0.7.0 的護衛劍士待機：身體保持原圖的像素在呼吸" width="261" /><br />身體保持原圖的像素在呼吸：10%。</td>
  </tr>
  <tr>
    <td><strong>大小</strong><br />都是 3 倍，虛線是規劃的 80 px</td>
    <td align="center"><img src="./src/pixel-v07/size-v06.png" alt="v0.6.0 的弓箭手：100 px，超過虛線" width="237" /><br />圖決定大小：這次 100 px，其中 13 列是複製的。</td>
    <td align="center"><img src="./src/pixel-v07/size-v07.png" alt="v0.7.0 的弓箭手：80 px，剛好到虛線" width="237" /><br />規劃的 80 px。</td>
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
      <img src="./src/pixel-v07/three-shrink.png" alt="弓箭手的設計圖直接縮成 80 px，頭部 12 倍加格線：顏色糊、沒有眼睛" width="260" />
      <br />
      <strong>直接縮小成 80 px</strong>
      <br />
      1,419 色，31% 的像素是半透明的邊，眼睛不見了。
    </td>
    <td align="center" width="33%">
      <img src="./src/pixel-v07/three-ai.png" alt="同一個 AI 直接畫的像素圖，頭部疊上它自己的格子：紅框的格子不只一種顏色" width="260" />
      <br />
      <strong>請 AI 直接畫像素圖</strong>
      <br />
      75,873 色；照它自己的格子看，38% 的格子不只一種顏色（紅框）。
    </td>
    <td align="center" width="33%">
      <img src="./src/pixel-v07/three-asf.png" alt="ASF v0.7 的弓箭手頭部 12 倍加格線：一格一種顏色，眼睛是一格白、兩格綠" width="260" />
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
      <img src="./src/pixel-v07/steps-design.png" alt="神社護衛劍士的設計圖：一張平滑的插畫" width="200" />
      <br />
      <strong>1. 你核准的設計圖</strong>
      <br />
      和其他角色一樣的 master still。
    </td>
    <td align="center" width="25%">
      <img src="./src/pixel-v07/steps-ruler.png" alt="同一張設計圖做成 66x80 的像素尺規，3 倍顯示：大小對，細節糊" width="198" />
      <br />
      <strong>2. 尺規</strong>
      <br />
      設計圖用 hibit 後製做成 80 px，3 倍顯示。不用生成。
    </td>
    <td align="center" width="25%">
      <img src="./src/pixel-v07/steps-redraw.png" alt="圖像模型在尺規旁邊畫的護衛劍士：清楚的像素畫，臉很清楚" width="196" />
      <br />
      <strong>3. 照格子重畫</strong>
      <br />
      圖像模型在尺規旁邊畫的圖，縮小成 3/8。
    </td>
    <td align="center" width="25%">
      <img src="./src/pixel-v07/steps-master.png" alt="從這張圖讀回的 1x 母圖，3 倍顯示：66x81，臉清楚，外框完整" width="198" />
      <br />
      <strong>4. 讀回：母圖</strong>
      <br />
      66x81、48 色，3 倍顯示。
    </td>
  </tr>
</table>

<p align="center">
  <img src="./src/pixel-v07/motion.gif" alt="女劍士待機、走路、受傷；護衛劍士揮刀攻擊；Forge Bot 舉起槌子停在勝利姿勢" width="760" />
  <br />
  <em>動作也是真像素：圖生影片的每一格都讀回 sprite 自己的格子和調色盤。2 倍顯示：女劍士的待機、走路（張數和時間由她的腳步量出來）和受傷，護衛劍士的攻擊，Forge Bot 的勝利（停在勝利姿勢）。</em>
</p>

新的地方：

- **`pixel_look.py ask-redraw` 和 `redraw`**（generate2dsprite）：核准的設計圖做成規劃高度的尺規（`--ruler hibit|pixel`，`--line #rrggbb` 讓一整組角色同一個描邊色），再在旁邊重畫。7 px 的格子都放不下的寬角色會自動降低高度並說明。眼睛要求用整格的像素；格子最小時（比高還寬的角色）整張臉都是。
- **找格子更準。** 自由畫的圖（`master`，照參考圖）改用 FFT 加梳子找格子：大部分形狀兩格寬的圖，不會再被讀成一半大小。
- **`pixel_motion.py`**（video2dsprite）：動作自動留足空間（頭上留角色一半的高度、腳放低、工作範圍和畫面一樣寬）；挑格會避開被切到或糊掉的格，動作的結尾停在最接近架式的那張（勝利停在勝利姿勢）；待機至少循環 1 秒，請影片保持角色原樣（只讓角色本來就有的東西飄，不加任何東西），身體鎖回 sprite、用 sprite 自己的像素呼吸，末端照影片飄；每一格都量和 sprite 差多少，影片把待機畫走樣時會提醒；打包時如果唯一的「去背殘留」其實是角色自己的顏色，會記錄例外後照常打包。
- **也能照你規劃的大小。** 每個角色的高度用「畫面高度 × 角色佔畫面的比例」規劃，生成前先用 `lineup` 把尺規排在一起看。照大小做一個像素角色要兩張圖：設計圖和重畫。
- **Forge Bot 也重做了。** 吉祥物用新做法照大小重畫，再用新的預設做了待機、攻擊和勝利。
- 完整流程、每一步要確認什麼：[references/pixel-looks.md](./skills/generate2dsprite/references/pixel-looks.md)。

## v0.6 新功能：pixel looks，照著一張參考圖做出 1x 像素小人

<p align="center">
  <img src="./src/pixel-looks/battle.gif" alt="384x216 背景上的一場戰鬥：劍士走進場被骷髏騎士砍中、反擊，法師施法後騎士倒下，冰龍咆哮、撲咬，最後一擊後冰龍倒下，劍士舉劍" width="768" />
  <br />
  <em>這場戰鬥的角色和動作都是 pixel looks 的產出，以 1x 算圖、2 倍顯示：四個 1x 角色（母圖 33x55 到 87x86）、14 組動作共 168 張圖（從圖生影片讀回來）。後面的背景是一張生成的圖，縮成 384x216、40 色。白色的受擊閃光和骷髏騎士的淡出是 demo 加的，其他什麼都沒加。</em>
</p>

叫圖像模型畫「像素圖」，它畫出來的是一張「長得像像素」的圖：方塊大小不一（下面這張是 15 到 30 px）、一個小小的角色就有 88,410 種顏色、邊緣是糊的。直接縮小也沒用：照 sprite 的尺寸硬縮，還是有 1,033 種顏色。hibit 的做法是根本不叫模型畫像素；**pixel looks** 反過來，專門做「照著你喜歡的風格」的經典像素小人：風格從不用文字描述，由一張你喜歡的 sprite 當整組角色的參考，再把模型畫出來的圖讀回真正的格線上。`pixel_look.py master` 會找出圖裡自己的格線、每個方塊取一個平塗色、保留角色的比例、把顏色收斂成調色盤，並用規則把描邊封起來。結果數得出來：33x55 格、48 色、alpha 只有 0 或 255、一張 2.5 KB 的 PNG。

<table>
  <tr>
    <td align="center" width="40%">
      <img src="./src/pixel-looks/kael-picture.png" alt="圖像模型畫的銀髮劍士，深色大衣，平塗綠底：看起來像像素圖" width="340" />
      <br />
      <strong>圖像模型畫出來的圖</strong>
      <br />
      1254x1254 px。光是角色就有 88,410 種顏色，方塊是 15 到 30 px：沒有任何格線對得上。
    </td>
    <td align="center" width="30%">
      <img src="./src/pixel-looks/kael-plain-resize.png" alt="同一張圖直接縮成 33x55、7 倍顯示：眼睛糊成一團、邊緣不整齊、頭髮旁有綠色雜點" width="259" />
      <br />
      <strong>直接縮成 33x55</strong>
      <br />
      最近鄰取樣，7 倍顯示：1,033 種顏色，還有 3 格留著背景的綠。雙線性則是 1,275 種顏色、413 個半透明像素。
    </td>
    <td align="center" width="30%">
      <img src="./src/pixel-looks/kael-master.png" alt="同一張圖做出的 1x sprite、7 倍顯示：格子乾淨、描邊封閉、臉清楚" width="259" />
      <br />
      <strong><code>pixel_look.py master</code></strong>
      <br />
      同一張圖照它自己的格線讀出來，7 倍顯示：33x55、48 色、沒有半透明像素。
    </td>
  </tr>
</table>

<p align="center">
  <img src="./src/pixel-looks/closeup.png" alt="臉上的同一塊畫兩次：模型畫的圖方塊大小不一、邊緣糊且沾色；sprite 每一格都是一個平塗色" width="742" />
  <br />
  <em>臉上的同一塊：左邊是模型畫的圖（2 倍），右邊是 sprite（40 倍）。</em>
</p>

<p align="center">
  <img src="./src/pixel-looks/cast.gif" alt="劍士、法師、骷髏騎士和冰龍站在同一條地平線上，輪流待機並各做一個動作：揮劍、施法、揮砍、咆哮" width="808" />
  <br />
  <em><strong>整組角色都跟著第一張走。</strong>之後的每個角色都和第一張 sprite 畫在同一張圖裡（<code>ask-cast</code>、<code>cast</code>），像素大小和身高才會一致：法師、骷髏騎士、冰龍，各 48 色。</em>
</p>

<p align="center">
  <img src="./src/pixel-looks/sets.gif" alt="劍士的待機、走路、攻擊、受擊、勝利，以及冰龍的咆哮、撲咬、倒下，各標出張數" width="812" />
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
- 參考圖只決定風格（像素大小、上色方式、描邊）；角色要是你自己的。完整流程、你在哪幾步點頭、以及限制：[references/pixel-looks.md](./skills/generate2dsprite/references/pixel-looks.md)。

## v0.5 新功能：hibit，把平塗 AI 圖變成真正的像素畫

<p align="center">
  <img src="./src/hibit/hibit-gameplay.gif" alt="Pip's Star Grove：狐狸法師 Pip 對兩側爬來的岩漿史萊姆施放落星，金幣掉落" width="960" />
  <br />
  <em>Pip's Star Grove：完全用 hibit 產出做的單畫面小遊戲。自動駕駛實機遊玩，畫面直接取自遊戲 canvas（原生 480x270，此處 2 倍顯示）。特效：Patch 製作的 <a href="https://github.com/patch-gg/pixelfx">pixelfx</a>（MIT）。</em>
</p>

不要叫圖像模型畫「像素畫」：它只會畫出假的、大小不一的像素。**hibit** 風格請模型畫乾淨的平塗無線稿圖（每種材質最多 3 個色階、沒有外框線），像素在後製才產生：每個角色從原始像素學一套調色盤，8x8 多數決縮圖（每個像素都是在格子裡佔最多的調色盤顏色，絕不混色），用遲滯（hysteresis）壓閃爍，保留眼睛與高光，二值 alpha，再加一圈顏色取自角色本身的 1 px 描邊。

<table>
  <tr>
    <td align="center" width="58%">
      <img src="./src/hibit/hibit-master-to-pixels.png" alt="Pip 的平塗無線稿原畫、她 idle 的 80 px hibit 後製（4 倍顯示），以及含描邊色的 17 色調色盤" width="520" />
      <br />
      <strong>平塗圖進、像素畫出</strong>
      <br />
      核可的原畫（Codex）與 idle 的 80 px hibit 後製：從原圖學出 16 色，再加一個描邊色。<code>--outline auto</code> 從角色的主要色相取描邊色（#380500，取自橘色毛髮的深紅褐），不會固定用橘色。
    </td>
    <td align="center" width="42%">
      <img src="./src/hibit/hibit-cast.gif" alt="Pip 的 idle、walk、cast、hurt，以及岩漿史萊姆的 idle、爬行、attack，2 倍、實際時間" width="360" />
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
      <img src="./src/hibit/hibit-fx-pixelfx.gif" alt="A 路徑：pixelfx 的落星（換成 Pip 的調色盤）打中史萊姆，接著受擊火花、煙霧 poof 與散落的金幣" width="420" />
      <br />
      <strong>A：pixelfx</strong>
      <br />
      <code>arcane/star-fall</code>（換成 Pip 的調色盤）、<code>impacts/hit-spark</code>、<code>spawn/poof</code>、<code>spawn/coin-drop</code>。
    </td>
    <td align="center" width="50%">
      <img src="./src/hibit/hibit-fx-imagegen.gif" alt="B 路徑：生圖做的落星打中史萊姆，地面爆發，接著白色煙團與彈跳金幣" width="420" />
      <br />
      <strong>B：生圖路徑</strong>
      <br />
      Codex 生成 2x2 特效 sheet，經 <code>process</code> 去背對位，再由 <code>hibit_fx.py</code> 這一步轉成像素（星星與金幣用 Pip 的調色盤，火花與煙團各學 6 色）。
    </td>
  </tr>
</table>

自動駕駛完整遊玩 50 秒，同一個 seed：[pixelfx 特效版（MP4）](./src/hibit/pip-star-grove-pixelfx.mp4) · [生圖特效版（MP4）](./src/hibit/pip-star-grove-imagegen.mp4)。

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
  <img src="./src/hibit/hibit-outline-auto.png" alt="Forge Bot idle：先前的粗線像素後製，旁邊是 hibit 的 auto、selective 與固定橘色描邊" width="760" />
  <br />
  <em>Forge Bot：先前的粗線像素後製，接著是 hibit 的描邊取自圖片（auto）、取自調色盤暗色（selective），以及固定的工作室橘色。</em>
</p>

## 0.4 新功能：大升級

<p align="center">
  <img src="./src/v040/asf-v040-teaser.gif" alt="Agent Sprite Forge 0.4 teaser" width="720" />
  <br />
  <em>0.4 宣傳預告：每一幀都是 ASF 的真實輸出。</em>
</p>

0.4 以前，角色動畫要從生圖產生的 sprite sheet 把幀切出來，或手動把單一支影片去背。0.4 把一張核准的原畫變成整套動作：每個動作一支圖生影片，再加上一條從每支影片到引擎、每一步都有量測的流程。用真實輸出量測的升級前後：

<table>
  <tr>
    <td align="center" width="50%">
      <img src="./src/v040/fox-old-vs-new-4x.gif" alt="舊版從一張生圖 sheet 切出來的像素狐狸跑步，旁邊是 0.4 新版像素狐狸跑步，4 倍 nearest 放大，每幀 80 ms" width="420" />
      <br />
      <strong>像素後製：48x64 的狐狸跑步</strong>
      <br />
      舊版：一張生圖 sheet 切成 8 格（每幀 594–709 色，半透明 alpha）。新版：原畫 → Grok 影片 → 像素後製（每幀 16–19 色、二值 alpha、選擇性描邊）。4 倍 nearest 放大，兩邊都是 80 ms。
    </td>
    <td align="center" width="50%">
      <img src="./src/validation/grok-old-vs-new-fringe-2x.png" alt="同一支 Grok 影片同一幀的 2 倍放大：舊 keyer 留下洋紅色外框，0.4 的 soft matte 邊緣乾淨" width="420" />
      <br />
      <strong>Soft matte 去背：沒有紫邊</strong>
      <br />
      同一支 Grok 影片、同一幀、2 倍放大。紫邊 0.704 → 0，漏出的 key 像素 7,780 → 0，145 幀去背時間 271 秒 → 44 秒。
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="./src/v040/attack-before-after.gif" alt="Aria 的攻擊：左邊是生成器的慢動作速度，右邊是自動重新計時後的遊戲速度" width="420" />
      <br />
      <strong>單次動作重新計時到遊戲速度</strong>
      <br />
      圖生影片會把一個快速攻擊拍成慢動作。<code>retime --auto-oneshot</code> 剪掉停格、釘住命中點：4.1 秒 → 0.7 秒，命中點在 292 ms。
    </td>
    <td align="center" width="50%">
      <img src="./src/v040/colourlock-before-after.gif" alt="Aria 的跑步循環，左邊沒有顏色鎖定、右邊有；沒鎖定時靴子在橄欖綠與暗紅之間閃爍" width="420" />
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

- **生圖優先。** 每張圖、每支影片都走同一個指令 `route_media.py`：有設定 API key 就用（OpenAI、Google Gemini、xAI、BytePlus、fal.ai），沒有就用你已登入的 Codex 或 Grok CLI，最後才是程式繪圖（code art）。見 [生成路徑與供應商](#生成路徑與供應商)。
- **每個角色一張原畫。** `master_still.py` 寫 prompt、生成多張候選、用「修改」修好差一點的那張，再核准成一張原畫（`master.json`）。
- **從這張原畫做出整套動作。** `sprite_set.py` 為每個動作生成一支圖生影片，逐支檢查（面積、腳、身分、縮放、轉身、出框、背景、多餘物件、動作量、結束姿勢、滲色、時間長度），不合格就帶修正條款重拍，然後 soft matte 去背、對位、挑循環、單次動作重新計時、後製並打包。
- **預設 HD 後製，需要時可選清晰的像素後製。** 每個角色只有一個身體尺度，取自原畫。像素後製另外做清晰縮圖、最多 32 色且色階拉開的調色盤、選擇性描邊與二值 alpha。
- 整套動作都套 **顏色鎖定**，**QC 依 42 支實機標記 take 重新校正**。
- **引擎匯出。** animation.json 3.0 加 PNG atlas、VP9-alpha WebM、packed-alpha MP4，並全部解碼驗證；Godot SpriteFrames 與 Sprite3D；Aseprite JSON；地圖匯出 Tiled、Godot、LDtk。
- **Claude Code plugin**，以及 Codex、Grok 安裝。Windows 上的問題也修好了：Codex 沙箱讀得到的執行資料夾、被鎖住檔案的清理、cp1252/cp950 主控台。

完整清單見 [CHANGELOG](./CHANGELOG.md)。實機紀錄（包含弱點）：[docs/validation-2026-10-06.md](./docs/validation-2026-10-06.md)。

## 快速開始

### 1. 安裝

**Claude Code（plugin）**

```bash
claude plugin marketplace add 0x0funky/agent-sprite-forge --sparse .claude-plugin skills
claude plugin install agent-sprite-forge@agent-sprite-forge
python -m pip install "numpy>=1.26" "Pillow>=10.1" "scipy>=1.11"
```

`--sparse` 只 checkout plugin manifest 與 skills，不會下載 showcase 媒體。

**Codex**

```bash
git clone https://github.com/0x0funky/agent-sprite-forge.git
cd agent-sprite-forge
python -m pip install -r requirements.txt
python tools/install_skills.py --apply --host codex
```

**Grok**：在同一個 clone 裡執行 `python tools/install_skills.py --apply --host grok`（裝到 `~/.grok/skills`）。

**Antigravity CLI**（1.5.16 以上）：在同一個 clone 裡執行 `python tools/install_skills.py --apply --host agents`（裝到 `~/.agents/skills`）。只給一個專案用：`--dest <你的專案>/.agents/skills`。

`--dest <資料夾>` 可裝到任何其他的 skills 資料夾。

`--apply` 會先備份已安裝的版本，再寫入 sha256 manifest；之後用 `python tools/install_skills.py --check --host codex` 檢查 drift。影片功能需要 `PATH` 上有 ffmpeg 5.1+。安裝後開一個新的 agent session，skills 才會載入。

可選：設定一把 API key（見 [設定 API key](#設定-api-key)）。沒有 key 時，agent 會用你已登入的 Codex、Antigravity 或 Grok CLI。

### 2. 做出原畫（master still）

```text
Use $generate2dsprite to make a master still of Aria, a young swordswoman hero: short dark hair, a teal hooded cloak, a long red scarf and one steel sword. Side view, facing right, HD.
```

Agent 會執行 `master_still.py generate --takes 3`（每張候選都經過 `route_media.py`），把候選並排給你看，用 `master_still.py edit`（「THE ONLY CHANGE: ...」）修好差一點的那張，再核准其中一張：原畫會被去背、依角色類別補邊到固定構圖（hero 在 1024x1024 上身高 788 px），並記錄在 `master.json`。

<p align="center">
  <img src="./src/v040/aria-master-takes.png" alt="Aria 的三張原畫候選並排在洋紅色 key 背景上，核准的是第 1 張" width="720" />
</p>

### 3. 做出整套 sprite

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

## 生成路徑與供應商

每一張生成的圖、每一支影片都經過 `generate2dmedia/scripts/route_media.py`。它依下面的順序嘗試，並回報實際用了哪條路徑：

| 順序 | 路徑 | 圖片 | 影片 | 何時使用 |
|---|---|---|---|---|
| 1 | **API**：你設定的 key | OpenAI、Google Gemini、xAI、BytePlus Seedream、fal.ai（參考圖編輯） | xAI、BytePlus Seedance、fal.ai（Kling v3、Veo 3.1、Luma、MiniMax、Wan、Vidu、LTX） | 只要設定了 key 就用。設定 key 就代表你同意，所以不會每次再問 |
| 2 | **本機 CLI**：你自己已登入的 Codex、Antigravity 或 Grok | 依序是 Codex `image_gen`（最多 8 張參考圖）、Antigravity 的生圖模型（參考圖以檔案傳入；它的 JPEG 會轉成 PNG 發佈）、Grok 單次生圖或改圖 | Grok ACP 模式的圖生影片（6 或 10 秒） | 沒有 key，或每個 API 路徑都因帳號原因拒絕（沒有 key、認證、額度、速率限制）。用的是你的訂閱額度，從不用 API key |
| 3 | **程式繪圖**（`codeart2d`） | 程式繪製的像素 sprite、向量圖、特效、tiles | 骨架動畫 | 最後手段：只有完全沒有路徑（`no-route`，exit 3）或你明確要求程式繪圖時才用，並一律標明是程式繪製 |

`python "<generate2dmedia>/scripts/route_media.py" resolve --kind image` 會印出這次會走的路徑；`forge_doctor.py` 列出哪些 key 已設定（只顯示有或沒有，絕不顯示 key）與實際的順序。被內容審核拒絕、或可能已經花了錢的結果，絕不會換一條路徑重試。

### 支援的供應商

| 供應商 | Key 變數 | 圖片 | 影片 | 能否固定最後一幀 | 備註 |
|---|---|---|---|---|---|
| OpenAI | `OPENAI_API_KEY` | 生成與編輯，16 張參考圖，原生透明背景 | 無 | 不適用 | 預設 `gpt-image-2.5-sunburst` |
| Google Gemini | `GOOGLE_API_KEY` 或 `GEMINI_API_KEY` | 生成與編輯，14 張參考圖 | 無 | 不適用 | Pro 模型給 hero 原畫用；有 SynthID 浮水印 |
| xAI | `XAI_API_KEY` | 生成與編輯，5 張參考圖 | 1–15 秒，480p–1080p | 可以（1.5 在 480p 或 720p），最多 4 個 keyframe | Lite 模型做草稿 |
| BytePlus ModelArk | `ARK_API_KEY` | Seedream 生成與編輯，10 張參考圖 | Seedance，4–15 秒 | 可以 | 需先啟用模型；不接受真人臉 |
| fal.ai | `FAL_KEY` | 參考圖編輯（Nano Banana 2 與 Pro、Seedream 5、GPT Image 2） | Kling v3、Veo 3.1、Luma Ray 3.2、MiniMax H3、Wan 3.0、Vidu Q3、LTX-2.5 | 每個精選模型都可以 | Veo 與 LTX 會把原畫補邊成 16:9，並記錄裁切框 |

送出前，每個模型的限制都會先對照 [capabilities.json](./skills/generate2dmedia/references/capabilities.json) 檢查；模型接不了的請求會附上原因跳過，或附註說明後調整（例如把影片長度調到模型支援的長度）。每支影片發布時都去掉音軌。詳見 [route-media.md](./skills/generate2dmedia/references/route-media.md)、[api-usage.md](./skills/generate2dmedia/references/api-usage.md)、[provider-survey.md](./skills/generate2dmedia/references/provider-survey.md)、[cli-routes.md](./skills/generate2dmedia/references/cli-routes.md)。

### 設定 API key

每個供應商只讀自己的 key，來源是環境變數，或使用者設定資料夾裡的一個 JSON 檔（絕不放在專案裡）；兩者都有時以環境變數為準。

| 系統 | 設定檔 |
|---|---|
| Windows | `%APPDATA%\agent-sprite-forge\config.json` |
| macOS、Linux | `~/.config/agent-sprite-forge/config.json`（或 `$XDG_CONFIG_HOME/agent-sprite-forge/config.json`） |

```json
{
  "OPENAI_API_KEY": "sk-...",
  "GEMINI_API_KEY": "...",
  "XAI_API_KEY": "xai-...",
  "ARK_API_KEY": "...",
  "FAL_KEY": "key-id:key-secret",
  "providers": {"order": {"image": ["gemini", "openai"], "video": ["byteplus"]}}
}
```

每個欄位都是選填。`providers.order` 把你偏好的供應商排在前面；`models` 可依供應商與等級指定模型。Key 只在行程內讀取：不會被印出、記錄、寫入、放進命令列或交給子行程，也絕不會拿別家供應商的 key 來用。在 macOS 與 Linux 上請把檔案設成私有（`chmod 600`）。

### 花費紀錄

每次呼叫（付費或本機）都會在 `<project>/.forge/ledger.jsonl` 寫一行，含預估金額、供應商的 job id 與產出檔的 sha256；每個輸出資料夾都保留一份 `job.json`。除非你自己設定，否則沒有上限：`--budget-usd`、`--max-calls`、`FORGE_MAX_PAID_REQUESTS`，本機路徑用 `FORGE_SESSION_IMAGES` / `FORGE_SESSION_VIDEOS`。`media_ledger.py summary` 顯示總計。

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
| 網頁與任何引擎 | `animation.json` 3.0（整數 ms 的時長、事件、錨點）、PNG atlas、VP9-alpha WebM、給 iPhone 的 packed-alpha H.264 MP4、poster；`forge-runtime.mjs` 與 WebGL packed-alpha compositor | `engine_export.py package`，再 `verify` |
| Godot 4 | SpriteFrames `.tres` 搭配 AnimatedSprite2D `.tscn`；AnimatedSprite3D package | `export_engine.py --target godot-spriteframes`、`godot-sprite3d` |
| Aseprite、Phaser、PixiJS | 含 frame tag、事件與 pivot 的 Aseprite JSON array atlas | `export_engine.py --target aseprite-json` |
| 地圖 | Tiled 1.10、Godot 4.3+（TileMapLayer 場景）、LDtk 1.5.3 | `export_tiled.py`、`export_godot.py`、`export_ldtk.py` |

<p align="center">
  <img src="./src/v040/fox-new-sheet-4x.png" alt="新版像素狐狸跑步的 8 幀 sprite sheet，每格 48x64，以 4 倍顯示" width="768" />
  <br />
  <em>像素狐狸的實際交付：8 幀、每格 48x64、每幀 80 ms，附 Godot、Aseprite 與網頁 package（sheet 以 4 倍顯示）。</em>
</p>

> **尚未在編輯器裡驗證匯入。** 匯出工具證明的是解析層級的來回一致，Tiled 匯出會重新算繪並比對到 0 px 差異；還沒有人在編輯器裡開過 0.4.0 的 Godot、LDtk 或 Aseprite 匯出檔。做 1.1 時，有五組 Godot SpriteFrames 在沒有視窗的 Godot 4.5.1 裡讀進去過：張數、時間和循環都對。

## 地圖

`generate2dmap` 做的是地圖而不是單一 sprite：手繪風分層地圖（只有地面的底圖、佈置好的參考圖、prop pack，再擷取出有錨點的透明道具）、tiles 與 autotiles、橫向捲軸關卡與 HD-2D 戰鬥背景。碰撞、可達性與出口都由資料推導（`map_bundle.v2`、`map_nav.py`），可匯出 Tiled、Godot 4 與 LDtk，並有可以走動的單檔 HTML 預覽。

<table>
  <tr>
    <td align="center" width="33%">
      <img src="./src/cyber-canal-base.png" alt="只有地面的賽博龐克運河底圖" width="260" />
      <br />
      <strong>只有地面的底圖</strong>
    </td>
    <td align="center" width="33%">
      <img src="./src/cyber-canal-dressed-reference.png" alt="佈置好的賽博龐克運河參考圖" width="260" />
      <br />
      <strong>佈置好的參考圖</strong>
    </td>
    <td align="center" width="33%">
      <img src="./src/cyber-canal-prop-pack.png" alt="生成的 3x3 賽博龐克運河 prop pack" width="260" />
      <br />
      <strong>3x3 prop pack</strong>
    </td>
  </tr>
</table>

<p align="center">
  <img src="./src/cyber-canal-layered-preview.png" alt="分層的賽博龐克運河地圖，道具依 y 排序" width="760" />
  <br />
  <strong>分層地圖：有錨點的道具依各自的地面線排序</strong>
</p>

## Showcase：用 Agent Sprite Forge 做的遊戲

以下是用 Codex 搭配先前版本的 skills 組出來的原創遊戲與角色，展示完整閉環：生成素材、結構化的場景資料，以及可玩的 prototype。

<table>
  <tr>
    <td align="center" width="50%">
      <img src="./src/summon-survivors-game-preview1.png" alt="Summon Survivors Unity WebGL 遊戲畫面" width="420" />
      <br />
      <strong>Summon Survivors — Unity WebGL</strong>
      <br />
      生成的地圖、主角 sheet、召喚獸與進化、敵人、Boss、掉落物、HUD、特效、升級選項，以及 WebGL 版本。
      <br />
      <a href="https://summon-survivors.vercel.app/">試玩</a> · <a href="https://drive.google.com/file/d/1TL7qRX95przTToZILVQ1EFwEXm3flB6t/view?usp=sharing">製作過程對話</a>
    </td>
    <td align="center" width="50%">
      <img src="./src/kingdomrush-forest-pass.png" alt="Forest Pass Defense Godot 塔防地圖" width="420" />
      <br />
      <strong>Forest Pass Defense — Godot 塔防</strong>
      <br />
      Godot 4 prototype：地圖、分離的道具、塔位、塔、敵人 sheet、Boss 與飛行敵人、波次、HUD、建造／升級／出售流程、投射物與鎖定規則。
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="./src/godot-editor.png" alt="Generate2DMap 的 Godot 編輯器場景" width="420" />
      <br />
      <strong>可編輯的 RPG 地圖 — Godot TileMap</strong>
      <br />
      生成的 tileset 與 prop sheet 接成可編輯的 <code>TileMapLayer</code>、<code>Sprite2D</code> 道具、遇敵草叢 <code>Area2D</code>、<code>StaticBody2D</code> 碰撞、出口、metadata，以及除錯用的玩家與攝影機。
    </td>
    <td align="center" width="50%">
      <img src="./src/neon-breach.png" alt="Neon Breach 賽博龐克橫向捲軸" width="420" />
      <br />
      <strong>Neon Breach — 賽博龐克橫向捲軸</strong>
      <br />
      以生成的角色、攻擊、地圖與遊戲素材做成的可玩橫向捲軸 prototype。
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="./src/pokemonlike2.png" alt="Sengoku Era JavaScript RPG 初始夥伴選擇" width="420" />
      <br />
      <strong>Sengoku Era — JavaScript 怪獸 RPG</strong>
      <br />
      瀏覽器 RPG prototype，有生成的角色、初始夥伴選擇、地圖流程與戰鬥 UI。
      <br />
      <a href="https://sengoku-era.vercel.app/">試玩</a>
    </td>
    <td align="center" width="50%">
      <img src="./src/pokemonlike.png" alt="Sengoku Era JavaScript RPG 戰鬥畫面" width="420" />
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
      <img src="./src/kingdomrush-enemy-roster.png" alt="Forest Pass Defense 敵人一覽" width="320" />
      <br />
      <strong>敵人一覽，含飛行與 Boss 單位</strong>
    </td>
    <td align="center" width="30%">
      <img src="./src/kingdomrush-tower-icons.png" alt="Forest Pass Defense 塔的圖示" width="260" />
      <br />
      <strong>塔的陣容</strong>
    </td>
    <td align="center" width="30%">
      <img src="./src/kingdomrush-hud-icons.png" alt="Forest Pass Defense HUD 圖示" width="260" />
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
      <img src="./src/summon-survivors-game-preview1.png" alt="Summon Survivors Unity WebGL 畫面：召喚獸、敵人、掉落物、HUD 與目標" width="420" />
      <br />
      <strong>召喚獸、敵人、掉落物、HUD 與目標流程</strong>
    </td>
    <td align="center" width="50%">
      <img src="./src/summon-survivors-game-preview2-levelup.png" alt="Summon Survivors Unity WebGL 升級選單" width="420" />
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
      <img src="./src/godot-meadow-layered-preview.png" alt="Godot 草原分層 RPG 地圖預覽" width="360" />
      <br />
      <strong>分層地圖預覽</strong>
    </td>
    <td align="center" width="50%">
      <img src="./src/godot-meadow-debug-preview.png" alt="Godot 草原除錯預覽，含碰撞與區域" width="360" />
      <br />
      <strong>碰撞與區域除錯疊圖</strong>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="./src/godot-meadow-tileset.png" alt="生成的 Godot 草原 tileset atlas" width="360" />
      <br />
      <strong>生成的 tileset atlas</strong>
    </td>
    <td align="center" width="50%">
      <img src="./src/godot-meadow-prop-pack.png" alt="生成的 3x3 草原 prop pack" width="360" />
      <br />
      <strong>生成的 3x3 prop pack</strong>
    </td>
  </tr>
</table>

</details>

### 特效與 sheet sprite

特效、圖示與道具仍然走 sprite sheet：施法、投射物與命中特效都來自 `$generate2dsprite` 的 sheet。

<table>
  <tr>
    <td align="center" width="50%">
      <img src="./src/cast.gif" alt="火法師施法動畫" width="150" />
      <br />
      <strong>施法</strong>
    </td>
    <td align="center" width="50%">
      <img src="./src/projectile.gif" alt="火法師投射物動畫" width="150" />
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
    <td align="center" width="25%"><img src="./src/down.gif" alt="武士往下走" width="132" /><br /><strong>下</strong></td>
    <td align="center" width="25%"><img src="./src/left.gif" alt="武士往左走" width="132" /><br /><strong>左</strong></td>
    <td align="center" width="25%"><img src="./src/right.gif" alt="武士往右走" width="132" /><br /><strong>右</strong></td>
    <td align="center" width="25%"><img src="./src/up.gif" alt="武士往上走" width="132" /><br /><strong>上</strong></td>
  </tr>
</table>

0.3 的影片流程用在 Ryo 身上（原畫 → 6 秒圖生影片 → chroma key → 16 幀 strip）；0.4 keyer 在這支影片上的數字見 [CHANGELOG](./CHANGELOG.md)。

| 原畫 | 動態（圖生影片） | Sprite 結果（16 幀） |
| --- | --- | --- |
| <img src="./src/video2dsprite-ryo/base.png" alt="洋紅背景上的 Ryo 原畫" width="200" /> | <img src="./src/video2dsprite-ryo/run-6s-preview.gif" alt="Ryo 6 秒跑步影片預覽" width="220" /><br />[下載 MP4](./src/video2dsprite-ryo/run-6s.mp4) | <img src="./src/video2dsprite-ryo/preview-16.gif" alt="Ryo 16 幀跑步循環" width="150" /> |

<p align="center">
  <img src="./src/video2dsprite-ryo/strip-16.png" alt="Ryo 16 幀跑步 strip" width="720" />
  <br />
  Skill 簡介短片（MP4）：<a href="./src/video2dsprite-ryo/intro.mp4">intro.mp4</a>
</p>

</details>

### 程式繪圖：最後手段的備援

完全沒有生圖路徑、或你明確要求程式繪圖時，`codeart2d` 會依 spec 用程式畫出來，不用任何生圖模型、不耗額度，並會明確標示。下面這些由 [`skills/codeart2d/examples`](./skills/codeart2d/examples) 算繪而成。

<table>
  <tr>
    <td align="center" width="25%">
      <img src="./src/codeart/hero-walk.gif" alt="程式繪製的像素主角走路循環" width="160" />
      <br />
      <sub><code>rig_animate.py</code>：FK/IK 走路，腳步踩實</sub>
    </td>
    <td align="center" width="45%">
      <img src="./src/codeart/fx-set.gif" alt="程式繪製的斬擊、命中環、塵土與投射物特效" width="360" />
      <br />
      <sub><code>fx_build.py</code>：斬擊、命中、塵土與投射物，含命中事件</sub>
    </td>
    <td align="center" width="30%">
      <img src="./src/codeart/meadow-layout.png" alt="程式產生的俯視草原地圖，有道路、池塘、房屋與樹" width="260" />
      <br />
      <sub><code>autotile_build.py</code> + <code>layout_build.py</code>：seam 證明過的 tiles，每個出口都走得到</sub>
    </td>
  </tr>
</table>

## 包含的 skills

五個 skill 資料夾請放在一起：它們用相對路徑呼叫彼此的腳本。

| Skill | 用途 | 主要輸出 |
| --- | --- | --- |
| [`generate2dsprite`](./skills/generate2dsprite) | 原畫、角色、生物、道具、圖示與特效；特效、圖示與道具的 sheet；把任何來源的幀打包 | `master.json`、對位好的幀、含 tick 與事件的 clip、調色盤、QA、Aseprite/Godot 匯出 |
| [`video2dsprite`](./skills/video2dsprite) | 從一張原畫做出整套 sprite（`sprite_set.py`），或處理一支現成影片 | 經過把關、soft matte 去背、對位、挑循環或重新計時、後製好的幀；animation.json 3.0、WebM alpha、packed MP4、PNG 備援 |
| [`generate2dmap`](./skills/generate2dmap) | 俯視與橫向捲軸地圖、tiles、道具組、視差、HD-2D 背景 | map_bundle.v2、碰撞與導航檢查、Tiled/Godot/LDtk 匯出、HTML 預覽、場景循環 |
| [`generate2dmedia`](./skills/generate2dmedia) | 所有生成圖片與影片的路徑（`route_media.py`）、五家 API 供應商、本機 Codex/Antigravity/Grok CLI 路徑、能力檢查 | 附收據的媒體、ledger 紀錄、路徑驗證紀錄 |
| [`codeart2d`](./skills/codeart2d) | 程式繪製的像素 sprite、扁平向量圖、特效、autotiles、layout、視差：最後手段，或你要求時才用 | 調色盤精確的幀、clip、fx.v1 runtime、seam 證明過的 tileset、可玩 bundle、`codeart-meta.json` |

在 Codex 裡，`codeart2d` 與 `generate2dmedia` 只能被明確呼叫：由 sprite、video 與 map skills 轉過去。

## 工具

在專案根目錄用 `python "<skill-dir>/scripts/<tool>.py" ...` 執行。每個工具都有 `--help`、輸出到新的資料夾（絕不覆蓋）、印出一行 JSON，失敗時 exit 1（已發布、但 QA 未通過的結果供檢查時 exit 4；沒有可用的生成路由時 exit 3）。路由表在各 SKILL.md 裡。

| Skill | 工具 | 功能 |
| --- | --- | --- |
| generate2dsprite | `master_still.py` | `prompt`、`generate --takes N`、`edit`、`pad`、`approve`：每個角色一張核准的原畫，`master.json` |
| | `generate2dsprite.py process` | 去背（soft 或 hard）、切格，並在同一個取樣網格上對位 sheet；含 QA 的 pipeline-meta v2 |
| | `sheet_qc.py` | `spill` 在切格前找出跨格的部件；`frames` 檢查身分、遠近腿交替與漂移 |
| | `scale_frames.py` | 每個動作一個尺度與根點；畫布會擴大，不會截掉 |
| | `plan_guide.py`、`make_anchor_layout.py`、`make_layout_guide.py` | 給生圖工具用的 sheet 規劃、姿勢指引與固定尺度範本 |
| | `build_animation_clips.py` | Clips v2：60 Hz tick、事件、轉場、hit-stop、review sheet 與 lint |
| | `assemble_frames.py` | 無損打包整幀；ownership 切格、循環接縫、環境淡入淡出 |
| | `palette_tool.py`、`pixel_reduce.py` | OKLab 調色盤、鎖色、變體、不閃爍的 clip 量化；整數像素網格縮減 |
| | `export_engine.py` | Aseprite JSON、Godot SpriteFrames 與 AnimatedSprite3D（尚未在編輯器驗證匯入） |
| | `fx_pixelfx.py`、`hibit_fx.py` | hibit 特效：`check` 選 A 路徑（有裝 pixelfx）或 B 路徑；`render` 產生 pixelfx 特效並附出處；`pixelize` 把生圖特效 sheet 轉成 hibit 像素 |
| | `pixel_look.py` | pixel looks（需指定）：`ask-master`/`master`、`ask-cast`/`cast`、`ask-pose`/`pose`、`ask-view`/`view`、`lineup`：照著參考圖的 1x 像素小人，照圖裡自己的格線讀出來；整組角色、姿勢與視角都從一張母圖出發 |
| | `key_poses.py` | 動作的每個姿勢都在核准的設計圖旁邊重畫，再讀到同一組格線上：`design`、`sheet`、`ask`、`read`；`sway` 讓定格姿勢的頭髮、尾巴、布料從不動的根部彎曲 |
| | `painted_motion.py` | 由生圖模型設計動作，不用影片：`ask`、`read`、`check`、`hands`、`join`；關鍵姿勢、畫在 sprite 自己格子上的乾淨版、中間的畫、單張修補、手、時間和事件 |
| | `solid_forms.py` | 會轉、會受光、會散架的東西：`show`、`ask`、`read`、`turn`、`slices`、`break`、`page` |
| | `eight_ways.py` | 八個方向的小角色，附法線貼圖：`show`、`ask`、`read`、`join`；`top_down.py` 可以把整組放上地圖 |
| | `breakable_parts.py`、`pixel_edit.py` | Boss 可以打斷的部位（每一種組合）；一格一格修圖 |
| video2dsprite | `sprite_set.py` | `plan`、`run`、`review`、`accept`、`retake`、`report`：從一張原畫為每個動作做一支影片，把關、重拍、後製與打包 |
| | `finish_frames.py`、`colour_lock.py` | HD（預設）、像素或 hibit 後製、共用調色盤、角色身高對照；顏色鎖定到原畫與其量測 |
| | `pixel_motion.py` | pixel looks 的動作：`prepare`、`frames`、`finish`、`measure`、`breath`：影片每一格讀回 sprite 的格線與調色盤，以 nearest 取樣打包動作組；標出破掉的格子，`finish --again` 把重畫的放回原位 |
| | `video2dsprite.py` | `key-plan`、`triage`、soft matte `process`/`clean`、`package`、`verify`、`doctor` |
| | `prepare_i2v_input.py`、`register_clip.py` | 建構式對位：以記錄的轉換放置輸入，再用一次反向轉換拉回，並做 take QC |
| | `gait_loop.py`、`retime.py`、`animation_review.py` | 量測挑選走路／跑步／idle 循環與步幅；單次動作自動重新計時，以及 tick 上的 impact/hold 計時；分類候選 |
| | `engine_export.py`、`validate_animation.py` | animation.json 3.0 加 WebM alpha、packed MP4 與行動裝置分級，前面有殘留閘門；解碼驗證；契約檢查 |
| | `references/runtime/forge-runtime.mjs`、`packed-alpha-webgl.mjs` | 依距離驅動的走路、hit-stop、轉場；WebGL packed-alpha compositor |
| generate2dmap | `extract_prop_pack.py` | 有錨點、腳印與 despill 的透明道具（prop_pack.v2） |
| | `extract_terrain_tiles.py`、`extract_platform_strip.py` | 地形填充、覆蓋層、等角／六角與 Wang 列；平台頂部的表面與接縫 QC |
| | `compose_layered_preview.py`、`validate_parallax.py`、`conform_background.py` | 依地面線排序的預覽與稽核疊圖；視差覆蓋與接縫；把畫作配合螢幕 |
| | `hibit_plate.py` | hibit 背景：480x270、一套調色盤、多數決縮圖、紙雕平滑、shade map |
| | `map_bundle.py`、`map_nav.py` | map_bundle.v2 驗證；由資料推導碰撞、可達性與傳送點 |
| | `export_tiled.py`、`export_godot.py`、`export_ldtk.py` | Tiled 1.10（重新算繪驗證）、Godot 4.3+ 與 LDtk 1.5.3（僅解析層級） |
| | `validate_chunks.py`、`validate_layout.py` | 房間區塊接口；橫向捲軸的跳躍、斜坡與平台 |
| | `build_scene_preview.py`、`references/runtime/map-runtime.mjs` | 含路線檢查的可走動單檔 HTML 預覽；與 map_nav 一致的 JS 碰撞 |
| | `scene_layout_guide.py`、`validate_stage.py`、`extract_scene_lights.py`、`edit_locality_check.py` | HD-2D 舞台指引、可適應長寬比的戰鬥站位、光源與氛圍、變體局部修改檢查 |
| | `build_motion_mask.py`、`scene_motion.py` | 靜態背景上的遮罩動態；GOP 對齊且解碼後檢查接縫的循環 |
| | `hd2d_pictures.py`、`hd2d_stage.py` | HD-2D 戰鬥：把畫變成帶深度圖與光圖的真像素格；舞台腳本在 Blender 裡渲染、檢查破洞、拍成影片（`render`、`check`、`film`；`blender` 會說找到哪一個） |
| | `hd2d_page.py`、`hd2d_boards.py` | 同一個舞台變成可以玩的戰鬥：`layers`、`figures`、`sounds`、`build` 做出一個 HTML 檔，`play` 不開視窗自動測試，`film` 錄影；介面的文字與面板 |
| | `side_view.py` | 有真深度和光影的橫向捲軸關卡：`ask`、`cut`、`bake`、`pack`、`build`、`play`、`film` |
| | `top_down.py` | 會動的俯視地圖：`plan`、`things`、`ground`、`pack`、`build`、`play`、`film`；`bundle` 把同一張地圖交給 `map_bundle.py` 和匯出工具 |
| | `scene_words.py` | 寫出這類場景每一張畫的指示：`draw`（你沒說的，從 agent 自己列的點子裡抽籤）、`manners`（同一個地方的幾種畫法）、`lay`（並排）、`ask`（視角、底色、均勻光線和格子由工具寫；畫什麼、怎麼畫由你說，沒說就停下來） |
| generate2dmedia | `route_media.py` | `image`、`video`、`resolve`：先 API key，再本機 CLI，最後 `no-route` |
| | `media_providers.py` | 五家 API adapter（OpenAI、Gemini、xAI、BytePlus、fal.ai）共用一個介面；`list` 列出模型 |
| | `forge_doctor.py` | 能力檢查、已設定的 key（有／沒有）與路徑順序；`--verify-route` |
| | `cli_media.py` | 本機 Codex、Antigravity 與 Grok CLI 的生圖與改圖路徑，以及 Grok 影片；`resume`、`adopt --codex-thread`、`batch` |
| | `generate_media.py`、`media_ledger.py` | 單次付費 API 呼叫，含 dry run、上限與收據；ledger 總計與結算 |
| codeart2d | `render_pixelspec.py`、`pixel_qa.py` | PixelSpec 轉成調色盤精確的幀與 clip；像素圖 QA |
| | `svg_render.py`、`rig_animate.py` | 可攜 SVG 的 `render`、`lint` 與渲染器 `doctor`；含 FK、雙骨 IK 與地面約束的 SVG 骨架 |
| | `fx_build.py`、`fx_verify.mjs` | 六種含命中事件的特效預設與 fx.v1 runtime；runtime 檢查器 |
| | `autotile_build.py`、`layout_build.py`、`parallax_build.py`、`ambient_bake.py` | Seam 證明過的 tileset；可玩的俯視 layout；週期性視差層；背景上的環境循環 |
| repository | `tools/install_skills.py`、`tools/vendor_sync.py`、`tools/check_links.py` | 有防護的安裝與 drift 檢查；共用模組副本同步；README/文件連結檢查 |

## 需求

| 需要 | 安裝 |
| --- | --- |
| 所有 skills | Python 3.10+，`python -m pip install -r requirements.txt`（numpy>=1.26、Pillow>=10.1、scipy>=1.11；大部分工具沒有 scipy 也能跑；可以玩的頁面、關鍵姿勢、可打斷的部位、畫出來的動作、會轉的東西和八方向角色一定要有） |
| 影片、整套 sprite、打包與場景循環 | `PATH` 上的 ffmpeg 5.1+，需含 libvpx-vp9 與 libx264 |
| 生圖與生影片（擇一） | OpenAI、Gemini、xAI、BytePlus 或 fal.ai 的 API key（見 [設定 API key](#設定-api-key)），或你自己已登入的 Codex CLI、Antigravity CLI（只生圖）或 Grok CLI |
| codeart2d 的 SVG 圖 | `python -m pip install -r requirements-codeart.txt`（resvg-py>=0.5,<0.6），或 resvg-js CLI，或 Chrome/Edge。PixelSpec sprite 不需要額外安裝 |
| HD-2D 戰鬥與有真深度的橫向捲軸 | [Blender](https://www.blender.org/download/) 4.2 以上，免費，用來算光影（找不到時設 `FORGE_BLENDER`）；Chrome、Edge 或 Chromium（`FORGE_BROWSER`），用來測試與錄影。俯視地圖只需要瀏覽器 |
| JS runtime、`fx_verify.mjs`、場景預覽檢查 | node 22（選用）；`build_scene_preview.py --verify` 有 playwright 時也會用到 |
| hibit 特效 A 路徑（選用、推薦） | node 18+ 與你自己 clone 的 [pixelfx](https://github.com/patch-gg/pixelfx)（`git clone https://github.com/patch-gg/pixelfx`，再用 `--pixelfx <dir>` 或 `PIXELFX_DIR`）；沒有的話 hibit 特效走生圖路徑 |
| 貢獻者 | `python -m pip install -r requirements-dev.txt`，再執行 `python -m pytest -q` 與 `node --test "tests/js/*.test.mjs"` |

## 建議 prompt

### 可以玩的遊戲

把方括號換成你自己的世界；缺什麼 agent 會問，動工前會先給你看三、四種畫法。

```text
Use $generate2dmap to make an HD-2D boss battle I can play in the browser: [who] against [what], in [where and when]. [Which parts of it] can break off, and then it fights in another way. First show me four manners to choose from.
```

```text
Use $generate2dmap to make a side-scrolling level with real depth that I can run through in the browser: [a place, and what people there live from], [season, hour, weather]. The hero is [who, and what everybody recognises them by].
```

```text
Use $generate2dmap to make a living map from above that I can walk through in the browser: [a place], [when], made of [two or three materials]. Only there one finds [three things]. No [what you have seen too often].
```

```text
Use $video2dsprite and $generate2dsprite on my strike: find the frames the video model tore and have only those painted again.
```

### 畫出來的動作、會轉的東西、八個方向

```text
Use $generate2dsprite on my finished sprite hero.png and let the image model design an attack from key drawings, no video clip: [what happens, from the wind-up to the way back to standing, and what each hand does]. Show me the six key drawings before you go on.
```

```text
Use $generate2dsprite to make [two or three things] that turn, take light and break, in the manner of style.png, as my game sees them from above at a slant. Give me the page where I can turn them and move the lamp.
```

```text
Use $generate2dsprite to make [who, and what one sees of them from behind] for a map seen from above, about [50] pixels tall, standing and walking in eight directions. Show me the design from the front, the side and the back first.
```

### 一個角色，從頭到尾

```text
Use $generate2dsprite to make a master still of a fox ranger for a 2D platformer: orange fur, teal tunic, brown boots, side view facing right. Show me three takes.
```

```text
Use $video2dsprite to turn the approved fox master into idle, run, attack and hurt, pixel finish in 48x64 cells at 80 ms, and export it for Godot and Aseprite.
```

```text
Use $generate2dsprite and $video2dsprite with the hibit finish: a fox mage master as flat lineless art, then idle, walk, cast and hurt at 80 px, and a falling-star cast FX in her palette (pixelfx if I have it, else the image route).
```

```text
Use $generate2dsprite with the pixel-looks route: ref.png is a sprite whose look I like. Make my own swordsman as a 1x sprite in that look, then a mage and a skeleton knight beside him, and use $video2dsprite for idle, walk and attack sets on the same pixel grid.
```

### Sprite 與特效

```text
Use $generate2dsprite to create a wizard spell bundle with cast, projectile and impact sprites.
```

```text
Use $video2dsprite with my existing side-view hero PNG as the master. Make a run loop and an attack, and report the routes and QC numbers.
```

### 地圖

```text
Use $generate2dmap to create a small top-down village with a pond, roads to three exits, collision and a walkable HTML preview, then export it to Tiled.
```

```text
Use $generate2dmap to create an HD-2D battle plate for a harbour at night with lantern lights and moving water.
```

<details>
<summary>Showcase prototype 用過的整個遊戲 prompt</summary>

```text
use $generate2dsprite to create a 2D side-scrolling action game. It should include attack mechanics, map elements, and all the essential features. I would like you to design it, and all the necessary assets should be created using this skill. It needs to be an actually playable game, with a cyberpunk story setting.
```

```text
Use $generate2dsprite to create a 2D monster-collecting RPG. You only need to build one scene for now. It must include a starter monster selection mechanic, a battle screen, and all basic gameplay functions. I would like you to design all the elements and the story, and you can also decide which game engine to use. Use this skill to create any assets you need. The story should be set in the Sengoku period.
```

</details>

## 注意事項與限制

- 腳本不是創意大腦，數字型 QA 也從不單獨核准解剖結構或動作：agent 會看 review sheet，原畫由你核准。
- 圖生影片模型在快速擺動的四肢與跳躍上會漂移。跑步與跳躍通常需要重拍；把關與修正條款就是為此存在，實機紀錄裡寫了實際花了幾次。
- 已證明與未證明的事項見 [docs/known-limitations.md](./docs/known-limitations.md)；實機結果見 [docs/validation-2026-10-06.md](./docs/validation-2026-10-06.md)，1.1 的新做法見 [docs/validation-2026-12-27.md](./docs/validation-2026-12-27.md)。
- 引擎與編輯器的匯入，目前只試過 Godot 4 的 SpriteFrames，而且沒有開視窗（見 [引擎匯出](#引擎匯出)）。
- HD-2D 戰鬥、橫向捲軸關卡和會動的俯視地圖做出來的是網頁，不是引擎專案；目前只在一台 Windows 電腦的 Chrome 和 Edge 上試過（見[需要什麼](#需要什麼)）。
- pixel looks：圖生影片是 720p，約 80x110、動作幅度大的 sprite 在影片裡每個 sprite 像素只有 4 px，暗部的色階比較容易跳動。限制寫在 [references/pixel-looks.md](./skills/generate2dsprite/references/pixel-looks.md)。

## 生成素材與授權

下方的 MIT 授權涵蓋本 repository 的程式碼與文件，不涵蓋你用它生成的東西。圖片或影片模型產生的圖與影片，受該供應商條款約束；程式繪圖則來自你或你的 agent 寫的 spec。請勿描摹或用 prompt 生成你不擁有的角色或真人。商業專案請使用你掌握權利的原創角色或 IP，並確認各供應商的條款。

## 第三方致謝

選用的像素特效路徑（`skills/generate2dsprite/scripts/fx_pixelfx.py`，hibit 風格的 A 路徑，能裝的話我們推薦使用）會執行 Patch 製作的 [pixelfx](https://github.com/patch-gg/pixelfx)。hibit 展示素材裡的 pixelfx 特效出處見 [src/hibit/CREDITS-pixelfx.txt](./src/hibit/CREDITS-pixelfx.txt)。pixelfx 是獨立的 MIT 授權專案，需自行 clone，本 repository 並未內含。pixelfx 本身另外致謝 Hugo Duprez 的 Sprite Fusion 像素特效（MIT）與 rehan-remade 的 Hollow Crown（MIT）。每次 render 都會寫出附 pixelfx 授權與聲明的 `CREDITS.txt`：請和 frames 一起保留，並在遊戲中標示 pixelfx。詳見 [THIRD_PARTY_NOTICES.md](./THIRD_PARTY_NOTICES.md)。

## Repository 結構

```text
agent-sprite-forge/
  .claude-plugin/        plugin.json, marketplace.json (Claude Code)
  skills/
    generate2dsprite/    SKILL.md, agents/openai.yaml, references/, scripts/
    video2dsprite/
    generate2dmap/
    generate2dmedia/
    codeart2d/           examples/ with every spec shown above
  shared/                canonical shared modules and JSON schemas (vendored into skills)
  tools/                 install_skills.py, vendor_sync.py, check_links.py
  tests/                 pytest and node suites, fixtures with provenance
  docs/                  validation records, known limitations, audit
  src/                   README media (src/motion: the moves and things of 1.1; src/playable: the three games; src/v040: the 0.4 showcase; src/hibit: the hibit showcase; src/pixel-looks: the pixel-looks showcase)
  CHANGELOG.md
```

## Star History

<a href="https://www.star-history.com/?repos=0x0funky%2Fagent-sprite-forge&type=date&legend=top-left">
 <picture>
   <source media="(prefers-color-scheme: dark)" srcset="https://api.star-history.com/chart?repos=0x0funky/agent-sprite-forge&type=date&theme=dark&legend=top-left" />
   <source media="(prefers-color-scheme: light)" srcset="https://api.star-history.com/chart?repos=0x0funky/agent-sprite-forge&type=date&legend=top-left" />
   <img alt="Star History Chart" src="https://api.star-history.com/chart?repos=0x0funky/agent-sprite-forge&type=date&legend=top-left" />
 </picture>
</a>

## 授權

MIT，見 [LICENSE](./LICENSE)。

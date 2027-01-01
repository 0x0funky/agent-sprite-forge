# 從一個角色，到能玩的遊戲

[README](../../README.zh-TW.md) · [English](../playable-games.md) | 繁體中文

ASF 以前給你的是零件：sprite、地圖、循環動畫。現在你的 agent 還會做三種完整的東西：**HD-2D Boss 戰**、**有真深度的橫向捲軸關卡**，以及**會動的俯視地圖**。成品是一個 HTML 檔，用瀏覽器打開就能玩；要 PO 的影片也從同一頁直接錄下來。下面三個遊戲是我們自己做的，讓你看看這條路能走到哪裡；工具就是從它們整理出來的。

<p align="center">
  <a href="https://github.com/0x0funky/agent-sprite-forge/releases/tag/v1.0.0"><img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/film-poster-zh.webp" alt="影片的最後一張：夜晚神社前金色的 1.0，兩旁是石燈籠巨人、長著樹的熊、三個遊戲的主角和機器人鐵匠" width="820" /></a>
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
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/nine-tails.webp" alt="狐狸女劍士召喚出全身是火的巨大九尾狐，衝過石頭巨人，把它擊倒" width="410" />
      <br />
      <strong>大招收尾</strong>
      <br />
      <sub>大動作的每個姿勢都單獨畫一張，依據是影片裡真正撐起動作的那幾格。</sub>
    </td>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/library.webp" alt="夕陽下的沙漠圖書館廢墟裡，狐火炸開巨大甲蟲背上的書櫃門" width="410" />
      <br />
      <strong>第二場戰鬥：沙漠裡的圖書館</strong>
      <br />
      <sub>用同一套工具做的，不到三小時。火把甲蟲背上的書櫃炸開，露出牠的心臟。</sub>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/rooftops.webp" alt="信差撐開雨傘，在滿月前滑翔過漆黑的水面，落在屋頂上，砍向燈籠鬼" width="410" />
      <br />
      <strong>越過水面</strong>
      <br />
      <sub>跑、跳、撐傘滑翔。城鎮、山丘、月亮和雲各有自己的遠近。</sub>
    </td>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/boss.webp" alt="信差在老城門前的碼頭上對戰巨大的鮟鱇魚；魚咬上雨傘時迸出一陣光" width="410" />
      <br />
      <strong>街道盡頭的 Boss</strong>
      <br />
      <sub>牠的釣燈照亮碼頭；每次咬下來之前都有夠長的預備動作，看得出來、來得及躲。</sub>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/painter-grass.webp" alt="小畫師在長草裡追水獺，草往兩旁讓開；旁邊有乾草捲、羽扇豆，還有一棵卡著風箏的樹" width="410" />
      <br />
      <strong>鑽進長草</strong>
      <br />
      <sub>每一叢草都從自己的根彎，跟著風，也讓開走過的人。</sub>
    </td>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/painter-home.webp" alt="夜裡的村子：窗戶和路燈亮著，大家圍在井邊，瀑布在黑暗裡落下" width="410" />
      <br />
      <strong>同一個村子的夜晚</strong>
      <br />
      <sub>同一張地圖換一種光：太陽變成微弱的藍色天光，其他交給燈。</sub>
    </td>
  </tr>
</table>

## 做出來的是你的世界，不是我們的

上面的遊戲不是範本。ASF 沒有自己的畫風：指南裡沒有可以照抄的顏色和句子，只有要由你回答的問題；工具的起點是普通的白天、白光。所以 agent 做的第一件事，是把你遊戲裡的一個小地方，用三、四種差很遠的畫法各畫一張。你挑一種，之後每一張圖都跟著它走。

<table>
  <tr>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/yours-manner-poster.webp" alt="船屋和吊臂用柔和的灰調畫成，沒有描邊，奔跑的人穿番紅花色外套" width="410" />
      <br />
      <strong>廣告顏料</strong>
    </td>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/yours-manner-linocut.webp" alt="同一個地方變成版畫：黑色的接縫、刻痕、留白當雪，只有一件橘色外套" width="410" />
      <br />
      <strong>三色木刻版畫</strong>
      <br />
      <sub>最後選的是這個</sub>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/yours-manner-toy.webp" alt="同一個地方變成鈷藍底上的胖胖木頭玩具" width="410" />
      <br />
      <strong>上色的木頭玩具</strong>
    </td>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/yours-manner-wool.webp" alt="同一個地方用一排排毛線繡成" width="410" />
      <br />
      <strong>毛線刺繡</strong>
    </td>
  </tr>
</table>

真的不會都一樣嗎？我們找了三個全新的 agent，每個只給一個簡短的要求和這些指南，過程沒有人幫忙：

<table>
  <tr>
    <td align="center" width="33%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/yours-desert.webp" alt="曬到發白的正午沙漠市集：穿石榴紅長袍、頭上停著白鴿的女孩，走過漂著西瓜的水渠、駱駝和西瓜攤" width="270" />
      <br />
      <strong>「正午的沙漠市集」</strong>
      <br />
      <sub>22 張圖，36 分鐘</sub>
    </td>
    <td align="center" width="33%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/yours-snow.webp" alt="像木刻版畫的雪中港口：穿橘色外套的女孩跑過翻過來當房子的舊船、凍在冰塊裡的燈和吊臂" width="270" />
      <br />
      <strong>「雪中的港口」</strong>
      <br />
      <sub>26 張圖，35 分鐘</sub>
    </td>
    <td align="center" width="33%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/yours-sea.webp" alt="深藍綠色的海底城市：背著朱紅浮球的小潛水員，走在白灰房子、被海流推動的風車和沙地的水光之間" width="270" />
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
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/yours-islands.webp" alt="十二張小圖排成三列。第一列：海鳥的島，木板小屋上蓋著厚厚的乾海草；第二列：整座用屋瓦蓋的島，有一座沒蓋完的橋；第三列：用拆船鐵板蓋的墓園島。同一列的四張是同一個地方的四種畫法" width="820" />
</p>

還是有一樣的地方：風、水和燈在每個專案裡都是同一套程式，畫也來自同一個生圖模型。每個 agent 收到什麼要求、做了什麼、挑出工具哪些毛病（都已修好），記在[這裡](../worlds-2026-12-24.md)。

## 從一張平面圖，到可以走進去的地圖

<table>
  <tr>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/map-plan.png" alt="用五種純色畫的地圖：小路、廣場、崖壁、菜圃，小溪是純藍色" width="410" />
      <br />
      <strong>1. 平面圖，由 agent 畫</strong>
    </td>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/map-ground.webp" alt="同一張地圖畫成地面：草地、泥土路、石板廣場、崖壁，小溪還是藍色" width="410" />
      <br />
      <strong>2. 照著它畫出地面</strong>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/map-things.webp" alt="洋紅色底上的十八樣小東西：木桶、木箱、籃子、花盆、蜂箱、鳥屋、稻草人" width="410" />
      <br />
      <strong>3. 站在上面的東西，一樣一樣畫</strong>
    </td>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/map-in-the-game.webp" alt="遊戲畫面：小畫師走過木橋，橋下的水在流，陽光穿過樹落在小路上" width="410" />
      <br />
      <strong>4. 在遊戲裡</strong>
    </td>
  </tr>
</table>

平面圖不花錢，所以 agent 會先改到路線對了才開始畫。接著生圖模型一塊一塊畫出地面，站著的、長著的東西都單獨畫。`top_down.py` 把它們全部讀成真正的像素格，組成地圖，指出哪些地方走不到，再做成網頁；這條路不需要 Blender。同一張地圖也能匯出成 Tiled、Godot、LDtk 用的資料，只是那邊沒有風和光。

## 一張畫，變出真的深度

<table>
  <tr>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/front-painting.png" alt="燈籠店的正面，光線均勻，畫在洋紅色底上" width="410" />
      <br />
      <strong>1. 房子的正面，用均勻的光線畫</strong>
    </td>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/front-depth.png" alt="同一間店的灰階圖：燈籠和屋簷邊緣接近白色，後面的房間接近黑色" width="410" />
      <br />
      <strong>2. 它的深度：越亮越靠近你</strong>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/front-light.png" alt="同一張圖，全黑，只留下窗格和燈籠" width="410" />
      <br />
      <strong>3. 只留下會發光的地方</strong>
    </td>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/front-in-the-game.webp" alt="遊戲裡夜晚的燈籠店：燈籠在昏暗的店面前發光，照在濕木板上，下著雨，前面擺著木箱和一缸雨傘" width="410" />
      <br />
      <strong>4. 在遊戲裡</strong>
    </td>
  </tr>
</table>

三張都由同一個生圖模型畫，而且完全對得上，所以不用手動建模。`side_view.py` 照這些深度把畫切成真正的像素格，Blender 把整條街的光算一次，遊玩時網頁只要把結果組起來（在我們的電腦上，1920x1080 每張 1.0 到 1.4 毫秒）。HD-2D 舞台的牆也是用同樣的方法得到深度。

## 攻擊動作不再破圖

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/strike-torn.png" alt="雨傘攻擊的四格，上下兩排。上排臉糊掉、大衣爛成一塊塊褐色、多出白色弧線；下排是同樣的四個瞬間，完整乾淨" width="820" />
  <br />
  <em>同一個攻擊的四格。上排是影片模型給的：臉糊掉、包包融掉、多出沒人要的白色弧線。下排是同樣的瞬間，重畫之後讀回 sprite 自己的像素格。</em>
</p>

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/strike.webp" alt="整個攻擊左右對照：左邊只用影片，右邊修好了" width="640" />
  <br />
  <em>整個攻擊，半速播放：左邊只用影片，右邊修好了。另外八格就是影片原本的。</em>
</p>

`pixel_motion.py` 會自己標出破掉的格子，並寫好要交給生圖模型的指示；這個攻擊用了四張圖。現在這是一般像素角色的預設做法。目前只在攻擊動作上試過，走路和待機還沒有。

## 需要什麼

| | |
|---|---|
| 你需要 | 一條生圖路徑、一條做動作用的影片路徑、Chrome 或 Edge；戰鬥和橫向捲軸另外需要 [Blender](https://www.blender.org/download/) 4.2 以上（免費）。沒有 Blender，這兩種就跟以前一樣用平的背景圖或平的分層；俯視地圖不需要它 |
| 你會拿到 | 一個 14 到 21 MB 的 HTML 檔，加上一支影片。它是網頁，不是 Godot 或 Unity 專案：圖可以搬過去，俯視地圖能以資料搬過去，光影和風還不行 |
| 時間 | 港口街景加 Boss，從第一個點子到影片：約 2 小時、136 張圖、19 支影片。圖書館那場：不到 3 小時。小畫師，四張地圖加上四分半鐘的故事：4 小時 20 分、112 張圖、15 支影片。另一個全新的 agent 只看指南：第三條街（秋天的山村，沒有 Boss），29 分鐘、12 張圖 |
| 花費 | 沒有 API 費用，用的是我們自己的 Codex 和 Grok 訂閱 |
| 誰做了什麼 | Claude Opus 5.6：設計、舞台、光影、遊戲和音效。Codex CLI 背後的生圖模型：所有的畫。Grok：動作所依據的影片。GPT-6.3 Astra：三個遊戲的配樂和小畫師的音效，ASF 本身不做這些 |
| 工具怎麼來的 | 石燈籠巨人、信差和小畫師是先用各自的腳本做出來的，工具再從裡面整理出來。圖書館那場接著就用這些工具做，港口街景和小畫師的村子也用工具重做過一次。敵人、Boss、對話和故事是每個遊戲自己的腳本：ASF 做的是場景、光和動態 |
| 在哪裡試過 | 一台 Windows 電腦（RTX 4090），Chrome 和 Edge，agent 是 Claude Opus 5.6。還沒用別的模型試過，也沒在真的手機、Safari、Firefox、macOS 或 Linux 上試過 |

過程中 agent 會停下來三次，拿圖給你看：這個世界的樣子、真正做出來的一角、一支短片。可以直接拿來用的 prompt 在[可以玩的遊戲](./prompts.md#可以玩的遊戲)。指南（英文）：[HD-2D 戰鬥](../../skills/generate2dmap/references/hd2d-battle.md)、[橫向捲軸](../../skills/generate2dmap/references/side-view.md)、[俯視地圖](../../skills/generate2dmap/references/top-down.md)、[找出自己的樣子](../../skills/generate2dmap/references/own-look.md)、[遊戲頁面、規則與聲音](../../skills/generate2dmap/references/hd2d-game.md)、[戰鬥角色](../../skills/generate2dsprite/references/battle-figures.md)、[破掉的格子](../../skills/generate2dsprite/references/pixel-looks.md)。

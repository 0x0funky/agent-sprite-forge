# 用說的做動作、會轉的東西、八個方向

[README](../../README.zh-TW.md) · [English](../moves-things-directions.md) | 繁體中文

以前角色的每個動作都從一支影片開始。現在可以讓**生圖模型自己設計動作**：你說會發生什麼事，它先畫幾個關鍵姿勢，再補上中間的畫，工具把這些全部變成你的 sprite 自己的大小、顏色和像素。不用影片，也不用骨架。另外有兩種東西光靠畫做不好，現在各有自己的工具：**會轉、會受光、會散架的推車、水井或寶箱**，以及**能走八個方向的小角色**。

<table>
  <tr>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/motion/lion.webp" alt="一隻長了青苔、戴紅項圈和金鈴鐺的石獅，黃昏時走進神社的院子，抬起前腳用力踏下，揚起塵土" width="410" />
      <br />
      <strong>四條腿，永遠是那四條</strong>
      <br />
      <sub>畫走路的時候，每條腿各塗一種記號色，畫完再換回原本的顏色，所以近的腿和遠的腿不會換來換去。</sub>
    </td>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/motion/fox.webp" alt="白髮狐耳的女劍士在滿月下的竹林棧道上蹲低、躍起、揮刀劈下；接著同一個跳劈再慢慢放一次" width="410" />
      <br />
      <strong>13 張畫的跳劈</strong>
      <br />
      <sub>先看遊戲裡的速度，再看慢四倍的。畫的時候手先戴上彩色手套，之後每隻手再放大重畫一次。</sub>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/motion/things.webp" alt="條紋棚子的小吃推車和紅屋頂的水井在石板廣場上旋轉，一盞燈繞著它們走；兩樣東西都散成碎片，又合起來" width="410" />
      <br />
      <strong>會轉、會受光、會散架</strong>
      <br />
      <sub>兩樣東西只用了一張圖。每一個角度、光影和碎片都從形狀算出來。</sub>
    </td>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/motion/ways.webp" alt="同一個戴紅頭巾的小鐵匠圍成一圈，同時往八個方向走，一盞燈在中間繞" width="410" />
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
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/motion/map.webp" alt="小鐵匠在海底小鎮裡上下左右斜著走，旁邊是刷了石灰的房子和裝著發光海水的燈" width="640" />
  <br />
  <em>把小鐵匠放進 v1.0 時另一個 agent 做的海底小鎮，地圖檔只要改一行。</em>
</p>

## 一個動作是怎麼畫出來的

<table>
  <tr>
    <td align="center" width="33%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/motion/move-1.webp" alt="綠底上的一張圖：狐狸女劍士從蹲低到落地的六個姿勢，袖子一藍一黃，手套一紫一青" width="270" />
      <br />
      <strong>1. 照文字畫出六個關鍵姿勢</strong>
      <br />
      <sub>生圖模型看著做好的 sprite，讀你寫的動作。手套和袖子塗上記號色，兩隻手就不會搞混。</sub>
    </td>
    <td align="center" width="33%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/motion/move-2.webp" alt="同樣六個姿勢再畫一次，比較大，像素方正乾淨" width="270" />
      <br />
      <strong>2. 同樣六張，畫在 sprite 自己的格子上</strong>
      <br />
      <sub>工具先調到正確的大小，生圖模型再畫乾淨。</sub>
    </td>
    <td align="center" width="33%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/motion/move-3.webp" alt="二十四個小窗格，每格一隻手，大多握著刀柄" width="270" />
      <br />
      <strong>3. 每隻手放大，再畫一次</strong>
      <br />
      <sub>手套變成真的握住東西的手。</sub>
    </td>
  </tr>
</table>

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/motion/move-4.webp" alt="完成的跳劈共十三張：站著、蹲低、起跳、在半空把刀舉過頭、劈下、低身落地、再站起來；衣服也變回紅色" width="820" />
  <br />
  <em><strong>4. 完成：13 張畫。</strong> 工具把記號色換回原本的顏色、讓腳踩在地上，也排好每張停多久。</em>
</p>

agent 會把每張畫放大來看，有問題的只重畫那一張。工具負責量眼睛容易漏掉的：腳有沒有滑、角色是不是大了 15%、是不是多出一隻手。

## 會呼吸的待機

v1.2 的新功能。角色站著等的時間，比做任何動作都長。以前的待機是整個人上下一格，或是用影片裡的布料：圍巾在飄，身體卻不動。現在由生圖模型畫一次深呼吸，膝蓋、腰、胸口、肩膀、手臂都會動。工具再把做好的頭和腳放回去，所以每一張的臉都是同樣的格子；垂下來的東西慢半拍跟上。石頭巨像則是每一塊石頭都保留原樣，生圖模型只負責告訴我們每一塊往哪裡走。

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/motion/idle.webp" alt="同一隻戴木面具、鬃毛著火的灰狼，在夜裡的雪路上站了兩次：左邊只有火在動，右邊整個身體都在呼吸，偶爾用前爪刨地" width="768" />
  <br />
  <em>左邊是以前，只有火在動。右邊是現在。四張圖，全部照文字畫。</em>
</p>

下半身有多少地方會動（同一支工具量的，`living_idle.py measure`）：

| | 以前 | 現在 | 圖 |
|---|---|---|---|
| 女戰士，101 格高 | 100 格裡 0 格 | 82 | 11 張，其中 3 張沒用上 |
| 石頭巨像，190 格高 | 12 | 80 | 16 張，其中 3 張沒用上 |
| 四隻腳的狼，78 格高 | 0 | 87 | 4 張 |

適合玩家會看好幾分鐘的角色：主角、夥伴、Boss。小角色和成群的路人，用原本不花圖的呼吸就夠了。換一套衣服、換一把武器、受了傷，都要另外畫。說明：[站著也活著的角色](../../skills/generate2dsprite/references/living-idle.md)（英文）。

## 一個東西是怎麼做出來的

<table>
  <tr>
    <td align="center" width="33%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/motion/thing-1.webp" alt="推車和水井的素面形狀：正面、側面和上面" width="270" />
      <br />
      <strong>1. 形狀由 agent 搭出來</strong>
      <br />
      <sub>都是簡單的立體：推車 22 個，水井 8 個。</sub>
    </td>
    <td align="center" width="33%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/motion/thing-2.webp" alt="同樣幾個角度畫好的樣子：木板、鐵釘、條紋棚子、屋瓦、長青苔的石頭、銅壺" width="270" />
      <br />
      <strong>2. 生圖模型畫上一張</strong>
      <br />
      <sub>木板、條紋和青苔都是它畫的。</sub>
    </td>
    <td align="center" width="33%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/motion/thing-3.webp" alt="完成的推車和水井，各從四個方向看" width="270" />
      <br />
      <strong>3. 想看哪一面都行</strong>
      <br />
      <sub>每一格都知道自己朝哪個方向，所以一盞燈就照得到全部。</sub>
    </td>
  </tr>
</table>

八個方向的角色也是同樣的做法：先搭一個有關節的簡單身體，請生圖模型畫站著和走路的樣子，再照身體的部位一格一格讀回來。

## 新做法需要什麼

- **你需要**：一條生圖路徑，我們用的是 Codex CLI（訂閱）。不用影片路徑，也不用 Blender。
- **圖和時間**：石獅，走路加踏地：17 張。跳劈：13 張，成品用了其中 7 張。推車加水井：3 張。小鐵匠：7 張。丟掉的和試畫的都算進去了。每張大約畫一分鐘。
- **你會拿到**：一張張的畫，時間和事件寫在跟影片做法一樣的 `clips.json`，所以後面全部照舊：檢查頁、Aseprite、Godot（這樣做出來的五組實際在 Godot 4.5.1 讀進去過）、網頁遊戲、v1.0 的可玩頁面。會轉的東西和八方向角色還附法線貼圖。
- **沒有變的**：要一整套動作，預設還是一個動作一支影片；只有 Grok 的人也請用影片：我們試過，它不會照著形狀圖畫。Pixel looks、hibit 和 HD 都照舊。
- **會出什麼錯**：生圖模型會走樣：第一版關鍵姿勢的腿比 sprite 長，有一張多了一隻手，有一排整個畫小了。大小、格線和滑步，工具會講；手和臉要自己看。[所有數字](../validation-2026-12-27.md)、[限制](../known-limitations.md)（英文）。
- **不是我們發明的**：先畫關鍵姿勢再補中間，跟動畫一樣老；把東西切成一片片疊起來是老技巧；拿擺好姿勢的人偶給生圖模型照著畫也是常見做法（[說明](../../THIRD_PARTY_NOTICES.md)）。這裡的程式、文字和角色都是我們自己做的。
- **在哪裡試過**：一台 Windows 電腦，agent 是 Claude Opus 5.6。之後找了九個新的 agent，只給說明書：三個 Claude Sonnet 5.6 做出廚師、養蜂人、小船加信箱，另外六個做的是[機器人、女巫、大砲和太空人](./which-ai.md#同一台機器人)。他們卡住的地方都改過了。

可以直接拿來用的 prompt 在[畫出來的動作、會轉的東西、八個方向](./prompts.md#畫出來的動作會轉的東西八個方向)。指南（英文）：[畫出來的動作](../../skills/generate2dsprite/references/painted-motion.md)、[會呼吸的待機](../../skills/generate2dsprite/references/living-idle.md)、[會轉的東西](../../skills/generate2dsprite/references/turning-things.md)、[八個方向](../../skills/generate2dsprite/references/eight-directions.md)。順手修好的小毛病寫在[更新紀錄](../../CHANGELOG.md)。

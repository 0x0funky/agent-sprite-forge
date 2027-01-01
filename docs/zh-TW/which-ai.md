# 你有哪一家 AI？

[README](../../README.zh-TW.md) · [English](../which-ai.md) | 繁體中文

ASF 是一套說明書加工具。做一個角色，要有人指揮（規劃、挑選、檢查、修補），也要有人畫。有的訂閱兩樣都有，有的只有一樣。所以我們把同樣的工作交給幾個只拿到說明書的 agent，看它們各自做出什麼。

| 你有的 AI | 它會 | 其他的要靠 |
|---|---|---|
| **Codex** | 指揮和畫圖：原畫、像素小人的動作、會轉的東西、八方向小人、地圖 | 它在這裡沒有影片模型可用。HD 角色的動作要靠影片：再配 Grok 或一把 xAI key。 |
| **Grok** | 指揮、畫圖、拍影片：原畫、地圖、用影片做的動作 | 會轉的東西和八方向小人，請 Codex 或 Antigravity 來畫。 |
| **Antigravity** | 指揮和畫圖 | 一樣沒有影片模型可用。先看一下你的生圖額度：我們的畫兩張就用完了。 |
| **Claude Code** | 指揮。下面兩個比較裡它花的時間最久，修得也最多 | 它不會畫圖。在同一台電腦登入 Codex、Grok 或 Antigravity，或設定一把 [API key](./routes-and-keys.md#設定-api-key)。 |

▶ [看這支比較影片](https://github.com/0x0funky/agent-sprite-forge/releases/tag/v1.1.2)（66 秒，有聲音）

## 同一個格鬥家

一張做好的 sprite，51 x 90 像素；一個需求：飛踢和跑步。

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/which-ai/fighters.webp" alt="綁著青綠色長辮子的格鬥家躍起，把稻草樁踢成兩截，同一招四個版本：Codex、Grok、Claude 加 Codex、Claude 加 Codex 加 Grok；先是遊戲速度，再慢慢放一次" width="820" />
  <br />
  <sub>先是遊戲速度，再慢慢放一次。舞台、木樁、燈光、打擊特效、慢動作是我們加的。</sub>
</p>

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/which-ai/run-and-kick.webp" alt="四種組合的跑步和飛踢，並排站在素色地面上" width="820" />
  <br />
  <sub>Agent 交出來的跑步和飛踢，原樣，遊戲速度。</sub>
</p>

| | 用了 | 整趟時間 | 飛踢 | 跑步 |
|---|---|---|---|---|
| **Codex** | 6 張圖 | 13 分鐘 | 16 格，0.93 秒 | 12 格，0.53 秒 |
| **Grok** | 3 段影片，其中 1 段沒用上 | 22 分鐘 | 8 格，0.72 秒 | 6 格，0.50 秒 |
| **Claude Code + Codex** | 12 張圖，其中 1 張不要 | 101 分鐘 | 13 格，0.98 秒 | 12 格，0.60 秒 |
| **Claude Code + Codex + Grok** | 13 張圖加 2 段影片 | 65 分鐘 | 16 格，1.12 秒 | 10 格，0.50 秒 |

誰做了什麼、agent 自己修了什麼、還有什麼缺點：

- **Codex**（GPT-6.3 Astra）自己指揮、自己畫。它換回 sprite 原本的眼睛、把遠側的腿調暗、挪了幾隻鞋的位置；落地和跨步各有一格是用兩張圖拼的。*缺點：* 落地有一格辮子尾巴被切掉；腰帶轉得太突然。
- **Grok**（Grok 4.7）自己指揮，用它的影片模型做動作，沒有修任何東西。*缺點：* 格數少，所以沒那麼順；在空中時拳頭擠在臉前面。
- **Claude Code + Codex**：Claude Opus 5.6 指揮，Codex 畫。每一格都換回 sprite 原本的頭，修了外框線、幾條腿的長度、辮子的彎度。*缺點：* 飛踢的第一步和最後一步，近側前臂會跳一下。
- **Claude Code + Codex + Grok**：Claude Opus 5.6 指揮，Codex 照 Grok 影片裡的動作畫。每一格都換回 sprite 原本的臉，修了外框線、辮子、幾隻腳。*缺點：* 落下時手肘外開；跑步有兩格，一隻手或一條腿幾乎被擋住。

## 我們推薦的組合怎麼運作

Claude Code 指揮，Grok 示範動作，Codex 畫圖。拿跑步的其中一格來看，從影片到遊戲：

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/which-ai/how-best.webp" alt="同一個跑步姿勢的四個階段：影片裡的一格，粉紅底、邊緣破碎；照 sprite 的點數做的草稿，一條腿紫色、一條腿粉紅色；畫乾淨的版本；最後是角色原本顏色、站在地上的成品" width="820" />
</p>

1. **Grok 用做好的 sprite 拍一段影片。** 影片知道身體怎麼動，但動得快的瞬間會糊掉、破掉。
2. **Claude 挑出要用的瞬間**，把每一格變成跟 sprite 一樣點數的草稿。一條腿染紫色，另一條染粉紅色，這樣就不會搞混。
3. **Codex 把草稿重新畫乾淨**，一張圖畫兩格。
4. **Claude 組起來：** 換回角色原本的顏色，每一格都放回 sprite 原本的臉，腳踩在地上，再決定每一格停多久。

成品裡沒有任何一個點是從影片來的。跑步的草稿全部來自影片；飛踢的草稿一半來自影片，一半來自 Codex 先畫好的六個關鍵姿勢。

我們最喜歡這一組，因為動作最長，辮子和腰帶也會跟著甩完。主角值得這樣做，其他角色用一家訂閱就夠了。

**想用這個組合**：在同一台電腦登入 Codex 和 Grok 的 CLI，然後在 Claude Code 裡說：

```text
Use $video2dsprite and $generate2dsprite on my finished sprite hero.png: [the move, from the
wind-up to the way back to standing]. Take the movement from a Grok clip, then have Codex paint
every drawing clean on the sprite's own dots. Show me the frames you chose before you paint.
```

給 agent 看的說明書（英文）：[the movement from a clip, every drawing painted](../../skills/generate2dsprite/references/painted-motion.md#7-the-movement-from-a-clip-every-drawing-painted)。

## 只給一句話

這次不給 sprite，只給一句話：*"A stout otter lumberjack in a checked shirt with a big axe, true pixel art for a side-view action game: standing and breathing, and one heavy blow with the axe."* Codex 和 Grok 各自從頭做到尾。

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/which-ai/otters.webp" alt="兩隻穿格子襯衫的水獺伐木工用斧頭劈開木頭：Codex 做的比較壯、戴黃帽子，Grok 做的比較瘦、沒戴帽子" width="820" />
</p>

- **Codex，13 分鐘**：水獺 85 x 70 像素，用了 2 張圖；揮斧 12 格，1.08 秒，用了 3 張圖。*缺點：* 舉到最高時遠側的手看起來拉長了，手套遮住眼睛。
- **Grok，30 分鐘**：水獺 65 x 69 像素，用了 6 張圖；揮斧 9 格，0.88 秒，用了 1 段影片。*缺點：* 揮下和落地之間少了一格；收招就是把出招倒著放。

兩隻的呼吸都是 2 格，由工具從角色圖做出來。

## 同一台機器人

雙手重重一鎚，用的是同一張 71 x 68 像素的 sprite。

<table>
  <tr>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/motion/robot-1.webp" alt="生鏽的機器人雙手舉起大鎚，重重敲在地上" width="400" />
      <br />
      <strong>Claude Code 指揮，Codex 畫</strong>
      <br />
      <sub>17 格，10 張圖，64 分鐘。動作最大；大部分時間花在修圖。</sub>
    </td>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/motion/robot-2.webp" alt="生鏽的機器人雙手舉起大鎚，重重敲在地上" width="400" />
      <br />
      <strong>只用 Codex</strong>
      <br />
      <sub>10 格，4 張圖，8 分鐘。很乾淨；兩隻腳一直站在原地。</sub>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/motion/robot-3.webp" alt="生鏽的機器人雙手舉起大鎚，重重敲在地上" width="400" />
      <br />
      <strong>只用 Antigravity</strong>
      <br />
      <sub>8 格，2 張圖，23 分鐘。之後生圖額度用完，所以關鍵姿勢之間沒有中間格。</sub>
    </td>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/which-ai/robot-grok.webp" alt="生鏽的機器人把大鎚往後甩過頭頂，再敲在腳前的地上" width="400" />
      <br />
      <strong>只用 Grok</strong>
      <br />
      <sub>6 格，1 段影片，20 分鐘。又快又清楚；舉起來的手臂偏長、偏暗。</sub>
    </td>
  </tr>
</table>

## 只用 Codex，做完三種新做法

動作、會轉的東西、八個方向，是 [v1.1 的新做法](./moves-things-directions.md)。另外三個 agent，都只有 Codex，拿到做好的設計，各做一種，各試一次。

<table>
  <tr>
    <td align="center" width="33%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/motion/codex-1.webp" alt="女巫把掃帚往後甩過帽子，向前跨一大步，往右邊遠處打下去" width="270" />
      <br />
      <strong>女巫和掃帚</strong>
      <br />
      <sub>13 格，5 張圖，11 分鐘。收招時掃帚短了一點。</sub>
    </td>
    <td align="center" width="33%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/motion/codex-2.webp" alt="有黃銅箍的船用大砲轉一圈，炸成碎片，再合回來" width="270" />
      <br />
      <strong>船用大砲</strong>
      <br />
      <sub>一張圖做出 32 個角度和 16 塊碎片，6 分鐘。砲管上留著幾個黑點。</sub>
    </td>
    <td align="center" width="33%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/motion/codex-3.webp" alt="橘色面罩的太空人排成兩排共八個，同時往八個方向走" width="270" />
      <br />
      <strong>太空人</strong>
      <br />
      <sub>八個方向的站和走，6 張圖，8 分鐘。頭盔的反光會換邊。</sub>
    </td>
  </tr>
</table>

## 我們怎麼試的

- **每一組只做一次。** 再做一次結果會不一樣，所以這是「各自做得到什麼」，不是排名。
- **都是全新的 agent。** 每一個手上只有說明書、那張 sprite 或那句話，加上一個需求；兩個 Claude agent 另外知道旁邊有哪個模型可以畫圖、哪個可以拍影片。時間是整趟，連最後寫報告也算進去。
- **規則都一樣：** 一個動作最多十張圖、三段影片，不用付費 API，只用訂閱裡有的東西。
- **時間和地點：** 2026-12-27，一台 Windows 電腦，Codex CLI 0.179（GPT-6.3 Astra）、Grok CLI 1.0.104（Grok 4.7）、Antigravity CLI 1.6.4（Gemini 4 Neon）、Claude Code 用 Claude Opus 5.6。
- **說明書的版本：** 格鬥家、水獺、Grok 的機器人用 v1.1.1；其他用發布前的 v1.1.0。Agent 卡住的地方，很多都已經補進說明書。
- **還沒試過：** Antigravity 做格鬥家、這個比較裡的 HD 角色、更長的整套動作。

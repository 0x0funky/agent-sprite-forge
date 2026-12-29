# Agent Sprite Forge

Ngôn ngữ: [English](./README.md) | [繁體中文](./README.zh-TW.md) | [简体中文](./README.zh-CN.md) | [日本語](./README.ja.md) | [한국어](./README.ko.md) | [Tiếng Việt](./README.vi.md)

<p align="center">
  <img src="./src/banner.png" alt="Agent Sprite Forge banner" width="900" />
</p>

<p align="center">
  <a href="https://trendshift.io/repositories/42911?utm_source=repository-badge&amp;utm_medium=badge&amp;utm_campaign=badge-repository-42911" target="_blank" rel="noopener noreferrer"><img src="https://trendshift.io/api/badge/repositories/42911" alt="0x0funky%2Fagent-sprite-forge | Trendshift" width="250" height="55"/></a>
</p>

<p align="center">
  <strong>Các agent skill biến một lời yêu cầu thành đồ họa game 2D: nhân vật, chuyển động, bản đồ, và cả những game chơi được ngay trên trình duyệt.</strong>
  <br />
  Dành cho Claude Code, Codex, Grok và Antigravity. <a href="#một-gói-ai-là-đủ">Một gói AI là đủ</a>, và không cần API key.
</p>

<p align="center">
  <a href="#một-gói-ai-là-đủ">AI nào?</a> ·
  <a href="#bắt-đầu-nhanh">Bắt đầu nhanh</a> ·
  <a href="#làm-được-gì">Làm được gì</a> ·
  <a href="#nói-gì-với-agent">Prompt</a> ·
  <a href="#game-làm-bằng-asf">Game</a> ·
  <a href="#tất-cả-các-trang">Tất cả các trang</a> ·
  <a href="./CHANGELOG.md">Changelog</a>
</p>

<p align="center">
  <img src="./src/playable/giant.webp" alt="Nữ kiếm sĩ cáo phóng ba ngọn lửa cáo vào một gã khổng lồ làm từ đèn lồng đá; cánh tay nó gãy rời cùng cây cột nó cầm, nên nó chuyển sang phun lửa xanh, cô nhảy qua và đánh trả" width="410" />
  <img src="./src/playable/street.webp" alt="Cậu bé giao hàng mặc áo mưa vàng chạy dọc phố cảng trong đêm mưa, dùng ô đánh lũ ếch và một hồn ma đèn lồng, đi ngang quán trà và một cửa hàng có mái hiên sọc" width="410" />
  <br />
  <img src="./src/playable/painter-day.webp" alt="Cô họa sĩ nhỏ đội nón rơm, cầm cây cọ to, băng qua cây cầu gỗ dưới thác nước, vẽ một vệt đường dọc lối mòn trên đồng cỏ và lội qua đám cỏ cao rẽ lối cho cô" width="410" />
  <img src="./src/playable/painter-night.webp" alt="Trong khu rừng tối, cô họa sĩ vẽ ánh sáng dưới chân những bông hoa đèn lồng; hoa nở ra, phát sáng, và màu sắc quanh chúng trở lại" width="410" />
  <br />
  ▶ Phim: <a href="https://github.com/0x0funky/agent-sprite-forge/releases/tag/v1.1.0">có gì mới ở v1.1 (75 giây)</a> · <a href="https://github.com/0x0funky/agent-sprite-forge/releases/tag/v1.1.2">mỗi AI làm được gì (66 giây)</a> · <a href="https://github.com/0x0funky/agent-sprite-forge/releases/tag/v1.0.0">ba game ở trên (1:43)</a>
</p>

<p align="center">
  <strong>Muốn dùng mà không phải cài đặt?</strong> Chúng tôi đang tính làm một bản trên trình duyệt: mô tả một nhân vật, nhận lại nó với đủ mọi chuyển động. <a href="https://asf.suixu.ai/?from=readme-vi"><strong>Bạn có dùng không? 3 câu hỏi →</strong></a>
  <br />
  <strong>Dùng ASF trong sản phẩm của bạn?</strong> Chúng tôi có thể tùy biến và bảo trì nó cho bạn. <a href="https://x.com/0x0funky"><strong>Nhắn cho chúng tôi trên X</strong></a> hoặc viết thư tới <a href="mailto:hello@suixu.ai"><strong>hello@suixu.ai</strong></a>.
</p>

## Một gói AI là đủ

Codex, Grok hay Antigravity đều tự làm một mình được. Claude Code chỉ đạo rất giỏi nhưng không vẽ được, nên cần một trong ba cái kia bên cạnh.

Dưới đây bốn cách kết hợp nhận cùng một sprite đã hoàn thiện và cùng một yêu cầu: một cú đá bay ngang. Thứ duy nhất chúng có để dựa vào là các hướng dẫn của ASF:

<p align="center">
  <img src="./src/which-ai/fighters.webp" alt="Một võ sĩ tóc tết dài màu ngọc lam nhảy lên đá gãy đôi một cột rơm, bốn lần: do Codex làm, do Grok làm, do Claude cùng Codex làm, và do Claude cùng Codex và Grok làm; lần đầu ở tốc độ game, sau đó chậm lại" width="820" />
</p>

| Bạn có | Ai làm gì | Cú đá này và một đoạn chạy mất |
|---|---|---|
| **Codex** | Tự chỉ đạo và tự vẽ. | 6 hình, 13 phút |
| **Grok** | Tự chỉ đạo, mô hình video của nó làm nhân vật chuyển động. | 3 clip, 22 phút |
| **Claude Code + Codex** | Claude chỉ đạo, Codex vẽ. | 12 hình, 101 phút |
| **Claude Code + Codex + Grok**<br />chúng tôi chọn | Một clip Grok cho thấy chuyển động, Codex vẽ từng hình, Claude chỉ đạo và kiểm tra. | 13 hình và 2 clip, 65 phút |
| **Antigravity** | Tự chỉ đạo và tự vẽ. Chúng tôi thử nó với [một nhân vật khác](./docs/which-ai.md#the-same-robot) (tiếng Anh). | 2 hình, 23 phút; sau đó hết lượt tạo hình |

Một câu cũng là đủ. Mỗi chú rái cá dưới đây, cả sprite lẫn cú bổ rìu, đều do một AI duy nhất làm từ câu *"A stout otter lumberjack in a checked shirt with a big axe, true pixel art for a side-view action game: standing and breathing, and one heavy blow with the axe."*

<p align="center">
  <img src="./src/which-ai/otters.webp" alt="Hai chú rái cá tiều phu mặc áo sơ mi caro bổ một khúc gỗ bằng rìu: con do Codex làm thì to bè và đội mũ vàng, con do Grok làm thì mảnh khảnh và để đầu trần" width="820" />
  <br />
  <sub>Codex: 5 hình, 13 phút. Grok: 6 hình và một clip, 30 phút.</sub>
</p>

<sub>Mỗi cách chạy một lần, nên đây là để thấy mỗi cách làm được gì, không phải bảng xếp hạng. Sân khấu, cột rơm và khúc gỗ, ánh sáng, hiệu ứng đòn đánh và phần quay chậm là do chúng tôi thêm vào.</sub>

**Để dùng cách chúng tôi chọn**, đăng nhập Codex CLI và Grok CLI trên cùng một máy rồi nói câu này trong Claude Code:

```text
Use $video2dsprite and $generate2dsprite on my finished sprite hero.png: [the move, from the
wind-up to the way back to standing]. Take the movement from a Grok clip, then have Codex paint
every drawing clean on the sprite's own dots. Show me the frames you chose before you paint.
```

[Mỗi AI làm được gì và không làm được gì, cách chúng tôi chọn hoạt động ra sao, và từng lần chạy cùng điểm yếu của nó (tiếng Anh) →](./docs/which-ai.md)

## Bắt đầu nhanh

**1. Cài đặt.** Trong Claude Code, dưới dạng plugin:

```bash
claude plugin marketplace add 0x0funky/agent-sprite-forge --sparse .claude-plugin skills
claude plugin install agent-sprite-forge@agent-sprite-forge
python -m pip install "numpy>=1.26" "Pillow>=10.1" "scipy>=1.11"
```

Trong Codex, Grok hoặc Antigravity:

```bash
git clone https://github.com/0x0funky/agent-sprite-forge.git
cd agent-sprite-forge
python -m pip install -r requirements.txt
python tools/install_skills.py --apply --host codex    # Grok: --host grok   Antigravity: --host agents
```

**2. Mở một phiên mới** và nói bạn muốn gì. Agent vẽ bằng Codex, Antigravity hoặc Grok CLI mà bạn đã đăng nhập; [API key](./docs/routes-and-keys.md#setting-api-keys) (tiếng Anh) là tùy chọn.

**3. Chỉ cần cho một số thứ:** clip cần [ffmpeg](https://ffmpeg.org/) 5.1 trở lên; trận đấu HD-2D và game cuộn ngang cần [Blender](https://www.blender.org/download/) 4.2 trở lên (miễn phí). [Mọi yêu cầu hệ thống](./docs/tools.md#requirements) (tiếng Anh)

## Làm được gì

<table>
  <tr>
    <td align="center" width="50%">
      <img src="./src/motion/fox.webp" alt="Nữ kiếm sĩ tóc trắng tai cáo cúi người trên lối đi gỗ trong rừng tre dưới trăng tròn, nhảy lên và chém kiếm xuống; rồi lặp lại cú nhảy đó, chậm hơn" width="400" />
      <br />
      <strong><a href="./docs/moves-things-directions.md#how-a-move-is-painted">Chuyển động từ lời nói</a></strong>
      <br />
      <sub>Nói điều gì xảy ra; mô hình tạo ảnh thiết kế các hình chính và những hình ở giữa. Không cần clip video, không cần khung xương.</sub>
    </td>
    <td align="center" width="50%">
      <img src="./src/motion/things.webp" alt="Một xe hàng rong có mái hiên sọc và một cái giếng mái đỏ xoay tròn trên quảng trường lát đá trong khi một ngọn đèn đi vòng quanh; cả hai vỡ tung thành mảnh rồi ghép lại như cũ" width="400" />
      <br />
      <strong><a href="./docs/moves-things-directions.md#how-a-thing-is-made">Đồ vật xoay, đón ánh sáng và vỡ ra</a></strong>
      <br />
      <sub>Một bức vẽ thành 32 góc nhìn và một đống mảnh vỡ.</sub>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="./src/motion/ways.webp" alt="Cùng một cô thợ rèn trẻ quấn khăn đỏ xuất hiện tám lần thành một vòng tròn, cùng lúc bước đi theo tám hướng, trong khi một ngọn đèn đi vòng giữa họ" width="400" />
      <br />
      <strong><a href="./docs/moves-things-directions.md">Tám hướng</a></strong>
      <br />
      <sub>Nhân vật nhỏ cho bản đồ nhìn từ trên xuống, đứng yên và bước đi.</sub>
    </td>
    <td align="center" width="50%">
      <img src="./src/playable/painter-grass.webp" alt="Cô họa sĩ đuổi theo một chú rái cá qua đám cỏ cao rạp xuống tránh cô, ngang qua những kiện rơm, hoa lupin và một cái cây có con diều mắc trên cành" width="400" />
      <br />
      <strong><a href="./docs/playable-games.md">Bản đồ sống động và game chơi được</a></strong>
      <br />
      <sub>Trận đấu HD-2D, game cuộn ngang có chiều sâu thật, bản đồ có gió, nước và đèn. Mỗi thứ là một file HTML.</sub>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="./src/v040/aria-in-scene.gif" alt="Aria chạy băng qua một đồng cỏ được tạo ra, dừng lại đâm kiếm rồi chạy tiếp" width="400" />
      <br />
      <strong><a href="./docs/sprite-sets.md">Cả một bộ từ một hình tĩnh</a></strong>
      <br />
      <sub>Bạn duyệt một hình; đứng yên, đi, chạy, tấn công, nhảy và bị trúng đòn sẽ theo sau, mỗi động tác một clip. HD hoặc pixel.</sub>
    </td>
    <td align="center" width="50%">
      <img src="./src/pixel-v07/cast.gif" alt="Một hộ thần đền thờ cầm katana, một nữ kiếm khách lang thang, Forge Bot với cây búa và một linh hồn lửng tanuki đội nón rơm đứng trên bãi chiến trường lúc hoàng hôn ở tư thế chờ: thân họ nhô lên hạ xuống một pixel trong khi tóc, dải ruy băng, ăng-ten và cái đuôi đung đưa" width="400" />
      <br />
      <strong><a href="./docs/pixel-styles.md">Pixel thật từ hình AI</a></strong>
      <br />
      <sub>Sprite 1x đúng nghĩa trên cùng một lưới, theo phong cách của một bức hình bạn thích.</sub>
    </td>
  </tr>
</table>

Ngoài ra: [bản đồ](./docs/maps.md) (tiếng Anh) có va chạm cho Tiled, Godot 4 và LDtk, cùng icon, đạo cụ và hiệu ứng.

## Nói gì với agent

Điền vào chỗ trong ngoặc vuông bằng thế giới của riêng bạn; thiếu gì agent sẽ hỏi. Prompt để nguyên tiếng Anh như dưới đây.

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

[Thêm prompt (tiếng Anh) →](./docs/prompts.md)

## Cách hoạt động

1. **Bạn nói điều bạn muốn.** Agent hỏi những gì còn thiếu và lên kế hoạch kích thước, góc nhìn và chuyển động.
2. **Một AI vẽ nó**, chính AI bạn đang có. Bạn duyệt hình đầu tiên trước khi bất cứ thứ gì được dựng tiếp lên đó.
3. **Công cụ đo và sửa**: nền, lưới pixel, kích thước, màu sắc, nhịp thời gian, bàn chân không được trượt. Chỉ hình bị lỗi mới được vẽ lại.
4. **Bạn nhận file cho engine của mình**: frame PNG và sheet kèm thời gian, Aseprite, Godot 4, WebM và MP4 cho web, Tiled và LDtk cho bản đồ, một file HTML cho trang chơi được.

Ba điều nên biết. Hãy tự xem tay và mặt: công cụ không đánh giá được chúng. Trang chơi được là trang web, không phải dự án engine, và mới được thử trên Chrome và Edge trên một máy Windows. Còn điều gì đã được chứng minh, điều gì chưa, có trong [các giới hạn đã biết](./docs/known-limitations.md) (tiếng Anh).

## Game làm bằng ASF

Ba game ở đầu trang là của chúng tôi: một trận đấu boss HD-2D, một game cuộn ngang trên phố cảng đêm mưa, và một bản đồ sống động có một câu chuyện nhỏ ([cách làm](./docs/playable-games.md), tiếng Anh). Game của bạn sẽ không giống chúng, vì ASF [không có phong cách riêng](./docs/playable-games.md#your-world-not-ours).

<p align="center">
  <a href="./docs/showcase.md"><img src="./src/which-ai/earlier.webp" alt="Ba tác phẩm trước đây: một pháp sư cáo giữa những tảng đá dung nham phát sáng, một bản đồ thủ thành có dòng sông, một nhóm nhỏ đối mặt với rồng băng trong lâu đài đổ nát" width="820" /></a>
  <br />
  <a href="./docs/showcase.md">Các game và tác phẩm trước đây →</a>
</p>

## Tất cả các trang

Các trang dưới đây bằng tiếng Anh.

| Trang | Nội dung |
|---|---|
| [Which AI do you have?](./docs/which-ai.md) | Mọi so sánh, kèm số liệu và điểm yếu |
| [Moves from words, things that turn, eight directions](./docs/moves-things-directions.md) | Mới ở v1.1 |
| [From one hero to a playable game](./docs/playable-games.md) | Mới ở v1.0: trận đấu HD-2D, game cuộn ngang, bản đồ sống động |
| [Pixel styles](./docs/pixel-styles.md) | Pixel thật (v0.7), pixel looks (v0.6), hibit và hiệu ứng của nó (v0.5) |
| [One still, a whole set of actions](./docs/sprite-sets.md) | Cách làm bằng clip (v0.4), từng bước, và xuất cho engine |
| [Maps](./docs/maps.md) | Các loại bản đồ, kiểm tra, xuất file |
| [Routes, providers and API keys](./docs/routes-and-keys.md) | Dùng mô hình ảnh và video nào, theo thứ tự nào; key; chi phí |
| [Install, skills, tools, requirements](./docs/tools.md) | Mọi thứ có trong bộ |
| [Suggested prompts](./docs/prompts.md) | Để sao chép |
| [Games and pieces from earlier releases](./docs/showcase.md) | Bản mẫu, sheet hiệu ứng, hình vẽ bằng code |
| [Live tests](./docs/validation-2026-12-27.md), [older ones](./docs/validation-2026-10-06.md), [known limitations](./docs/known-limitations.md) | Những gì đã thử và chưa thử |

## Giấy phép và ghi công

**Giấy phép:** MIT, xem [LICENSE](./LICENSE). Giấy phép áp dụng cho code và tài liệu của repo này, không áp dụng cho những gì bạn tạo ra bằng nó: hình ảnh và video từ một mô hình AI tuân theo điều khoản của nhà cung cấp đó. Đừng đồ lại hay dùng prompt để tạo nhân vật hoặc người thật không thuộc về bạn.

**Bên thứ ba:** nhánh hiệu ứng pixel tùy chọn chạy [pixelfx](https://github.com/patch-gg/pixelfx) của Patch, một dự án MIT riêng mà bạn tự clone; nó không đi kèm ở đây. Mỗi lần render sẽ ghi ra một file `CREDITS.txt`: giữ nó cùng các frame và ghi công pixelfx trong game của bạn. Đến lượt mình, pixelfx ghi công bộ VFX pixel art Sprite Fusion của Hugo Duprez (MIT) và Hollow Crown của rehan-remade (MIT). Các hiệu ứng trong hình hibit của chúng tôi được ghi công trong [CREDITS-pixelfx.txt](./src/hibit/CREDITS-pixelfx.txt). Mọi chi tiết: [THIRD_PARTY_NOTICES.md](./THIRD_PARTY_NOTICES.md).

## Lịch sử sao

<a href="https://www.star-history.com/?repos=0x0funky%2Fagent-sprite-forge&type=date&legend=top-left">
 <picture>
   <source media="(prefers-color-scheme: dark)" srcset="https://api.star-history.com/chart?repos=0x0funky/agent-sprite-forge&type=date&theme=dark&legend=top-left" />
   <source media="(prefers-color-scheme: light)" srcset="https://api.star-history.com/chart?repos=0x0funky/agent-sprite-forge&type=date&legend=top-left" />
   <img alt="Star History Chart" src="https://api.star-history.com/chart?repos=0x0funky/agent-sprite-forge&type=date&legend=top-left" />
 </picture>
</a>

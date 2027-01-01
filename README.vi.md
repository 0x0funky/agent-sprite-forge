Ngôn ngữ: [English](./README.md) | [繁體中文](./README.zh-TW.md) | [简体中文](./README.zh-CN.md) | [日本語](./README.ja.md) | [한국어](./README.ko.md) | [Français](./README.fr.md) | [Tiếng Việt](./README.vi.md) | [Türkçe](./README.tr.md)

<p align="center">
  <img src="./src/banner.png" alt="Agent Sprite Forge" width="840" />
</p>

<p align="center">
  <a href="https://trendshift.io/repositories/42911?utm_source=repository-badge&amp;utm_medium=badge&amp;utm_campaign=badge-repository-42911" target="_blank" rel="noopener noreferrer"><img src="https://trendshift.io/api/badge/repositories/42911" alt="0x0funky%2Fagent-sprite-forge | Trendshift" width="250" height="55"/></a>
  <img src="./src/trending/week-1.svg" alt="GitHub Trending: #1 repository of the week (1 January 2027)" width="250" height="55"/>
</p>

<p align="center">
  <strong>Các agent skill biến một lời yêu cầu thành đồ họa game 2D theo phong cách bạn muốn: nhân vật, chuyển động, bản đồ và game chơi được.</strong>
  <br />
  Dành cho Claude Code, Codex, Grok và Antigravity. <a href="#một-gói-ai-là-đủ">Một gói AI là đủ</a>, và không cần API key.
  <br />
  <strong>Cài đặt</strong>, mở phiên mới rồi nói điều bạn muốn. <a href="#bắt-đầu-nhanh">Plugin và cách khác</a>
</p>

```bash
npx skills add 0x0funky/agent-sprite-forge -g --skill "*" -a claude-code codex
```

https://github.com/user-attachments/assets/bb634632-095b-49b0-a449-2b556d8c60c4

<p align="center">
  Cảnh vật, nữ anh hùng, các boss, trang bị và hiệu ứng trong phim này đều được làm bằng ASF (1:52, có âm thanh; chữ tiếng Anh).
  <br />
  Claude chỉ đạo, Codex vẽ, một số chuyển động dựa theo clip Grok.
</p>

<p align="center">
  <a href="https://www.spritefusion.com/claude-pixel-art-skill?utm_source=github&amp;utm_medium=display&amp;utm_campaign=agent-sprite-forge">
    <img src="./src/sponsors/spritefusion.png" width="720" alt="Sprite Fusion: pixel art models for sprites and animations" />
  </a>
  <br />
  <sub>Sponsored · <a href="https://www.spritefusion.com/claude-pixel-art-skill?utm_source=github&amp;utm_medium=display&amp;utm_campaign=agent-sprite-forge">Sprite Fusion</a></sub>
</p>

<p align="center">
  <a href="https://bones.suixu.ai/?lang=en&amp;from=readme-vi"><img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/bones/giant.webp" alt="Trò chơi: một khung chọn cánh tay của gã khổng lồ đá, thanh kiếm ánh sáng dài bằng cả sân khấu chặt gãy nó, một thợ rèn nhỏ đem rèn, rồi trò chơi hỏi có lấy lưỡi kiếm mới không" width="410" /></a>
  <a href="https://bones.suixu.ai/?lang=en&amp;from=readme-vi"><img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/bones/beetle.webp" alt="Boss thứ hai, một con bọ cánh cứng mang tủ sách làm mai, phóng một đợt sóng mực phát sáng qua thư viện đổ nát giữa sa mạc; rồi một cơn bão trang giấy đánh vỡ nó" width="410" /></a>
  <br />
  <a href="https://bones.suixu.ai/?lang=en&amp;from=readme-vi"><strong>▶ Chơi game trong phim: HUNDRED BONES, ngay trên trình duyệt</strong></a>
  <br />
  Bản chơi thử miễn phí với hai boss, có tiếng Anh và tiếng Trung. Đây là game riêng của chúng tôi, đang được làm: code và hình ảnh của nó không thuộc repo này và không nằm trong giấy phép của repo.
</p>

<p align="center">
  <strong>Muốn dùng mà không phải cài đặt?</strong> Chúng tôi đang tính làm một bản trên trình duyệt: mô tả một nhân vật, nhận lại nó với đủ mọi chuyển động. <a href="https://asf.suixu.ai/?from=readme-vi"><strong>Bạn có dùng không? 3 câu hỏi →</strong></a>
  <br />
  <strong>Dùng ASF trong sản phẩm của bạn?</strong> Chúng tôi có thể tùy biến và bảo trì nó cho bạn. <a href="https://x.com/0x0funky"><strong>Nhắn cho chúng tôi trên X</strong></a> hoặc viết thư tới <a href="mailto:hello@suixu.ai"><strong>hello@suixu.ai</strong></a>.
</p>

<p align="center">
  <a href="#một-trận-đấu-tám-phong-cách">Tám phong cách</a> ·
  <a href="#bộ-phim-từng-phần-một">Xem chuyển động</a> ·
  <a href="#một-gói-ai-là-đủ">AI nào?</a> ·
  <a href="#nói-gì-với-agent">Prompt</a> ·
  <a href="#game-làm-bằng-asf">Game</a> ·
  <a href="#tất-cả-các-trang">Tất cả các trang</a>
</p>

## Một trận đấu, tám phong cách

Hãy nói game của bạn nên có phong cách nào, hoặc đưa một bức hình. Ở đây cùng một nữ thợ săn gặp cùng một con thú trong tám phong cách, mỗi phong cách có nhân vật, bối cảnh, chuyển động và hiệu ứng riêng.

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/styles/fight-en.webp" alt="Một nữ thợ săn cầm lưỡi đao dài lao vào một con gấu khổng lồ có sọ hươu và gạc băng, trước một thác nước đóng băng. Sau mỗi nhát chém, một vòng tròn mở ra, và bên trong cùng trận đấu ấy tiếp tục trong phong cách kế tiếp: 8-bit, 16-bit, máy cầm tay dễ thương, hi-bit, HD-2D, RPG di động, đen trắng, mực tàu" width="820" />
  <br />
  <strong>Mỗi nhát chém mở ra phong cách tiếp theo</strong>
  <br />
  Claude chỉ đạo và sửa vài pixel, Codex vẽ. Không dùng mô hình video.
</p>

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/styles/8-bit.webp" alt="Trận đấu 8-bit: trời đen, vách đá tím, thác băng xanh lơ; con thú vung vuốt, nữ thợ săn nhảy lùi rồi chém trả" width="410" />
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/styles/16-bit.webp" alt="Cùng trận đấu ở 16-bit: trời chiều, vách đá nâu phủ tuyết, thác băng nhiều sắc xanh" width="410" />
  <br />
  <strong>8-bit và 16-bit</strong>
  <br />
  Nữ thợ săn 8-bit cao 29 pixel và có 8 màu. Bản 16-bit cao 48 pixel và có 44 màu.
</p>

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/styles/handheld.webp" alt="Cùng trận đấu cho màn hình nhỏ: nữ thợ săn có cái đầu to, con thú tròn trịa màu kem" width="410" />
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/styles/hi-bit.webp" alt="Cùng trận đấu bằng những pixel lớn, tĩnh lặng; ánh lửa trại lay động trên đá, tuyết và nhân vật" width="410" />
  <br />
  <strong>Máy cầm tay dễ thương, và hi-bit</strong>
  <br />
  Đầu to, màu tươi, dễ nhìn trên màn hình nhỏ. Rồi những pixel lớn, tĩnh lặng dưới ánh lửa lay động.
</p>

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/styles/hd-2d.webp" alt="Cùng trận đấu trên một sân khấu có chiều sâu: thác băng phát sáng, những cây thông sẫm màu, lớp tuyết phía trước mờ dần" width="410" />
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/styles/mobile-rpg.webp" alt="Cùng trận đấu bằng pixel nhỏ: những chùm lông dài, dây da, thác băng đầy nét mảnh" width="410" />
  <br />
  <strong>HD-2D, và RPG di động</strong>
  <br />
  Nhân vật pixel trên một sân khấu có chiều sâu thật. Rồi những pixel nhỏ, vẽ rõ từng sợi dây da, từng chùm lông.
</p>

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/styles/1-bit.webp" alt="Cùng trận đấu chỉ với hai màu, màu kem và xanh đen rất sẫm" width="410" />
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/styles/ink.webp" alt="Cùng trận đấu như mực trên giấy, đen và xám; chỉ ngọn lửa, đai lưng và nhát chém là màu đỏ" width="410" />
  <br />
  <strong>Đen trắng, và mực tàu</strong>
  <br />
  Chỉ hai màu, không có gì ở giữa. Rồi những nét cọ bằng pixel, với một màu đỏ duy nhất.
</p>

Đây là tám phong cách chúng tôi đã thử, không phải danh sách để chọn: ASF [không có phong cách riêng](./docs/playable-games.md#your-world-not-ours). Agent của bạn trước hết vẽ một nơi nhỏ trong game của bạn theo ba hoặc bốn phong cách; bạn chọn một, và mọi thứ sau đó đi theo nó. [Tám phong cách được làm ra sao](./docs/pixel-styles.md#eight-styles-of-one-fight) (tiếng Anh). Chuyển động máy quay và ánh sáng lay động của bản hi-bit đến từ một đoạn script nhỏ của chúng tôi, không phải từ ASF.

https://github.com/user-attachments/assets/2452fae0-4704-4f11-8a1f-2895732bad3b

<p align="center">
  Cả trận đấu thành phim (1:01, có âm thanh; chữ tiếng Anh).
</p>

## Bộ phim, từng phần một

Mọi thứ trong bộ phim ở đầu trang, từng phần một. Các hình tự chuyển động, bạn không cần bấm gì. Hình ảnh lấy từ HUNDRED BONES, game chúng tôi đang làm; một đoạn script sắp đặt chúng trước máy quay. Các liên kết "Cách làm" dẫn tới trang tiếng Anh.

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/film/layers-en.webp" alt="Một trận đấu boss dưới trăng tròn xòe ra như cái quạt thành mười một tấm; từng tấm sáng lên dưới tên của nó, từ phông nền tới hiệu ứng, rồi khép lại thành một hình" width="820" />
  <br />
  <strong>Một trận đấu, mười một lớp</strong>
  <br />
  Phông nền, mặt đất, cổng, cây lớn, đèn lồng, cây cỏ, mặt trăng, boss, bạn đồng hành, nữ anh hùng và hiệu ứng: tách ra, rồi ghép lại. <a href="./docs/playable-games.md">Cách&nbsp;làm</a>
</p>

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/film/shrine-en.webp" alt="Cùng một ngôi đền có cổng đỏ, bốn lần: là tranh vẽ, là độ sâu màu xám, là hình nổi có màu, và được trăng cùng đèn chiếu sáng" width="410" />
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/film/library.webp" alt="Một thư viện đổ nát giữa sa mạc lúc hoàng hôn; máy quay tiến chậm về phía ba vòm cửa" width="410" />
  <br />
  <strong>Tranh phẳng, ánh sáng thật</strong>
  <br />
  Ngôi đền: tranh vẽ, độ sâu, hình nổi, rồi ánh sáng. Nơi thứ hai là một thư viện giữa sa mạc. <a href="./docs/playable-games.md#one-painting-real-depth">Cách&nbsp;làm</a>
</p>

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/film/idle.webp" alt="Nữ anh hùng đứng trên mặt nước tối trước mặt trăng khổng lồ, lưỡi kiếm phát sáng gác trên vai; ngực, hông, áo khoác và tóc cô chuyển động theo hơi thở" width="410" />
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/film/outfits.webp" alt="Mười lăm nữ anh hùng đứng ba hàng, ba bộ trang phục, mỗi bộ năm vũ khí, tất cả đều đang thở" width="410" />
  <br />
  <strong>Đứng yên, cô vẫn thở</strong>
  <br />
  Cả cơ thể chuyển động, không chỉ chiếc khăn. Ba bộ trang phục với năm vũ khí thành 15 hoạt ảnh đứng yên. <a href="./docs/moves-things-directions.md#an-idle-that-breathes">Cách&nbsp;làm</a>
</p>

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/film/blows.webp" alt="Mười lăm người lần lượt ra đòn với từng vũ khí, rồi cùng nhảy vào màn đêm và đáp xuống trong lửa vàng và lửa xanh" width="410" />
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/film/effects.webp" alt="Chỉ riêng hiệu ứng trên mặt nước tối: vòng lửa, vệt sáng lưỡi liềm, một cột lửa xanh, những vụ nổ, một chiếc quạt bằng trang giấy và một mặt trời rơi" width="410" />
  <br />
  <strong>Mỗi vũ khí đánh một kiểu</strong>
  <br />
  Kiếm, đao, búa, thương và quạt, rồi cả mười lăm cùng nhảy. Lửa, ánh sáng và những trang giấy bay là các hiệu ứng riêng.
</p>

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/film/drawings.webp" alt="Tám hình của một cú nhảy chém xếp thành vòng cung, rồi nữ anh hùng chạy xuyên qua chúng và ra đòn; tám hình của một cú nện búa cũng vậy" width="820" />
  <br />
  <strong>Một chuyển động, từng hình một</strong>
  <br />
  Tám hình của nó đặt cạnh nhau, rồi được phát. Mọi khung hình đều do AI vẽ. <a href="./docs/moves-things-directions.md#how-a-move-is-painted">Cách&nbsp;làm</a>
</p>

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/film/great-1.webp" alt="Sáu tuyệt chiêu đánh gã khổng lồ đá ở ngôi đền: thanh kiếm rực lửa dài bằng cả sân khấu, một loạt nhát chém chớp nhoáng, một vòng xoáy lửa, một thanh kiếm từ trên trời, một nhát chém ngang mặt trăng và một mặt trời rơi" width="410" />
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/film/great-2.webp" alt="Bốn tuyệt chiêu đánh con bọ trong thư viện: hai vệt sáng bắt chéo, những lưỡi đao bằng trang giấy, một cú đâm sáng chói và một cơn bão trang giấy" width="410" />
  <br />
  <strong>Mười tuyệt chiêu</strong>
  <br />
  Sáu ở ngôi đền, bốn trong thư viện, mỗi chiêu có ánh sáng và hiệu ứng riêng.
</p>

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/film/colossus.webp" alt="Gã khổng lồ đá ngủ, tỉnh dậy và đứng lên; cánh tay cầm cột, mái đèn và một chân của nó lần lượt gãy rời, và mỗi lần nó lại đứng một kiểu khác" width="410" />
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/film/colossus-attacks.webp" alt="Gã khổng lồ nện cây cột xuống, giậm chân tạo một vệt lửa xanh chạy dọc mặt đất, bắn một tia sáng, lao tới, và gọi lên những cột lửa xanh" width="410" />
  <br />
  <strong>Lantern Colossus</strong>
  <br />
  Nó thở cả khi ngủ. Đánh gãy tay, đèn hoặc chân, dáng đứng yên của nó sẽ đổi. Nó có năm đòn tấn công.
</p>

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/film/beetle.webp" alt="Con bọ mang tủ sách làm mai mất chiếc sừng, rồi một chân trước, rồi một cánh cửa tủ sách" width="410" />
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/film/beetle-attacks.webp" alt="Con bọ đâm bằng sừng, giậm tung cát, mở tủ sách và nuốt sách, lao tới, rồi dâng lên một đợt sóng mực phát sáng" width="410" />
  <br />
  <strong>Inkhorn Beetle</strong>
  <br />
  Sừng, chân trước và cửa tủ sách đều gãy rời được, và mỗi lần dáng đứng yên lại đổi. Năm đòn tấn công, đòn cuối là cả một biển mực.
</p>

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/film/gear.webp" alt="Năm vũ khí lần lượt cắm thẳng xuống nước, rồi 24 biểu tượng nhỏ hiện ra phía trên" width="410" />
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/film/companions.webp" alt="Chín bạn đồng hành nhỏ trên mặt nước, trong đó có cáo đá, diều hâu đá, linh hồn ngọn đèn, rồng giấy và một thợ rèn nhỏ; chúng lần lượt tấn công" width="410" />
  <br />
  <strong>Trang bị và bạn đồng hành</strong>
  <br />
  Năm vũ khí và 24 biểu tượng. Chín bạn đồng hành, mỗi bạn có hoạt ảnh đứng yên và đòn đánh riêng.
</p>

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/film/everyone.webp" alt="Bốn mươi sáu nhân vật xếp hàng trên mặt nước, bọ cánh cứng, khổng lồ đá, nữ anh hùng và bạn đồng hành, tất cả đều đang thở; đèn tắt rồi sáng lại từng hàng một" width="820" />
  <br />
  <strong>46 hoạt ảnh đứng yên, cùng thở một lúc</strong>
  <br />
  Mọi nhân vật trong phim, trong một hình.
</p>

## Một gói AI là đủ

Codex, Grok hay Antigravity đều tự làm một mình được. Claude Code chỉ đạo rất giỏi nhưng không vẽ được, nên cần một trong ba cái kia bên cạnh.

Dưới đây bốn cách kết hợp nhận cùng một sprite đã hoàn thiện và cùng một yêu cầu: một cú đá bay ngang. Thứ duy nhất chúng có để dựa vào là các hướng dẫn của ASF:

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/which-ai/fighters.webp" alt="Một võ sĩ tóc tết dài màu ngọc lam nhảy lên đá gãy đôi một cột rơm, bốn lần: do Codex làm, do Grok làm, do Claude cùng Codex làm, và do Claude cùng Codex và Grok làm; lần đầu ở tốc độ game, sau đó chậm lại" width="820" />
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
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/which-ai/otters.webp" alt="Hai chú rái cá tiều phu mặc áo sơ mi caro bổ một khúc gỗ bằng rìu: con do Codex làm thì to bè và đội mũ vàng, con do Grok làm thì mảnh khảnh và để đầu trần" width="820" />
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

**1. Cài đặt.** Chọn một cách.

**Cả bốn agent cùng lúc** (cần [Node.js](https://nodejs.org/))

```bash
npx skills add 0x0funky/agent-sprite-forge -g --skill "*" -a claude-code codex
python -m pip install "numpy>=1.26" "Pillow>=10.1" "scipy>=1.11"
```

Grok và Antigravity đọc cùng thư mục với Codex (`~/.agents/skills`).

**Claude Code (plugin)**

```bash
claude plugin marketplace add 0x0funky/agent-sprite-forge --sparse .claude-plugin skills
claude plugin install agent-sprite-forge@agent-sprite-forge
python -m pip install "numpy>=1.26" "Pillow>=10.1" "scipy>=1.11"
```

**Codex (plugin)**

```bash
codex plugin marketplace add 0x0funky/agent-sprite-forge --sparse .agents/plugins --sparse skills
codex plugin add agent-sprite-forge@agent-sprite-forge
python -m pip install "numpy>=1.26" "Pillow>=10.1" "scipy>=1.11"
```

Không có Node.js, hoặc chỉ cài cho một dự án: [cách khác](./docs/tools.md#install) (tiếng Anh).

**2. Mở một phiên mới** và nói bạn muốn gì. Agent vẽ bằng Codex, Antigravity hoặc Grok CLI mà bạn đã đăng nhập; [API key](./docs/routes-and-keys.md#setting-api-keys) (tiếng Anh) là tùy chọn.

**3. Chỉ cần cho một số thứ:** clip cần [ffmpeg](https://ffmpeg.org/) 5.1 trở lên; trận đấu HD-2D và game cuộn ngang cần [Blender](https://www.blender.org/download/) 4.2 trở lên (miễn phí). [Mọi yêu cầu hệ thống](./docs/tools.md#requirements) (tiếng Anh)

## Làm được gì

<table>
  <tr>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/motion/fox.webp" alt="Nữ kiếm sĩ tóc trắng tai cáo cúi người trên lối đi gỗ trong rừng tre dưới trăng tròn, nhảy lên và chém kiếm xuống; rồi lặp lại cú nhảy đó, chậm hơn" width="400" />
      <br />
      <strong><a href="./docs/moves-things-directions.md#how-a-move-is-painted">Chuyển động từ lời nói</a></strong>
      <br />
      <sub>Nói điều gì xảy ra; mô hình tạo ảnh thiết kế các hình chính và những hình ở giữa. Không cần clip video, không cần khung xương.</sub>
    </td>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/motion/things.webp" alt="Một xe hàng rong có mái hiên sọc và một cái giếng mái đỏ xoay tròn trên quảng trường lát đá trong khi một ngọn đèn đi vòng quanh; cả hai vỡ tung thành mảnh rồi ghép lại như cũ" width="400" />
      <br />
      <strong><a href="./docs/moves-things-directions.md#how-a-thing-is-made">Đồ vật xoay, đón ánh sáng và vỡ ra</a></strong>
      <br />
      <sub>Một bức vẽ thành 32 góc nhìn và một đống mảnh vỡ.</sub>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/motion/ways.webp" alt="Cùng một cô thợ rèn trẻ quấn khăn đỏ xuất hiện tám lần thành một vòng tròn, cùng lúc bước đi theo tám hướng, trong khi một ngọn đèn đi vòng giữa họ" width="400" />
      <br />
      <strong><a href="./docs/moves-things-directions.md">Tám hướng</a></strong>
      <br />
      <sub>Nhân vật nhỏ cho bản đồ nhìn từ trên xuống, đứng yên và bước đi.</sub>
    </td>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/painter-grass.webp" alt="Cô họa sĩ đuổi theo một chú rái cá qua đám cỏ cao rạp xuống tránh cô, ngang qua những kiện rơm, hoa lupin và một cái cây có con diều mắc trên cành" width="400" />
      <br />
      <strong><a href="./docs/playable-games.md">Bản đồ sống động và game chơi được</a></strong>
      <br />
      <sub>Trận đấu HD-2D, game cuộn ngang có chiều sâu thật, bản đồ có gió, nước và đèn. Mỗi thứ là một file HTML.</sub>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/v040/aria-in-scene.gif" alt="Aria chạy băng qua một đồng cỏ được tạo ra, dừng lại đâm kiếm rồi chạy tiếp" width="400" />
      <br />
      <strong><a href="./docs/sprite-sets.md">Cả một bộ từ một hình tĩnh</a></strong>
      <br />
      <sub>Bạn duyệt một hình; đứng yên, đi, chạy, tấn công, nhảy và bị trúng đòn sẽ theo sau, mỗi động tác một clip. HD hoặc pixel.</sub>
    </td>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/pixel-v07/cast.gif" alt="Một hộ thần đền thờ cầm katana, một nữ kiếm khách lang thang, Forge Bot với cây búa và một linh hồn lửng tanuki đội nón rơm đứng trên bãi chiến trường lúc hoàng hôn ở tư thế chờ: thân họ nhô lên hạ xuống một pixel trong khi tóc, dải ruy băng, ăng-ten và cái đuôi đung đưa" width="400" />
      <br />
      <strong><a href="./docs/pixel-styles.md">Pixel thật từ hình AI</a></strong>
      <br />
      <sub>Sprite 1x đúng nghĩa trên cùng một lưới, theo phong cách của một bức hình bạn thích.</sub>
    </td>
  </tr>
</table>

Ngoài ra: [bản đồ](./docs/maps.md) (tiếng Anh) có va chạm cho Tiled, Godot 4 và LDtk, cùng icon, đạo cụ và hiệu ứng.

**Đưa vào engine**: nhân vật và hiệu ứng xuất kèm animation sang Godot 4 và Unity ([cách làm](./skills/generate2dsprite/references/engine-export.md#manual-import-checklist), tiếng Anh). Unity có sẵn script nhập: chọn một mục trong menu là sheet được cắt và các clip được tạo (đã thử trên Unity 6000.4.4f1).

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
4. **Bạn nhận file cho engine của mình**: frame PNG và sheet kèm thời gian, Aseprite, Godot 4, Unity, WebM và MP4 cho web, Tiled và LDtk cho bản đồ, một file HTML cho trang chơi được.

Ba điều nên biết. Hãy tự xem tay và mặt: công cụ không đánh giá được chúng. Trang chơi được là trang web, không phải dự án engine, và mới được thử trên Chrome và Edge trên một máy Windows. Còn điều gì đã được chứng minh, điều gì chưa, có trong [các giới hạn đã biết](./docs/known-limitations.md) (tiếng Anh).

## Game làm bằng ASF

Game trong phim là của chúng tôi, [HUNDRED BONES](https://bones.suixu.ai/?lang=en&from=readme-vi): bạn chọn đánh gãy bộ phận nào của boss, đem rèn nó, rồi dùng nó đánh boss tiếp theo. Ba game dưới đây cũng là của chúng tôi: một trận đấu boss HD-2D, một game cuộn ngang trên phố cảng đêm mưa, và một bản đồ sống động có một câu chuyện nhỏ ([cách làm](./docs/playable-games.md), tiếng Anh). Game của bạn sẽ không giống chúng, vì ASF [không có phong cách riêng](./docs/playable-games.md#your-world-not-ours).

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/giant.webp" alt="Nữ kiếm sĩ cáo phóng ba ngọn lửa cáo vào một gã khổng lồ làm từ đèn lồng đá; cánh tay nó gãy rời cùng cây cột nó cầm, nên nó chuyển sang phun lửa xanh, cô nhảy qua và đánh trả" width="410" />
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/street.webp" alt="Cậu bé giao hàng mặc áo mưa vàng chạy dọc phố cảng trong đêm mưa, dùng ô đánh lũ ếch và một hồn ma đèn lồng, đi ngang quán trà và một cửa hàng có mái hiên sọc" width="410" />
  <br />
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/painter-day.webp" alt="Cô họa sĩ nhỏ đội nón rơm, cầm cây cọ to, băng qua cây cầu gỗ dưới thác nước, vẽ một vệt đường dọc lối mòn trên đồng cỏ và lội qua đám cỏ cao rẽ lối cho cô" width="410" />
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/painter-night.webp" alt="Trong khu rừng tối, cô họa sĩ vẽ ánh sáng dưới chân những bông hoa đèn lồng; hoa nở ra, phát sáng, và màu sắc quanh chúng trở lại" width="410" />
  <br />
  ▶ Thêm phim: <a href="https://github.com/0x0funky/agent-sprite-forge/releases/tag/v1.1.0">có gì mới ở v1.1 (75 giây)</a> · <a href="https://github.com/0x0funky/agent-sprite-forge/releases/tag/v1.1.2">mỗi AI làm được gì (66 giây)</a> · <a href="https://github.com/0x0funky/agent-sprite-forge/releases/tag/v1.0.0">ba game này (1:43)</a>
</p>

<p align="center">
  <a href="./docs/showcase.md"><img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/which-ai/earlier.webp" alt="Ba tác phẩm trước đây: một pháp sư cáo giữa những tảng đá dung nham phát sáng, một bản đồ thủ thành có dòng sông, một nhóm nhỏ đối mặt với rồng băng trong lâu đài đổ nát" width="820" /></a>
  <br />
  <a href="./docs/showcase.md">Các game và tác phẩm trước đây →</a>
</p>

## Tất cả các trang

Các trang dưới đây bằng tiếng Anh.

| Trang | Nội dung |
|---|---|
| [Which AI do you have?](./docs/which-ai.md) | Mọi so sánh, kèm số liệu và điểm yếu |
| [Moves from words, idles that breathe, things that turn, eight directions](./docs/moves-things-directions.md) | Mới ở v1.1; hoạt ảnh đứng yên là mới ở v1.2 |
| [From one hero to a playable game](./docs/playable-games.md) | Mới ở v1.0: trận đấu HD-2D, game cuộn ngang, bản đồ sống động |
| [Pixel styles](./docs/pixel-styles.md) | Tám phong cách của một trận đấu, pixel thật (v0.7), pixel looks (v0.6), hibit và hiệu ứng của nó (v0.5) |
| [One still, a whole set of actions](./docs/sprite-sets.md) | Cách làm bằng clip (v0.4), từng bước, và xuất cho engine |
| [Maps](./docs/maps.md) | Các loại bản đồ, kiểm tra, xuất file |
| [Routes, providers and API keys](./docs/routes-and-keys.md), [Privacy](./docs/privacy.md) | Dùng mô hình ảnh và video nào, theo thứ tự nào; key; chi phí |
| [Install, skills, tools, requirements](./docs/tools.md) | Mọi thứ có trong bộ |
| [Suggested prompts](./docs/prompts.md) | Để sao chép |
| [Games and pieces from earlier releases](./docs/showcase.md) | Bản mẫu, sheet hiệu ứng, hình vẽ bằng code |
| [Live tests](./docs/validation-2026-12-27.md), [older ones](./docs/validation-2026-10-06.md), [known limitations](./docs/known-limitations.md) | Những gì đã thử và chưa thử |

## Giấy phép và ghi công

**Giấy phép:** MIT, xem [LICENSE](./LICENSE). Giấy phép áp dụng cho code và tài liệu của repo này, không áp dụng cho những gì bạn tạo ra bằng nó: hình ảnh và video từ một mô hình AI tuân theo điều khoản của nhà cung cấp đó. Đừng đồ lại hay dùng prompt để tạo nhân vật hoặc người thật không thuộc về bạn.

**Bên thứ ba:** nhánh hiệu ứng pixel tùy chọn chạy [pixelfx](https://github.com/patch-gg/pixelfx) của Patch, một dự án MIT riêng mà bạn tự clone; nó không đi kèm ở đây. Mỗi lần render sẽ ghi ra một file `CREDITS.txt`: giữ nó cùng các frame và ghi công pixelfx trong game của bạn. Đến lượt mình, pixelfx ghi công bộ VFX pixel art Sprite Fusion của Hugo Duprez (MIT) và Hollow Crown của rehan-remade (MIT). Các hiệu ứng trong hình hibit của chúng tôi được ghi công trong [CREDITS-pixelfx.txt](https://github.com/0x0funky/agent-sprite-forge/blob/media/src/hibit/CREDITS-pixelfx.txt). Mọi chi tiết: [THIRD_PARTY_NOTICES.md](./THIRD_PARTY_NOTICES.md).

## Lịch sử sao

<a href="https://www.star-history.com/?repos=0x0funky%2Fagent-sprite-forge&type=date&legend=top-left">
 <picture>
   <source media="(prefers-color-scheme: dark)" srcset="https://api.star-history.com/chart?repos=0x0funky/agent-sprite-forge&type=date&theme=dark&legend=top-left" />
   <source media="(prefers-color-scheme: light)" srcset="https://api.star-history.com/chart?repos=0x0funky/agent-sprite-forge&type=date&legend=top-left" />
   <img alt="Star History Chart" src="https://api.star-history.com/chart?repos=0x0funky/agent-sprite-forge&type=date&legend=top-left" />
 </picture>
</a>

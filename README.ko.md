언어: [English](./README.md) | [繁體中文](./README.zh-TW.md) | [简体中文](./README.zh-CN.md) | [日本語](./README.ja.md) | [한국어](./README.ko.md) | [Français](./README.fr.md) | [Tiếng Việt](./README.vi.md) | [Türkçe](./README.tr.md)

<p align="center">
  <img src="./src/banner.png" alt="Agent Sprite Forge" width="840" />
</p>

<p align="center">
  <a href="https://trendshift.io/repositories/42911?utm_source=repository-badge&amp;utm_medium=badge&amp;utm_campaign=badge-repository-42911" target="_blank" rel="noopener noreferrer"><img src="https://trendshift.io/api/badge/repositories/42911" alt="0x0funky%2Fagent-sprite-forge | Trendshift" width="250" height="55"/></a>
  <img src="./src/trending/week-1.svg" alt="GitHub Trending: #1 repository of the week (1 January 2027)" width="250" height="55"/>
</p>

<p align="center">
  <strong>AI 에이전트가 원하는 화풍으로 2D 게임 아트를 만들게 하는 skills. 캐릭터, 동작, 맵, 그리고 브라우저에서 플레이하는 게임까지.</strong>
  <br />
  Claude Code, Codex, Grok, Antigravity에서 쓸 수 있습니다. <a href="#ai-구독은-하나면-충분합니다">AI 구독은 하나면 충분합니다</a>. API 키도 필요 없습니다.
  <br />
  <strong>설치</strong>한 뒤 새 세션을 열고 원하는 것을 말하세요. <a href="#빠른-시작">플러그인과 다른 설치 방법</a>
</p>

```bash
npx skills add 0x0funky/agent-sprite-forge -g --skill "*" -a claude-code codex
```

https://github.com/user-attachments/assets/bb634632-095b-49b0-a449-2b556d8c60c4

<p align="center">
  이 영상의 배경, 주인공, 보스, 장비, 이펙트는 ASF로 만들었습니다(1분 52초, 소리 있음).
  <br />
  지휘는 Claude, 그림은 Codex, 일부 동작은 Grok 영상을 참고했습니다.
</p>

<p align="center">
  <a href="https://www.spritefusion.com/claude-pixel-art-skill?utm_source=github&amp;utm_medium=display&amp;utm_campaign=agent-sprite-forge">
    <img src="./src/sponsors/spritefusion.png" width="720" alt="Sprite Fusion: pixel art models for sprites and animations" />
  </a>
  <br />
  <sub>Sponsored · <a href="https://www.spritefusion.com/claude-pixel-art-skill?utm_source=github&amp;utm_medium=display&amp;utm_campaign=agent-sprite-forge">Sprite Fusion</a></sub>
</p>

<p align="center">
  <a href="https://bones.suixu.ai/?lang=en&amp;from=readme-ko"><img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/bones/giant.webp" alt="게임 화면: 테두리가 돌 거인의 팔을 고르고, 무대만큼 긴 빛의 검이 그 팔을 부러뜨린다. 작은 대장장이가 무기로 벼린 뒤 새 칼로 바꿀지 플레이어에게 묻는다" width="410" /></a>
  <a href="https://bones.suixu.ai/?lang=en&amp;from=readme-ko"><img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/bones/beetle.webp" alt="두 번째 보스는 책장을 등딱지로 짊어진 딱정벌레. 사막의 무너진 도서관에 빛나는 잉크 파도를 일으키고, 이어서 책장 폭풍이 그 몸을 산산이 부순다" width="410" /></a>
  <br />
  <a href="https://bones.suixu.ai/?lang=en&amp;from=readme-ko"><strong>▶ 영상 속 게임 HUNDRED BONES(百骸)를 브라우저에서 해 보기</strong></a>
  <br />
  무료 체험판입니다. 보스는 둘, 화면 언어는 영어와 번체 중국어입니다. 저희가 만들고 있는 게임으로, 코드와 아트는 이 저장소에도 그 라이선스에도 포함되지 않습니다.
</p>

<p align="center">
  <strong>설치 없이 쓰고 싶다면?</strong> 브라우저 버전을 고민하고 있습니다. 한 문장으로 캐릭터를 부탁하면 동작을 모두 갖춰 돌려드립니다. <a href="https://asf.suixu.ai/?from=readme-ko"><strong>써 보시겠어요? 질문 3개 →</strong></a>
  <br />
  <strong>제품에 ASF를 넣고 싶다면?</strong> 맞춤 조정과 유지보수를 해 드립니다. <a href="https://x.com/0x0funky"><strong>X</strong></a>나 <a href="mailto:hello@suixu.ai"><strong>hello@suixu.ai</strong></a>로 연락해 주세요.
</p>

<p align="center">
  <a href="#하나의-전투-여덟-가지-화풍">여덟 가지 화풍</a> ·
  <a href="#영상-속-장면-하나씩-보기">움직이는 예시</a> ·
  <a href="#ai-구독은-하나면-충분합니다">어떤 AI로?</a> ·
  <a href="#이렇게-말하기">이렇게 말하기</a> ·
  <a href="#만든-게임">만든 게임</a> ·
  <a href="#모든-페이지">모든 페이지</a>
</p>

## 하나의 전투, 여덟 가지 화풍

원하는 화풍을 말로 설명하거나, 그림 한 장을 보여 주세요. 여기서는 같은 사냥꾼이 같은 짐승과 여덟 가지 화풍으로 싸웁니다. 인물, 장소, 동작, 이펙트를 화풍마다 새로 그렸습니다.

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/styles/fight-en.webp" alt="긴 칼을 든 사냥꾼이 얼어붙은 폭포 앞에서, 사슴 두개골과 얼음 뿔을 가진 거대한 곰에게 달려든다. 벨 때마다 고리가 열리고, 그 안에서 같은 전투가 다음 화풍으로 이어진다: 8비트, 16비트, 귀여운 휴대용 게임기풍, Hi-bit, HD-2D, 모바일 RPG, 흑백 두 색, 수묵" width="820" />
  <br />
  <strong>한 번 벨 때마다 다음 화풍이 열립니다</strong>
  <br />
  지휘와 픽셀 손질은 Claude, 그림은 Codex. 영상 모델은 쓰지 않았습니다.
</p>

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/styles/8-bit.webp" alt="8비트 전투: 검은 하늘, 보라색 절벽, 하늘색 얼음 폭포. 짐승이 앞발을 휘두르자 사냥꾼이 뛰어 피하고 칼로 되받아친다" width="410" />
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/styles/16-bit.webp" alt="같은 전투를 16비트로: 저녁 하늘, 눈 덮인 갈색 절벽, 여러 푸른색의 얼음 폭포" width="410" />
  <br />
  <strong>8비트와 16비트</strong>
  <br />
  8비트 사냥꾼은 키 29픽셀에 8색, 16비트 사냥꾼은 48픽셀에 44색입니다.
</p>

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/styles/handheld.webp" alt="같은 전투를 작은 화면에 맞춰: 사냥꾼은 머리가 크고, 짐승은 둥글고 크림색이다" width="410" />
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/styles/hi-bit.webp" alt="같은 전투를 크고 차분한 픽셀로. 모닥불 빛이 바위와 눈, 인물 위에서 움직인다" width="410" />
  <br />
  <strong>귀여운 휴대용 게임기풍과 Hi-bit</strong>
  <br />
  작은 화면에서도 잘 보이는 큰 머리와 산뜻한 색. 다른 하나는 큰 픽셀 위에서 불빛이 움직입니다.
</p>

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/styles/hd-2d.webp" alt="같은 전투를 깊이가 있는 무대에서: 빛나는 얼음 폭포, 어두운 소나무, 앞쪽에서 흐려지는 눈" width="410" />
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/styles/mobile-rpg.webp" alt="같은 전투를 작은 픽셀로: 긴 털 뭉치, 가죽끈, 가는 선으로 가득한 얼음 폭포" width="410" />
  <br />
  <strong>HD-2D와 모바일 RPG</strong>
  <br />
  픽셀 인물이 진짜 깊이가 있는 무대에 섭니다. 다른 하나는 작은 픽셀로 가죽끈 하나, 털 한 뭉치까지 그렸습니다.
</p>

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/styles/1-bit.webp" alt="같은 전투를 두 가지 색으로만: 크림색과 아주 짙은 남색" width="410" />
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/styles/ink.webp" alt="같은 전투를 종이에 그린 수묵처럼. 검은색과 회색 속에서 불과 허리띠와 칼자국만 붉다" width="410" />
  <br />
  <strong>흑백 두 색과 수묵</strong>
  <br />
  색은 단 두 가지, 중간색은 없습니다. 다른 하나는 픽셀로 그린 붓 자국에 붉은색 하나뿐입니다.
</p>

이 여덟 가지는 저희가 시험해 본 것이지, 고르는 목록이 아닙니다. ASF에는 [정해진 화풍이 없습니다](./docs/playable-games.md#your-world-not-ours). 에이전트가 먼저 여러분 게임의 작은 장소 하나를 서너 가지 화풍으로 그리고, 여러분이 하나를 고르면 그 뒤의 그림은 모두 그것을 따릅니다. [여덟 가지를 만든 방법](./docs/pixel-styles.md#eight-styles-of-one-fight)(영어). 카메라 움직임과 Hi-bit의 움직이는 빛은 ASF가 아니라 저희가 따로 만든 작은 스크립트입니다.

https://github.com/user-attachments/assets/2452fae0-4704-4f11-8a1f-2895732bad3b

<p align="center">
  전투 전체 영상입니다(1분 1초, 소리 있음, 글자는 영어).
</p>

## 영상 속 장면, 하나씩 보기

맨 위 영상에서 보여 준 것을 하나씩 나누어 모았습니다. 그림이 저절로 움직이니 재생을 누를 필요가 없습니다. 아트는 저희가 만들고 있는 게임 HUNDRED BONES(百骸)의 것이고, 연출은 스크립트로 짰습니다.

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/film/layers-en.webp" alt="보름달 아래 보스전이 부채처럼 열한 장으로 펼쳐지고, 원경부터 이펙트까지 차례로 이름과 함께 밝아진 뒤 다시 한 장의 그림으로 합쳐진다" width="820" />
  <br />
  <strong>전투 하나, 레이어 열한 개</strong>
  <br />
  원경, 바닥, 도리이, 나무, 석등, 풀꽃, 달, 보스, 동료, 주인공, 이펙트. 하나씩 떼었다가 다시 합칩니다. <a href="./docs/ko/more.md#v10-새-기능-캐릭터-하나에서-플레이할-수-있는-게임까지">만드는&nbsp;방법</a>
</p>

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/film/shrine-en.webp" alt="붉은 도리이가 있는 같은 신사가 네 번 나온다: 그림, 회색 깊이, 색으로 나타낸 요철, 그리고 달빛과 석등이 비추는 모습" width="410" />
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/film/library.webp" alt="해 질 녘 사막의 무너진 도서관. 카메라가 세 개의 아치로 천천히 다가간다" width="410" />
  <br />
  <strong>평면 그림에 진짜 빛</strong>
  <br />
  신사는 그림, 깊이, 요철, 그리고 빛의 순서입니다. 두 번째 무대는 사막의 도서관입니다.
</p>

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/film/idle.webp" alt="커다란 달을 등지고 주인공이 빛나는 칼을 어깨에 멘 채 물 위에 서 있다. 가슴, 허리, 외투, 머리카락이 숨결에 맞춰 움직인다" width="410" />
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/film/outfits.webp" alt="주인공 열다섯 명이 세 줄로 서 있다. 의상 세 벌에 무기 다섯 종씩, 모두 숨을 쉰다" width="410" />
  <br />
  <strong>서 있어도 숨을 쉽니다</strong>
  <br />
  스카프만이 아니라 온몸이 움직입니다. 의상 3벌과 무기 5종으로 대기 동작이 15가지입니다. <a href="./docs/ko/more.md#숨-쉬는-대기-동작">만드는&nbsp;방법</a>
</p>

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/film/blows.webp" alt="열다섯 명이 무기별로 차례로 공격하고, 마지막에 함께 밤하늘로 뛰어올라 금빛과 푸른 불꽃 속에 내려선다" width="410" />
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/film/effects.webp" alt="어두운 물 위에 이펙트만 나온다: 불의 고리, 초승달 모양의 빛, 푸른 불기둥, 폭발, 부채꼴로 펼친 종이, 떨어지는 태양" width="410" />
  <br />
  <strong>무기마다 다른 한 방</strong>
  <br />
  검, 도, 망치, 창, 부채가 차례로 치고, 마지막에는 15명이 함께 뛰어오릅니다. 불, 빛, 흩날리는 종이는 저마다 따로 만든 이펙트입니다.
</p>

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/film/drawings.webp" alt="칼을 들고 뛰어오르는 그림 여덟 장이 호를 그리며 서 있고, 주인공이 그 순서대로 달려가 내려친다. 망치 공격도 여덟 장으로 똑같이 보여 준다" width="820" />
  <br />
  <strong>동작을 한 장씩</strong>
  <br />
  먼저 여덟 장을 나란히 놓고, 이어서 재생합니다. 모든 프레임을 AI가 그렸습니다. <a href="./docs/ko/more.md#동작은-이렇게-그려집니다">만드는&nbsp;방법</a>
</p>

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/film/great-1.webp" alt="신사에서 돌 거인에게 쓰는 필살기 여섯 가지: 무대만큼 긴 불의 검, 한순간의 연속 베기, 불의 회오리, 하늘에서 떨어지는 검, 달을 가르는 한 칼, 떨어지는 태양" width="410" />
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/film/great-2.webp" alt="도서관에서 딱정벌레에게 쓰는 필살기 네 가지: 교차하는 두 줄기 빛, 종이로 된 칼날, 눈부신 한 번의 찌르기, 종이 폭풍" width="410" />
  <br />
  <strong>필살기 열 가지</strong>
  <br />
  신사에서 여섯, 도서관에서 넷. 빛과 이펙트가 저마다 다릅니다.
</p>

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/film/colossus.webp" alt="돌 거인이 잠들었다가 깨어나 일어선다. 기둥을 쥔 팔, 석등 지붕, 다리가 차례로 부러지고 그때마다 서 있는 모습이 달라진다" width="410" />
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/film/colossus-attacks.webp" alt="거인이 기둥을 내리치고, 땅을 따라 푸른 불을 일으키고, 광선을 쏘고, 돌진하고, 마지막에 푸른 불기둥을 부른다" width="410" />
  <br />
  <strong>석등 거상</strong>
  <br />
  잠들어도 숨을 쉽니다. 팔, 등불, 다리를 부수면 대기 동작도 바뀝니다. 공격은 다섯 가지입니다.
</p>

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/film/beetle.webp" alt="책장을 등딱지로 짊어진 딱정벌레가 뿔, 앞다리, 책장 문을 차례로 잃는다" width="410" />
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/film/beetle-attacks.webp" alt="딱정벌레가 뿔로 찌르고, 모래를 일으키고, 책장을 열어 책을 삼키고, 돌진하고, 마지막에 빛나는 잉크 파도를 일으킨다" width="410" />
  <br />
  <strong>책장을 짊어진 딱정벌레</strong>
  <br />
  뿔, 앞다리, 책장 문이 부러지고, 그때마다 대기 동작도 바뀝니다. 공격은 다섯 가지, 마지막은 잉크 바다입니다.
</p>

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/film/gear.webp" alt="무기 다섯 개가 차례로 물 위에 똑바로 내려서고, 그 위에 작은 아이콘 스물네 개가 나타난다" width="410" />
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/film/companions.webp" alt="작은 동료 아홉이 물 위에 서 있다. 돌여우, 돌매, 등불 정령, 종이 용, 꼬마 대장장이 등이 차례로 공격한다" width="410" />
  <br />
  <strong>장비와 동료</strong>
  <br />
  무기 5종과 아이콘 24개. 동료는 아홉, 저마다 대기 동작과 공격이 있습니다.
</p>

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/film/everyone.webp" alt="딱정벌레, 돌 거인, 주인공, 동료까지 마흔여섯이 물 위에 줄지어 숨을 쉰다. 불이 꺼졌다가 한 줄씩 다시 켜진다" width="820" />
  <br />
  <strong>46가지 대기 동작이 한꺼번에</strong>
  <br />
  영상에 나온 캐릭터를 모두 한 장에 담았습니다.
</p>

## AI 구독은 하나면 충분합니다

Codex, Grok, Antigravity는 어느 하나만으로도 만들 수 있습니다. Claude Code는 지휘를 아주 잘하지만 그림은 못 그리므로, 이 가운데 하나를 함께 씁니다.

아래 네 조합은 같은 완성 스프라이트와 같은 요청(날아차기)을 받았습니다. 손에 쥔 것은 ASF의 가이드뿐입니다.

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/which-ai/fighters.webp" alt="긴 청록색 땋은 머리의 격투가가 뛰어올라 짚 기둥을 차서 두 동강 낸다. 같은 기술의 네 가지 버전: Codex, Grok, Claude와 Codex, Claude와 Codex와 Grok. 처음에는 게임 속도로, 다음에는 천천히" width="820" />
</p>

| 가진 AI | 누가 무엇을 | 이 발차기와 달리기에 든 것 |
|---|---|---|
| **Codex** | 지휘도 그림도 직접. | 그림 6장, 13분 |
| **Grok** | 지휘는 직접, 동작은 자기 영상 모델로. | 영상 3개, 22분 |
| **Claude Code + Codex** | 지휘는 Claude, 그림은 Codex. | 그림 12장, 101분 |
| **Claude Code + Codex + Grok**<br />저희가 가장 추천 | 동작은 Grok 영상을 보고, 한 컷 한 컷은 Codex가 그리고, Claude가 지휘하고 확인. | 그림 13장과 영상 2개, 65분 |
| **Antigravity** | 지휘도 그림도 직접. [다른 캐릭터](./docs/ko/more.md#같은-로봇-세-가지-조합)로 시험했습니다. | 그림 2장, 23분. 그 뒤 이미지 한도가 다 되었습니다 |

한 문장이면 됩니다. 아래 수달 두 마리는 캐릭터부터 도끼질까지 각각 AI 하나가 혼자 만들었습니다. 준 것은 이 한 문장입니다: *"A stout otter lumberjack in a checked shirt with a big axe, true pixel art for a side-view action game: standing and breathing, and one heavy blow with the axe."*

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/which-ai/otters.webp" alt="체크 셔츠를 입은 수달 나무꾼 둘이 도끼로 통나무를 쪼갠다. Codex가 만든 쪽은 듬직하고 노란 모자를 썼고, Grok이 만든 쪽은 날씬하고 모자가 없다" width="820" />
  <br />
  <sub>Codex: 그림 5장, 13분. Grok: 그림 6장과 영상 1개, 30분.</sub>
</p>

<sub>모두 한 번씩만 만들었습니다. 각각 무엇을 할 수 있는지 보여 주려는 것이지 순위가 아닙니다. 무대, 짚 기둥과 통나무, 빛, 타격 효과, 느린 동작은 저희가 더했습니다.</sub>

**추천 조합을 쓰려면** 같은 컴퓨터에서 Codex와 Grok CLI에 로그인하고 Claude Code에 이렇게 말하세요:

```text
Use $video2dsprite and $generate2dsprite on my finished sprite hero.png: [the move, from the
wind-up to the way back to standing]. Take the movement from a Grok clip, then have Codex paint
every drawing clean on the sprite's own dots. Show me the frames you chose before you paint.
```

[AI마다 할 수 있는 것과 없는 것, 추천 조합이 일하는 방식, 모든 숫자와 약점(영어) →](./docs/which-ai.md)

## 빠른 시작

**1. 설치.** 하나를 고르세요.

**네 에이전트에 한 번에**([Node.js](https://nodejs.org/) 필요)

```bash
npx skills add 0x0funky/agent-sprite-forge -g --skill "*" -a claude-code codex
python -m pip install "numpy>=1.26" "Pillow>=10.1" "scipy>=1.11"
```

Grok과 Antigravity는 Codex와 같은 폴더(`~/.agents/skills`)를 읽습니다.

**Claude Code(플러그인)**

```bash
claude plugin marketplace add 0x0funky/agent-sprite-forge --sparse .claude-plugin skills
claude plugin install agent-sprite-forge@agent-sprite-forge
python -m pip install "numpy>=1.26" "Pillow>=10.1" "scipy>=1.11"
```

**Codex(플러그인)**

```bash
codex plugin marketplace add 0x0funky/agent-sprite-forge --sparse .agents/plugins --sparse skills
codex plugin add agent-sprite-forge@agent-sprite-forge
python -m pip install "numpy>=1.26" "Pillow>=10.1" "scipy>=1.11"
```

Node.js가 없거나 한 프로젝트에만 설치하려면: [다른 방법](./docs/tools.md#install)(영어)

**2. 새 세션을 열고** 원하는 것을 말하세요. 에이전트는 로그인되어 있는 Codex, Antigravity, Grok CLI로 그립니다. [API 키](./docs/ko/more.md#생성-경로와-api-키)는 없어도 됩니다.

**3. 만드는 것에 따라 필요한 것:** 영상에는 [ffmpeg](https://ffmpeg.org/) 5.1 이상, HD-2D 전투와 횡스크롤에는 [Blender](https://www.blender.org/download/) 4.2 이상(무료). [모든 요구 사항](./docs/tools.md#requirements)(영어)

## 만들 수 있는 것

<table>
  <tr>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/motion/fox.webp" alt="흰머리에 여우 귀를 한 여검사가 보름달 아래 대숲 나무길에서 몸을 낮췄다가 뛰어올라 칼을 내리친다. 이어서 같은 동작이 천천히 한 번 더" width="400" />
      <br />
      <strong><a href="./docs/ko/more.md#동작은-이렇게-그려집니다">말로 만드는 동작</a></strong>
      <br />
      <sub>무슨 일이 일어나는지 말하면 이미지 모델이 키 포즈와 그 사이의 그림을 그립니다. 영상도 뼈대도 쓰지 않습니다.</sub>
    </td>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/motion/things.webp" alt="줄무늬 차양의 음식 수레와 붉은 지붕의 우물이 돌바닥 광장에서 돌고 등불이 그 둘레를 돈다. 둘 다 조각으로 부서졌다가 다시 합쳐진다" width="400" />
      <br />
      <strong><a href="./docs/ko/more.md#물건은-이렇게-만들어집니다">돌고, 빛을 받고, 부서지는 물건</a></strong>
      <br />
      <sub>그림 한 장이 32개 방향과 한 무더기의 조각이 됩니다.</sub>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/motion/ways.webp" alt="붉은 두건을 쓴 꼬마 대장장이 여덟이 둥글게 서서 동시에 여덟 방향으로 걷고, 등불 하나가 그 사이를 돈다" width="400" />
      <br />
      <strong><a href="./docs/ko/more.md#v11-새-기능-말로-만드는-동작-돌아가는-물건-여덟-방향">여덟 방향</a></strong>
      <br />
      <sub>탑다운 맵에 쓰는 작은 캐릭터. 서 있기와 걷기.</sub>
    </td>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/painter-grass.webp" alt="화가가 키 큰 풀숲에서 수달을 쫓고 풀이 양옆으로 갈라진다. 건초 더미, 루피너스, 연이 걸린 나무" width="400" />
      <br />
      <strong><a href="./docs/ko/more.md#v10-새-기능-캐릭터-하나에서-플레이할-수-있는-게임까지">살아 움직이는 맵과 플레이할 수 있는 게임</a></strong>
      <br />
      <sub>HD-2D 전투, 진짜 깊이가 있는 횡스크롤, 바람과 물과 등불이 있는 맵. 모두 HTML 파일 하나입니다.</sub>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/v040/aria-in-scene.gif" alt="생성된 초원 배경을 Aria가 달리다가 검을 찌르고 다시 달린다" width="400" />
      <br />
      <strong><a href="./docs/ko/more.md#원화-한-장--게임에-바로-쓰는-스프라이트-한-세트">원화 한 장에서 액션 한 세트</a></strong>
      <br />
      <sub>그림 한 장을 승인하면 대기, 걷기, 달리기, 공격, 점프, 피격이 영상 하나씩으로 이어집니다. HD도 픽셀도 됩니다.</sub>
    </td>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/pixel-v07/cast.gif" alt="신사 호위 검사, 떠돌이 여검사, 망치를 든 Forge Bot, 삿갓을 쓴 너구리 요괴가 노을 진 전장에서 대기 중" width="400" />
      <br />
      <strong><a href="./docs/ko/more.md#v07-새-기능-ai-그림을-진짜-픽셀로-v06보다-낫게">AI 그림을 진짜 픽셀로</a></strong>
      <br />
      <sub>모두 같은 격자에 맞춘 진짜 1x 스프라이트. 화풍은 좋아하는 그림 한 장에 맞출 수 있습니다.</sub>
    </td>
  </tr>
</table>

그 밖에: 충돌 정보가 있는 [맵](./docs/maps.md)(Tiled, Godot 4, LDtk로 내보내기), 아이콘, 소품, 이펙트.

**엔진으로**: 캐릭터와 이펙트를 애니메이션과 함께 Godot 4와 Unity로 내보냅니다([방법](./skills/generate2dsprite/references/engine-export.md#manual-import-checklist), 영어). Unity용 가져오기 스크립트가 있어, 메뉴 하나만 고르면 시트가 잘리고 클립이 만들어집니다(Unity 6000.4.4f1에서 확인).

## 이렇게 말하기

대괄호 안을 여러분의 세계로 바꾸세요. 빠진 것은 에이전트가 물어봅니다.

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

[프롬프트 더 보기 →](./docs/prompts.md)

## 일하는 방식

1. **원하는 것을 말합니다.** 빠진 것은 에이전트가 묻고, 크기와 시점과 동작을 정합니다.
2. **AI가 그립니다.** 이미 쓰고 있는 AI면 됩니다. 첫 그림을 승인해야 다음으로 넘어갑니다.
3. **도구가 재고 고칩니다.** 배경, 픽셀 격자, 크기, 색, 타이밍, 미끄러지면 안 되는 발. 다시 그리는 것은 잘못된 한 컷뿐입니다.
4. **엔진에서 쓸 파일이 나옵니다.** 타이밍이 담긴 PNG와 시트, Aseprite, Godot 4, Unity, 웹용 WebM과 MP4, 맵은 Tiled와 LDtk, 플레이할 수 있는 페이지는 HTML 파일 하나.

먼저 알아 둘 것이 세 가지 있습니다. 손과 얼굴은 직접 보세요. 도구는 판단하지 못합니다. 플레이할 수 있는 페이지는 웹 페이지이지 엔진 프로젝트가 아니며, Windows PC 한 대의 Chrome과 Edge에서만 시험했습니다. 무엇이 확인되었고 무엇이 아직인지는 [알려진 제한](./docs/known-limitations.md)(영어)에 있습니다.

## 만든 게임

영상 속 게임 [HUNDRED BONES](https://bones.suixu.ai/?lang=en&from=readme-ko)는 저희 작품입니다. 보스의 어느 부위를 부러뜨릴지 고르고, 그 부위를 벼려서 다음 보스에게 가져갑니다. 아래 세 게임도 저희가 만들었습니다: HD-2D 보스전, 비 오는 밤 항구 거리의 횡스크롤, 짧은 이야기가 있는 탑다운 맵([만든 방법](./docs/ko/more.md#v10-새-기능-캐릭터-하나에서-플레이할-수-있는-게임까지)). 여러분의 게임은 이것들과 닮지 않습니다. ASF에는 정해진 화풍이 없기 때문입니다.

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/giant.webp" alt="여우 여검사가 석등 거인에게 여우불 세 발을 쏜다. 거인의 팔이 들고 있던 기둥과 함께 부러지자 거인은 대신 푸른 불을 뿜고, 그녀는 불을 뛰어넘어 반격한다" width="410" />
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/street.webp" alt="노란 비옷을 입은 소년 배달부가 비 오는 밤의 항구 거리를 달리며 우산으로 개구리와 등불 귀신과 싸운다" width="410" />
  <br />
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/painter-day.webp" alt="밀짚모자를 쓰고 큰 붓을 멘 꼬마 화가가 폭포 아래 나무다리를 건너고, 초원 길에 그림을 그리며 걷다가, 양옆으로 갈라지는 키 큰 풀숲으로 들어간다" width="410" />
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/painter-night.webp" alt="어두운 숲에서 화가가 등불꽃 발치에 빛을 그리자 꽃이 열리며 빛나고 주변의 색이 돌아온다" width="410" />
  <br />
  ▶ 다른 영상: <a href="https://github.com/0x0funky/agent-sprite-forge/releases/tag/v1.1.0">v1.1에서 새로워진 것(75초)</a> · <a href="https://github.com/0x0funky/agent-sprite-forge/releases/tag/v1.1.2">AI마다 할 수 있는 것(66초)</a> · <a href="https://github.com/0x0funky/agent-sprite-forge/releases/tag/v1.0.0">이 세 게임(1분 43초)</a>
</p>

<p align="center">
  <a href="./docs/showcase.md"><img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/which-ai/earlier.webp" alt="이전 작품 셋: 용암 바위 사이에 선 여우 마법사, 강이 흐르는 타워 디펜스 맵, 폐허가 된 성에서 얼음 용과 마주한 일행" width="820" /></a>
  <br />
  <a href="./docs/showcase.md">이전 게임과 소재 →</a>
</p>

## 모든 페이지

| 페이지 | 내용 |
|---|---|
| [더 보기: 버전별 새 기능](./docs/ko/more.md) | 한국어: v1.2, v1.1, v1.0, v0.7, v0.6, v0.5, v0.4의 방법과 그림, 생성 경로와 API 키 |
| [Which AI do you have?](./docs/which-ai.md) | 모든 비교, 숫자와 약점(여기부터 영어) |
| [Moves from words, idles that breathe, things that turn, eight directions](./docs/moves-things-directions.md) | v1.1 새 기능. 대기 동작은 v1.2부터 |
| [From one hero to a playable game](./docs/playable-games.md) | v1.0 새 기능: HD-2D 전투, 횡스크롤, 살아 움직이는 맵 |
| [Pixel styles](./docs/pixel-styles.md) | 여덟 가지 화풍을 만든 방법, 진짜 픽셀, pixel looks, hibit와 그 이펙트 |
| [One still, a whole set of actions](./docs/sprite-sets.md) | 영상을 쓰는 방법을 차례대로, 그리고 엔진 내보내기 |
| [Maps](./docs/maps.md), [Routes and API keys](./docs/routes-and-keys.md), [Privacy](./docs/privacy.md), [Tools](./docs/tools.md), [Prompts](./docs/prompts.md) | 맵, 생성 경로와 키, 도구와 요구 사항, 그대로 쓰는 프롬프트 |
| [Games and pieces from earlier releases](./docs/showcase.md) | 게임 시제품, 이펙트 시트, 코드로 그린 소재 |
| [Live tests](./docs/validation-2026-12-27.md), [Known limitations](./docs/known-limitations.md) | 시험한 것과 시험하지 않은 것 |

## 라이선스와 크레딧

**라이선스:** MIT. [LICENSE](./LICENSE) 참고. 이 저장소의 코드와 문서에 적용되며, 이것으로 생성한 것에는 적용되지 않습니다. AI 모델이 만든 이미지와 영상은 그 제공사의 약관을 따릅니다. 본인 것이 아닌 캐릭터나 실존 인물을 따라 그리거나 프롬프트로 만들지 마세요.

**서드파티:** 선택 사항인 픽셀 이펙트 경로는 Patch가 만든 [pixelfx](https://github.com/patch-gg/pixelfx)를 실행합니다. MIT 라이선스의 독립 프로젝트로 직접 clone해서 쓰며, 여기에는 포함되어 있지 않습니다. 내보낼 때마다 `CREDITS.txt`가 생기므로 프레임과 함께 보관하고 게임에 pixelfx 크레딧을 표기하세요. pixelfx는 Hugo Duprez의 Sprite Fusion 픽셀 아트 VFX(MIT)와 rehan-remade의 Hollow Crown(MIT)에도 크레딧을 표기합니다. hibit 그림에 쓴 이펙트의 출처는 [CREDITS-pixelfx.txt](https://github.com/0x0funky/agent-sprite-forge/blob/media/src/hibit/CREDITS-pixelfx.txt)에 있습니다. 자세한 내용은 [THIRD_PARTY_NOTICES.md](./THIRD_PARTY_NOTICES.md).

## 스타 추이

<a href="https://www.star-history.com/?repos=0x0funky%2Fagent-sprite-forge&type=date&legend=top-left">
 <picture>
   <source media="(prefers-color-scheme: dark)" srcset="https://api.star-history.com/chart?repos=0x0funky/agent-sprite-forge&type=date&theme=dark&legend=top-left" />
   <source media="(prefers-color-scheme: light)" srcset="https://api.star-history.com/chart?repos=0x0funky/agent-sprite-forge&type=date&legend=top-left" />
   <img alt="Star History Chart" src="https://api.star-history.com/chart?repos=0x0funky/agent-sprite-forge&type=date&legend=top-left" />
 </picture>
</a>

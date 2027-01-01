# 더 보기: 버전별 새 기능

[README](../../README.ko.md) · 이 페이지는 README에서 옮겨 온 것이며, 내용은 바꾸지 않았습니다.

## 원화 한 장 → 게임에 바로 쓰는 스프라이트 한 세트

**Claude Code**(플러그인), **Codex**, **Grok**, **Antigravity**용 에이전트 skills입니다. 에이전트가 가장 좋은 이미지 생성 경로로 원화(master still) 한 장을 만들고, 그 원화에서 액션마다 image-to-video 영상을 하나씩 생성합니다. 결정적인 Python 도구가 각 액션을 검사, 키잉, 정렬, 루프 선택, 리타임, 마무리(finish), 패키징해 Godot, Aseprite, 웹 게임으로 넘깁니다.

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/v040/aria-set.gif" alt="Aria의 여섯 액션을 실제 타이밍으로 재생: idle, 걷기, 달리기 루프와 공격, 점프, 피격 원샷" width="600" />
  <br />
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/v040/aria-in-scene.gif" alt="생성된 초원 배경을 Aria가 달리다가 검을 찌르고 다시 달린다" width="760" />
  <br />
  <em>원화 한 장(로컬 Codex CLI로 생성) → 액션마다 Grok image-to-video → 여섯 액션. 모든 프레임은 2026-10-06 실제 실행의 출력입니다.</em>
</p>

## v1.1 새 기능: 말로 만드는 동작, 돌아가는 물건, 여덟 방향

지금까지 캐릭터의 동작은 모두 영상 하나에서 시작했습니다. 이제는 **이미지 모델이 동작 자체를 설계**할 수 있습니다. 무슨 일이 일어나는지 말해 주면 먼저 핵심 그림을 그리고, 그다음 사이 그림을 그립니다. 도구는 그 모두를 여러분 스프라이트의 크기, 색, 픽셀에 맞춥니다. 영상도 뼈대도 필요 없습니다. 그림만으로는 잘 안 되던 두 가지에는 전용 도구가 생겼습니다: **돌아가고, 빛을 받고, 부서지는 수레나 우물이나 상자**, 그리고 **여덟 방향으로 걷는 작은 캐릭터**입니다.

<table>
  <tr>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/motion/lion.webp" alt="이끼 낀 돌사자가 붉은 목줄과 금방울을 달고 해 질 녘 신사 마당으로 걸어 들어와 앞발을 들어 구르자 먼지가 인다" width="410" />
      <br />
      <strong>뒤바뀌지 않는 네 다리</strong>
      <br />
      <sub>걷기를 그리는 동안 다리마다 다른 표시 색을 입히고, 나중에 원래 색으로 되돌립니다. 그래서 가까운 다리와 먼 다리가 서로 바뀌지 않습니다.</sub>
    </td>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/motion/fox.webp" alt="흰머리에 여우 귀를 한 여검사가 보름달 아래 대숲 나무길에서 몸을 낮췄다가 뛰어올라 칼을 내리친다. 이어서 같은 동작이 천천히 한 번 더" width="410" />
      <br />
      <strong>그림 13장으로 뛰어 베기</strong>
      <br />
      <sub>처음은 게임 속도, 다음은 네 배 느리게. 손은 먼저 색 장갑을 끼워 그리고, 그다음 하나씩 크게 다시 그렸습니다.</sub>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/motion/things.webp" alt="줄무늬 차양의 음식 수레와 붉은 지붕의 우물이 돌바닥 광장에서 돌고 등불이 그 둘레를 돈다. 둘 다 조각으로 부서졌다가 다시 합쳐진다" width="410" />
      <br />
      <strong>돌아가고, 빛을 받고, 부서진다</strong>
      <br />
      <sub>둘에 그림은 한 장뿐입니다. 모든 방향과 빛과 조각은 형태에서 계산합니다.</sub>
    </td>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/motion/ways.webp" alt="붉은 두건을 쓴 꼬마 대장장이 여덟이 둥글게 서서 동시에 여덟 방향으로 걷고, 등불 하나가 그 사이를 돈다" width="410" />
      <br />
      <strong>한 캐릭터, 여덟 방향</strong>
      <br />
      <sub>그리는 것은 다섯 방향, 나머지 셋은 좌우 반전입니다. 머리와 얼굴은 모든 걸음에서 같습니다.</sub>
    </td>
  </tr>
</table>

<sub>뒤의 장소는 각각 그림 한 장입니다. 먼지와 등불과 그림자는 이 소개용으로 스크립트가 넣었습니다.</sub>

▶ [v1.1 영상 보기](https://github.com/0x0funky/agent-sprite-forge/releases/tag/v1.1.0) (75초, 소리 있음)

| 요청 | 이전 | 지금 |
|---|---|---|
| 공격이나 점프 | 영상을 만들고 깨진 프레임을 다시 그림 | 말에서 핵심 그림 여섯 장, 그다음 사이 그림. 영상은 필요 없음 |
| 네 발 괴물 | 다리는 영상이 그려 주는 대로 | 그리는 동안 다리마다 색이 있어, 가까운 다리는 끝까지 가까운 다리 |
| 수레, 우물, 상자 | 한쪽에서 본 그림 한 장 | 그림 한 장에서 32개 방향. 게임의 등불을 받고, 조각조각 부서짐 |
| 맵 위의 사람 | 앞, 뒤, 옆 | 여덟 방향. v1.0의 살아 움직이는 탑다운 맵에서도 사용 |

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/motion/map.webp" alt="꼬마 대장장이가 석회를 바른 집들과 빛나는 물이 담긴 등불 사이로 바닷속 마을을 위아래, 옆, 비스듬히 걷는다" width="640" />
  <br />
  <em>v1.0 때 다른 에이전트가 만든 바닷속 마을을 걷는 대장장이. 맵 파일은 한 줄만 바꾸면 됩니다.</em>
</p>

### 동작은 이렇게 그려집니다

<table>
  <tr>
    <td align="center" width="33%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/motion/move-1.webp" alt="초록 바탕에 그린 여섯 자세: 몸을 낮춘 때부터 착지까지의 여우 여검사. 소매는 파랑과 노랑, 장갑은 보라와 하늘색" width="270" />
      <br />
      <strong>1. 말에서 핵심 그림 여섯 장</strong>
      <br />
      <sub>이미지 모델은 완성된 스프라이트를 보면서 무슨 일이 일어나는지 읽습니다. 장갑과 소매에 표시 색을 입혀 두 손을 구별합니다.</sub>
    </td>
    <td align="center" width="33%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/motion/move-2.webp" alt="같은 여섯 자세를 다시, 조금 더 크고 네모난 픽셀로 깨끗하게" width="270" />
      <br />
      <strong>2. 같은 여섯 장을 스프라이트의 칸에 맞춰</strong>
      <br />
      <sub>도구가 크기를 맞추고, 이미지 모델이 깨끗하게 다시 그립니다.</sub>
    </td>
    <td align="center" width="33%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/motion/move-3.webp" alt="작은 창 스물네 개에 손이 하나씩, 대부분 칼자루를 쥐고 있다" width="270" />
      <br />
      <strong>3. 손을 하나씩, 크게 한 번 더</strong>
      <br />
      <sub>장갑이 물건을 쥔 손이 됩니다.</sub>
    </td>
  </tr>
</table>

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/motion/move-4.webp" alt="완성된 뛰어 베기 열세 장: 서기, 낮추기, 도약, 칼을 머리 위로 든 공중, 내리치기, 낮은 착지, 다시 서기. 옷은 다시 붉은색이다" width="820" />
  <br />
  <em><strong>4. 완성: 그림 13장.</strong> 도구가 표시 색을 원래대로 돌리고, 발을 땅에 맞추고, 장마다 시간을 정했습니다.</em>
</p>

에이전트는 모든 그림을 확대해서 보고, 잘못된 것만 다시 그리게 합니다. 도구는 눈이 놓치는 것을 잽니다: 미끄러지는 발, 15 % 커진 몸, 두 개가 된 팔.

### 숨 쉬는 대기 동작

v1.2 새 기능입니다. 지금까지의 대기 동작은 몸 전체가 한 칸 오르내리거나, 목도리만 흔들리고 몸은 멈춰 있었습니다. 이제는 이미지 모델이 깊은 숨을 한 번 그립니다. 무릎, 허리, 가슴, 어깨, 팔이 모두 움직입니다. 도구가 완성된 머리와 발을 그 위에 다시 얹기 때문에 얼굴은 모든 그림에서 같은 픽셀입니다. 돌 거상은 돌을 하나도 다시 그리지 않고, 각각 어디로 가는지만 그림에서 읽어 냅니다.

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/motion/idle.webp" alt="나무 가면을 쓰고 갈기가 타오르는 회색 늑대가 밤의 눈길에 두 번 서 있다. 왼쪽은 불만 움직이고 오른쪽은 온몸으로 숨을 쉰다" width="768" />
  <br />
  <em>왼쪽은 이전, 불만 움직입니다. 오른쪽은 지금. 그림 네 장, 모두 말로 그렸습니다.</em>
</p>

아랫부분에서 움직이는 비율: 여전사 0 → 82 %, 돌 거상 12 → 80 %, 네 발 늑대 0 → 87 %. 주인공, 동료, 보스를 위한 것입니다. 작은 캐릭터는 그림이 들지 않는 기존 호흡으로 충분합니다. 안내: [living-idle.md](../../skills/generate2dsprite/references/living-idle.md)(영어).

### 물건은 이렇게 만들어집니다

<table>
  <tr>
    <td align="center" width="33%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/motion/thing-1.webp" alt="수레와 우물의 민무늬 형태: 앞, 옆, 위" width="270" />
      <br />
      <strong>1. 형태는 에이전트가 세운다</strong>
      <br />
      <sub>단순한 입체뿐입니다. 수레는 22개, 우물은 8개.</sub>
    </td>
    <td align="center" width="33%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/motion/thing-2.webp" alt="같은 방향을 그린 그림: 널빤지, 쇠못, 줄무늬 차양, 지붕널, 이끼 낀 돌, 구리 주전자" width="270" />
      <br />
      <strong>2. 그 위에 그림 한 장</strong>
      <br />
      <sub>널빤지, 줄무늬, 이끼는 모두 이미지 모델이 그립니다.</sub>
    </td>
    <td align="center" width="33%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/motion/thing-3.webp" alt="완성된 수레와 우물을 각각 네 방향에서" width="270" />
      <br />
      <strong>3. 어느 방향에서든</strong>
      <br />
      <sub>칸마다 자기가 향한 방향을 알고 있어서, 등불 하나가 모두를 비춥니다.</sub>
    </td>
  </tr>
</table>

여덟 방향 캐릭터도 같은 방법입니다. 관절이 있는 단순한 몸을 만들고, 서 있는 모습과 걷는 모습을 그리게 한 다음, 몸의 부위별로 다시 읽어 들입니다.

### 같은 로봇, 세 가지 조합

같은 스프라이트와 같은 요청(두 손으로 망치를 들어 한 번에 내리치기)을 가이드만 받은 에이전트 셋에게 한 번씩 맡겼습니다. 차이를 보여 주려는 것이지 순위가 아닙니다.

<table>
  <tr>
    <td align="center" width="33%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/motion/robot-1.webp" alt="녹슨 로봇이 두 손으로 큰 망치를 들어 올려 땅을 내리친다" width="270" />
      <br />
      <strong>지휘는 Claude Opus 5.6, 그림은 Codex</strong>
      <br />
      <sub>17컷, 그림 10장, 64분. 동작이 가장 크고, 시간은 대부분 수정에 들었습니다.</sub>
    </td>
    <td align="center" width="33%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/motion/robot-2.webp" alt="녹슨 로봇이 두 손으로 큰 망치를 들어 올려 땅을 내리친다" width="270" />
      <br />
      <strong>Codex만</strong>
      <br />
      <sub>10컷, 그림 4장, 8분. 깔끔하고, 두 발은 계속 땅에 붙어 있습니다.</sub>
    </td>
    <td align="center" width="33%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/motion/robot-3.webp" alt="녹슨 로봇이 두 손으로 큰 망치를 들어 올려 땅을 내리친다" width="270" />
      <br />
      <strong>Antigravity만</strong>
      <br />
      <sub>8컷, 그림 2장, 23분. 그 뒤 이미지 한도가 다 되어 키 포즈 사이의 그림이 없습니다.</sub>
    </td>
  </tr>
</table>

### Codex만으로 세 가지 모두

새 에이전트 셋에게 더 맡겼습니다. 모두 Codex(GPT-6.3 Astra)이고, 가이드와 요청 하나만 받아 한 번씩 만들었습니다. 지휘도 그림도 Codex이므로 이 구독 하나로 세 가지를 모두 만들 수 있습니다.

<table>
  <tr>
    <td align="center" width="33%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/motion/codex-1.webp" alt="마녀가 빗자루를 모자 위로 치켜들었다가 크게 내디디며 오른쪽으로 휘두른다" width="270" />
      <br />
      <strong>마녀의 빗자루</strong>
      <br />
      <sub>13컷, 그림 5장, 11분. 돌아오는 동작에서 빗자루가 조금 짧아집니다.</sub>
    </td>
    <td align="center" width="33%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/motion/codex-2.webp" alt="황동 띠를 두른 배의 대포가 한 바퀴 돌고, 산산조각 났다가 다시 합쳐진다" width="270" />
      <br />
      <strong>배의 대포</strong>
      <br />
      <sub>그림 한 장으로 32방향과 조각 16개, 6분. 포신에 작은 검은 점이 남아 있습니다.</sub>
    </td>
    <td align="center" width="33%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/motion/codex-3.webp" alt="주황색 바이저를 쓴 우주비행사 여덟이 두 줄로 동시에 여덟 방향으로 걷는다" width="270" />
      <br />
      <strong>우주비행사</strong>
      <br />
      <sub>여덟 방향, 서기와 걷기, 그림 6장, 8분. 헬멧의 빛은 좌우가 바뀝니다.</sub>
    </td>
  </tr>
</table>

### 새 방법에 필요한 것

- **필요한 것**: 이미지 경로 하나. 저희는 Codex CLI(구독)를 썼습니다. 영상 경로도 Blender도 필요 없습니다.
- **그림과 시간**: 돌사자, 걷기와 발 구르기: 17장. 뛰어 베기: 13장, 그중 7장 사용. 수레와 우물: 합쳐서 3장. 대장장이: 7장. 버린 그림과 시험용 그림도 센 수입니다. 한 장에 약 1분이 걸렸습니다.
- **결과물**: 낱장 그림과, 영상 방식과 같은 `clips.json`(시간과 이벤트). 그래서 뒤의 과정은 그대로입니다: 검토 페이지, Aseprite, Godot(이렇게 만든 다섯 세트를 Godot 4.5.1에서 불러와 확인), 웹 게임, v1.0의 플레이 페이지. 돌아가는 물건과 여덟 방향 캐릭터에는 노멀 맵도 딸려 옵니다.
- **그대로인 것**: 액션 한 세트는 지금처럼 액션마다 영상 하나가 기본입니다. Grok만 쓰는 분도 영상 방식을 계속 쓰세요. 시험해 보니 형태 그림을 따르지 않았습니다. Pixel looks, hibit, HD도 그대로입니다.
- **생기는 실수**: 이미지 모델은 어긋납니다: 첫 핵심 그림은 다리가 스프라이트보다 길었고, 손이 셋인 그림이 한 장 있었고, 한 줄이 통째로 작게 그려진 적도 있습니다. 크기, 칸, 미끄러지는 발은 도구가 알려 줍니다. 손과 얼굴은 눈으로 봐야 합니다. [모든 숫자](../validation-2026-12-27.md), [제한](../known-limitations.md)(영어).
- **저희 발명이 아닌 것**: 핵심 그림부터 그리는 것은 애니메이션만큼 오래된 방법이고, 물건을 얇게 썰어 쌓는 것도 오래된 기법이며, 자세를 잡은 인형을 본으로 주는 것도 흔한 방법입니다([안내](../../THIRD_PARTY_NOTICES.md)). 여기의 코드, 글, 캐릭터는 저희 것입니다.
- **시험한 환경**: Windows PC 한 대, 에이전트는 Claude Opus 5.6. 그다음 가이드만 받은 새 에이전트 아홉이 시험했습니다. Claude Sonnet 5.6 셋은 요리사, 양봉가, 나룻배와 우편함을, 나머지 여섯은 위의 로봇, 마녀, 대포, 우주비행사를 만들었습니다. 막혔던 곳은 고쳤습니다.

바로 쓸 수 있는 프롬프트는 [English README](../prompts.md#painted-moves-turning-things-eight-directions)에 있습니다. 가이드(영어): [그려서 만드는 동작](../../skills/generate2dsprite/references/painted-motion.md), [돌아가는 물건](../../skills/generate2dsprite/references/turning-things.md), [여덟 방향](../../skills/generate2dsprite/references/eight-directions.md). 이참에 고친 작은 문제들은 [변경 기록](../../CHANGELOG.md)에 있습니다.

## v1.0 새 기능: 캐릭터 하나에서, 플레이할 수 있는 게임까지

ASF가 지금까지 주던 것은 부품이었습니다: 스프라이트, 맵, 루프. 이제 에이전트가 통째로 플레이할 수 있는 것 세 가지를 만들 수 있습니다: **HD-2D 보스전**, **진짜 깊이가 있는 횡스크롤 스테이지**, 그리고 **살아 움직이는 탑다운 맵**. 결과물은 HTML 파일 하나이고, 브라우저로 열면 바로 플레이할 수 있습니다. 게시할 영상도 같은 페이지에서 녹화합니다. 아래 세 게임은 저희가 직접 만든 것으로, 이 방법으로 어디까지 되는지 보여 줍니다. 도구는 여기서 정리해 냈습니다.

<p align="center">
  <a href="https://github.com/0x0funky/agent-sprite-forge/releases/tag/v1.0.0"><img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/film-poster-en.webp" alt="영상의 마지막 장면: 밤의 신사 앞 금색 1.0, 석등 거인, 나무가 자란 곰, 세 게임의 주인공과 대장장이 로봇" width="820" /></a>
  <br />
  <em>▶ <a href="https://github.com/0x0funky/agent-sprite-forge/releases/tag/v1.0.0">v1.0 영상 보기</a>(1분 43초, 영어판과 중국어판). 게임 장면은 모두 실제로 돌아가는 게임을 녹화한 것입니다.</em>
</p>

| 요청 | 이전 | 지금 |
|---|---|---|
| 전투 | 평평한 배경 그림 앞에 선 스프라이트 | 그림으로 지은 3D 무대에 진짜 조명. 보스는 팔이나 다리가 부서지고, 그 뒤로는 싸우는 방식이 달라짐 |
| 횡스크롤 | 겹쳐서 흐르는 평평한 레이어 | 진짜 깊이가 있는 집들. 발코니, 처마, 등불이 앞으로 나와 그림자를 드리우고, 지나가는 사람에게도 빛이 닿음 |
| 탑다운 맵 | 타일, 또는 아무것도 움직이지 않는 그림 한 장 | 풀, 나무, 천, 물이 한 줄기 바람에 움직이고, 사람이 지나가면 풀이 갈라짐. 밤은 등불이 비춤. 사물 뒤와 나무 아래로도 걸을 수 있음 |
| 공격 동작 | 영상 프레임을 그대로 사용: 테스트에서 12장 중 4장이 깨짐 | 깨진 프레임을 스스로 찾아 그것만 다시 그림: 12장 모두 온전함 |

<table>
  <tr>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/nine-tails.webp" alt="여우 여검사가 불꽃에 싸인 거대한 구미호를 불러내 돌 거인을 꿰뚫고 쓰러뜨린다" width="410" />
      <br />
      <strong>마무리 필살기</strong>
    </td>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/library.webp" alt="해 질 녘 사막의 무너진 도서관에서 여우불이 거대한 딱정벌레 등의 책장 문을 날려 버린다" width="410" />
      <br />
      <strong>두 번째 전투: 사막의 도서관</strong>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/rooftops.webp" alt="배달부가 우산을 펴고 보름달 앞의 어두운 물 위를 활공해 지붕에 내려앉아 등불 귀신을 벤다" width="410" />
      <br />
      <strong>물 위를 건너서</strong>
    </td>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/boss.webp" alt="오래된 성문 앞 부두에서 배달부가 거대한 아귀와 싸운다" width="410" />
      <br />
      <strong>거리 끝의 보스</strong>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/painter-grass.webp" alt="화가가 키 큰 풀숲에서 수달을 쫓고 풀이 양옆으로 갈라진다. 건초 더미, 루피너스, 연이 걸린 나무" width="410" />
      <br />
      <strong>키 큰 풀숲으로</strong>
    </td>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/painter-home.webp" alt="밤의 마을: 창문과 가로등이 빛나고, 모두가 우물가에 모여 있고, 어둠 속에서 폭포가 떨어진다" width="410" />
      <br />
      <strong>같은 마을의 밤</strong>
    </td>
  </tr>
</table>

**만들어지는 것은 여러분의 세계이지, 저희 것이 아닙니다.** 위의 게임은 템플릿이 아닙니다. ASF에는 정해진 화풍이 없습니다. 가이드에는 베낄 색도 문장도 없이 여러분이 답할 질문만 있고, 도구는 평범한 흰 낮빛에서 시작합니다. 그래서 에이전트가 가장 먼저 만드는 것은 게임 속 작은 장소 하나를 서로 아주 다른 서너 가지 그림체로 그린 그림입니다. 하나를 고르면 그 뒤의 모든 그림이 그것을 따릅니다.

<table>
  <tr>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/yours-manner-poster.webp" alt="윤곽선 없이 부드러운 회색으로 그린 배 집과 기중기, 사프란색 외투를 입고 달리는 사람" width="410" />
      <br />
      <strong>포스터 물감</strong>
    </td>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/yours-manner-linocut.webp" alt="같은 장소를 판화로: 검은 이음매, 새긴 자국, 종이의 흰색이 눈, 색은 주황 외투 하나" width="410" />
      <br />
      <strong>세 가지 색 판화</strong>
      <br />
      <sub>선택된 것</sub>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/yours-manner-toy.webp" alt="같은 장소를 코발트 블루 위의 통통한 나무 장난감으로" width="410" />
      <br />
      <strong>색칠한 나무 장난감</strong>
    </td>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/yours-manner-wool.webp" alt="같은 장소를 줄지은 털실 땀으로" width="410" />
      <br />
      <strong>털실 자수</strong>
    </td>
  </tr>
</table>

정말 똑같아지지 않을까요? 새 에이전트 셋에게 짧은 요청 하나씩과 이 가이드만 주었고, 아무도 돕지 않았습니다:

<table>
  <tr>
    <td align="center" width="33%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/yours-desert.webp" alt="한낮의 사막 시장: 석류색 외투를 입고 머리에 흰 비둘기를 얹은 소녀가 수박이 떠 있는 수로와 낙타, 수박 좌판을 지나 걷는다" width="270" />
      <br />
      <strong>“한낮의 사막 시장”</strong>
      <br />
      <sub>그림 22장, 36분</sub>
    </td>
    <td align="center" width="33%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/yours-snow.webp" alt="판화 같은 눈 내리는 항구: 주황 외투를 입은 소녀가 뒤집힌 배로 만든 집과 얼음 속에 언 등불, 기중기 앞을 달린다" width="270" />
      <br />
      <strong>“눈 내리는 항구”</strong>
      <br />
      <sub>그림 26장, 35분</sub>
    </td>
    <td align="center" width="33%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/yours-sea.webp" alt="깊은 청록빛 바다 밑 도시: 주홍 부표를 멘 작은 잠수부가 회칠한 집과 해류로 도는 풍차, 모래 위 빛 그물 사이를 걷는다" width="270" />
      <br />
      <strong>“바다 밑 도시”</strong>
      <br />
      <sub>그림 22장, 37분</sub>
    </td>
  </tr>
</table>

같은 한 문장을 세 번 주면 어떨까요? 처음에는 세 마을 중 둘이 같은 게임처럼 보였습니다. 이제 말하지 않은 부분은 제비뽑기로 정합니다. 다시 세 번 해 보니 셋은 전혀 닮지 않았습니다.

다른 문장 “브라우저에서 걸어 다닐 수 있는 작은 섬을 만들어 줘”도 새 에이전트 셋에게 주었습니다. 한 줄이 에이전트 하나입니다. 만들기 시작하기 전에 이런 그림 네 장 가운데 하나를 고르게 됩니다.

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/yours-islands.webp" alt="세 줄로 놓인 작은 그림 열두 장. 첫째 줄: 바닷새의 섬, 두꺼운 마른 해초 지붕을 얹은 판자 오두막. 둘째 줄: 기와로만 지은 섬과 짓다 만 다리. 셋째 줄: 배의 철판으로 만든 묘지 섬. 한 줄의 네 장은 같은 곳을 네 가지 그림체로 그린 것" width="820" />
</p>

그래도 같은 점은 있습니다. 바람, 물, 등불은 모든 프로젝트에서 같은 코드이고, 그림은 같은 이미지 모델에서 나옵니다. 무엇을 부탁받았고, 무엇을 만들었고, 도구의 어떤 결함을 찾았는지(모두 고쳤습니다)는 [여기](../worlds-2026-12-24.md)에 적었습니다.

**평면도 한 장에서, 걸어 들어갈 수 있는 맵까지.** 평면도에는 비용이 들지 않으므로 에이전트는 길이 맞을 때까지 고쳐 그립니다. 그다음 이미지 모델이 땅을 한 조각씩 덧그리고, 서 있거나 자라는 것은 하나씩 따로 그립니다. `top_down.py`가 모두를 진짜 픽셀로 읽어 조립하고, 갈 수 없는 곳을 알려 주고, 페이지로 만듭니다. Blender는 필요 없습니다. 같은 맵을 Tiled, Godot, LDtk용 데이터로도 내보낼 수 있지만, 그쪽에는 바람과 빛이 없습니다.

<table>
  <tr>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/map-plan.png" alt="다섯 가지 단색으로 그린 지도: 길, 광장, 절벽, 텃밭, 시냇물은 순수한 파랑" width="410" />
      <br />
      <strong>1. 평면도는 에이전트가 그림</strong>
    </td>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/map-ground.webp" alt="같은 지도를 땅으로 그린 것: 풀밭, 흙길, 돌바닥 광장, 절벽. 시냇물은 아직 파랑" width="410" />
      <br />
      <strong>2. 그 위에 땅을 그림</strong>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/map-things.webp" alt="마젠타 바탕 위의 작은 물건 열여덟 개: 통, 상자, 바구니, 화분, 벌통, 새집, 허수아비" width="410" />
      <br />
      <strong>3. 그 위에 서는 것은 하나씩 그림</strong>
    </td>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/map-in-the-game.webp" alt="게임 화면: 화가가 다리를 건너고, 아래로 물이 흐르고, 나무 사이로 햇빛이 길에 떨어진다" width="410" />
      <br />
      <strong>4. 게임 속에서</strong>
    </td>
  </tr>
</table>

**그림 한 장에서 진짜 깊이를.** 같은 이미지 모델이 세 장을 그립니다: 집의 정면, 그 깊이, 빛나는 곳만 남긴 그림. 세 장이 정확히 겹치기 때문에 손으로 모델링할 필요가 없습니다. `side_view.py`가 그림을 깊이대로 진짜 픽셀로 나누고, Blender가 거리 전체의 빛을 한 번 계산하고, 플레이하는 동안 페이지가 그것을 합칩니다.

<table>
  <tr>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/front-painting.png" alt="등불 가게의 정면. 고른 빛으로 마젠타 바탕에 그려져 있다" width="410" />
      <br />
      <strong>1. 집의 정면, 고른 빛으로</strong>
    </td>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/front-depth.png" alt="같은 가게의 회색 그림: 등불과 처마 끝은 거의 흰색, 안쪽 방은 거의 검은색" width="410" />
      <br />
      <strong>2. 깊이: 밝을수록 가까움</strong>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/front-light.png" alt="같은 그림에서 창살과 등불만 남기고 모두 검게 한 것" width="410" />
      <br />
      <strong>3. 빛나는 곳만</strong>
    </td>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/front-in-the-game.webp" alt="게임 속 밤의 등불 가게: 어두운 가게 앞에서 등불이 빛나 젖은 판자를 비추고 비가 내린다" width="410" />
      <br />
      <strong>4. 게임 속에서</strong>
    </td>
  </tr>
</table>

**공격 동작의 그림이 깨지지 않습니다.** `pixel_motion.py`가 영상 모델이 망가뜨린 프레임을 스스로 표시하고, 그것만 다시 그립니다. 나머지는 영상의 프레임 그대로입니다. 보통의 픽셀 캐릭터에서는 이제 이것이 기본입니다. 공격 동작에서만 시험했고 걷기와 대기는 아직입니다.

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/playable/strike-torn.png" alt="우산 공격의 네 프레임을 위아래 두 줄로. 위는 얼굴이 뭉개지고 코트가 갈색 덩어리로 부서지고 흰 호가 붙어 있다. 아래는 같은 네 순간이 온전하고 깨끗하다" width="820" />
  <br />
  <em>한 공격의 네 프레임. 위는 영상 모델이 만든 그대로, 아래는 다시 그린 뒤 스프라이트 자신의 픽셀 격자로 읽어 들인 것.</em>
</p>

- **필요한 것:** 이미지 생성 경로, 동작용 영상 생성 경로, Chrome 또는 Edge. 전투와 횡스크롤에는 [Blender](https://www.blender.org/download/) 4.2 이상(무료)도 필요하며, 없으면 이 둘은 이전처럼 평평한 배경 그림이나 평평한 레이어가 됩니다. 탑다운 맵에는 Blender가 필요 없습니다.
- **얻는 것:** 14~21 MB의 HTML 파일 하나와 영상. 웹 페이지이며 Godot나 Unity 프로젝트가 아닙니다. 그림은 옮길 수 있고 탑다운 맵은 데이터로 옮길 수 있지만, 빛과 바람은 아직입니다.
- **시간과 비용:** 항구 거리와 보스는 약 2시간, 그림 136장, 영상 19개. 도서관 전투는 3시간 미만. 꼬마 화가(맵 네 장과 4분 반짜리 이야기)는 4시간 20분, 그림 112장, 영상 15개. 가이드만 받은 새 에이전트는 세 번째 거리(가을 산마을, 보스 없음)를 29분, 그림 12장으로 만들었습니다. API 비용은 없고, 저희의 Codex와 Grok 구독을 썼습니다.
- **누가 무엇을 만들었나:** Claude Opus 5.6이 설계, 무대, 빛, 게임, 효과음. Codex CLI의 이미지 모델이 모든 그림. Grok이 동작의 바탕이 된 영상. GPT-6.3 Astra가 세 게임의 음악과 화가 게임의 효과음이며, 이것들은 ASF가 만들지 않습니다.
- **Windows PC 한 대(RTX 4090)의 Chrome과 Edge에서, Claude Opus 5.6 에이전트로만 시험했습니다.** 석등 거인, 배달부, 화가는 먼저 각자의 스크립트로 만들었고 거기서 도구를 정리했습니다. 도서관 전투는 그 도구로 만들었고, 항구 거리와 화가의 마을도 도구로 다시 만들어 보았습니다. 적, 보스, 대화, 이야기는 게임마다의 스크립트이고, ASF가 만드는 것은 장소와 빛과 움직임입니다.
- 자세한 내용: [English README](../playable-games.md), [hd2d-battle.md](../../skills/generate2dmap/references/hd2d-battle.md), [side-view.md](../../skills/generate2dmap/references/side-view.md), [top-down.md](../../skills/generate2dmap/references/top-down.md), [own-look.md](../../skills/generate2dmap/references/own-look.md)(자기만의 모습 정하기).

## v1.0 새 기능: Antigravity CLI를 이미지 생성 경로로, 그리고 에이전트로

Google의 Antigravity CLI(`agy`)는 Codex CLI처럼 이미지 생성 모델을 내장하고 있습니다. 이제 이것이 로컬 이미지 생성 경로 `antigravity-cli`가 되었습니다. 본인의 로그인과 구독 할당량으로 동작하며 API 키는 쓰지 않습니다. 이미지 생성과 참고 그림을 이용한 편집을 하고, 영상은 만들지 않습니다. API 키가 없으면 이미지는 Codex, Antigravity, Grok 순서로 시도합니다. `--route antigravity-cli`로 직접 지정할 수도 있습니다. `agy`를 설치하고 본인 터미널에서 `agy`를 한 번 열어 로그인하면 `forge_doctor.py`에 이 경로가 표시됩니다. 자세한 내용은 [cli-routes.md](../../skills/generate2dmedia/references/cli-routes.md#antigravity-local-cli).

작업 전체를 맡길 수도 있습니다. skills를 설치하고 한 번 부탁하자 Antigravity CLI가 스스로 계획하고, 그리고, 오려 내고, 검사해서 석등 하나(18x48 픽셀, 15색, 또렷한 가장자리)를 약 7분 만에 첫 시도에 완성했습니다. Windows PC 한 대에서 만든 작은 소품 하나의 예입니다. 영상은 여전히 Grok이나 API 키가 필요합니다.

## v0.7 새 기능: AI 그림을 진짜 픽셀로, v0.6보다 낫게

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/pixel-v07/cast.gif" alt="신사 호위 검사, 떠돌이 여검사, 망치를 든 Forge Bot, 삿갓을 쓴 너구리 요괴가 노을 진 전장에서 대기 중" width="800" />
  <br />
  <em>v0.7로 만든 네 캐릭터를 1x로 렌더링해 2배로 표시: 각각 약 80 px, 48색. 대기 동작에서 몸은 스프라이트 자신의 픽셀로 숨 쉬고, 머리카락·리본·안테나·꼬리의 흔들림은 이미지-투-비디오 클립에서 옵니다. 배경은 생성한 그림을 480x270, 64색으로 줄인 것입니다.</em>
</p>

v0.7은 v0.6 pixel looks의 업그레이드입니다. 같은 디자인과 같은 이미지 모델로 v0.6.0과 v0.7.0을 한 번씩: 80 px 궁수의 눈은 v0.6.0에서는 없고 v0.7.0은 온전한 픽셀의 눈. AI 픽셀 그림 읽기는 v0.6.0이 4장 중 2장 정답(잘못 읽은 1장은 절반 크기로 얼굴이 뭉개짐), v0.7.0은 4장 모두 정답. 호위 검사의 대기에서 원본과 다른 칸은 v0.6.0 44%, v0.7.0 10%. 크기는 v0.6.0에서는 그림이 정하고(이번 100 px), v0.7.0은 계획한 80 px.

**더 나은 이유:** 이미지 모델은 진짜 픽셀을 찍지 못합니다. 그림을 그대로 줄이면 가장자리가 흐려지고 색은 천 개가 넘고 작은 눈은 사라집니다. "픽셀 아트"를 그려 달라고 하면 블록 크기가 제각각이고 한 칸에 여러 색이 섞입니다. v0.7은 승인한 캐릭터를 디자인으로 만든 자 옆에서 **캐릭터 자신의 픽셀 격자 위에** 다시 그리게 하고 한 칸씩 읽어 들입니다. 한 칸에 한 색, 얼굴과 디테일은 디자인 그대로, 높이는 계획한 대로입니다. 같은 궁수로 비교하면 축소는 1,419색에 눈이 사라지고, AI가 직접 그리면 75,873색에 38%의 칸이 여러 색, ASF v0.7은 48색·한 칸 한 색·온전한 픽셀의 눈.

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/pixel-v07/steps-design.png" alt="디자인" width="200" />
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/pixel-v07/steps-ruler.png" alt="80 px 자(3배 표시)" width="198" />
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/pixel-v07/steps-redraw.png" alt="자 옆에서 다시 그린 그림(3/8로 축소)" width="196" />
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/pixel-v07/steps-master.png" alt="읽어 들인 1x 마스터(3배 표시)" width="198" />
  <br />
  <em>왼쪽부터: 승인한 디자인 → 자(hibit으로 80 px, 생성 없음) → 격자에 맞춘 다시 그리기 → 읽어 들인 마스터(66x81, 48색).</em>
</p>

- **`pixel_look.py ask-redraw` / `redraw`**(generate2dsprite): 디자인을 계획한 높이의 자로 만들고 그 옆에서 다시 그립니다. 7 px 셀에도 들어가지 않는 넓은 캐릭터는 높이를 자동으로 낮춥니다. 눈은 온전한 픽셀로 그리게 합니다(같은 자와 같은 설명으로 80 px 궁수의 눈: v0.6.0은 없음, v0.7.0은 흰색 1·초록 2). 가장 작은 셀에서는 얼굴 전체도 그렇습니다.
- **크기 먼저**: 생성하기 전에 `lineup`으로 자들을 나란히 확인합니다. 크기부터 만드는 픽셀 캐릭터 하나에 그림 두 장(디자인과 다시 그리기)이 듭니다. 자유롭게 그린 그림의 격자는 FFT와 빗으로 찾습니다(테스트 그림에서 정답: v0.6.0은 4장 중 2장, 잘못 읽은 1장은 절반 크기로. v0.7.0은 4장).
- **`pixel_motion.py`**(video2dsprite): 동작에 필요한 여유 공간을 자동으로 확보하고(60x57 공격: 머리 위 11칸 → 37칸), 잘리거나 흐린 프레임을 피해 고릅니다(칼이 잘린 프레임: 6장 중 3장 → 0장). 대기는 1초 이상, 몸을 스프라이트에 고정하고 자신의 픽셀로 숨 쉽니다(같은 캐릭터의 대기에서 원본과 다른 칸: v0.6.0 44% → v0.7.0 10%). Forge Bot도 새 방법으로 다시 만들었습니다.
- 자세한 내용은 [English README](../pixel-styles.md#real-pixels-from-ai-pictures-v07)와 [references/pixel-looks.md](../../skills/generate2dsprite/references/pixel-looks.md).

## v0.6 새 기능: pixel looks, 참고 그림을 따르는 1x 픽셀 스프라이트

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/pixel-looks/battle.gif" alt="384x216 배경 위의 전투: 검사가 등장해 스켈레톤 나이트에게 베이고 반격하며, 마법사의 마법에 나이트가 쓰러지고, 프로스트 드래곤이 포효하고 덮치다가 마지막 일격에 쓰러지고, 검사가 검을 들어 올린다" width="768" />
  <br />
  <em>이 전투의 캐릭터와 동작은 pixel looks 출력입니다(1x로 렌더링, 2배 표시): 1x 캐릭터 4개(마스터는 33x55~87x86), image-to-video에서 다시 읽어 온 14세트·168장의 동작. 뒤의 배경은 생성한 그림을 384x216, 40색으로 줄인 것입니다. 흰색 피격 플래시와 스켈레톤 나이트의 페이드는 데모가 넣은 연출입니다.</em>
</p>

이미지 모델에 "픽셀 아트"를 요청하면 "픽셀처럼 보이는 그림"이 나옵니다. 블록 크기가 제각각이고(이 그림에서는 15~30 px), 작은 캐릭터 하나에 88,410색이 들어 있으며, 가장자리는 흐립니다. 스프라이트 크기로 그대로 줄여도 1,033색이 남습니다. hibit은 애초에 픽셀 아트를 요청하지 않습니다. **pixel looks**는 그 반대로, "마음에 드는 룩을 따르는" 클래식한 작은 스프라이트를 위한 경로입니다. 룩은 말로 설명하지 않고, 마음에 드는 스프라이트 한 장을 캐스트 전체의 참고로 삼아, 모델이 그린 그림을 진짜 그리드로 다시 읽어 냅니다: 그림 자체의 그리드를 찾고, 블록마다 평평한 한 가지 색을 취하고, 캐릭터의 비율을 유지하고, 색을 팔레트로 줄이고, 규칙으로 외곽선을 닫습니다. 결과는 셀 수 있습니다: 33x55 픽셀, 48색, 알파는 0 또는 255뿐.

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/pixel-looks/kael-picture.png" alt="이미지 모델이 그린 은발 검사" width="340" />
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/pixel-looks/kael-plain-resize.png" alt="같은 그림을 그대로 33x55로 축소, 7배 표시" width="259" />
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/pixel-looks/kael-master.png" alt="같은 그림으로 만든 1x 스프라이트, 7배 표시" width="259" />
  <br />
  <em>왼쪽: 모델이 그린 그림(1254x1254, 캐릭터만 88,410색). 가운데: 그대로 33x55로 축소(1,033색). 오른쪽: <code>pixel_look.py master</code>(33x55, 48색, 반투명 픽셀 없음).</em>
</p>

- **`pixel_look.py`**(generate2dsprite): `ask-master` / `master`로 1x 마스터 스프라이트를 만들고, `ask-cast` / `cast`로 다른 캐릭터를 마스터 옆에 그리게 해 픽셀 크기와 키를 맞추고, `ask-pose` / `pose`와 `ask-view` / `view`로 마스터에서 포즈와 옆·뒤 모습을 만들고, `lineup`으로 키를 확인합니다.
- **`pixel_motion.py`**(video2dsprite): `prepare`, `frames`, `finish`, `measure`, `breath`. image-to-video의 모든 프레임을 스프라이트의 그리드와 팔레트로 다시 읽어(공격: 145프레임에서 21장) nearest 샘플링의 `animation.json` 3.0으로 내보냅니다.
- **요청할 때만 실행됩니다.** 나머지는 그대로입니다: HD, 픽셀, hibit finish와 기본값은 바뀌지 않았습니다. 참고 그림은 룩만 정하며, 캐릭터는 자신의 것을 사용하세요. 자세한 내용은 [English README](../pixel-styles.md#pixel-looks-1x-sprites-that-follow-a-reference-v06)와 [references/pixel-looks.md](../../skills/generate2dsprite/references/pixel-looks.md).

## v0.5 새 기능: hibit, 플랫한 AI 그림을 진짜 픽셀 아트로

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/hibit/hibit-gameplay.gif" alt="Pip's Star Grove: 여우 마법사 Pip이 양쪽에서 기어오는 용암 슬라임에 별똥별을 떨어뜨리고 코인이 떨어진다" width="960" />
  <br />
  <em>Pip's Star Grove: hibit 결과물만으로 만든 한 화면 데모. 오토파일럿 실제 플레이(네이티브 480x270, 2배 표시). 이펙트: Patch의 <a href="https://github.com/patch-gg/pixelfx">pixelfx</a>(MIT).</em>
</p>

이미지 모델에게 "픽셀 아트"를 그리게 하지 마세요. **hibit** 스타일은 모델에게 깔끔한 플랫·무선 그림을 그리게 하고, 픽셀은 후처리에서 만듭니다. 캐릭터마다 원본 픽셀에서 학습한 팔레트 하나, 8x8 다수결 축소(색을 섞지 않음), 깜빡임을 줄이는 히스테리시스, 눈을 남기는 정리, 이진 알파, 그리고 캐릭터 자체의 색에서 가져오는 1 px 외곽선(`--outline auto`, 고정 주황색은 쓰지 않음).

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/hibit/hibit-master-to-pixels.png" alt="Pip의 플랫 원화, 80 px hibit 마감(4배 표시)과 17색 팔레트" width="520" />
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/hibit/hibit-cast.gif" alt="Pip과 용암 슬라임의 각 액션, 2배·실제 타이밍" width="360" />
</p>

- **`master_still.py --finish hibit`**: 플랫·무선 원화. **`finish_frames.py hibit`** / **`sprite_set.py plan --finish hibit`**: 팔레트, 다수결 축소, 히스테리시스, 외곽선(80 px, 12 fps). **`hibit_plate.py`**: 480x270 배경, 14색, 셰이드 맵 포함.
- **이펙트는 두 경로**(`fx_pixelfx.py check`가 선택, 지정하면 그쪽 우선): **A: Patch의 [pixelfx](https://github.com/patch-gg/pixelfx) 추천**(독립 MIT 프로젝트, 직접 `git clone`, Node 18+ 필요; 이펙트당 16-91 프레임, 무료, `render`는 `CREDITS.txt` 포함). **B: 이미지 생성 경로**(2x2 이펙트 시트 → `process --scale-strategy registered` → `hibit_fx.py pixelize`, 이펙트당 4 프레임, 게임과 같은 화풍과 배색).

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/hibit/hibit-fx-pixelfx.gif" alt="경로 A: pixelfx 이펙트" width="420" />
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/hibit/hibit-fx-imagegen.gif" alt="경로 B: 이미지 생성 이펙트" width="420" />
  <br />
  <em>왼쪽: A(pixelfx), 오른쪽: B(이미지 생성). 50초 전체 플레이: <a href="https://github.com/0x0funky/agent-sprite-forge/blob/media/src/hibit/pip-star-grove-pixelfx.mp4">pixelfx 버전 MP4</a> · <a href="https://github.com/0x0funky/agent-sprite-forge/blob/media/src/hibit/pip-star-grove-imagegen.mp4">이미지 생성 버전 MP4</a>. 자세한 내용은 <a href="../pixel-styles.md#hibit-real-pixel-art-from-flat-ai-art-v05">English README</a>.</em>
</p>

## 0.4 새 기능: 대규모 업그레이드

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/v040/asf-v040-teaser.gif" alt="Agent Sprite Forge 0.4 teaser" width="720" />
  <br />
  <em>0.4 티저: 모든 프레임이 ASF의 실제 출력입니다.</em>
</p>

| 실제 실행에서 측정 | 이전 | 0.4 |
|---|---:|---:|
| 픽셀 여우(48x64, 8프레임): 프레임당 색 수 | 594–709 | **16–19** |
| 픽셀 여우: 알파 단계 / 프레임당 고립 픽셀(평균) | 199 / 732 | **2 / 75** |
| 키잉: 보라색 테두리(외곽 색 번짐, 평균) | 0.704 | **0** |
| 키잉: 145프레임에서 새어 나온 키 픽셀 / 처리 시간 | 7,780 / 271초 | **0 / 44초** |
| 공격: 원샷 길이 | 4.1초 | **0.7초** |
| 컬러 락: 인접 프레임 사이 색상 반전(달리기 루프) | 352 | **170** |
| QC: 잘못 탈락한 좋은 테이크 | 24개 중 18개 | **24개 중 0개** |

- **이미지 생성 우선:** 모든 이미지와 영상은 `route_media.py`를 거칩니다. 설정된 API 키(OpenAI, Google Gemini, xAI, BytePlus, fal.ai) → 로그인된 로컬 Codex / Antigravity / Grok CLI → 마지막 수단으로 코드 아트(codeart2d).
- **원화 한 장:** `master_still.py`가 후보를 생성하고 편집으로 고친 뒤 `master.json`으로 승인합니다.
- **액션 한 세트:** `sprite_set.py`가 액션마다 영상을 생성하고 자동 QC와 리테이크, 소프트 매트(보라색 테두리 없음), 정렬, 루프 자동 선택, 원샷 자동 리타임, HD 컬러 락, 기본 HD 마무리(요청 시 선명한 픽셀 마무리), 엔진 내보내기까지 처리합니다.
- **엔진 내보내기:** animation.json 3.0, PNG 아틀라스, WebM alpha, packed MP4, Godot SpriteFrames / Sprite3D, Aseprite JSON. 맵은 Tiled, Godot, LDtk.

전후 비교 이미지와 자세한 설명: [What's new](../sprite-sets.md#before-and-after-what-changed-in-04), [CHANGELOG](../../CHANGELOG.md), [실행 기록](../validation-2026-10-06.md).

## 생성 경로와 API 키

| 순서 | 경로 | 사용 시점 |
|---|---|---|
| 1 | API: 설정된 키(OpenAI, Gemini, xAI, BytePlus, fal.ai: Kling v3, Veo 3.1, Luma, MiniMax, Wan, Vidu, LTX) | 키 설정이 곧 동의이므로 매번 묻지 않습니다 |
| 2 | 로컬 CLI: 로그인된 Codex(`image_gen`), Antigravity(이미지, 참고 그림 편집) 또는 Grok(이미지, ACP 모드 영상) | 키가 없거나 계정 사유로 API가 거부했을 때. 구독 할당량 사용 |
| 3 | 코드 아트(codeart2d) | 마지막 수단: 경로가 전혀 없거나 명시적으로 요청했을 때 |

키는 환경 변수(`OPENAI_API_KEY`, `GEMINI_API_KEY`, `XAI_API_KEY`, `ARK_API_KEY`, `FAL_KEY`) 또는 사용자 설정 파일(Windows: `%APPDATA%\agent-sprite-forge\config.json`, macOS／Linux: `~/.config/agent-sprite-forge/config.json`)에 둡니다. 자세한 내용은 [Routes and providers](../routes-and-keys.md).

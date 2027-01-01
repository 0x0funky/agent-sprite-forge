# Moves from words, things that turn, eight directions

[README](../README.md) · English | [繁體中文](./zh-TW/moves-things-directions.md)

Until now every move of a character began with a video clip. Now the image model can **design the move itself**: you say what happens, it paints the key drawings and then the drawings between them, and the tools bring all of it to your sprite's own size, colours and pixels. No clip, no skeleton. Two things that drawings alone do badly got tools of their own: **a cart, a well or a chest that turns, takes light and breaks**, and **a small figure that walks in eight directions**.

<table>
  <tr>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/motion/lion.webp" alt="A mossy stone lion with a red collar and a golden bell walks into a shrine yard at dusk, lifts a paw and stamps so that dust flies up" width="410" />
      <br />
      <strong>Four legs that stay four legs</strong>
      <br />
      <sub>While the walk was painted every leg had a signal colour of its own, and got its own colour back afterwards. So near and far never change places.</sub>
    </td>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/motion/fox.webp" alt="A white-haired swordswoman with fox ears crouches on a wooden walkway in a bamboo wood under a full moon, leaps and brings her sword down; then the same leap again, slower" width="410" />
      <br />
      <strong>A leap in 13 drawings</strong>
      <br />
      <sub>First at game speed, then four times slower. Her hands were painted in coloured gloves, and then each hand once more, large.</sub>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/motion/things.webp" alt="A food cart with a striped awning and a well with a red roof turn on a paved square while a lamp circles them; both burst into pieces and come together again" width="410" />
      <br />
      <strong>Things that turn, take light and break</strong>
      <br />
      <sub>One painting holds both of them. Every side, the light and the pieces come from their form.</sub>
    </td>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/motion/ways.webp" alt="The same young smith in a red headscarf eight times in a ring, walking in eight directions at once, while one lamp goes round among them" width="410" />
      <br />
      <strong>One figure, eight directions</strong>
      <br />
      <sub>Five sides are painted, three are mirrored. Head and face are the same in every step.</sub>
    </td>
  </tr>
</table>

<sub>The places behind them are one painting each; dust, lamps and shadows were added by a script for these pictures.</sub>

▶ [Watch the v1.1 film](https://github.com/0x0funky/agent-sprite-forge/releases/tag/v1.1.0) (75 s, with sound)

| You ask for | Before | Now |
|---|---|---|
| An attack or a leap | a video clip, and its torn frames painted again | six key drawings from your words, then the ones between; no clip |
| A monster on four legs | whatever the clip did with its legs | each leg has a colour of its own while it is painted, so the near one stays the near one |
| A cart, a well, a chest | one picture from one side | 32 sides from one painting, lit by the lamps of the game; it breaks into pieces |
| Somebody on a map | front, back and side | eight directions, also on the living maps of v1.0 |

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/motion/map.webp" alt="The young smith walks up, down, sideways and on a slant through a town on the sea floor, between lime-washed houses and lamps of glowing water" width="640" />
  <br />
  <em>The smith in the town under the sea that another agent had built for v1.0. One line in the map file is enough.</em>
</p>

## How a move is painted

<table>
  <tr>
    <td align="center" width="33%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/motion/move-1.webp" alt="The painter's sheet on green: six poses of the fox swordswoman from the crouch to the landing, with a blue and a yellow sleeve and a violet and a cyan glove" width="270" />
      <br />
      <strong>1. Six key drawings, from words</strong>
      <br />
      <sub>The painter sees the finished sprite and reads what happens. Gloves and sleeves in signal colours tell the hands apart.</sub>
    </td>
    <td align="center" width="33%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/motion/move-2.webp" alt="The same six poses once more, larger and with clean square pixels" width="270" />
      <br />
      <strong>2. The same six on the sprite's own dots</strong>
      <br />
      <sub>A tool brings them to the right size, the painter draws them clean.</sub>
    </td>
    <td align="center" width="33%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/motion/move-3.webp" alt="Twenty-four small windows, in each of them one hand, most of them closed round a sword handle" width="270" />
      <br />
      <strong>3. Every hand once more, large</strong>
      <br />
      <sub>The gloves become hands that grip.</sub>
    </td>
  </tr>
</table>

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/motion/move-4.webp" alt="The finished leap in thirteen drawings: standing, crouching, taking off, high in the air with the sword above her head, striking, landing low, standing up again; she wears red again" width="820" />
  <br />
  <em><strong>4. The finished move: 13 drawings.</strong> The tools took the signal colours back, put the feet on the ground and gave every drawing its time.</em>
</p>

The agent looks at every drawing enlarged and has single ones painted again. The tools measure what an eye misses: a foot that slides, a figure that came out 15 % too large, an arm that is there twice.

## An idle that breathes

*New in v1.2.* A figure stands and waits longer than it does anything else. Until now its idle was one row up and down, or the cloth from a clip: the scarf waved, the body stood still. Now the painter draws one deep breath in which knees, hips, chest, shoulders and arms take part. The tools lay the finished head and the feet on it, so the face is the same dots in every drawing; what hangs loose follows half a beat later. A colossus keeps every single stone: the painter only shows where each one goes.

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/motion/idle.webp" alt="The same grey wolf with a wooden mask and a burning mane twice on a snowy path at night: on the left only its fire moves, on the right it breathes with its whole body and now and then paws the ground" width="768" />
  <br />
  <em>Left: before, only the fire moves. Right: now. Four pictures, painted from words.</em>
</p>

How much of the lower part ever moves, measured by the same tool (`living_idle.py measure`):

| | Before | Now | Pictures |
|---|---|---|---|
| A fighter, 101 rows | 0 of 100 dots | 82 | 11, three of them wasted |
| A stone colossus, 190 rows | 12 | 80 | 16, three wasted |
| A wolf on four legs, 78 rows | 0 | 87 | 4 |

It is for whoever the player looks at for minutes: a hero, a partner, a boss. Small figures and crowds keep the breath that costs no picture. Every other suit, weapon or wound needs its own drawings. Guide: [a figure that stands and lives](../skills/generate2dsprite/references/living-idle.md).

## How a thing is made

<table>
  <tr>
    <td align="center" width="33%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/motion/thing-1.webp" alt="Flat plain forms of a cart and a well, from the front, the side and above" width="270" />
      <br />
      <strong>1. The form, built by the agent</strong>
      <br />
      <sub>Plain solids: 22 for the cart, 8 for the well.</sub>
    </td>
    <td align="center" width="33%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/motion/thing-2.webp" alt="The same views painted: planks, iron nails, a striped awning, shingles, mossy stones, a copper kettle" width="270" />
      <br />
      <strong>2. One painting over it</strong>
      <br />
      <sub>Planks, stripes and moss are the painter's.</sub>
    </td>
    <td align="center" width="33%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/motion/thing-3.webp" alt="The finished cart and the finished well from four sides each" width="270" />
      <br />
      <strong>3. Any side you like</strong>
      <br />
      <sub>Every dot knows which way it faces, so one lamp lights them all.</sub>
    </td>
  </tr>
</table>

The figure of eight directions is made the same way: a plain body with joints is painted standing and walking, and read back limb by limb.

## What the new ways take

- **You need**: an image route; ours was Codex CLI on a subscription. No video route and no Blender.
- **Pictures and time**: the lion with its walk and its stamp: 17. The leap: 13, seven of them in the result. The cart and the well together: 3. The smith: 7. Rejected ones and trials are counted. Each took the painter about a minute.
- **You get**: single drawings, with times and events in the same `clips.json` as from a clip, so everything behind it works as before: review pages, Aseprite, Godot (five sets made this way were loaded in Godot 4.5.1), web games, the playable pages of v1.0. Turning things and figures of eight directions bring normal maps as well.
- **What stays**: for a whole set of actions one clip an action is still the default, and for whoever has only Grok it is the way: in our trial Grok did not follow the picture of a form. Pixel looks, hibit and HD stay as they are.
- **What goes wrong**: painters drift: the first key drawings had longer legs than the sprite, one drawing had three hands, one row came out smaller. The tools report sizes, squares and sliding feet; hands and faces have to be looked at. [Every number](./validation-2026-12-27.md), [the limits](./known-limitations.md).
- **Older than the Forge**: key drawings are as old as animation, a thing as a pile of slices is an old trick, and a posed guide figure is common practice ([notices](../THIRD_PARTY_NOTICES.md)). The code, the words and the figures here are our own.
- **Tried on**: one Windows PC, with Claude Opus 5.6 as the agent. Then nine fresh agents that had only the guides: three Claude Sonnet 5.6 made a cook, a beekeeper and a boat with a mailbox, the other six made the [robots, the witch, the cannon and the astronaut](./which-ai.md#the-same-robot). The places where they stumbled were changed.

Prompts to start from are under [Painted moves, turning things, eight directions](./prompts.md#painted-moves-turning-things-eight-directions). Guides: [painted moves](../skills/generate2dsprite/references/painted-motion.md), [living idles](../skills/generate2dsprite/references/living-idle.md), [things that turn](../skills/generate2dsprite/references/turning-things.md), [eight directions](../skills/generate2dsprite/references/eight-directions.md). Small faults that were fixed on the way are in the [changelog](../CHANGELOG.md).

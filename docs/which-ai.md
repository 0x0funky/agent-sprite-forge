# Which AI do you have?

[README](../README.md) · English | [繁體中文](./zh-TW/which-ai.md)

ASF is a set of guides and tools. Somebody has to direct (plan, choose, check, repair), and somebody has to draw. Some subscriptions hold both, some only one. So we gave the same jobs to agents that had nothing but the guides, and looked at what came back.

| You have | It can | Beside it, for the rest |
|---|---|---|
| **Codex** | direct and paint: stills, moves of pixel figures, things that turn, figures in eight directions, maps | It has no video model here. HD figures move by clips: add Grok or an xAI key. |
| **Grok** | direct, paint and film: stills, maps, moves from clips | For things that turn and figures in eight directions, take Codex or Antigravity as the painter. |
| **Antigravity** | direct and paint | It has no video model here either. Look at your allowance for pictures first: ours was used up after two. |
| **Claude Code** | direct. It took the most time in both comparisons below, and it repaired the most | It cannot paint. Sign in to Codex, Grok or Antigravity on the same computer, or set an [API key](./routes-and-keys.md#setting-api-keys). |

▶ [Watch the comparison](https://github.com/0x0funky/agent-sprite-forge/releases/tag/v1.1.2) (66 s, with sound)

## The same fighter

One finished sprite, 51 x 90 pixels, and one request: a flying side kick and a run.

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/which-ai/fighters.webp" alt="A fighter with a long turquoise braid leaps and kicks a straw post in two, four times over: made by Codex, by Grok, by Claude with Codex, and by Claude with Codex and Grok; first at game speed, then slowly" width="820" />
  <br />
  <sub>First at game speed, then slowly. We added the stage, the posts, the light, the blow effects and the slow motion.</sub>
</p>

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/which-ai/run-and-kick.webp" alt="The run and the kick of all four set-ups side by side on a plain ground" width="820" />
  <br />
  <sub>The run and the kick as the agents delivered them, at game speed.</sub>
</p>

| | It took | Whole run | The kick | The run |
|---|---|---|---|---|
| **Codex** | 6 pictures | 13 minutes | 16 drawings, 0.93 s | 12 drawings, 0.53 s |
| **Grok** | 3 clips, one of them not used | 22 minutes | 8 drawings, 0.72 s | 6 drawings, 0.50 s |
| **Claude Code + Codex** | 12 pictures, one of them rejected | 101 minutes | 13 drawings, 0.98 s | 12 drawings, 0.60 s |
| **Claude Code + Codex + Grok** | 13 pictures and 2 clips | 65 minutes | 16 drawings, 1.12 s | 10 drawings, 0.50 s |

Who did what, what the agent mended by itself, and what is still weak:

- **Codex** (GPT-6.3 Astra) directed and painted. It put the sprite's own eyes back, darkened the far leg and moved some shoes; one landing and one stride are put together from two drawings each. *Weak:* in one landing the end of the braid is cut off, and the sash turns abruptly.
- **Grok** (Grok 4.7) directed, and its video model made the moves. It mended nothing. *Weak:* few drawings, so it is less smooth; in the air the fists sit close to her face.
- **Claude Code + Codex:** Claude Opus 5.6 directed, Codex painted. Every drawing got the sprite's own head back; the outline, the length of some legs and the bend of the braid were mended. *Weak:* in the first and the last step of the kick the near forearm snaps.
- **Claude Code + Codex + Grok:** Claude Opus 5.6 directed, Codex painted after the movement in Grok's clips. Every drawing got the sprite's own face back; the outline, the braid and some feet were mended. *Weak:* as she falls the elbows stand out; in two drawings of the run a leg or an arm is nearly hidden.

## How our pick works

Claude Code directs, Grok shows the movement, Codex paints. One drawing of the run, from the clip to the game:

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/which-ai/how-best.webp" alt="The same running pose four times: a frame of the clip with ragged edges on pink, a rough on the sprite's dots with one leg violet and one pink, the clean painting of it, and the finished drawing in the figure's own colours standing on the ground" width="820" />
</p>

1. **Grok films the finished sprite.** The clip knows how a body moves, but quick moments come out torn.
2. **Claude chooses the moments** and brings each of them to the sprite's own dots as a rough. One leg is dyed violet, the other pink, so nobody mixes them up.
3. **Codex paints the roughs clean**, two on a sheet.
4. **Claude puts it together:** the figure's own colours come back, the sprite's own face goes into every drawing, the feet stand on the ground, and each drawing gets its time.

No dot of the clips is in the result. The roughs of the run all came from the clip; those of the kick came half from the clip and half from six key poses that Codex had painted first.

We like this one best because it has the longest movement, and because braid and sash follow it through. It is worth it for a hero. For everybody else one subscription will do.

**To get it**, sign in to the Codex and Grok CLIs on the same computer and say this in Claude Code:

```text
Use $video2dsprite and $generate2dsprite on my finished sprite hero.png: [the move, from the
wind-up to the way back to standing]. Take the movement from a Grok clip, then have Codex paint
every drawing clean on the sprite's own dots. Show me the frames you chose before you paint.
```

The guide for the agent: [the movement from a clip, every drawing painted](../skills/generate2dsprite/references/painted-motion.md#7-the-movement-from-a-clip-every-drawing-painted).

## From one sentence

No sprite this time, only a sentence: *"A stout otter lumberjack in a checked shirt with a big axe, true pixel art for a side-view action game: standing and breathing, and one heavy blow with the axe."* Codex and Grok each made all of it alone.

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/which-ai/otters.webp" alt="Two otter lumberjacks in checked shirts split a log with an axe: the one by Codex is broad and wears a yellow cap, the one by Grok is slim with a bare head" width="820" />
</p>

- **Codex, 13 minutes:** the otter is 85 x 70 pixels, 2 pictures; the blow has 12 drawings, 1.08 s, 3 pictures. *Weak:* high in the wind-up the far arm looks stretched, and a mitt hides the eye.
- **Grok, 30 minutes:** the otter is 65 x 69 pixels, 6 pictures; the blow has 9 drawings, 0.88 s, 1 clip. *Weak:* nothing lies between the swing and the landing; the way back is the way down in reverse.

Both breathe in two drawings that a tool made from the finished otter.

## The same robot

One heavy blow with both hands, from one sprite of 71 x 68 pixels.

<table>
  <tr>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/motion/robot-1.webp" alt="A rusty robot lifts a heavy hammer with both hands and brings it down on the ground" width="400" />
      <br />
      <strong>Claude Code directs, Codex paints</strong>
      <br />
      <sub>17 drawings, 10 pictures, 64 minutes. The largest move; most of the time went into repairs.</sub>
    </td>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/motion/robot-2.webp" alt="A rusty robot lifts a heavy hammer with both hands and brings it down on the ground" width="400" />
      <br />
      <strong>Codex alone</strong>
      <br />
      <sub>10 drawings, 4 pictures, 8 minutes. Clean; both feet stay on the ground.</sub>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/motion/robot-3.webp" alt="A rusty robot lifts a heavy hammer with both hands and brings it down on the ground" width="400" />
      <br />
      <strong>Antigravity alone</strong>
      <br />
      <sub>8 drawings, 2 pictures, 23 minutes. Then its allowance for pictures was used up, so nothing lies between the key drawings.</sub>
    </td>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/which-ai/robot-grok.webp" alt="A rusty robot swings a heavy hammer back over its head and brings it down on the ground in front of its feet" width="400" />
      <br />
      <strong>Grok alone</strong>
      <br />
      <sub>6 drawings, 1 clip, 20 minutes. Quick and clear; the raised arm is long and dark.</sub>
    </td>
  </tr>
</table>

## Codex alone, all three new ways

Moves, things that turn and eight directions are the [new ways of v1.1](./moves-things-directions.md). Three more agents, each of them a Codex alone, made one of each from a finished design, one try each.

<table>
  <tr>
    <td align="center" width="33%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/motion/codex-1.webp" alt="A witch swings her broom back over her hat, lunges and strikes far to the right" width="270" />
      <br />
      <strong>A witch and her broom</strong>
      <br />
      <sub>13 drawings, 5 pictures, 11 minutes. On the way back the broom gets a little shorter.</sub>
    </td>
    <td align="center" width="33%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/motion/codex-2.webp" alt="A ship's cannon with brass bands turns once round, bursts into pieces and comes together again" width="270" />
      <br />
      <strong>A ship's cannon</strong>
      <br />
      <sub>32 sides and 16 pieces from one picture, 6 minutes. A few black dots stay on the barrel.</sub>
    </td>
    <td align="center" width="33%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/motion/codex-3.webp" alt="An astronaut with an orange visor, eight times in two rows, walks in eight directions at once" width="270" />
      <br />
      <strong>An astronaut</strong>
      <br />
      <sub>Eight directions, standing and walking, 6 pictures, 8 minutes. The gleam on the helmet changes sides.</sub>
    </td>
  </tr>
</table>

## How we tried it

- **One run each.** A second run would come out differently, so take this for what each set-up can do, not for a ranking.
- **Fresh agents.** Every agent was new and had only the guides, the sprite or the sentence, and one request; the two Claude agents were also told which painter and which film model stood by. The time is the whole run, with the report the agent had to write at the end.
- **Same rules for all:** at most ten pictures and three clips a move, no paid API, only what the subscriptions hold.
- **When and where:** 2026-12-27, one Windows PC, Codex CLI 0.179 (GPT-6.3 Astra), Grok CLI 1.0.104 (Grok 4.7), Antigravity CLI 1.6.4 (Gemini 4 Neon), Claude Code with Claude Opus 5.6.
- **The guides:** the fighters, the otters and Grok's robot were made with those of v1.1.1, everything else with those of v1.1.0, just before its release. Much of what the agents stumbled over is in the guides now.
- **Not tried yet:** Antigravity with the fighter, HD figures in this comparison, and longer sets of moves.

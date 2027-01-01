# Pixel styles: real pixels, pixel looks, hibit

[README](../README.md) · English | [繁體中文](./zh-TW/pixel-styles.md)

## Eight styles of one fight

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/styles/fight-en.webp" alt="A hunter with a long blade runs at a huge bear with a stag's skull and antlers of ice, in front of a frozen waterfall. With every blow a ring opens, and inside it the same fight goes on in the next style: 8-bit, 16-bit, cute handheld, hi-bit, HD-2D, mobile RPG, black and white, ink" width="800" />
  <br />
  <em>One hunter, one beast, one frozen waterfall, in eight styles (made on 2026-12-31 with v1.2.1). Nothing here is a filter over another picture: every style has its own paintings of the figures, the place, the moves and the effects.</em>
</p>

Each style alone, moving, is in the [README](../README.md#one-fight-eight-styles). In numbers, measured on the finished sprites, sizes in pixels:

| Style | Screen | Hunter: height, colours | Beast: height, colours |
|---|---|---|---|
| 8-bit | 192 × 108 | 29, 8 | 52, 5 |
| 16-bit | 320 × 180 | 48, 44 | 82, 27 |
| Cute handheld | 320 × 180 | 49, 29 | 70, 27 |
| Hi-bit | 320 × 180 | 48, 29 | 91, 23 |
| HD-2D | 3D stage | 79, 36 | 110, 28 |
| Mobile RPG | 480 × 270 | 76, 70 | 141, 33 |
| Black and white | 384 × 216 | 60, 2 | 101, 2 |
| Ink | 480 × 270 | 72, 10 | 117, 12 |

1. **One place, eight descriptions.** The place was described once, each style in one paragraph, and the image model painted the same scene in each of them (`scene_words.py manners`, [guide](../skills/generate2dmap/references/own-look.md)). Such a paragraph says how large a pixel is, how many tones a material has, where a thing ends and how light is shown. The one for black and white:

   > Pixel art with exactly two colours, a warm off-white and a very dark blue-black, and nothing between them. The whole picture is about 300 squares wide. Tone is made only by patterns of single squares: evenly spaced dots, short slanting strokes, checkers. Dark things are filled dark and drawn inside with thin light lines; light things are left empty with a dark contour.

2. **The two figures again, alone.** With that picture as the example the model painted the hunter and the beast on flat magenta, and the squares it had painted were read into real pixels.
3. **Moves and idles from words**, with [`painted_motion.py`](../skills/generate2dsprite/references/painted-motion.md) and [`living_idle.py`](../skills/generate2dsprite/references/living-idle.md), and the effects on sheets of their own. No video clip.
4. **The HD-2D one** stands on a real stage, rendered with [`hd2d_stage.py`](../skills/generate2dmap/references/hd2d-stage.md).

Codex painted about 240 pictures for all eight, the rejected ones included. Claude directed, and mended single pixels itself, above all hands and arms: look at those yourself, the tools cannot judge them. The camera, the layers that slide past each other and the moving light of the hi-bit scene come from a small script of ours that is not part of ASF.

Ask for the styles of your own game like this:

```text
Use $generate2dmap to paint one small place of my game in four styles that are far apart: [the
place], [who is in it], [what is found only there]. I pick one, and everything after that
follows it.
```

## Real pixels from AI pictures (v0.7)

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/pixel-v07/cast.gif" alt="A shrine guardian with a katana, a wandering swordswoman, Forge Bot with its hammer and a tanuki spirit with a straw hat stand on a battle field at sunset and idle: their bodies rise and settle by one pixel while hair, ribbons, an antenna and a tail sway" width="800" />
  <br />
  <em>Four characters made with v0.7, rendered at 1x and shown at 2x: about 80 px tall, 48 colours each. In their idles the body breathes with the sprite's own pixels and the hair, ribbons, antenna and tail sway from an image-to-video clip. The stage is a generated painting brought down to 480x270 and 64 colours.</em>
</p>

v0.7 upgrades v0.6's pixel looks. The same design through the same image model, once with the released v0.6.0 code and once with v0.7.0 (2026-12-05):

<table>
  <tr>
    <th width="22%"></th>
    <th align="center" width="39%">v0.6.0</th>
    <th align="center" width="39%">v0.7.0</th>
  </tr>
  <tr>
    <td><strong>The face</strong><br />beside the same 80 px ruler, from the same words; 10x</td>
    <td align="center"><img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/pixel-v07/eyes-v06.png" alt="v0.6.0's archer face at 10x: no eye" width="200" /><br />No eye.</td>
    <td align="center"><img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/pixel-v07/eyes-now.png" alt="v0.7.0's archer face at 10x: an eye of a white and two green pixels" width="200" /><br />An eye of whole pixels: a white and two green.</td>
  </tr>
  <tr>
    <td><strong>Reading an AI pixel picture</strong><br />one picture, both at 4x</td>
    <td align="center"><img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/pixel-v07/grid-v06.png" alt="v0.6.0 read the picture with a cell twice too big: a 39 px figure with its face lost" width="255" /><br />A cell taken twice too big: 39 px, the face lost. 2 of 4 test pictures read right.</td>
    <td align="center"><img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/pixel-v07/grid-v07.png" alt="v0.7.0 read the same picture at 82 px with its face" width="255" /><br />Read at 82 px (an FFT and a comb). 4 of 4 right.</td>
  </tr>
  <tr>
    <td><strong>The idle</strong><br />the guardian, both at 3x</td>
    <td align="center"><img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/pixel-v07/idle-v06.gif" alt="v0.6.0's idle of the guardian: the clip redraws him, the face turns up" width="261" /><br />The clip redraws him: 44% of the sprite's cells change.</td>
    <td align="center"><img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/pixel-v07/idle-v07.gif" alt="v0.7.0's idle of the guardian: the body keeps the sprite's pixels and breathes" width="261" /><br />The body keeps the sprite's pixels and breathes: 10%.</td>
  </tr>
  <tr>
    <td><strong>The size</strong><br />both at 3x, the dashed line at the planned 80 px</td>
    <td align="center"><img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/pixel-v07/size-v06.png" alt="v0.6.0's archer: 100 px, past the dashed line" width="237" /><br />The picture decides: 100 px this time, 13 rows copies.</td>
    <td align="center"><img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/pixel-v07/size-v07.png" alt="v0.7.0's archer: 80 px, up to the dashed line" width="237" /><br />The planned 80 px.</td>
  </tr>
</table>

| v0.6.0 against v0.7.0: the same design and image model, each version's own code | v0.6.0 | v0.7.0 |
|---|---:|---:|
| The archer's height | the AI's: 100 px this time (13 rows copies) | the planned 80 px |
| The 80 px archer's eye (the same ruler and words) | none | a white and two green pixels |
| Free "pixel art" pictures whose grid was found right | 2 of 4 (one read at half size) | 4 of 4 |
| The guardian's idle: cells unlike the sprite | 44% | 10% |

| More, measured on the runs (2026-12-04 and 05) | before | now |
|---|---:|---:|
| An idle's body cells changing between drawings (a coiled dragon) | 12.9% | 4.6% |
| Room above the head for an attack (a 60x57 sprite) | 11 cells: the blade left the picture | 37 cells |
| Picked attack frames with the blade cut off | 3 of 6 | 0 of 6 |

**Why it is better: an image model cannot place real pixels.** Shrink its picture and the edges go soft, the colours run into the thousands and a small eye is lost; ask it for "pixel art" and the blocks come in many sizes, with several colours in one cell. v0.7 has the image model draw your approved character once more **on the character's own pixel grid**, beside a ruler made from your design, and reads that drawing back cell by cell: one colour a cell, the face and details of your design kept, at exactly the height you plan.

<table>
  <tr>
    <td align="center" width="33%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/pixel-v07/three-shrink.png" alt="The archer's design shrunk to 80 px, her head at 12x with its grid: soft colours and no eye" width="260" />
      <br />
      <strong>Shrunk to 80 px</strong>
      <br />
      1,419 colours, 31% of the pixels half transparent at the edge, the eye gone.
    </td>
    <td align="center" width="33%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/pixel-v07/three-ai.png" alt="The same image model asked for pixel art, the head on its own grid: the cells outlined red hold more than one colour" width="260" />
      <br />
      <strong>The AI asked for pixel art</strong>
      <br />
      75,873 colours; on its own grid, 38% of the cells hold more than one colour (outlined red).
    </td>
    <td align="center" width="33%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/pixel-v07/three-asf.png" alt="ASF v0.7: the archer's head at 12x with its grid: one colour a cell and an eye of a white and two green pixels" width="260" />
      <br />
      <strong>ASF v0.7</strong>
      <br />
      48 colours, one colour a cell, an eye of whole pixels.
    </td>
  </tr>
</table>

<p align="center"><em>One archer and one image model; the head at one scale, each picture with its own grid laid on (2026-12-05).</em></p>

The four steps, on the guardian. Poses, views and motion follow from the master as before.

<table>
  <tr>
    <td align="center" width="25%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/pixel-v07/steps-design.png" alt="The approved design of a shrine guardian: a smooth painting on a dark ground" width="200" />
      <br />
      <strong>1. The design you approved</strong>
      <br />
      A master still, as for any character.
    </td>
    <td align="center" width="25%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/pixel-v07/steps-ruler.png" alt="The same design as a 66x80 pixel ruler shown at 3x: right size, blurred details" width="198" />
      <br />
      <strong>2. The ruler</strong>
      <br />
      The design at 80 px with the hibit finish, shown at 3x. No generation.
    </td>
    <td align="center" width="25%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/pixel-v07/steps-redraw.png" alt="The image model's drawing of the guardian beside the ruler: crisp pixel art with a clear face" width="196" />
      <br />
      <strong>3. Drawn again on its grid</strong>
      <br />
      The image model's drawing beside the ruler, reduced 3/8.
    </td>
    <td align="center" width="25%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/pixel-v07/steps-master.png" alt="The 1x master read from that drawing, shown at 3x: 66x81, a clear face, a closed outline" width="198" />
      <br />
      <strong>4. Read back: the master</strong>
      <br />
      66x81, 48 colours, shown at 3x.
    </td>
  </tr>
</table>

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/pixel-v07/motion.gif" alt="The swordswoman idles, walks and flinches; the guardian strikes with his katana; Forge Bot raises its hammer and holds the pose" width="760" />
  <br />
  <em>Motion stays real pixels: every frame of an image-to-video clip is read back on the sprite's own grid and palette. At 2x: the swordswoman's idle, walk (the drawings and timing measured from her steps) and hurt, the guardian's attack, Forge Bot's victory, which ends on its pose.</em>
</p>

What's new:

- **`pixel_look.py ask-redraw` and `redraw`** (generate2dsprite): the approved design becomes a ruler at the planned height (`--ruler hibit|pixel`, `--line #rrggbb` for one outline colour across a cast) and is drawn again beside it. A figure too wide for cells of 7 px is made lower and says so. Eyes are asked for as whole pixels; on the smallest cells (a figure wider than tall) the whole face is.
- **A sharper grid finder.** The grid of a free picture (`master`, by reference) is found with an FFT and a comb: a picture made mostly of shapes two cells wide is no longer read at half size.
- **`pixel_motion.py`** (video2dsprite): an action gets the room it needs (half the sprite's height above the head, the feet low, the work region as wide as the canvas); picked frames move off frames that are cut off or blurred, and an action ends on the frame nearest the stance (a victory keeps its pose); an idle loops for one second at least, asks the clip for the figure as it is (only what already hangs loose on it sways, nothing is added), locks the body to the sprite and breathes with the sprite's own pixels while loose ends sway; every frame's drift from the sprite is measured, and an idle the clip redrew gets a warning; a package whose only "key residue" is a colour of the sprite itself is made with the gate's recorded override.
- **Also the size you plan.** Plan each character's height (the display height times its share of the screen) and see the rulers side by side with `lineup` before anything is generated. A pixel character by size takes two pictures: the design and the redraw.
- **Forge Bot, again.** The mascot was redrawn by size and animated with the new defaults.
- The whole route, with what you accept and when: [references/pixel-looks.md](../skills/generate2dsprite/references/pixel-looks.md).

## Pixel looks: 1x sprites that follow a reference (v0.6)

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/pixel-looks/battle.gif" alt="A fight on a 384x216 plate: a swordsman walks in and is struck by a skeleton knight, strikes back, a mage casts and the knight falls, a frost dragon roars and lunges, and after the last blow it falls and the swordsman raises his sword" width="768" />
  <br />
  <em>A whole fight from pixel-look sprites, rendered at 1x and shown at 2x: four 1x characters (masters of 33x55 to 87x86) and 14 sets with 168 drawings read back from image-to-video clips. The plate behind them is a generated painting brought down to 384x216 and 40 colours. The white hit flashes and the knight's fade are the demo's; nothing else is added.</em>
</p>

An image model asked for pixel art paints a picture of pixels: blocks of uneven size (15 to 30 px in the picture below), 88,410 colours in one small figure, soft edges. Shrinking it does not help: resized plainly to the sprite's size it still has 1,033 colours. Hibit gets round this by never asking for pixel art. **Pixel looks** go the other way, for the classic small sprite that follows a look you like: the look is never described in words, one sprite you like is the reference for the whole cast, and the picture the model paints is read back onto a real grid. `pixel_look.py master` finds the picture's own grid, takes one flat colour from every block, keeps the figure's proportions, brings the colours down to a palette and closes the outline by rule. What comes out can be counted: 33x55 pixels, 48 colours, alpha 0 or 255, a 2.5 KB PNG.

<table>
  <tr>
    <td align="center" width="40%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/pixel-looks/kael-picture.png" alt="The picture an image model painted of a silver-haired swordsman in a dark coat, on a flat green ground: it looks like pixel art" width="340" />
      <br />
      <strong>What the image model painted</strong>
      <br />
      1254x1254 px. The figure alone has 88,410 colours and its blocks are 15 to 30 px: no grid fits it.
    </td>
    <td align="center" width="30%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/pixel-looks/kael-plain-resize.png" alt="The same picture resized plainly to 33x55 and shown at 7x: a smudged eye, uneven edges and green specks at the hair" width="259" />
      <br />
      <strong>Resized plainly to 33x55</strong>
      <br />
      Nearest sampling, shown at 7x: 1,033 colours, the ground's green left in 3 cells. Bilinear gives 1,275 colours and 413 soft pixels.
    </td>
    <td align="center" width="30%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/pixel-looks/kael-master.png" alt="The 1x sprite made from the same picture, shown at 7x: clean cells, a closed outline, a clear face" width="259" />
      <br />
      <strong><code>pixel_look.py master</code></strong>
      <br />
      The same picture read on its own grid, shown at 7x: 33x55, 48 colours, no soft pixel.
    </td>
  </tr>
</table>

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/pixel-looks/closeup.png" alt="The same part of the face twice: in the picture the blocks have uneven sizes and soft, stained edges; in the sprite every cell is one flat colour" width="742" />
  <br />
  <em>The same part of the face: the picture at 2x (left) and the sprite at 40x (right).</em>
</p>

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/pixel-looks/cast.gif" alt="The swordsman, the mage, the skeleton knight and the frost dragon on one ground line; each idles and plays one action in turn: a sword strike, a cast, a strike, a roar" width="808" />
  <br />
  <em><strong>The cast follows the first sprite.</strong> Every further character is drawn beside the first sprite in one picture (<code>ask-cast</code>, <code>cast</code>), so it keeps the pixel size and stands as tall: a mage, a skeleton knight and a frost dragon, 48 colours each.</em>
</p>

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/pixel-looks/sets.gif" alt="The swordsman's idle, walk, attack, hurt and victory sets and the dragon's roar, lunge and fall, each with its number of drawings" width="812" />
  <br />
  <em><strong>Poses, views and motion from the master.</strong> A pose is the master reproduced with one change (the sword pose: 217 cells changed, 91% of the master kept); a view is drawn beside the master. Motion comes from an image-to-video clip of that sprite: <code>pixel_motion.py</code> reads every frame back on the sprite's lattice and palette (the attack: 21 drawings picked from 145 video frames). The number is the drawings of each set.</em>
</p>

| Measured on the run (2026-11-12) | |
|---|---:|
| The swordsman's generated picture (the figure) | 1254x1254, 88,410 colours, blocks 15-30 px |
| The same picture resized to 33x55: nearest / bilinear | 1,033 colours / 1,275 colours and 413 soft pixels |
| `pixel_look.py master` | 33x55, 48 colours, 0 soft pixels, 2.5 KB |
| The cast: mage / skeleton knight / frost dragon | 45x56 / 50x55 / 87x86, 48 colours each |
| The sword pose from the master | 217 cells changed, 91% of the master kept |
| The attack set from one clip | 21 drawings from 145 video frames |
| The fight | 14 sets, 168 drawings; every drawing has only its sprite's own colours and no soft pixel |

What's new:

- **`pixel_look.py`** (generate2dsprite): `ask-master` and `master` draw the figure you like again, alone and large, and read it as the 1x master; `ask-cast` and `cast` draw every further character beside the master; `ask-pose`, `pose`, `ask-view` and `view` make poses and side or back views from the master; `lineup` puts everything on one ground line and reports the heights.
- **`pixel_motion.py`** (video2dsprite): `prepare`, `frames`, `finish`, `measure`, `breath`: the frames of an image-to-video clip read back on the sprite's lattice and palette, a loop or an action picked from them, and an `animation.json` 3.0 package with nearest sampling.
- **Only on request.** Nothing else changes: the HD, pixel and hibit finishes and their defaults are untouched.
- The reference sets the look (pixel size, shading, outline); the characters are your own. The whole route, what you accept and when, and its limits: [references/pixel-looks.md](../skills/generate2dsprite/references/pixel-looks.md).

## Hibit: real pixel art from flat AI art (v0.5)

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/hibit/hibit-gameplay.gif" alt="Pip's Star Grove: Pip the fox mage casts falling stars at magma slimes crawling in from both sides while coins drop" width="960" />
  <br />
  <em>Pip's Star Grove, a one-screen demo built only from hibit output: autopilot gameplay captured from the game canvas (480x270, shown at 2x). FX: <a href="https://github.com/patch-gg/pixelfx">pixelfx</a> by Patch (MIT).</em>
</p>

Never ask an image model for "pixel art": it paints fake, uneven pixels. The **hibit** style asks it for clean flat lineless art (at most 3 tones per material, no outlines) and makes the pixels afterwards: one palette per character learned from the source pixels, an 8x8 majority-vote downscale (every pixel is the palette colour that covered most of its cell, never a blend), hysteresis against flicker, eyes and glints kept, binary alpha, and a 1 px outline whose colour comes from the sprite itself.

<table>
  <tr>
    <td align="center" width="58%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/hibit/hibit-master-to-pixels.png" alt="Pip's flat lineless master still, the hibit finish of her idle at 80 px shown at 4x, and her 17-colour palette with the outline colour" width="520" />
      <br />
      <strong>Flat art in, pixel art out</strong>
      <br />
      The approved master (Codex) and the hibit finish of the idle at 80 px: 16 colours learned from the source plus the outline colour, which <code>--outline auto</code> takes from the sprite's dominant hue (#380500, a deep red-brown from the orange fur). Never a fixed orange.
    </td>
    <td align="center" width="42%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/hibit/hibit-cast.gif" alt="Pip idle, walk, cast and hurt, and the magma slime idle, crawl and attack, at 2x and real timing" width="360" />
      <br />
      <strong>Whole sets, one palette per character</strong>
      <br />
      Pip (idle, walk, cast, hurt) and a magma slime (idle, crawl, attack): Grok image-to-video clips through <code>sprite_set.py --finish hibit</code>, 12 fps. Every action reuses the first action's palette and outline.
    </td>
  </tr>
</table>

### FX: pixelfx (recommended) or the image route

For hibit effects we recommend **[pixelfx](https://github.com/patch-gg/pixelfx)** by Patch: a library of code-driven pixel-art effects (fire, arcane, impacts, weather, pickups, UI) that fits the style and renders for free on your machine. It is a separate MIT project: clone it yourself (`git clone https://github.com/patch-gg/pixelfx`, Node 18+) and the skill finds it. `fx_pixelfx.py check` picks the route; a route you name wins.

| | A: pixelfx installed (recommended) | B: image route (always available) |
|---|---|---|
| Frames per effect | 16-91 at 30 fps | 4 (one 2x2 sheet) |
| Cost | free (local Node) | one generated image per effect |
| Look | pixelfx's own style, recoloured with `--ramp` and `--snap` | your game's flat style and palette |
| Credit | every render ships `CREDITS.txt` (pixelfx's MIT license and notice) | the image route, like every sprite |

<table>
  <tr>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/hibit/hibit-fx-pixelfx.gif" alt="Route A: pixelfx star-fall recoloured to Pip's palette hits the slime, then a hit spark, a smoke poof and spilling coins" width="420" />
      <br />
      <strong>A: pixelfx</strong>
      <br />
      <code>arcane/star-fall</code> recoloured to Pip's palette, <code>impacts/hit-spark</code>, <code>spawn/poof</code>, <code>spawn/coin-drop</code>.
    </td>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/hibit/hibit-fx-imagegen.gif" alt="Route B: image-generated falling stars hit the slime with a ground burst, then white puffs and bouncing coins" width="420" />
      <br />
      <strong>B: image route</strong>
      <br />
      Codex 2x2 FX sheets, keyed and registered by <code>process</code>, made pixel art by the <code>hibit_fx.py</code> step (Pip's palette for the stars and coins, 6 learned colours for the spark and the poof).
    </td>
  </tr>
</table>

Full 50 s of autopilot play, same seed: [with pixelfx FX (MP4)](https://github.com/0x0funky/agent-sprite-forge/blob/media/src/hibit/pip-star-grove-pixelfx.mp4) · [with image-route FX (MP4)](https://github.com/0x0funky/agent-sprite-forge/blob/media/src/hibit/pip-star-grove-imagegen.mp4).

| Measured on the live run (2026-11-06) | |
|---|---:|
| Pip: palette (learned from the source pixels) | 16 + outline |
| Noise flicker removed by the hysteresis (vs the same majority without it): Pip's 4 clips / the slime's 3 | 32-40% / 10-24% |
| Auto outline colour: Pip / magma slime / Forge Bot | #380500 / #380500 / #002131 |
| Colours in the whole game scene: route B / route A (pixelfx light blending; only the star-fall snapped) | 65 / about 6,700 |
| Frames per effect: route B / route A | 4 / 16-91 |

What's new:

- **`master_still.py --finish hibit`**: masters as flat lineless cel-shaded art, the input the hibit finish wants.
- **`finish_frames.py hibit`** and **`sprite_set.py plan --finish hibit`**: the palette, the 8x8 majority-vote downscale, hysteresis, lone-pixel cleanup and the outline (`auto`, a `#RRGGBB`, `selective`, `dark` or `none`); 80 px heroes, 12 fps, nearest sampling in the engine export.
- **`hibit_plate.py`** (generate2dmap): 480x270 backgrounds (x4 = 1080p) with a 14-colour palette, a paper-cut smoothing pass and shade maps for lighting and hit flashes without new colours.
- **`fx_pixelfx.py`** (`check`, `list`, `render`) for route A and **`hibit_fx.py pixelize`** for route B.

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/hibit/hibit-outline-auto.png" alt="Forge Bot idle: the earlier bold pixel finish next to hibit with the auto, selective and fixed orange outlines" width="760" />
  <br />
  <em>Forge Bot: the earlier bold pixel finish, then hibit with the outline from the image (auto), the palette's shades (selective) and a fixed studio orange.</em>
</p>

# What 1.1.0 was tried on

A record of the three new ways in 1.1.0 - moves the image model designs, things that turn, figures in eight directions - made on 2026-12-27, before the release. It counts what went wrong as well.

**The same for everything below, except where other agents are named.** Agent: Claude Opus 5.6. Painter: the image model behind Codex CLI 0.179, on a subscription. One Windows 11 PC. No video clip, no Blender, no paid API call. The ways themselves had been found the day before with scripts of their own (six fighters, a wolf, a yard with a knight, a giant and six things); the tools were written from what that taught, and only what the tools made is counted here.

## Moves

| | Stone lion: walk | Stone lion: stamp | Fox girl: leap and strike | Umbrella boy: guard and take a blow |
|---|---|---|---|---|
| Size of the sprite | 90 x 78 dots | the same | 88 x 94 dots | 104 x 86 dots |
| Drawings, time | 15, 1.23 s a round | 13, 1.03 s | 13, 1.1 s, 67 dots forward | 12, 0.93 s |
| Coloured while painted | all four legs | nothing | both hands, both sleeves | both hands, both sleeves |
| Pictures painted | 17 for both moves | | 13 | 13 |
| of them in the result | 12 for both moves | | 7 | 5 |

One picture took the painter 0.7 to 1.2 minutes, 0.9 in the middle.

What had to be done again, and why:

- **Lion.** The first key drawings of the walk mixed up the legs, twice; since every whole leg has a signal colour of its own and its own name in every sentence they stay apart. One painted sheet mended six drawings of the walk; one of the six is still in it, the others gave way to drawings painted at even steps. The feet slid by 7 to 9 dots while they stood; the tool leans each leg by whole dots from the knee down (5 dots at most), and half a dot is left. By hand, before anything was painted: the farther front leg of the sprite was darkened, because the painter could not tell it from the nearer one.
- **Fox girl.** The first six key drawings had legs that were too long (15 % too tall in all); with "how many heads tall, how long the legs" in the plan the second six were right. One clean sheet came back on squares of 5.33 points instead of 4 and was painted once more. Of four drawings between two keys one had three hands and one repeated its neighbour; both were painted again on a small sheet with better sentences. Her 26 hands came right in one picture.
- **Umbrella boy.** The lower row of his key drawings was 9 % too small, so the sheet painted over them was done twice, the second time with that row enlarged by the tool. In three of six drawings between the keys a hand had let go of the handle; one painted sheet mended them. His 24 hands were painted twice. Six of the pictures were trials for the squares (below).

When the tool was finished, one sheet of the fox girl (four drawings between keys) was ordered and painted once more from the beginning, as a last proof. All four drawings were right at the first try, on squares of 4.00 points, and hands and sleeves came back to their own colours. The table does not count that picture; with it 54 were painted for the lion, the two people, the smith and the things.

All four sets went through `build_animation_clips.py` without a warning, and through `export_engine.py`. They and the smith below were loaded in Godot 4.5.1 without a window: the number of drawings, the times and the loops were right. Nobody has looked at them in a Godot scene.

## Squares

A picture that is read back needs its own squares to be found, and they should be the ones that were asked for. Over all sheets Codex had painted for us in December, measured with `forge_pixelgrid`:

| Asked for, points a square | Sheets that kept it |
|---|---|
| 4 | 81 of 110 |
| 5 | 6 of 24 (8 came back in squares of 4) |
| 7 | 0 of 2 |
| 8 | 8 of 10 |
| 9, 10, 11 | 3 of 3, 0 of 1, 1 of 1 |

A sheet is 1536 x 1024 points, and the painter likes squares that go into it evenly. So `painted_motion.py` asks for 8 or 4. The picture that is given for painting over matters as much: an averaged one came back on squares of 5.3 to 6.9, a clean one, every dot in one of the sprite's own colours, on exactly 4.00 - and once on 5.33. `ask --again` then has the same sheet painted over what was read: 3.999.

For the plain forms of things and bodies 4 points were clearly worse than 7 or 8, so `solid_forms.py` and `eight_ways.py` ask for larger squares.

## Things that turn

| | |
|---|---|
| Things | a cart with a tea kettle under an awning (22 solids), a well with a bucket (8) |
| Pictures | 3: the first had the shingles of the roof running the wrong way in one view, because the words had not said it; the second is the one that is used; the third was a trial with small squares |
| Kept of the outline | cart .951 (front), .952 (right), 1.0 (top); well .95, .987, 1.0 |
| Pieces | 21 and 18, eight sides each |
| Page | 61 frames a second in Chrome; 23 in WebKit on Windows, which draws on the processor |

## Eight directions

| | |
|---|---|
| Figure | a young smith, 56 rows, large head; designed by the painter from words, the body built to the measures of that sheet |
| Pictures | 7: the design, all sides standing, five sides walking. Every one was used at the first try |
| Drawings | 8 sides with 8 drawings a walk and 4 a stand (breathing is moved by code); 5 sides painted, 3 mirrored |
| Kept of the outline | .955 to .992 in all 40 drawings of the walk |
| Set by code | head and trunk of a side come from one drawing, every part has the tones it has while the figure stands |
| On a map | the finished map of the town under the sea (docs/worlds-2026-12-24.md), one line changed; walked with the keys in all eight directions |

## Other agents, with nothing but the guides

Everything above was made by the agent that also wrote the tools, which says little about the guides. So nine agents that had never seen this work got the skill folder, one request in everyday words and a limit of pictures. Each was asked to judge its own result and to write down where a guide or a tool had left it guessing. The first four:

| | Raccoon cook swings the pan | Beekeeper, eight directions | Rowing boat and mailbox | Robot with a hammer: one heavy blow |
|---|---|---|---|---|
| Agent | Claude Sonnet 5.6 | Claude Sonnet 5.6 | Claude Sonnet 5.6 | Codex CLI 0.179 with GPT-6.3 Astra |
| Time, painting included | 10 minutes | 8 minutes | 9 minutes | 8 minutes |
| Came out as | 10 drawings, 1.12 s | 53 rows, 8 sides, standing and walking | 32 sides; 20 and 14 pieces | 10 drawings, 0.97 s |
| Pictures painted, and used for the result | 6, 5 | 8, 7 | 4, 1 | 4, 4 |

What one still sees, enlarged:

- **Cook.** In the painted drawings the pan is a little smaller than in the sprite, and in the drawing of the hit the end of its handle is broken. His feet stand 4 to 9 dots aside during the blow and jump back at the end; `check` now names such a jump, and which drawing to move.
- **Beekeeper.** Thin from the side, and the net before the face reads as speckle from the front.
- **Boat.** The coil of rope read as a yellow ball, and the words of the order ("no line round it") and the agent's own ("dark outlines") had been at odds: three pictures went that way.
- **Robot.** In the drawing of the downswing the handle of the hammer is clearly longer than in the sprite, and in the wind-up the nearer arm crosses the helmet.

The first three ran before the guides were finished, and most of what they named was changed: the tools now give the next command with its real paths, name a part that hangs in the air or that nobody will see, say where on the sheet every view stands, warn of words that ask for an outline, and leave the finished sprite as it is when it stands in a move. Then the boat and the mailbox were painted once more from the same two forms and the same first words. It took one picture instead of four, and every outline was kept to the dot. The Codex had the changed guides, and still found two things. In Codex's sandbox on Windows, when it was set up without administrator rights, a program may not start another one; that stopped eight tools, five of them since 1.0. And a drawing between two others had been set down 21 dots aside, because the swung hammer made the tool take one foot for the other. Both are mended; the same painting, read again, stands right.

### The same robot three times

Which subscription does one need? The robot of the last column was ordered twice more: the same sprite, the same words, a limit of ten pictures, and each time an agent that had only the guides. One run each, so this shows what can come out, not who is better.

| | Claude Code, painting through Codex CLI | Codex CLI alone | Antigravity CLI alone |
|---|---|---|---|
| Agent | Claude Opus 5.6 | GPT-6.3 Astra | Gemini 4 Neon (high) |
| Painter | the image model behind Codex CLI | the same | Nano Banana 3 |
| Time, painting included | 64 minutes | 8 minutes | 23 minutes |
| Pictures painted, and used for the result | 10, 8 | 4, 4 | 2, 2 |
| Came out as | 17 drawings, 1.37 s | 10 drawings, 0.97 s | 8 drawings, 0.88 s |

- **Claude and Codex.** The largest move: the robot leans back on one leg, throws itself after the hammer and pulls the iron free again. Nine minutes were painting, most of the rest was repair: about 23 % of the dots of the painted drawings differ from the paintings, most of them moved (the handle made longer, the iron kept at one length, the sprite's own boots). One still sees that the eye has 56 dots in the sprite and only 32 to 50 in eleven of the drawings, a step in the handle in one of them, and a head that rises 16 dots at once on the way back.
- **Codex alone.** Both feet stay on the ground, so the blow looks lighter. The handle and the arm are named above.
- **Antigravity alone.** The same robot, clear and in the right colours, and a strong drawing of the hit. After the second picture its quota for pictures was empty, for about 41 hours, so nothing lies between the key drawings; and in the wind-up the hands change places on the handle. Its sheets came back at 1248 x 832 instead of 1536 x 1024 and could be read all the same.

What the three named was changed once more: `check` says which drawings go along when one is moved, a key drawing can be put right roughly before it is painted clean, a repair may go beyond the edge of a drawing, `ask` warns when a part is too dark to be dyed, and the guide says to measure what is held, to look at the feet even without a warning, and which sheets get larger squares. The three below worked with these changes.

### Codex alone, all three ways

So far only a Claude had made a thing that turns or a figure in eight directions. So three more agents got one request each, all of them Codex CLI 0.179 with GPT-6.3 Astra, working and painting without any other subscription, in the Windows sandbox without administrator rights.

| | Witch strikes with her broom | Ship's cannon | Astronaut in eight directions |
|---|---|---|---|
| Time, painting included | 11 minutes | 6 minutes | 8 minutes |
| Came out as | 13 drawings, 0.97 s | 32 sides; 16 pieces | 53 to 55 rows, 8 sides, standing and walking |
| Pictures painted, and used for the result | 5, 5 | 1, 1 | 6, 6 |

- **Witch.** A clear wind-up, a long lunge, the broom level at the hit, and all 22 hands closed round it. On the way back the broom gets shorter, her fists are a little larger than in the sprite, and at the hit the two arms are hard to tell apart. Gaps in soles and sleeves, two eyes and the ends of the straw were put right in the plan by the agent.
- **Cannon.** .945 to .983 of every outline was kept. Brass had run into the iron and the bands did not meet from one view to the next; the agent mended that on the finished form, with a script of its own. Small black dots stay on the barrel, and some pieces of iron are almost black where they broke.
- **Astronaut.** The gleam on the helmet changes sides in the mirrored views, the farther leg is hidden in some steps, and the feet slip a little. Set by hand: the two eyes from the front.

What they named was changed as well. The guide had promised that every verb prints the next command, and only some did: now all of `painted_motion.py` do, and what is printed runs as it stands. `solid_forms.py show` says where an opening is and how large, and when a part would lose its second colour. The order for a figure in eight directions no longer asks for eyes behind a glass or a veil. The guides got the commands and the sizes that had been missing. Our tests cover these last changes; no fresh agent has worked with them yet.

## The pictures in the README

The figures and things in them are the finished sets, unchanged. Each place behind the first four and on the map is one more picture by the same painter; the robots, the witch, the cannon and the astronaut stand on plain ground. Dust, splinters, the lamp that goes round, its light and the shadows were put in by a script made for these pictures; the smith on the map was filmed from the page itself. How the pieces of the cannon fly is that script's work too.

## Not tried

- Another painter, but for the two sheets of the robot by Nano Banana 3: no drawing between, no repair and no hand by it, nothing by Grok, and none of the three through a paid API. In the yard of the day before, Nano Banana 3 followed the plain form of a thing, Grok did not.
- Being hit, falling, climbing, two figures that touch; sprites without a dark outline; sprites over 100 rows.
- These guides with Grok as the agent, or with Antigravity for more than one move; a whole set of moves for one figure (the lion has two).
- The normal maps in an engine; a phone.

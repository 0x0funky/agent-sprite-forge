# Battle figures: a large figure that really moves

For the stage of generate2dmap (`hd2d-battle.md`, `hd2d-stage.md`), and for any fight seen from the side: a heroine of about 100 rows, a monster of 180 to 260. At that size a figure has hands, folds and a face, and motion made by cutting and shifting parts looks wrong at once. The way here: one approved design, a video model for the movement of the whole body, a few frames of it chosen by eye, each painted again as a finished sprite and read on one grid. For ordinary sprites (up to about 80 rows) and maps the way of [pixel-looks.md](pixel-looks.md) is enough: the clip's own frames, and only the torn ones painted again.

| Size | Rows | On the stage |
|---|---|---|
| A person | 96 to 110 | 50 to 52 cells to a unit: about 2 units tall |
| A colossus | 180 to 260, half the picture's height | 50 |

Under 90 rows a face easily loses its eyes when the pose is painted. At 80 rows they came back when "keep" said how the sprite draws them ("the eye is a dark pixel with a light one beside it, the mouth one or two pixels"). Judge a size at the scale of the game, not enlarged.

## 1. The design

Ask generate2dmedia `route_media.py image` for one figure, and show it to the user before anything else: everything later repeats it.

> One monster for a side-view battle scene in a game, a single figure, the whole body in the picture, seen from the side and a little from the front, facing right: (what it is, its materials, its colours, where it glows, how it stands). Drawn as refined pixel art for a large battle sprite: square pixels on one regular grid, about 300 by 200 pixels for the whole picture, a clear dark outline, flat clean clusters of colour, three or four tones to a material, no blur, no grain, no dithering. Soft even light from above, no strong cast shadows on the body. All feet on one ground line near the bottom, some empty space on every side, nothing is cut off. The background is one flat colour, pure magenta (255, 0, 255). No pink, purple or magenta on the figure. No shadow, no ground, no letters, no other figures.

    python "<skill-dir>/scripts/key_poses.py" design --painting gen/boss.png --rows 235 --output-dir boss/design

It keeps thin dark lines and closes the key colour; look at the enlarged picture beside the painting. Repair single cells by hand (section 4). `--loose` keeps things that float beside the figure (sheets, sparks).

A new character needs a design of its own. Do not name a game, a studio or somebody else's character.

**Another manner.** When the user wants the hero finer or drawn differently, paint one picture in that manner first (any figure, described by its marks: "slender, about three and a half heads tall, a small sharp face with narrow determined eyes, thin outlines in a dark tone of each material, five or six tones to a material, many small clean clusters, real folds and buckles"), show it, and send it as the first reference with "take only the MANNER from it", the approved design as the second with "this is WHO". A design that is to be read at 96 rows or less goes through `pixel_look.py ask-redraw --height 96 --ruler hibit` and `redraw`: read straight from a finer painting it loses its eyes.

## 2. Parts that break off

    python "<skill-dir>/scripts/breakable_parts.py" ask --plan boss/parts.json --output-dir boss/ask

One painting for each part, with THE ONLY CHANGE that this part is broken; `read` takes only the changed place, on the sprite's own cells; `states` puts together every combination (three parts: eight states from three paintings) and turns each lost piece in steps, always on whole cells. Say the change so that it can be drawn: "the horn is broken off close to the head, a short jagged stump is left, a thin dark crack runs down from it". A hole has `"piece": false`. A painting that changed the rest of the figure is refused: ask again.

What a broken part changes in the fight belongs to the choreography: a broken arm ends the attack with that arm, a broken leg makes it kneel, a horn that is gone leaves the last weakness open.

## 3. Moves

1. **The clip.** video2dsprite `prepare_i2v_input.py prepare --master PAINTING --action attack --facing right --output-dir ...` makes the first frame with room for the move; replace its words where the action is special (`--prompt-file`). Then `route_media.py video`, six seconds. What worked: the figure described again in full, the action in three beats ("it gathers its weight ... rears up, mighty and slow ... slams down with its whole weight"), "Keep the exact drawing style, colours, proportions and details of the still; six legs, one head, no new parts. No dust, no sparks, no camera shake. The camera is locked: no zoom, no pan, constant size." One clip an action; a struck, staggering clip starts from the broken state.
2. **The key poses.** `key_poses.py sheet --clip` numbers the frames. Choose by eye what holds the movement: the wind-up, the moment before the blow, the blow, the follow-through, the recovery; 6 to 10 for a great attack, 3 to 5 for a small one. A pose must read as a black shape.
3. **The paintings.** `key_poses.py ask --plan` writes for each pose a picture and a prompt: the pose, the approved design beside it, one scale. Send them through `route_media.py image` with both references, up to four side by side. Say in "say" what the body does (which feet stand, where the weight is, where the weapon points), never what it should feel like.
4. **One set.** `key_poses.py read` reads every painting at one scale, in one palette, each where it stands. Look at `overview.png` at the size of the game: number of limbs, hands on the weapon, the face, a colour in the wrong place.
5. **Life.** `key_poses.py sway` makes a loop of every pose that is held: hair, tails, cloth, chains bend from a still root and the chest breathes. It never cuts a part out.

```json
{"design": "gen/boss.png", "rows": 235, "palette": ["boss/design/sprite.png"],
 "who": "a colossal beetle that carries an ancient library on its back, ... exactly six thick jointed legs",
 "keep": "It is seen from the side and faces right. Six legs, one head.",
 "clips": {"slam": "gen/slam.mp4"},
 "poses": {"bow": {"clip": "slam", "frame": 51, "say": "it lowers its head for an attack, all six feet on the ground"},
           "rear": {"clip": "slam", "frame": 79, "above": 26, "shift": [0, 5.8], "say": "it stands reared up on its back legs"}},
 "sway": {"bow": {"pages": {"area": [[40, 130], [70, 130], [66, 175], [44, 175]], "root": [55, 131], "swing": 3}}}}
```

**Feet.** `poses.json` lists the feet of every drawing. Feet that stand through a move must stay on one cell: correct a drawing with `shift` until they do. A video model's camera drifts and grows the figure; `sheet` prints a hint for `size`.

**A pose no clip has** (dead, collapsed, kneeling for good) can be ordered without one: give the painter the last pose that was painted as the only reference, say what has changed since ("it lies on its side now, the legs folded, the lamp is out"), and read the picture with `key_poses.py design --rows N`, N being the height it should have beside the others. Lay it over the pose before it: the parts that stayed must have the same size.

**When a pose comes back wrong**, change the words or the frame, not the wrong drawing: a limb too many usually means that the frame itself was unclear, or that the clip grew one: look at the frame, leave the extra arm, an arc or dust out with `"erase"`, and say where each arm is ("the left hand holds the shaft below the right one"). If one pose fails three times, choose another frame.

## 4. Repairs, cell by cell

The painter is good and not faultless: a red band on a green leg, a page that hangs in the air, an eye without its light. `pixel_edit.py show --box` prints a part of a drawing as letters with their colours; `pixel_edit.py apply --edits` changes exactly the cells you type and writes a before/after picture. The same edits go into the plan as `"repairs"`, so that a new reading keeps them. Protect a finished face with `"keep"`.

Use it for a few cells. A hand, a face from nothing, a whole new pose are paintings, not repairs. In one test a face typed once by hand and laid on every pose at its place read better than eight painted ones.

## 5. Effects

One sheet for an effect, six stages in two rows of three: "A sheet of six drawings of one effect for a game, two rows of three, to be read from left to right and from top to bottom: (what it is, seen from the side). 1: ... 2: ... 3: at its largest ... 4: it tears open ... 5: ... 6: a few last drops. All six share one scale, every drawing stands in the middle of its own place, nothing reaches into the place of its neighbour. Drawn as refined pixel art: square pixels of 4 by 4 image pixels, five or six flat colours, hard edges, no soft glow, no half-transparent pixels. The background is one flat colour, pure magenta." Read it as `effects` in the picture plan of generate2dmap `hd2d_pictures.py`.

- Light and matter are two things: a slash, a flame, magic ink are light themselves; dust and smoke need the lamps (`"lit": true`).
- A jet out of the ground and a ring of dust stand on one ground line in every field (`"stands": true`); a burst starts from one point (`"from"`).
- Give a slash to the effect, not to the figure: the figure's drawing holds the blade, the sheet draws the arc.
- Loose things (pages, books, splinters) are a sheet of their own: each seen from six angles, with one drawing that lies on the ground.

## 6. Checks

| Look at | For |
|---|---|
| All poses side by side at game size, on the ground of the stage | one figure, one height, one palette, the same face |
| Every pose as a black shape | the move is clear without colours |
| The loop of a held pose | nothing stretches, the outline does not crawl |
| Two poses that follow each other, one over the other | standing feet stay |
| The first picture of the blow | weapon, hand and target meet |

Numbers from these tools (share of cells kept, colours, feet) find faults; they do not say that a drawing is good. Show the set to the user before it is animated on the stage.

Measured 2026-12-23: two clips two minutes; 17 key poses of 235 rows painted in under four minutes, four side by side, on a Codex subscription (no API cost); reading a few seconds; a heroine of 28 drawings 1 h 40 with all repairs and looks.

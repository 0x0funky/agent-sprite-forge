# Battle figures: a large figure that really moves

For the stage of generate2dmap (`hd2d-battle.md`, `hd2d-stage.md`), and for any fight seen from the side: somebody of about 100 rows, something great of 180 to 260. At that size a figure has hands, folds and a face, and motion made by cutting and shifting parts looks wrong at once. The way here: one approved design, a video model for the movement of the whole body, a few frames of it chosen by eye, each painted again as a finished sprite and read on one grid. For ordinary sprites (up to about 80 rows) and maps the way of [pixel-looks.md](pixel-looks.md) is enough: the clip's own frames, and only the torn ones painted again.

| Size | Rows | On the stage |
|---|---|---|
| A person | 96 to 110 | 50 to 52 cells to a unit: about 2 units tall |
| A colossus | 180 to 260, half the picture's height | 50 |

Under 90 rows a face easily loses its eyes when the pose is painted. At 80 rows they came back when "keep" said how THIS sprite draws them: how many pixels an eye has and which is the light one, how many the mouth. Judge a size at the scale of the game, not enlarged.

## 1. The design

The manner is the one the user chose for this game (generate2dmap `own-look.md`: three or four manners, far apart, side by side); a figure in another manner than its stage is sent back. generate2dmap `scene_words.py ask`, kind `figure`, writes the order: seen from the side and a little from the front, one figure, one ground line, even light, one flat ground colour, 300 cells across. Yours is `shows`:

- what it is and what it does in this world; then its outline, first the largest shape;
- its materials and where each is; the colours, and the one that is rare;
- where it is light itself; how it stands; how many legs, arms, horns: numbers are kept, "some" is not;
- three marks by which everybody knows it again from far away. A figure that is recognised only by its colours is not finished;
- for an opponent whose parts break: which ones, and that they are large, stand apart and can be missing.

Make the user two or three designs of an important figure, different in outline and not only in dress. Show them as black shapes too. Then send the chosen one through `route_media.py image` once more if something has to change, and show it before anything else: everything later repeats it.

    python "<skill-dir>/scripts/key_poses.py" design --painting gen/boss.png --rows 235 --output-dir boss/design

It keeps thin dark lines and closes the key colour; look at the enlarged picture beside the painting. Repair single cells by hand (section 4). `--loose` keeps things that float beside the figure (sheets, sparks).

A new character needs a design of its own. Do not name a game, a studio or somebody else's character.

**Another manner for one figure.** Paint one picture in that manner first (any figure, described by what one sees: proportions, edges, tones a material, size of the clusters), show it, and send it as the first reference with "take only the MANNER from it", the approved design as the second with "this is WHO". A design that is to be read at 96 rows or less goes through `pixel_look.py ask-redraw --height 96 --ruler hibit` and `redraw`: read straight from a finer painting it loses its eyes.

## 2. Parts that break off

    python "<skill-dir>/scripts/breakable_parts.py" ask --plan boss/parts.json --output-dir boss/ask

One painting for each part, with THE ONLY CHANGE that this part is broken; `read` takes only the changed place, on the sprite's own cells; `states` puts together every combination (three parts: eight states from three paintings) and turns each lost piece in steps, always on whole cells. Say the change so that it can be drawn: where it breaks, what is left there and how its edge looks, what one sees of the inside. A hole has `"piece": false`. A painting that changed the rest of the figure is refused: ask again.

What a broken part changes in the fight belongs to the choreography: the attack that needs the part is gone, and something else takes its place; a part that carried weight changes how it stands; a part that covered something leaves it open.

## 3. Moves

Two ways lead to the poses. **From a clip**, as below: good for heavy creatures and long movement, where nobody knows the poses beforehand. **From words** ([painted-motion.md](painted-motion.md)): the painter designs six moments from the finished sprite; no clip, hands and weapon stay in your hand; tried with figures up to about 130 dots.

1. **The clip.** video2dsprite `prepare_i2v_input.py prepare --master PAINTING --action attack --facing right --output-dir ...` makes the first frame with room for the move; replace its words where the action is special (`--prompt-file`). Then `route_media.py video`, six seconds. What worked: the figure described again in full, the action in three beats (how it gathers, the highest point, how it lands), each with what the weight does; that style, colours, proportions and the number of limbs stay as in the still; no dust, no sparks; a locked camera, no zoom, constant size. One clip an action; a struck, staggering clip starts from the broken state.
2. **The key poses.** `key_poses.py sheet --clip` numbers the frames. Choose by eye what holds the movement: the wind-up, the moment before the blow, the blow, the follow-through, the recovery; 6 to 10 for a great attack, 3 to 5 for a small one. A pose must read as a black shape.
3. **The paintings.** `key_poses.py ask --plan` writes for each pose a picture and a prompt: the pose, the approved design beside it, one scale. Send them through `route_media.py image` with both references, up to four side by side. Say in "say" what the body does (which feet stand, where the weight is, where the weapon points), never what it should feel like.
4. **One set.** `key_poses.py read` reads every painting at one scale, in one palette, each where it stands. Look at `overview.png` at the size of the game: number of limbs, hands on the weapon, the face, a colour in the wrong place.
5. **Life.** `key_poses.py sway` makes a loop of every pose that is held: hair, tails, cloth, chains bend from a still root and the chest breathes. It never cuts a part out. The stance in which a hero or a boss waits for its turn is seen longer than all blows together: there the whole body should breathe ([living-idle.md](living-idle.md)).

```json
{"design": "gen/boss.png", "rows": 235, "palette": ["boss/design/sprite.png"],
 "who": "what it is, its marks, exactly how many legs and arms",
 "keep": "from which side it is seen, where it looks, the numbers again",
 "clips": {"slam": "gen/slam.mp4"},
 "poses": {"bow": {"clip": "slam", "frame": 51, "say": "which feet stand, where the head is, where the weight is"},
           "rear": {"clip": "slam", "frame": 79, "above": 26, "shift": [0, 5.8], "say": "..."}},
 "sway": {"bow": {"mane": {"area": [[40, 130], [70, 130], [66, 175], [44, 175]], "root": [55, 131], "swing": 3}}}}
```

**Feet.** `poses.json` lists the feet of every drawing. Feet that stand through a move must stay on one cell: correct a drawing with `shift` until they do. A video model's camera drifts and grows the figure; `sheet` prints a hint for `size`.

**A pose no clip has** (dead, collapsed, kneeling for good) can be ordered without one: give the painter the last pose that was painted as the only reference, say what has changed since (how it lies, what is folded, what no longer shines), and read the picture with `key_poses.py design --rows N`, N being the height it should have beside the others. Lay it over the pose before it: the parts that stayed must have the same size.

**When a pose comes back wrong**, change the words or the frame, not the wrong drawing: a limb too many usually means that the frame itself was unclear, or that the clip grew one: look at the frame, leave the extra arm, an arc or dust out with `"erase"`, and say where each arm and each hand is, one after the other. If one pose fails three times, choose another frame.

## 4. Repairs, cell by cell

The painter is good and not faultless: a band in a wrong colour, a bit that hangs in the air, an eye without its light. `pixel_edit.py show --box` prints a part of a drawing as letters with their colours; `pixel_edit.py apply --edits` changes exactly the cells you type and writes a before/after picture. The same edits go into the plan as `"repairs"`, so that a new reading keeps them. Protect a finished face with `"keep"`.

Use it for a few cells. A hand, a face from nothing, a whole new pose are paintings, not repairs. In one test a face typed once by hand and laid on every pose at its place read better than eight painted ones.

## 5. Effects

One sheet for an effect, six stages in two rows of three: generate2dmap `scene_words.py ask`, kind `effect`. Say in `shows` what each of the six is (how it begins, at its largest in the third, how it tears open, the last bits), from which side it is seen and which way it goes. What an effect is made of belongs to this world: sparks, rings and smoke are what every game has. Read the sheet as `effects` in the picture plan of generate2dmap `hd2d_pictures.py`.

- Light and matter are two things: a slash, a flame, magic ink are light themselves; dust and smoke need the lamps (`"lit": true`).
- A jet out of the ground and a ring of dust stand on one ground line in every field (`"stands": true`); a burst starts from one point (`"from"`).
- Give a slash to the effect, not to the figure: the figure's drawing holds the blade, the sheet draws the arc.
- Loose things that fly are a sheet of their own: each seen from six angles, with one drawing that lies on the ground.

## 6. Checks

| Look at | For |
|---|---|
| All poses side by side at game size, on the ground of the stage | one figure, one height, one palette, the same face |
| Every pose as a black shape | the move is clear without colours |
| The loop of a held pose | nothing stretches, the outline does not crawl |
| Two poses that follow each other, one over the other | standing feet stay |
| The first picture of the blow | weapon, hand and target meet |

Numbers from these tools (share of cells kept, colours, feet) find faults; they do not say that a drawing is good. Show the set to the user before it is animated on the stage.

Measured 2026-12-23: two clips two minutes; 17 key poses of 235 rows painted in under four minutes, four side by side, on a Codex subscription (no API cost); reading a few seconds; a hero of 28 drawings 1 h 40 with all repairs and looks.

# A move from one finished sprite and words (`painted_motion.py`)

The image model that paints your characters also designs how they move. It gets the finished sprite and one sentence a drawing, and draws six moments of the move on one sheet. No clip is needed, nobody types an angle, no skeleton is posed. The tool writes the orders, brings every sheet to the sprite's own dots, size and colours, looks for faults and puts the drawings in order.

For figures seen from the side, on two legs or four, about 50 to 130 dots tall. A blow costs four to eight pictures, with a long weapon up to ten, a loop three to six; there is no video cost.

| What moves | Way |
|---|---|
| a blow, a leap, a stamp, a guard, a gallop; no video model at hand; a clip tore the weapon or changed the hands | this page |
| only Grok paints here, no Codex, no Antigravity, no image API | a clip ([pixel-looks.md](pixel-looks.md) section 5): its video model keeps the body's size and the hands on the handle better than its painted key drawings do |
| long soft motion, HD figures, a clip that is there already | a clip ([pixel-looks.md](pixel-looks.md) section 5, [battle-figures.md](battle-figures.md)) |
| a move that is worth two models, with a painter and a video model at hand: a hero's leap, long hair, a cape | the movement from a clip, every drawing painted (section 7) |
| a hero, a partner, a boss that stands and waits: the idle one looks at for minutes | [living-idle.md](living-idle.md): the breath is painted, head and feet stay the sprite's own |
| a small figure or a crowd that only has to breathe | `pixel_motion.py breath`, no picture |
| a small figure on a map, seen from above, four to eight directions | [eight-directions.md](eight-directions.md) |

All of them end in the same kind of set, so one character can have moves of every kind.

Everything about a move stands in one file, `plan.json`: the sprite, what the figure is, the sentences, the sheets, the order. `painted_motion.py --help` prints a whole one; start from it.

Key drawings first and the drawings between them later is how animation has been made for a hundred years; what the tool does is hold size, colour, limbs and hands together when an image model draws them.

## 1. Before the first picture

The sprite is finished: one pixel a dot, standing, accepted by the user ([master-still.md](master-still.md), then [pixel-looks.md](pixel-looks.md)). On four legs, or wherever two limbs look alike, the farther ones are a clear step darker in the sprite itself; repair that now (`pixel_edit.py`).

**Read the figure before you move it.** A small sprite is easily misread, and every later order inherits the mistake. Enlarge it eight to ten times with hard edges, lay the larger accepted picture beside it if there is one, and write down:

- how many arms and legs it has, and which is the nearer one of each pair;
- hand by hand, what it holds;
- where the held thing begins and where it ends. A long handle, a shaft or a bow is mostly held by both hands and runs across the body or behind it.

"A lump on the back" or "a short handle" is a guess: follow the outline to where the part grows out of the body. Then dye what you named (section 3) and look at the picture: a fist or a piece of the weapon in the colour of a leg means that you read it wrong. In a trial an agent saw one arm where two hands held one long handle: one arm struck, the old handle stayed on the belly in every drawing, and a painting that showed both arms was thrown away as wrong.

Ask yourself, and act it out if you can:

- What does this body want, and what does it weigh? What leaves the ground, what carries the weight?
- Which single drawing will everybody remember? It is the clearest black shape of the move, and it is held the longest.
- What does the free hand do? If the answer is "nothing", say where it stays.
- How does the body get back to where it started, with the same thing in the same hand?

## 2. Six moments (`"keys"`)

One sentence a drawing: which feet stand, where the hips and the weight are, what each hand holds and where it points, where the head looks. Never an angle, never a feeling, and never "as in the first picture": the sentences are used again on later sheets, where other pictures lie beside them.

- **The wind-up goes back**, away from the goal, and it is slow. The blow is the longest line. Then the body comes back the way it went.
- **No gesture without a reason.** A free hand that reaches forward before the blow looks like a second attack. If your sentence says it, the painter draws it.
- **Name the whole limb,** "the nearer hind leg, thigh and all", not only its paw, foot or hand: a sentence about a paw is often drawn with the wrong leg.
- **A loop** has two halves: moments 4 to 6 are 1 to 3 with the sides exchanged, sentence by sentence. For two legs often three moments are enough, and `"swap"` paints the other half.
- **A thing keeps its length, the figure its proportions.** Say once in `"keep"` how long the blade is against the head, how many heads tall the figure is and how short its legs are. Painters like to give a small figure longer legs; then it grows when the move begins, and `read` warns. It does not measure what is held: compare the weapon yourself, from the hand to its tip, in all six drawings.
- **Hands that go over the head** change places most easily there. Say which arm passes in front of the head and which one is hidden behind it.
- **`"measure"`** is a box round the head, or round something else that keeps its size and shape: by it the tool finds how large the free drawings are. All boxes are counted in the sprite's own file, from its upper left corner.

Look at the painting itself at once (and at `k1.png` ... of `read`; `check` begins with the next sheet). Count heads, arms, legs in all six; follow every hand up its own arm to the shoulder, every foot up its own leg to the hip. Is the sheet right and only small? The next one brings the size. Is one small thing wrong in a good sheet, a second hand, a glove in the wrong colour? Say it in `"wrong"` of the next one, and it is painted right in the same go. A wrong pose or wrong proportions: change the sentence and have the sheet painted again.

What you can put right yourself costs no picture: cut a handle that is too long, make one longer, set the sprite's own head on. `"repairs"` of `k2` count in the points of `k2.png` and may be rough, because the `fit` sheet is painted over them.

## 3. Dye what can be mixed up (`"marks"`)

While everything is painted, hands wear flat gloves of a strong colour, a whole sleeve or a whole leg has a colour of its own. The painter then knows one arm from the other, and so do you. The tool picks the ground and the colours, writes them into the sentences, and gives every part its own colours back at the end. In a sentence, `{nearer hind leg}` becomes the colour and the name.

- One hand and its own sleeve: two marks. On four legs: all four, each whole, from hip or shoulder to paw.
- Five at most at one time; a move names the ones it needs. Only real parts: a shadow, a patch or a lump that is dyed comes back as a limb.
- A mark with `"hand"` (what the bare hand is and holds) is painted as a hand at the end, section 6.
- Look at `1-sprite.png` of the first order: it shows the sprite as it is dyed. Is the whole limb in its colour, and nothing beside it, no fist and no end of a handle that belongs to another limb? Has the figure a small thing of nearly that colour, a lamp, an eye, a buckle? `ask` warns; dye fewer parts, or choose with `"signal"`.
- What is as dark as the outline keeps its colour. A black boot or a grey hose needs its own tones named in `"colors"`; `ask` says so. Gloves the figure wears in the sprite are dyed like hands, but need no `"hand"`.

## 4. The sheets

    python "<skill-dir>/scripts/painted_motion.py" ask --plan plan.json --sheet k --output-dir ask-k
    python "<skill-dir>/../generate2dmedia/scripts/route_media.py" image --prompt-file ask-k/prompt.txt --reference ask-k/1-sprite.png --reference ask-k/2-size.png --size 1536x1024 --out-dir gen-k
    python "<skill-dir>/scripts/painted_motion.py" read --plan plan.json --ask ask-k --painting gen-k/generated.png --output-dir k

Every verb prints what comes next under `next`, as a command that runs as it stands; `--help` shows the whole plan. If you have an image tool of your own, give it the words of `prompt.txt` as they are and the numbered pictures in their order, save the painting in the project and name it with `--painting`.

`read` warns when something looks odd. For a key sheet it prints how many points a dot has in every drawing; a bent or half hidden head misleads it, so compare the feet as well. For the other sheets it prints the size and how far the lowest dot is above the ground. That dot may belong to a weapon: whether a foot stands or a hammer hangs, look.

| Sheet | The painter gets | For |
|---|---|---|
| `keys` | the sprite, its size, six sentences | the move itself, free in size |
| `fit` | its own six drawings brought to the sprite's size and dots, as a rough; they stand as they fit, `drawings` of `ask` names them row by row | the same drawings, clean; what `"wrong"` names is put right |
| `between` | two sheets of six places, the finished drawings BEFORE on one, those AFTER on the other | what lies between two moments, at `"at"` of the way |
| `even` | a first and a last drawing in one row, one to six empty places | even steps, for the legs of a walk or run |
| `swap` | drawings of one half of a stride | the other half, near and far exchanged |
| `mend` | a wrong drawing beside its neighbours, and what is wrong | only the wrong place |

- The warning about sizes is worth a look: a painter likes to draw a whole row smaller, or a crouching figure larger. `"each"` on the fit sheet sets it right.
- **Two drawings instead of six** (`"only": ["k1", "k3"]` on a fit sheet) lie on squares twice as large, and painters keep to those better. Worth it for a large figure, for a long weapon, and when `read` says that the squares were left.
- `between` at .5 often comes out as the drawing after it. Say in its sentence what is different from both, or use `even`. How far along the way it lies the order says by itself. Name both hands there too, and what each holds: a hand nobody speaks of lets go. Two hands on one handle: say their order from the tip of the thing back to the body, else they change places or a third appears.
- **One wrong drawing does not cost a sheet.** `mend` it between its neighbours; up to three at once. They come back as `m1`, `m2` ...: write these into `"order"` where the wrong ones stood. Only what clearly changed is taken over; for a small move (a hand by two dots) name the place in `"area"`. A few dots are a line in `"repairs"`, in the words of `pixel_edit.py` (put, erase, recolor, fill, line, move); `"grow"` lays empty dots round the drawing first, when a blade has to become longer. A wrong pose is not mended but painted anew: a new small `between` sheet with a better sentence.

## 5. Order, time, feet

    python "<skill-dir>/scripts/painted_motion.py" check --plan plan.json --move guard --output-dir check-1
    python "<skill-dir>/scripts/painted_motion.py" join --plan plan.json --move guard --output-dir set-guard

`"order"` lists the drawings with their ticks, 60 a second; `check` shows them side by side, with heads, dyed parts and feet enlarged, their paths, and what looks odd. `sprite` is a drawing too, the finished sprite itself: a move that begins and ends with it goes into standing without a jump, and it stays as it was accepted, dot by dot.

- Fewer good drawings beat many that tremble. No drawing between the end of the wind-up and the blow: speed is a gap.
- Where to begin: wind-up 4 to 10 ticks a drawing, the blow 1 or 2, the held end 6 to 12, the way back 4 to 6; a run 3, a walk 4 to 6. Then watch it at the size of the game.
- A foot that carries weight stays on its dot, and so does a weapon as long as it rests on the ground. Where the drawings before and after stand on the same spots, the one between is put there too; `check` names what slides and by how much. **Look at the feet even when it says nothing**, after every sheet (`check --order "a2 b1 a3"`): with one foot on the ground the tool can take it for the other one, and a hammer on the ground counts as a foot.
- `"put"` moves a drawing to the side, and with it all that hang on it: on a `fit` sheet each drawing hangs on the one before it, on the other sheets on the one it was made from (`hangsOn` in `check.json`). Begin with the earliest, write only what is still missing, and run `check` again. `"air"` sets how high a drawing hangs. Where the feet stand right and only a tip hangs under the ground line, move that tip (`"repairs"`), not the drawing.
- A loop is held together by the body, not by the feet. For a walk name the dyed legs in `"legs"`, the farthest first: the tool finds the speed of the ground, gives every drawing its time and lets a standing leg lean by a few dots, until its foot goes back evenly. A warning names a drawing whose foot is farther off: mend that one.
- `"events"` name the drawing in which something happens (`hit`, `step_l`, `sfx` ...).

`join` writes the set: `clean/`, `motion.json` (with the paintings it was made from; which image model made them only you know, so note it beside the set), `clips.json` for `build_animation_clips.py`, and `look.webp`, the move beside the standing sprite on one ground line. For a game: `poses --from guard=set-guard ...` of video2dsprite's `pixel_motion.py`.

## 6. Hands

    python "<skill-dir>/scripts/painted_motion.py" hands --plan plan.json --set set-guard --output-dir ask-hands
    python "<skill-dir>/scripts/painted_motion.py" read --plan plan.json --ask ask-hands --set set-guard --painting gen-hands/generated.png --output-dir set-guard-2

`hands` cuts out every gloved hand, much enlarged, on a contact sheet; the painter takes the gloves off (the image route with `prompt-1.txt` and `1-hands.png`, as `next` says); `read` puts back only the dots inside the glove and writes a new set. Write in `"hand"` whose hand it is and what it does: a grip has the fingers side by side and the thumb over them; a free hand is loosely curled. How much can be seen depends on the size: up to about 50 rows a hand is a small round shape without a line in it, up to about 100 a mitten with a thumb, above that two groups of fingers. An open palm is a gesture: only where the move means it.

Hands come last, when the order and the places are final: the windows belong to exactly this set. Look at every hand on its own arm, before and after.

## 7. The movement from a clip, every drawing painted

For a move that is worth two models: a hero's leap, long hair or a cape that has to follow through. A video model knows how a body and all that hangs on it move together, but tears the quick moments; a painter draws clean. So the movement comes from the clip and every dot from the painter. It takes a video route and a painter that keeps to a rough: Codex, Antigravity or an image API. A battle figure of 90 rows and more can also be painted one pose a picture ([battle-figures.md](battle-figures.md)).

1. **The clip** ([pixel-looks.md](pixel-looks.md) section 5): `pixel_motion.py prepare`, the video route, `frames`. The words of `prepare` fit a blow on the spot and a jump straight up; for a flying kick or a leap forward write them anew. A braid or a cape that streams behind a runner needs more room than the standing sprite: widen the work region in `prompt.txt` and give `frames` the same with `--room`.
2. **The moments.** Choose them by their pose, on `frames-sheet.png`: the lowest point, the take-off, the longest line, the landing; for a run the landing, the passing and the push-off of each leg, so that the toe that stands goes back in even steps. A frame with a smeared fist still gives its pose. What the clip does not show comes from a `keys` sheet (section 2).
3. **The roughs.** `finish --pick` gives the chosen frames, one point a dot. Repair only what the painter cannot guess: a hand that is gone, a leg that ran into the other one. Dye the parts of `"marks"` in them as they are dyed in the sprite (`pixel_edit.py`).
4. **The record.** Put the roughs, trimmed, into a folder named like a sheet, and beside them a `drawings.json`:

       {"schema": "generate2dsprite.painted_drawings.v1", "sheet": "c", "kind": "keys", "cell": 1.0,
        "marks": {"nearer leg": "violet", "farther leg": "pink"},
        "drawings": {"c1": {"file": "c1.png", "up": 0}, "c2": {"file": "c2.png", "up": 12}}}

   `"up"` is how many dots the lowest dot of a drawing hangs above the ground line; `"marks"` names the colours that the plan gives (`"signal"`). In the plan it is a sheet of key drawings, `"c": {"keys": "kick"}`, and `"keys"` of that move has one sentence for each of them.
5. **The painting.** `fit` sheets with two drawings each, `"a": {"fit": "c", "only": ["c1", "c2"]}`, then `read`, `check` and `join` as always. Two on a sheet get 8 points a dot as long as both together are at most 177 dots wide; `"cell"` in the answer of `ask` says it. If it is 4, give the wide drawing a sheet of its own.
6. **Look across the sheets.** Hair and cloth change from one sheet to the next: say in `"keep"` how many strands or knots a braid has and which tones, and lay all drawings side by side. The accepted sprite stays as it is; where two legs have one tone in it, darken the farther one in the drawings of this move only.

Tried once, on a fighter of 51 x 90 dots with a long braid (2026-12-27): a flying kick and a run took 13 pictures, two clips and 65 minutes, and no dot of the clips was left in them. Half of the kick's roughs came from a `keys` sheet, all the others from the clips.

## 8. What you tell the user

Show the move at the size of the game, beside the standing sprite, on a ground line. Say how many drawings the painter made and what was repaired by code or by hand. What is not made is said too: a figure that can strike cannot yet fall.

## 9. What went wrong before

| Seen | Reason, and what helps |
|---|---|
| one arm strikes, the other hangs, a second handle lies on the body | the sprite was misread, two hands hold one thing (section 1); in a clip the words did not say it |
| the weapon changes hands in the middle of a blow | the sentences said "front hand"; dye both hands and sleeves, name them |
| the free hand lets go of the handle for one drawing, between two that hold it | only the key drawings named it; say it in the sentences between as well, then `mend` |
| two legs become one, or the farther one comes to the front | not all legs were dyed, or the sentence named the paw only |
| the hands change places when they go over the head | say which arm is in front of the head and which behind it; look at the painting before the next sheet |
| the weapon is longer in some drawings | nobody measured it: compare it from the hand to the tip before the `fit` sheet, cut or lengthen it in `"repairs"` |
| after a `"put"` other drawings stand wrong | they hang on the one that was moved and went along: write only what is still missing, the earliest drawing first |
| the figure shrinks when it crouches | the size was taken from a head that bends; look at the whole figure, use `"each"` |
| the body trembles in a loop | it was placed by its feet; the tool places it by the body |
| the figure grows when the move begins | the painter gave it longer legs than the sprite has: say in `"keep"` how many heads tall it is, and paint the key drawings again |
| lines are thick here and thin there | the painter worked on squares of another size than the order asks for; `read` says which. `ask --sheet a --again` lays the drawings that were read under the next painting, and that one keeps to them |
| feet slide back and forth | the painter's steps are uneven: `"legs"` in the move, then mend what is still off |
| a dyed part leaves a coloured edge | join cleans it; a real thing of that colour is kept, so choose what you dye |
| the face is blurred in one drawing | mend it beside its neighbour; do not clean faces by rule |

## 10. Worth reading

How long a wind-up, a blow and its end last: SLYNYRD's [Pixelblog 9](https://www.slynyrd.com/blog/2018/9/8/pixelblog-9-melee-attacks) and [56](https://www.slynyrd.com/blog/2025/5/23/pixelblog-56-top-down-character-attack-animation). Strong attacks with few drawings: [Mariel Cartwright's slides](https://media.gdcvault.com/gdcchina14/presentations/833784_MarielCartwright_PowerfulAndEffective_EN.pdf) (GDC China 2014). Hands in few dots: [2D Will Never Die](https://2dwillneverdie.com/tutorial/fix-my-sprite-volume-3/).

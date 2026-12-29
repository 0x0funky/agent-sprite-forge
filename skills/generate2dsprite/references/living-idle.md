# A figure that stands and lives (`living_idle.py`)

The idle is the drawing a player sees longest, and the first one to look dead. A scarf that waves on a body that stands still looks like a flag on a pole; the whole body one dot up and down looks like a lift. When something alive breathes, everything takes part: the knees give, the hips settle, the chest falls in, the shoulders drop, the hands go along, the head comes last.

An image model draws that well, from the finished sprite and words ([painted-motion.md](painted-motion.md)). What it cannot do is to draw one face, or one crack in a stone, twice the same. So there is one question behind this whole page: **which parts of the finished sprite must keep their own dots?** The painter gives the movement, the sprite gives what must not change, and `living_idle.py` puts both together.

| The figure | Its own dots stay | The painter gives |
|---|---|---|
| flesh and cloth: a person, an animal, about 50 to 130 dots tall | the head, the feet that stand | the whole body, drawing by drawing |
| stiff pieces: stone, armour, bones, a machine, a shell, of any size | every piece | only the places, where each piece goes |
| small, up to about 50 dots, or a crowd in the background | everything | nothing: `pixel_motion.py breath` of video2dsprite is enough |
| long hair or a wide cape is what one looks at, and a video model is at hand | the head, the feet | the cloth from a clip ([pixel-looks.md](pixel-looks.md) section 5), the body from here |

It costs pictures: two sheets for the breath and two for one small act, so four if all of them are good, eight with repairs, up to sixteen for a colossus with a large act. Say so before you begin. It is worth it for a hero, a partner, a boss: whatever the player looks at for minutes.

`measure` works on every set, also on an old one: how much moves in the upper, the middle and the lower part, and a picture of it. Begin there when somebody says that an idle is stiff.

    python "<skill-dir>/scripts/living_idle.py" measure --set set-idle --output-dir how-alive

## 1. Before the first picture

Look at the sprite enlarged and answer; the answers become the sentences.

- What does breathing in do to **this** body, and what does breathing out? A chest widens, a belly sinks, stones are pushed apart, plates open like gills, a slime spreads.
- What does it carry, and where does the weight press? Whoever holds something heavy lifts it with every breath.
- What is its temper: calm, hungry, tired, proud? It decides how long the breath is and how far it goes, not a word like "calm" in the order.
- What hangs loose, and from where? Scarf, tail, tassels, flames, chains: each has a root.
- What stays: which feet stand, does a weapon rest on the ground?
- Which small thing does only this figure do while it waits? It shoulders the sword anew, paws the ground, looks round, lets its lamp flicker. One such act, seen seldom, does more than ten more drawings of the breath.

## 2. How far: in its own measures

The usual mistake is too much. A painter who reads "she breathes deeply" draws somebody who squats and stands up straight. Two things help, and both are measured in the sprite, not guessed:

- **`"small"` in the move** says how far the highest and the lowest drawing are apart, in the figure's own measures: "the head sinks only by the distance from the eye to the chin", "the roof sinks by two thirds of the knob on top of it". The order then keeps the painter to the stance of the sprite.
- **`"keep"` in the plan** says the proportions as fractions from top to bottom: "the head with its hair is a quarter of the whole height, from the belt to the soles is a little more than half". Avoid "tallest", "stretched", "pressed up": painters answer them with longer legs.

What stands on the ground is said the same way: "its whole end lies ON the ground, nothing of it goes below the ground line". In the low drawings painters like to sink a long thing into the floor.

## 3. Take the loose ends off

What hangs free beside the body (the ends of a scarf, a tail, a flame) should not be painted six times: it moves in a time of its own. Name it in the file of parts and let `parts` take it off:

    python "<skill-dir>/scripts/living_idle.py" parts --parts idle.json --output-dir parts-1

`parts.png` shows every part in a colour, with a ruler. Look at it before you go on: does the head have all its hair and nothing of the weapon behind it, does the scarf have its corners? `base.png` is the sprite without the loose ends; it becomes the `"sprite"` of the painted plan, and `"keep"` says that the figure has none ("the scarf has no loose ends"). What lies **on** the body stays on it: what is under it nobody knows. A tail that covers half the leg is painted with the body.

A loose end gets its movement from `"sway"` (it bends round its root) or from a set that is there already: a fire or a cape that moves well in an older idle or in a clip of the same sprite is cut out of it with `"from": "set-fire"`, by the same area and colours, and moves as fast as there. `ends.png` shows every drawing of what swings. Is a tip cut off straight? Make the area larger, also beyond the edge of the sprite (`[-8, -8, 34, 38]`).

## 4. Six moments of a breath

One sheet of `"keys"` with `"small"`, then `fit`, as in [painted-motion.md](painted-motion.md):

1. the breath is full: chest wide, shoulders and arms carried by it, legs as in the sprite;
2. it lets go: shoulders first, the legs do nothing yet;
3. half out: the knees soften, the hips begin to sink, the chest is flat;
4. all out, the lowest: the back a little round, the arms hang, the head last;
5. the new breath begins below: the hips push forward, the belly fills, the shoulders are still low;
6. it rises: knees nearly as at first, the chest swells, the elbows leave the body.

The way up is another way than the way down; that is what makes it a breath and not a pump. In every sentence stand the feet, what each hand holds and how high it is ("at the height of the collar", "of the ribs"). Compare the six with the sprite before the next sheet: are the legs as long, is the head as large? A crooked but good drawing can be put right roughly in `"repairs"` before the `fit` sheet; wrong proportions are painted anew.

Six drawings are enough for a breath. Two neighbours that jump get one more between them.

**Time** (ticks, 60 a second): a breath in which the full and the lowest drawing are held 30 to 50 and those on the way 10 to 25; in all 1.5 seconds for something small and quick, about 2 to 2.5 for a person, 4 for a colossus. Fall slowly, hold, rise a little faster.

**The act** is a second move of the same plan, with four to six drawings of its own. It begins and ends near the lowest or the full drawing of the breath: use one of these as its first or last in `"order"`. Slow to gather, one held moment at the top, twice as fast down, and a small echo.

## 5. The parts, and joining

    python "<skill-dir>/scripts/painted_motion.py" join --plan plan.json --move breath --output-dir set-breath
    python "<skill-dir>/scripts/living_idle.py" join --parts idle.json --output-dir set-idle

`living_idle.py --help` prints a whole file of parts. Parts stand from back to front.

- **The head** needs only its area. The tool finds it in every painted drawing, lays the finished one there and takes away what the painter's own head leaves over. The area ends at the chin and follows the hair; what passes behind the head (a rod, a collar) stays outside.
- **Feet that stand** get `"still"`. They stay on their dots, and the painted leg leans until it meets them. If a warning says that a leg has far to lean, the painter moved the foot: look at that drawing, and have it mended when the leg looks broken.
- **In the act** some of them do not stand. A foot that is lifted, and every foot another limb passes in front of, gets `"in": ["breath"]`: its own dots are laid on in the breath, in the act the painter's drawing is shown.
- **Loose ends** get `"hangs"` (on which part), `"root"`, `"late"` (how many ticks the far end follows behind: 6 for something short and stiff, 15 for a long scarf) and `"sway"`, its own slow swing. A `"beat"` that is not the length of the breath keeps the two from marching in step. A tail hangs on a rump that the painter draws: make that place a part with `"shown": false`, a box of about 20 dots with some folds or shading in it; it is looked for, not laid on.
- **Lids**: `"half"` and `"shut"`, a few dots typed on the finished face as in `pixel_edit.py`. Closed, the dark line of the lashes lies one or two rows lower than in the open eye and skin takes the place of the eye. Falls at uneven times, now and then two in a row; never at the same moment of every breath. Figures without lids have something else: a lamp that dims, ears.
- **`"course"`**: three breaths and then the act; for a crowd or a small game one breath.

Every distinct drawing lasts `"every"` ticks: 2 or 3 for a hero on a large screen, 5 or 6 for a small game. The answer says how large all drawings together become. If that is too much for the game: larger `"every"`, a shorter course, or let the game itself lay the parts on the body and store each only once.

## 6. Stiff figures: carry the pieces

Stone that is painted twelve times boils. Here the painted drawings are looked at, not shown: from each of them the tool reads where every piece of the finished sprite went, and the piece travels there in whole dots.

- `"carry": ["breath"]` names the sets that are only read. An act with larger gestures may stay painted: it stands in `"sets"` and in `"course"`, not in `"carry"`. There the feet are laid on, and every part that names it (`"in": ["breath", "act"]` for the head). The cracks tremble a little, and in a quick move nobody sees it.
- Every dot belongs to a piece. Give each piece one or two `"seeds"`, points or strokes typed on its light side: it spreads from there to the dark lines. Twenty to forty pieces are right for a colossus; everything that could move by itself is one (fist, forearm, upper arm, shoulder, each foot). Look at `parts.png`; where two pieces run into each other, make the stroke longer.
- The order is the depth: the hips first, then the farther limbs, belly, chest, head, and last the nearer arm with what it holds.
- `"still"` for the feet. `"rests": [x, y]` for a thing that leans on the ground: that end stays, the other goes with the hand. `"late"`: a few ticks more for every piece farther from the chest, so that the movement runs through the figure. Tassels `"hang"`.
- `"amount"` (0.5 to 0.8) makes the way smaller than the painter drew it. Good: the painter exaggerates, and stone is heavy.
- `"inside"` is what shows between the pieces when the figure is full of breath: a light in two or three tones, brightest at the heart. Without it the gaps are dark.

## 7. Look at it

- `look.webp` at the size and speed of the game, beside the sprite as it stood before. Then the distinct drawings of `clean/` enlarged: neck, wrists, ankles, the root of what hangs.
- `moves.png` shows in colour what moves and how often. A dark lower half means a cut-out with waving cloth; the tool warns when less than a fifth of it ever moves. In the trials the lower part went from nothing, or a tenth, to about four fifths.
- Follow one dot of the face through all drawings: it moves with the head and never changes its place in the face.
- A feature the painter gave one drawing only (a third finger, a buckle) is seen as a flash: put it right in `"repairs"` of that drawing and join again.

## 8. What you tell the user

Show the old and the new idle side by side on one ground line, at one size, at the size of the game. Say how many pictures were painted, which parts are the accepted sprite's own, what was typed by hand (lids, seeds, repairs), and which states of the figure have no such idle yet: every other suit, weapon or wound needs its own drawings.

## 9. What went wrong before

| Seen | Reason, and what helps |
|---|---|
| it squats and stands up straight | no `"small"`, or "tall" and "straight" in a sentence; say the distance in the figure's own measures |
| the legs are longer than in the sprite | proportions were not said; measure them, write them as fractions into `"keep"` |
| the face flickers | the painted face was used; make the head a part |
| stones, plates or scales crawl | they were painted anew every time; carry the pieces |
| a corner of the scarf goes up and down with the head | the area of the head was a box; follow the hair, look at `parts.png` |
| the scarf comes loose from the neck | its `"root"` lies beside the place where it is tied |
| everything sways in step, like a toy | all parts have the beat of the breath; give each its own `"beat"`, let far things come `"late"` |
| light shines through the figure in a game with lights | a pin hole between two layers; the tool closes them, look once more after your own repairs |
| the weapon dips into the ground when the figure is low | the sentence did not say that its end lies on the ground |
| two legs end in one paw | the own foot was laid over a limb that passes in front of it; give the foot `"in"` without that set |
| a flame or a tail ends in a straight cut | its area ends too early; look at `ends.png` |

Tried on three figures (2026-12-29), all painted through Codex CLI from words, without a clip. The numbers are the share of the dots in the lower part that ever move, before and after.

| Figure | Pictures | Lower part |
|---|---|---|
| a fighter, 101 rows, a sword on her shoulder, a long scarf | 11, three of them wasted | 0 -> 82 of 100 |
| a stone colossus, 190 rows, made of 32 pieces | 16, three wasted | 12 -> 80 of 100 |
| a wolf on four legs, 78 rows, mane and tail of fire | 4, none wasted | 0 -> 87 of 100 |

The first two were put together by hand; the tool was made from what they had in common, and the numbers are those it reaches with the same paintings. The wolf was the first one made with it from the start.

## 10. Worth reading

SLYNYRD's [Pixelblog 52](https://www.slynyrd.com/blog/2024/9/26/pixelblog-52-idle-fighting-stance) on the fighting stance that breathes; AnimSchool on [breathing life into idle animations](https://blog.animschool.edu/2024/06/14/breathing-life-into-idle-animations).

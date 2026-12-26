# A level seen from the side: painted fronts with real depth

For "make me a side-scrolling game that looks rich": buildings, walls, cliffs, trees and things are paintings in real cells, but each has true depth. What stands out of a front stands out in the game too, throws shadows and passes the rest when the camera goes by; light falls on whoever walks past; rain, water and wet ground belong to the same light. `side_view.py` makes it from paintings and one level file, and puts it into one HTML page that is played in a browser. Commands run from the project root; `<skill-dir>` is this skill's folder (`${CLAUDE_SKILL_DIR}` in Claude Code).

**The trick:** the painter of a front also paints its depth map and its light map, the same picture in flat greys and with only the lamps left. Both lie on the painting exactly, so no part has to be measured or modelled.

**When something simpler is right:** flat layers that slide ([parallax-backgrounds.md](parallax-backgrounds.md)) for an engine project, a runner or a phone game that must stay small; platform kits and stage rules are in [side-scroll-scenes.md](side-scroll-scenes.md). A fight in one place, seen from the side, is [hd2d-battle.md](hd2d-battle.md).

| Need | Without it |
|---|---|
| An image route of generate2dmedia: 3 pictures a front (painting, depth, light), 2 or 3 a sheet of things, 1 each for ground, sky, far row, hanging lines, near silhouettes. A first level from one front and one sheet of things: about 10; one of 160 units with a dozen fronts: about 30. Two small fronts fit side by side on one painting (`names`), a strip below them (`box`), lines and silhouettes on one | stop and say so |
| Blender 4.2 or newer, free, for `bake`: `hd2d_stage.py blender` says which one is there | exit 3: ask the user to install it |
| Chrome, Edge or Chromium for `play` and `film` | the page can be built, but nobody has seen it: say so |

What comes out is a page with its own small renderer (plain WebGL 2), not a project of an engine. Say so before you begin when the user works in Godot or Unity: the paintings, the pieces and the figures can go there, the light cannot yet.

## 1. The way, and where the user looks

1. **The look**: place, time, materials, light and manner are the user's. [own-look.md](own-look.md): three or four manners of one place of this game with its hero in it, side by side. Every later order gets the chosen words and picture. → *Stop 1: which one, and is this the world?*
2. **One front, one sheet of things, the ground**, with their maps (section 2). `cut`, look at `overview.png`, a short level, `bake --samples 48`, `pack`, `build`, `play --places 8`. → *Stop 2: one picture of the real level.* Do not paint five fronts before this one is liked.
3. **The hero**: design, then 8 drawings of a run, 1 to 4 of standing, one each for rising, top, falling, landing (generate2dsprite `battle-figures.md`; ordinary sprites: `pixel-looks.md`).
4. **The whole level**, walked by the example game. `play` shows holes and gaps nobody can jump. → *Stop 3: a short film, and the page for the user's own hands.*
5. **The game**: foes, blows, a boss, effects, sounds, a title: your own script instead of the example (section 5).
6. **The film from the page**, handed over with what is not proven.

    python "<skill-dir>/scripts/scene_words.py" ask --plan paintings.json --output-dir ask-1
    python "<skill-dir>/scripts/side_view.py" ask --painting gen/NAME/generated.png --part "182=..." --shines "..." --output-dir gen/NAME-maps
    python "<skill-dir>/scripts/side_view.py" cut --level level.json --output-dir run/pieces
    python "<skill-dir>/scripts/side_view.py" bake --level level.json --pieces run/pieces --output-dir run/light
    python "<skill-dir>/scripts/side_view.py" pack --level level.json --pieces run/pieces --light run/light --output-dir run/data
    python "<skill-dir>/scripts/side_view.py" build --data run/data --title "..." --output NAME.html
    python "<skill-dir>/scripts/side_view.py" play --page NAME.html --output-dir run/play-1
    python "<skill-dir>/scripts/side_view.py" play --page NAME.html --output-dir run/look-1 --places 8,24,40 --size 1280x720
    python "<skill-dir>/scripts/side_view.py" film --page NAME.html --output-dir run/film-1 --seconds 20

After a new painting all steps run again; after a new drawing, a stand or a look only `pack` and `build`; after a change of the game only `build`. Something that was put elsewhere needs `bake` again: light belongs to a place (`pack` says what has moved).

## 2. The paintings

`scene_words.py ask` writes every order: the view, the ground colour, the even light and the grid are the tool's half; `shows` (what is seen), `shines` and the `manner` are yours, and it stops when they are missing. Its kinds, and what your words must settle for each:

| Kind | For | Say |
|---|---|---|
| `front` | a building, a cliff face, a wreck, a giant tree: whatever stands beside the way; 640 cells = 17.8 units wide | how many floors or parts, where the way in is and how high (a quarter of the picture is a door for a hero of 80 rows), and above all **what stands out and how far**: that becomes real depth. The screen ends 10.8 units above the way |
| `wall`, `strip` | long walls; posts, quays, banks, tree lines | what repeats and what interrupts it |
| `things` | up to eight single things, two rows | the height of each against the hero |
| `texture` | ground seen from straight above, a SQUARE picture, 256 cells | the direction of its parts; that nothing on it has a side |
| `far` | rows behind: one near with much contrast, one far and pale | the outline against the sky; everything lower is hidden |
| `sky` | about 1.86 times as wide as high | where the horizon is (a good third from the lower edge) and which side is bright; the page shows it about as it is painted. A sun that stands behind everything needs a sky that is bright all over, or the light comes from nowhere |
| `lines` | what hangs from one side to the other, up to four below each other | what hangs on each and whether it shines |
| `near` | dark shapes before everything, two from above, two from below | shapes only, no detail |

Look at every painting before you order its maps: is it seen straight from the front, does it stand on one level line, is the ground colour clean? Painters fill their sheet, whatever size was ordered: compare each piece in `overview.png` with the hero and correct its size with `wide`, smaller for a thing that came out too large.

**The two maps.** `side_view.py ask` writes their words, one call each with the painting as the only reference and its size. Say with `--part` what has which grey in THIS painting; it says the same to the painter:

| Grey | Means | Cells before the wall |
|---|---|---|
| 25 | openings and what is seen inside | -5 |
| 60 | the main surface | 0 |
| 97 | flat on it: frames, bands, ribs | 9 |
| 136 | a hand far out | 14 |
| 182 | an arm far out; the middle of something round, 136 at its two edges | 23 |
| 225 | farthest, or hanging free before the rest | 34 |

`"deep": 0.5` halves them. Small free things: far parts 60, middle 97 and 136, near parts 182. The light map (`--shines`) is only for paintings in which something is light itself.

A lamp must stand out to throw light: tell its part grey 136 or lighter. `cut` reads the greys as it finds them, warns when a map does not lie on its painting or has one grey only, and shows every piece from the side in `overview.png`: does what should stand out stand out, is an opening deeper, does a lamp hang free? Ask again for a map that is wrong; never paint it by code.

## 3. The level

One JSON file, paths relative to it. x runs right, y away from the camera, z up; one unit is 36 cells, so a hero of 80 rows is 2.2 units tall. The hero walks at y = 0. The camera stands level, 20 units before the way, and shows 12.5 units from top to bottom: at a wall on y = 4.3 from z = -4.4 to 10.8, and ground from y = -7.1 on. `side_view.py --help` shows the form of a level with everything in it.

| Part | What it says |
|---|---|
| `pieces` | `{NAME: {painting, depth, light, wide}}`; `wide` = cells across (640 for a front), `key` = its ground colour when it is not magenta. `names` and `rows` for a sheet of things, `box` [left, top, right, bottom] in px for a part of a painting, `deep` a factor for the depth, `colors` (120). Every lit window gets one depth and its thin bars two cells more (a painted map is rough on bars of one or two cells); `"panes": false` leaves them as painted |
| `put` | where each stands (run `cut` once with `"put": []`: `overview.png` shows every piece with its name and its size in units): `x` its left edge, `y` its wall (what stands out comes nearer), `z` its foot; `turned` mirrors it; `like` takes the light of another place of the same piece, for long strips that repeat |
| `floors` | `x` and `y` from and to, `z`, `tile`, `wet` 0 to 1. A body stands on them; below its edge a floor is a wall. It is as thin as paper: see "a gap in solid ground" below |
| `end` | where the hero's way ends (he stops 0.6 before it). The picture reaches 8 units farther: let floors, front strip and fronts go on that far, or the last picture shows the end of the world (`cut` says so) |
| `stands` | tops of things one can stand on: `x` from and to, `z`; `through` for those one can also walk past |
| `water` | its height; who falls in comes back where the ground was safe. It is one plane under and behind the whole level, not a brook: a far row that stands nearer than y 60 gets its foot wet. `look.water` is its colour. A sky behind open water wants its horizon in the middle of the picture. At the lower edge of the picture one sees the ground at y = -7, so a quay whose foot stands at y has the water line at z = 5 - 0.3875 (y + 20) at the lowest |
| `far`, `sky`, `hang`, `near` | rows behind with `cells` a unit, `y`, `z`, `strength`, `tint`, `warm` (1: what is warm in the row shines, for rows with lit windows); lines by their number in the painting with `x`, `y`, `z`, `wind`, `glow`; `cells` of a line = its cells / the distance between the two things it is tied to; silhouettes with `x`, `from` above or below, `share` = how far they reach into the picture (about as much as the drawing is high, or a twig is cut off and its leaves float), `turned` mirrors one, `both` puts its mirror image on its left side too, `strength` and `tint` for all of them; they are always 58 cells a unit and out of focus, so draw them simple. Things and lines are counted from 0 |
| `figures`, `effects` | `from` one or several `poses.json`, of `key_poses.py` or of `pixel_motion.py poses`, which makes one from finished clips (`--from run=SET --from top=SET:4 --air top`); sheets of six stages with their painted `cell` in px, `twice` for coarse ones |
| `air` | what falls, rises or drifts through the picture, a list: `colours`, `count` in the picture, `fall` (units a second, negative rises), `drift`, `swing`, `size` in units, `round`, `power`, `fade`, `y` [from, to]; or `smoke` [[x, y, z], ...] with `high`, how high it rises |
| `light`, `look`, `game` | section 4; what your script reads. The example reads `game.hero`: `run` (names of drawings), `steps`, `stride`, `lamp`, `glide` (how fast he sinks with the jump key held), `dust` and `drops` (colours) |

Distances that suit this camera: fronts at y 4.3, things before them at 2.4 to 3.4, things to jump on at 0.6; a floor from y -2.6 to 4.3 with a strip below its edge at y -2.2; far rows at y 19, 38 and 128 with 21, 13.5 and 3 cells a unit; a break in the fronts every 20 to 30 units, where one sees far. The example hero runs 7.5 units a second, jumps 3.2 units high (a short press 1.7) and 5.7 wide: gaps up to 5 and steps up to 3 are comfortable. At y 4.3 everything above z 10.8 is cut off: a tower that must be seen whole stands farther back. Ground tiles are squares; the lower edge of a front is z 0 of the ground it stands on.

- **Nothing may end in nothing.** Without water and without a front strip a floor begins at y = -7.5, or the sky shows below it (`cut` says so).
- **A front strip** stands at y < 0 with its top just under the floor, and the floor reaches farther to the front than the strip: the top of a piece is its uppermost row of cells drawn out backwards, black and white stripes where it is seen.
- **A gap in solid ground needs banks,** or it looks like a stripe painted on the ground. For each edge put slices of the front strip (`box`, about 40 cells wide, from the middle of a post or a stone and not from a joint) four or five times one behind the other; `deep` may be more than 1 for them, and a second row below the water line hides the end of the first. A rock or two before them. A floor on posts needs nothing.
- **Never the same front twice in one picture:** the screen shows two or three at once.
- **What stands in the hero's lane** gets `"deep": 0.7`, or it shows a broad dark side, and not his colours.
- **Two walls that meet:** the painter outlines the ends of a wall, so a dark line shows at the joint. Cut the ends off with `box`, or put something or a gap there.
- **A line that hangs needs two things it is tied to.** Look at the whole level from far away, `play --places 80 --view 60` (the bare band between water and sky is there only from so far).
- **The hero is drawn before the things on his way** (`look.front`, 1.6 units). Only what stands nearer than that hides him; put little there, and nothing where one fights.

## 4. Light

Without `light` and `look` it is a plain white day: a wall shows its painted colours within a tenth, nothing is tinted, nothing falls. That is a place to begin, not a result. What shines in the light maps really shines: panes, lamps that stand out 14 cells or more, signs. The rest is a sky and one distant lamp, sun or moon.

Take every colour from the picture the user chose (own-look.md, section 5), and set the parts by what they do:

| Part | What it does |
|---|---|
| `light.sky` [colour, power] | fills all shadows. 0.6 is the plain day, 0.4 a night one can still see in, 0.2 leaves the lamps alone |
| `light.sun` `power`, `soft` | power / sky = how hard the picture is: about 1.5 with `soft` 9 is an overcast sky or a moon behind mist, 3 the plain day, 6 to 12 with `soft` 3 a low sun |
| `light.sun.from` [x, y, z] | where the lamp stands: left (-) or right, before (-) or behind the fronts, up. From the side the depth shows; straight from the front it is hidden; low ([0.95, -0.4, 0.4]) gives long shadows |
| `light.window`, `lamp`, `sign`, `lamps` | how strongly painted light shines; by day halve them |
| `light.flash` | lightning: a colour and a power of its own, a second light for everything, twice the time to bake |
| `look.fog`, `thin` | the colour of the air and how fast it thickens: 0.004 is a clear day, 0.012 takes the houses behind. Without `fog` it has the colour of the sky's light |
| `look.ambient`, `own`, `rim` | what a figure gets when no lamp is near (about a fourth of the sky's light), how strongly the light of the place falls on it, its bright edge (about 0.1 for figures that have an outline of their own) |
| `far` `strength`, `tint` | a row farther away is nearer to the colour of the air |
| `look.rain`, `wet` | 0 to 1; `wet` mirrors lamps on the ground, without rain too. Every other weather is `air` (section 3) |
| `look.saturation`, `shadows`, `lights`, `corners`, `grain`, `glow` | the grade; all off but a little glow. Change the light first |

After a change of `light` bake again, after a change of `look` only pack.

## 5. The game

`build` without `--game` takes [example-walk.js](../assets/side-page/example-walk.js): run, jump, land, fall into the water, come back, with sounds and splashes. Copy it beside the level and go on from there; its head says what a game is (`begin`, `step`, `view`, `buttons`), `world.js` has the rules (`move`, `grounds`, `wall`, the camera), the head of `draw.js` everything a picture may contain: drawings, effects that are light, sparks, lamps that light the place, shadows under feet, a flash. A game steps 60 times a second and never draws in `step`: so it also runs without a picture, and a film and a test see the same game.

- **Drawings follow the way, not the clock** (`stride` = units a drawing): no sliding feet. Steps are heard when a foot comes down (`steps`).
- **A jump forgives:** 7 steps after the edge it still counts, 8 before the ground already; a held key jumps higher.
- **A blow is read before it lands:** foes 26 to 40 steps of wind-up, a boss 34 to 44, with a drawing of its own; the hit stops everything for 4 to 8 steps, and its flash fades during the stop.
- **Effects have their own dice** (not `World.rnd`), or a new spark changes the course of the fight.
- **The light of a blow stays small** on a large figure (`size`, `of`); a boss pushes the hero aside instead of standing in him.
- Test it as rules first: a small script that plays the level without a picture finds a gap that is too wide or a fight that never ends in a second.

Sounds: `hd2d_page.py sounds`, its folder as a second `--data`. The example calls `jump land splash step.1 step.2 step.3`, plays `music.title`, and `air.*` goes on all the time. What sounds made by code are taken for is in [hd2d-game.md](hd2d-game.md#5-sounds).

## 6. Look, play, film

`play` sends a runner from the left to the right, who jumps when something is in the way; pictures every second on `sheet.png`, how long a picture takes at 1920x1080, what is missing. He runs 7.5 units a second, so `--seconds` = units / 7.5 + 1, or the rest of the sheet shows him standing. It warns with the place where he gets no farther, with every place where he fell, and when he did not reach the end in 30 seconds or more. `--keys` plays your own keys: `[[5, "right", 1], [">31.5", "jump", 1], ["+20", "jump", 0]]` (a step, a place the hero passes, so many steps after the last key); `{"start": {"x": 26}, "keys": [...]}` begins somewhere else. `--places` shows the level without playing, `--at 3.5,4` single moments. `film` records the page itself, 60 pictures a second, with its own sound (`--crf 21` for a file to send; a film longer than the runner's way needs keys with stops); it may be called so: "played by a program, filmed from the page".

| What you see | Cause and remedy |
|---|---|
| A front looks flat | the map has too few steps, or the light comes from the front: more `--part`, let the sun stand at the side |
| Thin things before a lit window lie flat on it | `"panes": false` for this piece |
| A lamp throws no light | its painting has no light map, or it stands out less than 14 cells: grey 136 or lighter |
| A seam in the ground colour round a thing | something in the painting has a colour like it, or the ground is not pure: another `key`, ask again |
| A row of thin things (blades, rails) looks torn | too fine for its cells: ask for parts "two or three pixels wide" |
| Empty from far, crowded from near | big shapes first (one that rises, one that is missing), small things in groups of three |
| Cells of an effect are coarser than the figure's | `"twice": true`, or ask for smaller cells |
| Every house is black on an iPhone or in Safari | packed with 1.0.0 or 1.0.1: `pack` and `build` again. In code of your own never keep numbers in the transparency of a picture: Safari turns the colour of a fully clear dot to black |
| The runner does not get past x | a gap over 5 units, a step over 3, or a `stands` that is missing |

## 7. Time, cost, and what nobody has proven

Measured on one PC (RTX 4090, Windows, Blender 5.2.5, one agent, 2026-12-23): a picture 45 to 60 s, four side by side; for a level of 39 places `cut` 17 s, `bake` 53 s with three Blenders, `pack` 9 s, `build` 1 s, `play` 6 s; 20 seconds of film at 1280x720 in 22 s; the page 8.8 MB without sounds, 1.3 ms a picture at 1920x1080. A whole small game on it (a hero, three kinds of foes, a boss, music) took 2 hours, 136 pictures and 19 clips; on subscriptions that is quota, with API keys tell the user the price first.

Levels were made this way by day, at evening and in the rain at night, one of them by a fresh agent that had only this guide (12 pictures, 29 minutes to the finished page, 60 units). **Not proven:** a real phone, Safari itself (its engine, WebKit, drew the page on Windows), a weak graphics card, a real pad, that the level is fun. Ask the user to play it with keys and with a finger.

When it is published say what is true: an image model painted fronts, maps, things and figures, a video model gave the movement, the agent built the level, the light and the game and chose the moves. It is not "drawn by hand". The page holds all drawings; put it nowhere public without the user's word.

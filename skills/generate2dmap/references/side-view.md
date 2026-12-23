# A lit street for a side-scrolling game: painted fronts with real depth

For "make me a side-scrolling game that looks rich": houses, walls, trees and things are paintings in real cells, but each has true depth. Balconies, eaves and lamps stand out, throw shadows and pass each other when the camera goes by, light falls on whoever walks past, and rain, water and wet boards belong to the same light. `side_view.py` makes it from paintings and one level file, and puts it into one HTML page that is played in a browser. Commands run from the project root; `<skill-dir>` is this skill's folder (`${CLAUDE_SKILL_DIR}` in Claude Code).

**The trick:** the painter of a front also paints its depth map and its light map, the same picture in flat greys and with only the lamps left. Both lie on the painting exactly, so no part has to be measured or modelled.

**When something simpler is right:** flat layers that slide ([parallax-backgrounds.md](parallax-backgrounds.md)) for an engine project, a runner or a phone game that must stay small; platform kits and stage rules are in [side-scroll-scenes.md](side-scroll-scenes.md). A fight in one place, seen from the side, is [hd2d-battle.md](hd2d-battle.md).

| Need | Without it |
|---|---|
| An image route of generate2dmedia: 3 pictures a front (painting, depth, light), 2 or 3 a sheet of things, 1 each for ground, sky, far row, hanging lines, near silhouettes. A first street from one front and one sheet of things: about 10; the street of 160 units these numbers come from: about 30. Two small houses fit side by side on one painting (`names`), a wall strip below them (`box`), lines and silhouettes on one | stop and say so |
| Blender 4.2 or newer, free, for `bake`: `hd2d_stage.py blender` says which one is there | exit 3: ask the user to install it |
| Chrome, Edge or Chromium for `play` and `film` | the page can be built, but nobody has seen it: say so |

What comes out is a page with its own small renderer (plain WebGL 2), not a project of an engine. Say so before you begin when the user works in Godot or Unity: the paintings, the pieces and the figures can go there, the light cannot yet.

## 1. The way, and where the user looks

1. **One picture of the whole place** in the manner you mean, lit, with the hero in it: 1536x1024, seen exactly from the side, the hero a fifth of the picture's height. It is never used in the game, but every later prompt gets it as a reference. → *Stop 1: is this the world?*
2. **One front, one sheet of things, the ground**, with their maps (section 2). `cut`, look at `overview.png`, a short level, `bake --samples 48`, `pack`, `build`, `play --places 8`. → *Stop 2: one picture of the real street.* Do not paint five fronts before this one is liked.
3. **The hero**: design, then 8 drawings of a run, 1 to 4 of standing, one each for rising, top, falling, landing (generate2dsprite `battle-figures.md`; ordinary sprites: `pixel-looks.md`).
4. **The whole street**, walked by the example game. `play` shows holes and gaps nobody can jump. → *Stop 3: a short film, and the page for the user's own hands.*
5. **The game**: foes, blows, a boss, effects, sounds, a title: your own script instead of the example (section 5).
6. **The film from the page**, handed over with what is not proven.

    python "<skill-dir>/scripts/side_view.py" ask --painting gen/house.png --output-dir gen/house-ask
    python "<skill-dir>/scripts/side_view.py" cut --level street.json --output-dir run/pieces
    python "<skill-dir>/scripts/side_view.py" bake --level street.json --pieces run/pieces --output-dir run/light
    python "<skill-dir>/scripts/side_view.py" pack --level street.json --pieces run/pieces --light run/light --output-dir run/data
    python "<skill-dir>/scripts/side_view.py" build --data run/data --title "Harbour street" --output street.html
    python "<skill-dir>/scripts/side_view.py" play --page street.html --output-dir run/play-1
    python "<skill-dir>/scripts/side_view.py" play --page street.html --output-dir run/look-1 --places 8,24,40 --size 1280x720
    python "<skill-dir>/scripts/side_view.py" film --page street.html --output-dir run/film-1 --seconds 20

After a new painting all steps run again; after a new drawing, a stand or a look only `pack` and `build`; after a change of the game only `build`. Something that was put elsewhere needs `bake` again: light belongs to a place (`pack` says what has moved).

## 2. The paintings

One picture a call through `route_media.py image`, with the picture of the place as reference ("The attached image shows the town it belongs to and the richness of drawing that is wanted, but it is lit; this new picture is not"). The prompts for fronts, things, strips and hanging lines end with these two blocks, with this painting's own number of cells (the ground gets them with other forms: "every stone lies flat and is seen from straight above"; the picture of the place, the sky, the far rows and the silhouettes have light of their own and get the first block only):

> Drawn as refined pixel art: square pixels on one regular grid, about 640 by 427 pixels for the whole picture, rich fine detail, clear clusters of colour, a light edge, a middle tone and a dark edge on every form, no blur, no grain, no dithering.
>
> The light is completely even over the whole picture, as on a grey day: no moonlight, no lamplight on the walls, no cast shadows, no glow, no reflections, no bright or dark zones. Only the panes of the windows, the paper of the lamps and the sign boards themselves are bright, in flat warm colours. Colours: (the few of this place). No pink or purple. No figures, no letters, no writing.

| Painting | Words that worked | Cells |
|---|---|---|
| A front | "Paint ONLY one old wooden tea house of two floors, at most nine tenths of the picture high (the screen ends 10.8 units above the street), as a flat elevation for a stage set: seen exactly from the front, without any perspective, every upright line upright, every level line level ... Ground floor: ... an entrance ... exactly a quarter of the picture's height ... Everything around and above it is one flat colour, pure magenta (255, 0, 255) ... The house runs off the lower edge of the picture; it stands on a level line there. Nothing stands in front of it." Name what stands out: eaves, balconies, brackets, lamps, awnings | 640 wide (17.8 units) |
| Things | "Eight things, well apart from each other in two rows of four, none touches another or the edge of the picture; all are drawn at the same scale and each stands on its own level foot line" | 640 wide |
| A long strip (a boat house, the posts under a street, a quay wall) | "runs from the left edge to the right edge", its upper edge "one straight, exactly level line" | 905 wide, from a picture three times as wide as high |
| Ground | "A flat texture for a game, seen exactly from straight above ... broad planks that all run from the upper edge to the lower edge ... The pattern goes on over all four edges without any frame. Nothing lies on it". For stones or earth: "flat field stones in trodden earth, every stone seen from straight above, no stone has a side". A SQUARE picture: of any other only a square is used | 256 wide |
| Far rows | "A wide strip for the background of a side-scrolling game ... The sky above them is one flat colour, pure magenta": one with much contrast for the near roofs, one "in pale, hazy tones with very little contrast" | 720 or 905 wide |
| Sky | about 1.86 times as wide as high, no houses, "stepped tones instead of smooth gradients", the horizon a good third from the lower edge with the warmest band directly on it (what is lower is hidden by the far rows). The page shows it darker than it is painted: for a day or an evening ask for light, pure colours and set `look.sky` to 1.5 | 512 to 768 |
| Hanging lines | "Four things below each other, each runs from the left edge to the right edge of the picture and hangs in one gentle curve, none touches another": washing, lamps, flags | 640 wide |
| Near silhouettes | "Four dark silhouettes for the very front ... in a two by two arrangement": two that come in from the upper corners, two that stand on the lower edge; "almost black blue, no lights" | 512 to 640 |

**The two maps.** `ask` writes their words, one call each with the painting as the only reference and its size. `depth.txt` suits a house; for anything else change the middle part and say for every part of THIS painting which grey it has: wall 60, what lies deeper 25, then 97, 136, 182 and 225 for what stands out farthest ("the round columns: (182, 182, 182) in the middle, (136, 136, 136) at their two edges; the red banners: (136, 136, 136)"). Small free things: far parts 60, middle 97 and 136, near parts 182. `light.txt` is only for paintings that have a lamp or a lit window. The greys become 5, 0, 9, 14, 23 and 34 cells; `"deep": 0.5` halves them.

`cut` reads the greys as it finds them, warns when a map does not lie on its painting or has one grey only, and shows every piece from the side in `overview.png`: is a balcony in front of its wall, is a pane deeper, does a lamp hang free? Ask again for a map that is wrong; never paint it by code.

## 3. The level

One JSON file, paths relative to it. x runs right, y away from the camera, z up; one unit is 36 cells, so a hero of 80 rows is 2.2 units tall. The hero walks at y = 0. The camera stands level, 20 units before the street, and shows 12.5 units from top to bottom: at a wall on y = 4.3 from z = -4.4 to 10.8, and ground from y = -7.1 on. `side_view.py --help` shows a level with everything in it.

| Part | What it says |
|---|---|
| `pieces` | `{NAME: {painting, depth, light, wide}}`; `wide` = cells across (640 for a front). `names` and `rows` for a sheet of things, `box` [left, top, right, bottom] in px for a part of a painting, `deep` a factor for the depth, `colors` (120). Every lit window gets one depth and its thin bars two cells more (a painted map is rough on bars of one or two cells); `"panes": false` leaves them as painted |
| `put` | where each stands (run `cut` once with `"put": []`: `overview.png` shows every piece with its name and its size in units): `x` its left edge, `y` its wall (what stands out comes nearer), `z` its foot; `turned` mirrors it; `like` takes the light of another place of the same piece, for long strips that repeat |
| `floors` | `x` and `y` from and to, `z`, `tile`, `wet` 0 to 1. A body stands on them; below its boards a pier is a wall. A floor is as thin as paper: see "a gap in solid ground" below |
| `end` | where the hero's way ends (he stops 0.6 before it). The picture reaches 8 units farther: let floors, front strip and houses go on that far, or the last picture shows the end of the world (`cut` says so) |
| `stands` | tops of things one can stand on: `x` from and to, `z`; `through` for those one can also walk past |
| `water` | its height; who falls in comes back where the ground was safe. It is one plane under and behind the whole street, not a brook: a far row that stands nearer than y 60 gets its foot wet |
| `far`, `sky`, `hang`, `near` | rows behind with `cells` a unit, `y`, `z`, `strength`; lines by their number in the painting with `x`, `y`, `z`, `wind`, `glow`; `cells` of a line = its cells / the distance between the two things it is tied to; silhouettes with `x`, `from` above or below, `share` = how far they reach into the picture (about as much as the drawing is high, or a twig is cut off and its leaves float). Things and lines are counted from 0 |
| `figures`, `effects` | `poses.json` of `key_poses.py`; sheets of six stages with their painted `cell` in px, `twice` for coarse ones |
| `light`, `look`, `game` | section 4; what your script reads. The example reads `game.hero`: `run` (names of drawings), `steps`, `stride`, `lamp`, `glide` (how fast he sinks with the jump key held), `dust` (a colour) |

Values of the street this comes from: fronts at y 4.3, things before them at 2.4 to 3.4, crates to jump on at 0.6, floor from y -2.6 to 4.3 with a strip of posts below it at y -2.2 and z -3, water at -2.95; far rows at y 19, 38 and 128 with 21, 13.5 and 3 cells a unit; a break in the houses every 20 to 30 units, where the far town is seen. The example hero runs 7.5 units a second, jumps 3.2 units high (a short press 1.7) and 5.7 wide: gaps up to 5 and steps up to 3 are comfortable.

- **Nothing may end in nothing.** Without water and without a front strip a floor begins at y = -7.5, or the sky shows below it (`cut` says so).
- **A front strip** (posts, a quay wall) stands at y < 0 with its top just under the floor, and the floor reaches farther to the front than the strip: the top of a piece is its uppermost row of cells drawn out backwards, black and white stripes where it is seen.
- **A gap in solid ground needs banks,** or it looks like a blue stripe painted on the street. For each edge put slices of the front strip (`box`, about 40 cells wide) four or five times one behind the other, a rock or two before them. It still looks a little like a row of posts; under boards on posts a gap needs nothing.
- **Never the same front twice in one picture:** the screen shows two or three houses at once.
- **What stands in the hero's lane** gets `"deep": 0.7`, or it shows a broad dark side, and not his colours: a yellow coat is lost before straw.
- **Two walls that meet:** the painter outlines the ends of a wall, so a dark line shows at the joint. Cut the ends off with `box`, or put a post, a tree or a gap there.
- **A line that hangs needs two things it is tied to.** A rope between nothing and nothing is seen at once: look at the whole street from far away, `play --places 80 --view 60` (the bare band between water and sky is there only from so far).
- **The hero is drawn before the things on his way** (`look.front`, 1.6 units). Only what stands nearer than that hides him; put little there, and nothing where one fights.

## 4. Light

What shines in the light maps really shines: panes, lamps that stand out 14 cells or more, signs. The rest is a sky and one distant lamp, moon or sun.

| | Night, rain (the default) | Evening, dry |
|---|---|---|
| `light` | `"sky": ["#5981b5", 0.42]`, `"sun": {"colour": "#add4ff", "power": 0.62, "from": [-0.55, -0.75, 0.95], "soft": 9}` | `"sky": ["#9a8fd0", 0.55]`, `"sun": {"colour": "#ffb27a", "power": 3.4, "from": [0.95, -0.55, 0.62], "soft": 3}`; a low golden sun: power 6, from [0.95, -0.42, 0.38] |
| `look` | `"rain": 1, "wet": 1` | `"fog": [0.36, 0.20, 0.20], "thin": 0.004, "ambient": [0.10, 0.08, 0.12], "glow": 0.5, "own": 1.2, "sky": 1.5, "rim": 0.45` |
| `far` | the defaults: `"strength": 0.4, "tint": [0.7, 0.86, 1.08], "warm": 1` (what is warm in the row are lit windows) | `"strength": 0.62, "tint": [1.1, 0.94, 0.86], "warm": 0` (or autumn leaves shine like lamps) |

`from` is where the lamp stands: left or right, before (-) or behind the fronts, up. A low sun from the side makes the depth visible; light straight from the front hides it. `window` (5.2), `lamp` (15) and `sign` (0.5) say how strongly painted light shines, `flash` adds lightning (a second light for everything: twice the time to bake). `thin` is how fast the air thickens, `fog` its colour, `rim` (1.35) the bright edge of the figures. After a change of `light` bake again, after a change of `look` only pack.

## 5. The game

`build` without `--game` takes [example-walk.js](../assets/side-page/example-walk.js): run, jump, land, fall into the water, come back, with sounds and splashes. Copy it beside the level and go on from there; its head says what a game is (`begin`, `step`, `view`, `buttons`), `world.js` has the rules (`move`, `grounds`, `wall`, the camera), the head of `draw.js` everything a picture may contain: drawings, effects that are light, sparks, lamps that light the street, shadows under feet, a flash. A game steps 60 times a second and never draws in `step`: so it also runs without a picture, and a film and a test see the same game.

- **Drawings follow the way, not the clock** (`stride` = units a drawing): no sliding feet. Steps are heard when a foot comes down (`steps`).
- **A jump forgives:** 7 steps after the edge it still counts, 8 before the ground already; a held key jumps higher.
- **A blow is read before it lands:** foes 26 to 40 steps of wind-up, a boss 34 to 44, with a drawing of its own; the hit stops everything for 4 to 8 steps, and its flash fades during the stop.
- **Effects have their own dice** (not `World.rnd`), or a new spark changes the course of the fight.
- **The light of a blow stays small** on a large figure (`size`, `of`); a boss pushes the hero aside instead of standing in him.
- Test it as rules first: a small script that plays the level without a picture finds a gap that is too wide or a fight that never ends in a second.

Sounds: `hd2d_page.py sounds`, its folder as a second `--data`. The example calls `jump land splash step.1 step.2 step.3`, plays `music.title`, and `air.*` goes on all the time. What sounds made by code are taken for is in [hd2d-game.md](hd2d-game.md#5-sounds).

## 6. Look, play, film

`play` sends a runner from the left to the right, who jumps when something is in the way; pictures every second on `sheet.png`, how long a picture takes at 1920x1080, what is missing. He runs 7.5 units a second, so `--seconds` = units / 7.5 + 1, or the rest of the sheet shows him standing. It warns with the place where he gets no farther. `--keys` plays your own keys: `[[5, "right", 1], [">31.5", "jump", 1], ["+20", "jump", 0]]` (a step, a place the hero passes, so many steps after the last key); `{"start": {"x": 26}, "keys": [...]}` begins somewhere else. `--places` shows the street without playing, `--at 3.5,4` single moments. `film` records the page itself, 60 pictures a second, with its own sound (`--crf 21` for a file to send; a film longer than the runner's way needs keys with stops); it may be called so: "played by a program, filmed from the page".

| What you see | Cause and remedy |
|---|---|
| A house looks flat | the map has too few steps, or the light comes from the front: say more parts in `depth.txt`, let the sun stand at the side |
| Thin things before a lit window lie flat on it | `"panes": false` for this piece |
| A lamp throws no light | its painting has no light map, or it stands out less than 14 cells: grey 136 or lighter |
| A pink or dark seam round a thing | something in the painting is itself pink, or the ground is not pure magenta: ask again |
| A row of thin things (grass, rails) looks torn | too fine for its cells: ask for "strong, clear blades, two or three pixels wide" |
| The street looks empty from far, crowded from near | big shapes first (a gable, a gap, a mast), small things in groups of three |
| Cells of an effect are coarser than the figure's | `"twice": true`, or ask for smaller cells |
| The runner does not get past x | a gap over 5 units, a step over 3, or a `stands` that is missing |

## 7. Time, cost, and what nobody has proven

Measured on one PC (RTX 4090, Windows, Blender 5.2.5, one agent, 2026-12-23): a picture 45 to 60 s, four side by side; for a street of 39 places `cut` 17 s, `bake` 53 s with three Blenders, `pack` 9 s, `build` 1 s, `play` 6 s; 20 seconds of film at 1280x720 in 22 s; the page 8.8 MB without sounds, 1.3 ms a picture at 1920x1080. A whole small game on it (a boy with an umbrella, three kinds of foes, a boss, music) took 2 hours, 136 pictures and 19 clips; on subscriptions that is quota, with API keys tell the user the price first.

Three streets were made this way: a harbour in the rain at night, a ruined library at evening, and a mountain village in autumn by a fresh agent that had only this guide (12 pictures, 29 minutes to the finished page, 60 units; what it stumbled over is corrected above). **Not proven:** a real phone, Safari, a weak graphics card, a real pad, that the level is fun, other manners than detailed pixel paintings. Ask the user to play it with keys and with a finger.

When it is published say what is true: an image model painted fronts, maps, things and figures, a video model gave the movement, the agent built the level, the light and the game and chose the moves. It is not "drawn by hand". The page holds all drawings; put it nowhere public without the user's word.

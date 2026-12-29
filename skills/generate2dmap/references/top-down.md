# A living map seen from above

`top_down.py` makes a place out of paintings that one can walk through in a browser: ground, trees, buildings and plants on true cells; what grows bends in one wind and gives way to whoever walks through it; water runs and carries reflections; lamps light what is near them; the hero is seen through what stands before him. The camera is the straight, steep one of role-playing games: a thing shows its whole front and a little of its top, and far things are as big as near ones.

It makes the place and a walk through it. Talk, quests, fights and menus are a game and are written on top of it (section 8). For tile sets, for maps drawn in Tiled and for isometric or hexagonal maps the other ways of this skill are right.

**First the look.** Time, place, materials, light and manner are the user's: do [own-look.md](own-look.md) before anything is painted. The tool has no ready look and refuses a map whose `manner` is empty.

## 1. The order of work

| Step | Command | What is looked at |
|---|---|---|
| 1. Manner | `scene_words.py draw`, `manners`, `lay` (view `above`) | the user chooses one of three or four pictures |
| 2. Map file | write `maps/NAME.json` (section 2) | nothing yet: no painting is paid for before the plan is right |
| 3. Plan | `top_down.py plan --map maps/NAME.json --output-dir plan-1` | `plan.png`: ways and water; `places.png`: a dot for everything that stands |
| 4. Paint | generate2dmedia `route_media.py image` for every entry of `plan-1/todo.json`, four at the same time; then `plan` again for the pieces that had to wait | every painting against its plan and against the manner |
| 5. Things | `top_down.py things --map ... --output-dir things-1` | `overview.png`: every thing with its name, its size and the hero beside it |
| 6. Ground | `top_down.py ground --map ... --output-dir ground-1` | `compare.png`: the borders of the plan on the painting |
| 7. Put together | `top_down.py pack --map ... --ground ground-1 --things things-1 --output-dir pack-1` | `NAME-map.png`, `NAME-walk.png` (red: nobody can get there), the warnings |
| 8. Page | `top_down.py build --data pack-1 --title "..." --output NAME.html` | it runs from one file, also on a phone |
| 9. Walk | `top_down.py play --page NAME.html --output-dir play-1` | the pictures, one after the other; then walk there yourself |
| 10. Film | `top_down.py film --page NAME.html --output-dir film-1 --seconds 20` | only when a film is wanted |

`things`, `ground` and `pack` are quick; change the map file and run them again as often as you like. Paintings that are there are not ordered again. `things --sheet NAME` reads one sheet anew. A map of 640 x 400 has four pieces of ground, painted in three rounds, because each continues its neighbours: paint the sheets of things meanwhile.

A walkable first version needs few paintings: one or two maps' worth of ground, one building, one or two trees, a sheet of plants, a sheet of small things. Look at it, then add.

## 2. The map file

One JSON file; its paths are relative to itself, its lengths are cells (one cell = one pixel of the pixel art), x to the right, y down, z up. A thing stands with its foot at (x, y). `python top_down.py --help` shows the smallest file that has a bit of everything. The picture shows 480 x 270 cells across a wide screen (`view`), an upright phone 320 x 416; a hero is about 50 to 60 cells tall, and `body` [half wide, deep] is the place his feet need. A map has at least 480 x 270 cells; the camera stops at its border, so a hero who starts in a corner is seen in a corner; 640 x 400 is a small place, 960 x 720 a village with four houses.

| Part | What it says |
|---|---|
| `name`, `title`, `size`, `start`, `face`, `seed` | who it is, how big, where the hero begins and which way he looks |
| `manner` | `words` and `picture` from the choice of the user, `without` for what must not be seen |
| `kinds` | every kind of ground: `plan` (a flat colour for the plan, far from the others), `words` (what the painter paints there), `sways` (it bends in the wind), `walk: false`, `liquid: true`, `step` (its sound), `dust` (a colour that flies up) |
| `base`, `land` | the kind that lies everywhere, then shapes on it, later ones on top: `line` [[x, y, width], ...], `area` [[x, y], ...], or `below` with `high` (a rise: its lower side shows a face so many cells high; what lies on top is an `area` of its own); `rough` and `size` for an uneven rim, `smooth: false` for straight ones; `bank` [high, kind] for a hollow whose far side shows its face; `fall: true` where liquid falls; `name` when something refers to it |
| `sheets` | what is painted: `what` (your words), `names` in reading order ("oak crate thistle0-5", "-" = leave out), `rows`, `px` (pixels of one cell in the painting, 4 or 5; 8 for one building alone), `size` of the picture, `key` (ground colour), `colors`, `like` (a sheet it must match), `high`, `cell`, `pitch`, `painting` (section 3) |
| `things` | what a thing is and how it behaves (section 4); a name or a pattern like `thistle*` |
| `put` | what stands where by your own hand: [name, x, y] or [name, x, y, {"turned": true, "z": 30}] |
| `fields` | what grows in numbers (section 4) |
| `water`, `light`, `wind`, `air`, `lamps`, `look` | section 5 |
| `figures`, `people` | who walks and who stands (section 6) |
| `places` | names of points somebody must be able to reach; `play` walks to all of them |
| `exits` | `to` (another map), `box` [left, top, right, bottom], `at` (where one arrives there), `face` |
| `kit` | a file with what several maps share: kinds, sheets, things, figures, manner, water. All maps of a game lie in one folder |
| `game` | whatever your own script wants to know |

**Draw the land as a way, not as a pattern.** What can the hero see from the start that he wants to reach? Lead the way past it. Leave the ground free in some places and let it be close in others; give every screen one thing that is found on no other. The plan costs nothing: draw it three times.

## 3. What the painter gets

`plan` writes for every painting its words, its size and its references into `todo.json`: the technical half is the tool's, everything about this world is taken from `manner`, `kinds` and `what`.

- **Ground** is painted over the plan in pieces of 400 x 240 cells that overlap; every second piece waits until its neighbours are there and continues them. Nothing that stands belongs on it: say so in the words of a kind when the painter likes to add things ("bare", "nothing grows here").
- **Things** stand alone on one flat colour, all of a sheet at one scale. Fifteen small things, five standing people or three small houses a sheet have worked; a great building gets one of its own. Say the height of each in cells against the hero ("up to his knee"). Glass, nets, fringe and feathers let the ground colour through: order them closed and opaque.
- **Painters fill their sheet**, so things come out up to twice as big as ordered, and every sheet by another factor. Look at `overview.png`, where the hero stands beside them, and write into `high` {"NAME": cells} how high they shall be: their painting is then read coarser, never squeezed. A thing that came out too small is ordered again. `cell` is the true size of the painter's squares in px, for the sheet whose warning says that it is doubtful; `pitch` reads a sheet at so many px a cell whatever its squares are. One painting may stand in two sheets (`painting` names its file, "-" the things the other sheet takes), each at a size of its own.
- **Plants** as single small clumps, five to ten different drawings of a kind, all growing from one foot. A patch painted as a whole cannot bend.
- **What the hero walks behind or below** (a crown, an arch, a gate) is simply a thing whose foot is lower than his.

## 4. What stands there

`things` says only what a drawing cannot tell. `kind`:

| Kind | It is | It moves |
|---|---|---|
| `still` | a building, a stone, a box | not at all |
| `tree` | a trunk and a crown | the trunk bends from a still foot, the clumps of the crown nod one after the other |
| `bush` | leaves down to the ground | its clumps nod |
| `tuft` | grass, reeds, flowers, anything that grows from one foot | bends from its foot, in the wind and away from the hero |
| `cloth`, `sign` | hangs from its upper edge, on a line or on a bracket | swings from there |
| `flat` | lies on the ground: a carpet, planks, a bridge | not; nobody stands behind it |
| `float`, `boat` | on the water | rises and falls |
| `wheel` | turns round its middle | |

- What stops a foot follows from the drawing; correct it with `stops` [half as wide, deep] or `box` for walls, `stops: false` for what one walks through. What stands on two legs, an arch or a gate, gets a list: [[across, down, half as wide, deep], ...], a leg each, counted from its foot. `deep` is how far a building goes back: its shadow and its walls need it (a round tower or hut about 9 to 16 cells, a long house as far as it goes).
- `foot`: how many cells of the drawing lie in front of the point it stands on. `ax`: the column of its trunk or its middle. `file`: a drawing of your own in cells (PNG) instead of one from a sheet.
- Its shade: `shade: false` throws none; `round` (0.8) and `thick` (34 cells at most) say how thick a thing is that is no house, and so how broad its shadow. `tone` (1.1): how strongly the light shows its side. `turn: false`: fields never mirror it, for a thing with writing. `wet` [half wide, deep]: the ring round it in the water.
- `bend`, `nod`, `clump`: how far, how much, how big the clumps are. `leaves`: colours of the crown, when trunk and crown have the same.
- `glow` (colours that are light themselves) or `glowIn` (boxes in the drawing; alone it finds the bright panes and leaves the bars).
- `deck` [left, top, right, bottom] of a bridge: there one walks over the water. `front` [rows, foot]: the lower rows of the drawing that stand before the hero, a near rail.
- `glow` and `deep` of a house, `glowIn` of its windows: read the cells off `overview.png`.

**Fields** fill what is left free, one after the other: `of` (names), `on` (kinds of ground), `step` [across, down], `share`, `jitter`; `inside`, `outside` (an area or names of the land), `away` (cells from the edge), `patches` and `patch` (grouped, so big), `keeps` (cells round each that stay free). Trees along a way: `clear` (what must stay in sight) and `covers` (cells a crown may hide of it). Big ones first, grass last. A field of one drawing looks like wallpaper; with six drawings, `turn` and jitter it does not.

## 5. Water, light, wind, air

- **Light.** White sun and white sky of power 1 show exactly what was painted; that is the default and rarely what the user described. To get it from the chosen picture: take one material there in the sun and in its shade, and divide shade by sun for red, green and blue. That ratio / 0.55 is the sky, (1 - the ratio) / 0.45 the sun; the place in the sun then keeps the painted colour. `sun`: `colour`, `power`, `shadow` [right, down] in cells for each cell of height; the painter is told the same side. With a shadow that falls towards the viewer, what hangs before a wall lies in the dark: a small or negative `down` keeps the fronts bright. `sky`: colour and power of everything the sun does not reach, so of the shadows. `haze`: `air` (how much of the distance it takes), `beams`. `clouds`: how much their shadows darken, 0 to 1. A night is a weak, coloured sun and sky with `lamps`: `x`, `y`, `z` (height), `reach`, `colour`, `power`, `flicker`. Windows and lamps that glow light nothing by themselves: put a lamp beside them.
- **Look.** `corners`, `saturation`, `contrast`, `soft`: all neutral. Change the light first. `round` 0 to 1: how much the light rounds what was painted; `foot` 0 to 1: how much darker the ground is right before a thing. Both are 1; a manner of flat areas wants less.
- **Wind.** `strength`, `speed`, `to` ("left", "right"): one wind for grass, crowns, cloth, smoke, clouds and all that flies. 0 is a hall without a draught; a current under water is a wind too, a slow one.
- **Water** is any liquid. In the paintings it is found by its pure blue, so a ground close to that colour is taken for it (`compare.png` shows it): `what` (words for one repeating painting of its surface), `deep` and `thin` (2 to 6 colours from dark to light, `thin` for the edge), `foam`, `glint`, `mirror` (how clearly it shows what stands beside it), `waves` (how much those reflections tremble: 1 a stream, 0 glass), `shines` (it is light itself), `flow` ([right, down] or a line of points), `speed`, `fall` {"what", "colours"}.
  Set `"smooth": true` inside `water` for a gentler current. The two moving patterns fade into each other, the current slows near banks and rocks, and foam and glints fade in and out. This takes more texture samples per water cell. Omit it or use `false` for the original whole-cell drift. Both modes use the same painting, flow and speed. Falling water keeps its own motion. Run `pack` and `build` again after changing the setting.
- **Air.** What flies, falls, rises or hovers: `colours`, `frames` (tiny drawings, at most 24 cells, as rows of "#" and "."), then either `count` all over the picture with `fall` (cells a step, negative rises), `drift`, `swing`, `high`, `lies` (steps on the ground); or `around` places with `wide`, `high`, `speed`, `blinks`; or `smoke` from [x, y, z] with `every`, `grows`, `power`. `glow` lets it shine. Snow, petals, ash, bubbles, dust in a beam, insects: the place decides, and often it is nothing.

## 6. Who walks

`figures`: `{"hero": {"walk": {"front": FOLDER, "back": FOLDER, "side": FOLDER}, "stand": {...}, "speed": 90, "feet": {"side": [1, 5]}, "sideLooks": "right"}}`. A folder is what `pixel_motion.py` of video2dsprite wrote (`walk4`, `finish`, `breath`), or a list of pictures. `feet` are the drawings in which a foot comes down: then a step sounds and dust flies. `speed` in cells a second: too fast and the feet slide.

A hero of 50 to 60 cells in the chosen manner: cut him out of the chosen picture or design him anew (generate2dsprite), then `pixel_look.py ask-redraw --design cut.png --height 56` (with `--outline drawn` when the manner has no outline of its own) has him painted once more in his own cells; front, back and side with `ask-view`. The walk to the front and back with `pixel_motion.py walk4`, from one picture of a step. The walk to the side from a clip (`prepare`, `frames`, `measure`, `finish`), or as four drawings in a list: standing, a stride, standing, the other stride, both strides from `ask-pose`, the legs as thick as they are when he stands. A figure that also has drawings for the slanting ways uses them: `front_side` and `back_side` beside `front`, `back` and `side`, looking the way `sideLooks` says and mirrored for the other one; one that lacks them shows its side there. With eight directions the whole figure is one line: `{"hero": {"set": FOLDER}}`, the folder that `eight_ways.py join` of generate2dsprite wrote ([eight-directions.md](../../generate2dsprite/references/eight-directions.md)). It brings its own speed and footsteps; a `speed` beside it lets the drawings follow faster or slower, so that the feet still fit the ground. Without a figure called `hero` a plain bar walks, so the map can be judged before he is there. He has to stand out: compare his tones with those of the ground he walks on most.

`people`: [figure, x, y, "front"]: they stand and breathe; one that never walks needs only `stand` (`pixel_motion.py breath` makes its two drawings of one). They stop the hero where they stand (`p.open = true` lets everybody through). Whoever walks by himself is moved by your script: `World.path(x, y, to x, to y)` finds the way, `World.toward(p, way)` says in every step which direction, `World.go(p, dx, dy)` moves him; `World.body(figure, x, y)` makes one who is not in `people`; `World.look(p, face)` turns him, slanting ways included (`front_left`, `back_right`). What flies or hovers is added to `World.view().things` as `{s: "NAME", x, y, up: cells above the ground}`, with `noshade: true` when it shall throw no shadow.

## 7. Checks

`pack` names every place nobody can reach, ground that is cut off, drawings that are missing and fields that found no room. `play` walks to every place and reports missing pictures and words, places not reached, notes and the time a picture takes; for a page these two stand in place of `map_bundle.py validate` and `map_nav.py check`, which belong to maps made as data (also to what `bundle` writes). Neither says that it is nice to walk there.

| Seen | Why | Remedy |
|---|---|---|
| Things have torn edges or striped cells | the painter's squares were read at a wrong size | `overview.png`; give the sheet `cell` (the true size in px, measured on the painting) |
| A house is as big as three, a jar as big as the hero | the painter filled the sheet | `high` with the cells it should have |
| Two things became one, or one became two | they touch, or have a gap | more room in the words; `rows`; paint again |
| A pink, green or blue rim | the ground colour is in the painting | another `key`, paint again |
| Ground pieces differ | a kind was read differently in one piece | paint the later piece again with the good one in `like`; short words for a kind help more than long ones |
| The painter put things on the ground | the words named something that stands | name only what lies: "trodden, dry, single flat stones" |
| A tree sways like cloth | trunk and crown share colours | `leaves` |
| The hero disappears in a wood | crowns over the way | fields with `clear` and `covers`; he shines through a crown, but one does not want to walk like that for long |
| He is stopped by nothing one can see | `stops` wider than the foot of the drawing, or one block under an arch | `NAME-walk.png`, then `stops`, for an arch a list |
| He stops before the upper edge of the map | his head would leave the picture there; only at an `exit` he goes on | let the ways end 40 cells below the edge, or put an exit there |
| Everything moves at once | bend and nod too large, or all of one kind | halve them; something in every picture stands still |
| The water shows its joint | the painted pattern does not repeat | the warning says how badly; paint it again |
| It looks flat | white light at noon | a side for the sun, a colour for the shadow; then look again at what the user chose |
| It looks softer and rounder than the chosen picture | the light models what was meant flat | `look.round` and `look.foot` down |
| A whole material stands still that should move | what was painted into the ground cannot bend | `sways` for the kind, and single plants of it in a field |

Look at every map at game size, walking, and once at half that size: what is the first thing one sees, and is it the right one?

## 8. A game on top

`build --game walk.js` takes your own script. [example-walk.js](../assets/top-page/example-walk.js) is the whole of a walk in thirty lines and says at its head what a script has to have; `World` finds ways, moves people and makes dust, `Draw` puts anything on the picture. Signs, speech, inventories and stories are yours. Sounds: `hd2d_page.py sounds` packs a folder into one more `--data`; `step.NAME` is the step on ground called NAME, `step` the one for all others. The browser plays nothing before the first key or touch.

For an engine: `top_down.py bundle` writes the same map as data (`map_bundle.v2`: the ground as one picture, every thing with its foot, what blocks, places, exits), and `map_bundle.py` turns that into Tiled, Godot 4 or LDtk. The wind, the water and the light are in the page only.

## 9. Time, cost, limits

Measured in December 2026: a map of 960 x 720 cells had 12 pieces of ground and 20 sheets, one of 700 x 480 six and what it borrowed from the others. A painting took 40 to 65 seconds on a Codex subscription (no price for each picture there), four side by side. `things` took half a minute for two hundred drawings, `ground` and `pack` under twenty seconds each, a page 3.5 MB for one map. 60 pictures a second at 1920 x 1080 on a desktop graphics card; a slower one gets a smaller picture by itself.

Not proven: Safari itself (its engine, WebKit, drew the page on Windows), a gamepad, old phones; maps beyond about 1300 x 900 cells; the wind on drawings that were not painted as single clumps. The movement of plants and water is the same code in every project: two games made with it will move alike, so let what grows, how much and how hard the wind blows be different.

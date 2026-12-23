# HD-2D stages: painted pixels on a real 3D stage

`hd2d_pictures.py` turns paintings into textures of true cells, `hd2d_kit.py` builds a stage from them inside Blender, `hd2d_stage.py` renders pictures and films of it. The stage script is yours: plain Python that places what this one scene needs. Nothing here is a template to fill in; the example in section 4 only shows how the parts meet. The whole way to a battle, with the stops for the user, is in [hd2d-battle.md](hd2d-battle.md); the figures are in generate2dsprite's `battle-figures.md`. From the same stage script a page can be made on which the user plays the fight: [hd2d-game.md](hd2d-game.md). A long street to walk along instead of one place to fight in: [side-view.md](side-view.md). A scene without Blender is a flat painted plate: [hd2d-plates.md](hd2d-plates.md).

Compared on one scene (2026-12-23, one user's eye): a stage under real light beat the same scene as one flat painting clearly, and a stage whose back wall is one painting with real depth beat a wall put together from tiles.

## 1. Four rules

1. **One cell size on the screen.** The stage has 32 cells to a unit; near figures stand at 50 to 52 (a figure of 105 rows is 2 units tall). What stands farther back gets fewer cells to a unit, so that its pixels look as big: `stage.cells_at(y, 50)` (a wall 6.9 behind the figures: 36.5).
2. **Paint colour, not light.** Every painting except the far view is lit evenly, as on a grey day. Sun, shadow and glow come from lamps. A painted shadow fights them, and nothing removes it later.
3. **Figures are flat pictures on their feet.** Their light maps let a lamp shape the front, and light from behind reaches only their rim. Never make a 3D model of a character and turn it into pixels.
4. **Depth is air.** A dark foreground at the lower corners, a lit middle, a pale distance; a little haze and a slightly shallow focus. Too much haze or blur hides the far view that was painted with care.

## 2. The paintings

Ask through generate2dmedia `route_media.py image`, one picture a call, and look at each before the next step. Ask for the size the painting should have in cells ("square pixels on one regular grid, about 384 by 256 pixels for the whole picture"); the tool reads it at that size. What every prompt below ends with: "clear clusters of colour, a light edge, a middle tone and a dark edge on every form, no blur, no grain, no dithering", then the light sentence, then what must not be in the picture.

| Painting | Words that worked | Cells |
|---|---|---|
| Ground, plain masonry, wood | "One seamless ground texture for a game, seen straight from above without perspective: ... About seven slabs side by side and five rows ... The light is completely even over the whole picture: no cast shadows, no glow, no bright or dark zones, no vignette. The texture runs off all four edges and repeats without a visible seam. Nothing else in the picture." Small, regular stones: one large or odd stone is seen again every tile width | 256 to 384 wide |
| The back wall | "Paint ONLY its back wall, as a flat elevation for a stage set: seen exactly from the front, without any perspective, every upright line upright, every level line level. The wall runs off the left, right and lower edge ... Three tall pointed arches stand open in it, down to the lower edge ... The upper edge is broken ... The openings and everything above the broken edge are one flat colour, pure magenta (255, 0, 255). Nothing stands in front of the wall." Attach a picture of the stage so far for its manner | 860 to 900 wide, about 290 high |
| Things that stand about | "A sheet of fifteen objects, three rows of five. Every object stands alone in the middle of its own place with wide empty space round it. Square pixels of 8 by 8 image pixels ... dark coloured edges instead of black lines ... Even, neutral light, no cast shadows on the ground, no glow. The background is one flat colour, pure magenta." Large furniture: two on a sheet, cells of 5 px | 8 px a cell, or 5 |
| Far view | "A very wide panorama, three times as wide as it is high. The horizon runs exactly through the middle of the picture ... many layers, one behind the other, each layer paler ... no part of the horizon is empty. No figures, no near objects." This one carries its own light | 720 by 240 |
| Effects | generate2dsprite `battle-figures.md`: six stages of one effect in two rows of three | 4 px a cell |

Never name a game or a studio in a prompt. No pink, purple or magenta in anything that stands on magenta.

## 3. The pictures

    python "<skill-dir>/scripts/hd2d_pictures.py" --plan stage/plan.json --output-dir stage/pictures

The plan names every picture; the tool's `--help` lists the kinds and their options (tiles, walls, sheets, figures, sets, effects, far). Look at `overview.png`: is every tile even, is the right thing open, did a figure keep its small cells. Read the warnings. A seam that shows: ask for the painting again or turn the tile out of sight.

**A painted wall** gets its depth from a second picture by the same painter: its depth map, the same painting in flat greys. `side_view.py ask --painting gen/wall.png --output-dir gen/wall-ask` writes the words; change their middle part to what THIS painting shows, say its grey for each part (wall 60, deeper 25, then 97, 136, 182, 225 for what stands out farthest), and send it with the painting as the only reference. Ask for a light map the same way when lamps or lit windows are painted in it.

```json
{"walls": {"hall": {"input": "gen/wall.png", "wide": 896, "colors": 44, "depth": "gen/wall_depth.png", "light": "gen/wall_light.png", "deep": 0.8}}}
```

> ... the plain stone wall is dark grey (60, 60, 60); the carved band under the top and the two lower bands: (97, 97, 97); the pointed arches over the three openings and the capitals: (136, 136, 136); the round columns that carry the arches: (182, 182, 182) in the middle, (136, 136, 136) at their two edges; the red banners: (136, 136, 136) with folds one step nearer (182, 182, 182); the brass rods and their knobs: (225, 225, 225). No joints of the stones, no cracks, no ornaments.

The greys become 5, 0, 9, 14, 23 and 34 cells, `deep` multiplies them. Rendered beside the same wall with measured parts it looked the same (2026-12-23), after one picture instead of half an hour with a ruler. What the light map shows shines with `material("hall", glow_power=2)`.

**Measured parts** are the other way, for a wall whose map comes back wrong twice, or for one ledge that must be exact: each part in px of the painting with how far it stands out ("out", px). Enlarge the regions and read the edges. A wall takes a map or parts, not both.

```json
{"walls": {"hall": {"input": "gen/wall.png", "wide": 896, "colors": 44, "parts": [
  {"round": [[218, 486, 272, 724], [815, 477, 879, 724]], "out": 30},
  {"round": [[215, 408, 275, 486], [812, 399, 882, 477]], "out": 40, "flare": 16},
  {"block": [[200, 388, 290, 408], [797, 379, 897, 399], [516, 48, 1692, 82]], "out": 42},
  {"frame": 68, "from": 24, "out": 20, "above": 384}, {"frame": 24, "out": 11, "above": 384},
  {"colours": ["#a5313f", "#87273a", "#e9913c"], "in": [622, 204, 766, 615], "out": 11, "reach": 0.055}]}}}
```

Half columns stand out half their width, a capital a little more, a ledge most, a frame a third of its width, cloth a few px. `NAME_d.png` shows the result as grey: black is the plain wall. `reach` is how near a colour must be; measure the cloth's colours and the stone's beside it and stay below half their distance.

**Light maps of figures.** `round` is the depth of the cushion in cells (6 for a person of 105 rows, 14 for a colossus). `glow` names the exact colours that are light themselves (eyes, a lamp, a window) with a small `reach` (0.03 to 0.05): a wide one makes skin and gold glow too. The stage script lights them with `glow_power`.

## 4. The stage script

x runs right, y away from the camera, z up, and the figures stand near y = 0. With the default camera (pitch 11, view 28, eye (0, -19.6, 5.9)) the picture shows at y = 0 x -8.9 to 8.9 and z -3.2 to 6.9; its half width is .443 of the distance from the camera, the ground begins at y = -7 at the lower edge, and the upper edge at a wall on y = 6.9 is z = 7.2. At 1920x1080 a cell of the stage is 3.4 px at y = 0, a cell of a figure at 50 is 2.2.

```python
"""A courtyard at dusk: a blow, a flash, four seconds."""
import math

from hd2d_kit import along, between, linear, loop, shaken, step

CAMERA = {"pitch": 11, "view": 28, "eye": (0, -19.6, 5.9)}
VIEWS = {"main": {"blur": .45}, "close": {"move": (-.8, 3.6, -.4), "blur": .45}}
MOVES = ((-1.6, 0, -.4), (1.6, 4.0, .4))          # how far the camera will travel: check looks for holes from there
FILM = {"seconds": 4.0, "fps": 60}
LOOK = {"keep_hue": .5, "shadows": [.004, -.002, .016], "lights": [.024, .008, -.02]}
WALL, BOSS, HERO = 6.9, (-4.3, .7, 0), (4.3, -.7, 0)
HIT, STAND = 2.0, .12                             # the blow lands, and for a moment nothing moves


def build(stage):
    stone = dict(rough=.86, shine=.15, bump=.85)
    stage.floor("ground", (-16, 16), (-10, WALL + 1.2), "slabs", stage.material("slabs", rough=.7, shine=.25, bump=.7))
    half = stage.records["hall"]["size"][0] / stage.cells_at(WALL, 50) / 2      # its pixels look as big as the figures'
    stage.painted_wall("wall", (-half, WALL), (half, WALL), -.06, "hall", stage.material("hall", **stone))
    plain = stage.material("masonry", **stone)                                  # beside it the walls come towards us
    stage.wall("left", (-half - 3.4, 1.5), (-half + .1, WALL + .1), (-.4, 8), "masonry", plain, relief=.1)
    stage.wall("right", (half - .1, WALL + .1), (half + 3.4, 1.5), (-.4, 8), "masonry", plain, relief=.1)
    stage.floor("land", (-30, 30), (WALL + 1.0, 30), "slabs", stage.material("slabs"), height=lambda x, y: -.1 - .16 * (y - WALL))

    lit = dict(own_light=.07, sides=(.35, .9, .9), back=.9, rim=linear("ffc890"))
    for number, x, y in ((0, -7.6, 5.6), (1, 3.4, 5.8), (0, 7.8, 5.2)):
        stage.stand(f"thing {x}", f"props_{number}", (x, y, -.04), stage.figure_material(f"thing {x}", f"props_{number}", **lit))
    dark = stage.figure_material("near", "props_1", own_light=.015, tint=(.30, .20, .40), back=.12)
    stage.stand("near", "props_1", (5.2, -9.2, .5), dark, scale=1.6)

    stage.boss = stage.figure("boss", "boss", BOSS, cells=50, own_light=.12, sides=(.1, 1, 1), back=1.0, rim=linear("ffd09a"),
                              glow_power=3.2, glow_tint=(1, .72, .6))
    stage.hero = stage.figure("hero", "hero", HERO, cells=52, own_light=.17, sides=(.15, 1, 1), back=.8, rim=linear("ffd8b0"))
    stage.burst = stage.effect("burst", "burst", (0, -.2, 2), 3.2, cells=36)

    stage.distance("far", power=1.0, covered=.12, horizon=.5, below=5)
    stage.sun("sun", (9.5, 30, 10.5), (0, 0, 0), 7.0, "ffb27c", width=1.2, air=.32)                 # low, from behind
    stage.panel("sky", (0, -9, 15), (0, 3, 1), 1500, "7f8aff", 16, 10)                              # the cool side of dusk
    stage.panel("fill", (7.5, -8, 5), (2, 1, 1.5), 70, "ffc8a8", 5)
    stage.surroundings("4a46a0", .30)
    stage.air("dust", (-20, -8, -.5), (20, 34, 14), .0020, "f0d8d8", .5)
    stage.point("hit light", BOSS, 0, "ffb84a", size=.6)


def film(stage, second):
    held = HIT if HIT <= second < HIT + STAND else second                       # nothing moves while a hit stands
    since = second - HIT
    back = -.35 * (between(second, HIT + STAND, HIT + .5) - between(second, HIT + .8, HIT + 1.6))
    pose = loop("stand", 2, second, 4) if second < HIT else step([(HIT, "struck"), (HIT + .9, "stand_0")], held)
    stage.boss.show(pose, (BOSS[0] + back, *BOSS[1:]), flash=.5 * (0 <= since < .05))
    pose = step([(0, "wait"), (HIT - .30, "draw"), (HIT - .05, "cut"), (HIT + 1.0, "wait")], held)
    stage.hero.show(pose, (HERO[0] - 5.4 * between(held, HIT - .30, HIT) + 5.4 * between(held, HIT + 1.1, HIT + 1.7), *HERO[1:]))
    stage.burst.play(-1 if since < 0 else 0 if since < STAND else since - STAND + .08, 12, at=(BOSS[0] + 1.6, -.2, 1.9))
    stage.light("hit light", 900 * between(since, 0, .03) * (1 - between(since, STAND, .8)), (BOSS[0] + 1.6, -1.2, 2.2))
    eye = along([(0, (.6, 1.5, 0)), (HIT - .4, (.2, .6, 0)), (HIT, (-.8, 3.4, -.5)), (HIT + 1.4, (0, .8, 0)), (4, (.2, .4, 0))], second)
    eye = eye + shaken([(HIT, .14, .4)], second)
    return {"move": tuple(map(float, eye)), "focus": 20 - float(eye[1]), "blur": .45}
```

`render` makes the VIEWS, `film` calls `film(stage, second)` for every frame. Everything a film moves is a `figure()` or an `effect()`; `stage.show("name", False)` is for single views, because in a film it makes every frame a second and a half slower.

| Helper | For |
|---|---|
| `material(name, picture, rough, shine, bump, tint, saturation, value, deep, wet, glow_power, glow_tint)`; `glow(name, colour, power)` | a painted surface (`glow_power`: what its light map shows shines); a surface that is light |
| `floor`, `wall(..., opening=f(along, up))`, `lining`, `tube`, `box`, `surface`, `mesh` | ground (height may be a function), walls, the inside of an opening, posts and columns, blocks, any grid of points |
| `painted_wall(name, start, end, foot, picture, material, thick=.9, inside=None)` | the wall of one painting: parts stand out, openings are deep |
| `with stage.placed(at, turn=, lean=, tip=, scale=):` | builds everything inside it there |
| `stand(name, picture, at, material, cells=, scale=, flip=)` | one drawing on its feet |
| `figure(name, set, at, cells=, **light)`, `effect(name, set, at, power, cells=)` | all drawings of a set: `.show(pose, at, tint=, flash=, turn=)`, `.play(second, rate)`, `.hide()` |
| `distance(picture, horizon=, below=, power=, covered=)` | the far view finds its own place; `below` = degrees under eye level at which its horizon is seen |
| `sun`, `spot`, `point`, `panel`, `surroundings`, `air`, `light_cutter`, `light(name, power, at)` | lamps, haze, unseen leaves that cut light into shafts, and a lamp's change in a film |
| `step`, `loop`, `between`, `along`, `shaken`, `noise`, `smooth`, `linear` | which drawing, how far, the camera's way, a blow's shake, uneven ground, #rrggbb as light |

## 5. Light

| Scene | What it was |
|---|---|
| Dusk through arches | the example above; candles 42 "ffa040" and a lantern 60, both warm; look for one long strip of sun on the ground between the fighters |
| Night, wet stone | moon: `spot` (-7.5, 17, 17) to (1.2, -.6, 0), 26000 "9fd0ff", cone 46, soft .6, size .35; behind: `panel` (2.2, 27, 6.5) 2600 "7fd0e6" 6x7 air .8; sky `panel` (0, -9, 15) 420 "6f9fd6"; `air` .010 "cfe8f2" and a low mist .030; `surroundings` .10; far view power .55; slabs with `wet=.3` |

- The main light stands behind the fighters and to one side: long shadows towards us, a bright rim on every figure, rays through the openings. A cool, wide panel from the front keeps the shadow side readable.
- A figure's `own_light` (.07 to .17) is what it shows without any lamp. Below .05 a face is lost, above .2 it looks pasted on.
- A coloured lamp nearer than about 1.6 units washes a figure out. Put the light of a blow a unit in front of the figure, not inside it, and never on the water or the ground.
- Bright orange and yellow burn out to flat yellow: `LOOK["keep_hue"]` .5 keeps their colour, `glow_tint` reddens a glow.
- Repeat a surface's colour with `tint`, `saturation` and `value` of its material, not by painting it again.

## 6. Pictures, film, check

    python "<skill-dir>/scripts/hd2d_stage.py" blender
    python "<skill-dir>/scripts/hd2d_stage.py" render --script stage/yard.py --pictures stage/pictures --output-dir stage/look-1 --size 1280x720 --samples 24
    python "<skill-dir>/scripts/hd2d_stage.py" check --script stage/yard.py --pictures stage/pictures --output-dir stage/holes-1
    python "<skill-dir>/scripts/hd2d_stage.py" film --script stage/yard.py --pictures stage/pictures --output-dir stage/hits --moments 1.97,2.02,2.2,2.9
    python "<skill-dir>/scripts/hd2d_stage.py" film --script stage/yard.py --pictures stage/pictures --output-dir stage/draft --size 640x360 --samples 8 --every 4
    python "<skill-dir>/scripts/hd2d_stage.py" film --script stage/yard.py --pictures stage/pictures --output-dir stage/film --sound stage/sound.wav

1. `render` one view small until the light is right. Show it to the user before anything moves.
2. `check` looks from every end of MOVES for places where a camera would see nothing or the lower edge of the far view.
3. `--moments`: single pictures of every hit, landing and turn. Look at each one before a film: a wrong drawing, a foot that slides, a blade that does not reach show here in half a minute.
4. A draft for the timing, then the film. The sheet beside it shows the whole film at once; `film.json` names pictures that differ from both neighbours: a white flash you wanted, or a fault. A black picture is rendered again by itself.

Measured on one PC (RTX 4090, Blender 5.2): one 1920x1080 picture of 32 samples about 4 s after 15 s of building; 189 frames at 640x360 a minute; 756 frames at 1920x1080 half an hour with three Blenders side by side, which filled 24 GB of graphics memory; four were slower than three. Do not change the script, the kit or the pictures while a film renders.

## 7. Faults and what they were

| What you see | Cause and remedy |
|---|---|
| The far view is a pale nothing | haze or blur too strong: `air` .002, blur .45, far view power 1.0 |
| Ruins float above the ground, or only sky shows | the ground behind the wall is too high or too low: let it fall away slowly behind the wall, set `below` to 4 to 6 |
| A wall looks like wallpaper | one tile with a striking stone, or no depth: one painted wall instead, or smaller stones |
| A wall's pixels are coarser or finer than the figures' | use `cells_at` for the wall's width |
| A figure looks pasted on | rim and `own_light`: less own light, a `rim` in the colour of the main light, a real shadow on the ground |
| Dust looks like cut paper | it is light itself: `"lit": true` and power 0 |
| A burst has coarser pixels than the figures | effects at 33 to 37 cells a unit beside figures at 50, not less; ask for a larger drawing instead of scaling one up |
| Loose sheets or books stand upright on the ground | they need a lying drawing for the moment they land |
| A dark edge or a hole at the picture's border | widen floor and side walls beyond half the width at the farthest camera move; `check` |
| A foreground branch hides the hit | let it fade or stand lower while the action is there |
| The film stutters at a hit | that is the hold: 0.10 to 0.13 s, everything stands still but the light |

What these tools do not prove: that the light flatters a figure, that a fight reads, that a viewer likes it. Look at the pictures, then show them.

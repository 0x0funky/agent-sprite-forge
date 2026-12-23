# An HD-2D battle: painted pixel figures on a lit 3D stage

For "make me a battle like in an HD-2D role-playing game": a side view, somebody small against somebody large whose parts break off (or two of a size, or a group), real light, real depth, everything drawn in pixels. This page is the way through; the details are in [hd2d-stage.md](hd2d-stage.md) (paintings, stage script, light, film), in [hd2d-game.md](hd2d-game.md) (the page that is played) and in generate2dsprite's `battle-figures.md` (design, broken parts, moves, effects). A level to run through, with foes on the way, is [side-view.md](side-view.md).

**What comes out:** single pictures; a film of a fight, with sound; or a page on which the user plays the fight, one HTML file for a browser, and a film recorded from it. Stage and figures are the same for all three, so begin alike and ask which one is wanted at the latest at stop 4. When the words were "make me a game", say before you begin that this is one battle with timing: no map, no menus, no engine project.

**What it needs**

| Need | Without it |
|---|---|
| An image route of generate2dmedia (`route_media.py resolve --kind image`): about 8 paintings for the stage, 1 for each figure, 1 for each part that breaks, 1 for each pose, 1 for each effect; 40 to 60 for a whole fight | stop and say so: nothing here is drawn by code |
| A video route (`resolve --kind video`), 2 to 4 clips | poses asked for in words alone: stiffer; tell the user |
| Blender 4.2 or newer, free: `hd2d_stage.py blender` says which one is there and on what it renders | exit 3: ask the user to install it, never install it yourself. A flat scene without it: [hd2d-plates.md](hd2d-plates.md) |
| ffmpeg; a graphics card with 8 GB or more for one Blender | a film on the processor takes hours: make pictures and a small draft only |
| For a page: Chrome, Edge or Chromium, to try and to film it | it can be built, but nobody has seen it play: say so |

Tell the user before Blender starts that it runs without a window, what for and for how long, and that nothing stays open afterwards.

## 1. The way, and where the user looks

Every stop is one picture or one short film and one question. Do not go on past a stop that the user did not like: everything later repeats it.

1. **Say it back.** Place, time of day, who fights whom, what can break, how it ends; one paragraph. Own characters, own place: no names or designs of existing games.
2. **The look.** [own-look.md](own-look.md): three or four manners of this one scene, side by side, no two alike. → *Stop 1: which one, and is this the world?*
3. **Figures.** Designs at their size, both on one ground line. → *Stop 2: these two?*
4. **The stage, empty.** Paintings, `hd2d_pictures.py`, the stage script, light; the figures standing in it. → *Stop 3: one picture of the real stage.* A user judges the look here, and better on two versions of one picture, at the same size, than on words.
5. **Moves, broken parts, effects.** All poses side by side at game size. For a page also the colours of its letters, bars and lights (`ink` in words.json, `light` in the fight): they are plain until you choose them. → *Stop 4.*
6. **The fight.** Timing as a list (section 2), then the single moments, then a small draft with sound. → *Stop 5: the draft.*
7. **The film.** Looked through frame sheet by frame sheet, sound measured, then handed over with what is not proven.

For a page, 6 and 7 are the ones of [hd2d-game.md](hd2d-game.md): the fight as a script, played by three players without a window, a draft for the user's own hands, then sounds and the film from the page. A list as in section 2 below is worth writing first here too: for each move what is seen, how long, and what the player does.

## 2. A fight that reads

- **One idea a blow.** Wind-up (.3 to .6 s; a colossus .8 to 1.2), blow (1 or 2 drawings, .06 to .10 s), stand still (.10 to .13 s), follow-through, recovery. The pose before the blow is held longest.
- **The hit needs four things in the same frame:** weapon and target meet, the light of the hit, the target's struck drawing (never the attacker's flash), the camera's shake (.10 to .20 units, gone in half a second). Then the stop, then the target moves away from the blow.
- **Weight.** A colossus gathers itself, takes a step before it strikes, sinks after it; what was thrown up falls later than the body. A light figure leaves the ground and lands with bent knees.
- **A part that breaks changes the fight.** The piece flies in an arc of its own, lands and stays. The next attack is another one, because the old one is gone.
- **The camera follows the one who acts,** a little ahead of them, comes nearer for the blow and goes back afterwards; one slow way of `along()`, no cuts in a short fight. Nothing in the foreground covers a hit.
- **Quiet.** A second of standing and wind at the beginning, one or two at the end. The world goes on: whatever hangs, burns, drifts or grows there.
- **Sound.** A hit is three sounds: the edge, the body, the low thud, on the very frame of the blow. Peaks below -1 dB, about -16 LUFS. No sound that the picture does not explain.

A list like this one is enough to build `film()` from, and to talk about with the user:

```text
0.0   both stand; the place moves; the camera comes in from the side
2.4   B shows what is coming: gathers its weight, takes a step
3.6   the wind-up at its highest, held to 4.4
4.55  it lands: dust, and what runs on along the ground
5.0   A gets out of the way, and what is left behind A shows how close it was
5.8   BLOW 1 breaks a part; stop .13; the piece turns through the air
6.9   BLOW 2 opens what the first one bared; stop .11
7.9   B falls; 8.8 the piece comes down, and stays
9.6   A stands; everything settles; 12.6 end
```

Write yours from what THIS opponent is: what it fights with, what it loses, what it does then. An opponent that gathers, slams and falls like this one is the list's, not yours.

## 3. What made the difference

From two scenes and four rounds with one user (2026-12-22 and 23). They are findings, not laws.

- Real light on painted pixels is what makes the picture. The same paintings without it lost clearly.
- A back wall painted as one picture, whose parts have depth, beat a wall of repeated tiles. The painter also paints its depth map, so nothing has to be measured. The far view must stay visible: little haze, little blur.
- The body must really move. Poses taken from a clip and painted again beat every pose made by moving parts. The user saw it at once: "the movement of the limbs is odd" meant the poses, not the style.
- One manner for everything. A hero in another manner than the opponent was sent back.
- The hands: two hands that seem to grow out of one sleeve, and a blade that starts nowhere, were found by the user before anything else. Look there first.
- Pictures before plans. A single picture does not show how it feels: show the draft in motion too.
- Asked for a film, the user soon wanted to know whether it was "really made as a game". The page answers that, and its film is a recording of it.

## 4. Time, cost, and what to say about it

Measured on one PC with an RTX 4090, one agent: the first picture of a second scene after 12 minutes, the picture of the blow after 24, a film of 12.6 s with 17 new monster poses in under 3 hours, half an hour of them for the final film. The very first scene, with every step still to be found out, took 3 h 40 min to its first film, and 2 h 30 more to become a page that is played (its renderer and rules are in the kit now). No API cost: image and video calls ran on subscriptions; with API keys count 40 to 60 images and 2 to 4 clips and tell the user the price first (`route_media.py ... --dry-run`).

When the user wants to publish it, say what is true: an image model painted the figures, materials and effects; a video model gave the movement; the agent built the stage and the light, chose the poses, repaired cells and directed the fight. It is not "drawn by hand". "HD-2D" names the look of commercial games: use it to describe, not as a title.

# An HD-2D battle the user can play

The stage of [hd2d-stage.md](hd2d-stage.md) and the figures of generate2dsprite's `battle-figures.md`, put together anew in every frame by a page: one HTML file that opens with a double click, with keys, mouse, finger or pad, in one or more languages, with sound. No engine and no library: plain WebGL 2. Blender works only once, to measure the light; the page then moves the camera, lets lamps flicker and lets new light fall on stage and figures.

**What it is:** one fight in turns with timing. The player chooses a part of the opponent and a move, presses when two rings meet, then dodges, jumps, blocks or cuts when it strikes back. Parts break off and change what it can do; when all are gone, a last blow ends it. What happens in *your* fight is one script, `fight.js`.

**What it is not:** a map to walk on, a menu, a save file, an engine project. Say so when the user asks for a whole game: this is its battle.

## 1. The way

Do the picture first. A page made from a stage the user has not approved is made twice.

1. Stage and figures as in [hd2d-battle.md](hd2d-battle.md), up to stop 4 (all poses, parts, effects side by side). A film is not needed first; one picture of the hit is.
2. `GAME` in the stage script (section 2), then a **draft of the layers** and the sheets of the figures.
3. `fight.js` from the example (section 3), `words.json` (section 4), without sounds.
4. `build`, `play`, look at the sheets; again and again, 15 seconds a round. → *Stop: let the user play the draft.*
5. Sounds and music (section 5), painted boards, full layers.
6. `film`, and the page itself, with what is not proven (section 7).

    python "<skill-dir>/scripts/hd2d_page.py" layers --script stage/stage.py --pictures stage/pictures --output-dir page/layers-draft --size 1280x720 --samples 32
    python "<skill-dir>/scripts/hd2d_page.py" figures --script stage/stage.py --pictures stage/pictures --output-dir page/figures
    python "<skill-dir>/scripts/hd2d_boards.py" words --words game/words.json --output-dir page/words
    python "<skill-dir>/scripts/hd2d_page.py" sounds --sounds game/sounds --output-dir page/sounds
    python "<skill-dir>/scripts/hd2d_page.py" build --data page/layers-draft --data page/figures --data page/words --data page/sounds --fight game/fight.js --title "..." --output page/game.html
    python "<skill-dir>/scripts/hd2d_page.py" play --page page/game.html --output-dir page/play-1
    python "<skill-dir>/scripts/hd2d_page.py" film --page page/game.html --output-dir page/film-1

`--sounds` may wait: a page without them is silent and otherwise whole. After a change of the fight only `build` and `play` run again (a second and 15 seconds), after a new pose `figures`, after a change of the stage or of a lamp `layers`.

Needs beside those of a film: a Chrome, Edge or Chromium for `play` and `film` (found by itself, or `--browser`, or FORGE_BROWSER; none: exit 3). It runs without a window and is closed again.

## 2. The stage, for a page

The baker opens the same stage script, calls `build(stage)` and, when there is one, `moment(stage, "page")`: put away there what only the film shows. What it should know beyond that stands in `GAME`; all of it is optional.

```python
GAME = {
    "key": "sun",                                       # the lamp that throws the figures' shadows
    "lamps": {"candles": ["candle*", "flame*"]},        # up to four groups that flicker, dim or go out by themselves
    "hide": ["film*"],                                  # belongs to the film only: its flashes, its drifting dust
    "ground": ["steps*"],                               # stays part of the ground instead of being a layer of its own
    "sway": {"cloth*": "hang", "grass*": "root"},       # bends in the wind, from the top or from the root
    "wider": 1.25,                                      # so much more than the view is rendered: room for the camera
    "cast": {"spark": {"cells": 32, "power": 3},        # drawings only the page uses
             "ghost": {"cells": 52, "light": {"own_light": .16}}},
}
```

- **Everything that stands becomes a layer** with its own light and a place in depth, so that it moves against the others when the camera does. A thing deeper than 1.7 units belongs to the ground.
- **Lamps of the fight** (the light of a blow, a burning heart, a fire that flies) are not lamps of the stage: hide the film's ones and let `fight.js` make them.
- **`wider`** costs sharpness: the plates stay the same size. 1.10 is enough for a camera that goes nearer; 1.25 let an opponent of 235 rows rear up.
- Layers are rendered from the camera at rest. The nearer a camera of the fight goes, the softer the picture; in one fight the nearest ones stood a quarter nearer (y -15 instead of -19.6).

Drafts cost a minute and a half, the full layers (2560x1440, 256 samples, three Blenders side by side) about three on an RTX 4090. Then compare: a picture of the page at rest beside the same view from `hd2d_stage.py render`. It must be the same scene in the same light; a lamp or a thing that is missing was hidden, or belongs to the film.

## 3. The fight

Copy [example-fight.js](../assets/hd2d-page/example-fight.js) beside the stage script: a small whole fight with one arm that breaks, two moves on each side, an entrance and an end. It has no theme: its names are placeholders, its lights are white. Its drawings and words are listed at its head and in [example-words.json](../assets/hd2d-page/example-words.json). Change it piece by piece and let it play after each. Your fight should not stay the example with other pictures: what the opponent does when it loses a part is the idea of the fight, and that idea is not in the example.

Times are frames of 1/30 s. Places are `[across, depth, up]` in units of the stage: the hero at about x 4, the opponent at about x -4. Everything that takes time is a `function*`; `yield n` waits n frames. The same keys at the same moments always give the same fight.

| In `Rules.define(kit => ({ ... }))` | |
|---|---|
| `hero`, `boss` | `{set, at, idle, poses, spots}`; `poses` of the hero: jump, settle, hold, hurt, graze, down, cut; `spots` of the boss: where a part is in each pose, in cells right of its feet and up (read them off `hd2d_page.py places --names boss_rear,...`) |
| `parts` | `{NAME: {hp, takes: {move: factor}, open(), box, *breaks(at)}}`; a part that is not open yet shows `part.NAME.locked` |
| `moves` | `{NAME: *fn(part)}`: the hero's attacks. `kit.ring(lead, place)` shows when to press, `kit.strike(part, {ring, base, perfect, big, last})` lands the blow. Only a blow with `last: true` can break a part |
| `*enemy()` | one turn of the opponent: `kit.aim(lead, {ok, block})`, the wind-up, then `kit.land(aim, {damage, counter})`, which answers `hit`, `dodge`, `block`, `cut`, with a `!` for the last moment |
| `*intro()`, `*finish()`, `start()`, `again()` | the entrance (a key skips it), the last blow, before the first frame, after a defeat |
| `cameras` | `{NAME: [x, y, z, pitch]}`; `start`, `choose`, `ready` and one with the name of a part are used by themselves, others by `kit.cam(name, frames)` |
| `light` | the colours of what flashes at a `blow`, a `guard`, a `hurt` and at the `end` of a part; white until you say them |
| `lamps`, `air`, `flicker`, `breeze` | lamps that belong to a figure, drifting dust or embers, how restless a group of the stage's lamps is, the wind |
| `beat`, `windows`, `finishTakes`, `scale` | frames between two beats of the music, how early a key may come (good, perfect), how much of the bar the last blow takes, points for one hp |

Often used from `kit`: `boss.pose([[pose, frames, frames a drawing], ...])`, `hero.way(frames, u => place)`, `boss.to(place, frames)`, `.hop`, `.kick`, `.shiver`; `effect(set, place, {scale, step})`, `sparks`, `flare(place, watts, frames, colour)`, `toss({set, drawing, from, to, frames, high, spin, rests, stays, lands})`, `shake`, `freeze(frames)`, `gust(x, y, power)`, `dim('key', .4, 20)`, `lampOf(name).go(watts, frames)`, `sound(name, gain, side)`, `note(key)`, `wait(n, fn)` on the time of the stage and `later(n, fn)` on the time that never stops. The heads of the functions in [rules.js](../assets/hd2d-page/rules.js) say what each takes.

**What made it feel right**

- **Show it, then land it.** A small blow has 26 frames of wind-up or more, a great one 40 to 60, and its ring closes in the same time. The first time it comes, a line says what to do (`kit.note`). Where a warning stands over the opponent's head, give it another place: `boards: {note: [322, 24]}`, cells of the 480x270 interface.
- **The blow falls on the beat.** `yield` as long as `kit.onBeat(lead)` says, and what comes `lead` frames later meets the music.
- **A hit is one frame for everything:** drawing, light, sound, shake; then a stop of 4 frames, 8 to 10 when a part breaks. `strike` does this by itself. Only who is hit flashes.
- **The camera follows the one who acts,** a little ahead, and goes home. To show more height, step back and look down less (a smaller pitch); never stand higher than the camera at rest, there the plates end. `play` measures this and names the camera.
- **A lamp nearer than about 1.6 units washes a figure out.** Put it in front, or say `of: 'boss', own: .4`: the figure it belongs to takes only that share of it.
- **Defeat is no way back.** The hero stands up with full strength and the fight goes on where it was: broken parts stay broken.

## 4. Words and boards

`words.json` holds the title, the names, the parts, moves and lines, in each language of the page; everything the page itself says is there in English and Traditional Chinese. The tool's head lists the keys. The letters come from the fonts of this computer or from files you name (only fonts whose licence lets you ship pictures of them). A word that does not fit is named: say it shorter.

**Colours.** The whole interface (letters, bars, rings, boards, strokes) is white on dark grey until `"ink"` in words.json says otherwise: `hd2d_boards.py` lists its names at `INK`. Take them from the picture the user chose; keep one of them for what is dangerous and nothing else.

**Painted boards** take the place of the plain ones: one sheet with `scene_words.py ask`, kind `boards`, then

    python "<skill-dir>/scripts/hd2d_boards.py" cut --sheet gen/boards.png --part board.boss=228x54 --part board.hero=132x50 --part sign.arm.0=26 --part sign.arm.1=26 --output-dir game/boards
    python "<skill-dir>/scripts/hd2d_boards.py" words --words game/words.json --boards game/boards --output-dir page/words

Say in `shows` that the inner field of a board is calm and darker or lighter than the letters, or no word can be read on it.

## 5. Sounds

One file a sound, named as the fight calls it. The page itself calls `ok move no start board ready early perfect hit hit.big block block.big cut cut.big hurt hop step slow break charged win` (and `mark.1` ... when the fight counts marks for the last blow); the example adds `dash swing swing.low charge shot creak roar slam thud last`. Music is `music.title`, `music.menu`, `music.fight`, `music.ready` (the last three run side by side, same length, and are faded into each other), `music.intro`, `music.finish`, `music.lose`; `air.wind` goes on all the time. What is missing is left out and named by `play`. `sounds.json` beside them, optional, says how loud each is, for which sounds the music steps back (`duck`), and which come a little higher or lower each time (`vary`: use it for every blow that comes in rows).

Use sounds that are the user's, free to ship, or made for this fight by code. An agent that cannot hear must not call them good: give the user the draft, or let a model with ears listen without telling it what a sound should be, and ask what it hears. Ten such rounds on the sounds of two games, made by code (2026-12-23), found:

| Made like this | Heard as | Instead |
|---|---|---|
| a buzz of pulses whose pitch wobbles (a creak) | a fart, a burp | single uneven ticks of wood, slower towards the end |
| a tone that slides up (a charge) | a motorcycle | breath and grains that become denser, one tone that stays |
| short rising tones (liquid) | a toilet, a cartoon | dark splashes of noise, few drops |
| noise that beats evenly, or high noise alone (pages) | a plastic ratchet, a plastic bag | more air than paper, strokes of uneven length and distance |
| a crack without a low body | a cheap shot | edge, body and a low thud together |
| a burst of noise with a very fast top (water, fire, magic) | a pistol, a shotgun, a grenade | let it rise over 20 to 50 ms |
| cloth that flaps 8 to 15 times a second | a machine gun | two or three beats, uneven, then only air |
| fire with much above 2 kHz | a splash | below 900 Hz, breathing slowly |
| pulses of 45 to 54 Hz in a low throat (a growl, a toad) | a fart, a motorboat | uneven clicks that ring at 800, 1600 and 2700 Hz, a stroked wooden frog |
| single bubbles after a splash, drips made of sines | a cartoon | noise only, and an end |
| ringing glass in a blow; a bell of pure tones | a frying pan, a kitchen; a telephone | a crack and dust; a struck bell with partials that are a little off |
| wind with a resonance that sweeps | a cartoon yelp | wide noise that swells |
| pieces that fall at even gaps, all of one size | footsteps | few large, many small, uneven, over soon |
| a small ringing tone in every blow | a bird | ring only when steel meets steel |

Mend what two listeners agree on, then stop. Ordinary blows were set 3 to 6 dB lower at the end, so that the great ones could be loud; what is heard every second (steps, swings) needs three voices that take turns.

## 6. Let it play, look at it

`play` lets three players through the whole fight, without a window, in about 15 seconds: `good`, `late` (badly timed, every third time not at all, in the page's second language) and `asleep` (chooses, but presses nothing in the blows). It writes a contact sheet of each and `play.json`, warns about cameras that see past the plates and sounds that are missing, and fails (exit 4) when a drawing, a camera, a lamp or a place is missing, when something throws, or when the fight does not end. `--at 412,415` gives single pictures of moments (T, 30 a second), `--player '{"skill": 1.5, "plan": [["arm", "slash"]]}'` a player of your own.

Look at every sheet: is anyone lit like a lamp, does a word stand over a face, does somebody slide, is the wind-up seen before the ring closes?

`film` records the page itself, 60 pictures a second, played by the player `show` or your own, with its own sound: 71 seconds at 1920x1080 took a minute and a half. It is the game's own picture, and may be called so: "played by a program, filmed from the page".

## 7. Before you hand it over

Say what is measured and what is not. Measured on one PC (RTX 4090, Windows; Chrome, and one run in Edge): about 2.5 ms a picture at 1920x1080, 60 pictures a second on the real clock, a page of 14 MB with 300 drawings and four minutes of sound. The page takes a smaller picture by itself when it is too slow, and starts smaller on a phone. **Not proven by any tool here:** a real phone, Safari, a weak graphics card, a real pad, that the fight is fair and fun, that the sounds are good. Ask the user to play it, with keys and with a finger.

The page holds everything, also the drawings: who gets the file can take them out. Put it nowhere public without the user's word.

| What you see | Cause and remedy |
|---|---|
| A strip or streaks at the upper edge | that camera stands too high or looks up too far: step back, half a degree more pitch |
| A figure goes white near a flame | the lamp is inside it: a unit in front, or `own` |
| The hero slides | the run and the way have other lengths: match `frames a drawing` to the way |
| A part cannot be broken | no blow has `last: true` |
| The rings are out of step with the music | `beat` is not the music's: it is 1800 / beats a minute (150 a minute: 12) |
| Colours differ from the film | another LOOK in the script, or layers of an older stage: `layers` again |
| A thing stands before a figure that should be behind it | its foot is nearer than the lane the hero walks in: move it, or `"ground"`. A user finds a hero who is hidden by a thing wrong even where it is right in space |
| The figures look pasted on | users ask for "light on the figures" or "an edge": a stronger `rim`, a lamp of the stage near the lane |

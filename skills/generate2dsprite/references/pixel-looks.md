# Pixel looks: characters as real pixel sprites, at a planned size or after a reference

The route for a game whose characters are pixel art (pixel or hi-bit), when the user asks for that kind of sprite.
HD stays the default. The plain pixel and hibit finishes keep serving props, icons, FX and maps, and a character too
large for a pixel look; for a pixel character they make the ruler of section A. A pixel game's map props can also be
drawn as pixel art and read back on their own grid: generate2dmap
[prop-pack-contract.md](../../generate2dmap/references/prop-pack-contract.md#pixel-props-drawn-on-a-grid-and-read-back).

**The look is never described in words.** It comes from a picture: the ruler a finish makes from the approved still
(by size), or a sprite the user likes (by reference). The words of every prompt fix only the format (one figure, a
grid, a flat key colour). Words about a style (counts of pixels, "flat", a number of tones) are not obeyed and take
the look away; a picture is followed.

## Two ways in

- **By size (the default), section A:** the user has an approved design (a master still) and the game wants each
  character at a planned height. A finish brings the still down to that height (the ruler, no generation) and an
  image model redraws the ruler cleanly beside it. The look is the hi-bit look (`--ruler hibit`) or bolder pixel
  art (`--ruler pixel`). The user accepts, in order: **the design** (the still), **the sizes** (the rulers on one
  ground line), **the master** (the redraw), **the first motion set**.
- **By reference, sections 0 and 1:** the user gives a sprite or a style picture whose manner is to be followed. The
  figure is drawn again in that manner and read on its own grid; its size is what the picture had. The user accepts,
  in order: **the manner** (the style picture and the first sprite drawn after it), **the master**, **the first
  motion set**.

Either way, everything after the master is the same (sections 2 to 6). Show the generated picture beside what was
made from it, every time.

## Why this is its own route

An image model cannot place pixels. Asked for pixel art it paints squares that are not all one size, on no exact
grid. Shrinking that picture gives mud. A whole sprite sheet drawn freely has the look, but its figures are small:
their cells are a few px, soft, on a dark ground with a shadow, and no clean edge can be cut from them. So the
picture is never the source of the pixels of a small figure. A figure is drawn **again, alone and large**, and that
picture's own grid is measured and followed (`forge_pixelgrid.snap_picture`); its outline is then closed by rule.
Everything else of the character is made **from that master on the master's own lattice**, so the build cannot
change from one pose to the next. A video model moves the figure off any grid; the motion step reads every frame
back on the sprite's lattice and palette.

## A. By size: the master at a planned height (`ask-redraw`, `redraw`)

A finish alone loses a small figure's face and fine lines (an eye becomes skin, a whisker breaks). A free picture
keeps them but sets its own size (asked for 80 rows, pictures came back at 107, 150 and 210). Beside a ruler both are
kept: the ruler fixes the size and the build, the redraw gives the face and the details back.

1. **The design:** a master still made with `master_still.py --finish hibit` (flat, lineless: the cleanest source of
   a ruler) and approved by the user. A small figure needs a design made for its size
   ([below](#small-figures-need-a-design-for-their-size)).
2. **The height:** the game's display height times the share of the screen the character takes (a hero a third of a
   270 px screen: 80 rows; a boss larger). Plan every character of the cast this way.
3. `python "<skill-dir>/scripts/pixel_look.py" ask-redraw --design <approved master folder> --height 80 [--ruler hibit|pixel] [--line #rrggbb] --output-dir <ask>` makes the ruler with video2dsprite's `finish_frames.py` (no generation) and writes `master.png` (the ruler), `reference.png` (the ruler at the left of a 1536 x 1024 picture, the right half empty), `design.png` (the approved still), `prompt.txt` (the cast's prompt: "THE ONLY CHANGE: in the empty area to the right, add a SECOND figure: the character of the SECOND image", in exactly the pose of the first figure, on the same grid, exactly as tall, each eye one or two whole pixels: the face and the details come from the design), `request.json` and `ruler/` (the finish's record and palette). Do not reword it as "the same character once more": a model then copies the ruler cell for cell, an eye the finish lost included (seen on a run). Keep its eye sentence too: without it a model draws a small eye smaller than one pixel of the grid and the reading drops it (an archer kept a dot, a fox squinted; seen on runs). On cells of 7 px (a figure wider than tall) the prompt also asks for a face of whole flat pixels: there a model painted a detailed face (wrinkles, brows, a beard) finer than one cell and the reading made it noise. On larger cells the prompt stays as it is. The cell is the cast's (below); a ruler too wide for cells of 7 px is made lower and `heightMade` and `lowered` say so. `--subject` defaults to the still's identity recap. `--line` gives every character of a cast one outline colour.
4. **Before anything is generated**, put the rulers of the cast on one ground line: `pixel_look.py lineup --master <ask hero>/master.png --item <ask mage>/master.png --item ... --output-dir <new>`. The sizes are the user's to accept here, at no cost.
5. Generate: `route_media.py image --prompt-file <ask>/prompt.txt --reference <ask>/reference.png --reference <ask>/design.png --size 1536x1024 --out-dir <take>` (the references in that order).
6. `pixel_look.py redraw --image <take>/generated.png --request <ask> --name hero --output-dir <sprite dir>`: the first figure must come back as the ruler and gives the cell size; the second is read with that cell size on its own lattice, its outline closed in the ruler's line colour, its colours brought down to `--colors` (48). It writes the same files as `master`; `heightRows` beside `masterHeightRows` (the ruler's) with a warning says when the redraw is not as tall.
7. **Look at `hero-review.png`** (the picture above the ruler and the redraw on one ground line) and at the edge on every ground. A take that misses is generated again.

Measured on runs: the ruler came back cell for cell (97 to 100 percent of its cells), the redraw kept the planned
height (55 rows for 55, 80 for 80, 96 for 96) and gave back what the finish lost (eyes, fangs, whiskers, the crest on
a breastplate). On a flat still, a ruler of the hibit finish and one of the pixel finish gave redraws of the same
quality. Further characters get their own ruler at their own planned height the same way (a size said in words to
`ask-cast` comes back off: "one and a quarter times as tall" came back one and a half times).
Each ruler keeps its own outline colour, the one its finish reads from the design (the default; `hibit.md`: never a
fixed signature colour). Give `--line` only when the user wants one outline colour for the whole cast: forcing the
hero's near-black line on every ruler made one game's villagers heavier, and black hair merged with the outline.

### Small figures need a design for their size

At about 28 rows, a design about three heads tall left a face of five or six rows, and its redraw came back without
eyes (twice, on one game). Designs that read well at 27 and 28 rows (on another game) said the build in plain words in
the identity: "drawn as a tiny cute chibi map character about two heads tall: a big round head, ..., small dark eyes"
([master-still.md](master-still.md#builds-in-heads)). An approved design of a larger build can also be brought to
that build by an edit of its proportions alone: `master_still.py edit --master <the approved design> --change "<the
small figure's build, in heads: a big round head, a short body>" --keep "<the costume, colours, hair, held items, pose
and framing>"` (the default `--keep` names the silhouette and the proportions). On the game whose redraws had no
eyes, such an edit kept the hair, the headband and the costume, and the user liked its redraw. A character shown at
two sizes (a small map sprite, a larger battle sprite) gets a design for each.

## 0. By reference: the style picture (the manner)

The reference is a picture of **one figure in the manner the user wants**:

- a sprite of the user's own, or one made here before (its `<name>-how.png`), when a second look is started from it;
- or a figure cut from a style picture. To make one, give the image route the character's design picture and ask
  in plain words, **the user's own words**, for a sheet of small battle sprites of that character in the manner
  they name. Do not add sizes, tone counts or technique: plain words give the manner, prescriptions flatten it.
  Let the user pick the figure they like and cut it out (any size; it is only looked at).

A reference is used to show a manner. Use pictures the user has the right to use: a sprite cut from a published
game is that game's art, good for studying a manner in private and not for shipping. The reference stays where the
user keeps it (the commands record its path and copy nothing). The prompts these commands write name no title, and
a look is never named after one.

## 1. By reference: the master (`pixel_look.py ask-master`, `master`)

1. `python "<skill-dir>/scripts/pixel_look.py" ask-master --how <the liked figure> --subject "<who, one sentence>" --output-dir <new>` writes `prompt.txt` and `request.json`: the figure drawn again, once, large and centred, on a flat key colour the figure does not have (`--key auto` picks it; `magenta`, `green`, `blue`).
2. Generate: `python "<skill-dir>/../generate2dmedia/scripts/route_media.py" image --prompt-file <new>/prompt.txt --reference <the liked figure> --size 1024x1024 --out-dir <take>`.
3. `python "<skill-dir>/scripts/pixel_look.py" master --image <take>/generated.png --name hero --output-dir <sprite dir>` writes `hero.png` (the 1x sprite), `hero-how.png` (the sprite on one exact grid on its key colour), `hero-review.png` (the picture beside the sprite), `hero-grounds.png` (the sprite on a pale, a grey and a dark ground; `--ground #rrggbb` adds the game's) and `hero.json`.
4. **Look at `hero-review.png` and at the edge on every ground in `hero-grounds.png`.** A take that misses is generated again; nothing is repaired by hand.

What `master` does: the picture's cell is found from the picture itself: the FFT of its edge profiles gives each
axis's cell (a harmonic is doubled back, and an axis that came out a whole multiple of the other is divided, as an
image model's blocks are square), and a comb fits it to a few thousandths of a px; `hero.json` says `finder`
(`fft`, or `autocorrelation` when the FFT finds no clear peak). A picture whose shapes are mostly two cells wide is
no longer read at half size. Then every cell of the picture's own grid gives one colour (no merging of near colours: closest-pair
merging runs navy, brown and black together); what is left of the key colour goes (edge cells mixed with it, an
outline cell that the ground half covers is an outline cell again, a gap of a cell or two inside the figure that
is still key is opened; one such cell left in would be a colour of the palette, and every edge cell of a video
frame that compression tints with key would be read as it); the outline is closed by rule (a dark speck that hangs by one side goes, the line is drawn **outside** a bare lit edge cell so the
figure loses nothing, every dark edge cell takes the one line colour); the colours come down to `--colors` (48) by
k-means in OKLab, so every hue keeps a place. A picture whose cells are under 8 px is refused: ask for one figure,
large.

**A look without an outline** (lit edges, as a figure rendered from a 3D model has them): give `--outline drawn` to `ask-master` and `master`, and to `ask-cast`, `ask-pose` and `ask-view` (the reading commands follow their request). The prompts then ask for the same edges with no outline added, the rule that closes a dark outline is left out, and the edge is kept as the picture has it; the key colour is still cleaned from it, down to what the package's residue gate measures (an edge cell whose key channels lead the others is unmixed). Such a sprite has no line to hide a fringe: look at its edge on the game's own ground (`--ground`), and give `--outline drawn` to `pixel_motion.py prepare` too and leave `--closed-outline` out of `finish`.

**The figure keeps the proportions it has in the picture.** An image model's blocks are often not square: drawn
after a free picture they came back a tenth to a fifth taller than wide (9.7 x 11.1 px, 20 x 22 px, 41 x 49 px);
drawn after a sprite on an exact grid they came back square. One pixel a block would then give a figure that is
flatter than its picture by that much, and every view and motion made from it would be as flat. So `master`
measures the blocks (`blockPx` in the record's `read.proportions`) and, where they differ by more than 4 percent,
doubles the rows (or, for blocks wider than tall, the columns) that show least: the figure is cut into as many
stretches as rows are wanted and one row of each is doubled, the one across flat colour and upright outline, not
the one across an eye or a belt. Nothing is dropped or redrawn, and the outline stays one cell thick (the inside
grows under it). `rowsDoubled` in the result says how many; `--proportions blocks` gives one pixel a block as it
comes (the size a sprite made before this had). **In `hero-review.png` the sprite must have the picture's
proportions: a master that is flatter or thinner than its picture is not accepted.**

The sprite's size is what the picture had, not a number from a prompt (a figure asked to fill three quarters of a
1024 px picture came back with cells of about 20 px: sprites of 33 and 43 columns). The picture is not on an exact
grid, so the master is a little simpler than its picture: fine detail (a clasp, a braid, the far eye) can be lost.
Say so when showing it.

## 2. Every further character (`ask-cast`, `cast`)

A character drawn alone "in the manner of the first" keeps the manner and loses the size: its pixels come back smaller, so the figure is a tenth to a quarter taller than the first master (62 rows beside 50 in one take). A cast stands together only when every character is drawn **beside the first master in one picture**:

1. `pixel_look.py ask-cast --master <sprite dir>/hero.png --who <a picture of the new character> --subject "<who, one sentence>" [--pose "<the view and the stance>"] [--size "<how tall beside the master, in words>"] --output-dir <ask>` writes `reference.png` (the master at the left of a 1536 x 1024 picture, on a ground line near the bottom, the rest empty), `prompt.txt` ("THE ONLY CHANGE: in the empty area to the right, add a SECOND figure: the character of the SECOND image", on the same pixel grid, as tall as the first figure, each eye one or two whole pixels) and `request.json`. The key colour is one that neither figure has.
2. Generate with `--reference <ask>/reference.png --reference <the picture of the new character> --size 1536x1024` (the references in that order).
3. `pixel_look.py cast --image <take>/generated.png --request <ask> --name mage --output-dir <sprite dir 2>`: the first figure must come back as the master and gives the cell size; the new figure is read with that cell size on its own lattice, keeps its own colours (`--colors`), and its outline is closed in the first master's line colour. Every part of some size is taken (a staff held apart from the body), specks are not. It writes the same files as `master`; `mage-review.png` shows the generated picture above the two figures on one ground line, and `heightRows` beside `masterHeightRows` with a warning says when a figure asked to be as tall is not.

The body's height is measured in a narrow column over the feet, so a staff, a blade or a helmet's horns beside the head do not count. A monster that should be larger gets `--size` ("about one and a half times as tall as the first figure") and, for a wide or tall figure, a smaller `--cell` (more room). A master too wide or too tall for cells of 8 px stands with cells of 7 px on its own: beside a ruler the lattice is known, so the smaller cell still reads (rulers of 85 to 104 columns were read this way). For an exact size, prefer section A: a size said in words comes back off.

**A reference that already is a clean 1x sprite** (the user's own sprite, or one from a sheet they have the right to use) needs no `ask-master`: give it as the `--master` of `ask-cast`, and the user's character is drawn beside it at its pixel size. The reference is then only the ruler; nothing of it is in the new sprite's files but its line colour.

**A very small look** (sprites of about 16 to 24 pixels, a few flat colours):

- Asked in words, an image model draws such a figure about twice as fine as wanted. The pixel size comes from a ruler: a clean 1x sprite of the wanted size as the `--master` of `ask-cast` (the ruler came back cell for cell, the new figure 20 rows tall beside its 17).
- Give large cells: `--cell 24` to `32` on `ask-cast` and `ask-view` (the default is right for sprites of 30 to 60 pixels). At 32 px a side and a back view read at once. Where a new figure is not on the ruler's grid and reads muddy, cut it out of the picture and take it through `ask-master` and `master` (cells of 40 px and more).
- `master --colors 12`: with 16 colours or fewer, hue counts more than lightness and every colour is one the picture had. Under about 12 a pale skin tone can still be lost among greys: look at the face.
- Motion: at this size a face boils in a clip, so lock the head (`finish --head-rows`, about half the rows of a big-headed figure) and take two drawings a step (`measure --per-step 2`). A walk toward or away from the viewer has no feet that travel: its speed is set by eye. Do not write "tiny" into `--subject`: the preparation warns that it shrinks the motion.

## 3. A pose, a weapon, an expression (`ask-pose`, `pose`)

Never ask for a pose as a picture of its own: a separately drawn pose comes back taller, thinner, with another
head. A pose is **the master reproduced with one change**:

1. `pixel_look.py ask-pose --master <sprite dir>/hero.png --change "<what is different and where, in plain words>" [--room L,T,R,B] --output-dir <ask>` writes `reference.png` (the master on an exact lattice, with empty room for what the change adds), `prompt.txt` ("Reproduce the attached image ... THE ONLY CHANGE: ...") and `request.json`. Give room on the side the change reaches to; less room gives larger cells.
2. Generate with `--reference <ask>/reference.png --size 1024x1024`.
3. `pixel_look.py pose --image <take>/generated.png --request <ask> --name hero-sword --output-dir <new>`: the picture is read on the master's own lattice (its cell size and place are searched until most of the master's cells come out equal; image models give the figure back with about 0.90 to 0.998 of its cells equal), and **only the changed part is taken**: the new cells outside the silhouette with the differing cells that hang together with them, and every other group of differing cells inside the silhouette (a leg lifted in front of the body, a hand moved across it), cleaned of the key colour as a master is. Every other cell is the master's own cell. A group smaller than `--smallest` cells is noise: by default 1 percent of the master's cells, 2 to 10 (3 for a 28-row figure; before 0.8.0 it was 10, and groups inside were taken only when nothing new lay outside, so a step pose of a 17x28 sprite kept 6 of its 78 changed cells and lost the lifted leg). `masterKeptShare` in the result says how much of the master is in the pose, `taken` what was taken and why; `hero-sword-review.png` shows both.

Say which side of the picture things are on ("the hand on the viewer's left"), and read the master's facing from the
picture, not from memory. A sprite with its weapon in the hand is the one to animate: make it before the motion.

### Show the redraw before changing a small face

Show the user the redraw before any change to a small face, and judge the face at game size: big dark eyes that touch
the hair still read as eyes. On one game a pose that redrew such eyes as dots one pixel wide and two tall ("THE ONLY
CHANGE: the face only: the two eyes are drawn clearly apart ...") made the face stiff, and the user kept the redraw as
it came. Change a sprite only where the user asks.

## 4. Another view (`ask-view`, `view`)

A move across the screen needs a **side view**: seen from the front, a step across the screen shows no stride. A
walk toward or away from the viewer (down and up on a top-down map) is made from the **front and back views**
themselves (§5): asked with the side walk's words (heel contact, toe-off), clips of figures facing the viewer only
opened and closed their legs; asked as a front walk, the knees lifted in turn. A turned view is drawn **beside the
master in one picture**, so that the master is the ruler:

1. `pixel_look.py ask-view --master <the sprite to turn> --view side-right [--detail "<what is seen in this view>"] --output-dir <ask>` (views: `side-right`, `side-left`, `back`, `front`, or `--view-words`): the master on the left half of a 1536 x 1024 reference, the right half empty, and "THE ONLY CHANGE: in the empty right half, add a SECOND figure: the SAME character" in that view, exactly as tall.
2. Generate with `--reference <ask>/reference.png --size 1536x1024`.
3. `pixel_look.py view --image <take>/generated.png --request <ask> --name hero-side --output-dir <new>`: the left figure gives the cell size (it must come back as the master), the right figure is read with that cell size **on its own lattice** (the second figure's cells can lie half a cell beside the first one's; `ownLattice` in the record says by how much), its colours go to the master's where one is near, and its outline is closed by the same rule. `heightRows` beside `masterHeightRows` and a warning say when the view is not the master's height: generate again.

Views drawn in one picture keep one height and one pixel size; views drawn one a picture do not. Walking the other
way is the mirrored clip (`pixel_motion.py finish --flip`).

## 5. The motion (video2dsprite `pixel_motion.py`)

- **Idle.** A hero, a partner or a boss that one looks at for minutes gets a painted breath in which knees, chest, shoulders and arms take part: [living-idle.md](living-idle.md). For small figures, a crowd, a first draft: **`breath`**, no clip and no picture. `python "<skill-dir>/../video2dsprite/scripts/pixel_motion.py" breath --sprite <sprite> --name hero_idle --output-dir <set>`: two drawings, the sprite and the sprite with its upper part one cell lower (one row of the lower legs is taken out; what hangs from the hand comes down whole), 620 and 520 ms, packaged like every other set. A video model's breath is smaller than one sprite pixel, and where its clip does move, the pose and the face are redrawn; this idle keeps every cell. An idle can also come from a clip (`prepare --action idle`, then `frames` and `finish`). A video model redraws whatever it moves, so the pixel idle's prompt asks for the figure exactly as in the first frame (the same design, clothes, patterns, size and position) with only what already hangs loose on it (its own hair or tail, the ends of its own clothes) swaying by one big pixel and nothing added (named as examples, a scarf or ribbon end was drawn onto a robot that has none); asked for clearly visible breathing with the cloth following, clips differed from the sprite on 30 to 45 percent of its cells, with these words on 10 to 12 after the lock (seen on runs). `frames` records every frame's `drift` (the sprite's cells lost, cells added anywhere outside its outline and cells visibly recoloured, as a share of its cells), and an idle whose clip or whose finished drawings differ by more than 15 percent on average gets a warning that points to `breath` or a new take. The body's own motion then comes from the sprite: `finish` gives an idle cycle the sprite's breath (`--breathe auto`, the default; `on` for any loop, `off`): in the loop's second half one row of the lower legs is taken out, as `breath` does, so the upper part, with the clip's swaying hair, tail or cloth, is one cell lower and the feet stay. A usual pixel idle is that: the body one pixel down and up, the loose parts following. Then `finish` then takes a loop of at least one second (a shorter one looks like a shiver) and locks the body: where a drawing and the sprite are both opaque, away from every place where an outline moves (hair, a tail, a cape) and not the head, the drawing takes the sprite's colours, so scales and folds do not shimmer; a bob of one cell keeps its bob (`bodyLock` in `motion.json`; `--body-lock off`, or `--body-box X0,Y0,X1,Y1` for any action).
- **Any action without a clip: `painted_motion.py`** ([painted-motion.md](painted-motion.md)). The image model draws six moments of the move from the finished sprite and your sentences, then what lies between them, on the sprite's own dots. Better where hands and a weapon must stay what they are, on four legs, and wherever no video model is at hand.
- **An attack and other actions: an image-to-video clip put back on the grid.** `pixel_motion.py prepare --sprite <the sprite with its weapon> --action attack --facing <as the sprite looks> --subject "<who>" --extra "<how many arms, what each hand grips, the held thing from end to end; then the strike in plain words, where it lands, and that it rests there for half a second>" --output-dir <job>`, the clip from `<job>/prompt.txt` and `<job>/input.png` (route_media.py video, 6 s, 720p), `pixel_motion.py frames --clip <mp4> --job <job> --output-dir <frames>`, **look at `frames-sheet.png`**, then `pixel_motion.py finish --frames-dir <frames> --name hero_attack --pick a,b,c,... --ms-list ... --loop oneshot --event hit=<ms> --closed-outline --output-dir <set>`. Read the figure first ([painted-motion.md](painted-motion.md) section 1): a video model leaves behind what the words do not name. When two hands hold one long handle, say so, say that both lift the whole of it, and that nothing of it stays on the body. The job's own words keep both feet on the ground line and send the strike straight ahead: for a blow down onto the ground, a jump or a flying kick, change those sentences in `prompt.txt` before you order the clip. Say which foot leaves the ground, and give the height by a coloured part of the costume ("chest height" alone came back as a standing kick beside the face; seen on a run). Where the tool cannot pin the last picture (Grok's cannot), the way back may be missing or the face may turn to the viewer: stop before that and go back by the way-down drawings or straight to the sprite. Without `--scale`, an action that reaches out (attack, cast, guard, hurt, victory, defeat) gets its room by itself: the largest scale that leaves half the sprite's height free above the head and half its width on each side, the feet as low as the canvas allows, and the work region as wide as the canvas holds at that scale (`room` in the result). A sprite so tall that this would bring the cells under 5 px keeps 5 px with at least a fifth of its height above it, and a warning says how much is free. Without `--pick`, `finish` moves each picked frame to the sharpest frame within two frames that does not touch the room's edge (a weapon cut off), and ends on the frame after the motion that is most like the stance (`picked.moved`); a frame turned to the viewer or an effect the model added is still found by looking. The root is the middle of the feet, so a weapon at the side does not move the figure in the game. The clip's key colour is the one the sprite's own edge leans to least (a purplish edge on a magenta ground would be counted as key residue in every frame, and the package would refuse the set). When the drawings hold only the sprite's own colours and the package's residue gate still counts such an edge, `finish` makes the package again with the gate's recorded override (`keyResidue.gateOverridden`). Leave out drawings in which the weapon goes under the ground line. `--action hurt` and the other templates of `prepare_i2v_input.py` work the same way.
- **The torn drawings of that clip: painted again (the default for ordinary figures).** A video model tears the fastest moments of a strike: a white arc, a face without eyes, half a weapon. Those few drawings are painted again, the rest stay the clip's own.
  1. `frames` marks torn frames (`torn` in its result, orange on `frames-sheet.png`: there the outline went light). Look at each one enlarged: one that is whole, with every limb and the face in place, may stay. When `finish` takes a torn frame, its folder holds `again.json`: a plan with the frame, the sprite and a mask of the white shapes the model added.
  2. Look at `review.png`. Fill in `say` for each pose (which leg bears the weight, where both hands and the weapon are, where the face looks) and `who` if it is empty. A drawing the tool did not mark but your eye does goes in by copying an entry: `"f034": {"clip": "clip", "frame": 34, "say": "..."}`; take out one that is good as it is.
  3. `python "<skill-dir>/scripts/key_poses.py" ask --plan <set>/again.json --output-dir <ask>`; look at each `<ask>/fNNN/pose.png` (is a part of the figure masked? then change `erase`); one picture a pose with route_media.py image (`--prompt-file prompt.txt --reference pose.png --reference design.png --size` the pose's size), up to four side by side; `key_poses.py read --plan <set>/again.json --ask <ask> --image f034=<png> ... --output-dir <painted>`.
  4. The same `finish` once more with `--again <painted>` and a new folder: every painted drawing stands where its frame stood, in the sprite's own colours and with the same closed outline.
  - Look at the result in motion beside the first set. On one strike of a figure of 80 rows (2026-12-23), twelve drawings: the clip alone gave eight or nine good ones for no picture; three or four pictures made the set whole, and it reads as one hand; all twelve painted again were cleaner still in the face and the small things at the belt. So: ordinary figures this way; a hero of a battle scene, a great move, a figure of 90 rows and more: every pose painted ([battle-figures.md](battle-figures.md)). Tried on strikes only: in a walk or an idle a painted drawing between two of the clip's may flicker.
- **Both models at hand, and a move that is worth both:** the clip gives the movement, the painter paints every drawing clean, two on a sheet ([painted-motion.md](painted-motion.md) section 7).
- **A walk: from the side view, measured before it is picked.** `prepare --action walk --facing right` from the side sprite (say in `--extra`: a profile for the whole clip, the near and the far leg swing forward in turn, the hand grips the weapon), the clip, `frames`, then `pixel_motion.py measure --frames-dir <frames> --output-dir <measure>`: the footfalls (where the front edge of the feet is farthest forward; a staff set on the ground is left out, and when a blade's tip drags in front, the toe-offs at the back edge are taken), the length of a step (checked against the lags at which the clip is like itself), the frames that only repeat the one before (a clip "on twos"), the ground speed in game pixels a second, the pair of steps that closes best with an even rhythm, and the drawings and durations to take (four a step, each for the time it holds in the clip: `finish` in the result is ready to paste). Under a long robe the feet give no steady footfalls: the step is then read from the lags alone and a warning says so. **Look at `legs.png`**: the leg in front at one footfall is the leg behind at the next. Then `finish ... --pick ... --ms-list ... --loop cycle --closed-outline --head-rows <rows of the head>`. Move the sprite in the game at the measured speed: slower and the feet slide, faster and they skate. The speed is read to about a tenth (48 for one walk, 66 to 72 for another clip with longer strides): set it by eye around that number.
- **A walk toward or away from the viewer (down and up on a top-down map): from the front or the back view.** Two ways; the clip is the default, the step pose the way without a clip.
  - **A. The clip (default).** `prepare --action walk --facing front` (or `back`; `down` and `up` say the same) from the front or the back sprite: the job is asked with the front or back walk words (the knees lift in turn, each foot comes down under its own hip, never out to the side, the arms stay close to the body and swing a little forward and back, a pair of steps about every 0.55 s; `motionTemplate` walk-front or walk-back in the job), never the side walk's heel and toe. The clip, `frames`, then `measure`: a front or back walk is read from **which foot is lifted** in every frame (`lifted`: L, R or . a frame), and the stride is one foot leaving the ground to the same foot leaving it again, of the most common length, closing best. Feet that never take turns get a warning, not a pick: make a new take, or use B. `finish --frames-dir <frames> --name hero_walk_down --total-ms 500 --head-rows <rows of the head> --closed-outline --output-dir <set>` (the job's facing, or `--facing front|back`) picks such a stride by itself, gives every drawing the same time (the clip's own pace, or `--total-ms 500` for two steps of 0.25 s), puts the sprite's head back (the head lock) and keeps the body over the hip between the arms the sprite's own (`bodyLock` from `torso X0,Y0,X1,Y1`; `--body-box` names another). There is no ground speed: the feet do not travel back. On two 28-row figures (2026-12-08) one take each walked: the knees lifted in turn, the arms stayed in, the head and the middle of the body kept still.
  - **B. A step pose, no clip (`walk4`).** `ask-pose --change "walking toward the viewer, mid-step, seen from the front: the leg on the viewer's left is lifted, its knee bent and brought forward, so that its foot shows two pixels higher than the other foot and a little nearer the middle; the leg on the viewer's right stays straight and planted ...; the arm on the viewer's right swings forward ...; the arm on the viewer's left swings back ...; the head, the face, the hair and the body stay exactly as they are"`, one picture, `pose` (it takes the lifted leg inside the silhouette), then `pixel_motion.py walk4 --sprite <front sprite> --step <pose>.png --name hero_walk_down --head-rows <rows of the head> --output-dir <set>`: the classic four beats, the sprite, the step, the sprite, the step mirrored about the feet's own axis (found by itself), each step one cell lower as `breath` lowers it, 125 ms each (`--ms`, `--ms-list`). Only what the step changed in the legs and the arms is taken; the head rows and the body box (the middle half of the figure's width over the hip, or `--body-box`) stay the sprite's own. Stiffer than a good clip, never a boiled face, one picture for each view.
  - **From the side without a clip:** no step can be mirrored there. Two pictures with `ask-pose`: a stride with the near leg in front and one with the far leg in front, the legs as thick as they are in the sprite; the drawings are the sprite, the one stride, the sprite, the other stride. A walk of eight and more drawings: painted-motion.md.
  - Which: look at both at game size on the map's own ground. On 2026-12-08 the clip read more natural for one figure and the four beats cleaner for another, whose clip still flared an arm.
- **The head lock** (`--head-rows R` or `--head-box X0,Y0,X1,Y1`): where a frame's head is already nearly the sprite's head, the sprite's own head is put there, so a face never boils. For walks; not for attacks (a blade passes in front of the head) and not where the head really turns.

- **A jump:** `prepare --action jump` asks for one jump on the spot with room above the head. The game moves the body, so of the finished set it needs the shapes: crouch, rising, top, falling, landing.
- **Drawings by name for a game.** `pixel_motion.py poses --from stand=<set> --from run=<set> --from top=<set>:4 --air top --output-dir <new>` writes the drawings of finished sets as one `poses.json` (run1, run2 ..., each with its place beside the root), as the levels and stages of generate2dmap read them; `:4,5` takes only these drawings, `--air` sets the ones of a jump down on the ground.

A character's first set: an idle ([living-idle.md](living-idle.md) for a hero), a walk from its side view, its attack; on a top-down map also its walks down and up from its front and back views. Hit and down are further clips.

Every set's `anchor` is the middle of the feet on the ground line, in the set's own frame. It can lie on a half pixel (feet an even number of pixels wide): place every set of a character by one rounding rule (halves up), or the figure jumps a pixel when one set follows another.

### An idle takes no --pick

Leave `--pick` out of an idle's `finish`: the breath (`--breathe auto`) and the body lock (`--body-lock auto`) run only
on a cycle that `finish` finds itself, so named frames turn both off (as `--mode action` does). With named frames
`--breathe on` is refused; `--body-box` still locks a body you name.

## 6. One ground line before anything is shown (`lineup`)

`pixel_look.py lineup --master <master> --item <a sprite or a set folder> --item ... --output-dir <new>` puts the master, the sprites made from it and every drawing of the sets on one ground line (by the middle of their feet), with lines at the master's top and neck, and prints the heights (the body's: a narrow column over the feet, so that a staff carried beside the body does not count). Run it before a motion is shown to the user: **a change of build between two sets is a blocker**, not a detail. The first drawing of every item is compared with the master (`verdict`); a crouch or a blade over the head is a pose, look at the picture.

## Records

`<name>.json` (`generate2dsprite.pixel_look.v2`): `size`, `colours`, `palette`, `feet` and `anchor` (the root for the game), what was read (`read`, `lattice`, `taken`, `ownLattice`), the source picture's hash. `request.json` (`generate2dsprite.pixel_look_request.v1`) carries the lattice of a reference. `motion.json` and `package/animation.json` are those of every pixel_motion set; `measure.json` is `video2dsprite.pixel_walk.v1`.

## Limits

- A master read from a free picture (by reference) is a little simpler than its picture (above). By size, the redraw beside its ruler gives the face and small details back. A detail smaller than one pixel of the sprite is lost in the reading: the prompts ask for eyes of whole pixels, so very small eyes come out a little larger than in the design, and on cells of 7 px a face of whole flat pixels. A figure wider than tall gets cells of 7 px: its face holds less detail than the face of a narrower figure.
- One 1536 x 1024 picture holds a ruler and its redraw (or a master and a cast figure): about 110 to 140 rows for a usual build, about 100 for a figure as wide as it is tall, less for a wider one. A larger character takes the hibit finish as it is.
- Every master by size costs one generation (as every cast figure, pose and view does).
- `measure` reads the feet in the ground rows around the sprite's own feet. A pole on the ground is left out and a dragging blade is worked around, but `strideCells` still counts what drags behind, and thin bare legs can be taken for poles. It cannot see which leg is in front: that is what `legs.png` is for.
- `breath` moves whole cells: wings, tails and cloth do not flutter, and knees, chest and arms take no part. Use a clip where cloth must move, [living-idle.md](living-idle.md) where the figure must live.
- A picture with cells under 8 px is refused as a master; beside a ruler (`cast`, `redraw`) cells of 7 px are read. A clip whose sprite pixels are under 5 video px blurs (`prepare` warns).
- A clip whose first frame is not the sprite was resized or restyled by the provider: `frames` warns of it, generate again. Without that warning go on: `firstFrameDiffers` also counts cells that only took a colour next to theirs (650 to 1,310 on nine good clips, `drift.start` at 0). (A picture that only lies a few px beside the job's place, to either side, is found: the first frame decides on which cells the sprite lies.)
- A large sprite (about 80 x 110 and more) with the room of a wide swing fits a 720p clip only at 4 px a sprite pixel. It still reads on the grid, but the shades of a dark figure flip between near colours (about an eighth of the first frame's cells against a fifteenth at 5 px), and in the fastest frames of a swing a thin dark blade takes the key colour: look at the frames sheet and leave those frames out of the picks.
- Finish a sprite before a clip is made from it. A clip is read against the sprite it started from; read against a sprite that was made again afterwards (even with a palette a few steps apart), about a tenth of the first frame's cells differ: generate the clip again from the final sprite.
- A video model's attack often turns the whole body, and its recovery can jump back to the stance: name the strike plainly, pick the drawings, and set the game's timing with the durations, not the clip's.
- Effects (slashes, sparks, magic) are not part of the body clip: add them in the game, or as FX sheets.
- `torn` is measured on the outline (light cells where the dark line should be) and on colours the sprite does not have. A face that is lost inside a whole outline, or a hand too many, is not seen by it: look at every drawing you take. A figure whose own blade is white is marked more often than it should be, and nothing is masked for it.

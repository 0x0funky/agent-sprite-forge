# Things that turn, take light and break (`solid_forms.py`)

A cart that is pushed round a corner, a statue the lamp wanders past, a crate that bursts: seen from many sides, an image model draws a slightly different thing every time. Here you build the thing's form from plain solids, one dot a voxel, the image model paints its straight views once, and the painted dots go back onto the form. From then on every side is the same thing.

| The thing | Way |
|---|---|
| stands still and is seen from one side | the image route (a prop pack, [prompt-rules.md](prompt-rules.md)): simpler and freer in its forms |
| turns, is seen from several sides, is lit by a lamp that moves, breaks into pieces | this page |
| is alive, soft, or made of cloth and hair | a drawn figure ([painted-motion.md](painted-motion.md), [eight-directions.md](eight-directions.md)) |

It looks more solid than a drawing. Show the user one thing turning beside a figure of the game before a whole set is made: outline, size of the dots and number of tones have to be the same, and it is their choice whether the game wants it.

Drawing a thing as slices or voxels is an old and well known technique (voxel art, "sprite stacking"). Nothing here claims it; what the tool adds is the painted skin, the check that the painter kept the form, normals for light, and pieces.

## 1. Ask yourself first

- What is it made of, and which part tells everybody what it is? That part is large, or it does not exist at this size.
- How large is it beside the hero? Take its height in dots from him, not from the free room. No hero yet? Settle how many dots tall a person is in this game, write it down, and measure everything by that.
- What of it moves, shines, or is missing later? Such a part gets a name of its own.
- From where does the game look? `--ground` is how many dots of the picture one dot of depth takes: 1 straight from above, .62 the usual slant, .36 nearly from the side. All things and figures of one game have the same.
- How does it break: along its joints, into splinters, into two halves? "pieces" follow the parts, so parts that belong together share a name.

## 2. The bare form

    python "<skill-dir>/scripts/solid_forms.py" show --form cart.json --output-dir cart/show

`--help` lists the shapes and holds a whole form to start from. Fifteen to thirty shapes are enough: the silhouette counts, the painter brings nails, grain and moss. Settle first which side is the front: it is seen from y = 0, the right side from the largest x. A thing that points along x (a cannon, a boat) has its broad side in front, and its muzzle or bow is the `right` view. Then look at all eight sides before anything is painted, and at the view from above, where a hole in a floor shows:

- Does it read as a black shape from every side? Where it does not, make the part that tells its name larger.
- Does everything stand on the ground or hang on something? A warning names what hangs in the air and where, and parts nobody will see. `openings` says through which views one looks, how large every hole is and where: is that meant?
- Posts that come out of a roof, a rod that fills a hole: give the inner part `"behind": true`.
- `"cut"` takes away from everything that stands before it in the list, whatever its name: first the hollow, then what lies in it.
- A part has one colour in the plan, that of its first shape. A second one (brass bands on iron) is said in `"look"`, or gets a name of its own: then the painter sees it, and it is a piece of its own when the thing breaks.
- Thin things need two dots, three where they are seen on a slant. A line, a patch, an eye that has no depth is a `"mark"` on the part below it.

## 3. The painter

    python "<skill-dir>/scripts/solid_forms.py" ask --form cart.json gate.json --look hero.png --output-dir ask

Two or three things go on one sheet and come out as one family. `--look` is a finished sprite of the game, of which only the manner is taken; `--style` says the manner in a sentence or two. Say in `"look"`, in words, what a plan cannot show: materials and their age, what lies in it, and **which way rows and planks run in every view** (the tiles of a roof run down its slope: in the view from above they run to the left and to the right of the ridge). A round thing needs front and top; a thing whose right and left look alike front, right and top; a boat, with another shape at each end, `left` as well.

Ask for no outline: `turn` draws the line round the thing itself, on every side anew. A painted one lies on the form and becomes teeth and dots as soon as the thing turns.

Then the image route with `prompt.txt` and `plan.png` (or an image tool of your own: the words of `prompt.txt` as they are, the pictures in the order `ask.json` names), and:

    python "<skill-dir>/scripts/solid_forms.py" read --ask ask --painting gen/generated.png --output-dir solids

`covers` says how much of the outline the painter kept; the form follows it by a dot here and there. Under .86 the tool warns, under .9 look for yourself: where a side was painted as another thing, ask once more, with `--wrong` and a sentence on what was wrong and how it has to be. `covers` says nothing about the surface, so look at `NAME.png` whatever it says: the same thing from every side, no seam where two painted views meet (follow a hoop once round the thing), no speckles. A skin with too many tones is calmed by a smaller `--colors` at `read`, from the same painting.

A small fault of the skin needs no new picture. `load_solid(path)` and `save_solid(solid, path)` of the tool open and write `NAME.npz`: `v[z, y, x]` is the part of a voxel, `skin[face, z, y, x]` the number of its colour in `palette`, faces in the order front, back, left, right, top, bottom. Change outer faces only; those between two voxels show when the thing breaks.

## 4. Use it

| Verb | Gives |
|---|---|
| `turn --solid NAME.npz --count 32` | one PNG a side, `flat.png` and `normal.png` as sheets, `clips.json`; `--light flat` for an engine that lights by itself |
| `slices` | horizontal slices from the ground up, for engines that stack them |
| `break --count 8` | every piece from eight sides, with the place it breaks out of. Into how many it breaks says `"pieces"` in the form, roughly: they follow the parts, and some take a little of their neighbour along |
| `page` | one HTML file: turn it by dragging, switch the lamp on and drag it about, break it (after a moment it is whole again). The quickest way to show it. It lights the flat pictures itself, so it is not `lit.png` to the dot |

Sixteen sides look like steps, 32 turn softly; more is only memory. A thing that merely stands in a room needs the one side the room shows, with its normals.

In the game: one light for all. Things use the painted colours and the normals (red to the right, green up, blue toward the viewer, as Godot's manual asks for; an engine that wants green downward needs that channel turned round); the lamp's colour, height and reach belong to the scene. A thing that breaks throws its pieces up and out from where the blow came, they fall by the game's gravity, lie for a moment, and go. The inside of a piece has the colour of its material, not the paint of its skin.

## 5. What went wrong before

- Rows of tiles ran along the ridge in the view from above and down the slope in the others: a seam on the roof. The words did not say it.
- Two things of one game were painted on two sheets and had two browns: put them on one, or send the first as `--look`.
- The words asked for dark outlines, and the skin came back with teeth along its edges. The line belongs to the tool.
- A form with every detail built in left the painter nothing to do, and it looked like a model. Build less.
- A soft thing (a sack, a flag) turned like a stone. Draw it.

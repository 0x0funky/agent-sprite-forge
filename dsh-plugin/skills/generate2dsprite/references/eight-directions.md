# A small figure in eight directions (`eight_ways.py`)

On a map seen from above somebody walks up, down, sideways and on a slant. That is eight sides with eight drawings each: painted one by one, sizes, sides and faces drift. Here you build the figure's body once from plain solids with joints, the tool lets it walk, the image model paints the poses, and every painted dot knows which limb it lies on. That is why the head can stay the same head in all drawings of a side, and why a lamp can light the figure from any side.

For figures of about 30 to 80 dots seen from above. A figure larger than that, or one seen only from the side, moves better when the painter designs the poses ([painted-motion.md](painted-motion.md)): a body posed by numbers looks forced as soon as hands and shoulders can be read. A figure that walks in four directions only and has no lamp can also come from clips ([pixel-looks.md](pixel-looks.md), section 5).

Giving an image model a posed guide figure is common practice; the body, the walk and the reading back here are this tool's own.

## 1. The figure before the body

Ask first, build later:

- Who is it, and what does one see of them from behind? Half of all drawings show a back. Something has to be there: a hood, a pack, a tool, a plait.
- What hangs loose, and what do the hands do while walking?
- Is the figure the same on both sides? Then five sides are painted and three mirrored (`"mirror": true`). A sword at one hip, an eye patch: all eight, eight sheets more or less for a walk instead of five.
- How tall beside doors, tables, other people? Take the number from the map.

If you cannot see it before you: let the painter design it. One sheet from words, and the words in this order: who it is; what it wears from head to foot, and what its back shows; how many heads tall it is and what is large on it; three views on one ground line and equally tall, from the front, from the side, from behind; it stands, arms a little away from the body, hands closed, feet apart; one flat ground, no writing. The user chooses; then build the body to the measures of that sheet. Count: how many heads tall, how wide the head beside the shoulders, where the hands end, how long the legs are. A small figure lives from a large head, large hands and feet.

## 2. The body

    python "<skill-dir>/scripts/eight_ways.py" show --body smith.json --output-dir smith/show

`--help` shows the format: `"joints"` say where things turn, `"parts"` are shapes that belong to a joint. The figure looks at us; its left hand is at our right. The pictures name the sides like a compass: `s` looks at us, `e` to our right. `height` is what the standing drawing measures; a wide hat or a long shoe adds rows to it, because depth is seen from above. Is it taller than you wanted? Divide the wanted height by the middle of what `show` prints, multiply joints, parts and `"size"` by that, and set the whole dots of the step again. Look at all eight sides and at the walk:

- Every side reads as this figure when it is all black. The face looks where the figure goes.
- Arms swing against the legs; the farther arm and leg can be told from the nearer ones.
- Trunk, legs and feet fit the side view of the design as well: a body is less `"deep"` than it is wide, but no plank, and a foot is longer than wide.
- Nothing floats: a buckle, an eye, a pocket is a `"mark"` on the part below it, and it colours only as deep as its own shape goes. A warning names parts without a dot and parts that lie under others. The plan is solid: a face behind a veil or a glass needs an opening there, and the veil stands in `"look"`.
- The step fits the legs: `"step"` is by how many whole dots a standing foot goes back in one drawing. A third of the leg's length is a calm walk.

Repair the body now. A fault here is painted forty times.

`--ground` is how much of the depth is seen: .36, the default, suits maps that show the fronts of houses and people; nearer to 1 one looks down on hats. Give `show` and `ask` the same number. By this share a step up or down is shorter on the screen than one sideways, and `"advance"` in `set.json` says how many dots a drawing goes to every side. A map that moves people equally fast in all directions, as `top_down.py` does, lets the feet slip a little on the way up and down; where that shows, take a larger `--ground` or a slower walk.

## 3. Standing, then walking

    python "<skill-dir>/scripts/eight_ways.py" ask --body smith.json --look design.png --output-dir ask-stand
    python "<skill-dir>/scripts/eight_ways.py" read --ask ask-stand --painting gen-stand/generated.png --output-dir stand
    python "<skill-dir>/scripts/eight_ways.py" ask --body smith.json --move walk --side e --stand stand --output-dir ask-e
    python "<skill-dir>/scripts/eight_ways.py" read --ask ask-e --painting gen-e/generated.png --stand stand --output-dir walk-e

The first sheet, all sides standing, is the design: face, colours and materials of everything that follows. Look at it for as long as you like and have it painted again until it is right; the user should see it. Then one sheet a side, all with `--stand`; they can be painted at the same time. Each goes through the image route, or an image tool of your own, with the words of `prompt.txt` as they are and the pictures `ask.json` names, in their order, and then through `read --stand stand`.

What `read` does with a painting: it finds the dots, keeps thin lines (a mouth, a seam), and gives every part the tone it has while the figure stands. So that face and buckle do not flicker, the head of every step is the head of the standing figure from that side, and the trunk comes from one step of that sheet. Arms, legs and what hangs loose come from every painting.

Look at every drawing enlarged: both hands, both feet, the face; follow each limb to where it grows. A leg in the wrong place is asked for again, that side alone, with `--wrong` and a sentence on what was wrong and how it has to be. `covers` is how much of the painted outline lies on the plan; where one side has clearly less than the others, look there first.

An eye or a mouth was lost, or the two eyes are unlike: set the dots by hand with `read --repairs repairs.json`. The file is `{"stand_s_0": [...]}`, for every drawing its edits in the words of `pixel_edit.py` (put, erase, recolor, fill, line, move), places counted from 0 in the upper left corner of `drawings/stand_s_0.png`. A face mended in the standing figure is mended in every step. Whenever the standing figure was read again, read the walks again with it too; the paintings stay, no new picture is needed.

## 4. Join and walk about

    python "<skill-dir>/scripts/eight_ways.py" join --drawings stand walk-s walk-se walk-e walk-ne walk-n --output-dir smith/set

The folder holds every frame, a normal map for each (red to the right, green up, blue toward the viewer), `clips.json` for `build_animation_clips.py`, `set.json`, and `index.html`, which carries its pictures in itself and opens without a server (`join` writes it anew): walk about with the arrow keys or by holding a place, switch on the lamp and drag it round the figure. Look at the feet on the checkered ground: they must not slide.

On a map of generate2dmap `top_down.py` one line is enough: `"figures": {"hero": {"set": "smith/set"}}`. The figure then turns on a slant, and somebody who lets go of two keys stops on that slant. With `"speed"` the drawings follow faster or slower, so that the feet still fit the ground.

Other moves are lists of poses in the body's file (`"moves"`). Keep them small and few: a bow, a wave, a tool that is lifted. A fight of a large figure belongs to painted-motion.md.

## 5. What went wrong before

- The body was built by feeling and looked like a toy. Built to the measures of a painted design, the first sheet was right.
- The arms were posed by typed angles, the palms were open and large. In a walk hands are closed or half closed and near the body.
- The belt was painted anew in every drawing and danced. Head and trunk of one side come from one drawing now.
- One sheet came out more yellow than the others. Every part is set back to its standing tone; still compare the sides on one ground.
- A thin smile was gone at reading: colours were taken by the largest area of a square. Thin lines are looked for on their own now; check mouth and eyes all the same.

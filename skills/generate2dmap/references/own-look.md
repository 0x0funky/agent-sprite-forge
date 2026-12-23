# A look of its own

For every scene that is painted: a fight on a stage ([hd2d-battle.md](hd2d-battle.md)), a side-scrolling level ([side-view.md](side-view.md)), a map from above ([top-down.md](top-down.md)). Do this before the first painting of the place.

An image model fills in what nobody said with what it has painted most often, and an agent fills it in with whatever example it read last. Tested once: an agent that had one of our guides gave its place five things nobody had asked for, all of them named in the guide's example, the guide's sentence about style in eight of nine orders, and the guide's light values to the last digit. Its place was good and it was ours. So the tools here write only the technical half of an order, and this page only asks questions. There is nothing on it to copy.

## 1. What only the user can say

What the user has said stands. Whatever of this is still open has to be answered before anything is painted:

| Question | Why it matters |
|---|---|
| Where is it, what is it there for, and what is going on there just now? | what a place is for gives its things; a mood gives only decoration |
| What are the two or three materials everything there is made of? | the strongest mark of a place, stronger than its colours |
| What is found only there? Three things | without them it is any place of its kind |
| When is it, and where does the light come from? What else shines? | time, weather and lamps are the whole second half of the picture |
| Which colours does the user see before them: earth, stone, cloth, the sky if there is one? | what the user names goes into every manner; what nobody names is the manner's (section 2) |
| Who walks there, and by what does everybody recognise them: outline, build, gait, dress, company? | the figure must stand out against that ground. Everybody's first idea is the one who works in the place's trade and carries its ware |
| What must not be there? | goes into `without` and from there into every order. Lanterns, barrels, crates, banners, cobbles, crystals, mushrooms and vines come by themselves: name each of them that your place does not have |

**What is open is drawn by lot, before you ask.** Your first idea is the first idea of everybody with this page. Tested on 2026-12-24, each time with three agents, one short sentence and nobody to ask. Without lots all three built a place of one craft whose hero carries its ware, and two of the three could have been one game. When each of them wrote down twelve whole places and drew one, the three were nothing alike; but four of the twelve stood on all three lists. So the parts are drawn, not the whole:

1. Write four lists of twelve into one file, a line each: `reason` (what such a place is there for), `matter` (the two or three materials everything in it is made of), `today` (what is going on there just now, and who walks through it), `hour` (season, time of day, weather, where the light comes from, and with them the part of the world). The entries of a list differ in kind and not only in name. Take only what you would gladly put before whoever asked: after the lot nothing is sorted out. What the user has said stands in no list; a list the user has settled is left out.
2. `scene_words.py draw --ideas place-ideas.json --output place-drawn.json` takes three places by chance, each with one entry of every list.
3. Make a place of each. How did it come about that this stands here, is built of that, and has this day? Where two entries seem not to fit, it becomes a place nobody has seen: do not smooth that away. The three things that are found only there come out of these entries, not out of your memory of such places. The request wins over every entry: whoever wrote it has to find their own sentence in each of the three.
4. Now ask, in one message: the three places in a few sentences each, with the questions of the table answered in them, so that "the second" is a whole answer. Say that it becomes pixel art, and ask in the same message which such games they love to look at, which colours they see before them and what must not be there. "You decide", or nobody there to answer: the first.
5. What is drawn is drawn. Drawing again until something familiar comes up brings back the first idea.

## 2. Three or four manners, far apart

A manner is how it is drawn, whatever it shows. The user can only choose when there is a choice. Somebody who plays and says "style" means kinds of pixel games they can tell apart at a glance: say in your own words what is seen in those they love.

Here too the first ideas are everybody's: in the same test five of the twelve manners stood on all three lists, all of them borrowed from other crafts, and none was a manner of pixel art itself. So write two lists of six or more, a line each: `pixels` (manners of pixel art itself: how many colours, what an edge is, how a round thing is shaded, how large the even areas are, how full it is) and `hand` (manners that come from another craft). Every one is a manner in which you would gladly make the whole game. `draw --count 2` takes two of each (that it prints them in pairs means nothing). If two of these four can hardly be told apart, leave one of them out. Write each out in two to five sentences:

| Axis | What to decide |
|---|---|
| Where a thing ends | At a line, at a change of tone, at a gap? A line: whose colour, how thick, does it swell, does it break off? |
| Tones | How many has one material, and what lies between two of them? Marks instead of tones: which, and which way do they run? |
| Fullness | Where is the picture calm and where crowded? Where do small things gather, and where is there none? (Ask where, not how much: two painters who read "more than half stays empty" left the right half of the picture blank.) |
| Shape | Are things taller or broader than in life, their corners sharp, round, crooked? (The hero's own build belongs into `place`, and it wins.) |
| Colours | Which, how many in all, how near to each other? How dark is the darkest, how light the lightest? |
| Roundness | How is it shown that a thing has a side towards the light: by a tone, a line, a colour, not at all? |
| Where it comes from | From pixel art itself, or which hand, which tool, and what can that tool not do? |

- Any two of your manners differ on at least four of these.
- **`place` says what is there, `manners` how it is drawn.** The picture is only five heroes high and seven or eight wide (the order says seven high, because painters draw people larger than they are told): one building, one thing that is found only here, enough ground or shore to see what place it is, the way, the hero, at most two other people, and the hour. (In the test every picture had to hold more, and in every one the doors came out too low for the hero.) Say what is there, not where each thing stands, nor how high it is: the order says how high people and doors are. Name materials, not colours: a colour in `place` is the same in all the pictures, and nobody sees what a manner would have done.
- **What the orders add.** Each ends with "no letters, no writing": what is to be read there becomes a mark or a thing. A view from above shows no sky: say the hour by what it does to ground, water and walls, not by the sun or the moon. Read one finished order before you send them all.
- **How the hero is told from everything else at once** is a matter of the manner: lighter or darker than all the ground, an outline that only figures have, a colour that nothing else has?
- **A manner needs a ground colour.** Single things are painted later on flat magenta, green or blue (section 4). `manners` says which of the three each manner leaves free, and warns when none is left.
- **The words of the manner go into every later order**, also into the one for bare ground. Read each sentence once about a field of gravel and once about a face; where it makes something else of one of them, change it. It names no thing of this one picture.
- **The finest mark is one cell (in your words: one square), and a face is five to ten cells wide.** Grain, stitches and strokes need two cells and a gap as wide; a manner that lives from finer ones turns into speckles. Say what the tool leaves behind at this size, not what it works on: who reads "paper" paints paper.
- **No manner that consists of light.** Every part of the scene is painted later in even light and without shadows, and the game makes the sun, the shade on the ground and the lamps itself. The hour may be seen in this one picture; but one that lives from long shadows or spots of sun is the one everybody likes best and the one that cannot be built.
- Answer in words of your own. The words of these tables are questions: found in an order, they are nobody's answer.
- Describe what is seen (edges, tones, sizes, colours). Words of praise change nothing, and the name of a game, a studio, an artist or somebody else's character does not belong in an order.
- One place for all of them, a small one of THIS game with its hero in it. Only the manner may differ, otherwise the user chooses the place.

```
python "<skill-dir>/scripts/scene_words.py" manners --plan look.json --output-dir look
python "<skill-dir>/scripts/scene_words.py" lay --hero 204 --picture NAME=look/NAME/generated.png --picture ... --output look/side_by_side.png
```

`look.json` is `{"view": "side" | "stage" | "above", "place": "...", "manners": {"NAME": "...", ...}, "without": "..."}`. Every entry of `look/todo.json` is one call of generate2dmedia `route_media.py image`; start all of them at the same time, four take about as long as one (40 to 110 seconds). `lay --hero` draws a bar beside every picture, as high as the hero will be in the game (`heroPx` in `todo.json`); `--wide 768` lays them at half size.

**Look at them before the user does.** From the chosen picture only the edges, the tones, the colours and the way of drawing go on into later orders; camera, sizes and places come from the plan. So:

- *Painted again* (a new file with this one manner, the picture in `like`, a new folder): something from `without` is in it; it has a sky in a view from above; the light has become its subject; it has no squares at all.
- *Not painted again:* a crooked house, a way that gets narrower, a low door, a hero up to half as high again as the bar. Tell the user that the hero will be smaller in the game.
- At half size hero and way must still be found at once. A manner in which they are not is not shown.
- What came by itself (section 6, question 1) goes along into every later order: put it into `without` now.

Let the user choose or mix ("the edges of the second, the colours of the fourth"). With nobody there: the first one drawn from `pixels`, if it has passed; then the first from `hand`, then the others. For a mix or a correction write one manner that says what changes and name the chosen pictures in `like`; build only on that new picture. What was chosen is the `manner` of every later order (`words`, `picture`, `without`): the words for what must be so, the picture for all that words cannot say.

## 3. What a painting shows

`scene_words.py ask` turns a list of paintings into orders and refuses what is left empty. What you write into `shows` decides whether the place is somebody's:

- Begin with the largest shape and what the thing is for; then its materials, its parts with their number and place, then what has happened to it: mended, worn, overgrown, half finished.
- Every painting has something that belongs to this place alone (section 1). Two buildings differ in outline, not only in colour: high and low, closed and open, round and straight, whole and broken.
- Things that can be counted and drawn. Words for a feeling are read as an order for the usual decoration.
- What shines goes into `shines` and nowhere else.
- When a painting must match others, name them in `like`: at most two, the most alike. Then read the answer against them: a material that has changed its colour is painted again, not repaired.

## 4. The ground colour

Single things are painted on one flat colour that is taken away again. Take the one your world does not use, for every painting anew: magenta takes pink and violet with it, green takes leaves and moss, blue takes water and dusk. The tools warn when your own words, or those of the manner, name a colour the ground would eat. In a map from above pure blue is kept for the water of the plan.

## 5. Light and colours of the finished scene

The tools start in plain white daylight without tint, fog or darkened corners; a painting shows about the colours it was painted in. Everything beyond that is yours. Do not take numbers from an example: look at the picture the user chose. What colour has the sky's light on a level surface, what colour the sun or the lamp, how dark is the darkest place, does the distance get lighter or darker, warmer or colder? A picture without sun and shade leaves that open: then the hour that was chosen says it. Set those, take a picture of the scene, lay it beside the chosen one, correct. Two or three rounds are enough.

## 6. Is it a place of its own?

Lay the finished overview beside the chosen picture of the manner, small, and answer honestly:

1. Name the five things one sees first. Which of them did the user ask for? What nobody asked for is a habit: of the painter (section 1, last question) or yours. Of six test worlds five had a hero with a big thing of the place's trade on the back or round the shoulder, four lived from one craft, and three set one red or orange thing before calm colours. Take it out, or make it a thing of this place.
2. If you had made two games with these tools, would a stranger take them for the same one? Lay them side by side.
3. Cover the figures. Does the place still say where it is?
4. Did a word, a colour or a number come from a guide? Then it is not decided yet.

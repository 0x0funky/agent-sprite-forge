# Suggested prompts

[README](../README.md) · English | [繁體中文](./zh-TW/prompts.md) | [简体中文](./zh-CN/prompts.md)

## Games to play

Fill in your own world; the agent asks for what is missing and shows you three or four ways to draw it before anything is built.

```text
Use $generate2dmap to make an HD-2D boss battle I can play in the browser: [who] against [what], in [where and when]. [Which parts of it] can break off, and then it fights in another way. First show me four manners to choose from.
```

```text
Use $generate2dmap to make a side-scrolling level with real depth that I can run through in the browser: [a place, and what people there live from], [season, hour, weather]. The hero is [who, and what everybody recognises them by].
```

```text
Use $generate2dmap to make a living map from above that I can walk through in the browser: [a place], [when], made of [two or three materials]. Only there one finds [three things]. No [what you have seen too often].
```

```text
Use $video2dsprite and $generate2dsprite on my strike: find the frames the video model tore and have only those painted again.
```

## Painted moves, turning things, eight directions

```text
Use $generate2dsprite on my finished sprite hero.png and let the image model design an attack from key drawings, no video clip: [what happens, from the wind-up to the way back to standing, and what each hand does]. Show me the six key drawings before you go on.
```

```text
Use $generate2dsprite to give my finished sprite hero.png an idle in which the whole body breathes, no video clip: [its temper, what it carries, one small thing it does now and then]. First measure how much of the idle it has now moves. Then show me old and new side by side at the size of the game.
```

```text
Use $generate2dsprite to make [two or three things] that turn, take light and break, in the manner of style.png, as my game sees them from above at a slant. Give me the page where I can turn them and move the lamp.
```

```text
Use $generate2dsprite to make [who, and what one sees of them from behind] for a map seen from above, about [50] pixels tall, standing and walking in eight directions. Show me the design from the front, the side and the back first.
```

## A character, start to finish

```text
Use $generate2dsprite to make a master still of a fox ranger for a 2D platformer: orange fur, teal tunic, brown boots, side view facing right. Show me three takes.
```

```text
Use $video2dsprite to turn the approved fox master into idle, run, attack and hurt, pixel finish in 48x64 cells at 80 ms, and export it for Godot and Aseprite.
```

```text
Use $generate2dsprite and $video2dsprite with the hibit finish: a fox mage master as flat lineless art, then idle, walk, cast and hurt at 80 px, and a falling-star cast FX in her palette (pixelfx if I have it, else the image route).
```

```text
Use $generate2dsprite with the pixel-looks route: ref.png is a sprite whose look I like. Make my own swordsman as a 1x sprite in that look, then a mage and a skeleton knight beside him, and use $video2dsprite for idle, walk and attack sets on the same pixel grid.
```

## Sprites and FX

```text
Use $generate2dsprite to create a wizard spell bundle with cast, projectile and impact sprites.
```

```text
Use $video2dsprite with my existing side-view hero PNG as the master. Make a run loop and an attack, and report the routes and QC numbers.
```

## Maps

```text
Use $generate2dmap to create a small top-down village with a pond, roads to three exits, collision and a walkable HTML preview, then export it to Tiled.
```

```text
Use $generate2dmap to create an HD-2D battle plate for a harbour at night with lantern lights and moving water.
```

## Chinese genre templates

For Chinese-capable models, or as a starting point for the agent: the template library has 30 fill-in prompts across xianxia, wuxia, guofeng, sanguo, zhiguai, cyber-guochao, tianyuan and idle-card games — frame sheets (including 12 xianxia/wuxia action sheets), master stills, maps, portraits and a video brief. `python "<skill-dir>/scripts/zh_templates.py" list --genre 修仙 --use sheet`, then `render <id> --set subject=… --set action=…`. Guide (Chinese): [zh-prompt-templates.md](../skills/generate2dsprite/references/zh-prompt-templates.md); data: [zh-templates.json](../skills/generate2dsprite/references/zh-templates.json); CLI: [zh_templates.py](../skills/generate2dsprite/scripts/zh_templates.py). It only writes prompt text — copy the result into the generation step.

<details>
<summary>Whole-game prompts used for the showcase prototypes</summary>

```text
use $generate2dsprite to create a 2D side-scrolling action game. It should include attack mechanics, map elements, and all the essential features. I would like you to design it, and all the necessary assets should be created using this skill. It needs to be an actually playable game, with a cyberpunk story setting.
```

```text
Use $generate2dsprite to create a 2D monster-collecting RPG. You only need to build one scene for now. It must include a starter monster selection mechanic, a battle screen, and all basic gameplay functions. I would like you to design all the elements and the story, and you can also decide which game engine to use. Use this skill to create any assets you need. The story should be set in the Sengoku period.
```

</details>

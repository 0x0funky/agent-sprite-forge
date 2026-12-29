# 建议 prompt

[README](../../README.zh-CN.md) · [English](../prompts.md) | [繁體中文](../zh-TW/prompts.md) | 简体中文

## 可以玩的游戏

把方括号换成你自己的世界；缺什么 agent 会问，动工前会先给你看三、四种画法。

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

## 画出来的动作、会转的东西、八个方向

```text
Use $generate2dsprite on my finished sprite hero.png and let the image model design an attack from key drawings, no video clip: [what happens, from the wind-up to the way back to standing, and what each hand does]. Show me the six key drawings before you go on.
```

```text
Use $generate2dsprite to make [two or three things] that turn, take light and break, in the manner of style.png, as my game sees them from above at a slant. Give me the page where I can turn them and move the lamp.
```

```text
Use $generate2dsprite to make [who, and what one sees of them from behind] for a map seen from above, about [50] pixels tall, standing and walking in eight directions. Show me the design from the front, the side and the back first.
```

## 一个角色，从头到尾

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

## Sprite 与特效

```text
Use $generate2dsprite to create a wizard spell bundle with cast, projectile and impact sprites.
```

```text
Use $video2dsprite with my existing side-view hero PNG as the master. Make a run loop and an attack, and report the routes and QC numbers.
```

## 地图

```text
Use $generate2dmap to create a small top-down village with a pond, roads to three exits, collision and a walkable HTML preview, then export it to Tiled.
```

```text
Use $generate2dmap to create an HD-2D battle plate for a harbour at night with lantern lights and moving water.
```

## 中文题材模板

修仙、武侠与国风题材的填空式模板。prompt 保持英文（与项目其它语言页面一致，生图模型对英文理解最稳），方括号里的中文提示告诉你该填什么。

修仙 · 定稿图：

```text
Use $generate2dsprite to make a master still of a xianxia cultivator for a 2D side-scrolling action game: [门派与道袍配色], [随身法器], side view facing right. Show me three takes.
```

修仙 · 御剑术攻击（不用视频，让生图模型设计关键画）：

```text
Use $generate2dsprite on my finished sprite cultivator.png and let the image model design a flying-sword attack from key drawings, no video clip: [法器出鞘、绕身一周、激射而出，双手如何结印引导]. Show me the six key drawings before you go on.
```

修仙 · 渡劫特效包：

```text
Use $generate2dsprite to create a heavenly-tribulation FX bundle: brewing storm clouds, a striking lightning bolt and the dissolving afterglow, in the palette of [style.png].
```

修仙 · 洞府活地图：

```text
Use $generate2dmap to make a living map from above that I can walk through in the browser: [山腰洞府，带竹林与药圃], [时辰：清晨，有雾], made of [stone, water and bamboo]. Only there one finds [一只仙鹤、一块古碑、一个采药童子].
```

武侠 · 水墨剑客定稿图：

```text
Use $generate2dsprite to make a master still of a wandering swordsman in ink-wash painting style for a 2D wuxia game: [斗笠、旧披风等外形特征], [那把他从不轻易出鞘的刀], side view facing right. Show me three takes.
```

武侠 · 客栈夜战场景：

```text
Use $generate2dmap to make an HD-2D battle plate for a roadside tavern at night: [灯笼光、酒坛、长柜台], rain outside the door. [哪些物件] can break off, and then the fight changes.
```

国风 · 敦煌飞天定稿图：

```text
Use $generate2dsprite to make a master still of a Dunhuang flying apsara for a 2D action game: [石青、石绿、朱砂的矿物颜料配色], [飘带舞动的姿态], front view. Show me three takes.
```

国风 · 山海经异兽八方向：

```text
Use $generate2dsprite to make [一只山海经异兽，从背后看能认出什么] for a map seen from above, about [50] pixels tall, standing and walking in eight directions. Show me the design from the front, the side and the back first.
```

国风 · 轻功小人八方向：

```text
Use $generate2dsprite to make [一个练轻功的少年，背影特征：发带与包袱] for a map seen from above, about [50] pixels tall, standing and walking in eight directions. Show me the design from the front, the side and the back first.
```

上面是"对 agent 说"的英文 prompt；如果要直接粘贴给中文图像/视频模型的中文提示词，用国风游戏中文提示词模板库（30 个模板：修仙/仙侠、武侠/江湖、国风/古风、三国、志怪/山海、赛博国潮、田园/经营、放置卡牌，含 12 个修仙/武侠动作帧表）：[使用说明](../../skills/generate2dsprite/references/zh-prompt-templates.md) · [zh_templates.py](../../skills/generate2dsprite/scripts/zh_templates.py) 命令行（`genres` / `list` / `show` / `render`）。它只产出提示词文本，需手动复制到生成步骤。

<details>
<summary>Showcase 原型用过的整游戏 prompt</summary>

```text
use $generate2dsprite to create a 2D side-scrolling action game. It should include attack mechanics, map elements, and all the essential features. I would like you to design it, and all the necessary assets should be created using this skill. It needs to be an actually playable game, with a cyberpunk story setting.
```

```text
Use $generate2dsprite to create a 2D monster-collecting RPG. You only need to build one scene for now. It must include a starter monster selection mechanic, a battle screen, and all basic gameplay functions. I would like you to design all the elements and the story, and you can also decide which game engine to use. Use this skill to create any assets you need. The story should be set in the Sengoku period.
```

</details>

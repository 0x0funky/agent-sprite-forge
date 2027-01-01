# Games and pieces from earlier releases

[README](../README.md) · English | [繁體中文](./zh-TW/showcase.md)

Original games and characters, assembled with Codex and the skills in earlier releases. They show the full loop: generated assets, structured scene data and playable prototype wiring.

<table>
  <tr>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/summon-survivors-game-preview1.png" alt="Summon Survivors Unity WebGL gameplay" width="420" />
      <br />
      <strong>Summon Survivors — Unity WebGL</strong>
      <br />
      Generated map art, hero sheets, summons, evolutions, enemies, bosses, pickups, HUD, FX, level-up choices and a WebGL build.
      <br />
      <a href="https://summon-survivors.vercel.app/">Play build</a> · <a href="https://drive.google.com/file/d/1TL7qRX95przTToZILVQ1EFwEXm3flB6t/view?usp=sharing">Build conversation</a>
    </td>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/kingdomrush-forest-pass.png" alt="Forest Pass Defense Godot tower-defense map" width="420" />
      <br />
      <strong>Forest Pass Defense — Godot tower defense</strong>
      <br />
      A Godot 4 prototype with map, separated props, tower slots, towers, enemy sheets, boss and flying enemies, waves, HUD, build/upgrade/sell flow, projectiles and targeting rules.
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/godot-editor.png" alt="Generate2DMap Godot editor scene" width="420" />
      <br />
      <strong>Editable RPG map — Godot TileMap</strong>
      <br />
      An image-generated tileset and prop sheet wired into editable <code>TileMapLayer</code>, <code>Sprite2D</code> props, encounter grass <code>Area2D</code>, <code>StaticBody2D</code> collision, exits, metadata and a debug player and camera.
    </td>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/neon-breach.png" alt="Neon Breach cyberpunk side-scroller" width="420" />
      <br />
      <strong>Neon Breach — cyberpunk side-scroller</strong>
      <br />
      A playable side-scroller prototype built around generated character, attack, map and gameplay assets.
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/pokemonlike2.png" alt="Sengoku Era JavaScript RPG starter selection" width="420" />
      <br />
      <strong>Sengoku Era — JavaScript monster RPG</strong>
      <br />
      A browser RPG prototype with generated characters, starter selection, map flow and battle UI.
      <br />
      <a href="https://sengoku-era.vercel.app/">Play build</a>
    </td>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/pokemonlike.png" alt="Sengoku Era JavaScript RPG battle scene" width="420" />
      <br />
      <strong>Starter selection and battle loop</strong>
      <br />
      A compact JavaScript game built from sprite, monster, battle and map assets made with the skills.
    </td>
  </tr>
</table>

<details>
<summary>More Godot tower-defense output</summary>

<table>
  <tr>
    <td align="center" width="40%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/kingdomrush-enemy-roster.png" alt="Forest Pass Defense enemy roster" width="320" />
      <br />
      <strong>Enemy roster, including flyer and boss units</strong>
    </td>
    <td align="center" width="30%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/kingdomrush-tower-icons.png" alt="Forest Pass Defense tower icons" width="260" />
      <br />
      <strong>Tower lineup</strong>
    </td>
    <td align="center" width="30%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/kingdomrush-hud-icons.png" alt="Forest Pass Defense HUD icons" width="260" />
      <br />
      <strong>HUD and gameplay icons</strong>
    </td>
  </tr>
</table>

- `scenes/ForestPass.tscn` with base map, separated props, enemy paths, tower slots and HUD nodes.
- Six tower families with generated tower art and upgrade stages.
- Animated enemy sheets for ground units, flying units and boss encounters.
- Wave, difficulty, tower catalog, collision, route and tower-slot metadata.
- Runtime build, upgrade, sell, projectile and targeting behaviour connected in Godot.

</details>

<details>
<summary>More Unity survivors-like output</summary>

<table>
  <tr>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/summon-survivors-game-preview1.png" alt="Summon Survivors Unity WebGL gameplay with summons, enemies, pickups, HUD and objective" width="420" />
      <br />
      <strong>Summons, enemies, pickups, HUD and objective flow</strong>
    </td>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/summon-survivors-game-preview2-levelup.png" alt="Summon Survivors Unity WebGL level-up menu" width="420" />
      <br />
      <strong>Level-up choices: summon unlocks, training, stats and recovery</strong>
    </td>
  </tr>
</table>

- `Assets/Survivors/Scenes/SummonSurvivors.unity` as the playable scene.
- `SurvivorContentDatabase.asset` connecting generated hero, summon, enemy, pickup, HUD and FX sprites.
- Starter summon selection, survival objective, XP and coin pickups, level-up choices, summon training and evolution flow.
- Enemy spawning pressure, boss timing, projectile attacks, area damage, health bars and score tracking.
- WebGL build output under `Builds/WebGL` with Vercel deployment config.

</details>

<details>
<summary>Godot editable TileMap: the meadow layers</summary>

<table>
  <tr>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/godot-meadow-layered-preview.png" alt="Godot meadow layered RPG map preview" width="360" />
      <br />
      <strong>Layered map preview</strong>
    </td>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/godot-meadow-debug-preview.png" alt="Godot meadow debug preview with collision and zones" width="360" />
      <br />
      <strong>Collision and zone debug overlay</strong>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/godot-meadow-tileset.png" alt="Image-generated Godot meadow tileset atlas" width="360" />
      <br />
      <strong>Image-generated tileset atlas</strong>
    </td>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/godot-meadow-prop-pack.png" alt="Image-generated 3x3 meadow prop pack" width="360" />
      <br />
      <strong>3x3 generated prop pack</strong>
    </td>
  </tr>
</table>

</details>

## FX and sheet sprites

Sheets stay the route for FX, icons and props: casts, projectiles and impacts come from `$generate2dsprite` sheets.

<table>
  <tr>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/cast.gif" alt="Fire mage cast animation" width="150" />
      <br />
      <strong>Spell cast</strong>
    </td>
    <td align="center" width="50%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/projectile.gif" alt="Fire mage projectile animation" width="150" />
      <br />
      <strong>Projectile</strong>
    </td>
  </tr>
</table>

<details>
<summary>Earlier character output (0.3): four-direction walk sheets and the Ryo video case study</summary>

Characters were cut from image-generated sheets before 0.4; 0.4 animates them from one master still instead.

<table>
  <tr>
    <td align="center" width="25%"><img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/down.gif" alt="Samurai walking down" width="132" /><br /><strong>Down</strong></td>
    <td align="center" width="25%"><img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/left.gif" alt="Samurai walking left" width="132" /><br /><strong>Left</strong></td>
    <td align="center" width="25%"><img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/right.gif" alt="Samurai walking right" width="132" /><br /><strong>Right</strong></td>
    <td align="center" width="25%"><img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/up.gif" alt="Samurai walking up" width="132" /><br /><strong>Up</strong></td>
  </tr>
</table>

The 0.3 video pipeline on Ryo (base still → 6 s image-to-video → chroma key → 16-frame strip); the 0.4 keyer's numbers on this clip are in the [CHANGELOG](../CHANGELOG.md).

| Base still | Motion (image-to-video) | Sprite result (16 frames) |
| --- | --- | --- |
| <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/video2dsprite-ryo/base.png" alt="Ryo base still on magenta" width="200" /> | <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/video2dsprite-ryo/run-6s-preview.gif" alt="Ryo 6 s run video preview" width="220" /><br />[Download MP4](https://github.com/0x0funky/agent-sprite-forge/blob/media/src/video2dsprite-ryo/run-6s.mp4) | <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/video2dsprite-ryo/preview-16.gif" alt="Ryo 16-frame run loop" width="150" /> |

<p align="center">
  <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/video2dsprite-ryo/strip-16.png" alt="Ryo 16-frame run strip" width="720" />
  <br />
  Short skill intro (MP4): <a href="https://github.com/0x0funky/agent-sprite-forge/blob/media/src/video2dsprite-ryo/intro.mp4">intro.mp4</a>
</p>

</details>

## Code art: the last-resort fallback

When no image route exists, or when you ask for code-drawn art, `codeart2d` draws it from a spec with no image model and no quota, and says so. These are rendered from [`skills/codeart2d/examples`](../skills/codeart2d/examples).

<table>
  <tr>
    <td align="center" width="25%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/codeart/hero-walk.gif" alt="Code-drawn pixel hero walk cycle" width="160" />
      <br />
      <sub><code>rig_animate.py</code>: FK/IK walk with planted feet</sub>
    </td>
    <td align="center" width="45%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/codeart/fx-set.gif" alt="Code-drawn slash, impact ring, dust and projectile FX" width="360" />
      <br />
      <sub><code>fx_build.py</code>: slash, impact, dust and projectile with hit events</sub>
    </td>
    <td align="center" width="30%">
      <img src="https://raw.githubusercontent.com/0x0funky/agent-sprite-forge/media/src/codeart/meadow-layout.png" alt="Code-made top-down meadow map with roads, a pond, houses and trees" width="260" />
      <br />
      <sub><code>autotile_build.py</code> + <code>layout_build.py</code>: seam-proven tiles, every exit reachable</sub>
    </td>
  </tr>
</table>

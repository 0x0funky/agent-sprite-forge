---
name: generate2dsprite
description: Make game-ready 2D characters, creatures, bosses with parts that break off, props, icons and FX as master stills, sprite sheets or animation clips; things that turn and break; small figures in eight directions. Generate the art (image generation is the default, through generate2dmedia route_media.py - the API when a key is configured, else the local Codex, Antigravity or Grok CLI); approve one master still per character; then key, slice, register, scale, palette, QA and export frames for a game engine (Aseprite JSON, Godot SpriteFrames or Sprite3D). HD finish by default, pixel finish on request. Character animation is one image-to-video clip per action (video2dsprite), or key drawings by the image model without a clip; sheets are for FX, icons and props. Use for sprites, masters, sheets and packaging frames from any source. Not for maps, tiles or backgrounds (generate2dmap), video clips (video2dsprite), code-drawn art (codeart2d, only on request) or calling an image or video API by itself (generate2dmedia).
---

# Generate 2D Sprite

Make the smallest asset bundle the game needs, at its real display size, camera and style.
Game logic (collision, damage, timing) stays independent of the art.

## Use when

- A character, creature, prop, item, icon or FX is needed as a master still, a sheet or clips.
- Frames already exist (generated, painted, code-drawn) and need clips, palettes or an engine export.

## Do not use when

- Maps, tiles, terrain, parallax or scene plates: [generate2dmap](../generate2dmap/SKILL.md).
- Animating a character by clips: approve one master here, then [video2dsprite](../video2dsprite/SKILL.md) makes one clip per action ([video-handoff.md](references/video-handoff.md)). A finished pixel sprite also moves here, without a clip ([painted-motion.md](references/painted-motion.md)).
- Code-drawn art the user asked for: [codeart2d](../codeart2d/SKILL.md). Only an API or CLI call: [generate2dmedia](../generate2dmedia/SKILL.md).

## Capability check (once per session)

Run `python "<skill-dir>/../generate2dmedia/scripts/forge_doctor.py" --host-tools <tools> --save <output>/doctor.json`, where `<tools>` lists the media tools in your own tool list (`image_gen`, `image_edit`, `image_to_video`) or `none`. Its `ROUTES` block shows which API keys are configured (yes or no), the local readiness and the resolved order. If `encoding.stdout` fails, set `PYTHONUTF8=1`.

## Art source

Image generation is the default art source for characters, creatures, props, icons and FX. Record it as `art_source` (`api`, `host_image`, `existing`, or `code` only on request) and name the route in your reply. A route the user names explicitly wins.

1. **API**, when a key is configured: OpenAI (`OPENAI_API_KEY`), Google Gemini (`GEMINI_API_KEY`), xAI (`XAI_API_KEY`), BytePlus Seedream (`ARK_API_KEY`) or fal.ai (`FAL_KEY`), in the environment or the user config file ([route-media.md](../generate2dmedia/references/route-media.md)). The configured key is the owner's consent, so there is no per-call question.
2. **Local**: your own image tool (Codex `image_gen`, Grok's native tool) when you have one, otherwise the user's signed-in Codex CLI, then Antigravity CLI, then Grok CLI.
3. **codeart2d** only when the user explicitly asks for code-drawn art, or when `route_media.py` prints `no-route` (exit 3). Then say "code-drawn, no image model".

Hibit FX are the one exception: `fx_pixelfx.py check` sends them to pixelfx when the user has it installed (route A, third-party code-drawn FX, credited and disclosed), else to the image route (route B). See [hibit.md](references/hibit.md#4-fx-route-a-pixelfx-or-route-b-image-route).

Every image that your own image tool does not paint goes through one command: `python "<skill-dir>/../generate2dmedia/scripts/route_media.py" image --prompt-file <txt> --reference <png> --size 1024x1024 --out-dir <new>`. It picks the route in that order and prints one JSON line with `route`, `artifact`, `sha256` and `estimateUsd`; `resolve --kind image` says which route would run. Existing art the user supplies is always welcome. Never claim a generation that did not happen; keep the prompt and contract and report a missing capability.

- **Finish:** HD is the default: full colour, clean alpha, one registration and a premultiplied area downscale to the game height. The pixel finish (one shared palette, binary alpha, no dither) is an option when the user asks for pixel art; the hibit finish (flat lineless art from the model, then one character palette, a majority-vote downscale and an outline colour taken from the image) when they want the hi-bit look ([hibit.md](references/hibit.md)). For characters wanted as pixel art these finishes make the ruler of a pixel look (next point); as they are, they serve props, icons, FX and maps, and a character too large for a pixel look. Never prompt an image model for a logical pixel grid of your own; the pixel look comes from the finish, or from the tools that lay the squares under the painting and read them back (`pixel_look.py`, `painted_motion.py`, `eight_ways.py`, `solid_forms.py`): send their orders as they are.
- **Pixel characters (pixel looks):** when the user wants the characters themselves as pixel art (pixel or hi-bit), `pixel_look.py` makes a real 1x master, and every pose, view and further character from it on its lattice so the build cannot change; video2dsprite `pixel_motion.py` makes the motion ([pixel-looks.md](references/pixel-looks.md)). Two ways in. **By size** (the default): `ask-redraw` and `redraw`: the approved master still is brought down to the planned height by the hibit finish (the hi-bit look, default) or the pixel finish (`--ruler pixel`, bolder pixel art), and an image model redraws that ruler cleanly beside it, so the height is the planned one and the design the accepted one. **By reference**, when the user gives a sprite or a style picture whose manner is to be followed: `ask-master` and `master` (the look comes from that picture, never from words; the size is what the picture had). Here a model is asked for pixels (as for pixel map props, generate2dmap [prop-pack-contract.md](../generate2dmap/references/prop-pack-contract.md#pixel-props-drawn-on-a-grid-and-read-back)), because the grid it draws is then measured and followed, never trusted. One 1536x1024 picture holds the ruler and the redraw: about 110 to 140 rows for a usual build, about 100 for a very wide one (`ask-redraw` lowers a ruler that does not fit and says so); a larger character takes the hibit finish.
- **Characters:** approve one master still per character, then animate it with video2dsprite: one image-to-video clip per action, all from that master (`sprite_set.py`). Keep every action's body height from the master's rest pose.
- **Pixel figures without a clip:** from the finished sprite and one sentence a drawing the image model paints the key drawings of a move and what lies between them (`painted_motion.py`, [painted-motion.md](references/painted-motion.md)). Take this way when there is no video model, when hands and weapons must not change, or on four legs; not when Grok is the only painter, then take a clip. With a painter and a video model both at hand, a hero's move can take its movement from a clip and every drawing from the painter (section 7 there). All of them end in the same kind of set, so one character can have moves of every kind.
- **The idle of a pixel hero, partner or boss:** the painter draws a breath in which the whole body takes part, `living_idle.py` lays the finished head and feet on it (or carries every stone of a stiff figure) and lets scarf, tail or flames follow later ([living-idle.md](references/living-idle.md)). Four to eight pictures. Small figures and crowds keep `pixel_motion.py breath`, which costs none.
- **Small figures seen from above in up to eight directions** (`eight_ways.py`, [eight-directions.md](references/eight-directions.md)) and **things that turn, are lit from any side or break** (`solid_forms.py`, [turning-things.md](references/turning-things.md)): a plain form built by code, painted by the image model. They look more solid than a drawing: show one beside the game's other art before you make more.
- **Plain sheets** are for FX, icons and props (and frames the user supplies), not for character animation.

## Master still (every character animation starts here)

One approved master still per character, then one image-to-video clip per action from it ([video2dsprite](../video2dsprite/SKILL.md)), or its pixel sprite and [painted-motion.md](references/painted-motion.md). Wording: [prompt-rules.md](references/prompt-rules.md); commands, framing and `master.json`: [master-still.md](references/master-still.md).

1. Spec (`--spec <json>` and/or flags): `--name`, `--subject`, `--identity` (long and precise), `--facing left|right|front|back`, `--class hero|mob|boss|prop`, `--finish hd|pixel|hibit` (HD default; pixel or hibit only when asked; hibit makes the still flat and lineless, the best source of a pixel character's ruler), `--identity-ref` (FIRST image, copied exactly), `--style-ref` (SECOND, optional and left out by default: an approved peer sprite a new character must match, style and framing only; a character's own concept crop as `--identity-ref` already carries a game's look), `--key` (default `#FF00FF`; green or blue for purple and pink designs).
2. Generate: `python "<skill-dir>/scripts/master_still.py" generate --spec <json> --takes 3 --output-dir <new>`. Each take goes through generate2dmedia `route_media.py` (API key first, then the local daemon); `takes.png` shows them side by side. Exit 3 means no route: say so; codeart2d is the fallback ("code-drawn, no image model"). With the host's own image tool: run `master_still.py prompt` and attach the listed references in that order.
3. Choose by looking: identity, facing, nothing touching an edge, no text.
4. Fix a near-miss by edit, never by re-roll: `master_still.py edit --run <dir> --take N --change "<one change>" --output-dir <new>` (or `--master <dir>`).
5. Approve: `master_still.py approve --run <dir> --take N --output-dir <new>` (a still from elsewhere: `--still <png> --route <what made it>`). It keys the still, crops it with a 6 px margin, LANCZOS-scales it to the class framing on 1024x1024 (hero 788 px tall, top margin 138 px) and writes `master.png` (opaque, pure key), `master_rgba.png` and `master.json` (`generate2dsprite.master.v1`).
6. Motion steps read `master.json` (`identity_recap`, `facing`, `finish`, `class`, `framing`, `key`, `files`, `transform`, `route`) and never re-measure the still; every clip prompt starts with "The same <identity_recap>".

Report the route from `master.json` `route`. A `FORGE_ROUTE_MEDIA_FAKE` warning means the image is not a real generation.

## Host notes

- **Codex:** `image_gen` is your own image tool; with no configured key use it and look at results with `view_image`. An image this session made that is not in the project: `python "<skill-dir>/../generate2dmedia/scripts/cli_media.py" adopt --codex-thread <thread-id> --output-dir <new>`, then process `generated.png`. codeart2d and generate2dmedia are explicit-only: open their SKILL.md when this one routes there.
- **Claude Code:** no built-in image generator: `route_media.py` takes the API or the local CLIs. Look at every PNG you make with Read; run tools with Bash; `<skill-dir>` is `${CLAUDE_SKILL_DIR}`.
- **Grok:** its native image and video tools are your own tools; use their real schema. A move comes from its video tool, one clip an action, also for pixel figures ([pixel-looks.md](references/pixel-looks.md) section 5), not from painted key poses.

## Commands

Run each tool as one line from the user's project root: `python "<skill-dir>/scripts/<tool>.py" ...`. `<skill-dir>` is this skill's folder; sibling skills sit beside it (`<skill-dir>/../video2dsprite`). Keep inputs and outputs inside the project. Every tool writes a new `--output-dir`: it refuses an existing one, stages beside it and publishes only after its checks (`--strict-qc` / `--strict` publish nothing on failure). Success prints one JSON line; errors print `error: ...` and exit 1 (nothing usable is published); usage errors exit 2; a result published for inspection with QA status `fail` exits 4. `master_still.py generate` and `edit` exit 4 when every take failed (the run folder is kept for diagnosis) and take `--progress-file <jsonl>` (or `FORGE_PROGRESS_FILE`): one JSON line per stage for a host, never on stdout. Needs Python 3.10+, numpy and Pillow (scipy recommended). `--help` lists every flag. A host lists everything the skills made under a folder with `python "<skill-dir>/scripts/forge_index.py" scan <dir>` (one `forge.asset_index.v1` JSON line: masters, sprite sets (each action's chosen and accepted take, and the package and review status of the chosen take only), FX, plates, maps; `references/schemas/host.schema.json`).

## Plan the asset

Record identity and reference, camera and facing, style, game display size, finish (HD by default, pixel on request; pixel characters by a pixel look, each at its planned height: the game's display height times the share of the screen the character takes), action list and phases, loop or one-shot, motion envelope, shared root and output format. Keep one accepted master and one source-to-display scale per character; mobs are no taller than the hero unless planned. A grid is not smoothness: pose spacing, timing, the loop seam and ground contact matter more. Poses, NEAR/FAR legs and timing: [animation-planning.md](references/animation-planning.md).

- Alpha: `native_alpha` keeps real transparency (a painted checkerboard is not alpha); `chroma_key` uses flat magenta only when the subject has none; `opaque` keeps whole images (`assemble_frames.py`).
- Sampling: `lanczos` or a premultiplied area resize for generated art; `nearest` only for a verified pixel grid. A high-resolution pixel-like painting is not clean 32 px art.
- A shared root is not a per-frame alpha-bbox bottom: keep intentional flight, jumps, bob and recoil.

## Generate (image routes)

Write the prompt yourself ([prompt-rules.md](references/prompt-rules.md); grids, phases and presets in [action-recipes.md](references/action-recipes.md)). Attach references through `--reference` (or your tool's real image input); a path in prose is not a reference. Keep the accepted master in every generation and describe absolute phases, not chained edits; a fix is an edit of the approved still that names the only change. Generate one action family at a time and keep wide slashes, trails and projectiles out of the body sheet. Verify the actual route, model and returned size; never claim them from the prompt.

## Pipeline

Sheets (FX, icons, props): `sheet_qc.py spill` on the raw sheet, then `generate2dsprite.py process`, then `sheet_qc.py frames`, then `scale_frames.py`, then `build_animation_clips.py`, then `export_engine.py`. Character actions come back from video2dsprite as packaged clips.

| Need | Route |
|---|---|
| Plan a sheet for an image tool (aspect, grid, guide, prompt) | `plan_guide.py --frames N --cycle run --output-dir <new>`; attach `guide.png`, paste `prompt.txt`. Fixed scale and feet line: `make_anchor_layout.py`; empty safe frame: `make_layout_guide.py` |
| Check a raw sheet before slicing | `sheet_qc.py spill --input <sheet> --rows R --cols C --output-dir <new>`; crossing parts mean regenerate with more margin or slice by ownership, never a largest-component filter |
| Key, slice and register a sheet | `generate2dsprite.py process --input <sheet> --target asset --mode <mode> --rows R --cols C --output-dir <new> --strict-qc` (geometry v2; [processing.md](references/processing.md)) |
| Pixel art drawn at M source px per art px | `process --resampler nearest --logical-pixel M --pixel-scale N` (whole scales only) |
| Jumps, bob or recoil on one registration point | `process --scale-strategy registered` (or `--anchor-px X,Y`) |
| One character's scale across actions | `process --write-scale-profile <p.json>` on the grounded reference, then `--scale-profile <p.json> --max-profile-scale-drift 0.08` |
| Canvas does not divide into the grid; other row order | `process --grid-rounding nearest` or `--pad-to-grid`; `--direction-order down,up,left,right` ([modes.md](references/modes.md)) |
| Identity, NEAR/FAR alternation, drift, baselines | `sheet_qc.py frames --sheet <sheet> --rows R --cols C --cycle run --output-dir <new>`; a duplicated half-cycle means regenerate the second half. On code-drawn frames (`art_source=code`) `identity_residual` and `torso_drift` are advisory |
| Game size on one canvas and root, never clamped | `scale_frames.py --frames <pngs> --root-lock torso-x --row-baseline --emit-clips --ticks N --output-dir <new>`; later actions add `--profile <first>/scale-frames.json --action-padding L,T,R,B` |
| Clips with timing, events, transitions | `build_animation_clips.py --manifest clips.json --output-dir <new>`; read the lints and `review/` ([frames-and-clips.md](references/frames-and-clips.md)) |
| Whole frames or a scene loop (no keying) | `assemble_frames.py` (`--key chroma`, `--slice ownership`; `--loop-overlap K --ambient` for ambient loops only) |
| Shared palette, locks, variants, flicker (pixel finish) | `palette_tool.py build`, `apply`, `lock`, `quantize-seq`, `variants`, `luts`; strict logical grid: `pixel_reduce.py` ([palette-and-pixels.md](references/palette-and-pixels.md)) |
| A whole cast of NPCs from one approved action skeleton (palette swap only) | `batch_variants.py --frames <frames dir> --preset <pack> --out <new dir>` (packs: `villager`, `guard`, `cultivator`, `enemy`, `merchant`; or `--cast FILE.json`; `--list-presets`): 10 named archetypes per pack, one folder per variant, `manifest.json`, `contact_sheet.png`, Chinese + English prompt fragments for regenerating a real redesign; only existing colours change ([npc-variants.md](references/npc-variants.md)) |
| A character as a real pixel sprite (a pixel look) | By size: `pixel_look.py ask-redraw --design <approved master folder> --height <rows>` (`--ruler hibit` or `pixel`; `--line #rrggbb` for one outline colour across a cast; the rulers of a cast can be put on one ground line with `lineup` before anything is generated), the image route, `pixel_look.py redraw`. By reference: `pixel_look.py ask-master`, the image route, `pixel_look.py master` (the user accepts the manner, then the master). Then every further character beside that master with `ask-cast` and `cast`; a weapon or a pose with `ask-pose` and `pose`, a side or back view with `ask-view` and `view` (both made from the master, never as pictures of their own); `lineup` before any motion is shown; motion with video2dsprite `pixel_motion.py`, the frames a strike's clip tears painted again with `key_poses.py` ([pixel-looks.md](references/pixel-looks.md)) |
| A large battle figure (about 90 rows and more) that really moves; a boss whose parts break off | [battle-figures.md](references/battle-figures.md): `key_poses.py design`, then `sheet`, `ask`, `read`, `sway` (poses from a clip, each painted again); `breakable_parts.py ask`, `read`, `states`; single cells by hand: `pixel_edit.py show`, `apply` |
| A pixel figure seen from the side moves without a clip: a blow, a leap, a guard, a walk; two legs or four | `painted_motion.py ask`, the image route, `read` for every sheet, then `check`, `join`, `hands` ([painted-motion.md](references/painted-motion.md)) |
| A pixel figure that stands and lives: breath, blink, a small act; or: is this idle stiff? | `living_idle.py parts`, the breath through `painted_motion.py`, `living_idle.py join`; `living_idle.py measure` for any set ([living-idle.md](references/living-idle.md)) |
| A small figure on a map, four to eight directions, lit by a lamp | `eight_ways.py show`, `ask`, the image route, `read`, `join`; generate2dmap `top_down.py` takes the set as it is ([eight-directions.md](references/eight-directions.md)) |
| A thing that turns, is lit from any side or breaks into pieces | `solid_forms.py show`, `ask`, the image route, `read`, then `turn`, `slices`, `break` or `page` ([turning-things.md](references/turning-things.md)) |
| Engine export | `export_engine.py --clips <animation-clips.json> --target all --output-dir <new>`; Sprite3D: `--target godot-sprite3d --world-height <units>` ([engine-export.md](references/engine-export.md)) |
| Play clips in a game (gait, hit-stop, transitions) | [runtime-integration.md](references/runtime-integration.md) |
| Code-drawn sprites, rigs or FX, only on request | codeart2d `render_pixelspec.py`, `rig_animate.py` or `fx_build.py` with `--build-clips` (never `process`), then `export_engine.py`; disclose them as code-drawn |
| FX for a hibit game | `fx_pixelfx.py check` picks the route (a route the user names wins). A, pixelfx installed (recommended): `fx_pixelfx.py render --pixelfx <checkout> --id <effect> --ramp ... --snap <palette.json>`, [pixelfx](https://github.com/patch-gg/pixelfx) by Patch (MIT, a separate project the user clones), ship `CREDITS.txt` and disclose as code-drawn by pixelfx. B, otherwise: a 2x2 FX sheet from the image route, `process --scale-strategy registered --cell-size 512`, then `hibit_fx.py pixelize --palette <palette.json>` ([hibit.md](references/hibit.md)) |

## Acceptance

- Review at game size: silhouette and identity, contact and flight, loop seam or one-shot recovery, alpha over light and dark, extremities, scale across actions, root and collider.
- Quote numbers for quality claims: `pipeline-meta.json` `matte.qa` (a `key_ring_spill` warning: add `--despill-radius 1` or `--key-quality soft`), `sheet-qc.json`, the clip builder's lints. Numeric QC finds symptoms; it never approves anatomy or motion.
- Report every WARN or FAIL check verbatim (id, value, threshold, files) from each published QA envelope; never say "all checks passed" when any published envelope has a warn.
- Deliver accepted source art, runtime frames or clips, preview, prompt and provenance (route, model, `estimateUsd`), QA and remaining limits. Keep the last accepted bundle when revising.

## References

[processing.md](references/processing.md) (process flags, legacy switches), [modes.md](references/modes.md), [prompt-rules.md](references/prompt-rules.md), [action-recipes.md](references/action-recipes.md), [character-animation.md](references/character-animation.md) (animation index), [frames-and-clips.md](references/frames-and-clips.md), [palette-and-pixels.md](references/palette-and-pixels.md), [npc-variants.md](references/npc-variants.md) (batch NPC variants from one action skeleton: presets, custom casts, palette mapping, contact sheet, prompt fragments, limits), [hibit.md](references/hibit.md) (hi-bit finish, plates, FX routes A pixelfx and B image), [pixel-looks.md](references/pixel-looks.md) (pixel looks: small real pixel sprites that follow a reference, and their motion), [battle-figures.md](references/battle-figures.md) (large battle figures: design, key poses, broken parts, effects), [painted-motion.md](references/painted-motion.md) (a move from the finished sprite and words), [living-idle.md](references/living-idle.md) (a figure that stands and breathes), [eight-directions.md](references/eight-directions.md), [turning-things.md](references/turning-things.md), [engine-export.md](references/engine-export.md), [runtime-integration.md](references/runtime-integration.md), [video-handoff.md](references/video-handoff.md); data contracts in `references/schemas/sprite.schema.json`.

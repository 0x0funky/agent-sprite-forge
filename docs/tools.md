# Install, skills, tools, requirements

[README](../README.md) · English | [繁體中文](./zh-TW/tools.md)

## Install

**Claude Code, Codex, Grok and Antigravity at once** (needs [Node.js](https://nodejs.org/))

```bash
npx skills add 0x0funky/agent-sprite-forge -g --skill "*" -a claude-code codex
python -m pip install "numpy>=1.26" "Pillow>=10.1" "scipy>=1.11"
```

This puts the five skills into `~/.agents/skills`, which Codex, Grok and Antigravity read, and links them into `~/.claude/skills` for Claude Code. For one project only, run it in the project's folder without `-g`. To bring them up to date later: `npx skills update -g`.

**Claude Code (plugin)**

```bash
claude plugin marketplace add 0x0funky/agent-sprite-forge --sparse .claude-plugin skills
claude plugin install agent-sprite-forge@agent-sprite-forge
python -m pip install "numpy>=1.26" "Pillow>=10.1" "scipy>=1.11"
```

**Codex (plugin)**

```bash
codex plugin marketplace add 0x0funky/agent-sprite-forge --sparse .agents/plugins --sparse skills
codex plugin add agent-sprite-forge@agent-sprite-forge
python -m pip install "numpy>=1.26" "Pillow>=10.1" "scipy>=1.11"
```

In both commands, `--sparse` fetches only what the plugin needs. Git checks out the root `plugin.json` automatically.

**Codex (manual install)**

```bash
git clone --depth 1 https://github.com/0x0funky/agent-sprite-forge.git
cd agent-sprite-forge
python -m pip install -r requirements.txt
python tools/install_skills.py --apply --host codex
```

**Grok**: from the same clone, `python tools/install_skills.py --apply --host grok` (`~/.grok/skills`).

**Antigravity CLI** (1.5.16 or later): from the same clone, `python tools/install_skills.py --apply --host agents` (`~/.agents/skills`). For one project only: `--dest <your project>/.agents/skills`.

For manual installs, `--apply` backs up an installed copy and writes a sha256 manifest. Run `python tools/install_skills.py --check --host codex` to check for drift; if you installed only some of the skills, it checks those and names the others in a note. Use `--dest <folder>` in place of `--host codex` to choose another skills folder.

Start a new agent session after installing so the skills load. Video needs ffmpeg 5.1+ on `PATH`.

Optional: configure an API key ([Setting API keys](./routes-and-keys.md#setting-api-keys)). Without one, the agent uses your signed-in Codex, Antigravity or Grok CLI.

## Included skills

Keep the five skill folders together: they call each other's scripts by relative path.

| Skill | Use it for | Main outputs |
| --- | --- | --- |
| [`generate2dsprite`](../skills/generate2dsprite) | Master stills, characters, creatures, props, icons and FX; sheets for FX, icons and props; packaging frames from any source | `master.json`, registered frames, clips with ticks and events, palettes, QA, Aseprite/Godot exports |
| [`video2dsprite`](../skills/video2dsprite) | A whole sprite set from one master still (`sprite_set.py`), or one supplied clip | Gated, soft-keyed, registered, looped or retimed, finished frames; animation.json 3.0, WebM alpha, packed MP4, PNG fallback |
| [`generate2dmap`](../skills/generate2dmap) | Top-down and side-scroll maps, tiles, prop kits, parallax, HD-2D plates | map_bundle.v2, collision and navigation checks, Tiled/Godot/LDtk exports, HTML preview, scene loops |
| [`generate2dmedia`](../skills/generate2dmedia) | The route to every generated image and clip (`route_media.py`), the five API providers, the local Codex/Antigravity/Grok CLI routes, the capability check | Media with receipts, ledger lines, route proofs |
| [`codeart2d`](../skills/codeart2d) | Code-drawn pixel sprites, flat vector art, FX, autotiles, layouts, parallax: the last resort, or on request | Exact-palette frames, clips, fx.v1 runtime, seam-proven tilesets, playable bundles, `codeart-meta.json` |

Codex can pick the sprite, video and map skills on its own. They route to `codeart2d` and `generate2dmedia`, which are explicit-only. With the plugin, include the plugin name when calling a skill directly, as in `$agent-sprite-forge:codeart2d` or `$agent-sprite-forge:generate2dmedia`.

## Tools

Run from your project root as `python "<skill-dir>/scripts/<tool>.py" ...`. Every tool has `--help`, writes a new output folder (it never replaces one), prints one JSON line and exits 1 on failure (4 when it published a result whose QA failed, for inspection; 3 when a generation has no route). The SKILL.md files hold the routing tables.

| Skill | Tool | What it does |
| --- | --- | --- |
| generate2dsprite | `master_still.py` | `prompt`, `generate --takes N`, `edit`, `pad`, `approve`: one approved master still per character, `master.json` |
| | `generate2dsprite.py process` | Keys (soft or hard), slices and registers a sheet on one sampling grid; pipeline-meta v2 with QA |
| | `sheet_qc.py` | `spill` finds parts crossing cell lines before slicing; `frames` checks identity, NEAR/FAR leg alternation, drift |
| | `scale_frames.py` | One scale and root per action; the canvas grows, nothing is clamped |
| | `plan_guide.py`, `make_anchor_layout.py`, `make_layout_guide.py` | Sheet planning, pose guides and fixed-scale templates for an image tool |
| | `build_animation_clips.py` | Clips v2: 60 Hz ticks, events, transitions, hit-stop, review sheets and lints |
| | `assemble_frames.py` | Packs whole frames losslessly; ownership slicing, loop seams, ambient crossfades |
| | `palette_tool.py`, `pixel_reduce.py` | OKLab palettes, locks, variants, flicker-free clip quantizing; integer pixel-grid reduction |
| | `export_engine.py` | Aseprite JSON, Godot SpriteFrames, AnimatedSprite3D and Unity sprite metadata with an import script (tried in Unity 6000.4.4f1; the other imports not yet verified) |
| | `fx_pixelfx.py`, `hibit_fx.py` | Hibit FX: `check` picks route A (pixelfx installed) or B; `render` pixelfx effects with their credits; `pixelize` image-route FX sheets into hibit pixel art |
| | `pixel_look.py` | Pixel looks (on request): `ask-master`/`master`, `ask-cast`/`cast`, `ask-pose`/`pose`, `ask-view`/`view`, `lineup`: 1x sprites that follow a reference, read on the picture's own grid; the cast, the poses and the views all come from one master |
| | `key_poses.py` | Every pose of a move painted again beside the approved design and read on one grid: `design`, `sheet`, `ask`, `read`; `sway` lets hair, tails and cloth of a held pose bend from a still root |
| | `painted_motion.py` | A move designed by the image model, without a clip: `ask`, `read`, `check`, `hands`, `join`; key drawings, clean ones on the sprite's own dots, the drawings between, single repairs, hands, times and events |
| | `living_idle.py` | A figure that stands and lives: `parts`, `join`, `measure`; the breath is painted, head and feet stay the sprite's own, loose ends follow later, eyes blink; the stones of a stiff figure are carried; tells of any idle how much of it moves |
| | `solid_forms.py` | Things that turn, take light and break: `show`, `ask`, `read`, `turn`, `slices`, `break`, `page` |
| | `eight_ways.py` | Small figures in eight directions, with normal maps: `show`, `ask`, `read`, `join`; `top_down.py` puts the set on a map |
| | `breakable_parts.py`, `pixel_edit.py` | Parts of a boss that break off, in every combination; repairs cell by cell |
| video2dsprite | `sprite_set.py` | `plan`, `run`, `review`, `accept`, `retake`, `report`: one clip per action from one master, gates, retakes, finish and packages |
| | `finish_frames.py`, `colour_lock.py` | HD (default), pixel or hibit finish, shared palettes, cast line-up; colour lock to the master and its measurement |
| | `pixel_motion.py` | Pixel looks motion: `prepare`, `frames`, `finish`, `measure`, `breath`: clip frames read back on the sprite's lattice and palette, sets packaged with nearest sampling; torn frames are marked, and `finish --again` puts the painted ones in their place |
| | `video2dsprite.py` | `key-plan`, `triage`, soft-matte `process`/`clean`, `package`, `verify`, `doctor` |
| | `prepare_i2v_input.py`, `register_clip.py` | Registration by construction: input on a recorded transform, one inverse transform back, take QC |
| | `gait_loop.py`, `retime.py`, `animation_review.py` | Measured walk/run/idle loops and stride; one-shot auto retime and impact/hold timing on ticks; classified candidates |
| | `engine_export.py`, `validate_animation.py` | animation.json 3.0 with WebM alpha, packed MP4 and mobile tiers behind a residue gate; decoded verify; contract check |
| | `preview_gif.py` | Looping GIF from finished PNG frames or an animation.json package; per-frame durations, integer nearest-neighbour scale, optional solid backdrop |
| | `references/runtime/forge-runtime.mjs`, `packed-alpha-webgl.mjs` | Distance-driven walks, hit-stop, transitions; WebGL packed-alpha compositor |
| generate2dmap | `extract_prop_pack.py` | Anchored transparent props with footprints and despill (prop_pack.v2) |
| | `extract_terrain_tiles.py`, `extract_platform_strip.py` | Terrain fills, overlays, iso/hex and Wang rows; platform caps with surface and seam QC |
| | `compose_layered_preview.py`, `validate_parallax.py`, `conform_background.py` | Ground-line sorted previews with audit overlays; parallax coverage and seams; fitting paintings to screens |
| | `hibit_plate.py` | Hibit backgrounds: 480x270, one palette, majority downsample, paper-cut smoothing, shade maps |
| | `map_bundle.py`, `map_nav.py` | map_bundle.v2 validation; collision, reachability and portals from data |
| | `export_tiled.py`, `export_godot.py`, `export_ldtk.py` | Tiled 1.10 (re-render verified), Godot 4.3+ and LDtk 1.5.3 (parse level only) |
| | `validate_chunks.py`, `validate_layout.py` | Room-chunk sockets; side-scroll jumps, slopes and decks |
| | `build_scene_preview.py`, `references/runtime/map-runtime.mjs` | Single-file walkable HTML preview with a route check; JS collision that mirrors map_nav |
| | `scene_layout_guide.py`, `validate_stage.py`, `extract_scene_lights.py`, `edit_locality_check.py` | HD-2D stage guide, aspect-robust battle layout, lights and atmosphere, variant locality |
| | `build_motion_mask.py`, `scene_motion.py` | Masked motion on a still plate; GOP-aligned loops with decoded-seam QA |
| | `hd2d_pictures.py`, `hd2d_stage.py` | HD-2D battles: paintings to true cells with depth and light maps; a stage script rendered, checked for holes and filmed in Blender (`render`, `check`, `film`; `blender` says which one is there) |
| | `hd2d_page.py`, `hd2d_boards.py` | The same stage as a battle to play: `layers`, `figures`, `sounds`, `build` make one HTML file, `play` tests it without a window, `film` records it; the words and boards of its interface |
| | `side_view.py` | The side-scrolling level with real depth and light: `ask`, `cut`, `bake`, `pack`, `build`, `play`, `film` |
| | `top_down.py` | The living map from above: `plan`, `things`, `ground`, `pack`, `build`, `play`, `film`; `bundle` gives the same map to `map_bundle.py` and the exporters |
| | `scene_words.py` | The words of every painting of such a scene: `draw` (lots among the agent's own ideas, for what you leave open), `manners` (one place in several manners), `lay` (side by side), `ask` (view, ground colour, even light and grid from the tool; what is seen and how it is drawn from you, or it stops) |
| generate2dmedia | `route_media.py` | `image`, `video`, `resolve`: API key first, then the local CLIs, then `no-route` |
| | `media_providers.py` | The five API adapters (OpenAI, Gemini, xAI, BytePlus, fal.ai) behind one interface; `list` prints the models |
| | `forge_doctor.py` | Capability check, configured keys (yes/no) and the route order; `--verify-route` |
| | `cli_media.py` | Local Codex, Antigravity and Grok CLI image and edit routes, Grok video; `resume`, `adopt --codex-thread`, `batch` |
| | `generate_media.py`, `media_ledger.py` | One paid API call with a dry run, caps and receipts; ledger summary and settle |
| codeart2d | `render_pixelspec.py`, `pixel_qa.py` | PixelSpec to exact-palette frames and clips; pixel-art QA |
| | `svg_render.py`, `rig_animate.py` | Portable SVG `render`, `lint` and renderer `doctor`; SVG rigs with FK, two-bone IK and a ground constraint |
| | `fx_build.py`, `fx_verify.mjs` | Six FX presets with hit events and the fx.v1 runtime; runtime checker |
| | `autotile_build.py`, `layout_build.py`, `parallax_build.py`, `ambient_bake.py` | Seam-proven tilesets; playable top-down layouts; periodic parallax layers; ambient loops on a plate |
| repository | `tools/install_skills.py`, `tools/vendor_sync.py`, `tools/check_links.py` | Guarded install and drift check; shared-module copies in sync; README/doc link check |

## Requirements

| Need | Install |
| --- | --- |
| Every skill | Python 3.10+, `python -m pip install -r requirements.txt` (numpy>=1.26, Pillow>=10.1, scipy>=1.11; most tools also run without scipy; the playable pages, key poses, breakable parts, painted moves, turning things and eight directions need it) |
| Video, sprite sets, packaging and scene loops | ffmpeg 5.1+ with libvpx-vp9 and libx264 on `PATH` |
| Image and video generation (one of) | An API key for OpenAI, Gemini, xAI, BytePlus or fal.ai ([Setting API keys](./routes-and-keys.md#setting-api-keys)), or your own signed-in Codex CLI, Antigravity CLI (images only) or Grok CLI |
| codeart2d SVG art | `python -m pip install -r requirements-codeart.txt` (resvg-py>=0.5,<0.6), or the resvg-js CLI, or Chrome/Edge. PixelSpec sprites need nothing extra |
| HD-2D battles and side-scrolling levels with real depth | [Blender](https://www.blender.org/download/) 4.2 or newer, free (`FORGE_BLENDER` when it is not found), to work out the light; Chrome, Edge or Chromium (`FORGE_BROWSER`) to test and film the page. Living maps from above need the browser only |
| JS runtimes, `fx_verify.mjs`, scene preview checks | node 22 (optional); `build_scene_preview.py --verify` also uses playwright when present |
| Hibit FX route A (optional, recommended) | node 18+ and your own clone of [pixelfx](https://github.com/patch-gg/pixelfx) (`git clone https://github.com/patch-gg/pixelfx`, then `--pixelfx <dir>` or `PIXELFX_DIR`); without it hibit FX take the image route |
| Contributors | `python -m pip install -r requirements-dev.txt`, then `python -m pytest -q` and `node --test "tests/js/*.test.mjs"` |

## Repository layout

```text
agent-sprite-forge/
  plugin.json            Agent Plugins 1.0.0 manifest
  .agents/plugins/       marketplace.json (Codex)
  .claude-plugin/        plugin.json, marketplace.json (Claude Code)
  skills/
    generate2dsprite/    SKILL.md, agents/openai.yaml, references/, scripts/
    video2dsprite/
    generate2dmap/
    generate2dmedia/
    codeart2d/           examples/ with every spec of the showcase page
  shared/                canonical shared modules and JSON schemas (vendored into skills)
  tools/                 install_skills.py, vendor_sync.py, check_links.py
  tests/                 pytest and node suites, fixtures with provenance
  docs/                  the pages of the README, live tests, known limitations
  src/                   the banner and the badges of the README; every other picture is on the branch `media`
  CHANGELOG.md
```

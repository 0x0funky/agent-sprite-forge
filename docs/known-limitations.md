# Known limitations

What the tests and measurements do not prove. A section that names a version was written with that version; the others go back to 0.4.0 and were corrected since. Each skill's references hold the detail for its tools.

## Everywhere

- **Platforms.** Development and every measurement ran on Windows 11 (Python 3.13, numpy 2.5, Pillow 12.3, scipy 1.18, ffmpeg 8.0.1, node 22). The release check also ran the suite at the Python 3.10 floor and without scipy ([validation](./validation-2026-10-06.md)). The tests run locally only; Linux, macOS and the Pillow 10.1 / numpy 1.26 floors have not been run.
- **Determinism is per build.** PNG, GIF, WebP and video bytes repeat for one Pillow/zlib/libwebp/ffmpeg build; across builds, compare decoded pixels. Float32 math (soft matte, palettes, autotile noise) can differ in the last bit on other CPUs.
- **Numeric QA is not visual approval.** No check approves anatomy, identity, motion quality or appeal; every QA envelope lists these under `notProven`. The optional vision gate (`visual_qa.py`, report `generate2dsprite.visual_qa.v1`) asks a multimodal model about hands, faces, pose, limbs/props and frame drift and applies a deterministic threshold rule to its scores, but it is advisory too: a vision model can be confidently wrong, it makes paid network calls to a third-party provider, it was exercised only against local mock endpoints here (no live key was available), and it never replaces human review of final art.
- **Sandboxes of coding agents.** Codex's sandbox on Windows, set up without administrator rights, lets a program start neither a second process nor a browser. The tools then do their work in one process (since 1.1.0; slower, same results); `play` and `film` of a page stop and say so: run them outside the sandbox. Sandboxes of other agents and on other systems have not been tried.
- **Publication fallback.** On filesystems without an atomic no-replace rename (WSL drvfs, some network mounts) a new output folder appears through an exclusive mkdir plus moves and can be seen half-populated. An existing destination is never replaced.

## Engines and players

- **Editor imports are mostly not verified.** (1.1.0: five sets of `export_engine.py`, 149 drawings in 20 clips, were loaded in Godot 4.5.1 without a window; number, times and loops were right, nobody has looked at them in a scene.) Godot 4.3+ (`export_godot.py`, `export_engine.py`), LDtk 1.5.3, Aseprite, Phaser, PixiJS and Unity outputs are verified at parse level only. Tiled output is verified by re-rendering the files (built-in reader and pytiled-parser), not in the Tiled GUI. Some Godot property names come from the Godot 4 source as remembered; LDtk required fields come from a hand-transcribed snapshot.
- **Not exported:** to Godot, material maps, nav grid, camera, stage, lights and animated parts; to LDtk, additionally walk regions and collision. Non-circular ellipse footprints become 32-gons.
- **Playback.** Only offline ffmpeg decoding is checked. The WebGL compositor ran in headless Edge/Chrome on SwiftShader only; no hardware GPU, Safari or iPhone run. Packed MP4 is not a transparent MP4.

## Sprites (generate2dsprite)

- Real-art evidence is one sheet (the fox fixture). Spill, near-duplicate, NCC drift and telegraph thresholds come from that sheet, synthetic tests and one game.
- The soft still key was tuned on one video clip and verified for stills on synthetic edges only.
- A ground painted in the wrong pink is mended (1.0.1) where it is one flat colour along the border. It is not where a frame or white lines hide it (`process` warns), in the painted walls and house fronts of `hd2d_pictures.py` and `side_view.py`, and in the frames of a clip. Shadows painted on such a ground leave a pink rim, and a part of the figure in the very colour of the ground is taken for a gap. `top_down.py`, `hd2d_boards.py` and, for the reddest grounds, `key_poses.py` and `breakable_parts.py` refuse the picture and ask for a new one.
- `preserve` keeps whole-pixel offsets, so the same subject at a different sub-pixel position in another cell samples differently; use `registered` or `--anchor-px` for registered art.
- Auto NEAR/FAR leg detection relies on the far leg being one shade darker; otherwise declare the colours. `plan_guide.py` is opt-in and not A/B tested with an image model.
- Palette hysteresis loses effectiveness under heavy noise (24-41% fewer flips at sigma 8); `pixel_reduce.py` handles integer grid periods only.
- `build_animation_clips.py` refuses indexed and 16-bit PNGs (convert first).

## Video (video2dsprite)

- **One clip.** The soft matte, the auto-despill rule, the 1% ring-spill gate and the loop thresholds come from the Ryo clip (magenta key, black-outlined cartoon, H.264 4:2:0). Green and blue keys, outline-free art, other codecs and fast motion are covered by synthetic tests only.
- Light purples close to a magenta key are keyed out unless protected (`--protect-color`, or a green key); narrow gaps filled with bright key glow stay opaque (about 170 key-hued px per Ryo frame); rims under a third coverage of a dark outline erode. Crimson, pink or purple outlines can count as key spill at the package gate.
- Flicker reaches 3.6 flips per frame pair on Ryo; the 2.0 stretch goal is not met.
- `register_clip.py --fit auto` assumes a centre crop when the provider changes the aspect ratio; a stretching provider needs `--fit stretch`. Take QC separates camera and subject motion only in calm spans, and misreads a loop that ends mid-stride as a push-in.
- `gait_loop.py` was measured on one real clip and synthetic runners; idle, hover and 12 fps content are synthetic only.
- Durations that are whole ticks of no supported rate stay PNG-only in packaging.
- The paid providers' prompt contracts follow earlier accepted takes; their effect on any provider was not measured in this release.

## Maps and HD-2D (generate2dmap)

- `map_nav.py` checks top-down movement only (no jump arcs); `one_way` blocks on every map because bundles carry no view mode, so top-down maps should not use it. A corridor narrower than `2 * actorRadius + cell` may be walkable but unprovable.
- Collision data is never compared with the painted art; look at `nav-debug.png`.
- Prop anchors and footprint suggestions are heuristics checked on six real props; lying or leaning props need an authored `anchor_px`.
- Terrain and platform seam thresholds are synthetic and not calibrated on image-model art; the border check uses luminance only.
- `validate_layout.py` treats the actor as a point at its feet; `validate_chunks.py` grids are top-down.
- HD-2D light extraction and the battle HUD profile are tuned on one game's plates; light lists need curation. Edit-locality thresholds are synthetic.
- Scene motion: a GOP-aligned encode alone does not pass the decoded-seam gate; the build uses a wrap-quality ladder. Thresholds rest on one project's loops. Loops are opaque H.264 only; provider zoom or rotation drift is not modelled.
- If an asymmetric object footprint is written already mirrored, forge_nav mirrors it again; `layout_build.py` footprints are symmetric today, so no shipped output is affected.

## Games out of paintings: battles, side views, maps from above (1.0.0)

- **One machine.** Windows 11, an RTX 4090, Blender 5.2.5, Chrome and Edge. Blender 4.2 is the oldest version the kit accepts and has not been run; neither have macOS, Linux, Safari, Firefox or a real phone. WebKit, the engine of Safari, drew one page of each kind on Windows (1.0.2). Touch buttons were pressed in the browser's phone view only. A picture took 1.0 to 1.4 ms there at 1920x1080; on a weak graphics card the page lowers its own size, which was not measured on one.
- **One kind of agent.** Claude Opus 5.6 made the scenes these tools come from and built two of them again with the tools. Four fresh Claude Opus 5.6 that were given only the guides made two streets and two maps from above, each in 29 to 37 minutes ([three of them](worlds-2026-12-24.md)); what they stumbled over is corrected in the guides and the tools, but no whole world has been made with the corrected ones. The guide of the battle has not been tried by a fresh agent. No other model has followed any of them.
- **A web page, not an engine project.** Drawings and pieces can be taken to Godot or Unity by hand, a map from above goes there as data (`top_down.py bundle`); light, wind and water have no export.
- **`play` is a test, not a player.** The three players of a battle and the runner of a street show that nothing is missing, that the battle ends and that the street can be walked. They say nothing about fun, fairness or whether a blow can be read. The walker of a map from above reaches every place by the shortest way; it does not tell whether one finds it.
- **Maps from above:** the largest built with the tool had 960 x 720 cells and 211 drawings; the game it was taken from has one of 1240 x 720. Larger ones have not been tried. Plants have to be painted as single clumps, or their bending tears a patch. The movement of plants, water and cloth is the same code in every project: two games made with it move alike.
- **Likeness.** An agent left alone with one sentence falls back on habits: of six test worlds five had a hero who carries a big thing of the place's trade, four lived from one craft. Lots among the agent's own ideas work against it: three villages from one and the same sentence, and three islands from another, were different places in different manners. The ideas themselves still resemble each other, though; of twelve building materials two agents shared five to eight. Whoever wants a place of their own says a sentence about it.
- **Painted depth and light maps** were read from one painter (the image model behind Codex CLI) on twelve paintings. Another image model may shade its greys or shift them; `cut` warns when a map does not lie on its painting.
- **Torn frames** (`pixel_motion.py frames`): the limits come from seven recorded clips. The repair was carried through on one strike of an 80-row figure, not on a walk, an idle or a figure of more than 90 rows.
- Sounds made by code are recognised by a listening model in most cases, not all ([the table](../skills/generate2dmap/references/hd2d-game.md)); nobody has compared them with recorded ones.

## Idles that breathe (1.2.0)

- **Three figures made with the tool alone, one agent, one painter**: a fighter of 101 rows, a stone colossus of 190, a wolf of 78; Claude Opus 5.6 and Codex CLI. No fresh agent has tried the guide.
- **A whole game since then, but not by the tool alone**: 46 idles for our own game in the making, a heroine in three suits with five weapons, two bosses with parts broken off, nine companions. `painted_motion.py` had them painted from words, 40 pictures; that game's own scripts, which borrow functions of `living_idle.py`, put them together.
- **One stance each.** Another suit, another weapon, a wound or a held pose needs drawings of its own.
- **Many drawings.** 64 to 225 of a figure, together a page of about 1,110 to 2,780 dots square. For phones take a larger `"every"`, a shorter course, or let the game lay head and loose ends on the body.
- **The act is always the same one.** A second act is two more pictures.
- **Not tried with the tool:** wings and floating figures (a hawk, a paper moth and a floating lantern of that game were put together by its scripts), long robes that hide the legs, art without a line (hibit), figures seen from the front or from above.

## Key drawings, turning things, eight directions (1.1.0)

- **Few agents.** Claude Opus 5.6 made most of the test figures. Nine fresh agents had one request each and only the guides, and their results have faults that are written down ([validation](./validation-2026-12-27.md)): three Claude Sonnet 5.6, a Claude Opus 5.6, four Codex with GPT-6.3 Astra and an Antigravity with Gemini 4 Neon. Claude and Codex have made all three kinds, Antigravity a painted move only. Grok has not been tried as the agent for any of the three.
- **One painter.** Of the 101 pictures of the test figures and things, trials included, 99 were painted through Codex CLI. The other two are key drawings of a robot by Nano Banana 3 through Antigravity; then the quota was empty, so no drawing between, no repair and no hand has been painted by it. In an earlier trial of turning things Nano Banana 3 (through Antigravity) followed the picture of a form as well; Grok did not, so `solid_forms.py` and `eight_ways.py` are not for a Grok-only setup. `painted_motion.py` has not been tried with Grok, nor any of the three tools through a paid API. Figures from one clip an action ([video2dsprite](../skills/video2dsprite/SKILL.md)) stay the way for whoever has Grok only.
- **Few figures.** Key drawings: figures of 57 to 98 rows seen from the side - people who run, strike, guard and leap, a wolf that gallops and pounces, a stone lion that walks and stamps. All of them have a dark outline. Not made this way: falling, climbing, swimming, wings, two figures that touch, figures of more than 100 rows, art without a line (hibit). Being hit and howling were tried once, for the wolf in the film of 1.1, from one key sheet each. (The film shows that wolf at 154 rows: there every drawing was painted once more, one a picture, over the small one. The tools do not do that.) Eight directions: three figures of 53 to 56 rows (a smith, a beekeeper, an astronaut), each with a stand and a walk; other moves are possible in their files and were not painted. Turning things: a cart, a well, a rowing boat, a mailbox and a cannon with this tool; in the trial before it a cart, a barrel, a chest, a stone fox, a gate, a stone lantern and a giant put together from stones.
- **The checks see measures, not drawings.** Sliding feet, trembling, a wrong size, a limb that is missing or there twice by its colour, and dots of a foreign colour are reported. Whether a hand grips, a face is whole or a weapon keeps its length has to be looked at, enlarged, in every drawing. In the test of the guard three of six drawings between the keys had let go of the handle and were painted again; in the leap of the fox girl one had three hands.
- **Painters drift.** The first key drawings of the fox girl had longer legs than her sprite, and one clean sheet came back on other squares than the order's. Both are reported with what to do; either way one more picture is painted.
- **Leaning legs** (`"legs"`) move by whole dots from the knee down, up to 5 dots at 90 rows; a leg that has to lean further shows a kink.
- **Light on them** is read from the form, not from the painting: a fold or a rivet that only the painter drew has no relief of its own. The normal maps were looked at on ASF's own pages; they have not been loaded in Godot, Unity or another engine.
- **Speed.** The pages ran at 60 frames a second in Chrome with a graphics card and at 23 to 25 in WebKit on Windows, which draws them on the processor. No phone was measured.

## Code art (codeart2d)

- codeart2d is the last resort (used only on request or when no image route exists). Its envelope is a design limit: pixel sprites up to about 48 px visible height, with programmer-art shading.
- Bit-exact SVG renders are pinned for resvg-py 0.5.0 on Windows; other backends and OSes use a tolerance. Chrome/Edge discovery on macOS and Linux is untested.
- Rig gates (L-corners, seam band, IK margins) were measured on one 64 px biped; IK is two bones on a horizontal ground line. FX loop seams are a warning; the fx.v1 runtime draws anti-aliased paths, not pixel-exact frames.
- Autotile repetition at or below 0.35 is claimed only for sets that report it; shared texture-noise bands (0.70) and image textures alone (0.92) do not meet it. Tilesets were not opened in Tiled, Godot or LDtk.
- `layout_build.py` accepts corner-Wang and flat tilesets (not blob-47 or bevel); two-material sets can cut a road that runs beside water (the reachability gate reports it). Exits are map-edge portals only.

## Media routes (generate2dmedia)

- No live provider call or live CLI run was made by the automated tests; the CLI recipes copy the owner's verified runs, and a route becomes usable only after its own verification on the installed version. Live results are recorded in the [validation](./validation-2026-10-06.md) document.
- Grok has no read-only sign-in status command, so its AUTH_MODE step stays UNKNOWN until a verified run.
- `prices.json` rows were read off the vendors' pages on the day in each row, never compared with a bill; a request without a row (OpenAI at quality `auto`, for example) is unpriced and `--budget-usd` refuses it. The xAI `upload_url` field name is unverified.
- There are no default quota caps. `--budget-usd`, `--max-calls` and `FORGE_MAX_PAID_REQUESTS` are opt-in and cumulative over the project ledger.
- `install_skills.py` copies every non-dot file of a skill folder, untracked files included; install from a clean checkout.

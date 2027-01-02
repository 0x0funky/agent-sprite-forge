# Changelog

## Unreleased — ComfyUI video adapter

### Added

- **`comfyui_adapter.py`**: an independent video generation adapter for local and remote ComfyUI servers, speaking the same media CLI protocol as `route_media.py video` (arguments, one ASCII JSON line, exit codes 0/1/2/3/130). It loads an API-format workflow JSON and maps node ids and input fields from a `bindings` configuration (prompt, negative prompt, seed, duration in seconds or frames with optional grid snapping, resolution in width/height or aspect/megapixels mode, first frame and optional last frame, constants); no node id is hardcoded. It uploads the first/last frames with `/upload/image`, submits with `/prompt`, follows execution over `/history` polling or a stdlib WebSocket `/ws`, downloads with `/view`, strips audio and publishes `generated.mp4` with a `job_v2` record and ledger lines. Requests are de-duplicated by fingerprint, time out as `pending_timeout`, and resume with `resume --job` or the same command without resubmitting. `doctor` checks the config, bindings and server reachability; `run-jobs` runs a batch list. Works with `sprite_set.py run --media-cli` and `master_still.py --media-cli`; the existing frame extraction, background removal, QC gates, anchor registration, colour lock, retiming and asset export are unchanged. Docs: [comfyui.md](skills/generate2dmedia/references/comfyui.md); examples: [config.example.json](skills/generate2dmedia/examples/comfyui/config.example.json) and [config.minimax_h3.json](skills/generate2dmedia/examples/comfyui/config.minimax_h3.json). Tests: `tests/test_comfyui_client.py`, `tests/test_comfyui_workflow.py`, `tests/test_comfyui_adapter.py`, and `tests/test_comfyui_live.py` (runs against a live ComfyUI on 127.0.0.1:8188 when reachable).

### How it was checked

- One character and one action end to end on a live ComfyUI with MiniMax H3: `sprite_set.py plan` and `run --media-cli comfyui_adapter.py` (idle, 5 s, last frame pinned). With the 20-step workflow the clip passed every gate on its first take and was keyed, registered, colour-locked, retimed, packaged and verified (60 frames at 24 fps, 131x130). With the 8-step turbo test workflow the model repainted the magenta backdrop green, so the take failed the background, area, edge and colour gates (and, as a consequence, zoom and feet). Each workflow was run once. The 20-step workflow is the default in the example config; turbo stays as a profile.
- A run interrupted while ComfyUI was still working was resumed with `resume --job` and downloaded without a second submission.
- Batch generation is covered by automated tests against a simulated server (`run-jobs`) only; no batch was generated on the live server.

### Changed

- `media_ledger.py` and `media.schema.json` accept the `comfyui` route (local or self-hosted servers: not counted as paid or quota calls).
- `generate2dmedia/SKILL.md` and its reference list name the ComfyUI adapter.
- **`sprite_set.py run` uses the ComfyUI adapter by default when ComfyUI is configured**: without `--media-cli`, a `comfyui` section in the user config file (or `FORGE_COMFYUI_CONFIG`) makes a run generate its clips through `comfyui_adapter.py` before `route_media.py`, even when paid API keys are configured too; pass `--media-cli <route_media.py>` to use the route order instead. With nothing configured, nothing changes. `--media-cli` still wins over the default, as before.


## 1.2.2 — 2027-01-01 — ten improvements, sent in by nine people

Thank you! Four repairs, ASF as a plugin for Codex, clips with Gemini Omni for those who name it, and the README in Turkish. What came out right before comes out the same.

### Fixed

- **`preview_gif.py --loop 1` plays once.** It played twice, because a GIF stores the repeats after the first time. ([Mnilax](https://github.com/Mnilax), [#85](https://github.com/0x0funky/agent-sprite-forge/pull/85))
- **A preview GIF keeps the length you asked for.** Every drawing was rounded to a hundredth of a second by itself, and the errors added up; now the running sum is rounded. ([TaVanTuan24](https://github.com/TaVanTuan24), [#80](https://github.com/0x0funky/agent-sprite-forge/pull/80))
- **Godot and LDtk: every object stays in the objects layer it names.** All of them went into the first one, so the crown of a tree that belongs above a bridge lay under it, and the export still said `pass`. A `layer` that names no objects layer is an error now, as in `map_bundle.py` and the Tiled export. ([FMsongX2](https://github.com/FMsongX2), [#101](https://github.com/0x0funky/agent-sprite-forge/pull/101))
- **`install_skills.py --skills NAME --apply` keeps the other skills on record.** The next check called them unmanaged. ([rawnak6585](https://github.com/rawnak6585), [#67](https://github.com/0x0funky/agent-sprite-forge/pull/67))

### Added

- **ASF is a plugin for Codex too**: two commands, no clone ([README](README.md#quickstart)). Installing by hand works as before. ([Maker-Wen](https://github.com/Maker-Wen), [#93](https://github.com/0x0funky/agent-sprite-forge/pull/93))
- **Clips with Gemini Omni 1.2 Flash** through the Gemini API, only when you name it (`--route gemini`). The automatic order never picks it, so a Gemini key that is there for pictures does not start to pay for clips. ([kuangltw](https://github.com/kuangltw), [#45](https://github.com/0x0funky/agent-sprite-forge/pull/45))
- **README in [Turkish](README.tr.md)** ([keremuysal](https://github.com/keremuysal), [#42](https://github.com/0x0funky/agent-sprite-forge/pull/42)), and a French one that reads better ([Juste012](https://github.com/Juste012), [#69](https://github.com/0x0funky/agent-sprite-forge/pull/69)), ([Juste012](https://github.com/Juste012), [#102](https://github.com/0x0funky/agent-sprite-forge/pull/102)).
- **[One fight, eight styles](docs/pixel-styles.md#eight-styles-of-one-fight)**: the same hunter, beast and place as an 8-bit, a 16-bit, a handheld, a Hi-bit, an HD-2D, a phone RPG, a 1-bit and an ink picture, all moving.
- **[CONTRIBUTING.md](CONTRIBUTING.md)**: what goes in and what doesn't.

### Changed

- The guide to sprite sets says how to check a PNG atlas and how an encoded video; it sent both to `verify`, which only knows videos. ([tosin2013](https://github.com/tosin2013), [#70](https://github.com/0x0funky/agent-sprite-forge/pull/70))

### How it was checked

- Every repair of a tool has a test that fails on 1.2.1 and passes now, and the whole suite passes.
- **Old against new**: 1.2.1 and this version made the same 3,015 pictures from our own paintings and clips, and not one dot differs.
- The Codex plugin was installed from GitHub into an empty Codex home; all five skills are there.
- A map with a bridge and a tree crown above it was exported before and after and loaded in Godot 4.5.1 (we) and 4.8 (the author). Nobody has opened the LDtk project in the editor.
- The clips with Gemini Omni were made by the author, with paid calls. We made none.
- The parts we added to the Turkish page ourselves have not been read by anybody who speaks the language. Corrections are welcome.

## 1.2.1 — 2026-12-30 — twenty-one improvements, sent in by nine people

Thank you! Fourteen repairs, three tools that are faster or need less memory, a preview GIF, calmer water for those who want it, and the README in French and Vietnamese. What came out right before comes out the same.

### Fixed

Animation:

- **Frame 10 comes after frame 9 in three more places**: `video2dsprite.py clean` and `sample` ([mmy-001](https://github.com/mmy-001), [#38](https://github.com/0x0funky/agent-sprite-forge/pull/38)), `colour_lock.py measure --frames` ([neknaut](https://github.com/neknaut), [#47](https://github.com/0x0funky/agent-sprite-forge/pull/47)), and `pixel_motion.py` from the thousandth picture of a clip on ([wolfyeva](https://github.com/wolfyeva), [#64](https://github.com/0x0funky/agent-sprite-forge/pull/64)). Names with leading zeros keep the order they had.
- **The generated `end` of a pingpong marks the whole cycle.** It stood at the turn, so a change of state on `end` skipped the way back. An `end` you set with `--event` keeps its time; for a selection made earlier run `retime.py` again. ([wolfyeva](https://github.com/wolfyeva), [#63](https://github.com/0x0funky/agent-sprite-forge/pull/63))
- **A pingpong timed in ticks is no longer refused by the video export.** Its way back is mirrored before the times are rounded, not after, so the cycle has its exact length. ([hwl668](https://github.com/hwl668), [#56](https://github.com/0x0funky/agent-sprite-forge/pull/56))
- **`forge-runtime.mjs` holds the last frame of a one-shot** when it is given the raw `animation.json`, and no longer loses `end` when two updates meet exactly on the boundary of a loop. ([hwl668](https://github.com/hwl668), [#55](https://github.com/0x0funky/agent-sprite-forge/pull/55))
- **A border of two colours no longer spoils the key.** The declared key stays and the report says why. ([hwl668](https://github.com/hwl668), [#58](https://github.com/0x0funky/agent-sprite-forge/pull/58))
- **`hibit_fx.py pixelize` reads the frames of `process` whatever they are called**; it knew only `sheet-1.png` and so on. ([freespace8](https://github.com/freespace8), [#36](https://github.com/0x0funky/agent-sprite-forge/pull/36))

Maps and pages:

- **LDtk: the right grid cell for things that stand exactly on the edge of a tile.** They were written one cell too far. ([hwl668](https://github.com/hwl668), [#52](https://github.com/0x0funky/agent-sprite-forge/pull/52))
- **The scene preview and the Godot export honour the `offset` of an image layer.** The picture was put at 0, 0, so walls and picture did not fit. ([hwl668](https://github.com/hwl668), [#53](https://github.com/0x0funky/agent-sprite-forge/pull/53))
- **`validate_chunks.py` wants a door one can walk through**: the same cell has to be open on both sides and reachable. A wide door passed although the only cell one could reach faced a wall, so a door that passed before may be refused now, and rightly. ([ShiroKSH](https://github.com/ShiroKSH), [#61](https://github.com/0x0funky/agent-sprite-forge/pull/61))
- **`edit_locality_check.py --resize cover` stopped for ordinary sizes**, for example a night version of 1408x768 for a plate of 1920x1080. ([freespace8](https://github.com/freespace8), [#35](https://github.com/0x0funky/agent-sprite-forge/pull/35))
- **`play` reports a page that lost its graphics card** instead of stopping with a `TypeError` (`top_down.py`, `side_view.py`, `hd2d_page.py`). ([neknaut](https://github.com/neknaut), [#50](https://github.com/0x0funky/agent-sprite-forge/pull/50))
- Tests: three of them failed in a container with `HOME=/root`, on a package that was right. ([neknaut](https://github.com/neknaut), [#48](https://github.com/0x0funky/agent-sprite-forge/pull/48))

### Added

- **`preview_gif.py`**: a looping GIF of finished frames or of a finished package, with the time of every frame, enlarged by whole numbers if you like. Packages stay as they are. ([mvanhorn](https://github.com/mvanhorn), [#40](https://github.com/0x0funky/agent-sprite-forge/pull/40))
- **`"smooth": true` under `"water"`** for maps from above: broad pools run calmer, with hardly a fleck that jumps and a little less contrast. It is off unless you ask for it. ([neobossa](https://github.com/neobossa), [#24](https://github.com/0x0funky/agent-sprite-forge/pull/24))
- **README in [French](README.fr.md)** ([Juste012](https://github.com/Juste012), [#37](https://github.com/0x0funky/agent-sprite-forge/pull/37)) **and in [Vietnamese](README.vi.md)** ([neknaut](https://github.com/neknaut), [#49](https://github.com/0x0funky/agent-sprite-forge/pull/49)). Like the Japanese and the Korean ones they are summaries.

### Changed

- **Keying a clip is faster** ([freespace8](https://github.com/freespace8), [#43](https://github.com/0x0funky/agent-sprite-forge/pull/43)), **registering and finishing it too** ([freespace8](https://github.com/freespace8), [#44](https://github.com/0x0funky/agent-sprite-forge/pull/44)), and **keying a large sheet needs less memory** ([hwl668](https://github.com/hwl668), [#60](https://github.com/0x0funky/agent-sprite-forge/pull/60)). The pictures are the same.

### How it was checked

- Every repair of a tool has a test that fails on 1.2.0 and passes now, and the whole suite passes.
- **Old against new**: 1.2.0 and this version made the same 3,015 pictures from our own paintings and clips, from a first sprite to the pictures of a battle, a street and a village, and not one dot differs. `clean` of 49 frames of 1280x720 took 5.9 seconds instead of 9.9 on one Windows computer; keying one sheet of 2048x2048 took about 190 MiB instead of 265.
- The LDtk rule was compared with the source of LDtk 1.5.3; the shifted layer was looked at in Chrome.
- The French and the Vietnamese README have been read by no second person who speaks the language. Corrections are welcome.

## 1.2.0 — 2026-12-30 — a figure that stands and lives

An idle was one row up and down, or a scarf that waves on a body that stands still. Now the whole body can breathe, painted from the finished sprite and words, without a clip.

### Added

- **`living_idle.py`** with its guide [living-idle.md](skills/generate2dsprite/references/living-idle.md). One question decides everything: which parts of the finished sprite keep their own dots? For a person or an animal it is the head and the feet that stand; the painter draws the rest. For stone, armour or bones it is every piece; the tool reads from the painter's drawings where each one goes and carries it there. Scarf, tail or flames follow later, eyes blink, and after some breaths comes one small act. `parts` shows what was cut, `join` makes the set, `measure` tells of any idle how much of it moves.
- **`"small"` in a move of `painted_motion.py`**: the order keeps the painter to the stance of the sprite and says how far the figure moves, in its own measures. Without it painters let a breathing figure squat and stand up straight.
- **Tall figures get painted key drawings too.** `painted_motion.py ask` stopped with an error for a figure of 190 rows; the free drawings are now laid on smaller dots, and an order that still does not fit says so.

### Fixed

- **`key_poses.py sway` moved a pose sideways** by the width that a swinging tail or scarf added on the left, and could write drawings of different sizes. Every drawing has the size and the place of the pose now.

### Changed

- The guides send a hero, a partner or a boss to the new idle. Small figures and crowds keep `pixel_motion.py breath`, which costs no picture. No default changed.
- The README opens with a film of what the skills can do now, and with the game it shows: HUNDRED BONES, a trial with two bosses that plays in the browser. It is our own game in the making; its code and art are not part of this repository. The four older pictures stand under "Games made with it".

### How it was checked

- Three figures: a fighter of 101 rows, a stone colossus of 190, a wolf of 78 on four legs. The share of the dots in the lower part that ever move went from 0 to 82, from 12 to 80 and from 0 to 87 of 100. 31 pictures, six of them wasted; every drawing on the way was looked at enlarged.
- Since then 46 idles for the game in the film: a heroine in three suits with five weapons, two bosses with parts broken off, nine companions. The painter drew them from words with `painted_motion.py`; that game's own scripts, which borrow functions of `living_idle.py`, put them together. No fresh agent has tried the guide yet ([known limitations](docs/known-limitations.md)).
- 49 new tests; those for `sway`, for tall figures and for `"small"` fail on 1.1.3. The whole suite passes.

## 1.1.3 — 2026-12-28 — eight small repairs, sent in by five people

Thank you! What used to stop, or to go wrong without a word, now works.

### Fixed

- **Frame 10 comes after frame 9.** `animation_review.py`, `gait_loop.py`, `retime.py` and `engine_export.py` read `sheet-1.png` to `sheet-16.png` as 1, 10, 11 and so on, then 2. Numbers count by value now; names with leading zeros keep their order. A selection saved from frames without leading zeros may be refused now: make it again. ([rudycelekli](https://github.com/rudycelekli), [#27](https://github.com/0x0funky/agent-sprite-forge/pull/27))
- **`pixel_edit.py apply` always writes a PNG.** A WebP was written lossy under its own name, so nearly every dot changed; a JPEG stopped the tool. `file` in the JSON line names what was written. ([rudycelekli](https://github.com/rudycelekli), [#28](https://github.com/0x0funky/agent-sprite-forge/pull/28))
- **`conform_background.py --mode ground-fit` stopped for some sizes** with "box offset can't be negative", for example from 1536x1024 to 1920x1080. ([rudycelekli](https://github.com/rudycelekli), [#29](https://github.com/0x0funky/agent-sprite-forge/pull/29))
- **`pixel_edit.py` reads an edits file saved by Windows PowerShell 5.1**, which begins with a byte order mark. ([rudycelekli](https://github.com/rudycelekli), [#30](https://github.com/0x0funky/agent-sprite-forge/pull/30))
- **HiBit cleans lone dots on the edge of a picture too**, not only inside it. ([xyvara](https://github.com/xyvara), [#25](https://github.com/0x0funky/agent-sprite-forge/pull/25))
- **`pixel_reduce.py --upscale` never writes two pictures to one name.** With `hero.png` and `hero@2x.png` as input one of them was lost; now it stops and says which name clashes. ([AUMANSH](https://github.com/AUMANSH), [#23](https://github.com/0x0funky/agent-sprite-forge/pull/23))
- **`--reject-edge-touch` respects `--allow-source-edge-touch`** (`generate2dsprite.py process`): a raw cell you have looked at may touch its edge, a finished frame may not. (proposed by [loonghao](https://github.com/loonghao), [#10](https://github.com/0x0funky/agent-sprite-forge/pull/10))

### Added

- **`route_media.py video --upload-url`** for xAI teams without data retention, which have to say where the clip goes. Only the host and a hash of the address are kept. For the API route; the Grok CLI has no such setting here. ([KaustubhRai-89](https://github.com/KaustubhRai-89), [#31](https://github.com/0x0funky/agent-sprite-forge/pull/31))

### How it was checked

- Every repair has a test that fails on 1.1.2 and passes now, and the whole suite passes.
- `--upload-url` was tried against a stand-in for xAI's server, not with a paid call.

## 1.1.2 — 2026-12-28 — a README one can read, and what each AI can do

The README had grown to 1,490 lines. It is one page again, in all five languages; what stood in it is kept on pages by subject in `docs/`. New is a comparison: what Codex, Grok, Antigravity and Claude Code each make of the same request, with numbers and weak spots. Words and pictures only: no tool, no default, no route works differently.

### Added

- **[Which AI do you have?](docs/which-ai.md)** One fighter by four set-ups, one robot by four, two otters from one sentence. One subscription is enough; Claude Code needs a painter beside it.
- **The movement from a clip, every drawing painted** (`painted-motion.md`, section 7): the way behind the set-up we liked best. A video model shows how body, hair and cloth move, the agent brings the chosen moments to the sprite's own dots, the painter paints every drawing clean. With it the short record that lets `painted_motion.py` read roughs you made yourself.
- An address for whoever wants ASF in a product: hello@suixu.ai.

### Changed

- The long README is now nine pages in English and Traditional Chinese (`docs/`, `docs/zh-TW/`) and one page each in Simplified Chinese, Japanese and Korean (`docs/zh-CN/more.md`, `docs/ja/more.md`, `docs/ko/more.md`). The words were taken over as they were; only links and the list of folders were brought up to date.
- [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) gives dates for the posed guide figures.

### How it was checked

- Every link, picture and heading that 98 pages point to exists (`tools/check_links.py`).
- The short record of section 7 was read by the tools as they are: the order to the painter and the finished drawings came out the same, byte for byte, as in the run it was taken from.
- The comparison is one run each, on one Windows PC, on 2026-12-27.

## 1.1.1 — 2026-12-27 — whole moves with Grok alone

Whoever has only Grok now gets a whole move without another subscription. The guides of 1.1.0 did not say which way to take then; now they do. Only guides changed: no tool, no default, no other route works differently.

### Changed

- **Grok is the only painter: a move comes from its video tool**, one clip an action, read back onto the sprite's own dots (`pixel_motion.py`). `SKILL.md` and `painted-motion.md` say so at the place where the way is chosen.
- **Read the figure before you move it** (`painted-motion.md`, section 1): how many arms there are and where each one ends, what each hand grips, the held thing from end to end. Two hands on one long handle are easily read as one arm with something on its back. The same reading belongs into the words of a clip.
- **A blow down onto the ground, a jump, a flying kick** (`pixel-looks.md`, section 5): the words that `prepare` writes keep both feet on the ground and send a strike straight ahead. The guide now says which sentences to change before the clip is ordered.
- What two numbers of `pixel_motion.py frames` mean: `torn` marks a drawing to look at, not one to throw away, and a large `firstFrameDiffers` alone is no fault (nine good clips had 650 to 1,310).

### How it was checked

- Grok 4.7 (Grok CLI) had only the guides and one finished sprite each time. A robot's hammer blow: one clip, 6 drawings, 20 minutes. The flying kick and the run of a new figure: three clips, 14 drawings, 22 minutes. Every drawing was looked at enlarged. One run each.
- The same new figure by a Codex alone: 6 pictures, 28 drawings, 13 minutes.

## 1.1.0 — 2026-12-27 — moves from words, things that turn, eight directions

Until now every move of a character began with a video clip, or with its frames. Now the image model can design the move: it paints the key drawings from words, beside the finished sprite, and then the drawings between them. That needs no video route at all. Two more tools do what drawings alone do badly: a cart, a well or a statue that turns, takes light and breaks, and a small figure that walks in eight directions. **Nothing that worked before works differently**: one clip an action is still the default for a whole set, every look (HD, pixel, hibit, pixel looks) stays as it is, and no default model has changed.

### Added

- **Moves the image model designs** (`generate2dsprite`): `painted_motion.py`. `ask` writes the order for a sheet: six key drawings from words (`keys`), the painter's own drawings brought to the sprite's dots and colours and painted clean once more (`fit`), drawings between two finished ones (`between`) or in even steps (`even`), the second half of a stride (`swap`), the repair of one wrong thing in several drawings (`mend`). `read` finds the squares of the painting, brings every drawing to the sprite's size and palette and warns about a figure that came out larger or smaller, a limb that is missing or there twice, squares other than the order's. Hands, sleeves or whole legs can wear signal colours while they are painted, so that near and far stay apart; the tool chooses the colours by the sprite and takes them back afterwards. `hands` cuts every hand out for one more painting, large. `check` measures sliding feet and trembling, `join` writes the set with times and events. A walking leg that slides can be leaned by whole dots (`legs`).
- **Things that turn, take light and break**: `solid_forms.py`. The agent builds the thing from plain solids, the image model paints its straight views on one sheet, `read` puts the painted dots back on the form. From then on `turn` gives any number of sides with normal maps, `break` its pieces, `slices` flat layers for engines that stack them, `page` one HTML file to turn, light and break it.
- **Small figures in eight directions**: `eight_ways.py`. A plain body with joints, built to the measures of a painted design, stands and walks; the image model paints it side by side (five sides and three mirrored, or all eight); `read` gives every dot to its limb, keeps head and trunk of a side the same in every drawing, and `join` writes frames, normal maps, `clips.json` and a page to walk about on.
- **Living maps take such a figure**: `"figures": {"hero": {"set": FOLDER}}` in the map file of `top_down.py`. It turns on a slant and stops on the slant it was going.
- Guides: [painted-motion.md](skills/generate2dsprite/references/painted-motion.md), [turning-things.md](skills/generate2dsprite/references/turning-things.md), [eight-directions.md](skills/generate2dsprite/references/eight-directions.md), and in `SKILL.md` which way fits which wish.
- Newer image models can be chosen by name, with their limits and prices as their makers' pages gave them on 2026-12-27: `gpt-image-2.6-sunburst`, `gpt-image-2.6-flare`, `gemini-nano-banana-3`. The defaults stay. `gpt-image-2` is marked as ending on 2027-02-10. None of the three has been called through a paid API by us yet.

### Fixed

- **Effects of pixelfx came out too dark** at their soft edges: the version of pixelfx that `fx_pixelfx.py` runs writes colours already multiplied by their transparency, and the Forge took them for plain ones. It now tests the checkout once and divides them back; `fx.json` says which it was.
- **Two Antigravity runs at the same time could swap their pictures.** The route looked for the newest picture of any conversation. Now every run notes its own conversation, never touches another run's, and says so when it cannot tell (`ARTIFACT_COUNT`) instead of guessing.
- **Five tools stopped in Codex's sandbox on Windows** when Codex had been set up without administrator rights (`[WinError 5]`): there a program may not start another one, and these share their work among several. They are `top_down.py`, `side_view.py`, `hd2d_pictures.py`, `hd2d_stage.py` and `key_poses.py`, all since 1.0. The work is now done in one process then, with a warning that it takes longer, and the results are the same. No browser starts in that sandbox either; `play` and `film` now say so, and what to do.
- `layered-map-contract.md` named a command that does not exist (`map_bundle.py render`).
- `forge_doctor.py --host-tools image_gen image_edit` works with spaces as well as with commas.

### Changed

- The guides no longer disagree about attacks: for ordinary pixel characters a clip with its torn frames painted again is the default, a move with hands, weapons or four legs is better designed by the painter.
- The box filter and the 3 x 3 growth step of the shared modules were written anew, with the same results byte for byte.

### How it was checked

- One stone lion (walk, stamp), one fox girl (leap and strike), one umbrella boy (guard), a cart, a well and one smith in eight directions, all with these tools, 54 pictures with every rejected one and every trial: [docs/validation-2026-12-27.md](docs/validation-2026-12-27.md) says what went wrong and how often. All sets went through the packaging tools, and five of them were loaded in Godot 4.5.1.
- Nine more agents had only the guides. Three Claude Sonnet 5.6 made a move, a figure in eight directions and two things that turn; one and the same robot got its blow from a Claude Opus 5.6 that painted through Codex, from a Codex alone and from an Antigravity alone; three more Codex made a move, a cannon that turns and breaks and an astronaut in eight directions, so a Codex subscription alone is enough for all three ways. 1 to 10 pictures each. Where they stumbled, guides and tools were changed.
- One painter (Codex CLI; two pictures came from Antigravity), one Windows PC. Grok does not follow the picture of a form: with Grok alone stay with clips.

### Older than the Forge

- Key drawings, slices that are stacked and posed guide figures are nobody's property, and we do not call them ours: [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

## 1.0.2 — 2026-12-26 — houses that were black on an iPhone

In a side view made with 1.0.0 or 1.0.1 every house was black in Safari, and so in every browser of an iPhone. Computers with Chrome or Edge showed it right. The page kept two things in one picture: the colours of the houses, and in its transparency how much each dot shines. Safari turns the colour of a fully transparent dot to black, and most dots of a house do not shine.

### Fixed

- **What shines is a picture of its own.** `side_view.py pack` now writes `town_colour.webp` without transparency and `town_glow.webp` beside it; the page reads both. Dot for dot the numbers are the same as before, so Chrome and Edge show the same street.
- The HD-2D battle and the map from above never kept numbers in a transparency and needed no change. A test now watches all three kinds of pages for it.

### What to do with a page you already have

- Run `side_view.py pack` and `build` again. The paintings, `cut` and `bake` stay as they are. `build` refuses a folder packed before 1.0.2 and says what it lacks.
- A page with a `draw.js` of its own, copied from the older one, needs the same four lines: look for `tGlow` in `assets/side-page/draw.js`.

### How it was checked

- In WebKit, the engine of Safari, on Windows: one page of each kind. This WebKit cannot read AVIF, so for that look the light of the page was given to it as WebP. Not yet on a real iPhone.

## 1.0.1 — 2026-12-25 — the pink that would not go away

Some image models, asked for a figure on flat #FF00FF, paint a darker or redder pink. The Forge then left that ground standing behind the finished sprite, or took it out together with the pink parts of the figure. Both are fixed. Pictures that came out right before come out the same: none of 1,879 pictures that Codex painted on a pink ground on one computer is touched by the change, and 150 of them, cut out in three ways each, gave the same bytes as with 1.0.0.

### Fixed

- **A ground painted in another pink is taken out, and the figure keeps its own reds and pinks.** When the border of a picture shows one flat pink more than 100 RGB away from #FF00FF, that ground gets its pure key back first; then the picture is keyed as always. This holds for sprite sheets, single images and pixel finish (`generate2dsprite.py process`), master stills, assembled frames, anchor layouts, prop packs, props on cells, platform strips, terrain overlays, the things and effects of a stage, and the opaque references of a clip. Of 42 real sheets that had kept their whole ground with the version of July, 40 now come out clean.
- `--key-quality dominance` left such a ground half see-through; it is now taken out as well.

### Added

- `process` says so when a ground was mended: a warning with the painted colour, and `matte.restored_ground` in `pipeline-meta.json`. If the figure wears a pink like it, the warning says what to look at. It also warns when the border of a sheet is still solid after keying, which means that its ground was not taken out.
- `forge_matte` API 1.2: `restore_key_ground` and `settle_key`.

### What still needs a new picture

- A frame or white lines between the cells hide the ground from the border (`process` warns), and shadows painted on the ground leave a pink rim. For a figure with much pink ask for a green ground and pass `--key green`.

## 1.0.0 — 2026-12-24 — from one hero to a playable game

Until now the Forge made parts: sprites, maps, loops. Now it can also build three complete things you play, each found by making one for a single user first and written down afterwards. **An HD-2D battle**: paintings become true cells, a stage is built from them in 3D and lit with real lamps, large pixel figures move with their whole body, a boss loses its horn or its arm, and the fight comes out as a film or as a page that is played in a browser (two scenes: a stone-lantern giant at night, an ink beetle in a desert library). **A side-scrolling street with real depth and light**: every house is one painting, its depth map and its light map are painted by the same painter, and the street is run through in the browser, in the rain, with lamps that shine on whoever passes (three streets: a harbour at night, a ruined library at evening, an autumn village by a fresh agent that had only the guide). **A living map seen from above**: the ground is painted over a flat plan, everything that stands or grows is painted alone, and in the browser grass, trees, cloth and water move in one wind, grass gives way to whoever walks through it, lamps light the night (first a game of four maps with its own scripts, then the tool taken from them). **And ordinary pixel characters** get attacks without broken frames: the clip's own frames stay, and only the ones the video model broke are repainted. Battle and side view need Blender 4.2 or newer (free); without it a scene stays a flat painted plate and a side view its flat layers, as before; the map from above needs a browser only. Plugin version `1.0.0`; QA envelopes record `tool.version` 1.0.0. Nothing is removed: the tools, flags and routes of v0.7 are all still there.

**The tools have no look of their own.** A fresh agent with the first draft of the side-view guide had given its village five things nobody asked for, all of them named in the guide's example, and the guide's sentence about style in eight of nine orders. So guides now list what the user has to decide and hold no passage, colour or light value to copy; the tools begin in plain white daylight with a plain white interface; and before anything is built the agent shows the same small place in three or four manners, far apart, for the user to choose from. This was tested before the release: three fresh agents got one short request each, far apart, and made three worlds nobody would take for the same game; three others got the same sentence, and two of their three villages could have been one game. Since then what the user leaves open is drawn by lot from the agent's own ideas, and three more agents with the same sentence painted three villages that look nothing alike. All the tests, their results and the faults they showed are in [docs/worlds-2026-12-24.md](docs/worlds-2026-12-24.md).

### Added

- **The stage** (`generate2dmap`): `hd2d_pictures.py` turns paintings into textures of true cells with height and normal maps, sheets into standing things with light maps, a figure's drawings into a set on one anchor, stages of an effect into drawings on one canvas. `hd2d_kit.py` is the building kit a stage script uses inside Blender (ground, walls, columns, figures, effects, lamps, haze, the camera's way). `hd2d_stage.py` renders pictures (`render`), looks for holes from every camera position (`check`) and renders films (`film`: single moments, drafts, several Blenders side by side, a second render of black pictures, sound with its peaks held); `blender` says which Blender is there and on what it renders. No Blender, exit 3.
- **A back wall painted as one picture** (`walls` in the picture plan, `painted_wall()` in the kit): the openings are cut out, columns, capitals, frames, ledges and banners stand out, so that they catch light and throw shadows, and the stone goes on inside the arches. Beside the same scene built from repeated tiles the user chose it. How far each part stands out comes from a second picture, the wall's **depth map** painted by the same image model in flat greys (`"depth"`), or from parts measured by hand (`"parts"`); rendered side by side the two look the same. What a painted **light map** (`"light"`) shows can shine (`material(..., glow_power=)`).
- **A living map from above** (`generate2dmap`): `top_down.py` makes it from paintings and one map file. `plan` draws the plan of the land and writes, for every painting that can be made now, its words and references (the ground in pieces of 400x240 cells, each continuing its neighbours); `things` reads painted sheets into single things on true cells; `ground` puts the painted pieces together and warns where the painter left the plan; `pack` places everything, fills fields of plants and trees by rule, finds what blocks a foot from the drawings and says which places nobody can reach; `build` makes one HTML file with its own small renderer (plain WebGL 2: each clump of grass bends from its own foot, trunks bend and crowns nod, cloth and signs swing, liquid of any kind runs, falls and mirrors, sun and sky with colours, lamps that flicker, air full of whatever flies or falls, the hero seen through what stands before him, keys, pad and one finger); `play` walks to every place, takes pictures, measures the speed and names faults; `film` records it; `bundle` writes the same map as `map_bundle.v2` for `map_nav.py` and the exporters to Tiled, Godot and LDtk. No Blender. A walk of thirty lines comes with it as the example to start a game from. The words about the squares stand last in the order of a sheet, which made four sheets of four easier to read. Things a painter drew too large are read coarser to the height the map asks for (`high`), never squeezed; an arch lets the hero through between its legs (`stops` as a list); whoever walks away frees the place where he stood; `play --go` walks to the places named.
- **Words for paintings, without a taste of their own** (`generate2dmap`): `scene_words.py manners` asks for one small place in three to six manners at the size of the game, `lay` puts pictures side by side, `ask` writes the orders of a whole scene (fronts, walls, things, ground, far rows, skies, hanging lines, near shapes, effects, figures, interface parts): view, ground colour, even light and grid come from the tool, what is seen and how it is drawn from the user; an entry without them is refused, a colour that the ground colour would eat is named, also one in the words of the manner. `draw` takes some of the agent's own ideas by chance, from one list or one entry of each of several (what the place is for, what it is made of, what is going on there, the hour); it wants at least three times as many ideas as it draws and does not draw twice into the same file. Pictures of manners are asked for on whole pixels and as a wide view with a small hero, because painters draw people larger than they are told; `lay --hero` draws a bar beside each picture, as high as the hero will be in the game; `without` names what must not be seen in any order, and a manner or a place that names it all the same is reported, as is a manner that leaves no ground colour free; `like` makes one new picture from a chosen one and a correction.
- **A side view with real depth and light** (`generate2dmap`): `side_view.py` makes it from paintings and one level file. `ask` writes the words for the depth map and the light map of a painting, with what each grey means in this painting (`--part 182=...`) and what is light itself (`--shines`); `cut` turns paintings into cells with real depth (balconies, eaves, rails and lamps stand free, windows lie deeper) and warns when a map does not lie on its painting; `bake` works out the light of the whole street once in Blender, for every cell and for whoever walks there; `pack` and `build` make one HTML file with its own small renderer (plain WebGL 2: depth, moving lamps, rain, wet boards, water, far rows, hanging lines, dark things near the lens, figures that are lit and never hidden by the things they pass); `play` sends a runner through it, shows pictures, measures the speed and names the place where nobody gets farther; `film` records it, 60 pictures a second, with its own sound. Without `light` and `look` in the level it is a plain white day. A walk with run, jump and glide comes with it as the example to start a game from. A street of 160 units with 39 houses and things took 17 s to cut, 53 s to light and 9 s to pack on an RTX 4090. `air` in the level lets anything fall, rise or drift through the picture and smoke rise from places; `play` says where the runner fell and when he did not reach the end; a figure may come from several `poses.json`.
- **Figures that really move** (`generate2dsprite`): `key_poses.py` takes the few frames of a clip that hold a move, asks for each to be painted again beside the approved design, and reads all of them on one grid, at one scale, in one palette (`design`, `sheet`, `ask`, `read`); `sway` lets hair, tails, cloth and chains of a held pose bend from a still root.
- **Strikes without torn drawings, for ordinary pixel characters** (`video2dsprite`, `generate2dsprite`): `pixel_motion.py frames` marks the frames a video model tore (an outline with white holes, colours the sprite does not have) and keeps the white arcs and dust it added as masks; `finish` with such a frame writes `again.json`, a plan for `key_poses.py`; the torn drawings alone are painted again, and `finish --again` puts each where its frame stood, in the sprite's own colours. On one strike of twelve drawings the clip alone gave eight or nine good ones, and three or four pictures made the set whole. This is the default for ordinary figures now; a hero of a battle scene still gets every pose painted. Tried on strikes only.
- **Parts that break off**: `breakable_parts.py` takes one painting for each part, keeps only the changed place on the sprite's own cells, puts together every combination of broken parts and turns the lost piece in steps.
- **Repairs cell by cell**: `pixel_edit.py show` prints a part of a drawing as letters, `apply` changes exactly the cells that were typed.
- **The fight to play** (`generate2dmap`): `hd2d_page.py layers` measures the light of a stage script once, lamp by lamp and thing by thing, and how much of it reaches a figure at 1,000 and more places; a page (`assets/hd2d-page/`, plain WebGL 2, no library) puts the picture together anew 60 times a second, with a moving camera, lamps that flicker, new lights of the fight, shadows and wind. `figures`, `sounds` and `build` make one HTML file of it; `hd2d_boards.py` writes its words in every language of the page and brings painted boards to true cells; its colours (`ink` in the words, `light` in the fight) are plain white on dark grey until somebody chooses them. `play` lets three players through the fight without a window (good, badly timed, asleep) and fails when a drawing, a camera or a place is missing or the fight does not end; `film` records the page, 60 pictures a second, with its own sound. The rules (turns, rings to press at, dodge, jump, block, cut, parts that break) are ready; what happens in a fight is one script, and a small whole one comes with it. No Chromium, Chrome or Edge, exit 3.
- **Magenta, green or blue behind single things**, chosen for each painting (`key`), so that a world with pink, leaves or water in it keeps them; and paintings with a grain finer than 6 px a cell are read rightly (`forge_pixelgrid`).
- **Antigravity CLI as the agent**: the READMEs say how to install the skills for it (`install_skills.py --host agents`, `~/.agents/skills`, read by Antigravity CLI from 1.5.16 on). Tried with one request: it planned, painted, cut out and checked a stone lantern (18x48 pixels, 15 colours) by itself in about seven minutes.
- Guides: [own-look.md](skills/generate2dmap/references/own-look.md) (what only the user can say, lots for what is left open, three or four manners far apart, four questions against sameness), [top-down.md](skills/generate2dmap/references/top-down.md) (the living map: plan, paintings, fields, light, water, wind, figures, faults), [hd2d-battle.md](skills/generate2dmap/references/hd2d-battle.md) (the whole way, where the user looks, how a fight reads), [hd2d-stage.md](skills/generate2dmap/references/hd2d-stage.md) (paintings, a complete example, light, film, faults), [hd2d-game.md](skills/generate2dmap/references/hd2d-game.md) (the page: stage, fight, words, sounds, what sounds made by code are taken for), [side-view.md](skills/generate2dmap/references/side-view.md) (the side view: paintings, maps, level, light, game, faults), [battle-figures.md](skills/generate2dsprite/references/battle-figures.md) (design, broken parts, moves, effects). The example is run by a test in the real Blender (`FORGE_TEST_BLENDER=1`).
- **A jump, and sets for a game** (`video2dsprite`): `pixel_motion.py prepare --action jump` asks for one jump on the spot with room above the head; `pixel_motion.py poses` hands finished sets to a level or a stage as one `poses.json`, each drawing under the name the game asks for.

### Changed

- Reading a picture's grid is much faster, with the same result on every picture tried (145 of 145): a redraw beside a ruler and a clip's frames take seconds where they took minutes.
- `pixel_look.py master` refuses a picture that has no pixel grid (a soft painting) and says to use `ask-redraw`; before, it could return a sprite of a few cells and report `ok`.
- `route_media.py --route` takes a route as the tools print it (`local:codex-cli`, `api:openai`), not only its bare name.

### Fixed

- The local Codex route works again with Codex CLI 0.179: its new `skills` step before the picture is no longer taken for a forbidden tool (`error: local:codex-cli: UNEXPECTED_TOOL`).
- `pixel_look.py ask-redraw --outline drawn` gets a ruler without an invented outline; before, the ruler had one and the painter copied it.
- `pixel_motion.py frames` no longer says that a clip does not start on the sprite when its first frame only took colours next to the sprite's own; `walk4` takes off the cell or two that a mirrored step left standing alone.

## 0.8.0 — 2026-12-07 — what making a game taught, and pixel props read back

v0.8 was never published on its own; its changes came out with 1.0.0. It adds to v0.7 the art lessons of games made with the Forge, written where they belong, so that the Forge stays the one source of art rules for the tools built on it: pixel props drawn as pixel art and read back on their own grid by a new tool, the ground of a pixel map composed from swatches with baked shadows, builds said in heads, small figures designed for their size, small faces judged on the redraw before anything is changed, idles that find their own cycle, walks down and up a top-down map (by clip with front and back walk words, or from one step pose without a clip), poses that keep a leg lifted inside the silhouette, and the pixelfx recipe that worked. Places that said one rule two ways now say it one way. Plugin version `0.8.0`; QA envelopes record `tool.version` 0.8.0. Nothing is removed: every tool, flag and route of v0.7 works as before.

### Added

- **Pixel props read back on their own grid** (`generate2dmap/scripts/snap_prop_sheet.py`, new): a sheet of props drawn as pixel art is cut into its cells and every prop is read on its picture's own grid (`forge_pixelgrid.snap_picture`, the reading of a pixel-look master); a key-tinted edge colour is taken off, islands of one or two pixels go and single holes are filled. It writes each 1x prop with a 4x card, a contact sheet, one 1x sheet with `boxes.json` for `extract_prop_pack.py --boxes-file`, and `snap.json` (`generate2dmap.prop_snap.v1`, a new contract) with a QA envelope: a labelled cell that cannot be read fails (exit 4, published for inspection), a prop whose block width or height is more than 15 percent off the sheet's median warns (on one game's four sheets it flagged the four props read on a wrong grid and no other), and the grid finder, the purity and blocks that are not square are recorded. On that game's sheets it gives 24 of the 28 props pixel for pixel as the game's own script did (the other four had a block size given by hand). `--period` and `--period-for LABEL=PX` give a block size where a reading is wrong. `forge_pixelgrid.py` is vendored into generate2dmap too. The route, and what one game measured (blocks of 5 to 7 px against a 4x reference, up to a fifth off square; large props a seventh to two fifths smaller than asked, small ones larger), are in `prop-pack-contract.md`.
- `map-strategies.md`: **Pixel ground swatches** (one sheet of materials, each read on its own grid and mirrored 2 x 2 into a tile), **Composed pixel ground** (the open ground's materials as world-size fields broken by patches, every material laid through noisy masks with ordered-dither edges, one fixed seed) and **Baked shadows** (each prop's silhouette cast from the scene's light and a contact pool, multiplied into the ground, dithered, never blurred). Docs only, measured on one village.
- Characters: `master-still.md` **Builds in heads** (the build said in the identity in plain words, every character in its own build); `pixel-looks.md` **Small figures need a design for their size** (at about 28 rows a three-head design came back without eyes, twice; chibi designs said in plain words read well, and so did an edit of an approved design's proportions alone), **Show the redraw before changing a small face** (a pose that redrew big dark eyes as 1x2 dots made the face stiff) and **An idle takes no --pick** (named frames turn off the breath and the body lock).
- `hibit.md`: **What worked with pixelfx on one game** (ramps, sizes and placement of the clips, and those rejected for hiding the enemy or for dark smoke).
- **Walks toward and away from the viewer** (down and up on a top-down map), two ways:
  - **A clip (the default).** `prepare --action walk --facing front|back` (`down`, `up` say the same) asks with front or back walk words: the knees lift in turn, each foot comes down under its own hip and never out to the side, the arms stay close to the body, a pair of steps about every 0.55 s. motion-prompts.md has the same words as `walk-front` and `walk-back`, and `sprite_set.py` plans a front or back view's walk with them. The job records `facing` and `motionTemplate`. With the side walk's words (heel contact, toe-off) two 28-row figures facing the viewer only opened and closed their legs and swung their arms out; with these, one take each stepped (2026-12-08).
  - `pixel_motion.py measure` reads a front or back walk's stride from **which foot is lifted** in every frame; `finish` (the job's facing or `--facing front|back`) picks such a stride by itself, gives every drawing the same time, locks the body over the hip between the arms and warns without head rows. `motion.json` records `walkView`, the stride and the lock.
  - **No clip: `pixel_motion.py walk4`**, the classic four beats from the sprite and one step pose: the sprite, the step, the sprite, the step mirrored about the feet's own axis, each step one cell lower as breath lowers it, 125 ms each. Only the step's changes to the legs and arms are taken; the head rows and the body box stay the sprite's own. A packaged set like every other.
  - `pixel-looks.md` §4 and §5 say it: a move across the screen needs a side view; a walk down or up is made from the front or back view, by clip or by walk4.

### Fixed

- `pixel_look.py pose` keeps every group of changed cells inside the silhouette too. When the picture also added a few cells outside it (a hand three cells out), it took only what hung on them: a front step pose of a 17x28 sprite kept 6 of its 78 changed cells and lost the lifted leg (so a walk made from two poses kept one arm still). The noise size (`--smallest`) is now 1 percent of the master's cells, 2 to 10, instead of 10. Tested on the real picture.
- `pixel_look.py pose` no longer stops with `ValueError: operands could not be broadcast together` when the pose comes back shorter or narrower than the master (a walk's contact pose one row lower, the feet off the ground at a jump's apex): the master's window in the pose is padded to the master's size (`master_window`). Reported, with the fix, in issue #20.
- One rule said one way. Prompts name colours in words and a palette is applied after the picture: the hibit FX sheet of route B asked for the character's colours by hex, and the quick sheet prompt of `action-recipes.md` listed the logical canvas and the palette; its presets now say that their nearest reductions are for a grid `pixel_reduce.py` verified. Code-drawn icons come only when the user asks for code art (`modes.md` had preferred them for small icons). The finish of a master still and of a sprite set is hd, pixel or hibit, as the tools take it (`master-still.md`, video2dsprite `sprite-set.md` and its finish heading named hd and pixel only).

## 0.7.0 — 2026-12-05 — real pixels from AI pictures, better than v0.6

An upgrade of v0.6's pixel looks, measured on the same designs and image model with the released v0.6.0 code and with v0.7.0: an 80 px archer drawn beside the same ruler from the same words has an eye of whole pixels (v0.6.0: none); the grid of a free AI pixel picture is read right on 4 of 4 test pictures (v0.6.0: 2, one at half size); an idle changes 10% of the sprite's cells (v0.6.0: 44%); a character comes out at the height you plan (v0.6.0: the picture's). An image model cannot place real pixels, so the image model draws your approved character again on the character's own grid, beside a ruler made from your design, and the drawing is read back cell by cell. Motion gets room, steady idles that breathe with the sprite's own pixels and frames picked off cut ones. Antigravity (local CLI) is a new local image route. Nothing is removed: the way by reference and every finish keep working as before.

### Added

- **Pixel looks by size**, the default way to a pixel character: `pixel_look.py ask-redraw --design <approved master still> --height <rows>` makes a ruler of the approved design with the hibit (or pixel) finish at the planned height, with no generation (`--ruler hibit|pixel`, `--line #rrggbb` for one outline colour across a cast; a ruler too wide for cells of 7 px is made lower and `heightMade` and `lowered` say so), and asks for the same character beside it with the cast's own prompt and the design as the second image; `pixel_look.py redraw` reads it back as the 1x master at that height. The way by reference (`ask-master`, `master`) stays.
- Every redraw and every cast figure draws its eyes as whole pixels (one or two each, a dark and a light pixel, a little larger than in the design where the size needs it). Before, a small eye came out smaller than one pixel of the grid and the reading dropped it. On cells of 7 px (a figure wider than tall) they also ask for a face of whole flat pixels, with no wrinkle, hair or beard line finer than a pixel and no soft shading; on larger cells the prompt is unchanged.
- `ask-cast` stands a master too wide for cells of 8 px on cells of 7 px, the least; `cast` and `redraw` read cells of 7 px beside a ruler.
- **Antigravity (local CLI)**, a local image route (`antigravity-cli`) through Google's Antigravity CLI (`agy`) and its image generator, on the user's own sign-in: subscription quota, 0 USD in the ledger, never an API key (the `agy` child gets neither `GEMINI_API_KEY` nor `GOOGLE_API_KEY`). Images and reference edits try Codex (local CLI), then Antigravity, then Grok (local CLI); `--route antigravity-cli` names it, `resolve --kind image` reports it, and `providers.order` may put it first. It makes no video.
- The run (`cli_media.py image --route antigravity-cli`, recipe `agy-stream-image/1`): `agy --input-format stream-json --output-format stream-json --mode accept-edits` in a fresh hidden folder beside the output folder (never the project root), with one stream-json message on stdin that asks for one call of the image generator with the art direction verbatim and names the reference copies (up to 8) by absolute path, in order. The agent may use its image generator once, read its folder and wait for the subagent; a command, a file edit, the web, MCP, another kind of subagent or a second image stops it (`UNEXPECTED_TOOL`, `TOOL_LIMIT`). The image is the file the answer names, else the newest image written after the run started in the run's own `brain/<conversation>/` folders, else in any of them; nothing else under `~/.gemini` is read. agy's JPEG is published as `generated.png` (the JPEG's hash and size are kept in `job.json` `adoption`), and the result names the conversation (`conversationId`) and the agent's model (`agentModel`). Sign-in, quota, timeout and missing-image failures have the usual codes; `resume --run <id> --adopt` takes the image of a run that timed out from its own conversation folders.
- Settings: `FORGE_AGY_EXE` (the `agy` executable, else PATH), `FORGE_AGY_HOME` (agy's own folder, default `~/.gemini/antigravity-cli`) and `FORGE_AGY_MODEL` or `"models": {"antigravity-cli": "<id>"}` in the user config file (the agent's model, passed as `--model`; unset, agy's own default).
- `forge_doctor.py` finds `agy` (`agy --version` only; it never runs `agy models`, which asks the server), shows `antigravity-cli:image_gen` in the CLI ladder and the route in ROUTES with its subscription note and how to sign in (open `agy` once in your own terminal); `--verify-route antigravity-cli --execute` records its proof ahead of time.
- Contracts: `antigravity-cli` is a route of `job_v2`, `ledger_line_v1` and `route_proofs_v1`; a CLI run may record `conversationId`, `conversations` and `agentModel`, `home` `AGY_HOME` and an adoption source under `AGY_HOME/` or `AGY_RUN/` with `locatedBy` and `converted`.

- **Pixel motion** (`pixel_motion.py`): `prepare` gives an action that reaches out (attack, cast, guard, hurt, victory, defeat) its room by itself: the largest scale that leaves half the sprite's height free above the head and half its width on each side, the feet as low as the canvas allows, the work region as wide as the canvas holds (`room`); a sprite too tall for that at 5 px a cell keeps 5 px with at least a fifth of its height above and a warning (before, a blade left the picture at a scale of 9 with 11 cells free). `finish` takes an idle's loop of at least one second (`--shortest` default: one second for an idle, 10 frames otherwise; a loop of 0.42 s was picked before) and locks an idle's body (`--body-lock auto`, `--body-box`): where a drawing and the sprite are both opaque, away from what moves and not the head, the drawing takes the sprite's colours, the sprite placed where the figure stands so a bob keeps its bob (a dragon's idle: 12.9 to 4.6 percent of its cells changing between drawings). Without `--pick`, an action's picked frames move to the sharpest frame within two that does not touch the room's edge, and the last to the frame after the motion most like the stance (`picked.moved`; on the test attacks no picked frame is cut off any more). A held action (a victory) keeps its pose at the end; a frames record without its frames' faults still has its end steered.

- **A pixel idle from a clip keeps the figure**: `prepare_i2v_input.py --pixel-art --action idle` (what `pixel_motion.py prepare --action idle` runs) asks for the figure exactly as in the first frame, only what already hangs loose on it (its own hair or tail, the ends of its own clothes) swaying by one big pixel, nothing added, and the clothes keeping their shape, instead of breathing clearly visible with the cloth following (named as examples, a scarf or ribbon end was given to a robot that has none). On two original characters the finished idles differed from the sprite on 28 and 29 percent of its cells with the old words and on 10 and 12 with the new ones. `frames` records each frame's `drift` and a summary, `finish` the finished drawings' `drift` (after the locks) and the clip's (`clipDrift`); an idle over 15 percent gets a warning that points to `breath` or a new take. `finish` gives an idle cycle the sprite's breath on the clip's drawings (`--breathe auto`, the default; `on` for any loop, `off`): in the loop's second half the upper part, with the clip's swaying loose ends, is one cell lower and the feet stay (`breathe_drawing`, the row `breath` takes out), so the body moves with the sprite's own pixels and the clip gives the secondary motion. The prompt linter does not warn the pixel idle for weak amplitude: it is nearly still on purpose.

### Fixed

- `pixel_motion.py finish`: a set whose drawings hold only the sprite's own colours, none near the key, is packaged again with the residue gate's recorded override when the gate refuses it: the edge cells it counts are a colour of the sprite that leans to the key, not key (two test attacks had 1.2 and 1.3 percent against a limit of 1). `keyResidue` in `motion.json` and the result says so.
- The grid of a free "pixel art" picture (`forge_pixelgrid.snap_picture`, used by `pixel_look.py master`) is found with an FFT of the picture's raw edge profiles and a comb: the strongest rhythm between 3 and 80 px, a harmonic doubled back, an axis that came out a whole multiple of the other divided (an image model's blocks are square), then fitted to a few thousandths of a px. The finest strong autocorrelation period, used before, read a redraw on cells of 8 px at half size and a free drawing of about 5.6 px squashed; on the four test pictures of 2026-12 (cells of 5.7, 5.6, 8 and 7 px) the new finder is right on all four, the old one on two. It stays as the fallback when the FFT finds no clear peak; the result says `finder` (`fft`, `autocorrelation` or `given`) and `master` records it.
- `pixel_look.py pose` and `view` with `--new-colours 0` failed (`count is at least 1`); a change now takes the master's nearest colours and adds none (`forge_pixelgrid.to_palette` with `extra` 0), so a part changed on a 48-colour master keeps it at 48.

## 0.6.0 — 2026-11-13 — pixel looks and the host API

Plugin version `0.6.0`; QA envelopes record `tool.version` 0.6.0. Everything from 0.5.0 carries over. One behaviour changes for whoever reads exit codes: a tool that publishes a result whose QA failed now exits 4 instead of 1 (the host API, below).

### Pixel looks (opt-in)

A new, opt-in route for characters as classic small pixel sprites that follow a reference picture. Nothing else changes: the HD, pixel and hibit finishes, their defaults and their outputs are untouched (no existing script was edited), and nothing here runs unless it is asked for.

The look is never described in words: one sprite the user likes is the reference of the whole cast, and the prompts fix only the format. A figure is drawn alone and large, read on its own grid, and its outline is closed by rule (the master); every pose and view is then made from that master on the master's own lattice, so the build cannot change between an idle and an attack.

#### Added

- **`shared/forge_pixelgrid.py`** (numpy only, vendored into generate2dsprite and video2dsprite): the grid of a generated "pixel art" picture is found and followed (`snap_picture`: an elastic walk along the picture's own edges for cells of 8 px and more, one regular lattice that bends for smaller cells), one colour per cell; the small mechanical fixes of a sprite (`lock_palette`, `close_outline`, `drop_key_mixed`, `drop_key_tinted`, `drop_key_near`, `drop_key_holes`, `ink_key_mixed`, `drop_key_spill`, `remove_islands`, `fill_single_holes`); a master and what is made from it (`rule_outline`, `fewer_colours`, `feet_runs`, `boots`, `fit_lattice`, `read_lattice`, `lattice_phase`, `to_palette`: the outline closed by rule with the line drawn outside a bare lit cell, colours brought down by k-means in OKLab so that every hue keeps a place, the feet of a figure whatever it holds, a known sprite found again in a picture that shows it enlarged, a second figure read on its own lattice); and video frames read on a known lattice (`lattice_shift`, `snap_frame`, `unmix_edge`), loops and actions found from the frames (`moving_span`, `find_cycle`, `pick_cycle`, `pick_motion`) and the `head_lock`.
- **`generate2dsprite/scripts/pixel_look.py`** (`ask-master`, `master`, `ask-cast`, `cast`, `ask-pose`, `pose`, `ask-view`, `view`, `lineup`): `ask-master` writes the prompt that draws the liked figure again, once and large, on a key colour it does not have; `master` turns the picture into the 1x sprite with a review picture, the sprite on three grounds and the sprite on an exact grid; `ask-cast` and `cast` make every further character beside the first master in one picture, so that it keeps the pixel size and stands as tall (drawn alone it comes back a tenth to a quarter taller); `ask-pose` and `pose` make a weapon or a pose as "the master reproduced with one change" and take only the changed cells; `ask-view` and `view` draw a side or back view beside the master in one picture and read it with the master as the ruler; `lineup` puts the master, the sprites and every drawing of the motion sets on one ground line and reports the heights. `master` keeps the proportions the figure has in the picture: an image model's blocks are often a tenth to a fifth taller than wide, and one pixel a block gave a figure that much flatter than its picture, so the rows that show least are doubled (`forge_pixelgrid.add_rows`, `add_columns`, `doubling_cost`: nothing is redrawn and the outline stays one cell thick; `--proportions blocks` gives one pixel a block as it comes). `--outline drawn` on `master` and on the ask commands is for a look without an outline: the edge is kept as the picture has it. With `--colors` of 16 or fewer, hue counts more than lightness and every colour is one the picture had (a very small look with a few flat colours). No hand pixel; a take that misses is generated again.
- **`video2dsprite/scripts/pixel_motion.py`** (`prepare`, `frames`, `finish`, `measure`, `breath`): `prepare` wraps `prepare_i2v_input.py --pixel-art` with the feet as the root, takes the key colour the sprite's own edge leans to least, and adds the paragraph that tells the model to keep the pixels (`--outline drawn` for a look without an outline); `frames` reads every frame back on the sprite's lattice (the first frame's, kept for the whole clip: a picture that comes back a few px beside the job's place, to either side, is found, and the first frame decides on which cells the sprite lies) and palette; `finish` picks one cycle, an action or named frames, cleans them (the sprite's own head put back where it fits, islands, single holes, the closed outline), trims them, and writes the drawings, a strip, a forge-frame-selection v2 and an `animation.json` 3.0 package with nearest sampling; `measure` reads a walk before it is picked (footfalls or, when a blade drags in front, toe-offs; a staff on the ground left out; the step checked against the lags at which the clip is like itself; frames that only repeat; the ground speed; the pair of steps to take; and the legs enlarged to look at); `breath` makes an idle from the sprite itself by one cell.
- `references/pixel-looks.md` in generate2dsprite: the route, the commands, what the user accepts and when, and its limits. SKILL.md of generate2dsprite and video2dsprite name the route as an option on request.
- The pixel-looks section in the five READMEs and its showcase in `src/pixel-looks/`: our own cast (a swordsman, a mage, a skeleton knight and a frost dragon), made with these commands on 2026-11-12. `battle.gif` is a fight of 14 sets and 168 drawings, rendered at 1x and shown at 2x, on a plate that is a generated painting brought down to 384x216 and 40 colours (not a pixel-looks output); `cast.gif` and `sets.gif` show the sprites and their sets at 2x; `kael-picture.png`, `kael-plain-resize.png`, `kael-master.png` and `closeup.png` put the picture an image model painted beside a plain resize of it and the 1x sprite read from it.

#### Measured (2026-11-12 run)

- The swordsman's generated picture: 1254x1254, 88,410 colours in the figure, blocks of 15 to 30 px. Resized plainly to 33x55 it keeps 1,033 colours (nearest) or 1,275 colours and 413 soft pixels (bilinear); `pixel_look.py master` gives 33x55, 48 colours and no soft pixel (2.5 KB).
- The cast drawn beside it: a mage 45x56, a skeleton knight 50x55 and a frost dragon 87x86, 48 colours each. The sword pose changes 217 cells and keeps 91% of the master. The attack set is 21 drawings picked from 145 video frames; every drawing of the 14 sets has only its sprite's own colours and no soft pixel.

### Host API

What a host such as Agent Game Forge needs to drive the skills without reading their internals. A host can detect these features by their presence (`forge_index.py`, `--progress-file` in `--help`, exit 4) or by the version number.

#### Added

- **Progress files.** `--progress-file <jsonl>` (or `FORGE_PROGRESS_FILE`) on `master_still.py generate` and `edit`, `sprite_set.py run`, `finish_frames.py hd|pixel|hibit` and `engine_export.py package|verify`: one JSON line per stage change, `{t, tool, stage, done, total, message}`, appended and flushed while the tool runs (`progress_line_v1` in the new `shared/schemas/host.schema.json`; `forge_core.Progress`). The last line is `done` when the tool got to the end of its work, whatever its exit code says about the result (0, 3, 4, or 1 for a sprite set that packaged nothing), or `error` when it stopped on an error (exit 1). Stdout keeps its one summary line; an unwritable file prints one warning and never fails a run; child tools never inherit the variable, so one file holds one tool's stream.
- **Asset index.** `forge_index.py scan <dir> [--output <new file>]` (canonical `shared/forge_index.py`, stdlib only, read-only, vendored into generate2dmedia, generate2dsprite, video2dsprite and generate2dmap) prints one `forge.asset_index.v1` JSON line: masters (`master.json`), sprite sets (`set_plan.json` + `set_state.json`: per action its status, takes, chosen take or window, the agent's accept, and the package of the chosen take with `packageTake`, `packageTag`, `animation.json`, poster, `reviewStatus` and verify result), FX (`fx.json`, route A pixelfx or route B image), plates (`plate.json`) and map bundles. A package recorded for another take or window than the chosen one (after a retake, or an accept of another take or window) is never reported as the action's package: it is `previousPackage`, and package, manifest, poster, `reviewStatus` and verify are null. A set is read holding its `set_state.lock` when the file exists (waiting up to 10 s, never creating it). Paths are relative to the scanned folder and never leave it (a document path with `..` or a link that leads outside is left out with a warning; `indexPath` in the contract); staging, orphan and set-aside folders are skipped; unreadable documents become warnings.
- **`engine_export.py review --package <dir> --review <verdict.json>`** records a review verdict in an existing package without re-encoding: the verdict must bind to the package's inputDigest or its selection (stale and `fail_regenerate` verdicts are refused, as in `package --review`), every media file must still match its manifest sha256, and `animation.json` (`reviewStatus`, the QA `review_verdict` check and status), `animation-qa.json` and `provenance.json` (`review`, `reviewHistory`) are rewritten together; `verify-qa.json` is re-bound to the new manifest and says so in `manifestUpdates`. `validate_animation.py --require-review --require-verify` passes on the result. The writes are ordered (`animation.json` before `verify-qa.json`) so that recording the same verdict again after an interruption finishes the job: a lagging `verify-qa.json` is re-bound when the media it judged are unchanged, and the review is not recorded twice.
- **Contracts** for the documents a host reads: `master_v1`, `pixelfx_v1` (fx.json route A) and `hibit_fx_v1` (route B) in `sprite.schema.json`; `finish_v1`, `sprite_set_plan_v1` and `sprite_set_state_v1` in `video.schema.json`; `hibit_plate_v1` in `map.schema.json`; `asset_index_v1` and `progress_line_v1` in the new `host.schema.json` (vendored like the others). Each has valid and invalid fixtures, and the tests validate real producer output against them.
- `forge_core.EXIT_PUBLISHED_FAIL` (4), `forge_core.file_lock` (an exclusive lock on a sidecar file across threads and processes, re-entrant per thread, with a timeout), `forge_core.child_env_without_progress`, `forge_core.replace_file` and `forge_core.json_bytes`.

#### Changed

- **Exit 4 = published with status fail.** A tool that publishes its output for inspection although its QA status is `fail` now exits 4 instead of 1 (D26), so a host can tell "look at the published report" from "nothing usable was written". Exit 1 always means an error or a refusal that published nothing (`--strict` / `--strict-qc` included); validators that only print a verdict, without writing a report, still exit 1; `forge_doctor.py` keeps exit 1 for a FAIL check. The tools: generate2dsprite `master_still.py generate|edit` (every take failed), `sheet_qc.py`, `fx_pixelfx.py render`, `hibit_fx.py pixelize`; video2dsprite `finish_frames.py lineup` and `sprite_set.py run` (some actions packaged, others failed; a run that packaged nothing still exits 1); generate2dmap `validate_stage.py`, `extract_scene_lights.py`, `edit_locality_check.py`, `scene_layout_guide.py`, `scene_motion.py` (`build --allow-seam-fail`, `qa`), `extract_terrain_tiles.py`, `extract_platform_strip.py`, `conform_background.py`, `validate_layout.py` and `validate_chunks.py` (with `--output-dir`), `map_nav.py check --publish-on-fail`, `validate_parallax.py` and `map_bundle.py validate` (with `--report`), `build_scene_preview.py --verify`, `hibit_plate.py`; codeart2d `render_pixelspec.py`, `svg_render.py render`, `rig_animate.py`, `fx_build.py`, `autotile_build.py`, `layout_build.py`, `parallax_build.py`, `ambient_bake.py` and `pixel_qa.py` (when its report or review sheet was written). The SKILL.md command sections and the references say so.
- **`sprite_set.py accept` writes the verdict into the package.** An accepted take that is already packaged gets a `review_verdict.v1` (bound to the package's inputDigest, the reviewed sheet as evidence) recorded in place by `engine_export.py review`, so its `animation.json` says `reviewStatus: "accepted"` at once; a take packaged later gets a verdict bound to its selection, passed to `engine_export.py package --review`. The accept summary carries `reviewStatus` and `package`; `set_state.json` records the verdict file.
- **`set_state.json` is locked.** `run`, `review`, `accept`, `retake` and `report` read, change and write it under `set_state.lock` (every read too, so no verb holds the file open while another replaces it; `forge_index.py scan` takes the same lock); `accept` and `retake` bump the action's `agentRevision`, and a run that read the state earlier adopts their decisions (accepted, round, chosen, status, fixes, per-take verdicts, the latest review) before every save. An accept or retake made while a run works is no longer overwritten by the run's next save. The run summary's `package` is the chosen take's only (null after a retake).
- **Atomic JSON replaces wait for Windows readers.** `forge_core.write_json(no_clobber=False)` (set_state.json, the package documents `engine_export.py review` rewrites) retries a rename that a reader holding the file open makes fail with WinError 5, for up to 2 s, instead of failing the run: a host that indexes a folder while a run works (for example on file-system events) can no longer abort the run's save.
- **Grok children are isolated from the user's home.** Every `grok` child (`cli_media.py` headless image and edit, ACP video, the doctor's `--version`) runs with `HOME` and `USERPROFILE` on an empty folder the Forge owns (`%LOCALAPPDATA%\agent-sprite-forge\grok-home`, `$XDG_STATE_HOME/agent-sprite-forge/grok-home` elsewhere, `FORGE_GROK_ISOLATED_HOME` to override), `GROK_HOME` on the real `~/.grok` (sign-in, sessions, skills) and `GIT_CONFIG_GLOBAL` on the real `~/.gitconfig` when it exists. Grok loaded the user's Claude Code plugins from `~/.claude` despite `GROK_CLAUDE_*_ENABLED=false` (a real Telegram bot plugin was started); it no longer sees them.

#### Fixed

- The spend ledger (and a route proof's `jobDir`) recorded the `.<name>.stage-XXXX` staging folder a caller such as `master_still.py generate` ran the job in, a folder that is gone once the caller publishes; it now records the published folder (`media_ledger.published_dir`).
- `fx_pixelfx.py` (colours, alpha levels) and `hibit_plate.py` (lone pixels) wrote QA checks with status `info`, which the common `qaCheck` contract does not allow; those measurements are now `skipped` checks with their value and a null threshold, as the contract describes. The `fx.json` and `plate.json` documents 0.5.0 wrote carry `info`; `pixelfx_v1` and `hibit_plate_v1` accept it as a legacy check status (fixtures `*.legacy-0.5.0.json`), so a host can validate existing projects.

## 0.5.0 — 2026-11-07 — the hibit style

Plugin version `0.5.0`; QA envelopes record `tool.version` 0.5.0. Everything from 0.4.0 carries over unchanged.

### Added

- **Hibit finish: real pixel art from flat AI art.** `shared/forge_hibit.py` (vendored into generate2dsprite, video2dsprite and generate2dmap): k-means++ palettes on luminance-weighted RGB, majority-vote downsampling with temporal hysteresis, lone-pixel cleanup that keeps contrasting features, an outline colour taken from the image (the dominant saturated hue at OKLab L 0.22), shade maps, plate pixelization.
- `master_still.py --finish hibit`: flat lineless cel-shaded masters (at most 3 tones per material, no outlines), the input the finish wants.
- `finish_frames.py hibit`: one palette per character learned from the SOURCE pixels (16 colours by default), 8x8 supersampled majority vote (`--coverage 0.45`), hysteresis (the previous colour kept while it holds 80% of the winner), `--outline auto|#RRGGBB|selective|dark|none`; `palette.json` names the outline colour so a character's other clips reuse palette and outline with `--palette`. finish.json records a `hibit` block; flicker is measured against the same majority without hysteresis.
- `sprite_set.py plan --finish hibit`: 80 px heroes, 12 fps, the "clean flat lineless cel-shaded" motion style, no colour lock, nearest-sampled packages.
- `generate2dmap/scripts/hibit_plate.py`: 480x270 hibit backgrounds with a 14-colour palette (or a shared `--palette`), a paper-cut smoothing pass, `palette.json` and `shade-maps.json`.
- Hibit FX on two routes, picked by `fx_pixelfx.py check`: **A**, `generate2dsprite/scripts/fx_pixelfx.py` (`check`, `list`, `render`) renders effects from the user's own clone of [pixelfx](https://github.com/patch-gg/pixelfx) (Patch, MIT; never vendored) with `--ramp` recolouring, `--snap` to a palette, binary alpha by default (pixelfx's additive glow exports as near-black translucent pixels), `fx.json` provenance and `CREDITS.txt` with pixelfx's license and notice; **B**, `generate2dsprite/scripts/hibit_fx.py pixelize` turns an image-generated 2x2 FX sheet, registered by `process --scale-strategy registered`, into hibit pixel art.
- `THIRD_PARTY_NOTICES.md` and third-party credits in the five READMEs; `references/hibit.md`; the hibit showcase in `src/hibit/` (Pip's Star Grove demo, both FX routes, gameplay recordings).

### Measured (2026-11-06 live run)

- Pip (fox mage, 80 px; idle, walk, cast, hurt) and a magma slime (48 px; idle, crawl, attack) from Grok image-to-video clips: 16 learned colours plus the outline; the hysteresis removes 32-40% of the noise flicker on Pip's clips and 10-24% on the slime's; auto outline #380500 for both, #002131 for Forge Bot.
- The same game with both FX routes: route B keeps the whole scene on 65 colours with 4 frames per effect; route A brings 16-91 frames per effect and about 6,700 colours (pixelfx light blending, effects not snapped).

## 0.4.0 — 2026-10-06 — the big upgrade

One integrated release of the five skills (plugin version `0.4.0`). Not yet tagged; tagging and publishing are the owner's. Measured numbers come from the repository's fixtures and the 2026-10-06 live runs ([docs/validation-2026-10-06.md](./docs/validation-2026-10-06.md)); what the measurements do not prove is in [docs/known-limitations.md](./docs/known-limitations.md).

### Highlights

- **Image generation first, code art last.** Every generated image and clip goes through one command, `generate2dmedia/scripts/route_media.py`. It tries a configured API key first (OpenAI, Google Gemini, xAI, BytePlus ModelArk, fal.ai; a configured key is the owner's consent, so there is no per-call question), then the user's own signed-in CLI (the Codex CLI's `image_gen`; the Grok CLI's one-shot image or edit; Grok image-to-video in ACP mode), and only then answers `{"status":"no-route","fallback":"codeart2d"}` (exit 3). `codeart2d` draws only when the user asks for code-drawn art or no route exists, and the art is always disclosed as code-drawn.
- **One approved master still per character.** `generate2dsprite/scripts/master_still.py` (`prompt`, `generate --takes N`, `edit`, `pad`, `approve`) writes the prompt, generates takes through `route_media.py`, fixes a near-miss by edit ("THE ONLY CHANGE: ..."), pads the chosen still to the class framing (a hero is 788 px tall on 1024x1024) and writes `master.json`, which every motion step reads.
- **A whole sprite set from that still.** `video2dsprite/scripts/sprite_set.py` (`plan`, `run`, `review`, `accept`, `retake`, `report`) makes one image-to-video clip per action (idle, walk, run, attack, jump, hurt; cast, guard, victory, defeat on request), with per-action canvases (jump 3:4 with headroom, attack 16:9), numeric gates on every take, up to 3 automatic takes with fix clauses, soft-matte keying (one matte profile per character), registration, loop selection or one-shot retiming, the finish and verified packages. `run` resumes and never generates a clip twice; the agent looks at every review sheet before it accepts an action.
- **Finish: HD by default, pixel on request.** `finish_frames.py hd` keeps one scale per character from the master's rest pose (premultiplied area downscale on a grid pinned to the feet, clean alpha; never nearest, never an upscale). `finish_frames.py pixel` is bold pixel art: a crisp 4x4-cluster downscale, a light contrast and saturation lift, at most 32 colours from a spaced palette (no near-duplicate shades), lone-pixel cleanup that keeps eyes, a 1 px selective outline and binary alpha. The 48x64 fox run of the 2026-10-05 cold test, redone as master still → Grok clip → pixel finish: 594–709 colours per frame become 16–19, 199 alpha levels become 2, 732 lone pixels per frame become 75.
- **HD colour lock.** `colour_lock.py` and `finish_frames.py --colour-lock MASTER` hold every design colour on the master's in OKLab (chroma only, lightness kept, still pixels smoothed over time); `sprite_set.py` turns it on for every action. On Aria's run loop: hue flips 352 → 170 per frame pair, region chroma spread 0.0059 → 0.0012, boot chroma step 0.024 → 0.003.
- **One-shots retimed to game length.** Image-to-video plays a short action in slow motion. `retime.py --auto-oneshot` finds the motion's onset, holds and settle, cuts the frozen holds, pins the keys (the hit with a hit-stop, takeoff, land) and compresses the rest; `sprite_set.py` does it by default (attack 0.7 s with the hit at 40%, jump 0.9 s, hurt 0.5 s, cast 0.9 s). Aria: attack 4.1 s → 0.7 s (hit at 292 ms), jump 5.3 s → 0.9 s, hurt 3.9 s → 0.5 s.
- **QC recalibrated on real takes.** The gates were re-fitted on 42 labelled takes from the live run: identity only warns unless the design is lost, a colour-bleed gate, a timing gate for one-shots, the run's feet gate on a half-second median. Good takes wrongly rejected: 18 of 24 → 0 of 24 (precision 0.42 → 1.00; recall 0.72 → 0.50).
- **Five API providers behind one adapter layer.** `media_providers.py` with one capability record per model (`references/capabilities.json`): OpenAI GPT Image, Google Gemini, xAI Grok Imagine (image and video), BytePlus Seedream and Seedance, and fal.ai (Kling v3, Veo 3.1, Luma Ray, MiniMax, Wan, Vidu, LTX for video; four reference-edit image models).
- **Soft-matte keying, no purple fringe.** On the same Grok clip, old keyer vs 0.4.0: outer-ring fringe 0.704 → 0, opaque key pixels leaked 7,780 → 0, keying 271 s → 44 s for 145 frames.
- **Windows fixes.** Codex edits work on Windows (run folders the Codex sandbox can read), locked partial files are cleaned up with a retry, a CRLF checkout reads the prompt library, and every CLI runs under cp1252/cp950 consoles (details under Fixed).
- **No CI.** The repository ships no CI workflow; the suites run locally (`python -m pytest -q`, `node --test "tests/js/*.test.mjs"`, `python tools/vendor_sync.py --check --strict`, `python tools/check_links.py`).
- **Hosts.** Claude Code plugin (`.claude-plugin/`), plus the Codex and Grok folder installs with a backup and a drift check.

### Added

**Repository and contracts**
- Frozen JSON Schema 2020-12 contracts for all five skills in `shared/schemas/` (common, sprite, video, map, codeart, media), vendored into each skill's `references/schemas/` and validated by the standard-library evaluator `forge_schema`.
- Shared libraries with one canonical copy in `shared/`, vendored into the skills and kept byte-identical by `tools/vendor_sync.py` (sha256 test): `forge_core` (publication, image loading, components, alpha hygiene, anchors, premultiplied resampling, frame timing, seam reports), `forge_matte` (keyers), `forge_av` (ffmpeg probes and encoders), `forge_palette` (OKLab palettes), `forge_nav` (collision rules).
- Claude Code plugin: `.claude-plugin/plugin.json` and `marketplace.json`; `claude plugin validate --strict .` passes.
- `tools/install_skills.py` (backup, sha256 manifest, `--check` drift report, never ships bytecode) and `tools/check_links.py`.
- Real regression fixtures with `tests/fixtures/real/PROVENANCE.json`; pytest markers `perf`, `bench` (opt-in), `ffmpeg`, `node`, `resvg`, `e2e`; an end-to-end smoke over five pipelines and a JS/Python collision parity test.

**generate2dmedia**
- `route_media.py`: `image`, `video` and `resolve` over the route order above; `--route auto|api|local|<one route>|fal:<endpoint>`, `--model`, `--tier draft|standard|hero`, `--provider-option`, `--keyframe`, `--last-frame`, `--transparent`; a route that cannot take the request is skipped with the reason, and a request is adapted with a note (a video length snapped to one the model renders, a last frame the route cannot pin); account-level refusals pass to the next route, while a moderation refusal or an outcome that may have cost money stops at once. One ASCII JSON line (`status`, `route`, `artifact`, `sha256`, `estimateUsd`); `no-route` exits 3. `FORGE_ROUTE_MEDIA_FAKE` is the test seam.
- `media_providers.py` and `references/capabilities.json` (verified 2026-10-06 against the vendors' documentation): OpenAI (`gpt-image-2.5-sunburst` default, native transparent background, 16 references; `gpt-image-1` refused), Gemini (`gemini-3.1-flash-image`, `gemini-3-pro-image` for hero masters, 14 references), xAI (image edits with 5 references; `grok-imagine-video-1.5` with a last frame and up to 4 keyframes, the 1.5 Lite draft tier, actual cost from usage), BytePlus ModelArk (`ARK_API_KEY`: Seedream 5.0, Seedance 2.x with first and last frames), fal.ai (`FAL_KEY`: CDN uploads before the paid request, curated parameter maps for Kling v3, Veo 3.1 padded to 16:9 with the crop recorded, Luma Ray 3.2, MiniMax H3, Wan 3.0, Vidu Q3, LTX-2.5, and four reference-edit image models). Keys come from the vendors' variables or one user config file (`%APPDATA%\agent-sprite-forge\config.json`, `~/.config/agent-sprite-forge/config.json`) with an optional `providers.order` and per-tier `models`; they are read in-process only and never printed, logged, written or passed to a child process.
- `media_mp4.py`: every clip loses its audio locally before it is published; the download is kept as `provider-download.mp4`.
- `forge_doctor.py`: capability check with the Codex/Grok CLI readiness ladder (PRESENT, AUTH_MODE, TOOL_EXPOSED, VERIFIED) and a ROUTES block (each provider configured yes or no, local readiness, the resolved order); reads no credentials.
- `cli_media.py`: local routes `codex-cli` (image, up to 8 references), `grok-cli` (image, edit), `grok-acp` (image-to-video, 6 or 10 s), provenance checks, `resume --adopt`, `adopt --codex-thread` (supersedes draft PR #5; thanks to its author), `batch`.
- Spend ledger `.forge/ledger.jsonl` and `media_ledger.py`; opt-in caps `--budget-usd`, `--max-calls`, `FORGE_MAX_PAID_REQUESTS`, `FORGE_SESSION_IMAGES` / `FORGE_SESSION_VIDEOS` (no default caps); estimates from `references/prices.json`; job.json receipts; `batch` for paid jobs; `--base-url` with `--allow-custom-base-url`; `--upload-url` for xAI zero data retention (field name unverified).

**generate2dsprite**
- `master_still.py` (see Highlights): class framings for hero, mob, boss and prop; FIRST identity reference and SECOND style reference; fakes recorded and warned so a fake take is never mistaken for a real generation; `references/master-still.md`, `references/prompt-rules.md` rewritten around the recipe.
- `process`: `--scale-strategy registered`, `--pixel-scale` / `--logical-pixel`, `--grid-rounding nearest`, `--pad-to-grid`, `--anchor-mode`, `--alpha-hygiene`, `--key-quality auto|soft|hard|dominance`, `--key magenta|green|blue`, `--direction-order`, `--profile-override`; pipeline-meta `qa`, `provenance` and a `key_ring_spill` warning.
- `sheet_qc.py` (`spill` before slicing; `frames`: identity, NEAR/FAR alternation, drift), `scale_frames.py` (one scale and root, never clamps), `plan_guide.py`, `references/action-recipes.md`.
- `build_animation_clips.py` v2: 60 Hz ticks with drift-free integer ms, events, keys, entry frame, stride, transition hints, hit-stop, review sheets (filmstrips, onion skins, turn test, dissolves) and lints. `assemble_frames.py`: chroma keying, one crop-box schema, spill check and `--slice ownership`, `--loop-overlap K --ambient`.
- `palette_tool.py` (`build`, `apply`, `lock`, `luts`, `variants`, `quantize-seq` with temporal hysteresis: -46.4% noise flips on a real game clip) and `pixel_reduce.py`.
- `export_engine.py`: Aseprite JSON, Godot SpriteFrames and AnimatedSprite3D with an engine mapping table.

**video2dsprite**
- `sprite_set.py` (see Highlights) and `references/motion-prompts.md` (per-action prompt templates and a failure-to-fix clause library); `plan --matte-profile` keys every clip of a character the same way; a pixel character shares the scale-reference action's palette; `--fps` fractions and `--frame-ms` (12.5 fps gives exact 80 ms frames), `--colors`, `--outline`, `--canvas`, `--canvas-anchor`, `--no-colour-lock`, `--oneshot-timing auto|source`, `--oneshot-ms`.
- `finish_frames.py` (`hd`, `pixel`, `palette build`, `lineup`; see Highlights): `--scale-ref` for the other actions of a character (clamped to ±3%), `--display-sizes`, `--canvas WxH [--canvas-anchor X,Y]` fixed cells, `--indexed-sheet`, cast line-up sheets with size rules (hero, mob, boss, spirit), QA with flips per frame pair, specks removed and binary alpha. `--downscale box --contrast 1 --saturation 1 --outline none` gives the plain pixel finish; `--shade-gap 0` turns off the palette spacing.
- `colour_lock.py` (`measure` reports hue flips and region spread) and `finish_frames.py --colour-lock MASTER|rest`.
- `retime.py --auto-oneshot` with `--key NAME=SRC@F[+HOLDms]`, `--event-source` and fractional `--output-fps` (`25/2` gives exact 80 ms frames).
- Soft matte keying (`--matte soft|dominance|binary`), `--key auto`, pocket removal, `--despill-mode auto`, `--protect-color`, `--reference`, `--temporal-stability`, `--workers`, `matte-report.json`; `triage` and `key-plan` verbs; `--matte-profile`.
- `prepare_i2v_input.py` and `register_clip.py` (`apply`, `qc`, `profile`, `palette-repair`): registration by construction, padding contract, feet/x/hip locks, actor and fx profiles. `prepare_i2v_input prepare --master-key` keys an opaque master on a flat magenta, green or blue backdrop (recorded as `masterKeying`); `video2dsprite.py clean` also accepts `raw_*.png`.
- `gait_loop.py` (`select` with half-period guard, idle/hover loops; `measure-stride`), `retime.py` (spans, impact/hold, three-key map, ticks, loop-policy rules), `animation_review.py select`.
- `engine_export.py` CLI (`package`, `verify`, `doctor`): animation.json 3.0, mobile packed tiers, loop-aligned closed GOPs, hash-bound `verify-qa.json`. `validate_animation.py` with 27 rules.
- `references/runtime/forge-runtime.mjs` (distance-driven walk, hit-stop, transitions, fixed-step loop) and `packed-alpha-webgl.mjs` (WebGL compositor with CPU fallback).

**generate2dmap**
- `extract_prop_pack.py` v2 (anchors, footprints, auto boxes, keep-canvas, world scale, despill), terrain overlays, iso and hex tiles, Wang rows, border check; platform middle variants and surface QC.
- `compose_layered_preview.py` debug overlay, placement audit and plate pan; `validate_parallax.py` pivot, aspect sweep, pixel grid and seam verdicts; `conform_background.py`.
- `map_bundle.py` (`validate`, `hash`), `map_nav.py` (`check`, `query`), `export_tiled.py` (re-render verified at 0 px), `export_godot.py` (Godot 4.3+), `export_ldtk.py` (LDtk 1.5.3), `validate_chunks.py`, `validate_layout.py`, `references/map-presets.md`, `references/engine-maps.md`.
- `build_scene_preview.py` (single-file walkable preview with a route check) and `references/runtime/map-runtime.mjs` (mirrors forge_nav rules N1-N15).
- HD-2D: `validate_stage.py`, `scene_layout_guide.py`, `extract_scene_lights.py`, `edit_locality_check.py`, `build_motion_mask.py`, `scene_motion.py` (`build`, `qa`).

**codeart2d (new skill, the last-resort route)**
- `render_pixelspec.py` (PixelSpec to exact-palette frames per palette variant, clips manifests), `svg_render.py` (`render`, `lint`, renderer `doctor`), `pixel_qa.py`.
- `rig_animate.py`: SVG rigs with FK, two-bone IK and a ground constraint; 0 px planted-foot drift on the hero example.
- `fx_build.py` (slash, sparks, ring, flash, dust, projectile; hit events; `--export-runtime` writes an fx.v1 module) and `fx_verify.mjs`.
- `autotile_build.py`: Wang-16, three-material (81 tiles), blob-47, bevel and flat sets, each with an exhaustive seam proof.
- `layout_build.py` (playable map_bundle.v2 with collision and a reachability gate), `parallax_build.py`, `ambient_bake.py`; examples for every tool.
- `render_pixelspec` warns when a walk/run clip's half-cycle frames are near-duplicates (`half_cycle_duplicates`, silhouette IoU >= 0.95; override `--allow-duplicate-half-cycle`); the summary lists `warned_checks`.

### Changed

- Art routes (owner decision 2026-10-06): image generation is the default art source for characters, creatures, props, icons and FX; characters are animated from one master still with one image-to-video clip per action; sheets are for FX, icons and props. The five SKILL.md files and `agents/openai.yaml` files carry these rules, host notes for Claude Code, Codex and Grok, and a capability check. `codeart2d` and `generate2dmedia` are explicit-only in Codex.
- No default spend caps: a configured API key is consent, local routes run on the user's subscription quota, and every call is a ledger line; caps are opt-in. `generate_media.py` run directly keeps its dry run until `--execute`.
- The HD finish is the default everywhere; the pixel finish is chosen on request (`--finish pixel`, or a pixel master).
- `render_pixelspec --strict-qc` refuses only a `fail` status; a `warn` still publishes and is reported verbatim.
- Requirements: Python 3.10+, Pillow >= 10.1, numpy >= 1.26, scipy >= 1.11 (with a numpy fallback); `requirements-codeart.txt`; `requirements-dev.txt` adds jsonschema.
- Every CLI writes a new output folder through staged, no-replace publication, prints one ASCII JSON line, exits 1 on failure with one `error:` line and 2 on usage errors, and runs under cp1252/cp950 consoles. QA envelopes record `tool.version` 0.4.0. Manifests store relative paths; JSON inputs may carry a UTF-8 BOM.
- Speed: the legacy keyers are vectorised with identical bytes (2048^2 sheet: 22.0 s to 0.23 s); component labelling 2.5 s to 0.03-0.05 s per sheet; video keying 0.34 s per 960x960 frame on four threads.
- `video2dsprite` decodes and encodes through forge_av (functional ffmpeg probes, BT.709 tags, bitexact WebM, edge bleed under alpha).
- The package residue gate counts two-channel key spill only where the key channels stay balanced, so a deep crimson design colour no longer fails it while real magenta spill is still caught.
- Terrain and platform manifests are v2 (relative paths, QA envelopes); terrain tiles are RGBA. `--edge-policy seamless` now changes processing and gates wrap seams.
- `packed-alpha-runtime.js` wraps the WebGL compositor and keeps its API.
- `generate_media.py` prints scrubbed provider errors; image submit timeout 300 s.

### BREAKING

Each new default has a legacy switch where one is possible; v1 documents remain readable.

| Area | New default | Legacy switch |
| --- | --- | --- |
| sprite process | 8-connected components | `--connectivity 4` |
| sprite process | anchor = bottom edge of the lowest stable row | `--anchor-mode legacy-p98` |
| sprite process | alpha geometry threshold 16 | `--alpha-geometry-threshold 0` |
| sprite process | alpha hygiene `both` for native-alpha input | `--alpha-hygiene none` |
| sprite process | unknown `--mode` fails; `sheet` needs rows/cols | none (bug fix) |
| sprite process | profile/flag conflict is an error | `--profile-override` |
| sprite process | fractional nearest scales refused | `--legacy-fractional-nearest` |
| sprite process | `--key-quality auto` (soft for chroma + lanczos) | `--key-quality hard` |
| sprite process | pipeline-meta v2, scale profile v2 | v1 profiles still read |
| sprite process | `--align bottom` is a deprecated alias of `feet` | none |
| sprite process | `preserve` samples every cell on one shared grid (frames differ from 0.3) | none |
| sprite process | opaque multi-cell grids refused (use `assemble_frames.py`); `build-godot-bundle` refuses existing output | none |
| sprite build-prompt | no franchise style text | `--legacy-style` |
| sprite build-prompt | `--write` / `--write-json` refuse an existing file | `--overwrite` |
| assemble_frames | `--sheet` refuses cross-cell spill | `--allow-spill` (better: `--slice ownership`) |
| assemble_frames | `--key chroma` needs a backdrop of the key colour on the border | pass `--key-color` or drop `--key chroma` |
| clips tools | print one JSON line instead of the bare output path; relative paths | none |
| video process | `--matte soft` + pockets + `--despill-mode auto` + alpha hysteresis | `--matte binary --despill-mode off` |
| video process | `--dist` / `--despill` need `--matte binary` | none |
| video (all verbs) | refuse an existing output folder | choose a new folder |
| video frames | raw frames are `frame_000000.png` (0-based) | none |
| video package | fails on key residue | `--allow-key-residue` |
| video package | animation.json 3.0 (every 2.0 key kept); runtimes crop packed alpha at `halfWidth` | none |
| prop pack | refuses an existing output dir; exit 1 when nothing is accepted | new folder |
| prop pack | despill radius 1 for chroma | `--despill-radius 0` |
| prop pack | 8-connected; manifest v2 with `anchor_px` | `--connectivity 4`; v1 readable |
| prop pack | `--min-component-area` auto (scaled to the cell) | `--min-component-area 100` |
| compose | ground-line sort + manifest anchors | `--sort raw-y`, `--anchor px` |
| compose, parallax | refuse an existing output or report file | new path |
| terrain | runtime 3D fields omitted unless given | `--emit-runtime-defaults` |
| terrain | refuses an existing output dir; `--strict-qc` also fails drawn borders and art above a platform surface | new folder; `--max-border-delta 1`, `--surface-tolerance-px` |
| parallax | coverage required for repeated and near layers | `--coverage sky-only` |
| media | `generate_media.py` run directly refuses an identical successful request (`route_media.py` takes a new folder as a new take) | `--allow-duplicate` |
| media | job.json v2; image submit timeout 300 s | v1 jobs resume; `--submit-timeout 180` |
| repo | Python 3.10+, Pillow >= 10.1, scipy added, vendored `forge_*` in skills | none |

### Fixed

- Found by the second live run (2026-10-06, Aria HD set and fox pixel set): `sprite_set` passed the clip length as `6.0` where `route_media.py` takes whole seconds; it gave `finish_frames.py` both `--scale-ref` and `--target-height`; it had no per-character matte profile, so a crimson scarf on a magenta key left tinted boots and a package refused for spill; the old identity floor rejected 18 of 24 good takes; one-shots shipped at the generator's slow-motion speed (attack 4.1 s); the pixel finish kept 155-162 colours per frame and near-duplicate shades.
- Windows: every Codex master-still edit failed with ARTIFACT_MISSING, because `tempfile.mkdtemp` (Python 3.12.4+, CVE-2024-4030) gave the run folder an owner-only ACL that the Codex sandbox users cannot read; `cli_media.py` now makes the run folder with a plain mkdir in the system temporary folder, and ARTIFACT_MISSING quotes Codex's scrubbed answer. `forge_av` retries a partial-file cleanup for up to 3 s instead of failing with WinError 32 on a briefly locked file. `sprite_set` reads `motion-prompts.md` from a CRLF checkout. `forge_doctor` reads the Windows architecture from the environment instead of spawning cmd.exe.
- Grok renders 6 or 10 s only: other lengths failed as a bare GENERATION_FAILED. The `grok-acp` route snaps the request (`durationRequested`, `durationUsed`), and a failed ACP run carries the tool's own scrubbed message.
- Found by the first live validation: `prepare_i2v_input` refused an opaque master; the image-to-video prompt contract took the last noun of `--subject` ("everything behind the scarf"); an agent summarised a WARN QA envelope as "all checks passed" (SKILL.md now requires WARN/FAIL to be reported verbatim).
- Purple fringe and enclosed key pockets (report v2 P0-1, P0-2): on Ryo frames 57-87 visible fringe 8,504 to 0 px per frame, leak 15.3 to 0; frames with pockets 16 of 145 to 0; flicker 9.6 to 3.5 flips per frame pair.
- Packages shipped key residue (P0-3): residue is now refused; the old forge-cycle packages (70-83% ring spill) fail the gate.
- Invalid loop candidates (P0-4): six of eight old helper candidates on the report clip are listed as rejected with reasons.
- Body-scale pumping from alpha-bound registration; motion-killing prompt words are linted.
- Alpha haze drove geometry (S01, DOC-04: 67,907 faint pixels on the fox sheet removed); feet hung 2-3 px below the origin (S14); static-body shimmer (S05); uneven nearest pixels (S06); 16-bit grey turned white and animated input silently used frame 0 (S16); 22-29 s pure-Python keyer (S03).
- Props floated 0-8 px (MAP-02); magenta fringe on props 2,419 to 111 tinted px (MAP-03); raw-y sort drew short bushes over trees (MAP-05); banker's rounding moved props (MAP-21); outputs could overwrite inputs (MAP-22); absolute paths in manifests (MAP-24); hidden terrain runtime defaults (MAP-16, DOC-14); gutters passed strict QC (MAP-10); iso atlases rejected (MAP-11); seam metric failed true joins (MAP-14).
- No engine-usable map data (MAP-01, DOC-05, F-07): validated bundles, collision from data, reachability and Tiled/Godot/LDtk exports.
- A paid image was deleted on volumes without hard links (F-04); a paid success crashed a cp1252 console (F-14); provider error reasons were hidden (F-05, issue #11); the 180 s submit timeout was too short (F-16).
- Codex Desktop images that were not saved locally can be adopted (F-13, issue #4); stale skill installs are detected (F-11); an installed `grok.exe` is no longer mistaken for a video route.
- WSL `/mnt/c` publishing (F-03); `--help` crashed under cp1252 (report v2 P1-1); Pillow 12.3 wrote a corrupt GIF after a blank frame; libwebp 1.6 dropped the alpha flag of cropped previews; ffmpeg 8 left packed MP4 colour tags unspecified; WebM bytes changed on every run.
- Code-art probe findings: complex numbers and NaN in SVG geometry, clipPath id collisions between batched frames, outline gaps after finishing, 2.43 px foot slide, a 4 px shore colour jump between water tiles, and road-to-water sets that forced a grass strip.
- Sprite Sprite3D contract paths did not resolve (S19); Aseprite/Godot timing had no tool (DOC-13); odd-width packed videos were cropped at the wrong half.

## 0.3 and earlier

Grok Build and API video routes, packed-alpha video packaging and the 2026-10-05 audit fixes are described in [docs/upgrade-audit-2026-10-05.zh-TW.md](./docs/upgrade-audit-2026-10-05.zh-TW.md) and [docs/validation-2026-10-05.md](./docs/validation-2026-10-05.md).

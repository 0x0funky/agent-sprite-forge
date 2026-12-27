# Third-party notices

Agent Sprite Forge is MIT licensed (see [LICENSE](./LICENSE)) and bundles no third-party code. One optional
route runs an external project that you install yourself.

## pixelfx

- **Project:** [pixelfx](https://github.com/patch-gg/pixelfx), code-driven pixel-art effects and animations.
- **Author:** Patch.
- **License:** MIT. Copyright (c) 2026 Patch; Copyright (c) 2026 Hugo Duprez.
- **Used by:** `skills/generate2dsprite/scripts/fx_pixelfx.py`, which lists and renders effects for hibit games.
  It runs your own checkout (`--pixelfx <dir>` or `PIXELFX_DIR`, from `git clone https://github.com/patch-gg/pixelfx`)
  with Node.js. No pixelfx code is copied into this repository.
- **pixelfx's own notice** credits:
  - Sprite Fusion's open-source pixel-art VFX (https://www.spritefusion.com/pixel-art-vfx), Copyright (c) 2026
    Hugo Duprez, MIT License: adapted in pixelfx `src/core/sim.js` and the effects that say so.
  - Hollow Crown (https://github.com/rehan-remade/hollow-crown), Copyright (c) 2026 rehan-remade, MIT License:
    adapted in pixelfx `src/core/act.js`.
  - The Patch Pixel font in pixelfx `gallery/fonts` is Patch's own and is **not** covered by pixelfx's MIT
    license. The Forge never uses it.
- **What ships with a render:** every `fx_pixelfx.py render` writes `CREDITS.txt` (pixelfx's full LICENSE and
  NOTICE.md) and `fx.json` (repository, commit, version, license, copyright lines, effect and options) beside the
  frames. Keep `CREDITS.txt` with the frames you ship and credit pixelfx in your game's credits.
- **Disclosure:** rendered effects are code-drawn art by pixelfx, not image-model output; say so when you show
  or ship them.

## Ideas that are older than the Forge

Nothing of anybody else is inside these tools: no code, no words of an order, no picture. The ideas they stand on
are common property, and we do not call them ours:

- **Key drawings first, the drawings between them afterwards** (`painted_motion.py`) is how animation has been drawn
  for about a hundred years, and many projects ask an image model for a sheet of key drawings.
- **A thing as a pile of flat slices that is turned slice by slice**, often called sprite stacking
  (`solid_forms.py slices`), is an old trick of 2D games with many free libraries.
- **A plain posed figure as a guide for an image model** (`eight_ways.py`) is common practice as well: image models
  have been led by poses since [ControlNet](https://arxiv.org/abs/2302.05543) (2023). The Forge has drawn posed
  walking figures for them, near limbs in one colour and far limbs in another, since v0.4.0 (`plan_guide.py`,
  October 2026). To paint five sides of a figure and mirror three is as old as the games of the early nineties.

When each tool of the Forge was first published stands in the [changelog](./CHANGELOG.md).

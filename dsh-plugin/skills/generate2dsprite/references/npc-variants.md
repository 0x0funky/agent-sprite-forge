# Batch NPC variants — one action skeleton, a whole cast

`batch_variants.py` turns **one** approved action skeleton (a folder / glob of alpha
frames, or a single sprite sheet) into a cast of NPCs: 10 villagers, 10 guards, 10
cultivators, 10 tiered enemies, 10 merchants, or your own cast file. Each variant is
a deterministic palette swap built on the existing OKLab palette + LUT-row mechanism
(`forge_palette.py`, the same `skin-<name>` rows written by `palette_tool.py luts`).

**What it is:** recolouring. Pixels that belong to the base sprite's skin / cloth /
accent colours are remapped to each archetype's colours; alpha, silhouette, pose,
frame count and pixel grid are preserved exactly. The output is a ready-to-use cast
of NPC folders plus a contact sheet, a manifest with hashes, and bilingual prompt
fragments for regeneration workflows.

**What it is not:** a generator of new geometry. If a variant needs a different hat,
a weapon, a beard, a bulky build or a new idle pose, recolouring cannot create it —
see [Limits](#limits) and `pixel-looks.md` / `pixel_look.py` for redraw or
image-model routes.

> Paths below use `<skill-dir>` for `skills/generate2dsprite`, e.g.
> `python "<skill-dir>/scripts/batch_variants.py" ...` from the project root.
> On this Windows install the skill is usually
> `C:\Users\Xiaot\Desktop\github\agent-sprite-forge-main\agent-sprite-forge-main\skills\generate2dsprite`.

---

## Quick start

```powershell
# 1. See the built-in packs (data-driven from references/npc-presets.json)
python "<skill-dir>/scripts/batch_variants.py" --list-presets

# 2. Ten villagers from an idle/walk action folder
python "<skill-dir>/scripts/batch_variants.py" `
  --frames output/hero/idle-frames --preset villager --out output/npcs/villagers

# 3. Guards from a quoted glob, different deterministic seed (jittered colours)
python "<skill-dir>/scripts/batch_variants.py" `
  --frames "output/hero/walk-frames/*.png" --preset guard --seed 7 --out output/npcs/guards

# 4. Six enemies from a single sheet; also write prompts for an image API
python "<skill-dir>/scripts/batch_variants.py" `
  --sheet output/hero/hero-sheet.png --preset enemy --count 6 `
  --prompts-out output/npcs/enemies/prompts.json --out output/npcs/enemies

# 5. Your own cast file
python "<skill-dir>/scripts/batch_variants.py" `
  --frames base --cast casts/my_cast.json --out output/npcs/custom

# 6. Keep everything on the project's shared palette (recommended for painted/AA art)
python "<skill-dir>/scripts/batch_variants.py" `
  --frames output/hero/frames --preset cultivator --palette output/palette/palette.json `
  --quantize --snap --out output/npcs/cultivators

# 7. Plan only — print variant ids/colours/prompts, write nothing
python "<skill-dir>/scripts/batch_variants.py" `
  --frames base --preset merchant --dry-run --out output/npcs/merchants
```

The command prints one ASCII JSON summary line (`status`, `out`, `manifest`,
`variants`, `warnings`, ...) so it is safe on cp1252 / cp950 consoles; warnings go
to stderr. Exit codes: `0` success, `1` tool error (`error: ...`), `2` argparse usage.

### Choosing `--frames` vs `--sheet`

- `--frames DIR`: all direct `*.png` children of the directory, natural-sorted
  (`idle_2.png` before `idle_10.png`).
- `--frames FILE`: one image (PNG); its bytes are the single "frame".
- `--frames GLOB`: quote it (`"frames/*.png"`, `**` recurses). Inputs are deduped
  and natural-sorted. Non-PNG matches are ignored; pass a directory, a single PNG
  or a PNG glob.
- `--sheet PNG`: the whole image is one frame — the sheet itself becomes the
  base. If you want per-cell variants, slice the sheet with the existing tools
  first and pass the cell folder to `--frames`.

Output frame names follow the input files: `idle_00.png` stays `idle_00.png`; a
non-PNG single input is written as `<stem>.png`. Two inputs that would collide
on the same output name are rejected before anything is written.

---

## What happens under the hood

1. **Frames** are read as RGBA (`forge_core.load_rgba`, hash recorded).
2. **Working palette** (`palette_tool` conventions, 256 colour slots + transparent):
   - derived (default): the exact set of visible source colours, if ≤ 256;
   - learned (`--quantize` without `--palette`): k-means palette, `--colors K`
     (default 32, range 2–256);
   - shared (`--palette FILE`): `forge_palette.read_palette` reads a `palette.json`
     from `palette_tool.py build` (or any palette format that reader supports).
3. **Base colours** declared by the cast (`skin`, `cloth`, `accent`, ...) are
   matched in OKLab to palette entries within `--tolerance` (default `0.1`).
   Matched palette indices become the transform's source. A declared colour
   with no palette entry within tolerance produces a warning and that role is
   skipped; if every role is skipped the run fails (`none of the declared
   colours changes the base palette ...`).
4. **Variants are planned** from the pack/cast: target colours (role pools or
   explicit hex), deterministic `--seed` jitter (non-zero seeds; ±lightness 0.035,
   ±chroma 10 %, ±hue 6°, skin jitter scaled down), skipping roles whose target
   equals the base colour (reported as `skippedRoles`), re-rolling colliding
   targets, then forcing distinct transforms, and snapping if `--snap`.
5. **LUTs** are built once via `forge_palette.luts(palette, skins={"skin-<id>":
   mapping}, flash_color=..., silhouette_color=..., snap=snap)` together with the
   standard `identity`, `hitflash`, `frozen`, `silhouette` rows. The per-variant
   mapping is exactly the `skin-<name>` mechanism `palette_tool.py luts` writes.
6. **Each frame is baked** through its variant's row (`palette_tool.py variants`
   semantics): every visible pixel goes to its nearest palette index and through
   the row; alpha is copied bit-exact and hidden RGB is zeroed.
7. **Artifacts** are written: per-variant folders, `luts.json`, `variant.json`,
   `manifest.json`, optional `contact_sheet.png`, optional prompts file.

So if you already know `palette_tool.py luts` / `variants`, this is the same
mechanism with the cast planning, per-variant folders, manifest, sheet and
prompts layered on top. See `palette-and-pixels.md` §6 for the raw LUT format.

---

## CLI reference

| Flag | Default | Meaning |
| --- | --- | --- |
| `--frames DIR\|FILE\|GLOB` | — | Alpha frames / one image / PNG glob (exactly one of `--frames`, `--sheet`). |
| `--sheet PNG` | — | Treat one sheet image as the base frame. |
| `--preset PACK` | — | Built-in pack id: `villager`, `guard`, `cultivator`, `enemy`, `merchant` (or a pack added to `--presets-file`). |
| `--cast FILE.json` | — | Custom cast file (exactly one of `--preset`, `--cast`). |
| `--presets-file FILE.json` | `<skill-dir>/references/npc-presets.json` | Alternative preset data file (same schema). |
| `--out DIR` | required | Output directory. New or empty, or a previous output **of this tool** (its own manifest lets it overwrite/clean). Never the `--frames` directory. |
| `--count N` | `10` | Variants to produce. First N archetypes in order; N > pack size cycles (see below). |
| `--seed N` | `0` | `0` = exact pack/cast colours (no jitter). Non-zero = deterministic per-variant OKLab jitter around targets. |
| `--palette FILE` | derived/learned | Shared palette JSON. Without `--quantize`, every visible source colour must already be in it. |
| `--quantize` | off | Snap source frames onto the working palette (shared palette, or a learned k-means palette). |
| `--colors K` | `32` | k for `--quantize` without `--palette` (2–256). Not allowed with `--palette`. |
| `--snap` | off | Snap variant target colours (including forced-distinct re-rolls and collision nudges) to palette entries. Use with `--palette` to keep the whole cast on one shared palette. |
| `--tolerance DE` | `0.1` | OKLab ΔE used to match declared base colours to palette entries (0–0.5). |
| `--contact-sheet` / `--no-contact-sheet` | on | Render `<out>/contact_sheet.png`. |
| `--columns N` | `5` | Contact-sheet grid columns. |
| `--tile PX` | `96` | Minimum contact-sheet art tile (larger frames grow the tile). |
| `--font TTF\|OTF` | system CJK font | Font for contact-sheet labels; falls back to Pillow's default bitmap font (ASCII labels) and then records `labeled: false`. |
| `--prompts-out FILE` | — | Write prompt fragments: `.json` → structured JSON; any other extension → plain text. If inside `--out` it is cleaned up on later reruns. |
| `--dry-run` | off | Print the plan (`status: "dryRun"`) and write nothing at all. Does not modify a previous output. |
| `--list-presets` | — | Print available packs/archetypes and exit (no inputs/out needed). |

### `--seed` and jitter

Per-variant seeds are derived deterministically from `--seed` and the variant's
`seedOffset` (stable across runs and machines). With `--seed 0` targets stay on
the exact pool/cast values, so the cast is pack-reproducible. With a non-zero
seed each target is nudged in OKLab within the pack's `jitter` ranges; skin uses
60 % of the lightness/chroma ranges and 35 % of the hue range so faces stay
natural. All chosen values are recorded in `transforms` / `skinMapping`, so no
randomness is hidden: same inputs + same seed ⇒ byte-identical outputs.

### `--count` and cycling

`--count N` with N ≤ archetypes gives the first N archetypes in pack order. With
N > available the pack repeats in order: round 1 produces `<id>-2` (name
`…（变体2）` / `… (variation 2)`, tag `cycle`, seed offset +10 000, forced jitter),
round 2 `<id>-3`, etc. `round` is in `variant.json` (not in the manifest entry);
`options.cycling` is true. The LUT row and variant folder follow the new id
(`skin-farmer-2` → `farmer-2/`), so every output stays unique.

### `--snap` and collisions

`--snap` is explicit (never implied by `--quantize`). When several targets —
including forced-distinct re-rolls — collapse to the same palette colour, a
warning names the remaining duplicate and suggests a larger palette or dropping
`--snap`; outputs are still written. With a tiny palette, two variants can end
up identical (e.g. `enemy` on a 4-colour palette: imp and goblin-raider both
resolve to amber / near-black / peach). That is reported, never silent.

---

## Built-in packs

All 50 archetypes live in `references/npc-presets.json` (schema
`generate2dsprite.npc_presets.v1`); `--preset` reads that file at runtime.

| Pack | Title | Archetypes |
| --- | --- | --- |
| `villager` | 村民 / Villager | 农夫 farmer · 渔夫 fisherman · 樵夫 woodcutter · 村中长者 elder · 孩童 child · 货郎 peddler · 铁匠 blacksmith · 采药人 herbalist · 客栈掌柜 innkeeper · 猎户 hunter |
| `guard` | 守卫 / Guard | 城门卫兵 gate-guard · 巡街捕快 patrol-constable · 盾卫 shield-bearer · 弩手 crossbow-guard · 卫队长 guard-captain · 斥候 scout · 狱卒 jailer · 旗手 standard-bearer · 更夫 night-watch · 老兵 veteran |
| `cultivator` | 修士 / Cultivator | 外门弟子 outer-disciple · 内门弟子 inner-disciple · 剑修 sword-cultivator · 丹修 alchemist · 符修 talisman-master · 散修 wandering-cultivator · 阵修 formation-master · 御兽师 beast-tamer · 长老 sect-elder · 苦修者 ascetic |
| `enemy` | 妖物 / Enemy | **小妖 minion**: 灰毛山魈 imp, 夜蝠精 night-bat, 枯骨兵 bone-soldier, 绿皮喽啰 goblin-raider · **精英 elite**: 悍匪头目 bandit-chief, 血袍祭司 blood-cultist, 嗜血剑客 blood-swordsman, 石甲傀儡 stone-golem · **首领 boss**: 赤瞳魔将 demon-general, 黑风山君 demon-lord |
| `merchant` | 商旅 / Merchant | 行商 traveling-merchant · 当铺掌柜 pawnbroker · 香料商 spice-dealer · 绸缎商 silk-merchant · 茶商 tea-master · 珠宝商 jewel-trader · 镖师 caravan-escort · 药材商 herb-trader · 酒坊东家 wine-brewer · 海商 sea-trader |

Each archetype carries: `id` (slug), `name` (中文), `nameEn`, `role`, `tags`,
`colors` (`skin` / `cloth` / `accent` token names), `promptZh`, `promptEn`, and
optionally `tier` + `fx`. Enemy variants set `fx.hitflash`, `fx.accent`,
`fx.silhouette`, plus `tier` (`minion` / `elite` / `boss`); these are hints for
combat FX and are used for the pack's `hitflash` LUT row (first variant's hint)
and recorded in the manifest / `variant.json`.

The packs share three base-colour assumptions:
`skin: #f0c8a0` (peach), `cloth: #3f6f8f` (slate blue), `accent: #d9a441` (amber).
If your base sprite's flat colours differ, either pass a custom cast whose
`baseColors` match the sprite (easiest) or run `palette_tool.py` to bring the
sprite onto a palette containing those colours and match with `--tolerance`.

---

## Cast files (`--cast FILE.json`)

Schema: `generate2dsprite.npc_cast.v1` (optional `schema` field; if present it
must match). Minimal example:

```json
{
  "schema": "generate2dsprite.npc_cast.v1",
  "id": "my-cast",
  "title": "山脚村民",
  "titleEn": "Foothill Villagers",
  "description": "Custom cast for the prologue village.",
  "baseColors": {
    "skin": "#f0c8a0",
    "cloth": "#3f6f8f",
    "accent": "#d9a441"
  },
  "tolerance": 0.1,
  "jitter": { "lightness": 0.035, "chroma": 0.1, "hue": 6.0 },
  "palettes": {
    "skin": {
      "porcelain": { "hex": "#f6e4d4", "zh": "瓷白", "en": "porcelain" }
    }
  },
  "variants": [
    {
      "id": "tea-auntie",
      "name": "茶摊阿婆",
      "nameEn": "Tea-stall Granny",
      "role": "teahouse keeper",
      "tags": ["villager", "teahouse"],
      "colors": { "skin": "porcelain", "cloth": "linen", "accent": "jade" },
      "promptZh": "蓝布围裙的茶摊阿婆，袖口一抹翠色",
      "promptEn": "a tea-stall granny in a blue apron with jade cuffs"
    },
    {
      "id": "red-scarf",
      "name": "红巾行脚僧",
      "nameEn": "Red-scarf Wandering Monk",
      "role": "wandering monk",
      "tags": ["traveler"],
      "colors": { "skin": "#e5b183", "cloth": "#3a3a40", "accent": "#d1603a" }
    }
  ]
}
```

Fields:

- `id` — cast id, lowercase slug (`^[a-z0-9][a-z0-9_-]*$`), defaults to the file
  stem. `title` / `titleEn` default to `name` / `nameEn` / the stem.
- `baseColors` — the sprite colours to remap, role → hex. Role names are free
  (`skin`, `cloth`, `accent`, `trim`, `metal`, `hair`, ...); built-in role labels
  provide Chinese names for known roles, other roles fall back to the raw role
  name. Defaults: the three colours above if omitted; a custom cast may declare
  fewer or more (e.g. only `skin` + `cloth`), but at least one.
- `tolerance`, `jitter` — override the pack defaults.
- `palettes` — additional named colour tokens per role (token → `{hex, zh, en}`
  or a plain hex string), merged over the built-in pools, so a cast can say
  `"cloth": "linen"` and still use `"accent": "jade"` from the shared pools.
- `variants` — non-empty list of archetypes; each needs a unique `id` (slug).
  `name` defaults to the id; `nameEn` defaults to `name`. `role` / `tags` /
  `promptZh` / `promptEn` are optional (prompts fall back to generated
  `"<name> — <role>;"` fragments). `colors` maps each role to either a token
  name from the pools or a `#rrggbb` hex. A role declared in `baseColors` but
  omitted from `colors` is simply left unchanged. `skippedRoles` lists roles
  that were declared in `colors` but could not be applied (base colour
  unresolved in the palette, or target maps back to the base colour). `colors`
  itself must be non-empty. `tier` / `fx` are optional pass-through hints.
- Unknown colour tokens are an error listing the tokens available for that role.

`--preset` packs use the same fields internally, plus pack-level `baseColors`,
`tolerance`, `jitter`, `palettes` overrides. A `--cast` file may also carry
`baseColors`, `tolerance`, `jitter`, `palettes`; when a pack/cast omits them the
preset file's `defaults` apply.

### Adding packs without code

Copy `references/npc-presets.json`, add a pack object under `"packs"`
(`id` → `{title, titleEn, description, archetypes:[...]}`) or edit `"defaults"`
(shared base colours, tolerance, jitter, token pools), then pass
`--presets-file my-presets.json` or use `--list-presets --presets-file ...` to
verify. `--preset` resolves ids only from the selected data file.

### Tokens available in the built-in pools

Full values are in `references/npc-presets.json`; names only here.

- **skin** (16): `fair`, `peach`, `warm`, `tan`, `bronze`, `ochre`, `deep`,
  `pale`, `ashen`, `moss`, `crimson`, `violet`, `bone`, `stone`, `iron`,
  `shadow`.
- **cloth** (21): `slate-blue`, `indigo`, `navy`, `azure`, `teal`, `jade`,
  `field-green`, `moss-green`, `olive`, `linen`, `white`, `brown`, `rust`,
  `charcoal`, `ash`, `black`, `crimson`, `burgundy`, `plum`, `purple`, `gold`.
- **accent** (22): `straw`, `amber`, `gold`, `cinnabar`, `vermilion`, `crimson`,
  `blood`, `coral`, `rose`, `cream`, `bone`, `silver`, `iron`, `bronze`,
  `copper`, `turquoise`, `jade`, `sky`, `violet`, `poison`, `ember`, `shadow`.

---

## Palette mapping guidance — so recolours actually show

The engine only changes pixels whose colour is in the working palette and whose
palette index is mapped by a role. If nothing changes on screen, the declared
base colour did not cover the pixels you expected.

1. **Flat pixel-art skeletons are the easy case.** With ≤ 256 visible colours
   (ideally 5–20) the derived palette is exact; declare `baseColors` as the
   literal hexes used for skin, main cloth and accent. Run `--palette` with
   `--quantize` only when you want a shared cast palette.
2. **Pick 2–4 region colours that each occupy real pixels.** Verify the colours
   with a pixel picker or `palette_tool.py inspect` (or check the `transforms`
   list in the output manifest: each should list non-empty `indices`). A role
   that matched the palette but owns no pixels maps nothing visible.
3. **Base colour vs target must differ.** Target == base is treated as "no
   change" and skipped (`skippedRoles`, with a reason); this avoids a cast where
   half the roles silently do nothing. If two roles resolve to the same base
   palette entry the run fails (`base roles '...' and '...' both resolve to
   palette index ...; give each role a distinct base colour`).
4. **Colours close to the base snap to the base.** Matching is nearest OKLab
   entry within `--tolerance`. If the declared base is a near neighbour of the
   pixel's colour, the matched `resolved` entry is the palette colour actually
   mapped; the manifest records `requested` vs `resolved` and the ΔE so
   you can tighten it (`--tolerance 0.02`) or use the exact hex. If the declared
   base is nowhere near any palette entry, a warning says the role was skipped
   (with the nearest ΔE and the tolerance); if that leaves nothing to recolour,
   the run fails with `none of the declared colours changes the base palette
   ...`.
5. **Anti-aliased / painted frames:** thousands of colours exceed the exact
   palette limit (256). Either:
   - `--palette shared.json --quantize` (source colours snap onto the shared
     palette first; add `--snap` so variant targets also stay on it), or
   - pre-quantize the skeleton with `palette_tool.py` and declare base colours
     that exist in that palette, or
   - `--quantize --colors K` to learn a K-colour palette from the source.
   Then check the output visually: anti-aliased blends near mapped colours follow
   the nearest palette entry, so seams can appear on soft edges — pixel art and
   already-quantized frames are the clean case.
6. **Shared palette without `--quantize` is strict:** every visible source colour
   must already be in the palette, otherwise the tool lists the missing colours
   and asks for `--quantize` or a covering palette.
7. **Cloth and accent need enough contrast against skin and background.** The
   tool does not know about your background; avoid target cloth colours close to
   the base backdrop. For dark scenes prefer the indigo/navy/charcoal/plum cloth
   tokens; for bright daylight the linen/white/field-green tokens read well.
8. **`--snap` trades distinctness for palette strictness.** On a small shared
   palette different archetypes can collapse to the same triple; the warning
   names the pair. Widen the palette (add the pool colours you want) or drop
   `--snap` for exact pool colours off-palette.
9. **Enemy `fx` hints** (`hitflash`, `accent`, `silhouette`) are only written to
   `luts.json` (the `hitflash`/`silhouette` rows use the first variant that
   declares them) and recorded in the manifest; they are not baked into the
   variant frames, which stay normal-coloured for runtime tinting.

---

## Output layout

```text
<out>/
  manifest.json            # schema generate2dsprite.npc_variants.v1
  contact_sheet.png        # unless --no-contact-sheet
  prompts.json|prompts.txt # only with --prompts-out
  <variant-id>/
    <original frame names>.png
    luts.json              # identity, hitflash, frozen, silhouette, skin-<id>...
    variant.json           # schema generate2dsprite.npc_variant.v1
```

### `manifest.json`

```json
{
  "schema": "generate2dsprite.npc_variants.v1",
  "schemaVersion": 1,
  "tool": { "name": "batch_variants", "version": "1.1.3",
            "paletteApi": "1", "paletteLutsSchema": "generate2dsprite.palette_luts.v1" },
  "seed": 0,
  "preset": "villager",
  "cast": {
    "kind": "preset", "id": "villager", "name": "村民", "nameEn": "Villager",
    "title": "村民", "titleEn": "Villager", "description": "…",
    "roles": ["skin", "cloth", "accent"], "tolerance": 0.1,
    "available": 10, "file": null
  },
  "count": 10,
  "source": {
    "kind": "frames",
    "frames": [
      { "name": "idle_00.png", "input": "…/idle_00.png",
        "sha256": "…", "bytes": 1234, "width": 64, "height": 64 }
    ],
    "sheet": null
  },
  "palette": {
    "mode": "derived", "name": "derived-exact", "file": null,
    "colorCount": 4, "colors": ["#…"], "transparentIndex": 255,
    "quantize": false, "snap": false, "sha256": "…"
  },
  "baseColors": [
    { "role": "skin", "requested": "#f0c8a0", "found": true,
      "resolved": ["#f0c8a0"], "indices": [3], "distance": 0.0 },
    { "role": "cloth", "requested": "#3f6f8f", "found": true,
      "resolved": ["#3f6f8f"], "indices": [1], "distance": 0.0 },
    { "role": "accent", "requested": "#d9a441", "found": true,
      "resolved": ["#d9a441"], "indices": [2], "distance": 0.0 }
  ],
  "options": {
    "quantize": false, "quantizeColors": null, "snap": false,
    "tolerance": 0.1, "jitter": { "lightness": 0.035, "chroma": 0.1, "hue": 6.0 },
    "contactSheet": true, "columns": 5, "tile": 96,
    "cycling": false, "dryRun": false
  },
  "warnings": [],
  "variants": [
    {
      "id": "farmer", "slug": "farmer", "name": "农夫", "nameEn": "Farmer",
      "role": "farmer", "tags": ["villager", "laborer", "field"],
      "seedOffset": 1,
      "colors": { "skin": "#cf9668", "cloth": "#5f7f45", "accent": "#d9b45a" },
      "colorNames": {
        "skin": { "token": "tan", "zh": "小麦", "en": "tan" },
        "cloth": { "token": "field-green", "zh": "田野绿", "en": "field green" },
        "accent": { "token": "straw", "zh": "草黄", "en": "straw" }
      },
      "transforms": [
        { "role": "skin", "kind": "skin", "row": "skin-farmer",
          "indices": [3], "from": "#f0c8a0", "nominal": "#cf9668",
          "target": "#cf9668", "to": "#cf9668",
          "jittered": false, "forcedDistinct": false }
      ],
      "skinMapping": { "#3f6f8f": "#5f7f45", "#d9a441": "#d9b45a", "#f0c8a0": "#cf9668" },
      "prompt": { "zh": "…", "en": "…" },
      "files": [ { "path": "farmer/idle_00.png", "frame": "idle_00.png",
                   "sha256": "…", "bytes": 123 } ],
      "sha256": { "idle_00.png": "…" },
      "variantFile": { "path": "farmer/variant.json", "sha256": "…", "bytes": 456 },
      "lutFile": { "path": "farmer/luts.json", "sha256": "…", "bytes": 789 }
    }
  ],
  "artifacts": [
    { "path": "contact_sheet.png", "sha256": "…", "bytes": 999,
      "kind": "contactSheet", "external": false,
      "columns": 5, "rows": 2, "tile": 96, "cellSize": 96,
      "width": 800, "height": 300, "labeled": true, "font": "msyh.ttc",
      "cjkLabels": true }
  ]
}
```

Notes:

- `schemaVersion` is `1`; `tool.paletteLutsSchema` /
  `tool.paletteApi` identify the reused LUT mechanism. `manifest` paths are
  relative to `<out>`; `file_ref` entries carry `path`, `sha256`, `bytes`.
- `variants[].files[].frame` is the original frame name and `variants[].sha256`
  maps frame name → PNG sha256 (the actual bytes of `<out>/<id>/<frame>`).
- `colors` is the final chosen target per role (after jitter / snap / forced
  distinctness); `colorNames` maps role → `{token, zh, en}` only when a named
  pool token was used (hex targets have no entry). `skinMapping` is the exact
  `skin-<id>` row: base hex → applied target hex for every mapped role.
- `transforms[]` records the per-role chain: `kind`/`row` (the `skin-<id>` LUT
  row), `indices` (matched palette entries that move), `from` (base hex),
  `nominal` (pool or hex target before distinctness fixes), `target` (after
  jitter and snap), `to` (applied final hex), `jittered` (seed / cycle jitter
  applied), `forcedDistinct` (the target collided with the base colour, or with
  an earlier variant under `--snap`, and was nudged — `to` is always the applied
  colour, so compare `nominal` with `to` when auditing).
- Optional fields appear only when relevant: `tier` (enemy), `fx`
  (`{hitflash, accent, silhouette}`), `skippedRoles` (`[{role, declared,
  reason}]` where `declared` is the token/hex from the cast and `reason` is
  "base colour unresolved in palette" or "maps to the base colour").
  `round` lives only in `variant.json`, not in the manifest.
- `palette.mode` is `derived`, `learned` (has `learned.requestedColors`,
  `learned.seed`, `learned.uniqueSourceColors`) or `shared` (has `file`).
- `options.contactSheet` is whether the sheet was rendered (false with
  `--no-contact-sheet`), `options.quantizeColors` is `null` unless `--quantize`.
- `artifacts` lists the contact sheet and external prompts file (inside-out
  prompts are also tracked; external ones have `external: true` and a `../`
  path). External prompt files are never deleted by rerun cleanup.
- `--dry-run` prints a plan summary with `status: "dryRun"`, `variants[]` with
  `id`, `name`, `nameEn`, `role`, `tags`, `colors`, `transforms`, `prompt`, and
  `writes: []`; no files, hashes or sheets are produced.

### `variant.json` and `luts.json`

Each `<out>/<id>/variant.json` is self-contained for that NPC: `schema`
`generate2dsprite.npc_variant.v1`, `id`, `name`, `nameEn`, `role`, `tags`,
`cast`, `seed`, `seedOffset`, `round`, `colors`, `colorNames`, `transforms`,
`skinMapping`, `prompt`, `lutFile: "luts.json"`, `lutRow: "skin-<id>"`, optional
`tier` / `fx`.

Each `<out>/<id>/luts.json` is a `generate2dsprite.palette_luts.v1` document in
the same shape `palette_tool.py luts` writes: `size` = palette colour count,
`transparentIndex: 255`, `rows` = `identity`, `hitflash`, `frozen`, `silhouette`,
then one `skin-<variant-id>` row per variant; each row is a list of `size`
`#rrggbb` entries indexed by palette index. It can be fed to the existing LUT /
variant tooling directly. `hitflash` uses the first variant `fx.hitflash` (else
the default white) and `silhouette` the first `fx.silhouette` (else default
black); `frozen` is the standard icy tint.

### Contact sheet

`contact_sheet.png` shows the first frame of every variant in a labelled grid on
a dark checkerboard (transparent pixels read as transparency), integer
nearest-neighbour upscaled, one cell per variant. Labels: Chinese `name` +
`id · role` when a CJK-capable font is found (Windows `msyh.ttc` etc., macOS
PingFang, Linux Noto CJK; override with `--font`), otherwise English `nameEn` +
`id | role`. If no usable font exists Pillow's default bitmap font is used and
the manifest records `labeled: false` / `cjkLabels: false`. Restyle with
`--columns`, `--tile`, `--font`, or turn it off with `--no-contact-sheet`.
The title line is `NPC variants | <cast id> | seed <n> | <count> variants`.
The sheet always shows the finished variant frames (never the base).

### Prompts (`--prompts-out`)

For each variant the manifest carries `prompt: {zh, en}` — a fragment combining
the cast title, variant name and base prompt (archetype `promptZh`/`promptEn`,
or the variant name for custom casts that omit them), the final colours with
their Chinese/English token names or bare hex values, tier/fx hints for
enemies, and a cycle note for repeated rounds, ending with an explicit
recolour-only instruction.

Example shape (villager, farmer):

```text
zh: 村民·农夫：粗布短打，草帽与草绳，裤脚沾泥，肩搭汗巾。配色：皮肤小麦 #cf9668，布衣田野绿 #5f7f45，点缀草黄 #d9b45a。保持原动作骨架、轮廓与像素网格，只替换颜色。
en: Villager / Farmer: coarse linen tunic, straw hat and rope belt, muddy cuffs and a sweat towel over one shoulder. Palette: skin tan #cf9668, cloth field green #5f7f45, accent straw #d9b45a. Keep the original action skeleton, silhouette and pixel grid; recolour only.
```

(The hexes depend on `--seed`; with seed 0 they equal the pack's pool values.
Enemy variants insert e.g. `受击闪光 #fff6c8；强调光效 #8fbf3f；` /
`Hit-flash colour #fff6c8; accent glow #8fbf3f; ` before the closing sentence;
cycle rounds add a variation note.) Chinese colour names come from the token
labels (`蜜桃`, `田野绿`, `草黄`) and appear only for named pool tokens; hex
targets render as a bare `#rrggbb` after the role label.

`--prompts-out FILE` exports all of them:

- `*.json` → `{ "schema": "generate2dsprite.npc_prompts.v1", "schemaVersion": 1,
  "tool": {...}, "preset": "villager", "cast": "villager", "title": "村民",
  "titleEn": "Villager", "seed": 0, "count": 10, "prompts": [
  {"id","name","nameEn","role","tags","colors","prompt":{"zh","en"}} ] }`
- any other extension → a plain-text list with a header and per-variant
  `[id]`, colours, `zh:` and `en:` lines.

Feed these fragments to your image API / regeneration pipeline together with a
style reference when you need silhouette or costume changes that recolouring
cannot give (see below).

### Reruns and safety

- Output is staged per variant: each variant folder is (re)written from
  scratch; previous variant folders that are no longer in the cast are removed
  only when the output directory's `manifest.json` proves it was written by
  `batch_variants`.
- A non-empty `--out` without such a manifest is refused, and so is a manifest
  from another tool/schema. Unrelated files in an owned output are left alone.
  A rerun with the same inputs/seed is byte-identical; a rerun with a different
  preset/count/seed cleanly replaces the previous cast (including its
  `contact_sheet.png`, its internal prompts file and stale variant folders).
- Source frames are read-only: they are never written to, and `--out` may not be
  the `--frames` directory. `source.frames[].sha256` in the manifest lets you
  verify the base did not change.
- `--dry-run` creates nothing, modifies nothing, and leaves a prior owned output
  intact.

---

## Workflow with generation and QA

1. **Get one clean action skeleton.** Generate/approve one master still or an
   action clip for the base NPC (see `master-still.md`, `action-recipes.md`,
   `pixel-looks.md`); key/slice/register it as usual so frames are aligned,
   fixed-canvas alpha PNGs with flat, deliberate skin / cloth / accent colours.
   One skeleton per action is enough — the cast is derived from it.
2. **Decide the cast.** `--list-presets`; choose a built-in pack, or write a
   `--cast` file whose `baseColors` are the literal flat colours of the
   skeleton. Check the matched base colours: run `--dry-run` first (fast, no
   writes) or inspect `baseColors` / `skippedRoles` in the manifest.
3. **Generate.**
   ```powershell
   python "<skill-dir>/scripts/batch_variants.py" --frames base --preset villager `
     --out output/npcs/villagers --prompts-out output/npcs/villagers/prompts.json
   ```
   Use `--seed 0` for the canonical cast, a non-zero seed for a jittered
   variation, `--count` to trim or extend. For a shared project palette add
   `--palette output/palette/palette.json --quantize --snap`.
4. **QA the cast.**
   - Open `contact_sheet.png`: are the 10 variants visually distinct? Do skin
     and cloth read separately? Any archetype accidentally matching the
     background or another variant? (Check `warnings` for collapsed colours.)
   - Verify each variant's first frame against the base frame: same silhouette,
     same alpha bounds/count, only palette colours differ. The manifest's
     `source.frames[].sha256`, `variants[].sha256` and `skinMapping` give you
     the exact audit trail.
   - Check `manifest.json` → `skippedRoles` (roles that mapped nothing or to the
     base colour) and `baseColors[].distance` (loose matches).
   - For engine work, load `luts.json` / `variant.json` directly or use the
     `variants/<id>/<frame>` layout.
5. **Register and play.** Drop `<out>/<id>/` into the game's NPC/skin folder.
   The same `frames` layout and naming are preserved, so existing animation
   definitions/engine import keep working; only the palette changes per
   variant.
6. **When recolour is not enough** (new hat, weapon, silhouette, costume
   layers): keep the recoloured cast as the cheap mass variant layer, and
   generate the few hero archetypes that truly need different shapes from the
   prompt fragments (`--prompts-out`) with the image model or `pixel_look.py`
   redraw/composite routes — see [Limits](#limits).

---

## Limits

- **Recolour only — no new geometry.** Silhouette, pose, pixel placement,
  frame count and alpha are the base frames'. Accessories, outfit shapes,
  weapons, hair, body proportions are not synthesised. A "blacksmith with a
  hammer" variant from a bare skeleton is still a bare skeleton in blacksmith
  colours; the prompt text describes the intended look, it does not draw it.
- **One skeleton = one body type.** A child / elder / boss silhouette generally
  needs its own base frames (or image-model variant) before batch recolouring;
  `--count` reuses the same skeleton for every archetype.
- **Only mapped colours change.** Pixels in colours outside the roles you
  declared (eyes, outlines, metal buckles, eyeshadow, AA blends) stay as they
  are relative to the palette; if the base has many near-skin shades only the
  nearest palette entries in the role's `indices` move. Anti-aliased or painted
  frames should be quantized (`--quantize`) first; soft gradients may show
  seams or flattening.
- **Small palettes collapse variants.** `--snap` on a tiny shared palette can
  make two archetypes identical; this is reported as a warning, not prevented.
- **Derived palette cap is 256 exact colours.** More colours requires
  `--quantize` / `--palette`; the exact-palette path is aimed at clean pixel
  art, not painted masters.
- **Backgrounds must be transparent or handled before.** The tool remaps every
  visible pixel, including any opaque background; key the frames to alpha first.
- **Contact-sheet CJK labels depend on a system font.** Without one, labels are
  English or absent; pass `--font` with a CJK-capable TTF/OTF (e.g. `msyh.ttc`)
  if the sheet must carry Chinese names.
- **Enemy FX are hints only.** `fx.hitflash` / `fx.accent` / `fx.silhouette`
  feed the LUT's standard rows and the manifest; the variant PNGs themselves
  are plain recolorations, not pre-flashed sprites.
- **Prompts are descriptive fragments, not a guarantee.** They help an image
  model reproduce the archetype consistently, but they are generated from the
  pack's short prompt lines; review them before sending to a paid API.
- **No undo of unrelated files in `--out`.** Only the tool's own manifest,
  variant folders, contact sheet and tracked prompts are managed; other files
  in the directory are left untouched, and an unowned non-empty directory is
  refused rather than overwritten.

---

## Related

- `palette-and-pixels.md` — palette extraction, `luts`, `variants` and the LUT
  row format this tool reuses.
- `pixel-looks.md` — pixel-look QA and cast/skin workflow guidance.
- `references/npc-presets.json` — all packs, archetypes, pools, prompts and
  defaults; edit a copy and pass `--presets-file` to add packs without code.
- `scripts/palette_tool.py` — build shared palettes, bake LUT rows, `variants`
  command; `scripts/batch_variants.py` — this tool.
- `scripts/pixel_look.py` — silhouette / redraw / look-dev passes when a
  variant needs shapes the base skeleton does not have.

#!/usr/bin/env python3
"""The words of a painting for a scene: the technical half is written here, the other half is yours.

A painting that a tool of this skill can read has to be ordered exactly (seen straight from the front, one flat ground colour, even light,
one grid). That half is always the same and stands in this file. HOW the world is drawn ("manner") and WHAT a painting shows ("shows") is
asked of you and is never filled in: a game looks like the words somebody gives here, so words copied from a guide make somebody else's game.
references/own-look.md says how to find them.

  draw     lots, for what the user leaves open: many ideas of yours -> a few of them, by chance; the first idea is the one everybody has
  manners  the same small place in three to six manners of drawing -> their words; painted, they are laid side by side for the user
  lay      pictures side by side at one size, each with its name: to choose from, or to see whether things belong together
  ask      a list of paintings -> the words, the size and the references of each; what is painted already is left out

draw reads several lists, {"reason": ["...", ...], "matter": ["...", ...]}, and then every lot has one entry of each; or one list, ["...", ...].
Three ideas at least for every one that is drawn.

manners reads {"view": "side", "place": "...", "manners": {"NAME": "...", "NAME": "...", "NAME": "..."}}: one place of THIS game with its
hero in it, and the manners, each in words of its own. "view" is side, stage (a fight seen from the front and a little from above) or above.
  without  what must not be seen anywhere
  cells    pixels of the pixel art across the picture (1536 px wide, so 512 are 3 px each, 384 are 4); hero: how many of them the hero is high in
           the game. Painters draw people larger than they are told, so the order asks for less; todo.json says what to compare with (heroPx)
  like     pictures that were chosen already (files): for a mix or a correction; then one manner is enough, and its words say what changes
It says which ground colours each manner leaves free for the single things painted later ("grounds"), and warns when the words name what "without" forbids.

ask reads (paths relative to the file):
  {"manner": {"words": "...", "picture": "look/NAME/generated.png", "without": "..."},
   "paintings": {"mill": {"kind": "front", "shows": "...", "shines": "...", "key": "green"},
                 "tools": {"kind": "things", "shows": "...", "rows": 2, "like": ["mill"]}}}
  shows    what is to be seen, in your own words: materials, parts, their number, wear, colours
  shines   only for what is light itself in the painting (a lamp, a lit pane); without it nothing is
  key      the flat ground colour: magenta (default), green or blue; take one that this painting does not need
  cells    pixels of the pixel art across the whole picture; size: of the picture; both have a default for each kind
  like     finished paintings it must match (a name of this list or a file), beside the picture of the manner
  manner   only when this one painting is drawn differently; "facing": "left" turns a figure round

Success prints one ASCII JSON line; errors print "error: ..." and exit 1.
"""
from __future__ import annotations

import argparse
import json
import random
import re
import sys
from pathlib import Path
from typing import Any, Sequence

from PIL import Image, ImageDraw, ImageFont

_HERE = str(Path(__file__).resolve().parent)
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)
import forge_core  # noqa: E402  (this skill's vendored copy)

SCHEMA = "generate2dmap.scene_words.v1"
TOOL = {"name": "scene_words", "version": forge_core.FORGE_PACKAGE_VERSION}
SHORTEST = 24                           # characters: "a house" is not yet a house of this world
SHORTEST_IDEA = 12                      # of an entry in a list for the lots
KEYS = {"magenta": ("magenta (255, 0, 255)", "No pink and no violet anywhere in the painting itself."),
        "blue": ("blue (0, 0, 255)", "No pure blue anywhere in the painting itself."),
        "green": ("green (0, 255, 0)", "No bright pure green anywhere in the painting itself.")}
CLASH = {"magenta": r"pink|purple|violet|magenta|lilac|mauve|fuchsia|rose\b|lavender", "green": r"green|grass|leaf|leaves|moss|foliage|jade|lime",
         "blue": r"\bblue|azure|cobalt|ultramarine|indigo|navy"}
VIEWS = {
    "side": "Seen exactly from the side, as a side-scrolling game shows it: the camera stands level before the place, every upright line is upright; the hero stands on the way.",
    "stage": "Seen like a stage, from the front and a little from above: the ground runs away from the viewer; the figures stand side by side on it.",
    "above": "Seen by a straight, steep three-quarter camera from above without any perspective: one sees the front of a thing at its full height and its top from above; whatever is farther away stands "
             "higher in the picture and is just as big, and edges that run away from the viewer are drawn upright and never come closer to each other. No horizon and no sky: land or water goes on up to the upper edge.",
}
PLACE = "One picture of a place in a game, exactly as its player sees it, with its light and its hero; the place goes on to all four edges of the picture: {shows}\n{view}"
SCALE = ("This is a WIDE view: the hero is small in it, {hero} of its {high} rows of pixels from the soles to the crown, so {times} heroes one on top of the other fill the height of the picture. Everybody else is just as "
         "small, a door for people is a little higher than the hero, and far more is seen of the place than of any figure. Whatever the manner does to other shapes, people keep the build that is said above.")
HERO = {"side": .2, "stage": .25, "above": .2}       # of the picture's height
ENLARGED = 1.4                          # so many times higher than ordered painters draw the hero (measured: 1 to 2 times)
ACROSS = {"side": 512, "stage": 512, "above": 384}      # cells: whole pixels on 1536 px, and about as big as the game will show them
PIXELS = ("Whatever this manner is, the picture is pixel art: square pixels, all equally big, on ONE regular grid, the whole picture {cells} of them wide and {high} high ({px} image pixels each), and every one of them a flat square "
          "that can be counted. Every line, every edge and every mark of the manner is made of these squares, and nothing is finer than one of them: no blur, no noise, no smooth curve, no texture of paper, cloth or paint.")
WITHOUT = "Nowhere in the picture: {without}"
CHOSEN = "The attached picture shows this place as it was liked: keep its manner of drawing, its arrangement and its colours wherever these words do not say otherwise."
MIXED = "The {n} attached pictures show this place in manners that were liked: take from each what these words name, and nothing else."
FRONT = "It is seen exactly from the front, without any perspective: every upright line is upright, every level line is level, no side wall is seen."
EVEN = "The light is completely even over the whole picture: no cast shadows, no glow, no reflections, no bright and no dark zones. The game makes the light itself."
# kind: (size, cells across, stands on a ground colour, is lit evenly, what the painting has to be)
KINDS: dict[str, tuple[str, int, bool, bool, str]] = {
    "front": ("1536x1024", 640, True, True, "A flat elevation for a stage set. Paint ONLY this: {shows}\n" + FRONT + " It takes at most nine tenths of the picture's height, stands on one level line and runs off "
              "the lower edge there. Everything around it, above it and seen through it is {ground}. Nothing stands in front of it."),
    "wall": ("2172x724", 896, True, True, "A flat elevation for a stage set. Paint ONLY this wall: {shows}\n" + FRONT + " It runs off the left, the right and the lower edge of the picture. Its openings, and everything "
             "above its upper edge, are {ground}. Nothing stands in front of it."),
    "strip": ("2172x724", 905, True, True, "A long strip for a stage set. Paint ONLY this: {shows}\n" + FRONT + " It runs from the left edge of the picture to the right edge and off the lower edge; its upper edge is one "
              "straight, exactly level line. Everything above it is {ground}."),
    "things": ("1536x1024", 640, True, True, "Single things for a game: {shows}\nThey stand in {rows} straight row{s}, each alone and complete, with wide empty space all round; none touches another or the edge of the picture. "
               "All are drawn at one scale, seen exactly from the front, and each stands on its own level foot line. Behind them is {ground}."),
    "texture": ("1024x1024", 256, False, True, "A seamless texture for a game: {shows}\nIt is seen exactly straight on, without any perspective, and fills the whole picture. The pattern repeats: its left edge goes on at its right "
                "edge, its upper edge at its lower edge. Its parts are small and alike; no single one strikes the eye, because it would be seen again at every repeat. Nothing lies or stands on it."),
    "far": ("2172x724", 905, True, False, "A long strip for the background of a game, far behind the place where one plays: {shows}\nIt runs from the left edge of the picture to the right edge without a gap and off the lower "
            "edge; its upper edge goes up and down. Everything above it is {ground}."),
    "panorama": ("2172x724", 720, False, False, "A very wide far view, three times as wide as it is high: {shows}\nThe horizon runs exactly through the middle of the picture. Several layers lie one behind the other, each clearly "
                 "set off from the next; no part of the horizon is empty. No figures, nothing near."),
    "sky": ("1672x900", 640, False, False, "Only a sky, the background of a game: {shows}\nNo ground, no buildings, no plants. The horizon lies a good third from the lower edge; what is below it stays calm, because other pictures "
            "cover it. Flat steps of tone instead of smooth gradients."),
    "lines": ("1536x1024", 640, True, True, "Things that hang on lines, one below the other: {shows}\nEach line runs from the left edge of the picture to the right edge and hangs in one gentle curve; none touches another. "
              "Behind them is {ground}."),
    "near": ("1536x1024", 640, True, False, "Things for the very front of a game's picture, close before the lens, big and simple: {shows}\nThey are arranged two by two with wide empty space between them. The two above come in from "
             "above: they run off the upper edge of the picture; the two below stand on its lower edge. Behind them is {ground}."),
    "effect": ("1536x1024", 384, True, False, "A sheet of six drawings of ONE effect for a game, two rows of three, read from left to right and from top to bottom: {shows}\nAll six share one scale; each stands in the middle of its own "
               "place and nothing reaches into its neighbour's. Hard edges, five or six flat colours, no soft glow, nothing half-transparent. Behind them is {ground}."),
    "figure": ("1536x1024", 300, True, True, "One single figure for a game, the whole body in the picture: {shows}\nIt is seen from the side and a little from the front and faces {facing}. All feet stand on one ground line near the "
               "lower edge, with empty space on every side; nothing is cut off. No ground, no shadow, no other figure. Behind it is {ground}."),
    "boards": ("1536x1024", 384, True, False, "Parts of a game's interface, each alone, with wide empty space all round; none touches another or the edge of the picture: {shows}\nThe inner field of every board is calm and of one tone, "
               "so that letters can be read on it. Behind them is {ground}."),
}
GRID = ("Real pixel art: square pixels, all equally big, on ONE regular grid; the whole picture is about {cells} of them wide and {high} high (about {px} image pixels each). No blur, no noise, {no_check}no smooth gradients, "
        "no half-transparent pixels. Nothing that matters is thinner than two of these pixels.")
CHECK = r"dither|che(?:ck|qu)er|\bchecks?\b|\bchecked\b"        # a manner that shades with such a pattern keeps it
FIRST = "The {first}attached picture shows a place of the same world: take the manner of drawing and the range of colours from it, not its things and not its light."
LIKE = "The other attached picture{s} show{v} finished parts of the same world: match how big the pixels are, how fine the details, and the materials."
NOT_PROVEN = ["That a painter kept to the words: look at every painting before it is used.",
              "That the look is your own: lay the finished scene beside other games of the user, and beside the examples of this skill."]


def _entry(what: str, entry: Any, needed: set[str], more: set[str]) -> dict[str, Any]:
    if not isinstance(entry, dict) or not needed <= set(entry) or set(entry) - needed - more:
        have = set(entry) if isinstance(entry, dict) else set()
        wrong = f"does not know {', '.join(sorted(have - needed - more))}" if have - needed - more else f"needs {', '.join(sorted(needed - have))}"
        raise ValueError(f"{what} {wrong}")
    return entry


def own_words(what: str, words: Any, shortest: int = SHORTEST) -> str:
    """Words that somebody has to give: they are never filled in."""
    words = " ".join(words.split()) if isinstance(words, str) else ""
    if len(words) < shortest or "..." in words:
        raise ValueError(f"{what}: say it in your own words, for this world (at least {shortest} characters, no \"...\"); references/own-look.md helps to find them")
    return words if words[-1] in ".!?:;)" else words + "."


def clash(words: str, key: str) -> list[str]:
    """Colours named in the words that the ground colour would eat."""
    return sorted({found.lower() for found in re.findall(CLASH[key], words, re.IGNORECASE)})


def forbidden(words: str, without: str) -> list[str]:
    """Things that the words name although they must not be seen. Only what is said in one to three words can be looked for."""
    named = []
    for thing in re.split(r"[,;.]|\bor\b|\band\b", without.lower()):
        parts = [part for part in thing.split() if part not in ("a", "an", "the", "any", "no")]
        if 1 <= len(parts) <= 3 and not {"in", "on", "with", "of", "at", "from"} & set(parts):
            last = parts[-1][:-2] if parts[-1].endswith(("ches", "shes", "sses", "xes")) else re.sub(r"(?<=[a-z]{2}[^s])s$", "", parts[-1])
            if re.search(rf"\b{re.escape(' '.join([*parts[:-1], last]))}(?:s|es)?\b", words, re.IGNORECASE):
                named.append(" ".join(parts))
    return named


def words_of(kind: str, shows: str, manner: str, *, size: str, cells: int, key: str = "magenta", shines: str = "", rows: int = 1, facing: str = "right", references: int = 1, without: str = "") -> str:
    """The whole order for one painting."""
    _, _, on_ground, even, frame = KINDS[kind]
    wide, high = (int(part) for part in size.split("x"))
    px = wide / cells
    colour, note = KEYS[key]
    parts = [f"Create exactly ONE image of {wide} x {high} pixels.",
             frame.format(shows=shows, ground=f"one flat colour, pure {colour}", rows=rows, s="s" if rows > 1 else "", facing=facing),
             EVEN if even else "It has the light of the place itself."]
    if shines:
        parts[-1] += f" Only this is light itself and is painted bright, in flat colours: {shines.rstrip('.')}."
    parts += [GRID.format(cells=cells, high=round(high / px), px=f"{px:.2g}", no_check="" if re.search(CHECK, manner, re.IGNORECASE) else "no dithering, "), f"Manner of drawing: {manner}", FIRST.format(first="first " if references > 1 else "")]
    if references > 1:
        parts.append(LIKE.format(s="s" if references > 2 else "", v="" if references > 2 else "s"))
    if without:
        parts.append(WITHOUT.format(without=without))
    return "\n\n".join([*parts, (note + " " if on_ground else "") + "No letters, no writing, no frame."]) + "\n"


def _size(what: str, text: Any) -> str:
    if not isinstance(text, str) or not re.fullmatch(r"[1-9]\d{2,3}x[1-9]\d{2,3}", text):
        raise ValueError(f"{what}: size is WIDTHxHEIGHT in px, not {json.dumps(text)}")
    return text


def without_words(what: str, words: Any) -> str:
    """What must not be there; empty when nothing was said."""
    if words is None:
        return ""
    words = " ".join(words.split()) if isinstance(words, str) else ""
    if not words or "..." in words:
        raise ValueError(f"{what}: say what must not be seen, or leave it out")
    return words if words[-1] in ".!?" else words + "."


# ------------------------------------------------------------------ the verbs
def draw(ideas_file: Path, output: Path, count: int) -> dict[str, Any]:
    """Some of many ideas, by chance; of several lists one from each. The ideas are yours; the tool has none."""
    given = forge_core.read_json(ideas_file, strict=True)
    lists = given if isinstance(given, dict) else {"": given}
    if not lists or not all(isinstance(ideas, list) for ideas in lists.values()):
        raise ValueError(f"{ideas_file.name} is a list of ideas, each in your own words, or several such lists, each with its name")
    said: dict[str, list[str]] = {}
    for name, ideas in lists.items():
        where = f"{name}: " if name else ""
        said[name] = [own_words(f"{where}idea {number}", idea, SHORTEST_IDEA) for number, idea in enumerate(ideas, 1)]
        if len({text.lower() for text in said[name]}) < len(ideas):
            raise ValueError(f"{where}two of the ideas are the same words")
        if count < 1 or len(ideas) < 3 * count:
            raise ValueError(f"{where}{len(ideas)} ideas are too few to draw {count}: write at least {3 * max(count, 1)}, as far apart as you can; what comes to mind first comes to mind first for everybody")
    if output.exists():
        raise FileExistsError(f"Refusing to replace {output}: what was drawn is drawn")
    lots = {name: random.SystemRandom().sample(range(len(ideas)), count) for name, ideas in said.items()}
    drawn: list[Any] = [{name: ideas[lots[name][row]] for name, ideas in said.items()} for row in range(count)]
    record: dict[str, Any] = {"drawn": drawn, "numbers": {name: [lot + 1 for lot in row] for name, row in lots.items()}, "ideas": said}
    if not isinstance(given, dict):                                                      # one list: the ideas themselves, without a name
        drawn = [row[""] for row in drawn]
        record = {"drawn": drawn, "numbers": record["numbers"][""], "ideas": said[""]}
    output.parent.mkdir(parents=True, exist_ok=True)
    forge_core.write_json(output, {"schema": SCHEMA, "tool": TOOL, **record})
    return {"status": "ok", "output": output.as_posix(), "drawn": drawn}


def manners(plan_file: Path, output_dir: Path) -> dict[str, Any]:
    plan = _entry(plan_file.name, forge_core.read_json(plan_file, strict=True), {"view", "place", "manners"}, {"size", "cells", "hero", "without", "like"})
    view = plan["view"]
    if view not in VIEWS:
        raise ValueError(f"view is one of {', '.join(VIEWS)}")
    like = plan.get("like", [])
    like = [plan_file.resolve().parent / name for name in ([like] if isinstance(like, str) else like)]
    if lost := [path for path in like if not path.is_file()]:
        raise ValueError(f"like: no picture {lost[0].as_posix()}")
    if not isinstance(plan["manners"], dict) or not (1 if like else 3) <= len(plan["manners"]) <= 6:
        raise ValueError("manners: three to six of them, far apart from each other: with one there is nothing to choose from (one is enough beside \"like\", for a mix or a correction)")
    place, size, without = own_words("place", plan["place"]), _size("size", plan.get("size", "1536x1024")), without_words("without", plan.get("without"))
    said = {name: own_words(f"manner {name!r}", words) for name, words in plan["manners"].items()}
    if wrong := [name for name in said if not re.fullmatch(r"[A-Za-z0-9_-]+", name)]:
        raise ValueError(f"manner {wrong[0]!r}: a name has only letters, digits, - and _")
    if len(set(said.values())) < len(said):
        raise ValueError("manners: two of them are the same words")
    wide, high = (int(part) for part in size.split("x"))
    cells = int(plan.get("cells", ACROSS[view]))
    if not 2 <= wide / cells <= 12:
        raise ValueError(f"cells: {cells} on {wide} px are {wide / cells:.1f} px each; 3 or 4 are drawn cleanly")
    rows = round(high * cells / wide)
    hero = int(plan.get("hero", round(rows * HERO[view])))
    if not 12 <= hero <= rows / 2:
        raise ValueError(f"hero: {hero} of {rows} pixels high; between 12 and half the picture")
    ordered, hero_px = round(hero / ENLARGED), round(hero * wide / cells)
    warnings = [f"{what} names {', '.join(named)}, which \"without\" forbids: what is named is painted; say it in other words" for what, words in {"place": place, **{f"manner {name!r}": words for name, words in said.items()}}.items()
                if (named := forbidden(words, without))]
    grounds = {name: [key for key in KEYS if not clash(words, key)] for name, words in said.items()}
    warnings += [f"manner {name!r} names colours that every ground colour would eat ({', '.join(sorted({eaten for key in KEYS for eaten in clash(said[name], key)}))}): single things could not be painted alone in it"
                 for name, free in grounds.items() if not free]
    with forge_core.staged_output(output_dir, prefix=".scene-manners-") as folder:
        todo = []
        for name, words in said.items():
            text = "\n\n".join([f"Create exactly ONE image of {wide} x {high} pixels.", PLACE.format(shows=place, view=VIEWS[view]), SCALE.format(hero=ordered, high=rows, times=round(rows / ordered)),
                                f"Manner of drawing: {words}",
                                *([MIXED.format(n=len(like)) if len(like) > 1 else CHOSEN] if like else []), *([WITHOUT.format(without=without)] if without else []),
                                PIXELS.format(cells=cells, high=rows, px=f"{wide / cells:.2g}") + " No letters, no writing, no interface, no frame."]) + "\n"
            (folder / f"{name}.txt").write_text(text, encoding="utf-8", newline="\n")
            todo.append({"name": name, "prompt": f"{name}.txt", "size": size, "references": [path.as_posix() for path in like], "outDir": (output_dir.resolve() / name).as_posix()})
        forge_core.write_json(folder / "todo.json", {"schema": SCHEMA, "tool": TOOL, "plan": forge_core.file_ref(plan_file, output_dir.parent), "cells": cells, "hero": hero, "heroPx": hero_px, "todo": todo, "grounds": grounds, "warnings": warnings, "next":
                              f"route_media.py image --prompt-file PROMPT --size SIZE [--reference FILE ...] --out-dir OUTDIR for every entry (all at the same time), then lay --hero {hero_px} them side by side and let the user choose or mix."})
    return {"status": "warn" if warnings else "ok", "outputDir": output_dir.as_posix(), "todo": [entry["name"] for entry in todo], "cells": cells, "hero": hero, "heroPx": hero_px, "grounds": grounds, "warnings": warnings}


def ask(plan_file: Path, output_dir: Path) -> dict[str, Any]:
    plan = _entry(plan_file.name, forge_core.read_json(plan_file, strict=True), {"manner", "paintings"}, {"folder"})
    home, folder_of = plan_file.resolve().parent, plan.get("folder", "gen")
    _entry("manner", plan["manner"], {"words", "picture"}, {"without"})
    if not isinstance(plan["paintings"], dict) or not plan["paintings"]:
        raise ValueError("paintings: name at least one")
    general, picture, without = own_words("manner: words", plan["manner"]["words"]), home / plan["manner"]["picture"], without_words("manner: without", plan["manner"].get("without"))
    if not picture.is_file():
        raise ValueError(f"manner: no picture {plan['manner']['picture']}: first the same place in three or four manners (scene_words.py manners), and one of them chosen by the user")

    def file_of(name: str) -> Path:
        return home / folder_of / name / "generated.png" if name in plan["paintings"] else home / name
    entries, later, there, warnings, eats = [], [], [], [], {}
    for name, entry in plan["paintings"].items():
        what = f"painting {name!r}"
        if not re.fullmatch(r"[A-Za-z0-9_-]+", name):
            raise ValueError(f"{what}: a name has only letters, digits, - and _")
        _entry(what, entry, {"kind", "shows"}, {"shines", "key", "cells", "size", "rows", "like", "manner", "facing"})
        if entry["kind"] not in KINDS:
            raise ValueError(f"{what}: kind is one of {', '.join(KINDS)}")
        size, cells, on_ground, *_ = KINDS[entry["kind"]]
        shows, key = own_words(f"{what}: shows", entry["shows"]), entry.get("key", "green" if entry["kind"] == "boards" else "magenta")
        if key not in KEYS:
            raise ValueError(f"{what}: key is one of {', '.join(KEYS)}")
        if entry.get("facing", "right") not in ("left", "right"):
            raise ValueError(f"{what}: facing is left or right")
        size, cells, like = _size(what, entry.get("size", size)), int(entry.get("cells", cells)), entry.get("like", [])
        like = [like] if isinstance(like, str) else like
        if not 1.5 <= int(size.split("x")[0]) / cells <= 24:
            raise ValueError(f"{what}: {cells} cells on {size} px are {int(size.split('x')[0]) / cells:.1f} px each; 3 to 8 are read well")
        if on_ground and (eaten := clash(f"{shows} {entry.get('shines', '')}", key)):
            warnings.append(f"{name}: its words name {', '.join(eaten)}, which the {key} ground would eat: take another \"key\"")
        if on_ground and not entry.get("manner") and clash(general, key):
            eats.setdefault(key, []).append(name)
        if file_of(name).is_file():
            there.append(name)
        elif missing := [other for other in like if not file_of(other).is_file()]:
            if unknown := [other for other in missing if other not in plan["paintings"]]:
                raise ValueError(f"{what}: like: no file {unknown[0]}")
            later.append(name)
        else:
            references = [picture, *(file_of(other) for other in like)]
            words = words_of(entry["kind"], shows, own_words(f"{what}: manner", entry["manner"]) if entry.get("manner") else general, size=size, cells=cells, key=key, shines=entry.get("shines", ""),
                             rows=int(entry.get("rows", 2 if entry["kind"] == "things" else 1)), facing=entry.get("facing", "right"), references=len(references), without=without)
            entries.append((name, words, size, references))
    warnings += [f"the manner names {', '.join(clash(general, key))}, which the {key} ground would eat: take another \"key\" for {', '.join(names)}" for key, names in eats.items()]
    with forge_core.staged_output(output_dir, prefix=".scene-ask-") as folder:
        for name, words, *_ in entries:
            (folder / f"{name}.txt").write_text(words, encoding="utf-8", newline="\n")
        forge_core.write_json(folder / "todo.json", {
            "schema": SCHEMA, "tool": TOOL, "plan": forge_core.file_ref(plan_file, output_dir.parent),
            "todo": [{"name": name, "prompt": f"{name}.txt", "size": size, "references": [path.as_posix() for path in references], "outDir": (home / folder_of / name).as_posix()} for name, _, size, references in entries],
            "later": later, "there": there, "warnings": warnings, "notProven": NOT_PROVEN,
            "next": "route_media.py image --prompt-file PROMPT --size SIZE --reference FIRST --reference SECOND ... --out-dir OUTDIR for every entry of todo (several at the same time); ask again for what is \"later\"."})
    return {"status": "warn" if warnings else "ok", "outputDir": output_dir.as_posix(), "todo": [name for name, *_ in entries], "later": later, "there": there, "warnings": warnings}


def lay(named: Sequence[tuple[str, Path]], target: Path, wide: int, columns: int, hero: int = 0) -> dict[str, Any]:
    """All pictures equally wide (never cut), in rows, each with its name below it; with a height in px a bar of this height stands at the left of each."""
    if target.exists():
        raise FileExistsError(f"Refusing to replace {target}")
    if not wide:
        try:
            wide = max(Image.open(file).width for _, file in named)
        except OSError as error:
            raise ValueError(f"cannot read a picture ({error})") from None
    font, pictures, bars = ImageFont.load_default(max(14, wide // 34)), [], []
    band, gap = max(26, wide // 17), max(8, wide // 60)
    for name, file in named:
        try:
            with Image.open(file) as opened:
                image = opened.convert("RGBA")
        except OSError as error:
            raise ValueError(f"cannot read {file} ({error})") from None
        ground = Image.new("RGBA", image.size, (128, 128, 128, 255))
        ground.alpha_composite(image)
        factor = wide / image.width
        whole = factor >= 1 and abs(factor - round(factor)) < 1e-6
        bars.append(round(hero * factor))
        pictures.append((name, ground.convert("RGB").resize((wide, max(1, round(image.height * factor))), Image.Resampling.NEAREST if whole else Image.Resampling.LANCZOS)))
    columns = columns or (2 if len(pictures) in (2, 4) else min(3, len(pictures)))
    rows = [pictures[i:i + columns] for i in range(0, len(pictures), columns)]
    heights = [max(image.height for _, image in row) for row in rows]
    page = Image.new("RGB", (columns * wide + (columns + 1) * gap, sum(heights) + len(rows) * (band + gap) + gap), (24, 24, 26))
    draw, y = ImageDraw.Draw(page), gap
    for r, (row, high) in enumerate(zip(rows, heights)):
        for i, (name, image) in enumerate(row):
            x = gap + i * (wide + gap)
            page.paste(image, (x, y))
            if bar := bars[r * columns + i]:
                draw.rectangle((x - gap + 2, y + image.height - bar, x - 3, y + image.height - 1), fill=(236, 236, 236))
            draw.text((x + 4, y + high + band // 2), name, (236, 236, 236), font=font, anchor="lm")
        y += high + band + gap
    target.parent.mkdir(parents=True, exist_ok=True)
    page.save(target)
    return {"status": "ok", "output": target.as_posix(), "pictures": [name for name, _ in named], "size": list(page.size)}


# ------------------------------------------------------------------ the command line
def _named(text: str) -> tuple[str, Path]:
    name, sign, file = text.partition("=")
    if not sign or not name.strip() or not file.strip():
        raise argparse.ArgumentTypeError(f"NAME=FILE, not {text!r}")
    return name.strip(), Path(file.strip())


def _cli(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    for name, text, run in (("manners", "the same place in several manners -> their words", lambda o: manners(o.plan, o.output_dir)),
                            ("ask", "paintings -> their words, sizes and references", lambda o: ask(o.plan, o.output_dir))):
        sub = commands.add_parser(name, help=text)
        sub.set_defaults(run=run)
        sub.add_argument("--plan", type=Path, required=True, help="the JSON file; its form: scene_words.py --help")
        sub.add_argument("--output-dir", type=Path, required=True, help="a new folder")
    sub = commands.add_parser("lay", help="pictures side by side, each with its name")
    sub.set_defaults(run=lambda o: lay(o.picture, o.output, o.wide, o.columns, o.hero))
    sub.add_argument("--picture", type=_named, action="append", required=True, help="NAME=FILE, once for every picture")
    sub.add_argument("--output", type=Path, required=True, help="a new PNG")
    sub.add_argument("--wide", type=int, default=0, help="px a picture is wide (default: its own size, so that its pixels can be judged)")
    sub.add_argument("--columns", type=int, default=0, help="pictures in a row (default: 2 or 3)")
    sub.add_argument("--hero", type=int, default=0, help="px: a bar of this height beside each picture, to compare the hero with (heroPx in todo.json)")
    sub = commands.add_parser("draw", help="many ideas -> a few of them, by chance")
    sub.set_defaults(run=lambda o: draw(o.plan, o.output, o.count))
    sub.add_argument("--ideas", dest="plan", type=Path, required=True, help='JSON: several lists of ideas in your own words, {"NAME": ["...", ...], ...}, or one: ["...", ...]')
    sub.add_argument("--count", type=int, default=3, help="how many are drawn (default 3)")
    sub.add_argument("--output", type=Path, required=True, help="a new JSON file: what was drawn, and all the ideas")
    options = parser.parse_args(argv)
    if getattr(options, "plan", None) and not options.plan.is_file():
        raise ValueError(f"no plan at {options.plan}")
    result = options.run(options)
    for text in result.get("warnings", []):
        print("warning: " + forge_core.ascii_text(text), file=sys.stderr)
    print(json.dumps(result, ensure_ascii=True))
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    return forge_core.run_cli(_cli, argv)


if __name__ == "__main__":
    raise SystemExit(main())

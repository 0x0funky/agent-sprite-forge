"""What is written over a playable HD-2D page: words, digits and keys as pictures, and painted boards on true cells.

  words  words.json (and a folder of painted parts) -> words.webp + boards.json, the sheet a page reads (hd2d_page.py build
         does this by itself; alone it is for looking at the letters)
  cut    one painted sheet of interface parts on flat green, magenta or blue -> each part as NAME.png, one pixel a cell

Painted parts are all optional; a plain one stands in for each that is missing:
  board.boss, board.hero        the two boards: the field for name and bar inside a thin rim, calm and dark
  sign.PART.0, sign.PART.1      the medal of a part of the boss, whole and broken, about 26 cells
  mark.1, mark.0                one mark of the last blow, won and still open, about 11 x 14 cells
--part names them in reading order, "-" for a thing to leave out. NAME=HIGH brings a medal or a mark to that many cells;
NAME=WIDExHIGH is for boards: they are read at the painter's own pixel, so that a thin rim stays whole, and only their calm
middle is shortened (or repeated) until they fit.

words.json, made for each fight:

  {"languages": {"zh": "中文", "en": "English"},            the first one is the default when the browser's own is not there
   "title": {"zh": "...", "en": "..."}, "title.sub": ...,
   "hero": ..., "boss": ..., "win": ...,                    names, and the line when the fight is won
   "part.NAME": ..., "part.NAME.sub": ...,                  what the player aims at; .locked: why it cannot be chosen yet
   "part.NAME.break": ..., "part.NAME.break.sub": ...,      the banner when it gives way
   "move.NAME": ..., "move.NAME.sub": ...,                  what the player does
   "note.NAME": ..., "banner.NAME": ...,                    lines and banners your own scripts call
   "fonts": {"zh": {"small": "FILE", "big": "FILE"}, "digits": "FILE"},   optional; else fonts of this computer
   "style": {"title": {"top": "#fff8e0", "low": "#ffb45a", "line": "#2a0d10", "size": [64, 40]}}}   optional

Everything the page itself says (dodge, block, press when the rings meet ...) is there in English and Traditional Chinese; for
another language, or another wording, give the same keys in words.json. A list of keys: WORDS below.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any, Sequence

import numpy as np
from PIL import Image, ImageDraw, ImageFont

_HERE = str(Path(__file__).resolve().parent)
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)
import forge_core  # noqa: E402  (this skill's vendored copies)
import forge_pixelgrid as pg  # noqa: E402
from hd2d_pictures import few_colours, oklab  # noqa: E402

SCHEMA = "generate2dmap.hd2d_boards.v1"
TOOL = {"name": "hd2d_boards", "version": forge_core.FORGE_PACKAGE_VERSION}
GROUNDS = {"green": (0, 255, 0), "magenta": (255, 0, 255), "blue": (0, 0, 255)}

# key: Traditional Chinese, English
WORDS = {
    "pick": ("攻擊哪裡？", "WHERE TO STRIKE?"), "locked": ("現在還打不到", "out of reach for now"),
    "perfect": ("會心！", "PERFECT!"), "early": ("太早", "EARLY"), "dodged": ("閃避！", "DODGE!"), "blocked": ("格擋！", "BLOCK!"),
    "counter": ("反擊！", "COUNTER!"), "ready": ("最後一擊！", "THE LAST BLOW!"), "lose": ("倒下了……", "SHE FALLS ..."), "win": ("勝利！", "VICTORY!"),
    "h.start": ("開始", "start"), "h.skip": ("跳過", "skip"), "h.ok": ("決定", "strike"), "h.time": ("圈圈重合時按", "press when the rings meet"),
    "h.away": ("閃避", "dodge"), "h.up": ("跳起來", "jump"), "h.hold": ("格擋", "block"), "h.cut": ("斬落", "cut it down"),
    "h.noblock": ("擋不住", "cannot be blocked"), "h.finish": ("最後一擊", "the last blow"), "h.retry": ("從這裡再試一次", "try again from here"),
    "h.again": ("再打一次", "play again"), "h.sound": ("聲音", "sound"),
    "t.start": ("點一下開始", "tap to start"), "t.pick": ("點部位、點招式", "tap a part, tap a move"), "t.time": ("圈圈重合時點一下", "tap when the rings meet"),
    "t.both": ("右半邊點：閃避　左半邊點：格擋", "tap right: dodge   tap left: block"), "t.away": ("擋不住！點一下閃避", "cannot be blocked: tap to dodge"),
    "t.up": ("擋不住！點一下跳起來", "cannot be blocked: tap to jump"), "t.hold": ("點一下格擋", "tap to block"), "t.cut": ("點一下斬落", "tap to cut it down"),
    "t.finish": ("點一下：最後一擊", "tap: the last blow"), "t.retry": ("點一下再試一次", "tap to try again"), "t.again": ("點一下再打一次", "tap to play again"),
    "r.time": ("時間", "time"), "r.perfect": ("會心", "perfect"), "r.dodge": ("閃避", "dodges"), "r.block": ("格擋", "blocks"), "r.hurt": ("被打中", "hits taken"),
    "key.space": ("空白鍵", "SPACE"), "key.enter": ("Enter", "Enter"), "key.x": ("X", "X"), "key.l": ("L", "L"), "key.m": ("M", "M"),
}
NEEDED = ("title", "hero", "boss")
# size of Chinese / Latin letters, the big font, colour at the top and at the foot, line around, its width, gap between letters
STYLES: dict[str, dict[str, Any]] = {
    "plain": {"size": (16, 12), "big": False, "top": "#fffaec", "low": "#ffe2b0", "line": "#140a18", "thick": 1, "gap": 0},
    "name": {"size": (16, 12), "big": False, "top": "#fff6e0", "low": "#ffd9a0", "line": "#140606", "thick": 1, "gap": 0},
    "ask": {"size": (18, 12), "big": False, "top": "#d8f2ff", "low": "#9cd8f4", "line": "#0c1022", "thick": 1, "gap": 0},
    "part": {"size": (30, 24), "big": True, "top": "#fffaec", "low": "#ffb860", "line": "#2a0c14", "thick": 2, "gap": 0},
    "move": {"size": (22, 18), "big": True, "top": "#fffaec", "low": "#ffc678", "line": "#2a0c14", "thick": 1, "gap": 0},
    "call": {"size": (22, 18), "big": True, "top": "#fffdf0", "low": "#ffa23a", "line": "#2a0a12", "thick": 1, "gap": 1},
    "cool": {"size": (22, 18), "big": True, "top": "#f4ffff", "low": "#7ce0ff", "line": "#0c1030", "thick": 1, "gap": 1},
    "grey": {"size": (22, 18), "big": True, "top": "#d8d0d8", "low": "#a8a0b0", "line": "#1a121e", "thick": 1, "gap": 1},
    "title": {"size": (60, 40), "big": True, "top": "#fffbee", "low": "#ffb45a", "line": "#2a0d10", "thick": 2, "gap": 3},
    "sub": {"size": (18, 12), "big": False, "top": "#fff0d0", "low": "#ffd49a", "line": "#1c0a16", "thick": 1, "gap": 0},
    "banner": {"size": (44, 27), "big": True, "top": "#fffdf0", "low": "#ff9a34", "line": "#3a0a12", "thick": 2, "gap": 0},
}
FONTS = {  # first one that is there; "small" for lines, "big" for names and banners
    "zh": {"small": ["msjhbd.ttc", "PingFang.ttc", "STHeiti Medium.ttc", "NotoSansCJK-Bold.ttc", "NotoSansTC-Bold.otf", "wqy-zenhei.ttc"], "big": []},
    "zh-cn": {"small": ["msyhbd.ttc", "PingFang.ttc", "STHeiti Medium.ttc", "NotoSansCJK-Bold.ttc", "wqy-zenhei.ttc"], "big": []},
    "ja": {"small": ["YuGothB.ttc", "meiryob.ttc", "ヒラギノ角ゴシック W6.ttc", "NotoSansCJK-Bold.ttc"], "big": []},
    "ko": {"small": ["malgunbd.ttf", "AppleSDGothicNeo.ttc", "NotoSansCJK-Bold.ttc"], "big": []},
    "": {"small": ["tahomabd.ttf", "Tahoma Bold.ttf", "Verdana Bold.ttf", "DejaVuSans-Bold.ttf"], "big": ["cambriab.ttf", "georgiab.ttf", "Georgia Bold.ttf", "DejaVuSerif-Bold.ttf"]},
}
DIGITS = ["impact.ttf", "Impact.ttf", "DejaVuSansCondensed-Bold.ttf", "DejaVuSans-Bold.ttf"]
SETS = {"a": (24, "#ff9a2c"), "b": (30, "#ff9a2c"), "c": (44, "#ff9a2c"), "d": (68, "#ff6a2c"), "r": (26, "#7ce0ff")}     # damage: small, perfect, break, last, hers
ARROW = ("...#...", "..##...", ".######", "#######", ".######", "..##...", "...#...")
STAR = ("....#....", "....#....", "...ooo...", "...oyo...", "##oywyo##", "...oyo...", "...ooo...", "....#....", "....#....")


def colour(value: str) -> tuple[int, int, int]:
    value = value.lstrip("#")
    return int(value[:2], 16), int(value[2:4], 16), int(value[4:6], 16)


def font_folders() -> list[Path]:
    if os.name == "nt":
        places = [Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts", Path(os.environ.get("LOCALAPPDATA", ".")) / "Microsoft/Windows/Fonts"]
    elif sys.platform == "darwin":
        places = [Path("/System/Library/Fonts"), Path("/System/Library/Fonts/Supplemental"), Path("/Library/Fonts"), Path.home() / "Library/Fonts"]
    else:
        places = [Path("/usr/share/fonts"), Path("/usr/local/share/fonts"), Path.home() / ".local/share/fonts", Path.home() / ".fonts"]
    return [place for place in places if place.is_dir()]


class Fonts:
    def __init__(self, own: dict[str, Any], base: Path):
        self.own, self.base, self.found = own, base, {}
        self.folders = font_folders()

    def _look(self, names: list[str]) -> str | None:
        for name in names:
            for folder in self.folders:
                if (folder / name).is_file():
                    return str(folder / name)
                hit = next(folder.rglob(name), None) if os.name != "nt" else None
                if hit:
                    return str(hit)
        return None

    def of(self, language: str, big: bool, latin: bool) -> str:
        key = (language, big, latin)
        if key not in self.found:
            size, own = ("big" if big else "small"), self.own.get(language, {})
            named = own.get(size) or own.get("small")
            if named:
                file = Path(named) if Path(named).is_absolute() else self.base / named
                if not file.is_file():
                    raise ValueError(f"words.json: no font at {file}")
                self.found[key] = str(file)
            else:
                kind = FONTS[""] if latin else FONTS.get(language.lower(), FONTS.get(language.lower().split("-")[0], FONTS["zh"]))
                file = self._look(kind[size] or kind["small"]) or self._look(kind["small"]) or (self._look(FONTS["zh-cn"]["small"]) if not latin else None)
                if not file:
                    raise ValueError(f"no font for {language!r} on this computer; name one in words.json: \"fonts\": {{\"{language}\": {{\"small\": \"FILE.ttf\"}}}}")
                self.found[key] = file
        return self.found[key]

    def digits(self) -> str:
        named = self.own.get("digits")
        file = str(self.base / named) if named and not Path(named).is_absolute() else named or self._look(DIGITS)
        return file or self.of("en", True, True)


def letters(text: str, size: int, file: str, top: str, low: str, line: str, thick: int = 1, gap: int = 0, small: bool = False, cover: int = 108) -> np.ndarray:
    """One-bit letters with a stepped colour from top to low and a line around them -> RGBA cells."""
    from scipy import ndimage
    font = ImageFont.truetype(file, size)
    shapes = []
    for part in (text if gap else [text]):
        wide = max(font.getbbox(part)[2], int(font.getlength(part))) + 6
        picture = Image.new("1" if small else "L", (wide, size + 14 + size // 4))
        pen = ImageDraw.Draw(picture)
        if small:
            pen.fontmode = "1"
        pen.text((3, 5), part, font=font, fill=1 if small else 255)
        shape = np.array(picture) if small else np.array(picture) > cover
        used = np.nonzero(shape.any(0))[0]
        shapes.append(shape if not gap else shape[:, used[0]:used[-1] + 1] if len(used) else np.zeros((shape.shape[0], size // 3), bool))
    solid = shapes[0]
    for shape in shapes[1:]:
        solid = np.concatenate([solid, np.zeros((solid.shape[0], gap), bool), shape], 1)
    rows, columns = np.nonzero(solid.any(1))[0], np.nonzero(solid.any(0))[0]
    if not len(rows):
        raise ValueError(f"nothing to see in the word {text!r} with {Path(file).name}")
    solid = np.pad(solid[rows[0]:rows[-1] + 1, columns[0]:columns[-1] + 1], thick + 1)
    around = ndimage.binary_dilation(solid, structure=np.ones((3, 3)) if thick > 1 else None, iterations=thick)
    cells = np.zeros((*solid.shape, 4), np.uint8)
    cells[around] = (*colour(line), 255)
    high = len(solid)
    a, b = np.array(colour(top), float), np.array(colour(low), float)
    for y in range(high):
        step = round(min(1, max(0, (y - thick - 1) / max(1, high - 2 * thick - 3))) * 4) / 4
        cells[y, solid[y]] = (*(a + (b - a) * step).astype(int), 255)
    return cells


def stroke(wide: int, high: int, seed: int, cover: float, edge: tuple[str, str]) -> np.ndarray:
    """A dark stroke with torn ends and a thin bright edge, to put words on."""
    from scipy import ndimage
    random = np.random.default_rng(seed)
    torn = ndimage.gaussian_filter1d(random.random((high, 90)), 1.1, axis=0)
    torn = (torn - torn.min()) / np.ptp(torn)
    x = np.arange(wide)[None]
    reach = 10 + 34 * torn[:, :1] + 27 * np.linspace(-1, 1, high)[:, None] ** 2
    inside = np.minimum(x, wide - 1 - x) - reach
    grain = ndimage.gaussian_filter(random.random((high, wide)), (.6, 5.))
    grain = (grain - grain.min()) / np.ptp(grain)
    solid = inside > -26 * (grain - .45)
    up, down = (ndimage.gaussian_filter1d(random.random(wide), 6) * 6 for _ in range(2))
    y = np.arange(high)[:, None]
    solid &= (y >= np.round(up - up.min())[None]) & (y < high - np.round(down - down.min())[None])
    cells = np.zeros((high, wide, 4), np.uint8)
    cells[solid] = (16, 9, 20, int(255 * cover))
    border = solid & ~ndimage.binary_erosion(solid, structure=np.array([[0, 1, 0], [0, 1, 0], [0, 1, 0]]))
    cells[border & (grain > .42)] = (*colour(edge[0]), 255)
    cells[border & (grain > .62)] = (*colour(edge[1]), 255)
    return cells


def cap(face: np.ndarray, wide: int = 0, down: bool = False) -> np.ndarray:
    """A key of the keyboard with a one-bit face; held down it is golden and lies lower."""
    high, w = 19, max(19, face.shape[1] + 8, wide)
    cells = np.zeros((high, w, 4), np.uint8)
    cells[1:-1, :] = cells[:, 1:-1] = (14, 8, 20, 255)
    cells[1:-1, 1:-1] = (169, 156, 140, 255)
    cells[1:-4, 1:-1] = (244, 236, 220, 255)
    cells[1, 1:-1] = 255
    y, x = (high - 3 - face.shape[0]) // 2, (w - face.shape[1]) // 2
    cells[y:y + face.shape[0], x:x + face.shape[1]][face] = (28, 20, 36, 255)
    if not down:
        return cells
    lower = np.zeros_like(cells)
    top = cells[:-3].copy()
    pale = (top[..., :3] == (244, 236, 220)).all(-1) | (top[..., :3] == 255).all(-1)
    top[..., :3][pale] = (255, 208, 90)
    lower[2:-1], lower[-1] = top, cells[-1]
    lower[-2, 1:-1] = (168, 112, 28, 255)
    return lower


def _face(text: str, size: int, file: str) -> np.ndarray:
    cells = letters(text, size, file, "#ffffff", "#ffffff", "#000000", 0, 0, True)
    solid = cells[..., 0] > 128
    rows, columns = np.nonzero(solid.any(1))[0], np.nonzero(solid.any(0))[0]
    return solid[rows[0]:rows[-1] + 1, columns[0]:columns[-1] + 1]


def _drawn(rows: tuple[str, ...], colours: dict[str, str]) -> np.ndarray:
    cells = np.zeros((len(rows), len(rows[0]), 4), np.uint8)
    for y, line in enumerate(rows):
        for x, one in enumerate(line):
            if one != ".":
                cells[y, x] = (*colour(colours[one]), 255)
    return cells


def style_of(key: str) -> str:
    if key.endswith(".sub") or key.endswith(".locked") or key == "locked":
        return "sub"
    if key.startswith("banner.") or (key.startswith("part.") and key.endswith(".break")):
        return "banner"
    return {"title": "title", "boss": "name", "hero": "name", "pick": "ask", "dodged": "cool", "blocked": "cool", "early": "grey"}.get(key) or \
        {"part": "part", "move": "move", "h": "plain", "t": "plain", "r": "plain"}.get(key.split(".")[0], "call")


def make(words_file: Path, folder: Path, boards: Path | None = None) -> dict[str, Any]:
    """words.json (and painted boards, signs, marks: NAME.png) -> words.webp + boards.json (name -> x, y, width, height)."""
    try:
        told = json.loads(words_file.read_text(encoding="utf-8-sig"))
    except json.JSONDecodeError as problem:
        raise ValueError(f"{words_file}: not valid JSON ({problem})") from None
    languages = told.pop("languages", None)
    if not isinstance(languages, dict) or not languages:
        raise ValueError(f'{words_file}: "languages" is missing, for example {{"en": "English"}}')
    fonts = Fonts(told.pop("fonts", {}), words_file.parent)
    styles = {name: {**style, **{k: tuple(v) if isinstance(v, list) else v for k, v in told.get("style", {}).get(name, {}).items()}} for name, style in STYLES.items()}
    told.pop("style", None)
    default = {"zh": 0, "zh-tw": 0, "en": 1}
    cells: dict[str, np.ndarray] = {}
    text: dict[str, str] = {}
    missing = []
    for language in languages:
        rows = {key: pair[default[language.lower()]] for key, pair in WORDS.items()} if language.lower() in default else {}
        for key, one in told.items():
            value = one.get(language) if isinstance(one, dict) else one if isinstance(one, str) and len(languages) == 1 else None
            if value:
                rows[key] = value
            elif key not in rows:
                missing.append(f"{key} ({language})")
        missing += [f"{key} ({language})" for key in (*WORDS, *NEEDED) if key not in rows]
        for key, value in rows.items():
            latin = value.isascii()
            style = styles[style_of(key)]
            size = style["size"][1 if latin else 0]
            file = fonts.of(language, style["big"], latin)
            name = f"{language}.{key}"
            if key.startswith("key."):
                face = _face(value, 12 if latin and len(value) > 1 else 16, file)
                cells[name], cells[name + ".1"] = cap(face), cap(face, down=True)
            elif style_of(key) == "banner":
                def one_letter(letter: str, size: int, top: str = "#ffffff", low: str = "#ffffff") -> np.ndarray:
                    return letters(letter, size, file, top, low, style["line"], style["thick"])
                while size > 14 and sum((8 if latin else 12) if c == " " else one_letter(c, size).shape[1] - (4 if latin else 0) for c in value) > 218:
                    size -= 1
                for i, letter in enumerate(value):
                    if letter != " ":
                        for state, pair in enumerate((("#ffffff", "#ffffff"), ("#ffffff", "#ffe6b4"), (style["top"], style["low"]))):
                            cells[f"{name}.{i}.{state}"] = one_letter(letter, size, *pair)
                text[name] = value
            else:
                hint = key.startswith("part.") and not key.endswith(".break.sub")                 # under the name of a part, on the board at the right edge
                moves = sum(one.startswith("move.") and one.count(".") == 1 for one in told)           # their names stand side by side
                limit = 190 if hint else 4 + 184 // max(2, moves) if style_of(key) == "move" else {"title": 440, "ask": 210, "sub": 230, "name": 100}.get(style_of(key), 440)
                for smaller in range(size, max(9, round(size * .65)) - 1, -1):                  # long words get smaller letters, within reason
                    cells[name] = letters(value, smaller, file, style["top"], style["low"], style["line"], style["thick"], style["gap"], not style["big"])
                    if cells[name].shape[1] <= limit:
                        break
                if cells[name].shape[1] > limit:
                    raise ValueError(f"words.json: {key} ({language}) is {cells[name].shape[1]} cells wide, at most {limit} fit; say it shorter")
        for i, way in enumerate(("left", "down", "right", "up")):
            face = np.rot90(np.array([[c == "#" for c in row] for row in ARROW]), i)
            cells[f"{language}.key.{way}"], cells[f"{language}.key.{way}.1"] = cap(face), cap(face, down=True)
    if missing:
        raise ValueError(f"{words_file}: words are missing: " + ", ".join(sorted(set(missing))[:24]))
    for here in languages:                                                  # the sign that leads to the next language shows that one's own name
        after = list(languages)[(list(languages).index(here) + 1) % len(languages)]
        latin = languages[after].isascii()
        plain = styles["plain"]
        cells[f"{here}.h.language"] = letters(languages[after], plain["size"][1 if latin else 0], fonts.of(after, False, latin), plain["top"], plain["low"], plain["line"], 1, 0, True)
    digits = fonts.digits()
    for name, (size, low) in SETS.items():
        for digit in "0123456789":
            for state, pair in enumerate((("#ffffff", "#ffffff"), ("#ffffff", "#ffe9a8"), ("#fffdf0", low))):
                cells[f"n{name}{digit}.{state}"] = letters(digit, size, digits, *pair, "#3c0a18", 2 if size > 28 else 1, cover=120)
    first = next(iter(languages))
    for digit in "0123456789:":
        cells["nt" + digit] = letters(digit, 14, fonts.of(first, False, True), "#fffaec", "#ffe2b0", "#140a18", 1, 0, True)
    edge = tuple(told.get("edge", ("#d65422", "#ffbe54")))
    for name, (wide, high, seed, cover) in {"pick": (300, 88, 11, .84), "banner": (330, 92, 7, .84), "strip": (380, 34, 9, .80), "hint": (300, 25, 3, .72), "result": (320, 122, 21, .86)}.items():
        cells["band." + name] = stroke(wide, high, seed, cover, edge)
    star = {"#": "ffe9b0", "o": "ffb43c", "y": "ffe27a", "w": "ffffff"}
    cells["mark.1"], cells["mark.0"] = _drawn(STAR, star), _drawn(STAR, {key: "4a3444" if key in "#o" else "6a4c58" for key in star})
    if boards:
        for file in sorted(boards.glob("*.png")):
            with Image.open(file) as opened:
                painted = np.array(opened.convert("RGBA"))
            painted[painted[..., 3] < 8] = 0
            if painted.shape[0] > 270 or painted.shape[1] > 480:
                raise ValueError(f"{file.name}: {painted.shape[1]} x {painted.shape[0]} cells; the whole interface has 480 x 270")
            cells[file.stem] = painted
    places, sheet = _sheet(cells)
    Image.fromarray(sheet, "RGBA").save(folder / "words.webp", lossless=True, quality=60, method=4)
    record = {"at": places, "text": text, "languages": languages}
    (folder / "boards.json").write_text(json.dumps(record, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    return record


def _sheet(cells: dict[str, np.ndarray], width: int = 1024) -> tuple[dict[str, list[int]], np.ndarray]:
    places: dict[str, list[int]] = {}
    seen: dict[tuple, str] = {}
    x = y = 1
    row = 0
    for name in sorted(cells, key=lambda key: (-cells[key].shape[0], -cells[key].shape[1], key)):
        one = cells[name]
        key = (one.shape, one.tobytes())
        if key in seen:
            places[name] = places[seen[key]]
            continue
        high, wide = one.shape[:2]
        if x + wide + 1 > width:
            x, y, row = 1, y + row + 2, 0
        places[name] = [x, y, wide, high]
        seen[key] = name
        x, row = x + wide + 2, max(row, high)
    sheet = np.zeros((y + row + 1, width, 4), np.uint8)
    for name, (x, y, wide, high) in places.items():
        sheet[y:y + high, x:x + wide] = cells[name]
    return places, sheet


# ------------------------------------------------------------------ painted parts
def _lead(picture: np.ndarray, ground: Sequence[int]) -> np.ndarray:
    """How much the ground's channels lead the others, per pixel."""
    pixels = picture.astype(int)
    return pixels[..., [c for c in range(3) if ground[c]]].min(-1) - pixels[..., [c for c in range(3) if not ground[c]]].max(-1)


def painted_pixel(part: np.ndarray) -> float:
    """How many px of a painting one of its own square pixels has: the distance most lines of a part keep from the next one."""
    gaps = []
    for axis in (1, 0):
        change = pg.change_profile(part.astype(np.float32), axis, 0, part.shape[1 - axis])
        lines = np.nonzero((change[1:-1] > change[:-2]) & (change[1:-1] >= change[2:]) & (change[1:-1] > .06 * change.max()))[0]
        gaps.append(np.diff(lines))
    gaps = np.concatenate(gaps)
    gaps = gaps[(gaps >= 3) & (gaps <= 14)]
    if len(gaps) < 4:
        raise ValueError("no pixels can be made out in a painted board; ask the painter for hard square pixels, or give only its height")
    return float(np.median(gaps))


def to_width(cells: np.ndarray, wide: int) -> np.ndarray:
    """A board made wider or narrower in its calm middle: columns are left out, or come twice, where both sides of the joint look alike."""
    have = cells.shape[1]
    if wide == have:
        return cells
    look = np.where(cells[..., 3:] > 0, cells[..., :3], 0).astype(float)
    apart = abs(have - wide)
    if wide < have:
        starts = range(max(1, have // 5), max(2, have - have // 5 - apart))
        cost = {a: abs(look[:, a - 1] - look[:, a + apart - 1]).mean() + abs(look[:, a] - look[:, a + apart]).mean() for a in starts}
        if not cost:
            raise ValueError(f"a side of {have} cells is too long for {wide}; paint the board smaller, or ask for more")
        a = min(cost, key=cost.get)
        return np.concatenate([cells[:, :a], cells[:, a + apart:]], 1)
    starts = range(have // 5, have - have // 5 - apart)
    cost = {a: abs(look[:, a + apart - 1] - look[:, a - 1]).mean() + abs(look[:, a + apart] - look[:, a]).mean() for a in starts}
    if not cost:
        raise ValueError(f"a side of {have} cells is too short for {wide}; paint the board larger, or ask for less")
    a = min(cost, key=cost.get)
    return np.concatenate([cells[:, :a + apart], cells[:, a:]], 1)


def _voted(crop: np.ndarray, gone: np.ndarray, high: int, columns: int, colours: int, line: float) -> np.ndarray:
    """A part brought to so many cells: every cell takes the colour most of its pixels carry, the dark line from a share of `line` on."""
    solid = crop[~gone].astype(float)
    random = np.random.default_rng(1)
    palette = np.unique(few_colours(solid[random.choice(len(solid), min(len(solid), 16000), replace=False)], colours), axis=0)
    lab, paint = oklab(palette), oklab(solid)
    flat = np.full(gone.shape, len(palette))
    flat[~gone] = np.concatenate([((paint[i:i + 20000, None] - lab[None]) ** 2).sum(-1).argmin(1) for i in range(0, len(paint), 20000)])
    row = np.minimum(((np.arange(crop.shape[0]) + .5) * high / crop.shape[0]).astype(int), high - 1)
    column = np.minimum(((np.arange(crop.shape[1]) + .5) * columns / crop.shape[1]).astype(int), columns - 1)
    votes = np.bincount(((row[:, None] * columns + column[None]) * (len(palette) + 1) + flat).ravel(), minlength=high * columns * (len(palette) + 1)).reshape(high, columns, -1)
    votes = votes / votes.sum(-1, keepdims=True)
    best = votes[..., :-1].argmax(-1)
    dark = np.nonzero(palette.sum(-1) < 150)[0]
    if len(dark):
        best = np.where(votes[..., dark].sum(-1) >= line, dark[votes[..., dark].argmax(-1)], best)
    cells = np.zeros((high, columns, 4), np.uint8)
    there = votes[..., -1] < .5
    cells[there, :3], cells[there, 3] = palette[best[there]], 255
    return cells


def painted_parts(sheet: Path, wanted: Sequence[str], colours: int = 24, line: float = .52) -> tuple[dict[str, np.ndarray], dict[str, Any]]:
    """The parts of a painted sheet in reading order, each on true cells, and how large a cell was in the painting."""
    from scipy import ndimage
    with Image.open(sheet) as opened:
        picture = np.array(opened.convert("RGB"))
    border = np.concatenate([picture[:3].reshape(-1, 3), picture[-3:].reshape(-1, 3), picture[:, :3].reshape(-1, 3), picture[:, -3:].reshape(-1, 3)])
    share = {name: float((_lead(border, ground) > 90).mean()) for name, ground in GROUNDS.items()}
    name = max(share, key=share.get)
    if share[name] < .8:
        raise ValueError(f"{sheet.name}: the parts must stand on flat green, magenta or blue")
    empty = _lead(picture, GROUNDS[name]) > 40
    label, _ = ndimage.label(ndimage.binary_dilation(~empty, iterations=5), structure=np.ones((3, 3)))
    label[empty] = 0
    found = []
    for index, box in enumerate(ndimage.find_objects(label), 1):
        if box is not None and (label[box] == index).sum() >= max(40, picture.shape[0] * picture.shape[1] // 8000):
            found.append((box, index))
    rows: list[list] = []
    for one in sorted(found, key=lambda item: item[0][0].start + item[0][0].stop):
        middle = (one[0][0].start + one[0][0].stop) / 2
        if rows and any(part[0][0].start < middle < part[0][0].stop for part in rows[-1]):
            rows[-1].append(one)
        else:
            rows.append([one])
    found = [one for row in rows for one in sorted(row, key=lambda item: item[0][1].start)]
    seen = "; ".join(", ".join(f"{b[1].stop - b[1].start}x{b[0].stop - b[0].start}" for b, _ in row) for row in rows)
    if len(found) != len(wanted):
        raise ValueError(f"{sheet.name} holds {len(found)} parts ({seen} px, row by row), {len(wanted)} were named; use - for one to leave out")
    parts, record = {}, {}
    for (box, index), told in zip(found, wanted):
        if told == "-":
            continue
        key, _, size = told.partition("=")
        numbers = [int(value) for value in size.lower().split("x")] if size.replace("x", "").replace("X", "").isdigit() else []
        if not key or key in parts or len(numbers) not in (1, 2) or not 4 <= numbers[-1] <= 270 or not 4 <= numbers[0] <= 480:
            raise ValueError(f"--part {told}: NAME=HIGH or NAME=WIDExHIGH in cells, every name once")
        near = tuple(slice(max(0, side.start - 12), side.stop + 12) for side in box)
        crop, gone = picture[near].copy(), label[near] != index
        crop[gone] = GROUNDS[name]
        if len(numbers) == 2:
            read = pg.snap_picture(crop, colors=min(colours, 14), key=GROUNDS[name], period=painted_pixel(crop), method="walk")
            cells, cell = read["sprite"], sum(read["cell"]) / 2
            columns, high = cells.shape[1], cells.shape[0]
            cells = to_width(to_width(cells, numbers[0]).transpose(1, 0, 2), numbers[1]).transpose(1, 0, 2)
        else:
            crop, gone, high = picture[box], label[box] != index, numbers[0]
            cell, columns = crop.shape[0] / high, max(1, round(crop.shape[1] * high / crop.shape[0]))
            if cell < 1.8:
                raise ValueError(f"{key} is only {crop.shape[0]} px high in the painting: too small for {high} cells")
            cells = _voted(crop, gone, high, columns, colours, line)
        parts[key] = cells
        record[key] = {"file": key + ".png", "size": [cells.shape[1], cells.shape[0]], "painted": [columns, high], "cellPx": round(cell, 2)}
    return parts, record


def cmd_cut(o: argparse.Namespace) -> dict:
    parts, record = painted_parts(o.sheet, o.part, o.colors)
    with forge_core.staged_output(o.output_dir, prefix=".hd2d-boards-") as folder:
        look = Image.new("RGB", (980, sum(cells.shape[0] * 2 + 12 for cells in parts.values()) + 12), (70, 84, 104))
        y = 12
        for name, cells in parts.items():
            picture = Image.fromarray(cells, "RGBA")
            picture.save(folder / f"{name}.png")
            large = picture.resize((picture.width * 2, picture.height * 2), Image.Resampling.NEAREST)
            look.paste(large, (12, y), large)
            y += large.height + 12
        (folder / "look").mkdir()
        look.save(folder / "look" / "parts.png")
        forge_core.write_json(folder / "parts.json", {"schema": SCHEMA, "tool": TOOL, "sheet": forge_core.file_ref(o.sheet, o.output_dir.parent), "parts": record,
                                                      "qa": {"status": "pass", "notProven": ["That words can be read on the boards: look at the page itself."]}})
    return {"status": "ok", "outputDir": o.output_dir.as_posix(), "parts": {name: one["size"] for name, one in record.items()}}


def cmd_words(o: argparse.Namespace) -> dict:
    with forge_core.staged_output(o.output_dir, prefix=".hd2d-boards-") as folder:
        record = make(o.words, folder, o.boards)
        size = (folder / "words.webp").stat().st_size
    return {"status": "ok", "outputDir": o.output_dir.as_posix(), "pictures": len(record["at"]), "languages": list(record["languages"]), "bytes": size}


def _cli(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").encode("ascii", "replace").decode(), formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    sub = commands.add_parser("words", help="the letters of a page as one sheet")
    sub.add_argument("--words", type=Path, required=True, help="words.json")
    sub.add_argument("--boards", type=Path, help="folder of painted parts (NAME.png)")
    sub.set_defaults(run=cmd_words)
    sub = commands.add_parser("cut", help="a painted sheet of interface parts on true cells")
    sub.add_argument("--sheet", type=Path, required=True)
    sub.add_argument("--part", action="append", required=True, metavar="NAME=[WIDEx]HIGH", help="one for every part of the sheet, in reading order")
    sub.add_argument("--colors", type=int, default=24, help="colours of one part (default 24)")
    sub.set_defaults(run=cmd_cut)
    for sub in commands.choices.values():
        sub.add_argument("--output-dir", type=Path, required=True, help="a new folder")
    args = parser.parse_args(argv)
    forge_core.require_modules(["scipy"])
    print(json.dumps(args.run(args), ensure_ascii=True))
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    return forge_core.run_cli(_cli, argv)


if __name__ == "__main__":
    raise SystemExit(main())

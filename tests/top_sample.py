"""Two small maps without a painter, for the tests of top_down.py: a shore with a hut, a tree, grass, a pier over water that falls down a step, and
a yard behind an exit; a hero of a few cells and somebody who stands there. What an image model would paint is made here by rule."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from PIL import Image

MAGENTA, BLUE = (255, 0, 255), (0, 0, 255)
SAND, PATH, TURF, WALL = (214, 190, 140), (150, 110, 74), (96, 140, 70), (90, 90, 100)
MANNER = "Flat squares for a test, four tones for every form, no outline, everything seen from above, the light even."


def _save(cells: np.ndarray, path: Path, px: int) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(np.repeat(np.repeat(cells.astype(np.uint8), px, 0), px, 1)).save(path)


def _grain(shape, colour, seed: int, most: int = 14) -> np.ndarray:
    """A colour with a few lighter and darker cells, as a painted surface has them."""
    steps = np.random.default_rng(seed).integers(0, 4, shape)[..., None] * (2 * most / 3) - most
    return np.clip(np.array(colour, float) + steps, 0, 255)


def _page(high: int, wide: int, colour=MAGENTA) -> np.ndarray:
    return np.tile(np.array(colour, float), (high, wide, 1))


def things() -> dict[str, np.ndarray]:
    """What is painted on the sheets: name -> cells, magenta or blue where nothing is."""
    hut = _grain((36, 40), (150, 90, 60), 1)
    hut[14:22, 8:16] = (255, 226, 120)
    crate, pier = _grain((12, 14), (170, 130, 70), 2), _grain((30, 84), (130, 96, 60), 3)
    bush = _page(14, 20)
    y, x = np.mgrid[:14, :20]
    round_ = ((x - 9.5) / 10) ** 2 + ((y - 7) / 7.2) ** 2 < 1
    bush[round_] = _grain((14, 20), (70, 120, 60), 4)[round_]
    tree = _page(56, 40, BLUE)
    y, x = np.mgrid[:56, :40]
    crown = ((x - 19.5) / 19.5) ** 2 + ((y - 19) / 19) ** 2 < 1
    tree[36:, 16:24] = _grain((20, 8), (110, 80, 50), 5)
    tree[crown] = _grain((56, 40), (60, 130, 70), 6)[crown]
    out = {"hut": hut, "crate": crate, "bush": bush, "pier": pier, "tree": tree}
    for k in range(6):
        tuft = _page(12, 11)
        tuft[10:] = _grain((2, 11), (60, 110, 50), 30 + k)
        for blade in range(0, 11, 2):
            tall = 6 + (blade * 3 + k * 5) % 7
            tuft[12 - tall:, blade] = _grain((tall,), (80, 150, 60), 10 + k + blade)
        out[f"tuft{k}"] = tuft
    return out


SHEETS = {
    "things": {"what": "A hut, a crate, a round bush and a pier.", "names": "hut crate bush pier", "key": "magenta", "colors": 40},
    "tree": {"what": "One tree.", "names": "tree", "key": "blue", "px": 6, "size": "480x480"},
    "tufts": {"what": "Six tufts.", "names": "tuft0-5", "rows": 2, "px": 4},
}


def paint_sheets(folder: Path) -> None:
    own = things()
    page = _page(60, 230)
    at = 10
    for name in ("hut", "crate", "bush", "pier"):
        page[50 - len(own[name]):50, at:at + own[name].shape[1]] = own[name]
        at += own[name].shape[1] + 12
    _save(page, folder / "gen/things/generated.png", 5)
    page = _page(80, 80, BLUE)
    page[12:68, 20:60] = own["tree"]
    _save(page, folder / "gen/tree/generated.png", 6)
    page = _page(52, 80)
    for k in range(6):
        page[8 + 24 * (k // 3):20 + 24 * (k // 3), 10 + 24 * (k % 3):21 + 24 * (k % 3)] = own[f"tuft{k}"]
    _save(page, folder / "gen/tufts/generated.png", 4)
    for name, across in (("water", 2), ("fall", 4)):                                                  # waves that go on at the opposite edge
        y, x = np.mgrid[:200, :200] / 200 * 2 * np.pi
        wave = np.cos(x * across + 1.2 * np.sin(y * 2)) + np.cos(y * 3 + np.sin(x * 2))
        tone = np.digitize(wave, (-1.1, -.4, .3, .9, 1.4))[..., None]
        _save(np.array((30, 60, 90)) + tone * np.array((36, 34, 30)), folder / "gen" / name / "generated.png", 5)
    Image.new("RGB", (400, 240), SAND).save(folder / "gen/manner.png")


def paint_ground(folder: Path, plan: Path, name: str, lighter: int = 0) -> None:
    """The painter's work on one piece: the plan with some grain, the blue left alone."""
    cells = np.asarray(Image.open(plan / f"{name}_plan.png").convert("RGB"))[2::4, 2::4].astype(float)
    blue = (cells == BLUE).all(-1)
    grain = np.random.default_rng(len(name)).integers(0, 3, cells.shape[:2])[..., None] * 9 - 9
    painted = np.clip(cells + grain + lighter, 0, 255)
    painted[blue] = BLUE
    _save(painted, folder / "gen" / name / "generated.png", 4)


def figures(folder: Path) -> None:
    (folder / "hero").mkdir(exist_ok=True)
    for number, side in enumerate(("front", "back", "side")):
        for k in range(4):
            drawing = np.zeros((24, 12, 4), np.uint8)
            drawing[:20, 2:10] = (200, 90 + 50 * number, 60, 255)
            drawing[20:, 2 + k % 2:5 + k % 2] = drawing[20:, 7 - k % 2:10 - k % 2] = (60, 50, 70, 255)
            Image.fromarray(drawing).save(folder / "hero" / f"{side}{k}.png")


def level(folder: Path, which: str = "shore", **more) -> Path:
    """The file of one of the two maps; more = parts that replace the ones here (None takes a part away)."""
    walk = {side: [f"hero/{side}{k}.png" for k in range(4)] for side in ("front", "back", "side")}
    kit = {
        "view": 120, "manner": {"words": MANNER, "picture": "gen/manner.png"},
        "kinds": {"sand": {"plan": "#d6be8c", "words": "dry sand"}, "path": {"plan": "#966e4a", "words": "trodden earth", "step": "earth", "dust": "#c8a878"},
                  "turf": {"plan": "#608c46", "words": "short turf", "sways": True}, "wall": {"plan": "#5a5a64", "words": "bare rock", "walk": False}, "sea": {"liquid": True}},
        "sheets": SHEETS,
        "things": {"hut": {"deep": 20, "glowIn": [[7, 13, 17, 23]]}, "tree": {"kind": "tree"}, "tuft*": {"kind": "tuft"}, "bush": {"kind": "bush"},
                   "pier": {"kind": "flat", "deck": [0, 4, 84, 26], "front": [8, 2]}},
        "water": {"what": "open water", "deep": ["#1e4a66", "#7ab4c8", "#e0f4f8"], "fall": {"what": "falling water"}},
        "figures": {"hero": {"walk": walk, "speed": 120}, "guard": {"stand": ["hero/front0.png"]}},
    }
    (folder / "kit.json").write_text(json.dumps(kit), encoding="utf-8")
    maps = {
        "shore": {
            "name": "shore", "title": "The <shore>", "kit": "kit.json", "size": [620, 240], "start": [60, 150], "base": "sand",
            "land": [{"line": [[-10, 150, 24], [200, 156, 24], [420, 150, 24], [640, 150, 24]], "kind": "path", "rough": 2},
                     {"area": [[230, 20], [400, 24], [410, 110], [240, 120]], "kind": "turf", "rough": 3, "name": "meadow"},
                     {"below": [[470, -20], [470, 40], [640, 40], [640, -20]], "smooth": False, "high": 30, "kind": "wall"},
                     {"area": [[480, 100], [550, 100], [550, 260], [480, 260]], "smooth": False, "kind": "sea", "bank": [8, "wall"], "name": "sound"},
                     {"area": [[500, 40], [530, 40], [530, 110], [500, 110]], "smooth": False, "kind": "sea", "fall": True}],
            "put": [["hut", 120, 130], ["crate", 180, 180], ["crate", 200, 184, {"turned": True}], ["tree", 320, 90], ["pier", 515, 168]],
            "fields": [{"of": "tuft*", "on": "turf", "step": [16, 11], "share": .8}, {"of": "bush", "on": "sand", "inside": [[10, 190], [420, 190], [420, 236], [10, 236]], "step": [60, 30]}],
            "people": [["guard", 240, 150, "front"]], "places": {"hut": [120, 146], "tree": [320, 100], "east": [600, 150]},
            "exits": [{"to": "yard", "box": [612, 130, 619, 170], "at": [20, 120], "face": "right"}],
        },
        "yard": {"name": "yard", "kit": "kit.json", "size": [400, 240], "start": [200, 120], "base": "path", "put": [["crate", 200, 60]], "places": {"gate": [16, 120], "corner": [370, 220]},
                 "exits": [{"to": "shore", "box": [0, 100, 6, 140], "at": [596, 150], "face": "left"}]},
    }
    told = {**maps[which], **more}
    file = folder / f"{which}.json"
    file.write_text(json.dumps({key: value for key, value in told.items() if value is not None}), encoding="utf-8")
    return file

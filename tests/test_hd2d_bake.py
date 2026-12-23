"""How hd2d_bake.py sorts a stage for the page: which lamp throws the shadows, what is ground, what stands, what goes together.
Blender itself is a stand-in here; what needs the real program is in the live test of test_hd2d_film.py."""
from __future__ import annotations

import json
import math
import sys
from types import ModuleType, SimpleNamespace as Bag

import numpy as np
import pytest

from forge_testutils import SKILLS_DIR, load_script


class Vector(np.ndarray):
    """As much of mathutils.Vector as the baker uses."""
    def __new__(cls, values=(0, 0, 0)):
        return np.asarray(tuple(values), float).view(cls)
    x, y, z = (property(lambda self, k=k: float(self[k])) for k in range(3))
    length = property(lambda self: float(np.linalg.norm(self)))
    length_squared = property(lambda self: float((self ** 2).sum()))

    def normalize(self):
        self /= np.linalg.norm(self)


class Place:
    """A matrix_world: a turn and a place."""
    def __init__(self, at=(0, 0, 0), turn=None):
        self.translation, self.turn = Vector(at), np.eye(3) if turn is None else np.asarray(turn, float)

    def __matmul__(self, point):
        return Vector(self.turn @ np.asarray(point) + self.translation)

    def to_3x3(self):
        return _Turn(self.turn)


class _Turn(np.ndarray):
    def __new__(cls, turn):
        return np.asarray(turn, float).view(cls)

    def __matmul__(self, other):
        return Vector(np.asarray(self) @ np.asarray(other)) if isinstance(other, Vector) else np.asarray(self) @ np.asarray(other)


class Thing(dict):
    """A mesh with a box around it; its own properties are the entries, as in Blender."""
    def __init__(self, name, low, high, **own):
        super().__init__(own)
        self.name, self.type, self.hide_render = name, "MESH", False
        middle = (np.array(low, float) + high) / 2
        self.matrix_world = Place((middle[0], middle[1], low[2]))
        self.bound_box = [tuple(np.array([(low, high)[i][0], (low, high)[j][1], (low, high)[k][2]], float) - self.matrix_world.translation) for i in (0, 1) for j in (0, 1) for k in (0, 1)]
        points = np.array(self.bound_box, np.float32)
        self.data = Bag(vertices=_Points(points))


class _Points:
    def __init__(self, points):
        self.points = points

    def __len__(self):
        return len(self.points)

    def foreach_get(self, _, values):
        values[:] = self.points.ravel()


def lamp(kind, watts, at=(0, 0, 5), turn=None, size=.1, colour=(1, 1, 1)):
    return Bag(data=Bag(type=kind, energy=float(watts), angle=.02, size=size, size_y=size, shape="SQUARE", shadow_soft_size=size, color=colour), location=Vector(at), matrix_world=Place(at, turn))


def glow(power):
    return Bag(inputs=[None, Bag(default_value=float(power))]), float(power)


@pytest.fixture(scope="module")
def bake():
    """hd2d_bake.py with bpy and mathutils as stand-ins; its own modules are taken away again afterwards."""
    names = {"bpy": {}, "mathutils": {"Euler": object, "Matrix": object, "Vector": Vector}}
    before = {name: sys.modules.get(name) for name in (*names, "hd2d_kit")}
    for name, parts in names.items():
        module = ModuleType(name)
        module.__dict__.update(parts)
        sys.modules[name] = module
    sys.modules["bpy"].types = ModuleType("bpy.types")
    sys.modules.pop("hd2d_kit", None)
    sys.path.insert(0, str(SKILLS_DIR / "generate2dmap" / "scripts"))
    try:
        yield load_script("generate2dmap", "hd2d_bake", fresh=True)
    finally:
        sys.path.remove(str(SKILLS_DIR / "generate2dmap" / "scripts"))
        for name, module in before.items():
            sys.modules.pop(name, None) if module is None else sys.modules.__setitem__(name, module)


TILT = [[1, 0, 0], [0, math.cos(.7), -math.sin(.7)], [0, math.sin(.7), math.cos(.7)]]


def lamps():
    return {"sun": lamp("SUN", 5, turn=TILT), "sky": lamp("AREA", 1200, (0, -9, 15), size=12), "fill": lamp("AREA", 60, (6, -7, 5), size=5),
            "candle.1": lamp("POINT", 30, (4, 2, 2), colour=(1, .6, .2)), "candle.2": lamp("POINT", 10, (4.4, 2, 2), colour=(1, .6, .2)), "film lamp": lamp("SPOT", 900, (0, -4, 9))}


def things():
    return [Thing("floor", (-20, -9, 0), (20, 20, 0), kind="floor"),
            Thing("tower", (-9, 6, 0), (-6, 10, 8), kind="box"),                                  # four units deep: no flat layer
            Thing("far shelf", (-4, 5, 0), (0, 5.4, 4), kind="upright"),
            Thing("lantern", (3.6, 2, 0), (4.8, 2.3, 2), kind="stand"),
            Thing("flame", (4.0, 2.1, 1.9), (4.3, 2.2, 2.4), kind="glow"),
            Thing("cloth left", (3.7, 2.3, 1), (4.5, 2.4, 3), kind="upright"),
            Thing("bush", (-7, -5, 0), (-5, -4.8, 1), kind="stand"),                             # before the lens
            Thing("film smoke", (0, 0, 0), (1, 0, 1), kind="stand"),
            Thing("someone", (0, 0, 0), (1, 0, 2), kind="cast"),
            Thing("haze", (-30, -20, 0), (30, 30, 20), kind="air", density=.002),
            Thing("nothing seen", (90, 3, 0), (91, 3, 1), kind="stand")]


def baker(bake, game=None, own_things=None):
    world = Bag(node_tree=Bag(nodes=[Bag(type="BACKGROUND", inputs=[None, Bag(default_value=.3)])]))
    bake.bpy.context = Bag(scene=Bag(world=world), view_layer=Bag(update=lambda: None))
    bake.bpy.data = Bag(objects=things() if own_things is None else own_things)
    stage = Bag(lights=lamps(), glows={"flame glow": glow(40), "window": glow(6)}, eye=(0, -19.6, 5.9), pitch=math.radians(11), view=math.radians(28), cast={"hero": {"cells": 24, "light": {}}}, wet=0.0)
    plan = {"lamps": {"candles": ["candle*", "flame*"]}, "hide": ["film*"], **(game or {})}
    return bake.Baker(Bag(GAME=plan), stage, {"out": ".", "width": 1280, "height": 720})


@pytest.mark.parametrize("game, words", [({"lights": {}}, "GAME has no lights"), ({"lamps": {name: ["sun"] for name in "abcde"}}, "at most 4"), ({"lamps": {"key": ["sun"]}}, "cannot be called"),
                                         ({"lamps": {"torches": ["torch*"]}}, "nothing is called torch"), ({"lanes": [0]}, "at least two"), ({"lanes": [0, 1, 3]}, "even steps"), ({"lanes": [1, 0]}, "front to the back"),
                                         ({"wider": 2}, "1.05 to 1.5"), ({"cast": {"spirit": {"light": {}}}}, "GAME cast 'spirit'"), ({"key": "moon"}, "no lamp 'moon'"), ({"key": "candle.1"}, "outside the groups"),
                                         ({"sway": {"cloth*": "wave"}}, '"hang" or "root"')])
def test_a_wrong_game_is_explained(bake, game, words):
    with pytest.raises(ValueError, match=words.replace("*", r"\*").replace("(", r"\(")):
        baker(bake, game)


def test_lamps_find_their_part(bake):
    made = baker(bake)
    assert made.key == "sun" and made.over == "sky" and made.parts == ["key", "sky", "candles"]
    lights = made.stage.lights
    assert lights["film lamp"].data.energy == 0 and "film lamp" not in made.lamps
    on = {}
    for state in ("rest", "key", "sky", "candles", "others", "none"):
        made.light(state)
        on[state] = {name for name, one in lights.items() if one.data.energy} | {name for name, (node, _) in made.glows.items() if node.inputs[1].default_value} | ({"world"} if made.world.inputs[1].default_value else set())
    assert on["key"] == {"sun"} and on["sky"] == {"sky"} and on["candles"] == {"candle.1", "candle.2", "flame glow"} and on["others"] == {"fill", "window", "world"} and not on["none"]
    assert on["rest"] == on["key"] | on["sky"] | on["candles"] | on["others"]                     # the parts together are the light at rest
    made.light("rest")
    assert lights["candle.1"].data.energy == 30


def test_things_become_layers(bake):
    made = baker(bake, {"sway": {"cloth*": "hang"}})
    assert sorted(thing.name for thing in made.ground) == ["floor", "tower"]
    assert [thing.name for thing in made.near] == ["bush"]
    assert [thing["name"] for thing in made.things] == ["far shelf", "cloth left", "lantern"]     # from the back to the front; what is not seen is no layer
    lantern = made.things[2]
    assert [thing.name for thing in lantern["objects"]] == ["lantern", "flame"] and lantern["y"] == pytest.approx(2.15) and lantern["top"] == pytest.approx(2.4)
    assert made.things[1]["wind"] == "hang" and lantern["wind"] == ""                             # what moves in the wind keeps a layer of its own
    hidden = {thing.name for thing in bake.bpy.data.objects if thing.hide_render}
    assert hidden == {"film smoke", "someone"}
    left, top, right, bottom = lantern["rect"]
    assert .5 < left < right < 1 and 0 < top < bottom < 1


def test_ground_by_name(bake):
    assert "far shelf" in {thing.name for thing in baker(bake, {"ground": ["far*"]}).ground}


def test_things_apart_in_the_picture_share_a_render(bake):
    row = [Thing(f"post {k}", (x, 1 + .5 * k, 0), (x + 1, 1 + .5 * k, 2), kind="stand") for k, x in enumerate((-6, -5.6, 0, 5))]
    made = baker(bake, own_things=row)
    sets = [[made.things[int(k)]["name"] for k in one.split(",")] for one in made.sets()]
    assert sorted(name for one in sets for name in one) == [f"post {k}" for k in range(4)] and len(sets) == 2
    assert not any({"post 0", "post 1"} <= set(one) for one in sets)
    tasks = [name for name, _ in made.tasks()]
    assert tasks[:2] == ["ground:form", "ground:rest"] and "ground:candles" in tasks and "all:key" in tasks and "near:" not in tasks and len(set(tasks)) == len(tasks)


def test_the_record_is_plain_json(bake):
    record = json.loads(json.dumps(baker(bake, {"cast": {"spark": {"cells": 32, "power": 3}}}).record()))
    assert record["camera"] == {"eye": [0, -19.6, 5.9], "pitch": 11.0, "view": 28.0, "wider": 1.1, "nearWider": 1.5}
    assert set(record["cast"]) == {"hero", "spark"} and record["parts"] == ["key", "sky", "candles"]
    assert record["key"]["at"] == pytest.approx([0, -200 * math.sin(.7), 200 * math.cos(.7)], abs=.01)     # a sun far away, where it comes from
    candles = record["lamps"][0]
    assert candles["at"] == pytest.approx([4.1, 2, 2]) and candles["watts"] == 40 and candles["colour"] == [1, .6, .2]
    assert record["thin"] == pytest.approx(.002) and record["near"] == pytest.approx(-4.9) and "objects" not in record["things"][0]


def test_lamps_far_apart_have_no_common_place(bake):
    made = baker(bake, {"lamps": {"both": ["candle.1", "fill"]}})
    assert made.record()["lamps"][0]["at"] is None

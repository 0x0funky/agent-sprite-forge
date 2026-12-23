"""Tests for the parts of hd2d_kit.py that need no Blender: bpy and mathutils are empty stand-ins here. What needs the real
program is in the live test of test_hd2d_film.py."""
from __future__ import annotations

import sys
from types import ModuleType

import numpy as np
import pytest

from forge_testutils import load_script


@pytest.fixture(scope="module")
def kit():
    names = {"bpy": {}, "mathutils": {"Euler": object, "Matrix": object, "Vector": object}}
    before = {name: sys.modules.get(name) for name in names}
    for name, parts in names.items():
        module = ModuleType(name)
        module.__dict__.update(parts)
        sys.modules[name] = module
    sys.modules["bpy"].types = ModuleType("bpy.types")
    try:
        yield load_script("generate2dmap", "hd2d_kit", fresh=True)
    finally:
        for name, module in before.items():
            sys.modules.pop(name) if module is None else sys.modules.__setitem__(name, module)


def stone_lies_left(line, gone) -> bool:
    for (x0, y0), (x1, y1) in zip(line[:-1], line[1:]):
        middle, ahead = np.array([(x0 + x1) / 2, (y0 + y1) / 2]), np.array([x1 - x0, y1 - y0])
        left, right = middle + [ahead[1] / 2, -ahead[0] / 2], middle - [ahead[1] / 2, -ahead[0] / 2]
        if gone[int(left[1]), int(left[0])] or not gone[int(right[1]), int(right[0])]:
            return False
    return True


def test_outlines_follow_every_opening_with_the_stone_on_their_left(kit):
    gone = np.zeros((20, 30), bool)
    gone[8:, 4:9] = True                                                     # a gate down to the lower edge
    gone[5:9, 14:18] = True                                                  # a window
    gone[:4, 22:] = True                                                     # sky in the upper right corner
    gone[2, 16] = gone[3, 17] = True                                         # two open cells that touch at a corner
    lines = sorted(kit.outlines(gone), key=len)
    assert sum(len(line) - 1 for line in lines) == (12 + 5 + 12) + 16 + (4 + 8) + 8 and all(stone_lies_left(line, gone) for line in lines)
    closed = [(line[0] == line[-1]).all() for line in lines]
    gate = next(line for line in lines if len(line) == 30)
    assert closed.count(False) == 2 and sorted([gate[0][1], gate[-1][1]]) == [20, 20]


def test_the_camera_rests_at_the_ends_and_never_swings_past_a_turning_point(kit):
    keys = [(0, (0, 0, 0)), (1, (4, 0, 1)), (1.4, (4.2, 0, 1)), (3, (0, 0, 0))]
    way = np.array([kit.along(keys, t) for t in np.linspace(-.5, 3.5, 200)])
    assert way[0].tolist() == way[-1].tolist() == [0, 0, 0] and way.max(0).tolist() == pytest.approx([4.2, 0, 1], abs=.02)
    assert np.abs(np.diff(way, axis=0)).max() < .2 and kit.along([(2, (1, 2, 3))], 9).tolist() == [1, 2, 3]


def test_a_blow_shakes_the_camera_and_dies_away(kit):
    blows = [(1.0, .2, .5)]
    size = [np.abs(kit.shaken(blows, 1 + t)).max() for t in np.linspace(0, .49, 60)]
    assert not kit.shaken(blows, .99).any() and not kit.shaken(blows, 1.5).any() and .1 < max(size[:12]) <= .2 and max(size[-12:]) < .03


def test_steps_and_loops_name_the_drawing_of_a_moment(kit):
    steps = [(0, "crouch"), (.12, "leap"), (.30, "land")]
    assert [kit.step(steps, t) for t in (-1, .11, .12, .5)] == ["crouch", "crouch", "leap", "land"]
    assert [kit.loop("idle", 4, t, 8) for t in (0, .13, .5)] == ["idle_0", "idle_1", "idle_0"]
    assert kit.between(0, 1, 2) == 0 and kit.between(1.5, 1, 2) == .5 and kit.between(3, 1, 1) == 1

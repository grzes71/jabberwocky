"""The dragon's fire starts at the hot spot of the displayed animation frame."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from flight_sim import PROJECT_ROOT, Flight, World
from scripts.compile_sprites import SpriteData, SpriteFrame, generate_mads_assembly, load_sprite_json

DRAGON_JSON = PROJECT_ROOT / "sprites" / "jabberwocky-2bit.sprite.json"
FLAME_AXIS = 3                  # Middle of the 7 flame scanlines


@pytest.fixture
def flight() -> Flight:
    flight = Flight(0, World())
    flight["FIRE_STATE"] = 2
    flight["FIRE_FRAME"] = 7
    return flight


def test_compiler_emits_hotspot_tables() -> None:
    frames = [SpriteFrame(["00000001"] * 4, (7, 2)), SpriteFrame(["00000001"] * 4, (5, 0))]
    asm = generate_mads_assembly(SpriteData("T", 8, 4, 0, 4, frames))
    assert "dragon_frame_hotspot_x\n    dta 7, 5\n" in asm
    assert "dragon_frame_hotspot_y\n    dta 2, 0\n" in asm


@pytest.mark.parametrize("hotspots,error", [
    ([{"x": 1, "y": 0}, None], "Frame 1 has no hot spot"),
    ([{"x": 8, "y": 0}, {"x": 0, "y": 0}], "Frame 0 hot spot"),
    ([{"x": 0, "y": 0}, {"x": 0, "y": 1}], "Frame 1 hot spot"),
])
def test_compiler_rejects_missing_or_outside_hotspots(tmp_path: Path, hotspots, error) -> None:
    frames = [{"pixels": ["00000001"], **({"hotspot": h} if h else {})} for h in hotspots]
    path = tmp_path / "s.json"
    path.write_text(json.dumps({"sprites": [{"width": 8, "height": 1, "frames": frames}]}), encoding="utf-8")
    with pytest.raises(ValueError, match=error):
        load_sprite_json(path)


def test_fire_leaves_the_hotspot_of_every_frame(flight: Flight) -> None:
    mem, labels = flight.mem, flight.labels
    flight["DRAGON_Y"] = 100
    for phase, frame in enumerate(load_sprite_json(DRAGON_JSON).frames):
        x, y = frame.hotspot
        mem[labels["ANIM_PHASE"] + 1] = phase
        flight.call("RENDER_FIRE")
        lines = [i for i in range(256) if mem[labels["M_ADDR"] + i]]
        assert lines == list(range(100 + y - FLAME_AXIS, 100 + y + FLAME_AXIS + 1)), "Old flame must be erased"
        assert flight["CUR_HPOSM0"] == flight["DRAGON_X"] + x + 1


def test_flame_follows_a_hotspot_inside_the_sprite(flight: Flight) -> None:
    """The horizontal position is used too: all missiles and the reach move with it."""
    mem, labels = flight.mem, flight.labels
    missiles = [f"CUR_HPOSM{i}" for i in range(4)]
    phase = mem[labels["ANIM_PHASE"] + 1] & 7
    flight["DRAGON_Y"] = 100
    results = {}
    for x in (7, 3):
        mem[labels["DRAGON_FRAME_HOTSPOT_X"] + phase] = x
        flight.call("RENDER_FIRE")
        flight["FLAME_M_PF"] = 1
        flight.call("CHECK_FLAME_OBJECT_COLLISION")
        results[x] = ([flight[m] for m in missiles], flight["FC_FLAME_COL_MIN"], flight["FC_FLAME_COL_MAX"])
    assert results[3][0] == [position - 4 for position in results[7][0]]
    assert results[3][1:] == (results[7][1] - 1, results[7][2] - 1)


def test_burned_rows_are_the_rows_where_the_flame_is_shown(flight: Flight) -> None:
    mem, labels = flight.mem, flight.labels
    for dragon_y in range(labels["DRAGON_MIN_Y"], labels["DRAGON_MAX_Y"] + 1, 5):
        for phase in range(8):
            flight["DRAGON_Y"] = dragon_y
            mem[labels["ANIM_PHASE"] + 1] = phase
            flight.call("RENDER_FIRE")
            shown = [i - flight.action_top for i in range(220) if mem[labels["M_ADDR"] + i]]
            flight["DRAGON_Y"] = 100                # Moving on must not matter: this flame was displayed
            flight["FLAME_M_PF"] = 1
            flight.call("CHECK_FLAME_OBJECT_COLLISION")
            rows = (max(0, shown[0]) // 16, min(10, max(0, shown[-1]) // 16))
            assert (flight["FC_FLAME_ROW_MIN"], flight["FC_FLAME_ROW_MAX"]) == rows


def test_latched_hit_without_a_drawn_flame_is_ignored(flight: Flight) -> None:
    flight["FIRE_PREV_Y"] = 0
    flight["FC_FLAME_ROW_MAX"] = 0xEE
    flight["FLAME_M_PF"] = 1
    flight.call("CHECK_FLAME_OBJECT_COLLISION")
    assert flight["FLAME_M_PF"] == 0
    assert flight["FC_FLAME_ROW_MAX"] == 0xEE

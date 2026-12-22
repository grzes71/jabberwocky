"""The dragon is drawn with two overlapping players taken from a 4-colour sprite."""

from __future__ import annotations

from pathlib import Path

import pytest

from flight_sim import PROJECT_ROOT, Flight, World, put_solid_tile
from scripts.compile_sprites import SpriteData, SpriteFrame, generate_mads_assembly, load_sprite_json

DRAGON_JSON = PROJECT_ROOT / "sprites" / "jabberwocky-2bit.sprite.json"


@pytest.fixture(scope="module")
def dragon() -> SpriteData:
    return load_sprite_json(DRAGON_JSON)


@pytest.fixture
def flight() -> Flight:
    return Flight(0, World())


def test_compiler_splits_pixels_into_two_players() -> None:
    sprite = SpriteData("T", 8, 2, 0x54, 4, [SpriteFrame(["01230000", "00000002"])], color2=0x58)
    asm = generate_mads_assembly(sprite)
    data = [line.split("%")[1] for line in asm.splitlines() if "dta %" in line]
    assert data == ["01010000", "00000000", "00110000", "00000001"]
    assert "DRAGON_COLOR_1       = $54" in asm
    assert "DRAGON_COLOR_2       = $58" in asm


def test_compiler_bounds_cover_both_players() -> None:
    rows = ["00000000", "00020000", "00010000", "20000000", "00000000"]
    asm = generate_mads_assembly(SpriteData("T", 8, 5, 0, 4, [SpriteFrame(rows)]))
    assert "dragon_frame_min_y\n    dta 1\n" in asm
    assert "dragon_frame_max_y\n    dta 3\n" in asm


def test_compiler_rejects_pixels_outside_the_colour_mode(tmp_path: Path) -> None:
    path = tmp_path / "s.json"
    path.write_text(
        '{"sprites": [{"width": 8, "height": 1, "color_mode": 2, "frames": [{"pixels": ["00000002"]}]}]}',
        encoding="utf-8")
    with pytest.raises(ValueError, match="invalid characters"):
        load_sprite_json(path)


def test_rendered_players_match_the_sprite_file(flight: Flight, dragon: SpriteData) -> None:
    """Every animation frame reaches both player buffers, with nothing left of the previous one."""
    labels, mem = flight.labels, flight.mem
    flight.call("CLEAR_ACTION_PMG")
    mem[labels["ANIM_SPEED"]] = 0
    mem[labels["ANIM_SPEED"] + 1] = 1
    for step in range(2 * len(dragon.frames)):
        y = 90 + 3 * (step % 5)
        flight["DRAGON_Y"] = y
        flight.call("RENDER_DRAGON")
        rows = dragon.frames[mem[labels["ANIM_PHASE"] + 1]].pixels
        for player, on in (("P0_ADDR", "13"), ("P1_ADDR", "23")):
            shape = bytes(int("".join("1" if c in on else "0" for c in row), 2) for row in rows)
            expected = bytes(y) + shape + bytes(flight["BOT_BAR_PMG_Y"] - y - len(shape))
            start = labels[player]
            assert bytes(mem[start:start + len(expected)]) == expected


def test_players_overlap_at_one_position_with_mixed_colours(flight: Flight, dragon: SpriteData) -> None:
    flight.call("GAME_INIT")
    flight["DRAGON_X"] = 70
    flight.call("VBLANK_GAME")
    assert (flight["HPOSP0"], flight["HPOSP1"]) == (70, 70)
    assert (flight["COLPM0"], flight["COLPM1"]) == (dragon.color, dragon.color2)
    assert flight["GPRIOR"] & 0x20, "Overlapping players must show the OR of their colours"


@pytest.mark.parametrize("player", ["P0_ADDR", "P1_ADDR"])
def test_pixels_of_either_player_hit_obstacles(flight: Flight, player: str) -> None:
    labels, mem = flight.labels, flight.mem
    mem[labels["GAME_ACTION_VRAM"]:labels["GAME_ACTION_VRAM"] + 11 * 96] = bytes(11 * 96)
    put_solid_tile(mem, labels, 9, 4)
    for col in (7, 8, 9):
        mem[labels[f"BLOCKING_COL{col}"]:labels[f"BLOCKING_COL{col}"] + 11] = bytes(11)
    mem[labels["BLOCKING_COL9"] + 4] = 1
    flight["DC_SHOWN_HSCROL"] = 0
    flight["DRAGON_Y"] = flight.action_top + 4 * 16
    for name in ("P0_ADDR", "P1_ADDR"):
        mem[labels[name]:labels[name] + 256] = bytes(256)
    phase = mem[labels["ANIM_PHASE"] + 1] & 7
    line = flight["DRAGON_Y"] + mem[labels["DRAGON_FRAME_MIN_Y"] + phase]
    mem[labels[player] + line] = 0x01

    flight.call("CHECK_DRAGON_BLOCKING_COLLISION")
    assert flight.mpu.p & 1


@pytest.mark.parametrize("register", ["P0PF", "P1PF"])
def test_bottom_dli_latches_contacts_of_both_players(flight: Flight, register: str) -> None:
    flight[register] = 0x04
    mpu = flight.mpu
    mpu.sp = 0xFD
    mpu.stPushWord(0x0100)
    mpu.stPush(0x20)
    flight.mem[0x0100] = 0
    mpu.pc = flight.labels["DLI_GAME_BOTTOM"]
    for _ in range(1000):
        if mpu.pc == 0x0100:
            break
        mpu.step()
    assert flight["DRAGON_P0PF"] == 0x04


def test_both_colours_fade_out_and_return_after_death(flight: Flight, dragon: SpriteData) -> None:
    flight.call("GAME_INIT")
    flight["DRAGON_DYING"] = 1
    flight["DEATH_TIMER"] = 100
    flight["DEATH_MOVE_TIMER"] = 6
    shown = []
    for _ in range(100):
        flight.call("UPDATE_DRAGON_DEATH")
        shown.append((flight["PAL_ACTION_DRAGON"], flight["PAL_ACTION_DRAGON2"]))
    for player, color in enumerate((dragon.color, dragon.color2)):
        values = [pair[player] for pair in shown]
        assert values[0] == color
        assert values == sorted(values, reverse=True)
        assert values[-1] == color & 0xF0
    while flight["DRAGON_DYING"]:
        flight.call("UPDATE_DRAGON_DEATH")
    assert (flight["PAL_ACTION_DRAGON"], flight["PAL_ACTION_DRAGON2"]) == (dragon.color, dragon.color2)

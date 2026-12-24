"""Enemies in the game: compiled data, flight from right to left, contacts with the dragon and its fire."""

from __future__ import annotations

from pathlib import Path
from typing import List, Optional, Tuple

import pytest

from flight_sim import PROJECT_ROOT, Flight, World
from labirynt_studio.io.enemies_loader import EnemiesLibrary
from labirynt_studio.io.objects_loader import ObjectsLibrary
from labirynt_studio.model.models import EnemyAssignment, Labyrinth, Project
from scripts.compile_sprites import SpriteData, SpriteFrame, generate_sprite_set, load_sprites_json
from scripts.labirynt_builder import generate_world_asm

ENEMIES_JSON = PROJECT_ROOT / "sprites" / "enemies-2bit.sprite.json"
SLOW, MEDIUM, FAST = 0, 1, 2
FIRST_VISIBLE_X, END_VISIBLE_X = 34, 222     # Color clocks inside the visible border
SCREEN_CLOCKS = 160


# --- Compiled data ---

def table(asm: str, label: str) -> List[str]:
    return asm.split(f"{label}\n    dta ")[1].split("\n")[0].split(", ")


def test_sprite_set_is_indexed_by_file_order() -> None:
    birds = [
        SpriteData("a", 8, 1, 0x16, 4, [SpriteFrame(["01230000"]), SpriteFrame(["30000000"])], color2=0x1A),
        SpriteData("b", 6, 2, 0x20, 0, [SpriteFrame(["000003", "100000"])]),
    ]
    asm = generate_sprite_set(birds, "enemies")
    data = [line.split("%")[1] for line in asm.splitlines() if "dta %" in line]
    assert data[:4] == ["01010000", "00110000", "10000000", "10000000"]
    assert data[4:] == ["00000100", "10000000", "00000100", "00000000"]
    assert table(asm, "enemies_height") == ["1", "2"]
    assert table(asm, "enemies_frame_count") == ["2", "1"]
    assert table(asm, "enemies_first_frame") == ["0", "2"]
    assert table(asm, "enemies_frame_duration") == ["4", "1"]
    assert table(asm, "enemies_color_1") == ["$16", "$20"]
    assert table(asm, "enemies_color_2") == ["$1A", "$00"]
    assert len(table(asm, "enemies_frame_lo")) == 3


def test_sprite_set_rejects_sprites_wider_than_a_player() -> None:
    with pytest.raises(ValueError, match="wide"):
        generate_sprite_set([SpriteData("a", 16, 1, 0, 4, [SpriteFrame(["0" * 16])])], "enemies")


def test_builder_writes_one_byte_per_labyrinth_position() -> None:
    library = EnemiesLibrary()
    library.names = {7: "x", "OWL": "y"}
    lab = Labyrinth("L", "L", ["S", "S", "S"], [EnemyAssignment("OWL", "fast"), None, EnemyAssignment(7, "slow")])
    asm = generate_world_asm(Project(labyrinths=[lab]), ObjectsLibrary(), {}, library)
    assert table(asm, "lab_L_enemies") == ["$0A", "$00", "$04"]


def test_builder_rejects_an_unknown_enemy() -> None:
    lab = Labyrinth("L", "L", ["S"], [EnemyAssignment(5)])
    with pytest.raises(ValueError, match="unknown enemy 5"):
        generate_world_asm(Project(labyrinths=[lab]), ObjectsLibrary(), {}, EnemiesLibrary())


# --- Flight ---

@pytest.fixture(scope="module")
def world() -> World:
    return World()


@pytest.fixture(scope="module")
def bird() -> SpriteData:
    return load_sprites_json(ENEMIES_JSON)[0]


def start(world: World, birds: List[Optional[int]], number: int = 1) -> Flight:
    """Flight through labyrinth 0; birds = speed of the first enemy per position, None for no enemy."""
    flight = Flight(0, world)
    labels, mem = flight.labels, flight.mem
    enemies = mem[labels["LABYRINTHS_ENEMIES_LO"]] | mem[labels["LABYRINTHS_ENEMIES_HI"]] << 8
    count = len(flight.level_screens)
    speeds = (list(birds) + [None] * count)[:count]
    mem[enemies:enemies + count] = bytes(0 if s is None else number * 4 + s for s in speeds)
    return flight


def shape(flight: Flight, player: str) -> bytes:
    top = flight.labels[player] + flight.action_top
    return bytes(flight.mem[top:top + 176])


def shown(flight: Flight) -> bool:
    x = flight["HPOSP2"]
    assert flight["HPOSP3"] == x
    return FIRST_VISIBLE_X - 8 < x < END_VISIBLE_X and any(shape(flight, "P2_ADDR") + shape(flight, "P3_ADDR"))


def passes(flight: Flight, speed: int, frames: int) -> List[Tuple[int, int, List[int]]]:
    """(world position in color clocks at entry and at exit, all X) of every bird seen."""
    result = []
    xs: List[int] = []
    entry = scrolled = 0
    for _ in range(frames):
        flight.frame(speed, 100)
        if not flight.playing:
            break
        scrolled += flight.mem[flight.labels["SCROLL_SPEED"]] | flight.mem[flight.labels["SCROLL_SPEED"] + 1] << 8
        if flight["ENEMY_STATE"]:
            if not xs or flight["ENEMY_X_HI"] > xs[-1]:
                assert not xs, "A bird appeared before the previous one was gone"
                entry = scrolled
            xs.append(flight["ENEMY_X_HI"])
        elif xs:
            result.append((entry >> 8, scrolled >> 8, xs))
            xs = []
    return result


@pytest.mark.parametrize("own_speed", [SLOW, MEDIUM, FAST])
@pytest.mark.parametrize("scroll", ["SCROLL_MIN_SPEED", "SCROLL_BASE_SPEED", "SCROLL_MAX_SPEED"])
def test_every_position_sends_one_bird_and_never_two(world: World, scroll: str, own_speed: int) -> None:
    flight = start(world, [own_speed] * 3)
    speed = flight.labels[scroll]
    seen = passes(flight, speed, 4 * SCREEN_CLOCKS * 256 // speed)
    assert len(seen) == 3
    for index, (entry, exit_, xs) in enumerate(seen):
        assert abs(entry - index * SCREEN_CLOCKS) <= 4, "The bird comes when its screen fills the display"
        assert exit_ - entry < SCREEN_CLOCKS
        assert xs[0] == END_VISIBLE_X and xs[-1] < FIRST_VISIBLE_X
        assert xs == sorted(xs, reverse=True)


def test_three_speeds_differ_and_a_standing_world_does_not_stop_the_bird(world: World) -> None:
    travelled = []
    for own_speed in (SLOW, MEDIUM, FAST):
        flight = start(world, [own_speed])
        for _ in range(41):
            flight.frame(0, 100)
        travelled.append(END_VISIBLE_X - flight["ENEMY_X_HI"])
    assert 0 < travelled[0] < travelled[1] < travelled[2]


def test_last_position_sends_its_bird_and_loses_it_before_the_bonus(world: World) -> None:
    flight = start(world, [])
    last = len(flight.level_screens) - 1
    flight = start(world, [None] * last + [SLOW])
    seen = passes(flight, 0x0300, 2000)
    assert not flight.playing
    assert len(seen) == 1
    assert flight["ENEMY_STATE"] == 0
    assert not any(shape(flight, "P2_ADDR") + shape(flight, "P3_ADDR"))


def spawn_top(flight: Flight, dragon_y: int) -> int:
    flight["DRAGON_Y"] = dragon_y
    flight.call("CLEAR_ACTION_PMG")
    flight.call("RESET_ENEMY")
    flight.call("UPDATE_ENEMY")
    assert flight["ENEMY_STATE"]
    return flight["ENEMY_Y"]


@pytest.mark.parametrize("height", [None, 8, 40])
def test_bird_enters_at_the_height_of_the_dragon(world: World, bird: SpriteData, height: Optional[int]) -> None:
    flight = start(world, [SLOW])
    labels = flight.labels
    if height is None:
        height = bird.height
    flight.mem[labels["ENEMIES_HEIGHT"]] = height
    bottom = flight.action_top + 176 - height
    for dragon_y in range(labels["DRAGON_MIN_Y"], labels["DRAGON_MAX_Y"] + 1):
        centered = dragon_y + labels["DRAGON_SPRITE_H"] // 2 - height // 2
        expected = min(max(centered, flight.action_top), bottom)
        assert spawn_top(flight, dragon_y) == expected


def test_bird_keeps_its_height_when_the_dragon_moves(world: World) -> None:
    flight = start(world, [SLOW])
    top = spawn_top(flight, 100)
    for dragon_y in range(101, 141):
        flight.frame(0, dragon_y)
        assert flight["ENEMY_Y"] == top


def test_bird_is_drawn_from_its_sprite(world: World, bird: SpriteData) -> None:
    flight = start(world, [SLOW])
    seen = set()
    for _ in range(len(bird.frames) * bird.frame_duration + 1):
        flight.frame(0, 100)
        offset = flight["ENEMY_Y"] - flight.action_top
        frame = bird.frames[flight["ENEMY_FRAME"]]
        seen.add(flight["ENEMY_FRAME"])
        for player, on in (("P2_ADDR", "13"), ("P3_ADDR", "23")):
            rows = bytes(int("".join("1" if c in on else "0" for c in row), 2) for row in frame.pixels)
            assert shape(flight, player) == bytes(offset) + rows + bytes(176 - offset - len(rows))
    flight.call("VBLANK_GAME")
    assert seen == set(range(len(bird.frames)))
    assert (flight["COLPM2"], flight["COLPM3"]) == (bird.color, bird.color2)


# --- Contacts ---

def fly_until(flight: Flight, x: int) -> None:
    while not flight["ENEMY_STATE"] or flight["ENEMY_X_HI"] > x:
        flight.frame(0x0100, 100)
    flight.call("VBLANK_GAME")


def contact(flight: Flight, register: str, value: int) -> None:
    flight["DRAGON_P0PF"] = 0
    flight[register] = value
    flight.call("VBLANK_GAME")
    flight[register] = 0


@pytest.mark.parametrize("register, value", [("P2PL", 1), ("P2PL", 2), ("P3PL", 1), ("P3PL", 2)])
def test_first_touch_of_the_bird_is_fatal(world: World, register: str, value: int) -> None:
    flight = start(world, [MEDIUM])
    fly_until(flight, 66)
    assert flight["DRAGON_DYING"] == 0
    contact(flight, register, value)
    assert flight["DRAGON_DYING"] == flight.labels["DEATH_STATE_CRASH"]


def test_players_2_and_3_overlapping_each_other_are_no_contact(world: World) -> None:
    flight = start(world, [MEDIUM])
    fly_until(flight, 66)
    contact(flight, "P2PL", 0x08)
    contact(flight, "P3PL", 0x04)
    assert flight["DRAGON_DYING"] == 0


def score(flight: Flight) -> int:
    digits = flight.mem[flight.labels["SCORE"]:flight.labels["SCORE"] + 4]
    return int("".join(str(d) for d in digits))


@pytest.mark.parametrize("missile", ["M0PL", "M1PL", "M2PL", "M3PL"])
def test_fire_burns_the_bird_once_for_points(world: World, missile: str) -> None:
    flight = start(world, [MEDIUM])
    fly_until(flight, 100)
    before = score(flight)
    contact(flight, missile, 0x04)
    assert score(flight) == before + 5
    contact(flight, missile, 0x08)
    contact(flight, "P2PL", 1)
    assert score(flight) == before + 5, "A burnt bird gives no more points"
    assert flight["DRAGON_DYING"] == 0, "A burnt bird is harmless"
    for _ in range(20):
        flight.frame(0x0100, 100)
    assert flight["ENEMY_STATE"] == 0
    assert not any(shape(flight, "P2_ADDR") + shape(flight, "P3_ADDR"))
    flight.call("VBLANK_GAME")
    assert not shown(flight)


def test_respawn_removes_the_bird_and_starts_over(world: World) -> None:
    flight = start(world, [MEDIUM, FAST])
    flight.call("GAME_INIT")
    flight["GAME_SUBSTATE"] = flight.labels["SUBSTATE_PLAYING"]
    fly_until(flight, 66)
    flight.call("RESPAWN_DRAGON")
    assert flight["ENEMY_STATE"] == 0
    assert not any(shape(flight, "P2_ADDR") + shape(flight, "P3_ADDR"))
    flight["GAME_SUBSTATE"] = flight.labels["SUBSTATE_PLAYING"]
    flight.frame(0x0100, 100)
    assert flight["ENEMY_X_HI"] == END_VISIBLE_X


def test_bird_stands_still_while_the_dragon_dies(world: World) -> None:
    flight = start(world, [MEDIUM])
    fly_until(flight, 66)
    x = flight["ENEMY_X_HI"]
    contact(flight, "P2PL", 1)
    for _ in range(5):
        flight.call("GAME_RUN")
    assert flight["ENEMY_X_HI"] == x
    flight.call("VBLANK_GAME")
    assert flight["HPOSP2"] == x


def test_enemy_code_and_sprites_end_below_the_text_buffer() -> None:
    labels = Flight(0, World()).labels
    assert labels["CMC_PLAYER_ADDR"] < labels["ENEMY_STATE"] < labels["ENEMIES_FRAME_HI"] < labels["STUB_VRAM"]

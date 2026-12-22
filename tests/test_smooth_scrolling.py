"""Screen changes must fit in one TV frame and show exactly the tiles of the world sources."""

from __future__ import annotations

from typing import Dict

import pytest

from flight_sim import ROWS, SCREEN_COLS, Cell, Flight, World

# CPU cycles left in a PAL frame: 312 lines x 114 cycles, minus ANTIC DMA (about 9,000 for the
# playfield, 2,200 for memory refresh, 1,300 for players, missiles and the display list).
PAL_FRAME_BUDGET = 312 * 114 - 12_500
RIGHTMOST_RING_COL = 47
SPEEDS = {"cruise": 0x0100, "max": 0x0300}


@pytest.fixture(scope="module")
def world() -> World:
    return World()


def level_tiles(world: World, flight: Flight) -> Dict[Cell, int]:
    """(world column, row) -> tile byte for the whole level, later objects on top."""
    tiles: Dict[Cell, int] = {}
    for pos, sid in enumerate(flight.level_screens):
        for instance in world.screens[sid]["objects"]:
            definition = world.objects[instance["code"]]
            width = definition["size"]["width"]
            x0 = (instance["packed_xy"] & 0x1F) * 2
            y0 = (instance["packed_xy"] >> 4) & 0x0E
            for i, tile in enumerate(definition["tiles"]):
                col, row = x0 + i % width, y0 + i // width
                if tile and col < SCREEN_COLS and row < ROWS:
                    tiles[pos * SCREEN_COLS + col, row] = tile
    return tiles


@pytest.mark.parametrize("speed", SPEEDS.values(), ids=SPEEDS.keys())
@pytest.mark.parametrize("level", range(5))
def test_every_frame_fits_and_streams_the_right_tiles(world: World, level: int, speed: int) -> None:
    """No frame of a whole level overruns the TV frame, and each new column is complete."""
    flight = Flight(level, world)
    expected = level_tiles(world, flight)
    ring = flight.labels["GAME_ACTION_VRAM"]
    slowest, frames, columns = 0, 0, 0
    while flight.playing and frames < 6000:
        before = flight._scrolled
        flight["SHOTS"] = 0
        result = flight.frame(speed, 40)
        slowest = max(slowest, result.cycles)
        frames += 1
        if flight._scrolled == before or not flight.playing:
            continue
        world_col = flight._scrolled + RIGHTMOST_RING_COL - 4
        base = ring + flight["RING_COL_OFFSET"] + RIGHTMOST_RING_COL
        shown = [flight.mem[base + row * 96] for row in range(ROWS)]
        assert shown == [expected.get((world_col, row), 0) for row in range(ROWS)], (
            f"Wrong tiles in column {world_col} at frame {frames}")
        columns += 1
    assert columns >= (len(flight.level_screens) - 1) * SCREEN_COLS
    assert slowest <= PAL_FRAME_BUDGET, f"Slowest frame takes {slowest} cycles"


def test_split_baking_equals_full_bake(world: World) -> None:
    """Baking a screen strip by strip gives the same buffers as baking it at once."""
    flight = Flight(0, world)
    for screen in range(len(world.screen_ids)):
        flight["INCOMING_SCREEN_ID"] = screen
        vram = flight["INCOMING_SCREEN_VRAM_PTR"] | flight.mem[flight.labels["INCOMING_SCREEN_VRAM_PTR"] + 1] << 8
        flight.mem[vram:vram + 880] = b"\xEE" * 880         # Leftovers of the previous screen
        flight["BAKE_PENDING"] = 1
        steps = 0
        while flight["BAKE_PENDING"]:
            flight.call("EXECUTE_PENDING_BAKE")
            steps += 1
            assert steps <= SCREEN_COLS, "Baking never finishes"
        split = bytes(flight.mem[vram:vram + 880])

        for pointer, address in (("PTR_DST", 0xC000), ("PTR_BLK", 0xC000 + 440)):
            flight.mem[flight.labels[pointer]] = address & 0xFF
            flight.mem[flight.labels[pointer] + 1] = address >> 8
        flight.call("BAKE_SCREEN", x=screen)
        assert split == bytes(flight.mem[0xC000:0xC000 + 880]), world.screen_ids[screen]

"""The flame collision scan must survive a VBI that outlasts a TV frame, and stay affordable."""

from __future__ import annotations

import pytest

from flight_sim import XITVBV, Flight, World, show_flame
from test_smooth_scrolling import PAL_FRAME_BUDGET

OBJECTS_BEFORE_NMI = 5
# The scan shares the frame with the rest of the VBI, the fire DLIs and the main loop:
# it may take at most half of the CPU time ANTIC leaves
SCAN_BUDGET = PAL_FRAME_BUDGET // 2
LEVELS = range(len(World().project["labyrinths"]))


@pytest.fixture(scope="module")
def world() -> World:
    return World()


def breathe_fire(flight: Flight, row: int) -> None:
    show_flame(flight.mem, flight.labels, row)
    flight["FIRE_STATE"] = 2
    flight["FIRE_FRAME"] = 7
    flight["FLAME_M_PF"] = 1


def test_nested_vbi_does_not_restart_the_scan(world: World) -> None:
    """A second VBI arriving during the scan leaves its variables alone, so the scan can finish."""
    crowded = max(LEVELS, key=lambda i: len(
        world.screens[world.project["labyrinths"][i]["screens"][0]]["objects"]))
    flight = Flight(crowded, world)
    mpu, labels = flight.mpu, flight.labels
    flight["LEVEL_SCREEN_POS"] = 1
    breathe_fire(flight, 5)

    mpu.sp = 0xFD
    mpu.stPushWord(0x0100 - 1)
    mpu.pc = labels["VBLANK_GAME"]
    for _ in range(100_000):
        if mpu.pc == labels["CHECK_SINGLE_SCREEN_FLAME.@OBJ_LOOP"] and flight["FC_OBJ_IDX"] == OBJECTS_BEFORE_NMI:
            break
        mpu.step()
    else:
        pytest.fail("The scan never started")

    # The next frame: DLI 3 latches the flame again, then the NMI enters the VBI once more
    flight["FLAME_M_PF"] = 1
    interrupted_sp = mpu.sp
    mpu.stPushWord(0x0100 - 1)
    mpu.pc = labels["VBLANK_GAME"]
    while mpu.pc != XITVBV:
        mpu.step()
    mpu.step()                      # RTS placed at XITVBV
    assert mpu.sp == interrupted_sp
    assert flight["FC_OBJ_IDX"] == OBJECTS_BEFORE_NMI, "The nested VBI restarted the scan"

    # The interrupted VBI finishes and leaves the next one free to run
    mpu.pc = labels["CHECK_SINGLE_SCREEN_FLAME.@OBJ_LOOP"]
    while mpu.pc != XITVBV:
        mpu.step()
    assert flight["VBI_BUSY"] == 0


@pytest.mark.parametrize("level", LEVELS)
def test_scan_without_a_hit_fits_its_budget(world: World, level: int) -> None:
    """With two screens in reach and nothing left to burn, the scan stays within its budget."""
    slowest = 0
    for pos in range(1, len(world.project["labyrinths"][level]["screens"])):
        for row in range(11):
            flight = Flight(level, world)
            flight["LEVEL_SCREEN_POS"] = pos
            flight["INCOMING_COL_IDX"] = 34
            breathe_fire(flight, row)
            flight.call("CHECK_FLAME_OBJECT_COLLISION")     # Burns whatever is in reach
            breathe_fire(flight, row)
            slowest = max(slowest, flight.call("CHECK_FLAME_OBJECT_COLLISION"))
    assert slowest <= SCAN_BUDGET, f"Slowest scan takes {slowest} cycles"

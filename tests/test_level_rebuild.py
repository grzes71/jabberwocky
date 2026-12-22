"""Rebuilding a level must stay invisible, and Python tools must bake screens like the game."""

from __future__ import annotations

import pytest

from flight_sim import PROJECT_ROOT, RETURN_ADDR, Flight, World
from labirynt_studio.io.objects_loader import ObjectsLibrary
from labirynt_studio.io.project_io import load_project_from_yaml
from scripts.labirynt_builder import bake_screen_blocking, bake_screen_vram


@pytest.mark.parametrize("routine", ("RESPAWN_DRAGON", "ADVANCE_TO_NEXT_LEVEL"))
def test_playfield_is_rebuilt_with_the_display_off(routine: str) -> None:
    """Rebuilding takes several TV frames, so ANTIC must not show the half-drawn playfield."""
    flight = Flight(0)
    flight.frame(0x100, 107)
    labels, mpu = flight.labels, flight.mpu
    flight["SDMCTL"] = flight["DMACTL"] = 0x3E
    start = labels["GAME_ACTION_VRAM"]
    playfield = slice(start, start + 11 * 96)
    before = bytes(flight.mem[playfield])
    mpu.sp = 0xFD
    mpu.stPushWord(RETURN_ADDR - 1)
    mpu.pc = labels[routine]
    changes = 0
    for step in range(400_000):
        mpu.step()
        if mpu.pc == RETURN_ADDR:
            break
        if step % 50 == 0 and bytes(flight.mem[playfield]) != before:
            changes += 1
            before = bytes(flight.mem[playfield])
            assert (flight["SDMCTL"], flight["DMACTL"]) == (0, 0), "Playfield changes while it is displayed"
    assert mpu.pc == RETURN_ADDR
    assert changes, "The level must have been rebuilt"
    assert flight["SDMCTL"] != 0, "The level name screen must be displayed afterwards"


def test_python_bakes_screens_like_the_game() -> None:
    """Portal data (scripts/labirynt_builder.py) must match bake_screen of the engine."""
    flight = Flight(0, World())
    library = ObjectsLibrary()
    assert library.load(PROJECT_ROOT / "world" / "objects.yaml")
    project, error = load_project_from_yaml(PROJECT_ROOT / "world" / "project.yaml")
    assert project, error
    vram, blocking = 0xC000, 0xC000 + 440           # Scratch RAM in the harness
    different = []
    for index, screen in enumerate(project.screens):
        for pointer, address in (("PTR_DST", vram), ("PTR_BLK", blocking)):
            flight.mem[flight.labels[pointer]] = address & 0xFF
            flight.mem[flight.labels[pointer] + 1] = address >> 8
        flight.call("BAKE_SCREEN", x=index)
        if (bytes(flight.mem[vram:vram + 440]) != bytes(bake_screen_vram(screen, library))
                or bytes(flight.mem[blocking:blocking + 440]) != bytes(bake_screen_blocking(screen, library))):
            different.append(screen.id)
    assert not different

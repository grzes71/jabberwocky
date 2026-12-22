"""The flame changes color along each scanline: DLI kernel rewriting COLPF3 while the beam crosses the fire.

The horizontal timing depends on ANTIC DMA and has to be checked in an emulator. These tests run a frame of
DLIs against a scanline model of WSYNC, VCOUNT and NMIEN, and check which scanlines get which colors.
"""

from __future__ import annotations

from typing import Dict, List, Set

import pytest

from flight_sim import RETURN_ADDR, ROW_HEIGHT, ROWS, Flight, World

FLAME_LINES = 7
DLI_FLAG = 0x80


class Raster(bytearray):
    """Memory in which WSYNC and VCOUNT polling move the beam and COLPF3 writes are logged per scanline."""

    def attach(self, labels: Dict[str, int]) -> None:
        self.wsync, self.vcount, self.colpf3 = labels["WSYNC"], labels["VCOUNT"], labels["COLPF3"]
        self.line = 0
        self.polled = False
        self.colors: Dict[int, List[int]] = {}

    def start(self, line: int) -> None:
        self.line, self.polled = line, False

    def __getitem__(self, key):
        if key == self.vcount:
            if self.polled:
                self.line += 1
            self.polled = True
            return self.line // 2
        return super().__getitem__(key)

    def __setitem__(self, key, value) -> None:
        if key == self.wsync:
            self.line += 1
        elif key == self.colpf3:
            self.colors.setdefault(self.line, []).append(value)
        super().__setitem__(key, value)


class Screen:
    """Runs the DLIs of one frame in display order."""

    def __init__(self) -> None:
        self.flight = Flight(0, World())
        self.labels = self.flight.labels
        self.mem = Raster(self.flight.mem)
        self.mem.attach(self.labels)
        self.flight.mpu.memory = self.mem
        self.top = self.labels["ACTION_TOP_SCANLINE"]
        self.bottom_dli = self.top + ROWS * ROW_HEIGHT

    def row_modes(self) -> List[int]:
        return [self.mem[self.labels["DLIST_GAME_ACTION_LMS"] + 3 * row] for row in range(ROWS)]

    def interrupt(self, line: int) -> None:
        mpu, mem = self.flight.mpu, self.mem
        mem.start(line)
        mpu.sp, mpu.a, mpu.x, mpu.y = 0xF0, 0x11, 0x22, 0x33
        mpu.stPushWord(RETURN_ADDR)
        mpu.stPush(mpu.p)
        mpu.pc = mem[self.labels["VDSLST"]] | mem[self.labels["VDSLST"] + 1] << 8
        for _ in range(5000):
            mpu.step()
            if mpu.pc == RETURN_ADDR:
                break
        else:
            raise AssertionError("DLI did not return")
        assert (mpu.sp, mpu.a, mpu.x, mpu.y) == (0xF0, 0x11, 0x22, 0x33)

    def frame(self, fire_y: int) -> Dict[int, List[int]]:
        """Show the flame at fire_y (0 = none) and return the COLPF3 writes per action scanline."""
        mem, labels = self.mem, self.labels
        mem[labels["FIRE_PREV_Y"]] = fire_y
        mem[labels["FIRE_STATE"]] = 2 if fire_y else 0
        mem[labels["NMIEN"]] = 0xC0
        mem[labels["VDSLST"]] = labels["DLI_GAME_ACTION"] & 0xFF
        mem[labels["VDSLST"] + 1] = labels["DLI_GAME_ACTION"] >> 8
        mem.colors = {}
        self.interrupt(self.top - 3)
        for row in range(ROWS):
            line = self.top + (row + 1) * ROW_HEIGHT - 1
            if self.row_modes()[row] & DLI_FLAG and mem.line < line:
                assert mem[labels["NMIEN"]] == 0xC0
                self.interrupt(line)
        assert mem.line < self.bottom_dli, "The bottom status bar DLI must not be lost"
        assert mem[labels["NMIEN"]] == 0xC0
        vector = mem[labels["VDSLST"]] | mem[labels["VDSLST"] + 1] << 8
        assert vector == labels["DLI_GAME_BOTTOM"]
        return {line: writes for line, writes in mem.colors.items() if line >= self.top}


@pytest.fixture(scope="module")
def screen() -> Screen:
    return Screen()


def flame_positions(screen: Screen) -> Set[int]:
    """Every height at which the game can draw the fire."""
    labels, mem = screen.labels, screen.mem
    spots = {mem[labels["DRAGON_FRAME_HOTSPOT_Y"] + frame] for frame in range(labels["DRAGON_FRAME_COUNT"])}
    return {y + spot - FLAME_LINES // 2
            for y in range(labels["DRAGON_MIN_Y"], labels["DRAGON_MAX_Y"] + 1) for spot in spots}


def test_exactly_the_flame_scanlines_are_colored(screen: Screen) -> None:
    mem, labels = screen.mem, screen.labels
    left = [mem[labels["PAL_FIRE_LEFT"] + i] for i in range(FLAME_LINES)]
    right = [mem[labels["PAL_FIRE_RIGHT"] + i] for i in range(FLAME_LINES)]
    playfield = mem[labels["PAL_ACTION_BREATH"]]
    assert playfield not in left + right
    for fire_y in sorted(flame_positions(screen)):
        colors = screen.frame(fire_y)
        for line in range(FLAME_LINES):
            index = FLAME_LINES - 1 - line          # The tables run from the bottom to the top
            writes = colors.pop(fire_y + line)
            if (fire_y + line - screen.top) % ROW_HEIGHT == 0:
                assert writes[0] == right[index], f"Row start at {fire_y + line}"
            else:
                assert writes[:3] == [left[index], right[index], playfield], f"Scanline {fire_y + line}"
        assert all(writes == [playfield] for writes in colors.values()), f"Flame at {fire_y}: {colors}"
        assert mem[labels["COLPF3"]] == playfield, "Playfield objects get their color back"


def test_flame_uses_three_colors(screen: Screen) -> None:
    mem, labels = screen.mem, screen.labels
    colors = {mem[labels[table] + i] for table in ("PAL_FIRE_LEFT", "PAL_FIRE_RIGHT") for i in range(FLAME_LINES)}
    assert len(colors) == 3


def test_row_interrupts_run_only_while_there_is_fire(screen: Screen) -> None:
    screen.frame(120)
    assert [bool(mode & DLI_FLAG) for mode in screen.row_modes()] == [True] * (ROWS - 1) + [False]
    assert screen.frame(0) == {}
    assert not any(mode & DLI_FLAG for mode in screen.row_modes())


def test_flame_too_low_for_the_status_bar_keeps_the_interrupt_chain(screen: Screen) -> None:
    for fire_y in range(screen.labels["FIRE_COLOR_MAX_Y"] - 3, screen.bottom_dli):
        screen.frame(fire_y)


def test_moving_flame_never_hides_its_position(screen: Screen) -> None:
    """RENDER_FIRE can run while the picture is displayed: a zero would leave the flame uncolored."""
    flight, labels = screen.flight, screen.labels
    flight.mpu.memory = screen.mem
    screen.mem[labels["FIRE_STATE"]] = 2
    screen.mem[labels["FIRE_FRAME"]] = 7
    screen.mem[labels["DRAGON_Y"]] = 100
    screen.mem[labels["FIRE_PREV_Y"]] = 110
    seen = set()
    flight.mpu.sp = 0xFD
    flight.mpu.stPushWord(RETURN_ADDR - 1)
    flight.mpu.pc = labels["RENDER_FIRE"]
    while flight.mpu.pc != RETURN_ADDR:
        flight.mpu.step()
        seen.add(screen.mem[labels["FIRE_PREV_Y"]])
    assert 0 not in seen

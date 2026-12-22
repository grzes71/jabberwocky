"""Whole-flight py65 harness with a pixel-level model of GTIA player/playfield collisions.

Each simulated TV frame runs the real 6502 code in hardware order:
``vblank_game`` (VBI) -> ``game_run`` (main loop) -> display.  The display step rebuilds
what ANTIC/GTIA would show from RAM (display list LMS, HSCROL, charset, Player 0 and 1
buffers) and latches the dragon contacts, so tests compare the engine's verdict with the pixels the player sees.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
import re
from typing import Dict, List, Optional, Tuple

import yaml
from py65.devices.mpu6502 import MPU

PROJECT_ROOT = Path(__file__).resolve().parent.parent

ROW_HEIGHT = 16                 # Scanlines per ANTIC Mode 5 row
ROWS = 11
SCREEN_COLS = 40
LEFT_MARGIN_COLS = 4            # Hidden columns left of the visible playfield
FIRST_COL_X = 32                # Color clock of buffer column 0 at HSCROL = 0
XITVBV = 0xE462
RETURN_ADDR = 0x0100
DEATH_STATE_CRASH = 3

Cell = Tuple[int, int]          # (world column, row)
ObjectKey = Tuple[int, int]     # (position of the screen in the level, object index)


def parse_labels(path: Path) -> Dict[str, int]:
    pattern = re.compile(r"^[0-9a-fA-F]{2}\t([0-9a-fA-F]{4})\t([A-Za-z0-9_@?.]+)")
    matches = (pattern.match(line) for line in path.read_text(encoding="utf-8").splitlines())
    return {m.group(2).upper(): int(m.group(1), 16) for m in matches if m}


def load_xex(path: Path) -> bytearray:
    data = path.read_bytes()
    memory = bytearray(65536)
    idx = 0
    while idx + 4 <= len(data):
        if data[idx:idx + 2] == b"\xff\xff":
            idx += 2
            continue
        start = int.from_bytes(data[idx:idx + 2], "little")
        end = int.from_bytes(data[idx + 2:idx + 4], "little")
        idx += 4
        memory[start:end + 1] = data[idx:idx + end - start + 1]
        idx += end - start + 1
    return memory


@dataclass(frozen=True)
class Pixel:
    """One dragon pixel lying on a visible playfield pixel."""

    cell: Cell
    color: int                  # 0..3 = PF0..PF3


@dataclass
class FrameResult:
    crashed: bool               # Engine started a crash in this frame's VBI
    collected: bool             # Engine picked up a secret in this frame's VBI
    pixels: List[Pixel]         # Overlap shown on screen after this frame's logic
    cycles: int                 # CPU cycles of the VBI and the main loop together


@dataclass
class World:
    """World sources (SSOT) indexed for ownership lookups."""

    project: dict = field(default_factory=lambda: yaml.safe_load(
        (PROJECT_ROOT / "world" / "project.yaml").read_text(encoding="utf-8")))
    objects: Dict[int, dict] = field(default_factory=lambda: {
        o["code"]: o for o in yaml.safe_load(
            (PROJECT_ROOT / "world" / "objects.yaml").read_text(encoding="utf-8"))["objects"]})

    def __post_init__(self) -> None:
        self.screens = {s["id"]: s for s in self.project["screens"]}
        self.screen_ids = [s["id"] for s in self.project["screens"]]
        self.owners = {sid: self._owners(s) for sid, s in self.screens.items()}

    def cells(self, instance: dict) -> List[Cell]:
        """Screen cells holding a non-empty tile of an object instance."""
        definition = self.objects[instance["code"]]
        x0 = (instance["packed_xy"] & 0x1F) * 2
        y0 = (instance["packed_xy"] >> 4) & 0x0E
        width = definition["size"]["width"]
        return [
            (x0 + i % width, y0 + i // width)
            for i, tile in enumerate(definition["tiles"])
            if tile and x0 + i % width < SCREEN_COLS and y0 + i // width < ROWS
        ]

    def _owners(self, screen: dict) -> Dict[Cell, int]:
        """Cell -> index of the topmost (last drawn) object."""
        owners: Dict[Cell, int] = {}
        for idx, instance in enumerate(screen["objects"]):
            for cell in self.cells(instance):
                owners[cell] = idx
        return owners

    def is_blocking(self, instance: dict) -> bool:
        return bool(self.objects[instance["code"]]["flags"]["blocking"])


class Flight:
    """Drives one labyrinth from its first screen, frame by frame."""

    def __init__(self, level: int, world: Optional[World] = None) -> None:
        self.labels = parse_labels(PROJECT_ROOT / "gen" / "jabberwocky.lab")
        self.mem = load_xex(PROJECT_ROOT / "jabberwocky.xex")
        self.mpu = MPU(memory=self.mem)
        self.world = world or World()
        self.level_screens = self.world.project["labyrinths"][level]["screens"]
        self.action_top = self._action_top_scanline()
        self.mem[XITVBV] = 0x60         # RTS: end of VBI
        self.mem[self.labels["PAL"]] = 1
        self.mem[self.labels["CONSOL"]] = 7
        self.mem[self.labels["STICK0"]] = 0x0F
        self["CURRENT_LEVEL_IDX"] = level
        for routine in ("CALC_ENERGY_FRAMES", "INIT_FLAME_COLLISION", "INIT_LEVEL_SCREENS"):
            self.call(routine)
        self["GAME_SUBSTATE"] = self.labels["SUBSTATE_PLAYING"]
        self["DRAGON_X"] = self.labels["DRAGON_START_X"]
        self._ring = self["RING_COL_OFFSET"]
        self._scrolled = 0              # Columns scrolled by the game logic
        self._shown = 0                 # Columns scrolled on the visible picture

    def __getitem__(self, name: str) -> int:
        return self.mem[self.labels[name]]

    def __setitem__(self, name: str, value: int) -> None:
        self.mem[self.labels[name]] = value

    @property
    def playing(self) -> bool:
        return self["GAME_SUBSTATE"] == self.labels["SUBSTATE_PLAYING"]

    def call(self, routine: str, max_steps: int = 400_000, **registers: int) -> int:
        """Run a subroutine to its RTS and return the CPU cycles used."""
        mpu = self.mpu
        for name, value in registers.items():
            setattr(mpu, name, value)
        mpu.sp = 0xFD
        mpu.stPushWord(RETURN_ADDR - 1)
        mpu.pc = self.labels[routine]
        start = mpu.processorCycles
        for _ in range(max_steps):
            mpu.step()
            if mpu.pc == RETURN_ADDR:
                return mpu.processorCycles - start
        raise AssertionError(f"{routine} did not return (PC={mpu.pc:04X})")

    def _action_top_scanline(self) -> int:
        """First playfield scanline, derived by walking the display list like ANTIC."""
        addr = self.labels["DLIST_GAME"]
        end = self.labels["DLIST_GAME_ACTION_LMS"]
        scanline = 8                    # ANTIC starts executing the display list on line 8
        while addr < end:
            op = self.mem[addr]
            mode = op & 0x0F
            if mode == 0:
                scanline += ((op >> 4) & 7) + 1
                addr += 1
            else:
                assert mode == 2, "Unexpected mode above the action playfield"
                scanline += 8
                addr += 3 if op & 0x40 else 1
        return scanline

    def pixels(self) -> List[Pixel]:
        """Overlap of the dragon (Players 0 and 1) with the currently displayed playfield."""
        mem = self.mem
        hscrol = self["HSCROL_FINE"]
        lms = self.labels["DLIST_GAME_ACTION_LMS"]
        font = self.labels["GAME_FONT_ADDR"]
        player0, player1 = self.labels["P0_ADDR"], self.labels["P1_ADDR"]
        result: List[Pixel] = []
        for line in range(ROWS * ROW_HEIGHT):
            scanline = self.action_top + line
            shape = mem[player0 + scanline] | mem[player1 + scanline]
            if not shape:
                continue
            row, glyph_line = line // ROW_HEIGHT, line % ROW_HEIGHT // 2
            base = mem[lms + row * 3 + 1] | mem[lms + row * 3 + 2] << 8
            for bit in range(8):
                if not shape & (0x80 >> bit):
                    continue
                x = self["DRAGON_X"] + bit - FIRST_COL_X - hscrol
                col = x // 4
                char = mem[base + col]
                value = mem[font + (char & 0x7F) * 8 + glyph_line] >> (6 - 2 * (x % 4)) & 3
                if char and value:
                    color = 3 if value == 3 and char & 0x80 else value - 1
                    result.append(Pixel((col - LEFT_MARGIN_COLS + self._shown, row), color))
        return result

    def owner(self, cell: Cell) -> Optional[Tuple[ObjectKey, dict]]:
        pos, col = divmod(cell[0], SCREEN_COLS)
        if not 0 <= pos < len(self.level_screens):
            return None
        sid = self.level_screens[pos]
        idx = self.world.owners[sid].get((col, cell[1]))
        return None if idx is None else ((pos, idx), self.world.screens[sid]["objects"][idx])

    def blocking_contacts(self, pixels: List[Pixel]) -> Counter:
        """Overlapping pixels per blocking object."""
        contacts: Counter = Counter()
        for pixel in pixels:
            found = self.owner(pixel.cell)
            if found and self.world.is_blocking(found[1]):
                contacts[found[0]] += 1
        return contacts

    def frame(self, speed: int, y: int, fire: bool = False) -> FrameResult:
        """Advance one TV frame at a fixed scroll speed (8.8) and height; the dragon never dies."""
        self._shown = self._scrolled
        self["FC_SECRET_COLLECTED"] = 0
        cycles = self.call("VBLANK_GAME")
        collected = bool(self["FC_SECRET_COLLECTED"])
        crashed = self["DRAGON_DYING"] == DEATH_STATE_CRASH
        self["DRAGON_DYING"] = 0
        self["GAME_OVER_REASON"] = 0
        self["COUNTER_FULL"] = 40
        self.mem[self.labels["SCROLL_SPEED"]] = speed & 0xFF
        self.mem[self.labels["SCROLL_SPEED"] + 1] = speed >> 8
        self["DRAGON_Y"] = y
        for name in ("DRAGON_VEL_LO", "DRAGON_VEL_HI", "DRAGON_SUB_Y"):
            self[name] = 0
        if fire:
            self.call("START_FIRE")
        cycles += self.call("GAME_RUN")
        if self["RING_COL_OFFSET"] != self._ring:
            self._ring = self["RING_COL_OFFSET"]
            self._scrolled += 1
        pixels = self.pixels()
        latch = 0
        for pixel in pixels:
            latch |= 1 << pixel.color
        self["DRAGON_P0PF"] = latch
        return FrameResult(crashed, collected, pixels, cycles)


def draw_solid_dragon(memory: bytearray, labels: Dict[str, int]) -> None:
    """Fill Player 0 over the bounding box of the current animation frame at DRAGON_Y.

    For tests that call collision routines directly, without the game loop drawing the sprite.
    """
    phase = memory[labels["ANIM_PHASE"] + 1] & 7
    top = memory[labels["DRAGON_Y"]]
    first = top + memory[labels["DRAGON_FRAME_MIN_Y"] + phase]
    last = top + memory[labels["DRAGON_FRAME_MAX_Y"] + phase]
    player = labels["P0_ADDR"]
    for buffer in (player, labels["P1_ADDR"]):
        memory[buffer:buffer + 256] = bytes(256)
    memory[player + first:player + last + 1] = b"\xff" * (last + 1 - first)


def show_flame(memory: bytearray, labels: Dict[str, int], row: int) -> None:
    """State left by RENDER_FIRE when the flame was drawn inside one playfield row.

    For tests that call the flame collision directly, without the game loop drawing the fire.
    """
    memory[labels["FIRE_PREV_Y"]] = labels["ACTION_TOP_SCANLINE"] + row * ROW_HEIGHT + 4
    memory[labels["CUR_HPOSM0"]] = labels["DRAGON_START_X"] + 8


def put_solid_tile(memory: bytearray, labels: Dict[str, int], col: int, row: int, char: int = 1) -> None:
    """Show a fully filled character in displayed column `col` of the playfield."""
    memory[labels["GAME_ACTION_VRAM"] + row * 96 + memory[labels["RING_COL_OFFSET"]] + col] = char
    glyph = labels["GAME_FONT_ADDR"] + char * 8
    memory[glyph:glyph + 8] = b"\x55" * 8

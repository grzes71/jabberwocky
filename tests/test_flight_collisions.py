"""Whole-flight collision tests: the engine's verdict must match the pixels on screen."""

from __future__ import annotations

from typing import List

import pytest

from flight_sim import Flight, FrameResult, World

# Contact this long (in color clocks of scroll) is a plain hit, never a forgivable glance.
PLAIN_HIT_DISTANCE = 10
SPEEDS = {"slow": 0x0080, "cruise": 0x0100, "fast": 0x0200, "max": 0x0300}
HEIGHTS = (40, 82, 124, 166, 190)
BLOCKING = 0x01


@pytest.fixture(scope="module")
def world() -> World:
    return World()


def fly(flight: Flight, speed: int, y: int, max_frames: int = 700) -> List[FrameResult]:
    frames: List[FrameResult] = []
    while flight.playing and len(frames) < max_frames:
        frames.append(flight.frame(speed, y))
    return frames


@pytest.mark.parametrize("speed", SPEEDS.values(), ids=SPEEDS.keys())
@pytest.mark.parametrize("y", HEIGHTS)
def test_flight_crashes_exactly_on_visible_blocking_contact(world: World, speed: int, y: int) -> None:
    """A crash needs blocking pixels under the dragon; a long blocking contact needs a crash."""
    level = HEIGHTS.index(y) % len(world.project["labyrinths"])
    flight = Flight(level, world)
    frames = fly(flight, speed, y)

    travelled = 0.0
    missed, false = [], []
    previous = False
    for number, frame in enumerate(frames):
        if frame.collected:             # Picking up a secret renews the grace period by design
            travelled = 0.0
        if frame.crashed:
            travelled = 0.0
            if not previous:
                false.append(number)
        touching = any(p.color < 3 for p in frame.pixels) and bool(flight.blocking_contacts(frame.pixels))
        travelled = travelled + speed / 256 if touching else 0.0
        if travelled >= PLAIN_HIT_DISTANCE + 2 * speed / 256:
            missed.append(number)
            travelled = 0.0
        previous = touching

    assert not missed, f"Level {level}: flew through blocking objects at frames {missed}"
    assert not false, f"Level {level}: crashed without touching a blocking pixel at frames {false}"


def place_tile(flight: Flight, col: int, row: int, char: int, blocking: bool) -> None:
    """Put one tile into the displayed playfield and its collision column (7..9)."""
    offset = flight.labels["GAME_ACTION_VRAM"] + row * 96 + flight["RING_COL_OFFSET"] + col
    flight.mem[offset] = char
    flight.mem[flight.labels[f"BLOCKING_COL{col}"] + row] = BLOCKING if blocking else 0


@pytest.fixture
def clear_sky(world: World) -> Flight:
    """Empty playfield, ready for a test shape drawn by `draw_dragon`."""
    flight = Flight(0, world)
    vram = flight.labels["GAME_ACTION_VRAM"]
    flight.mem[vram:vram + 11 * 96] = bytes(11 * 96)
    for col in (7, 8, 9):
        base = flight.labels[f"BLOCKING_COL{col}"]
        flight.mem[base:base + 11] = bytes(11)
    solid = flight.labels["GAME_FONT_ADDR"] + 1 * 8
    flight.mem[solid:solid + 8] = b"\x55" * 8     # Character 1 = solid PF0 block
    return flight


def draw_dragon(flight: Flight, y: int, shape_lines: range) -> None:
    """Draw a one-column-wide test shape (rightmost 4 pixels) as the dragon."""
    player = flight.labels["P0_ADDR"]
    flight.mem[player:player + 256] = bytes(256)
    flight["DRAGON_Y"] = y
    flight.mem[flight.labels["ANIM_PHASE"] + 1] = 7
    flight.mem[flight.labels["DRAGON_FRAME_MIN_Y"] + 7] = 0     # Bounds of the test shape, not of
    flight.mem[flight.labels["DRAGON_FRAME_MAX_Y"] + 7] = 23    # the sprite in the current assets
    for line in shape_lines:
        flight.mem[player + y + line] = 0x0F


def test_blocking_check_uses_displayed_row(clear_sky: Flight) -> None:
    """Rows are measured from the scanline where ANTIC really starts the playfield."""
    flight = clear_sky
    flight["DC_SHOWN_HSCROL"] = 0
    row = 4
    place_tile(flight, 9, row, 1, blocking=True)
    first_line = flight.action_top + row * 16

    draw_dragon(flight, first_line + 15, range(0, 20))      # Top pixel on the row's last scanline
    flight.call("CHECK_DRAGON_BLOCKING_COLLISION")
    assert flight.mpu.p & 1, "Dragon touching the bottom scanline of the tile must collide"

    draw_dragon(flight, first_line + 16, range(0, 20))      # One scanline lower: clear
    flight.call("CHECK_DRAGON_BLOCKING_COLLISION")
    assert not flight.mpu.p & 1, "Dragon just below the tile must not collide"


@pytest.mark.parametrize("hscrol", range(4))
@pytest.mark.parametrize("col", (7, 8, 9))
@pytest.mark.parametrize("bit", range(8))
def test_blocking_check_matches_pixels(clear_sky: Flight, hscrol: int, col: int, bit: int) -> None:
    """Every sprite pixel is compared with the tile column shown under it at each fine scroll."""
    flight = clear_sky
    flight["DC_SHOWN_HSCROL"] = hscrol
    place_tile(flight, col, 4, 1, blocking=True)
    y = flight.action_top + 4 * 16
    draw_dragon(flight, y, range(0))
    flight.mem[flight.labels["P0_ADDR"] + y + 5] = 0x80 >> bit

    flight.call("CHECK_DRAGON_BLOCKING_COLLISION")

    shown_col = (64 + bit - 32 - hscrol) // 4
    assert bool(flight.mpu.p & 1) == (shown_col == col)


def test_decoration_contact_does_not_arm_crash(clear_sky: Flight) -> None:
    """Flying over decoration next to an untouched obstacle never kills."""
    flight = clear_sky
    flight["DC_SHOWN_HSCROL"] = 0
    y = flight.action_top + 4 * 16
    draw_dragon(flight, y, range(0, 14))                    # Pixels over column 9 only
    place_tile(flight, 9, 4, 1, blocking=False)
    place_tile(flight, 8, 4, 1, blocking=True)
    for _ in range(20):
        flight["DRAGON_P0PF"] = 1
        flight.call("CHECK_DRAGON_COLLISIONS")
        assert flight["DRAGON_DYING"] == 0
        assert flight["DRAGON_HIT_PENDING"] == 0


@pytest.mark.parametrize("speed,frames", [
    (0x30, 5), (0x100, 5), (0x17F, 5), (0x180, 3), (0x1FF, 3), (0x200, 3), (0x280, 2), (0x300, 2)])
def test_grace_period_shrinks_with_speed(clear_sky: Flight, speed: int, frames: int) -> None:
    """The forgiven contact is a distance, so fast flight cannot outrun it."""
    flight = clear_sky
    flight["DC_SHOWN_HSCROL"] = 0
    draw_dragon(flight, flight.action_top + 4 * 16, range(0, 14))
    place_tile(flight, 9, 4, 1, blocking=True)
    flight.mem[flight.labels["SCROLL_SPEED"]] = speed & 0xFF
    flight.mem[flight.labels["SCROLL_SPEED"] + 1] = speed >> 8
    for number in range(1, frames + 1):
        assert flight["DRAGON_DYING"] == 0, f"Crashed too early, before frame {number}"
        flight["DRAGON_P0PF"] = 1
        flight.call("CHECK_DRAGON_COLLISIONS")
    assert flight["DRAGON_DYING"] == 3


def test_burned_objects_leave_no_invisible_obstacles(world: World) -> None:
    """After fire destroys objects, no blocking cell may stream in under an empty tile."""
    flight = Flight(0, world)
    y = 124
    burned = 0
    for number in range(700):
        if not flight.playing:
            break
        flight.frame(0x200, y, fire=number % 40 == 20)
        flight["FLAME_M_PF"] = 7 if flight["FIRE_STATE"] else 0
        for row in range(11):
            if flight.mem[flight.labels["BLOCKING_COL9"] + row] & BLOCKING:
                tile = flight.mem[flight.labels["GAME_ACTION_VRAM"] + row * 96 + flight["RING_COL_OFFSET"] + 9]
                assert tile, f"Invisible obstacle at frame {number}, row {row}"
        burned = sum(bin(b).count("1") for b in flight.mem[
            flight.labels["SCREEN_OBJ_DESTROYED"]:flight.labels["SCREEN_OBJ_DESTROYED"] + 256])
    assert burned, "The flight must burn something to be meaningful"


def test_flame_hits_displayed_row(world: World) -> None:
    """Fire destroys the object level with the flame, using the displayed row position."""
    flight = Flight(0, world)
    base = flight.labels["ACTION_TOP_SCANLINE"] if "ACTION_TOP_SCANLINE" in flight.labels else flight.action_top
    assert base == flight.action_top
    for row in range(11):
        # Flame covers dragon_y + 10 .. dragon_y + 16: put it fully inside the row
        flight["DRAGON_Y"] = flight.action_top + row * 16 - 10 + 9
        flight["FIRE_STATE"] = 1
        flight["FLAME_M_PF"] = 1
        flight.call("CHECK_FLAME_OBJECT_COLLISION")
        assert (flight["FC_FLAME_ROW_MIN"], flight["FC_FLAME_ROW_MAX"]) == (row, row)


def test_destroying_object_affects_only_its_own_screen(world: World) -> None:
    """Every screen of the world has private destroyed-object flags."""
    flight = Flight(0, world)
    count = len(world.screen_ids)
    buffer = 0xC000                                          # Scratch RAM in the harness

    def bake(screen: int) -> bytes:
        for pointer, address in (("PTR_DST", buffer), ("PTR_BLK", buffer + 512)):
            flight.mem[flight.labels[pointer]] = address & 0xFF
            flight.mem[flight.labels[pointer] + 1] = address >> 8
        flight.call("BAKE_SCREEN", x=screen)
        return bytes(flight.mem[buffer:buffer + 440])

    def destroy(screen: int, index: int) -> None:
        """Mark an object the way both collision routines do."""
        instance = world.screens[world.screen_ids[screen]]["objects"][index]
        flight["FC_SCREEN_ID"] = screen
        flight["FC_OBJ_IDX"] = index
        flight.call("MARK_OBJ_DESTROYED")
        assert instance

    flight.call("INIT_FLAME_COLLISION")
    intact = [bake(s) for s in range(count)]
    for screen in range(count):
        flight.call("INIT_FLAME_COLLISION")
        for index in range(len(world.screens[world.screen_ids[screen]]["objects"])):
            destroy(screen, index)
        assert not any(bake(screen)), f"{world.screen_ids[screen]} must be empty"
        for other in {screen - 1, screen + 1, (screen + 32) % count, (screen + 3) % count} - {screen}:
            if 0 <= other < count:
                assert bake(other) == intact[other], (
                    f"Destroying objects on {world.screen_ids[screen]} changed {world.screen_ids[other]}")


def test_vblank_preserves_main_loop_scratch(world: World) -> None:
    """The VBI may interrupt screen baking, so it must not change its zero-page scratch."""
    flight = Flight(0, world)
    for _ in range(3):
        flight.frame(0x100, 107)
    names = ("PTR_SRC", "PTR_DST", "PTR_BLK", "PTR_COLL")
    addresses = [flight.labels[n] + i for n in names for i in (0, 1)] + [flight.labels["ZP_TMP"]]
    for i, address in enumerate(addresses):
        flight.mem[address] = 0xA0 + i
    flight["DRAGON_P0PF"] = 0x0F
    flight.call("VBLANK_GAME")
    assert [flight.mem[a] for a in addresses] == [0xA0 + i for i in range(len(addresses))]

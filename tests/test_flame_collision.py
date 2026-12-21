"""Unit and py65 integration tests for dragon fire collision and object destruction."""

from pathlib import Path
import re
from typing import Dict
import pytest
from py65.devices.mpu6502 import MPU

from flight_sim import draw_solid_dragon, put_solid_tile


def parse_labels(lab_path: Path) -> Dict[str, int]:
    """Parse MADS label (.lab) file into a mapping of symbol name -> address."""
    labels: Dict[str, int] = {}
    pattern = re.compile(r"^[0-9a-fA-F]{2}\t([0-9a-fA-F]{4})\t([A-Za-z0-9_@?.]+)")
    with open(lab_path, "r", encoding="utf-8") as f:
        for line in f:
            m = pattern.match(line)
            if m:
                labels[m.group(2).upper()] = int(m.group(1), 16)
    return labels


def load_xex(xex_path: Path, memory: bytearray) -> None:
    """Load Atari DOS executable (.xex) segments into memory array."""
    data = xex_path.read_bytes()
    idx = 0
    if len(data) >= 2 and data[0] == 0xFF and data[1] == 0xFF:
        idx = 2

    while idx < len(data):
        if idx + 4 > len(data):
            break
        if data[idx] == 0xFF and data[idx + 1] == 0xFF:
            idx += 2
            continue
        start = data[idx] | (data[idx + 1] << 8)
        end = data[idx + 2] | (data[idx + 3] << 8)
        idx += 4
        length = end - start + 1
        block = data[idx : idx + length]
        idx += length
        for i, b in enumerate(block):
            memory[start + i] = b


@pytest.fixture
def project_root() -> Path:
    return Path(__file__).resolve().parent.parent


@pytest.fixture
def labels(project_root: Path) -> Dict[str, int]:
    lab_file = project_root / "gen" / "jabberwocky.lab"
    assert lab_file.exists(), "gen/jabberwocky.lab must exist (run make all)"
    return parse_labels(lab_file)


@pytest.fixture
def clean_mpu(project_root: Path) -> MPU:
    xex_file = project_root / "jabberwocky.xex"
    assert xex_file.exists(), "jabberwocky.xex must exist (run make all)"
    mem = bytearray(65536)
    load_xex(xex_file, mem)
    mpu = MPU(memory=mem)
    return mpu


def run_subroutine(mpu: MPU, target_addr: int, max_steps: int = 100000) -> None:
    """Execute a subroutine at target_addr until it executes RTS back to $0100."""
    mpu.sp = 0xFD
    mpu.stPushWord(0x0100 - 1)
    mpu.memory[0x0100] = 0x00  # BRK
    mpu.pc = target_addr

    steps = 0
    while mpu.pc != 0x0100 and steps < max_steps:
        mpu.step()
        steps += 1

    assert mpu.pc == 0x0100, f"Routine at {hex(target_addr)} did not return within {max_steps} steps (PC={hex(mpu.pc)})"


def test_flame_collision_symbols_exist(labels: Dict[str, int]):
    """Verify that all flame collision and destruction symbols exist."""
    expected = [
        "CHECK_FLAME_OBJECT_COLLISION",
        "INIT_FLAME_COLLISION",
        "FLAME_M_PF",
        "SCREEN_OBJ_DESTROYED",
        "ERASE_CUR_OBJECT",
        "FLAME_COL_MIN",
        "FLAME_COL_MAX_TBL",
        "VRAM_ROW_OFFSETS_LO",
        "VRAM_ROW_OFFSETS_HI",
        "BLOCKING_COL8",
        "BLOCKING_COL9",
        "INIT_BLOCKING_COLS",
        "SHIFT_BLOCKING_COLS",
        "CHECK_DRAGON_BLOCKING_COLLISION",
    ]
    for sym in expected:
        assert sym in labels, f"Missing symbol: {sym}"


def test_flame_inactive_early_exit(clean_mpu: MPU, labels: Dict[str, int]):
    """Verify check_flame_object_collision exits early when fire_state == 0."""
    mpu = clean_mpu
    vram_base = labels["GAME_ACTION_VRAM"]
    mpu.memory[labels["FIRE_STATE"]] = 0
    mpu.memory[labels["FLAME_M_PF"]] = 0x0F  # Non-zero latch

    # Mark a marker in VRAM
    mpu.memory[vram_base + 50] = 0x42

    run_subroutine(mpu, labels["CHECK_FLAME_OBJECT_COLLISION"])

    # Latch should be cleared, and VRAM untouched
    assert mpu.memory[labels["FLAME_M_PF"]] == 0
    assert mpu.memory[vram_base + 50] == 0x42


def test_flame_no_hardware_hit_early_exit(clean_mpu: MPU, labels: Dict[str, int]):
    """Verify check_flame_object_collision exits early when flame_m_pf == 0."""
    mpu = clean_mpu
    vram_base = labels["GAME_ACTION_VRAM"]
    mpu.memory[labels["FIRE_STATE"]] = 1
    mpu.memory[labels["FLAME_M_PF"]] = 0  # No hardware playfield collision

    mpu.memory[vram_base + 50] = 0x42

    run_subroutine(mpu, labels["CHECK_FLAME_OBJECT_COLLISION"])

    # Marker must be unchanged
    assert mpu.memory[vram_base + 50] == 0x42


def find_object_idx_on_screen0(mpu: MPU, labels: Dict[str, int], code: int, row: int, col: int) -> int:
    coords_ptr = mpu.memory[labels["SCREENS_COORDS_LO"]] | (mpu.memory[labels["SCREENS_COORDS_HI"]] << 8)
    codes_ptr = mpu.memory[labels["SCREENS_CODES_LO"]] | (mpu.memory[labels["SCREENS_CODES_HI"]] << 8)
    obj_count = mpu.memory[labels["SCREENS_OBJ_COUNT"]]
    for i in range(obj_count):
        if mpu.memory[codes_ptr + i] == code:
            pxy = mpu.memory[coords_ptr + i]
            obj_row = (pxy >> 4) & 0x0E
            obj_col = (pxy & 0x1F) * 2
            if obj_row == row and obj_col == col:
                return i
    raise ValueError(f"Object {code} at row={row}, col={col} not found on screen 0")


def test_flame_destroys_object_in_path(clean_mpu: MPU, labels: Dict[str, int], project_root: Path):
    """Verify an object in the line of fire is destroyed and erased from VRAM."""
    mpu = clean_mpu
    vram_base = labels["GAME_ACTION_VRAM"]

    # 1. Initialize level (FOREST) screens (screen 0 loaded into cols 4..43)
    mpu.memory[labels["CURRENT_LEVEL_IDX"]] = get_forest_level_idx(project_root)
    run_subroutine(mpu, labels["INIT_LEVEL_SCREENS"])
    run_subroutine(mpu, labels["INIT_FLAME_COLLISION"])

    # Object on Screen 0 (code 56, ROCK_GREEN) is at x=6, y=10, size 3x1.
    # In VRAM: cols = 4 + 6 = 10..12, row = 10.
    stride = labels.get("ACTION_ROW_STRIDE", 96)
    cell_r10_c10 = vram_base + 10 * stride + 10
    cell_r10_c11 = vram_base + 10 * stride + 11
    cell_r10_c12 = vram_base + 10 * stride + 12

    # Verify cells contain object tiles initially
    assert mpu.memory[cell_r10_c10] != 0, "Object cell should have baked tiles initially"
    assert mpu.memory[cell_r10_c11] != 0
    assert mpu.memory[cell_r10_c12] != 0

    # Ensure object 56 is marked as blocking=true (bit 0 = 1)
    flags_base = labels["OBJ_TYPE_FLAGS"]
    mpu.memory[flags_base + 56] = 0x01

    # 2. Position dragon facing row 10: dragon_y = 187
    # (rel_start = 187 - 24 = 163, row = 163 // 16 = 10)
    mpu.memory[labels["DRAGON_Y"]] = 187
    mpu.memory[labels["FIRE_STATE"]] = 2     # PEAK HOLD
    mpu.memory[labels["FIRE_FRAME"]] = 7     # Full reach (cols 10..18)
    mpu.memory[labels["FLAME_M_PF"]] = 0x01   # Hardware collision with PF0

    # Dynamic bitmask for target object on screen 0
    obj_idx = find_object_idx_on_screen0(mpu, labels, 56, row=10, col=6)
    byte_offset = obj_idx // 8
    bit_mask = 1 << (obj_idx % 8)

    destroyed_base = labels["SCREEN_OBJ_DESTROYED"]
    assert (mpu.memory[destroyed_base + byte_offset] & bit_mask) == 0, f"Object {obj_idx} should not be destroyed yet"

    # 3. Trigger collision check
    run_subroutine(mpu, labels["CHECK_FLAME_OBJECT_COLLISION"])

    # 4. Verify all object cells are erased to $00 (background)
    assert mpu.memory[cell_r10_c10] == 0, "Cell (r10, c10) must be cleared"
    assert mpu.memory[cell_r10_c11] == 0, "Cell (r10, c11) must be cleared"
    assert mpu.memory[cell_r10_c12] == 0, "Cell (r10, c12) must be cleared"

    # 5. Verify destroyed bitmask is set
    assert (mpu.memory[destroyed_base + byte_offset] & bit_mask) != 0, f"Bit for object {obj_idx} must be set"

    # 6. Verify hardware latch was cleared
    assert mpu.memory[labels["FLAME_M_PF"]] == 0


def test_flame_different_row_does_not_destroy_object(clean_mpu: MPU, labels: Dict[str, int], project_root: Path):
    """Verify an object on a different row than the flame is NOT destroyed."""
    mpu = clean_mpu
    vram_base = labels["GAME_ACTION_VRAM"]

    mpu.memory[labels["CURRENT_LEVEL_IDX"]] = get_forest_level_idx(project_root)
    run_subroutine(mpu, labels["INIT_LEVEL_SCREENS"])
    run_subroutine(mpu, labels["INIT_FLAME_COLLISION"])

    # Object is on row 10
    stride = labels.get("ACTION_ROW_STRIDE", 96)
    cell_r10_c10 = vram_base + 10 * stride + 10
    initial_tile = mpu.memory[cell_r10_c10]
    assert initial_tile != 0

    # Dragon on row 2 (dragon_y = 60: rel_start = 36 // 16 = row 2)
    mpu.memory[labels["DRAGON_Y"]] = 60
    mpu.memory[labels["FIRE_STATE"]] = 1
    mpu.memory[labels["FIRE_FRAME"]] = 4
    mpu.memory[labels["FLAME_M_PF"]] = 0x02

    run_subroutine(mpu, labels["CHECK_FLAME_OBJECT_COLLISION"])

    # Object on row 10 must be intact
    assert mpu.memory[cell_r10_c10] == initial_tile

    obj_idx = find_object_idx_on_screen0(mpu, labels, 56, row=10, col=6)
    byte_offset = obj_idx // 8
    bit_mask = 1 << (obj_idx % 8)

    destroyed_base = labels["SCREEN_OBJ_DESTROYED"]
    assert (mpu.memory[destroyed_base + byte_offset] & bit_mask) == 0, f"Object {obj_idx} bit must not be set"


def test_flame_destroyed_object_not_reprocessed(clean_mpu: MPU, labels: Dict[str, int], project_root: Path):
    """Verify an object marked as destroyed is skipped on subsequent collision checks."""
    mpu = clean_mpu
    vram_base = labels["GAME_ACTION_VRAM"]

    mpu.memory[labels["CURRENT_LEVEL_IDX"]] = get_forest_level_idx(project_root)
    run_subroutine(mpu, labels["INIT_LEVEL_SCREENS"])
    run_subroutine(mpu, labels["INIT_FLAME_COLLISION"])

    obj_idx = find_object_idx_on_screen0(mpu, labels, 56, row=10, col=6)
    byte_offset = obj_idx // 8
    bit_mask = 1 << (obj_idx % 8)

    # Pre-mark object as destroyed
    destroyed_base = labels["SCREEN_OBJ_DESTROYED"]
    mpu.memory[destroyed_base + byte_offset] |= bit_mask

    # Ensure object 56 is marked as blocking=true (bit 0 = 1)
    flags_base = labels["OBJ_TYPE_FLAGS"]
    mpu.memory[flags_base + 56] = 0x01

    # Write a test value into the object's cell
    stride = labels.get("ACTION_ROW_STRIDE", 96)
    cell_r10_c10 = vram_base + 10 * stride + 10
    mpu.memory[cell_r10_c10] = 0xAA

    # Aim dragon right at it (row 10)
    mpu.memory[labels["DRAGON_Y"]] = 187
    mpu.memory[labels["FIRE_STATE"]] = 2
    mpu.memory[labels["FIRE_FRAME"]] = 7
    mpu.memory[labels["FLAME_M_PF"]] = 0x01

    run_subroutine(mpu, labels["CHECK_FLAME_OBJECT_COLLISION"])

    # Cell must NOT be erased (remains 0xAA) because object was skipped
    assert mpu.memory[cell_r10_c10] == 0xAA


def test_flame_non_blocking_object_not_destroyed(clean_mpu: MPU, labels: Dict[str, int], project_root: Path):
    """Verify that objects with blocking=False (bit 0 == 0) are NOT destroyed by flame."""
    mpu = clean_mpu
    vram_base = labels["GAME_ACTION_VRAM"]

    mpu.memory[labels["CURRENT_LEVEL_IDX"]] = get_forest_level_idx(project_root)
    run_subroutine(mpu, labels["INIT_LEVEL_SCREENS"])
    run_subroutine(mpu, labels["INIT_FLAME_COLLISION"])

    # Object is code 56 on row 10, col 6 (VRAM col 10)
    stride = labels.get("ACTION_ROW_STRIDE", 96)
    cell_r10_c10 = vram_base + 10 * stride + 10
    initial_tile = mpu.memory[cell_r10_c10]
    assert initial_tile != 0

    # Set object 56 flags to 0 (non-blocking)
    flags_base = labels["OBJ_TYPE_FLAGS"]
    mpu.memory[flags_base + 56] = 0x00

    # Aim dragon right at it with active fire and hit (row 10)
    mpu.memory[labels["DRAGON_Y"]] = 187
    mpu.memory[labels["FIRE_STATE"]] = 2
    mpu.memory[labels["FIRE_FRAME"]] = 7
    mpu.memory[labels["FLAME_M_PF"]] = 0x01

    run_subroutine(mpu, labels["CHECK_FLAME_OBJECT_COLLISION"])

    # Object must NOT be destroyed because blocking=false!
    assert mpu.memory[cell_r10_c10] == initial_tile, "Non-blocking object must not be erased from VRAM"

    obj_idx = find_object_idx_on_screen0(mpu, labels, 56, row=10, col=6)
    byte_offset = obj_idx // 8
    bit_mask = 1 << (obj_idx % 8)
    destroyed_base = labels["SCREEN_OBJ_DESTROYED"]
    assert (mpu.memory[destroyed_base + byte_offset] & bit_mask) == 0, "Non-blocking object bit must not be set"


def get_forest_level_idx(project_root: Path) -> int:
    import yaml
    with open(project_root / "world" / "project.yaml", "r", encoding="utf-8") as f:
        proj = yaml.safe_load(f)
    for idx, lab in enumerate(proj.get("labyrinths", [])):
        if "FOREST_01" in lab.get("screens", []):
            return idx
    return 0


def get_tolem_level_idx(project_root: Path) -> int:
    import yaml
    with open(project_root / "world" / "project.yaml", "r", encoding="utf-8") as f:
        proj = yaml.safe_load(f)
    for idx, lab in enumerate(proj.get("labyrinths", [])):
        if "TOLEM_01" in lab.get("screens", []):
            return idx
    return 0


def test_dragon_crash_on_blocking_object(clean_mpu: MPU, labels: Dict[str, int], project_root: Path):
    """Verify that colliding with playfield triggers crash when object has blocking=true."""
    mpu = clean_mpu
    mpu.memory[labels["CURRENT_LEVEL_IDX"]] = get_tolem_level_idx(project_root)
    run_subroutine(mpu, labels["INIT_LEVEL_SCREENS"])
    run_subroutine(mpu, labels["INIT_FLAME_COLLISION"])

    # Dragon at row 0 (y=40) overlapping Object 12 (code 51, cols 8..9, rows 0..1)
    mpu.memory[labels["DRAGON_Y"]] = 40
    draw_solid_dragon(mpu.memory, labels)
    mpu.memory[labels["OBJ_TYPE_FLAGS"] + 51] = 0x01  # blocking = true
    mpu.memory[labels["DRAGON_DYING"]] = 0
    mpu.memory[labels["DRAGON_P0PF"]] = 0x01          # PF0 collision

    # Frames 1..4: collision persists, dragon does NOT crash yet, counter increments
    for frame in range(1, 5):
        mpu.memory[labels["DRAGON_P0PF"]] = 0x01
        run_subroutine(mpu, labels["CHECK_DRAGON_COLLISIONS"])
        assert mpu.memory[labels["DRAGON_DYING"]] == 0
        assert mpu.memory[labels["DRAGON_HIT_PENDING"]] == frame

    # Frame 5: 5th consecutive frame of collision triggers crash state (3)
    mpu.memory[labels["DRAGON_P0PF"]] = 0x01
    run_subroutine(mpu, labels["CHECK_DRAGON_COLLISIONS"])
    assert mpu.memory[labels["DRAGON_DYING"]] == 3
    assert mpu.memory[labels["DRAGON_HIT_PENDING"]] == 0


def test_dragon_single_frame_glance_forgiven(clean_mpu: MPU, labels: Dict[str, int], project_root: Path):
    """Verify that a collision glance (< 5 frames) does NOT crash the dragon if cleared next frame."""
    mpu = clean_mpu
    mpu.memory[labels["CURRENT_LEVEL_IDX"]] = get_tolem_level_idx(project_root)
    run_subroutine(mpu, labels["INIT_LEVEL_SCREENS"])
    run_subroutine(mpu, labels["INIT_FLAME_COLLISION"])

    # Dragon overlapping blocking object 12
    mpu.memory[labels["DRAGON_Y"]] = 40
    draw_solid_dragon(mpu.memory, labels)
    mpu.memory[labels["OBJ_TYPE_FLAGS"] + 51] = 0x01
    mpu.memory[labels["DRAGON_DYING"]] = 0

    # Frames 1..3: touch detected, pending counter increments, no crash
    for frame in range(1, 4):
        mpu.memory[labels["DRAGON_P0PF"]] = 0x01
        run_subroutine(mpu, labels["CHECK_DRAGON_COLLISIONS"])
        assert mpu.memory[labels["DRAGON_DYING"]] == 0
        assert mpu.memory[labels["DRAGON_HIT_PENDING"]] == frame

    # Frame 4: dragon moved away, no collision -> counter reset to 0, no crash
    mpu.memory[labels["DRAGON_P0PF"]] = 0x00
    run_subroutine(mpu, labels["CHECK_DRAGON_COLLISIONS"])
    assert mpu.memory[labels["DRAGON_DYING"]] == 0
    assert mpu.memory[labels["DRAGON_HIT_PENDING"]] == 0


def test_dragon_no_crash_on_non_blocking_object(clean_mpu: MPU, labels: Dict[str, int]):
    """Verify that colliding with playfield does NOT trigger crash when object has blocking=false (cell is 0)."""
    mpu = clean_mpu
    run_subroutine(mpu, labels["INIT_LEVEL_SCREENS"])
    run_subroutine(mpu, labels["INIT_FLAME_COLLISION"])

    # A solid tile is displayed under the dragon...
    for col in (8, 9):
        put_solid_tile(mpu.memory, labels, col, 0)

    # ...but its cells are clear in blocking_col8 and blocking_col9 (rows 0..1) simulating non-blocking decor
    col8_base = labels["BLOCKING_COL8"]
    col9_base = labels["BLOCKING_COL9"]
    for r in range(11):
        mpu.memory[col8_base + r] = 0x00
        mpu.memory[col9_base + r] = 0x00

    # Dragon at row 0 (y=40)
    mpu.memory[labels["DRAGON_Y"]] = 40
    draw_solid_dragon(mpu.memory, labels)
    mpu.memory[labels["DRAGON_DYING"]] = 0

    # Longer than any grace period
    for _ in range(10):
        mpu.memory[labels["DRAGON_P0PF"]] = 0x01      # PF0 collision with non-blocking decor
        run_subroutine(mpu, labels["CHECK_DRAGON_COLLISIONS"])

    # Dragon must NOT crash! (remains 0, alive)
    assert mpu.memory[labels["DRAGON_DYING"]] == 0


def test_dragon_no_crash_on_destroyed_blocking_object(clean_mpu: MPU, labels: Dict[str, int], project_root: Path):
    """Verify that a blocking object destroyed by flame does NOT cause crash."""
    mpu = clean_mpu
    mpu.memory[labels["CURRENT_LEVEL_IDX"]] = get_tolem_level_idx(project_root)
    run_subroutine(mpu, labels["INIT_LEVEL_SCREENS"])
    run_subroutine(mpu, labels["INIT_FLAME_COLLISION"])

    # Object at row 1, cols 8..9 is initially blocking
    col8_base = labels["BLOCKING_COL8"]
    col9_base = labels["BLOCKING_COL9"]
    assert mpu.memory[col8_base + 1] == 1
    assert mpu.memory[col9_base + 1] == 1

    # Destroy/erase object using ERASE_CUR_OBJECT
    mpu.memory[labels["FC_CUR_OBJ_Y"]] = 0
    mpu.memory[labels["FC_CUR_VRAM_X"]] = 8
    mpu.memory[labels["FC_CUR_OBJ_W"]] = 2
    mpu.memory[labels["FC_CUR_OBJ_H"]] = 2
    run_subroutine(mpu, labels["ERASE_CUR_OBJECT"])

    # Verify both VRAM and blocking columns were erased to 0
    assert mpu.memory[col8_base + 1] == 0
    assert mpu.memory[col9_base + 1] == 0

    # Dragon touches PF pixel at this location
    mpu.memory[labels["DRAGON_Y"]] = 40
    draw_solid_dragon(mpu.memory, labels)
    mpu.memory[labels["DRAGON_DYING"]] = 0
    for _ in range(10):
        mpu.memory[labels["DRAGON_P0PF"]] = 0x01
        run_subroutine(mpu, labels["CHECK_DRAGON_COLLISIONS"])

    # Destroyed object must not trigger crash!
    assert mpu.memory[labels["DRAGON_DYING"]] == 0


def test_flame_empty_glyph_ignored_by_collision(clean_mpu: MPU, labels: Dict[str, int], project_root: Path):
    """Verify that flame hitting an empty glyph (tile == 0) inside a blocking object's
    bounding box does NOT destroy it, while hitting a solid glyph (tile != 0) DOES destroy it.
    """
    mpu = clean_mpu

    # PALM_SWAMP is code 6: width=4, height=3, blocking=True.
    # Row 0: tiles [0, 79, 114, 0] (dx=0 is empty glyph 0; dx=1 is solid glyph 79).
    # Screen 0 objects: set object 0 to PALM_SWAMP at x=12, y=0
    # packed_xy = (y << 4) | (x >> 1) = (0 << 4) | 6 = $06
    screen0_codes = labels["SCREEN_FOREST_01_CODES"]
    screen0_coords = labels["SCREEN_FOREST_01_COORDS"]
    mpu.memory[screen0_codes] = 6
    mpu.memory[screen0_coords] = 0x06  # x=12, y=0

    # Level screen position 1, incoming_col_idx = 9 -> screen 0 is Left Screen at col0 = 8 - 9 = -1
    # In VRAM: cur_vram_x = -1 + 12 = 11!
    mpu.memory[labels["LEVEL_SCREEN_POS"]] = 1
    mpu.memory[labels["INCOMING_COL_IDX"]] = 9
    mpu.memory[labels["CURRENT_LEVEL_IDX"]] = get_forest_level_idx(project_root)

    run_subroutine(mpu, labels["INIT_FLAME_COLLISION"])

    # Dragon at y=30 gives scanlines 30-24..30-18 = 6..12 -> row 0
    mpu.memory[labels["DRAGON_Y"]] = 30
    mpu.memory[labels["FIRE_STATE"]] = 1

    # CASE 1: Flame frame 0 -> flame reaches col 11 (flame_col_max_tbl[0] = 11)
    # At col 11, dx = 11 - 11 = 0. Row 0 tile at dx=0 is 0!
    mpu.memory[labels["FIRE_FRAME"]] = 0
    mpu.memory[labels["FLAME_M_PF"]] = 1  # Hardware latch triggered

    run_subroutine(mpu, labels["CHECK_FLAME_OBJECT_COLLISION"])

    destroyed_mask = labels["SCREEN_OBJ_DESTROYED"]
    assert (mpu.memory[destroyed_mask] & 0x01) == 0, "Flame hitting tile 0 in PALM_SWAMP must NOT destroy object!"

    # CASE 2: Flame frame 1 -> flame reaches col 12 (flame_col_max_tbl[1] = 12)
    # At col 12, dx = 12 - 11 = 1. Row 0 tile at dx=1 is 79 != 0!
    mpu.memory[labels["FIRE_FRAME"]] = 1
    mpu.memory[labels["FLAME_M_PF"]] = 1

    run_subroutine(mpu, labels["CHECK_FLAME_OBJECT_COLLISION"])

    assert (mpu.memory[destroyed_mask] & 0x01) == 1, "Flame hitting solid tile 79 in PALM_SWAMP MUST destroy object!"


def test_destroyed_objects_persistence_across_death_vs_advance_level(clean_mpu: MPU, labels: Dict[str, int], project_root: Path):
    """Verify that:
    1. Destroyed objects remain marked as destroyed after respawn_dragon (death within same level).
    2. Destroyed objects are completely reset (cleared) when advancing to the next level (advance_to_next_level).
    """
    mpu = clean_mpu
    mpu.memory[labels["CURRENT_LEVEL_IDX"]] = 0
    run_subroutine(mpu, labels["INIT_LEVEL_SCREENS"])
    run_subroutine(mpu, labels["INIT_FLAME_COLLISION"])

    destroyed_base = labels["SCREEN_OBJ_DESTROYED"]

    # Mark several objects as destroyed on screen 0 and screen 1
    mpu.memory[destroyed_base + 0] = 0x55
    mpu.memory[destroyed_base + 1] = 0xAA
    mpu.memory[destroyed_base + 5] = 0xFF

    # 1. Simulate dragon death and respawn within the same level
    run_subroutine(mpu, labels["RESPAWN_DRAGON"])

    # Verify destroyed masks are STILL intact!
    assert mpu.memory[destroyed_base + 0] == 0x55, "Destroyed objects must persist after dragon death / respawn"
    assert mpu.memory[destroyed_base + 1] == 0xAA
    assert mpu.memory[destroyed_base + 5] == 0xFF

    # 2. Advance to next level
    run_subroutine(mpu, labels["ADVANCE_TO_NEXT_LEVEL"])

    # Verify screen_obj_destroyed is now completely cleared (256 bytes = 0)
    for i in range(256):
        assert mpu.memory[destroyed_base + i] == 0, f"screen_obj_destroyed[{i}] must be cleared upon advance_to_next_level"






"""Unit and py65 integration tests for horizontal playfield scrolling and level progression."""

from pathlib import Path
import re
from typing import Dict
import pytest
from py65.devices.mpu6502 import MPU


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


def test_scrolling_symbols_exist(labels: Dict[str, int]):
    """Verify that all scrolling and level progression symbols exist in label table."""
    expected_symbols = [
        "INIT_LEVEL_SCREENS",
        "SETUP_INCOMING_SCREEN_PTR",
        "UPDATE_WORLD_SCROLLING",
        "SHIFT_VRAM_LEFT",
        "SCROLL_PLAYFIELD_STEP",
        "ADVANCE_TO_NEXT_LEVEL",
        "REASON_SUCCESS",
        "CURRENT_LEVEL_IDX",
        "LEVEL_SCREEN_POS",
        "LAB_TOTAL_SCREENS",
        "INCOMING_COL_IDX",
        "LEVEL_TAIL_COLS",
        "SCROLL_ACCUM_LO",
        "SCROLL_ACCUM_HI",
        "HSCROL_FINE",
        "HSCROL_NEXT",
        "INCOMING_SCREEN_PTR",
        "GAME_ACTION_VRAM_B",
        "ACTIVE_VRAM_BUF",
        "VRAM_SWAP_PENDING",
        "VBLANK_GAME",
        "DLIST_GAME_ACTION_LMS",
        "BAKE_PENDING",
        "EXECUTE_PENDING_BAKE",
        "RING_COL_OFFSET",
        "RING_WRITE_COL",
        "RING_LMS_PENDING",
        "ACTION_ROW_STRIDE",
    ]
    for sym in expected_symbols:
        assert sym in labels, f"Expected symbol {sym} not found in label table"


def test_shift_vram_left_emulation(project_root: Path, labels: Dict[str, int]):
    """Verify that shift_vram_left is a safe no-op stub and test update_ring_dlist_lms."""
    xex_path = project_root / "jabberwocky.xex"
    mpu = MPU()
    load_xex(xex_path, mpu.memory)

    # 1. SHIFT_VRAM_LEFT must return cleanly without corrupting memory or looping
    run_subroutine(mpu, labels["SHIFT_VRAM_LEFT"])

    # 2. Test update_ring_dlist_lms updates all 11 LMS pointers in Display List
    action_vram = labels["GAME_ACTION_VRAM"]
    stride = labels.get("ACTION_ROW_STRIDE", 96)
    dlist_lms = labels["DLIST_GAME_ACTION_LMS"]
    update_lms_addr = labels.get("UPDATE_RING_DLIST_LMS")

    if update_lms_addr:
        for offset in [0, 7, 23, 47]:
            mpu.memory[labels["RING_COL_OFFSET"]] = offset
            run_subroutine(mpu, update_lms_addr)
            for r in range(11):
                expected_addr = action_vram + r * stride + offset
                actual_addr = mpu.memory[dlist_lms + 3 * r + 1] | (mpu.memory[dlist_lms + 3 * r + 2] << 8)
                assert actual_addr == expected_addr, f"Offset {offset} Row {r} LMS mismatch: expected {hex(expected_addr)}, got {hex(actual_addr)}"


def test_init_level_screens_emulation(project_root: Path, labels: Dict[str, int]):
    """Test that init_level_screens preloads screen 0 into visible cols 4..43, primes screen 1, and mirrors cols 48..95."""
    xex_path = project_root / "jabberwocky.xex"
    mpu = MPU()
    load_xex(xex_path, mpu.memory)

    mpu.memory[labels["CURRENT_LEVEL_IDX"]] = 1
    run_subroutine(mpu, labels["INIT_LEVEL_SCREENS"])

    # Verify state variables
    assert mpu.memory[labels["CURRENT_LEVEL_IDX"]] == 1
    assert mpu.memory[labels["LEVEL_SCREEN_POS"]] == 1
    assert mpu.memory[labels["INCOMING_COL_IDX"]] == 4  # First 4 cols prefilled into cols 44..47
    assert mpu.memory[labels["LEVEL_TAIL_COLS"]] == 0
    assert mpu.memory[labels["LAB_TOTAL_SCREENS"]] >= 8
    assert mpu.memory[labels["HSCROL_FINE"]] == 3
    assert mpu.memory[labels["RING_COL_OFFSET"]] == 0

    # Check that visible columns 4..43 match Screen 0 (baked into Buffer A)
    screen0_vram = labels["SCREEN_BUF_A_VRAM"]
    screen0_blk = labels["SCREEN_BUF_A_BLK"]
    action_vram = labels["GAME_ACTION_VRAM"]
    stride = labels.get("ACTION_ROW_STRIDE", 96)
    for r in range(11):
        for c in range(40):
            expected = mpu.memory[screen0_vram + r * 40 + c]
            actual = mpu.memory[action_vram + r * stride + 4 + c]
            assert actual == expected, f"Row {r} visible col {c}: expected {expected}, got {actual}"

    # Check that right margin columns 44..47 match cols 0..3 of Screen 1 (baked into Buffer B)
    screen1_vram = labels["SCREEN_BUF_B_VRAM"]
    for r in range(11):
        for c in range(4):
            expected = mpu.memory[screen1_vram + r * 40 + c]
            actual = mpu.memory[action_vram + r * stride + 44 + c]
            assert actual == expected, f"Row {r} margin col {c}: expected {expected}, got {actual}"

    # Verify mirror duplication: columns 48..95 must exactly match columns 0..47 across all 11 rows
    for r in range(11):
        for c in range(48):
            orig = mpu.memory[action_vram + r * stride + c]
            mirror = mpu.memory[action_vram + r * stride + 48 + c]
            assert mirror == orig, f"Row {r} col {c} mirror mismatch: orig={orig}, mirror={mirror}"

    # Check that dragon blocking columns match cols 4 and 5 of Screen 0
    col8_base = labels["BLOCKING_COL8"]
    col9_base = labels["BLOCKING_COL9"]
    for r in range(11):
        assert mpu.memory[col8_base + r] == mpu.memory[screen0_blk + r * 40 + 4], f"Row {r} col 8 blocking mismatch"
        assert mpu.memory[col9_base + r] == mpu.memory[screen0_blk + r * 40 + 5], f"Row {r} col 9 blocking mismatch"

    # Verify initial Display List LMS pointers match row base addresses
    dlist_lms = labels["DLIST_GAME_ACTION_LMS"]
    for r in range(11):
        expected_addr = action_vram + r * stride
        actual_addr = mpu.memory[dlist_lms + 3 * r + 1] | (mpu.memory[dlist_lms + 3 * r + 2] << 8)
        assert actual_addr == expected_addr, f"Row {r} initial LMS mismatch: expected {hex(expected_addr)}, got {hex(actual_addr)}"


def test_scroll_playfield_step_streams_column(project_root: Path, labels: Dict[str, int]):
    """Test that scroll_playfield_step injects column 4 of screen 1 into ring buffer and shifts blocking cols."""
    xex_path = project_root / "jabberwocky.xex"
    mpu = MPU()
    load_xex(xex_path, mpu.memory)

    mpu.memory[labels["CURRENT_LEVEL_IDX"]] = 1
    run_subroutine(mpu, labels["INIT_LEVEL_SCREENS"])

    # Run 1 scroll step (coarse shift)
    run_subroutine(mpu, labels["SCROLL_PLAYFIELD_STEP"])

    assert mpu.memory[labels["INCOMING_COL_IDX"]] == 5
    assert mpu.memory[labels["RING_COL_OFFSET"]] == 1
    write_col = mpu.memory[labels["RING_WRITE_COL"]]
    assert write_col == 0  # (ring_col_offset - 1) % 48

    # Check that new column (col 4 of screen 1) is written to write_col and write_col + 48
    screen0_blk = labels["SCREEN_BUF_A_BLK"]
    screen1_vram = labels["SCREEN_BUF_B_VRAM"]
    action_vram = labels["GAME_ACTION_VRAM"]
    stride = labels.get("ACTION_ROW_STRIDE", 96)
    for r in range(11):
        expected_char = mpu.memory[screen1_vram + r * 40 + 4]  # col 4 of row r
        actual_pri = mpu.memory[action_vram + r * stride + write_col]
        actual_mir = mpu.memory[action_vram + r * stride + 48 + write_col]
        assert actual_pri == expected_char, f"Row {r} primary write_col: expected {expected_char}, got {actual_pri}"
        assert actual_mir == expected_char, f"Row {r} mirror write_col: expected {expected_char}, got {actual_mir}"

    assert mpu.memory[labels["RING_LMS_PENDING"]] == 1
    assert mpu.memory[labels["VRAM_SWAP_PENDING"]] == 1

    # Check that dragon blocking columns shifted: col 8 gets col 5, col 9 gets col 6 of Screen 0
    col8_base = labels["BLOCKING_COL8"]
    col9_base = labels["BLOCKING_COL9"]
    for r in range(11):
        assert mpu.memory[col8_base + r] == mpu.memory[screen0_blk + r * 40 + 5], f"Row {r} col 8 shifted mismatch"
        assert mpu.memory[col9_base + r] == mpu.memory[screen0_blk + r * 40 + 6], f"Row {r} col 9 shifted mismatch"


def test_update_world_scrolling_fine_scroll(project_root: Path, labels: Dict[str, int]):
    """Test hardware fine scroll decrementing and coarse shift triggering."""
    xex_path = project_root / "jabberwocky.xex"
    mpu = MPU()
    load_xex(xex_path, mpu.memory)

    mpu.memory[labels["CURRENT_LEVEL_IDX"]] = 0
    run_subroutine(mpu, labels["INIT_LEVEL_SCREENS"])

    # Set speed to exactly 1 color clock per frame ($0100)
    mpu.memory[labels["SCROLL_SPEED"]] = 0x00
    mpu.memory[labels["SCROLL_SPEED"] + 1] = 0x01

    # Frame 1: accum = $0100, fine scroll = 3 - 1 = 2
    run_subroutine(mpu, labels["UPDATE_WORLD_SCROLLING"])
    assert mpu.memory[labels["HSCROL_NEXT"]] == 2

    # Frame 2: accum = $0200, fine scroll = 3 - 2 = 1
    run_subroutine(mpu, labels["UPDATE_WORLD_SCROLLING"])
    assert mpu.memory[labels["HSCROL_NEXT"]] == 1

    # Frame 3: accum = $0300, fine scroll = 3 - 3 = 0
    run_subroutine(mpu, labels["UPDATE_WORLD_SCROLLING"])
    assert mpu.memory[labels["HSCROL_NEXT"]] == 0

    # Frame 4: accum reaches $0400 (threshold) -> coarse shift, fine scroll wraps to 3
    run_subroutine(mpu, labels["UPDATE_WORLD_SCROLLING"])
    assert mpu.memory[labels["HSCROL_NEXT"]] == 3
    assert mpu.memory[labels["INCOMING_COL_IDX"]] == 5  # Coarse step advanced col idx from 4 to 5
    assert mpu.memory[labels["RING_LMS_PENDING"]] == 1
    assert mpu.memory[labels["VRAM_SWAP_PENDING"]] == 1


def test_vblank_game_commits_hscrol_and_lms_swap(project_root: Path, labels: Dict[str, int]):
    """Test that vblank_game atomically commits hscrol_fine = hscrol_next and updates per-row LMS pointers."""
    xex_path = project_root / "jabberwocky.xex"
    mpu = MPU()
    load_xex(xex_path, mpu.memory)

    mpu.memory[labels["CURRENT_LEVEL_IDX"]] = 0
    run_subroutine(mpu, labels["INIT_LEVEL_SCREENS"])

    # Mock XITVBV with RTS so vblank_game returns to py65 harness
    xitvbv_addr = labels.get("XITVBV", 0xE462)
    mpu.memory[xitvbv_addr] = 0x60

    # Set up pending ring LMS update and next HSCROL
    mpu.memory[labels["HSCROL_FINE"]] = 0
    mpu.memory[labels["HSCROL_NEXT"]] = 3
    mpu.memory[labels["RING_COL_OFFSET"]] = 5
    mpu.memory[labels["RING_LMS_PENDING"]] = 1
    mpu.memory[labels["VRAM_SWAP_PENDING"]] = 1

    run_subroutine(mpu, labels["VBLANK_GAME"])

    assert mpu.memory[labels["HSCROL_FINE"]] == 3
    assert mpu.memory[labels["RING_LMS_PENDING"]] == 0
    assert mpu.memory[labels["VRAM_SWAP_PENDING"]] == 0

    # Verify all 11 LMS pointers in dlist_game_action_lms were updated with ring_col_offset=5
    action_vram = labels["GAME_ACTION_VRAM"]
    stride = labels.get("ACTION_ROW_STRIDE", 96)
    dlist_lms = labels["DLIST_GAME_ACTION_LMS"]
    for r in range(11):
        expected_addr = action_vram + r * stride + 5
        actual_addr = mpu.memory[dlist_lms + 3 * r + 1] | (mpu.memory[dlist_lms + 3 * r + 2] << 8)
        assert actual_addr == expected_addr, f"Row {r} VBLANK LMS mismatch: expected {hex(expected_addr)}, got {hex(actual_addr)}"


def test_level_completion_and_victory_transition(project_root: Path, labels: Dict[str, int]):
    """Test that scrolling past all screens of the final level + 48 tail columns triggers REASON_SUCCESS."""
    xex_path = project_root / "jabberwocky.xex"
    mpu = MPU()
    load_xex(xex_path, mpu.memory)

    last_level_idx = labels.get("WORLD_LABYRINTHS_COUNT", 1) - 1
    mpu.memory[labels["CURRENT_LEVEL_IDX"]] = last_level_idx
    run_subroutine(mpu, labels["INIT_LEVEL_SCREENS"])

    # Fast-forward to last tail column
    mpu.memory[labels["LEVEL_SCREEN_POS"]] = mpu.memory[labels["LAB_TOTAL_SCREENS"]]
    mpu.memory[labels["INCOMING_COL_IDX"]] = 0
    mpu.memory[labels["LEVEL_TAIL_COLS"]] = 1
    mpu.memory[labels["GAME_OVER_REASON"]] = 0

    # Running one more scroll step decrements level_tail_cols to 0 and starts bonus countdown
    run_subroutine(mpu, labels["SCROLL_PLAYFIELD_STEP"])

    # Step through bonus countdown until transition to game over
    while mpu.memory[labels["GAME_SUBSTATE"]] == labels["SUBSTATE_BONUS_COUNTDOWN"]:
        run_subroutine(mpu, labels["UPDATE_BONUS_COUNTDOWN"])

    reason_success = labels["REASON_SUCCESS"]
    assert reason_success == 4
    actual_reason = mpu.memory[labels["GAME_OVER_REASON"]]
    assert actual_reason == reason_success, f"GAME_OVER_REASON should be {reason_success} (SUCCESS), got {actual_reason}"


def test_dragon_respawn_restarts_level_from_beginning(project_root: Path, labels: Dict[str, int]):
    """Verify that when dragon dies, respawn_dragon restarts the current level from screen 0."""
    xex_path = project_root / "jabberwocky.xex"
    mpu = MPU()
    load_xex(xex_path, mpu.memory)

    mpu.memory[labels["CURRENT_LEVEL_IDX"]] = 1
    run_subroutine(mpu, labels["INIT_LEVEL_SCREENS"])

    # Simulate scrolled playfield deep into the level
    mpu.memory[labels["LEVEL_SCREEN_POS"]] = 2
    mpu.memory[labels["INCOMING_COL_IDX"]] = 25
    mpu.memory[labels["HSCROL_FINE"]] = 1
    mpu.memory[labels["SCROLL_SPEED"]] = 0x00
    mpu.memory[labels["SCROLL_SPEED"] + 1] = 0x03
    mpu.memory[labels["COUNTER_FULL"]] = 5

    # Overwrite VRAM with dirty bytes
    action_vram = labels["GAME_ACTION_VRAM"]
    stride = labels.get("ACTION_ROW_STRIDE", 96)
    for i in range(11 * stride):
        mpu.memory[action_vram + i] = 0xFF

    # Execute respawn_dragon
    run_subroutine(mpu, labels["RESPAWN_DRAGON"])

    # Verify that the level has been restarted from screen 0
    assert mpu.memory[labels["CURRENT_LEVEL_IDX"]] == 1
    assert mpu.memory[labels["LEVEL_SCREEN_POS"]] == 1
    assert mpu.memory[labels["INCOMING_COL_IDX"]] == 4
    assert mpu.memory[labels["LEVEL_TAIL_COLS"]] == 0
    assert mpu.memory[labels["HSCROL_FINE"]] == 3
    assert mpu.memory[labels["RING_COL_OFFSET"]] == 0

    # Scroll speed reset to base speed
    base_speed = labels["SCROLL_BASE_SPEED"]
    actual_speed = mpu.memory[labels["SCROLL_SPEED"]] | (mpu.memory[labels["SCROLL_SPEED"] + 1] << 8)
    assert actual_speed == base_speed

    # Energy bar refilled to 40
    assert mpu.memory[labels["COUNTER_FULL"]] == 40

    # Dragon restored to start position
    assert mpu.memory[labels["DRAGON_X"]] == labels["DRAGON_START_X"]
    assert mpu.memory[labels["DRAGON_Y"]] == labels["DRAGON_START_Y"]

    # Playfield reloaded with screen 0
    screen0_vram = labels["SCREEN_BUF_A_VRAM"]
    for r in range(11):
        for c in range(40):
            expected = mpu.memory[screen0_vram + r * 40 + c]
            actual = mpu.memory[action_vram + r * stride + 4 + c]
            assert actual == expected, f"Row {r} col {c} not reset to screen 0"


def test_advance_to_next_level_refills_energy_to_100_percent(project_root: Path, labels: Dict[str, int]):
    """Verify that advancing to the next level resets dragon energy to 100% (COUNTER_FULL=40, COUNTER_EIGHT=83)."""
    xex_path = project_root / "jabberwocky.xex"
    mpu = MPU()
    load_xex(xex_path, mpu.memory)

    mpu.memory[labels["CURRENT_LEVEL_IDX"]] = 0
    run_subroutine(mpu, labels["INIT_LEVEL_SCREENS"])

    # Deplete energy to partial state (10 chars left, last at 87)
    mpu.memory[labels["COUNTER_FULL"]] = 10
    mpu.memory[labels["COUNTER_EIGHT"]] = 87
    status_base = labels["GAME_STATUS_VRAM"]
    for i in range(40):
        mpu.memory[status_base + i] = 0

    # Put dragon at non-default Y and non-zero velocity
    mpu.memory[labels["DRAGON_Y"]] = 80
    mpu.memory[labels["DRAGON_VEL_HI"]] = 2

    # Fast-forward to end of Level 0
    mpu.memory[labels["LEVEL_SCREEN_POS"]] = mpu.memory[labels["LAB_TOTAL_SCREENS"]]
    mpu.memory[labels["INCOMING_COL_IDX"]] = 0
    mpu.memory[labels["LEVEL_TAIL_COLS"]] = 1
    mpu.memory[labels["GAME_OVER_REASON"]] = 0

    # Step finishes tail and starts bonus countdown
    run_subroutine(mpu, labels["SCROLL_PLAYFIELD_STEP"])
    assert mpu.memory[labels["GAME_SUBSTATE"]] == labels["SUBSTATE_BONUS_COUNTDOWN"]

    # Step through bonus countdown
    while mpu.memory[labels["GAME_SUBSTATE"]] == labels["SUBSTATE_BONUS_COUNTDOWN"]:
        run_subroutine(mpu, labels["UPDATE_BONUS_COUNTDOWN"])

    # Verify advanced to Level 1
    assert mpu.memory[labels["CURRENT_LEVEL_IDX"]] == 1

    # Verify 100% energy restored
    assert mpu.memory[labels["COUNTER_FULL"]] == 40
    assert mpu.memory[labels["COUNTER_EIGHT"]] == 83

    # Verify full bar rendered into GAME_STATUS_VRAM row 0: 39 chars (82) + 1 char (83)
    for c in range(39):
        assert mpu.memory[status_base + c] == 82, f"Col {c} should be full bar char 82"
    assert mpu.memory[status_base + 39] == 83, "Col 39 should be end bar char 83"

    # Verify dragon position and velocity restored to start defaults
    assert mpu.memory[labels["DRAGON_Y"]] == labels["DRAGON_START_Y"]
    assert mpu.memory[labels["DRAGON_VEL_HI"]] == 0

    # Verify PMG sprite buffer was cleared of old dragon position (Y=80)
    p0_base = labels["P0_ADDR"]
    for i in range(26):
        assert mpu.memory[p0_base + 80 + i] == 0, f"Line {80 + i} in P0_ADDR must be 0 (no ghost sprite)"

    # Verify bottom status bar overlay is preserved in P0..P3 and M
    bot_y = mpu.memory[labels["BOT_BAR_PMG_Y"]]
    for line in range(8):
        assert mpu.memory[p0_base + bot_y + line] == 0xFF, "Bottom status bar overlay must remain 0xFF in P0"
        assert mpu.memory[labels["P1_ADDR"] + bot_y + line] == 0xFF, "Bottom status bar overlay must remain 0xFF in P1"
        assert mpu.memory[labels["M_ADDR"] + bot_y + line] == 0xFF, "Bottom status bar overlay must remain 0xFF in M"


def test_clear_action_pmg_clears_ghost_dragon_across_whole_buffer(project_root: Path, labels: Dict[str, int]):
    """Verify that clear_action_pmg wipes entire P0..P3 and M buffers except 8-line bottom overlay."""
    xex_path = project_root / "jabberwocky.xex"
    mpu = MPU()
    load_xex(xex_path, mpu.memory)

    # Fill all PMG buffers with garbage non-zero values
    for addr_lbl in ["P0_ADDR", "P1_ADDR", "P2_ADDR", "P3_ADDR", "M_ADDR"]:
        base = labels[addr_lbl]
        for i in range(256):
            mpu.memory[base + i] = 0xAA

    run_subroutine(mpu, labels["CLEAR_ACTION_PMG"])

    bot_y = mpu.memory[labels["BOT_BAR_PMG_Y"]]
    for addr_lbl in ["P0_ADDR", "P1_ADDR", "P2_ADDR", "P3_ADDR", "M_ADDR"]:
        base = labels[addr_lbl]
        for i in range(256):
            if bot_y <= i < bot_y + 8:
                assert mpu.memory[base + i] == 0xFF, f"Line {i} in {addr_lbl} must be 0xFF (status overlay)"
            else:
                assert mpu.memory[base + i] == 0x00, f"Line {i} in {addr_lbl} must be 0x00 (cleared)"


def test_screen_transition_defers_bake_and_executes_in_idle_frame(project_root: Path, labels: Dict[str, int]):
    """Test that when a screen finishes streaming, bake_screen is deferred via bake_pending=1
    and only executed, strip by strip, when execute_pending_bake is called.
    """
    xex_path = project_root / "jabberwocky.xex"
    mpu = MPU()
    load_xex(xex_path, mpu.memory)

    mpu.memory[labels["CURRENT_LEVEL_IDX"]] = 1
    run_subroutine(mpu, labels["INIT_LEVEL_SCREENS"])

    # At level start, Screen 0 is left, Screen 1 is incoming. bake_pending should be 0.
    assert mpu.memory[labels["BAKE_PENDING"]] == 0

    # Advance to last column of Screen 1
    mpu.memory[labels["INCOMING_COL_IDX"]] = 39

    # Running coarse scroll step completes column 39 and triggers screen transition
    run_subroutine(mpu, labels["SCROLL_PLAYFIELD_STEP"])

    # Verify that screen transition happened
    assert mpu.memory[labels["INCOMING_COL_IDX"]] == 0
    assert mpu.memory[labels["LEVEL_SCREEN_POS"]] == 2

    # Verify that bake_pending is set to 1 (deferred bake request)
    assert mpu.memory[labels["BAKE_PENDING"]] == 1

    # Now simulate the following frames, each baking one strip of the screen
    for _ in range(40 // labels["BAKE_STRIP_COLS"]):
        assert mpu.memory[labels["BAKE_PENDING"]] != 0
        run_subroutine(mpu, labels["EXECUTE_PENDING_BAKE"])

    # Verify that bake_pending is cleared to 0
    assert mpu.memory[labels["BAKE_PENDING"]] == 0





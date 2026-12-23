#!/usr/bin/env python3
"""Labirynt Builder for Atari 8-bit Jabberwocky Project.

Compiles world/project.yaml and world/objects.yaml into MOS 6502 MADS assembly
data structures in gen/world_data.asm.
Pre-renders 440-byte screen tile buffers and builds Structure-of-Arrays (SoA)
tables for screens, labyrinths, and object properties.
"""

from __future__ import annotations

import argparse
from pathlib import Path
import sys
from typing import Iterator, List, Optional, Tuple, Dict

# Zapewnienie dostępu do pakietu labirynt_studio niezależnie od cwd
_root = Path(__file__).resolve().parent.parent
if str(_root) not in sys.path:
    sys.path.insert(0, str(_root))

from labirynt_studio.model.packing import SCREEN_WIDTH_CHARS, SCREEN_HEIGHT_CHARS
from labirynt_studio.io.enemies_loader import EnemiesLibrary
from labirynt_studio.io.objects_loader import ObjectsLibrary
from labirynt_studio.io.project_io import load_project_from_yaml
from labirynt_studio.model.models import ENEMY_SPEEDS, LABYRINTH_COLORS, EnemyAssignment, Labyrinth, ObjectDefinition, Project, Screen

SCREEN_VRAM_SIZE = SCREEN_WIDTH_CHARS * SCREEN_HEIGHT_CHARS  # 40 * 11 = 440 bytes
MAX_ENEMIES = 63  # 6 bits of the enemy byte


def _visible_tiles(screen: Screen, objects_lib: ObjectsLibrary) -> Iterator[Tuple[int, int, ObjectDefinition]]:
    """Yields (buffer offset, tile, object) in drawing order, exactly as bake_screen in scenes/game.asm:
    empty tiles are transparent and parts beyond the right or bottom edge are clipped.
    """
    for inst in screen.objects:
        obj_def = objects_lib.get_by_code(inst.code)
        if not obj_def:
            continue
        width = obj_def.size.width
        for idx, tile in enumerate(obj_def.tiles[:width * obj_def.size.height]):
            x = inst.x + idx % width
            y = inst.y + idx // width
            if tile & 0xFF and x < SCREEN_WIDTH_CHARS and y < SCREEN_HEIGHT_CHARS:
                yield y * SCREEN_WIDTH_CHARS + x, tile & 0xFF, obj_def


def bake_screen_vram(screen: Screen, objects_lib: ObjectsLibrary) -> bytearray:
    """Pre-renders a 440-byte VRAM character matrix for a given screen."""
    vram = bytearray(SCREEN_VRAM_SIZE)  # filled with 0 (empty background)
    for offset, tile, _ in _visible_tiles(screen, objects_lib):
        vram[offset] = tile
    return vram


def bake_screen_blocking(screen: Screen, objects_lib: ObjectsLibrary) -> bytearray:
    """Pre-renders a 440-byte collision matrix for a given screen.
    Solid tiles of objects with blocking: true have bit 0 ($01) set.
    Solid tiles of objects with interactive: true have bit 1 ($02) set.
    Solid tiles of objects with secret: true have bit 2 ($04) set.
    Empty/transparent tiles (tile == 0) and non-blocking/non-interactive/non-secret objects remain 0.
    """
    blocking = bytearray(SCREEN_VRAM_SIZE)
    for offset, _, obj_def in _visible_tiles(screen, objects_lib):
        flags = obj_def.flags
        blocking[offset] |= (0x01 if flags.blocking else 0) | \
                            (0x02 if flags.interactive else 0) | \
                            (0x04 if flags.secret else 0)
    return blocking


def format_vram_dta(vram: bytearray) -> List[str]:
    """Formats 440 bytes of VRAM into 11 lines of 40-byte MADS dta statements."""
    lines: List[str] = []
    for row in range(SCREEN_HEIGHT_CHARS):
        start = row * SCREEN_WIDTH_CHARS
        row_bytes = vram[start:start + SCREEN_WIDTH_CHARS]
        byte_strs = [f"${b:02X}" for b in row_bytes]
        lines.append("    dta " + ", ".join(byte_strs))
    return lines


def load_colors(colors_path: Optional[Path]) -> Dict[str, int]:
    """Loads Atari decimal color values from colors.yaml."""
    defaults: Dict[str, int] = {
        "BACKGROUND": 0,
        "PF0": 20,
        "PF1": 24,
        "PF2": 194,
        "PF3_INV": 130,
    }
    if not colors_path or not colors_path.exists():
        return defaults

    try:
        import yaml
        with open(colors_path, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f)
        if isinstance(data, dict):
            source = data.get("palette") if isinstance(data.get("palette"), dict) else data
            res: Dict[str, int] = {}
            for k, def_v in defaults.items():
                if k in source and isinstance(source[k], dict) and "atari" in source[k]:
                    res[k] = int(source[k]["atari"]) & 0xFF
                elif k in source and isinstance(source[k], int):
                    res[k] = int(source[k]) & 0xFF
                else:
                    res[k] = def_v
            return res
    except Exception:
        pass
    return defaults



POLISH_CHAR_MAP = {
    'ą': 64, 'ć': 65, 'ę': 66, 'ł': 67, 'ń': 68, 'ó': 69, 'ś': 70, 'ź': 71, 'ż': 72,
    'Ą': 73, 'Ć': 74, 'Ę': 75, 'Ł': 76, 'Ń': 77, 'Ó': 78, 'Ś': 79, 'Ź': 80, 'Ż': 81,
}


def format_mads_text_with_len(text: str) -> str:
    """Format string with length prefix and ANTIC display codes."""
    parts = [str(len(text))]
    cur_ascii: List[str] = []
    for ch in text:
        if ch in POLISH_CHAR_MAP:
            if cur_ascii:
                escaped = "".join(cur_ascii).replace("'", "''")
                parts.append(f"d'{escaped}'")
                cur_ascii = []
            parts.append(str(POLISH_CHAR_MAP[ch]))
        else:
            cur_ascii.append(ch)
    if cur_ascii:
        escaped = "".join(cur_ascii).replace("'", "''")
        parts.append(f"d'{escaped}'")
    return ", ".join(parts)


def enemy_code(lab: Labyrinth, assignment: Optional[EnemyAssignment], enemies_lib: EnemiesLibrary) -> int:
    """Byte of one labyrinth position read by engine/enemy.asm: 0 = none, else number from 1 * 4 + speed."""
    if assignment is None:
        return 0
    if assignment.enemy not in enemies_lib.names:
        raise ValueError(f"Labyrinth {lab.id} uses unknown enemy {assignment.enemy!r}")
    number = list(enemies_lib.names).index(assignment.enemy) + 1
    if number > MAX_ENEMIES:
        raise ValueError(f"Enemy {assignment.enemy!r} is number {number}, at most {MAX_ENEMIES} are supported")
    return number * 4 + ENEMY_SPEEDS.index(assignment.speed)


def generate_world_asm(
    project: Project,
    objects_lib: ObjectsLibrary,
    colors: Optional[Dict[str, int]] = None,
    enemies_lib: Optional[EnemiesLibrary] = None,
) -> str:
    """Generates complete MADS assembly code for world data."""
    enemies_lib = enemies_lib or EnemiesLibrary()
    if colors is None:
        colors = load_colors(Path("world/colors.yaml"))
    colors = {**load_colors(None), **colors}

    asm: List[str] = []

    asm.append("; ==============================================================================")
    asm.append("; AUTO-GENERATED WORLD DATA FOR JABBERWOCKY (Atari 8-bit)")
    asm.append("; Generated by scripts/labirynt_builder.py — DO NOT EDIT MANUALLY")
    asm.append("; ==============================================================================")
    asm.append("")

    # Action Playfield Palette from colors.yaml
    asm.append("; ------------------------------------------------------------------------------")
    asm.append("; ACTION PLAYFIELD PALETTE (compiled from world/project.yaml and world/colors.yaml)")
    asm.append("; ------------------------------------------------------------------------------")
    asm.append(f"world_color_bk      dta {colors['BACKGROUND']}")
    asm.append("; Per labyrinth: own color from project.yaml or the default from colors.yaml")
    for register in LABYRINTH_COLORS:
        values = [lab.colors.get(register, colors[register]) for lab in project.labyrinths] or [colors[register]]
        label = f"labyrinths_color_{register[:3].lower()}"
        asm.append(f"{label}   dta " + ", ".join(f"${value:02X}" for value in values))
    asm.append("")

    # Equates
    screens_count = len(project.screens)
    labs_count = len(project.labyrinths)
    asm.append(f"WORLD_SCREENS_COUNT     = {screens_count}")
    asm.append(f"WORLD_LABYRINTHS_COUNT  = {labs_count}")
    asm.append(f"WORLD_SCREEN_VRAM_SIZE  = {SCREEN_VRAM_SIZE}")
    asm.append("")

    # Map screen ID to index
    screen_id_to_idx: Dict[str, int] = {s.id: idx for idx, s in enumerate(project.screens)}

    # 1. Screen Object Lists
    asm.append("; ------------------------------------------------------------------------------")
    asm.append("; SCREEN OBJECT INSTANCE DATA")
    asm.append("; ------------------------------------------------------------------------------")
    for idx, screen in enumerate(project.screens):
        safe_id = screen.id.replace("-", "_").replace(" ", "_")

        asm.append(f"; --- Screen {idx}: {screen.id} ---")
        asm.append(f"screen_{safe_id}_obj_count")
        asm.append(f"    dta {len(screen.objects)}")

        asm.append(f"screen_{safe_id}_codes")
        if screen.objects:
            codes_str = ", ".join(f"${inst.code:02X}" for inst in screen.objects)
            asm.append(f"    dta {codes_str}")
        else:
            asm.append("    dta 0")

        asm.append(f"screen_{safe_id}_coords")
        if screen.objects:
            coords_str = ", ".join(f"${inst.packed_xy:02X}" for inst in screen.objects)
            asm.append(f"    dta {coords_str}")
        else:
            asm.append("    dta 0")
        asm.append("")

    # 2. Screens Index Tables (SoA)
    asm.append("; ------------------------------------------------------------------------------")
    asm.append("; SCREENS INDEX TABLES (Structure-of-Arrays)")
    asm.append("; ------------------------------------------------------------------------------")
    if project.screens:
        codes_labels = [f"screen_{s.id.replace('-', '_').replace(' ', '_')}_codes" for s in project.screens]
        coords_labels = [f"screen_{s.id.replace('-', '_').replace(' ', '_')}_coords" for s in project.screens]
        counts = [f"{len(s.objects)}" for s in project.screens]

        asm.append("screens_obj_count")
        asm.append("    dta " + ", ".join(counts))

        asm.append("screens_codes_lo")
        asm.append("    dta " + ", ".join(f"<{lbl}" for lbl in codes_labels))
        asm.append("screens_codes_hi")
        asm.append("    dta " + ", ".join(f">{lbl}" for lbl in codes_labels))

        asm.append("screens_coords_lo")
        asm.append("    dta " + ", ".join(f"<{lbl}" for lbl in coords_labels))
        asm.append("screens_coords_hi")
        asm.append("    dta " + ", ".join(f">{lbl}" for lbl in coords_labels))
    else:
        asm.append("screens_obj_count    dta 0")
        asm.append("screens_codes_lo     dta 0")
        asm.append("screens_codes_hi     dta 0")
        asm.append("screens_coords_lo    dta 0")
        asm.append("screens_coords_hi    dta 0")
    asm.append("")

    # 3. Labyrinths Data
    asm.append("; ------------------------------------------------------------------------------")
    asm.append("; LABYRINTH DATA & INDEX TABLES")
    asm.append("; ------------------------------------------------------------------------------")
    lab_screen_labels: List[str] = []
    lab_name_labels: List[str] = []
    lab_enemy_labels: List[str] = []
    lab_counts: List[str] = []

    for idx, lab in enumerate(project.labyrinths):
        safe_lab_id = lab.id.replace("-", "_").replace(" ", "_")
        lbl = f"lab_{safe_lab_id}_screens"
        name_lbl = f"lab_{safe_lab_id}_name"
        lab_screen_labels.append(lbl)
        lab_name_labels.append(name_lbl)
        lab_counts.append(str(len(lab.screens)))

        asm.append(f"; --- Labyrinth {idx}: {lab.id} ({lab.name}) ---")
        asm.append(f"{lbl}")
        if lab.screens:
            indices = [str(screen_id_to_idx.get(sid, 0)) for sid in lab.screens]
            asm.append("    dta " + ", ".join(indices))
        else:
            asm.append("    dta 0")
        enemies_lbl = f"lab_{safe_lab_id}_enemies"
        lab_enemy_labels.append(enemies_lbl)
        asm.append(enemies_lbl)
        codes = [enemy_code(lab, assignment, enemies_lib) for assignment in lab.enemies] or [0]
        asm.append("    dta " + ", ".join(f"${code:02X}" for code in codes))
        asm.append(f"{name_lbl}")
        asm.append(f"    dta {format_mads_text_with_len(lab.name)}")
        asm.append("")

    if project.labyrinths:
        asm.append("labyrinths_screen_count")
        asm.append("    dta " + ", ".join(lab_counts))
        asm.append("labyrinths_screens_lo")
        asm.append("    dta " + ", ".join(f"<{lbl}" for lbl in lab_screen_labels))
        asm.append("labyrinths_screens_hi")
        asm.append("    dta " + ", ".join(f">{lbl}" for lbl in lab_screen_labels))
        asm.append("; Per position: 0 = no enemy, else (enemy number from 1) * 4 + speed (0..2)")
        asm.append("labyrinths_enemies_lo")
        asm.append("    dta " + ", ".join(f"<{lbl}" for lbl in lab_enemy_labels))
        asm.append("labyrinths_enemies_hi")
        asm.append("    dta " + ", ".join(f">{lbl}" for lbl in lab_enemy_labels))
        asm.append("labyrinths_name_lo")
        asm.append("    dta " + ", ".join(f"<{lbl}" for lbl in lab_name_labels))
        asm.append("labyrinths_name_hi")
        asm.append("    dta " + ", ".join(f">{lbl}" for lbl in lab_name_labels))
    else:
        asm.append("labyrinths_screen_count dta 0")
        asm.append("labyrinths_screens_lo   dta 0")
        asm.append("labyrinths_screens_hi   dta 0")
        asm.append("labyrinths_enemies_lo   dta 0")
        asm.append("labyrinths_enemies_hi   dta 0")
        asm.append("labyrinths_name_lo      dta 0")
        asm.append("labyrinths_name_hi      dta 0")
    asm.append("")

    # 4. Object Metadata Tables (flags for collision/interaction)
    # Scan max code used or up to 256
    used_codes = {inst.code for s in project.screens for inst in s.objects}
    max_code = max(used_codes) if used_codes else 0
    table_size = max(256, max_code + 1)

    flags = []

    for code in range(table_size):
        obj = objects_lib.get_by_code(code)
        if obj:
            # Bit 0: blocking, Bit 1: interactive, Bit 2: secret
            # Bit 7: has_empty_tiles (contains at least one tile == 0)
            total_cells = obj.size.width * obj.size.height
            obj_tiles = obj.tiles[:total_cells] + [0] * max(0, total_cells - len(obj.tiles))
            has_empty = any(t == 0 for t in obj_tiles)
            fl_val = (1 if obj.flags.blocking else 0) | \
                     (2 if obj.flags.interactive else 0) | \
                     (4 if obj.flags.secret else 0) | \
                     (0x80 if has_empty else 0)
            flags.append(f"${fl_val:02X}")
        else:
            flags.append("$00")

    asm.append("; ------------------------------------------------------------------------------")
    asm.append("; OBJECT DEFINITIONS TABLE (indexed by code 0..255)")
    asm.append("; ------------------------------------------------------------------------------")
    asm.append("obj_type_flags")
    for i in range(0, table_size, 16):
        asm.append("    dta " + ", ".join(flags[i:i+16]))
    asm.append("")

    return "\n".join(asm)


def generate_obj_tiles_asm(objects_lib: ObjectsLibrary, table_size: int = 256) -> str:
    """Generates MADS assembly for object dimensions and tile data/pointers.
    Includes obj_type_width and obj_type_height tables (Structure-of-Arrays).
    Only objects with at least one tile == 0 need explicit tile data arrays.
    For objects without empty tiles, pointers point to a dummy $00 byte.
    """
    asm: List[str] = [
        "; ==============================================================================",
        "; WORLD_OBJ_TILES.ASM — Object tile tables and dimensions for engine",
        "; Generated automatically by scripts/labirynt_builder.py — DO NOT EDIT",
        "; ==============================================================================",
        "",
        "obj_code_dummy_tiles",
        "    dta $00",
        ""
    ]

    widths: List[str] = []
    heights: List[str] = []
    lo_ptrs: List[str] = []
    hi_ptrs: List[str] = []

    for code in range(table_size):
        obj = objects_lib.get_by_code(code)
        if obj:
            widths.append(f"${obj.size.width:02X}")
            heights.append(f"${obj.size.height:02X}")
            total_cells = obj.size.width * obj.size.height
            obj_tiles = obj.tiles[:total_cells] + [0] * max(0, total_cells - len(obj.tiles))
            lbl = f"obj_code_{code:02X}_tiles"
            t_bytes = [f"${(t & 0xFF):02X}" for t in obj_tiles]
            asm.append(f"{lbl}")
            asm.append("    dta " + ", ".join(t_bytes))
            lo_ptrs.append(f"<{lbl}")
            hi_ptrs.append(f">{lbl}")
        else:
            widths.append("$00")
            heights.append("$00")
            lo_ptrs.append("<obj_code_dummy_tiles")
            hi_ptrs.append(">obj_code_dummy_tiles")

    asm.append("")
    asm.append("; ------------------------------------------------------------------------------")
    asm.append("; OBJECT TILES POINTER TABLES (indexed by code 0..255)")
    asm.append("; ------------------------------------------------------------------------------")
    asm.append("obj_type_tiles_lo")
    for i in range(0, table_size, 16):
        asm.append("    dta " + ", ".join(lo_ptrs[i:i+16]))
    asm.append("")
    asm.append("obj_type_tiles_hi")
    for i in range(0, table_size, 16):
        asm.append("    dta " + ", ".join(hi_ptrs[i:i+16]))
    asm.append("")
    asm.append("; ------------------------------------------------------------------------------")
    asm.append("; OBJECT DIMENSIONS TABLES (indexed by code 0..255)")
    asm.append("; ------------------------------------------------------------------------------")
    asm.append("obj_type_width")
    for i in range(0, table_size, 16):
        asm.append("    dta " + ", ".join(widths[i:i+16]))
    asm.append("")
    asm.append("obj_type_height")
    for i in range(0, table_size, 16):
        asm.append("    dta " + ", ".join(heights[i:i+16]))
    asm.append("")

    return "\n".join(asm)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Labirynt Builder: Compile world/project.yaml into MADS assembly"
    )
    parser.add_argument(
        "--project",
        type=str,
        default="world/project.yaml",
        help="Path to project.yaml (default: world/project.yaml)"
    )
    parser.add_argument(
        "--objects",
        type=str,
        default="world/objects.yaml",
        help="Path to objects.yaml (default: world/objects.yaml)"
    )
    parser.add_argument(
        "--colors",
        type=str,
        default=None,
        help="Path to colors.yaml (default: from project.resources.colors or world/colors.yaml)"
    )
    parser.add_argument(
        "--enemies",
        type=str,
        default=None,
        help="Path to the enemy sprites (default: project.resources.enemies)"
    )
    parser.add_argument(
        "--output",
        type=str,
        default="gen/world_data.asm",
        help="Output ASM path (default: gen/world_data.asm)"
    )
    parser.add_argument(
        "--tiles-output",
        type=str,
        default=None,
        help="Path to world_obj_tiles.asm (default: [output_dir]/world_obj_tiles.asm)"
    )

    args = parser.parse_args()

    project_path = Path(args.project)
    objects_path = Path(args.objects)
    output_path = Path(args.output)
    tiles_output_path = Path(args.tiles_output) if args.tiles_output else (output_path.parent / "world_obj_tiles.asm")

    if not project_path.exists():
        print(f"Error: Project file not found: {project_path}", file=sys.stderr)
        return 1
    if not objects_path.exists():
        print(f"Error: Objects file not found: {objects_path}", file=sys.stderr)
        return 1

    print(f"Loading project from {project_path}...")
    project, err = load_project_from_yaml(project_path)
    if err or not project:
        print(f"Error loading project: {err}", file=sys.stderr)
        return 1

    colors_path = Path(args.colors) if args.colors else (project_path.parent / project.resources.colors if project.resources and project.resources.colors else Path("world/colors.yaml"))
    if not colors_path.exists():
        colors_path = Path("world/colors.yaml")

    print(f"Loading colors from {colors_path}...")
    colors = load_colors(colors_path)

    print(f"Loading objects from {objects_path}...")
    objects_lib = ObjectsLibrary()
    if not objects_lib.load(objects_path):
        print(f"Error loading objects from {objects_path}", file=sys.stderr)
        return 1

    print(f"Compiling {len(project.screens)} screens and {len(project.labyrinths)} labyrinths...")
    enemies_path = Path(args.enemies) if args.enemies else project_path.parent / project.resources.enemies
    enemies_lib = EnemiesLibrary()
    enemies_lib.load(enemies_path)
    try:
        asm_content = generate_world_asm(project, objects_lib, colors, enemies_lib)
    except ValueError as e:
        print(f"Error: {e} (enemies: {enemies_path})", file=sys.stderr)
        return 1

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(asm_content)
    print(f"Successfully generated {output_path} ({len(asm_content)} chars).")

    tiles_asm_content = generate_obj_tiles_asm(objects_lib)
    tiles_output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(tiles_output_path, "w", encoding="utf-8") as f:
        f.write(tiles_asm_content)
    print(f"Successfully generated {tiles_output_path} ({len(tiles_asm_content)} chars).")

    return 0


if __name__ == "__main__":
    sys.exit(main())


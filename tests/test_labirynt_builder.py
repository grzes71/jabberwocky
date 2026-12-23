import subprocess
import sys
from pathlib import Path

from labirynt_studio.model.models import Screen, ObjectInstance, ObjectDefinition, ObjectSize, ObjectFlags
from labirynt_studio.io.objects_loader import ObjectsLibrary
from scripts.labirynt_builder import bake_screen_vram, bake_screen_blocking, SCREEN_VRAM_SIZE


def test_bake_screen_vram_accuracy():
    """Weryfikuje precyzję nakładania kafli obiektów do 440-bajtowego bufora VRAM."""
    lib = ObjectsLibrary()
    # Obiekt 2x2 na kafelkach [51, 52, 83, 84]
    obj = ObjectDefinition(
        id="TEST_TREE",
        code=4,
        size=ObjectSize(width=2, height=2),
        flags=ObjectFlags(blocking=True),
        tiles=[51, 52, 83, 84]
    )
    lib.objects.append(obj)
    lib.by_code[4] = obj

    # Umieszczamy na x=4, y=2
    screen = Screen(id="SCR_TEST", objects=[ObjectInstance(code=4, x=4, y=2)])
    vram = bake_screen_vram(screen, lib)

    assert len(vram) == SCREEN_VRAM_SIZE
    # Wiersz 2, kolumny 4, 5 -> offset = 2*40 + 4 = 84, 85
    assert vram[2 * 40 + 4] == 51
    assert vram[2 * 40 + 5] == 52
    # Wiersz 3, kolumny 4, 5 -> offset = 3*40 + 4 = 124, 125
    assert vram[3 * 40 + 4] == 83
    assert vram[3 * 40 + 5] == 84

    # Dowolny inny punkt (np. 0, 0) ma być 0
    assert vram[0] == 0
    assert vram[40] == 0


def test_bake_screen_blocking_accuracy():
    """Weryfikuje, że w siatce blokowania tylko niezerowe kafle obiektów blocking=True dają 1."""
    lib = ObjectsLibrary()
    # Obiekt 2x2 z pustym kaflem (0) w lewym górnym rogu, blocking = True
    obj_blk = ObjectDefinition(
        id="BLOCKING_OBJ",
        code=10,
        size=ObjectSize(width=2, height=2),
        flags=ObjectFlags(blocking=True),
        tiles=[0, 52, 83, 84]
    )
    # Obiekt nieblokujący (np. decor/tło/krzak), blocking = False
    obj_decor = ObjectDefinition(
        id="DECOR_OBJ",
        code=20,
        size=ObjectSize(width=2, height=2),
        flags=ObjectFlags(blocking=False),
        tiles=[60, 61, 62, 63]
    )
    lib.objects.extend([obj_blk, obj_decor])
    lib.by_code[10] = obj_blk
    lib.by_code[20] = obj_decor

    screen = Screen(
        id="SCR_BLOCK_TEST",
        objects=[
            ObjectInstance(code=10, x=4, y=2),
            ObjectInstance(code=20, x=10, y=2),
        ]
    )
    blocking = bake_screen_blocking(screen, lib)

    assert len(blocking) == SCREEN_VRAM_SIZE
    # Obiekt blocking: kafelek (4, 2) to 0 -> NIE BLOKUJE!
    assert blocking[2 * 40 + 4] == 0
    # Kafelki (5, 2), (4, 3), (5, 3) to 52, 83, 84 != 0 -> BLOKUJĄ (1)
    assert blocking[2 * 40 + 5] == 1
    assert blocking[3 * 40 + 4] == 1
    assert blocking[3 * 40 + 5] == 1

    # Obiekt decor: wszystkie kafle mają być 0 pomimo niezerowych kodów kafli
    assert blocking[2 * 40 + 10] == 0
    assert blocking[2 * 40 + 11] == 0
    assert blocking[3 * 40 + 10] == 0
    assert blocking[3 * 40 + 11] == 0


def test_labirynt_builder_cli(tmp_path):
    """Test wywołania skryptu przez CLI z parametrami."""
    out_asm = tmp_path / "test_world.asm"
    cmd = [
        sys.executable,
        "scripts/labirynt_builder.py",
        "--project", "world/project.yaml",
        "--objects", "world/objects.yaml",
        "--output", str(out_asm)
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    assert res.returncode == 0
    assert "Successfully generated" in res.stdout
    assert out_asm.exists()

    content = out_asm.read_text(encoding="utf-8")
    from labirynt_studio.io.project_io import load_project_from_yaml
    proj, _ = load_project_from_yaml(Path("world/project.yaml"))
    assert f"WORLD_SCREENS_COUNT     = {len(proj.screens)}" in content
    assert f"WORLD_LABYRINTHS_COUNT  = {len(proj.labyrinths)}" in content
    assert "screen_FOREST_01_codes" in content
    assert "screen_FOREST_01_coords" in content
    assert "screen_FOREST_01_obj_count" in content
    assert "screens_codes_lo" in content
    assert "screens_codes_hi" in content
    assert "screens_coords_lo" in content
    assert "screens_coords_hi" in content
    assert "screens_obj_count" in content
    assert "labyrinths_screens_lo" in content
    assert "labyrinths_name_lo" in content
    assert "labyrinths_name_hi" in content
    assert "lab_LEVEL_01_name" in content
    assert "world_color_bk      dta 0" in content
    for label in ("pf0", "pf1", "pf2", "pf3"):
        assert f"labyrinths_color_{label}" in content


def test_missing_files_error_handling(tmp_path):
    """Test bezpiecznego wyjścia z kodem 1 przy braku plików."""
    cmd = [
        sys.executable,
        "scripts/labirynt_builder.py",
        "--project", "non_existent_project.yaml",
        "--output", str(tmp_path / "out.asm")
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    assert res.returncode == 1
    assert "Error: Project file not found" in res.stderr


def test_custom_colors_cli(tmp_path):
    """Weryfikuje poprawne kompilowanie niestandardowych kolorów z colors.yaml."""
    colors_file = tmp_path / "custom_colors.yaml"
    colors_file.write_text("""BACKGROUND:
  atari: 14
  rgb: [0, 0, 0]
PF0:
  atari: 45
  rgb: [100, 100, 100]
PF1:
  atari: 78
  rgb: [200, 200, 200]
PF2:
  atari: 155
  rgb: [50, 150, 50]
PF3_INV:
  atari: 210
  rgb: [10, 20, 200]
""", encoding="utf-8")

    project_file = tmp_path / "project.yaml"
    project_file.write_text("labyrinths:\n- id: L1\n  screens: []\n", encoding="utf-8")
    out_asm = tmp_path / "world_with_colors.asm"
    cmd = [
        sys.executable,
        "scripts/labirynt_builder.py",
        "--project", str(project_file),
        "--objects", "world/objects.yaml",
        "--colors", str(colors_file),
        "--output", str(out_asm)
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    assert res.returncode == 0
    assert out_asm.exists()

    content = out_asm.read_text(encoding="utf-8")
    assert "world_color_bk      dta 14" in content
    assert "labyrinths_color_pf0   dta $2D" in content
    assert "labyrinths_color_pf1   dta $4E" in content
    assert "labyrinths_color_pf2   dta $9B" in content
    assert "labyrinths_color_pf3   dta $D2" in content


def test_empty_tiles_are_transparent_and_clipped_rows_stay_aligned():
    """Puste kafle nie zasłaniają obiektów pod spodem, a obcięcie prawej krawędzi nie przesuwa wierszy."""
    lib = ObjectsLibrary()
    for code, tiles in ((4, [51, 52, 83, 84]), (5, [0, 60, 61, 0])):
        lib.by_code[code] = ObjectDefinition(
            id=f"TEST_{code}", code=code, size=ObjectSize(width=2, height=2),
            flags=ObjectFlags(blocking=True), tiles=tiles)

    overlapping = Screen(id="OVERLAP", objects=[ObjectInstance(code=4, x=4, y=2), ObjectInstance(code=5, x=4, y=2)])
    vram = bake_screen_vram(overlapping, lib)
    assert [vram[84], vram[85], vram[124], vram[125]] == [51, 60, 61, 84]

    clipped = Screen(id="CLIPPED", objects=[ObjectInstance(code=4, x=39, y=2)])
    vram = bake_screen_vram(clipped, lib)
    assert [vram[2 * 40 + 39], vram[3 * 40 + 39]] == [51, 83]
    blocking = bake_screen_blocking(clipped, lib)
    assert [i for i, flag in enumerate(blocking) if flag] == [2 * 40 + 39, 3 * 40 + 39]

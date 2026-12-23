"""Playfield colours of each labyrinth: project file, Labirynt Studio, compiled data and the game."""

from __future__ import annotations

import re
import sys
from pathlib import Path
from typing import Dict, List

import pytest
import yaml
from PySide6.QtWidgets import QApplication

from flight_sim import load_xex, parse_labels
from labirynt_studio.io.objects_loader import ObjectsLibrary
from labirynt_studio.io.project_io import load_project_from_yaml, save_project_to_yaml
from labirynt_studio.model.models import (
    LABYRINTH_COLORS, Labyrinth, ObjectDefinition, ObjectFlags, ObjectInstance, ObjectSize, Project, Screen)
from labirynt_studio.rendering.charset import Charset
from labirynt_studio.rendering.palette import AtariPalette
from labirynt_studio.ui import labyrinths_widget
from labirynt_studio.ui.main_window import MainWindow
from scripts.labirynt_builder import generate_world_asm
from sprite_studio.atari_colors import ATARI_PALETTE_RGB
from test_scrolling import run_subroutine
from py65.devices.mpu6502 import MPU

ROOT = Path(__file__).resolve().parent.parent
DEFAULTS = {"BACKGROUND": 0, "PF0": 0x14, "PF1": 0x18, "PF2": 0xC2, "PF3_INV": 0x82}
OWN = {"PF0": 0x34, "PF1": 0x5A, "PF2": 0x76, "PF3_INV": 0xE8}


@pytest.fixture(scope="module")
def qapp() -> QApplication:
    return QApplication.instance() or QApplication(sys.argv)


@pytest.fixture
def project() -> Project:
    return Project(
        screens=[Screen(id="A", objects=[ObjectInstance(code=1, x=0, y=0)])],
        labyrinths=[Labyrinth(id="L1", screens=["A"]),
                    Labyrinth(id="L2", screens=["A"], colors=dict(OWN)),
                    Labyrinth(id="L3", screens=["A"], colors={"PF2": 0x46})])


@pytest.fixture
def window(qapp: QApplication, project: Project, tmp_path: Path) -> MainWindow:
    colors = tmp_path / "colors.yaml"
    colors.write_text(yaml.safe_dump(
        {register: {"rgb": [1, 2, 3], "atari": value} for register, value in DEFAULTS.items()}), encoding="utf-8")
    project.resources.objects = str(ROOT / "world" / "objects.yaml")
    project.resources.colors = str(colors)
    project.resources.charset = str(ROOT / "fonts" / "game.fnt")
    project.resources.enemies = str(ROOT / "sprites" / "enemies-2bit.sprite.json")
    path = tmp_path / "project.yaml"
    assert save_project_to_yaml(project, path) == (True, None)
    return MainWindow(project_path=str(path))


def shown(window: MainWindow) -> List[tuple]:
    return [window.palette.get_rgb(index) for index in range(1, 5)]


def rgb(colors: Dict[str, int]) -> List[tuple]:
    return [ATARI_PALETTE_RGB[colors[register]] for register in LABYRINTH_COLORS]


# --- Project file -------------------------------------------------------------

def test_saved_and_loaded(project: Project, tmp_path: Path) -> None:
    path = tmp_path / "project.yaml"
    assert save_project_to_yaml(project, path) == (True, None)
    first, second, third = yaml.safe_load(path.read_text(encoding="utf-8"))["labyrinths"]
    assert "colors" not in first
    assert (second["colors"], third["colors"]) == (OWN, {"PF2": 0x46})
    loaded, error = load_project_from_yaml(path)
    assert error is None
    assert [lab.colors for lab in loaded.labyrinths] == [{}, OWN, {"PF2": 0x46}]


@pytest.mark.parametrize("colors", [{"BACKGROUND": 4}, {"PF9": 4}, {"PF0": 256}, {"PF0": -2}, {"PF0": "red"}])
def test_wrong_colors_are_reported(colors: dict, tmp_path: Path) -> None:
    path = tmp_path / "project.yaml"
    path.write_text(yaml.safe_dump({"labyrinths": [{"id": "L1", "screens": [], "colors": colors}]}), encoding="utf-8")
    loaded, error = load_project_from_yaml(path)
    assert loaded is None
    assert "L1" in error


# --- Labirynt Studio ----------------------------------------------------------

def test_selecting_a_labyrinth_shows_its_colors(window: MainWindow) -> None:
    widget = window.labyrinths_widget
    background = window.palette.get_rgb(0)
    assert shown(window) == rgb(DEFAULTS)
    widget.lab_list.setCurrentRow(1)
    assert shown(window) == rgb(OWN)
    assert [button.text() for button in widget.color_buttons.values()] == [f"${OWN[r]:02X}" for r in LABYRINTH_COLORS]
    widget.lab_list.setCurrentRow(2)
    assert shown(window) == rgb({**DEFAULTS, "PF2": 0x46})
    assert window.palette.get_rgb(0) == background
    assert not window.is_dirty


def test_objects_keep_their_selection_when_colors_change(window: MainWindow) -> None:
    objects = window.palette_widget.list_widget
    objects.setCurrentRow(2)
    before = objects.currentItem().icon().pixmap(32, 32).toImage()
    window.labyrinths_widget.lab_list.setCurrentRow(1)
    assert objects.currentRow() == 2
    assert window.canvas.active_object_code == window.palette_widget.selected_code
    assert objects.currentItem().icon().pixmap(32, 32).toImage() != before


def test_picking_and_resetting_a_color(window: MainWindow, monkeypatch) -> None:
    widget = window.labyrinths_widget
    asked = []

    def pick(initial_color, parent, title):
        asked.append(initial_color)
        return 0x9B, True

    monkeypatch.setattr(labyrinths_widget.AtariColorDialog, "get_color", pick)
    assert not widget.btn_reset_colors.isEnabled()
    widget.color_buttons["PF1"].click()
    assert asked == [DEFAULTS["PF1"]]
    assert window.project.labyrinths[0].colors == {"PF1": 0x9A}, "GTIA ignores bit 0"
    assert shown(window) == rgb({**DEFAULTS, "PF1": 0x9A})
    assert window.is_dirty
    assert window.project.labyrinths[1].colors == OWN

    widget.btn_reset_colors.click()
    assert window.project.labyrinths[0].colors == {}
    assert shown(window) == rgb(DEFAULTS)


def test_cancelled_picker_changes_nothing(window: MainWindow, monkeypatch) -> None:
    monkeypatch.setattr(labyrinths_widget.AtariColorDialog, "get_color", lambda initial_color, **_: (0x9A, False))
    window.labyrinths_widget.color_buttons["PF1"].click()
    assert window.project.labyrinths[0].colors == {}
    assert not window.is_dirty


def test_colors_are_disabled_without_a_labyrinth(window: MainWindow) -> None:
    window.project.labyrinths.clear()
    window.labyrinths_widget.refresh()
    assert not any(button.isEnabled() for button in window.labyrinths_widget.color_buttons.values())
    assert shown(window) == rgb(DEFAULTS)


# --- Compiled data ------------------------------------------------------------

def test_compiled_color_tables(project: Project) -> None:
    asm = generate_world_asm(project, ObjectsLibrary(), dict(DEFAULTS))
    for register, label in zip(LABYRINTH_COLORS, ("pf0", "pf1", "pf2", "pf3")):
        row = re.search(rf"^labyrinths_color_{label}\s+dta (.*)$", asm, re.MULTILINE).group(1)
        expected = [DEFAULTS[register], OWN[register], 0x46 if register == "PF2" else DEFAULTS[register]]
        assert row == ", ".join(f"${value:02X}" for value in expected)


# --- Game ---------------------------------------------------------------------

REGISTERS = (("PF0", "PAL_ACTION_PF0"), ("PF1", "PAL_ACTION_PF1"), ("PF2", "PAL_ACTION_PF2"),
             ("PF3", "PAL_ACTION_BREATH"))


@pytest.fixture(scope="module")
def labels() -> Dict[str, int]:
    return parse_labels(ROOT / "gen" / "jabberwocky.lab")


@pytest.fixture
def mpu(labels: Dict[str, int]) -> MPU:
    """The built game with a different made-up colour in every table entry."""
    mpu = MPU()
    mpu.memory[:] = load_xex(ROOT / "jabberwocky.xex")
    mpu.memory[labels["SETVBV"]] = 0x60
    for offset, (name, _) in enumerate(REGISTERS):
        for level in range(labels["WORLD_LABYRINTHS_COUNT"]):
            mpu.memory[labels[f"LABYRINTHS_COLOR_{name}"] + level] = level * 16 + offset * 2 + 2
    return mpu


def check_colors(mpu: MPU, labels: Dict[str, int], level: int, displayed: bool = True) -> None:
    for offset, (name, cell) in enumerate(REGISTERS):
        expected = level * 16 + offset * 2 + 2
        assert mpu.memory[labels[cell]] == expected, f"level {level} {name}"
        if not displayed:
            continue
        assert mpu.memory[labels["COLOR0"] + offset] == expected, f"level {level} {name} shadow"
        assert mpu.memory[labels["COL" + name]] == expected, f"level {level} {name} register"
    assert mpu.memory[labels["PAL_ACTION_BK"]] == mpu.memory[labels["WORLD_COLOR_BK"]]


def test_every_level_flies_in_its_own_colors(mpu: MPU, labels: Dict[str, int]) -> None:
    for level in range(labels["WORLD_LABYRINTHS_COUNT"]):
        mpu.memory[labels["CURRENT_LEVEL_IDX"]] = level
        run_subroutine(mpu, labels["START_ACTION_FLIGHT"])
        check_colors(mpu, labels, level)


def test_new_game_starts_in_the_colors_of_the_first_level(mpu: MPU, labels: Dict[str, int]) -> None:
    mpu.memory[labels["CURRENT_LEVEL_IDX"]] = labels["WORLD_LABYRINTHS_COUNT"]
    run_subroutine(mpu, labels["GAME_INIT"], max_steps=2_000_000)
    check_colors(mpu, labels, 0, displayed=False)      # The level name screen comes first

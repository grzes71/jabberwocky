"""Enemies assigned to the screens of a labyrinth in Labirynt Studio."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest
import yaml
from PySide6.QtWidgets import QApplication

from labirynt_studio.io.enemies_loader import EnemiesLibrary
from labirynt_studio.io.objects_loader import ObjectsLibrary
from labirynt_studio.io.project_io import load_project_from_yaml, save_project_to_yaml
from labirynt_studio.model.models import EnemyAssignment, Labyrinth, Project, Screen
from labirynt_studio.ui.labyrinths_widget import LabyrinthsWidget
from labirynt_studio.validation.validator import ProjectValidator

BIRD = EnemyAssignment(enemy=1, speed="fast")
OWL = EnemyAssignment(enemy="OWL", speed="slow")


@pytest.fixture(scope="module")
def qapp():
    return QApplication.instance() or QApplication(sys.argv)


@pytest.fixture
def library(tmp_path: Path) -> EnemiesLibrary:
    path = tmp_path / "enemies.sprite.json"
    path.write_text(json.dumps({"version": 1, "sprites": [
        {"id": 1, "description": "jubjub"}, {"id": "OWL", "description": ""}]}), encoding="utf-8")
    enemies = EnemiesLibrary()
    assert enemies.load(path)
    return enemies


@pytest.fixture
def project() -> Project:
    """The same screen is used twice, so the enemy has to belong to the position."""
    return Project(
        screens=[Screen(id="A"), Screen(id="B")],
        labyrinths=[Labyrinth(id="L1", screens=["A", "B", "A"], enemies=[BIRD, None, OWL]),
                    Labyrinth(id="L2", screens=["A"])])


def test_library_names(library: EnemiesLibrary) -> None:
    assert library.names == {1: "jubjub", "OWL": "OWL"}


def test_library_forgets_enemies_when_the_file_is_missing(library: EnemiesLibrary, tmp_path: Path) -> None:
    assert not library.load(tmp_path / "missing.json")
    assert library.names == {}


def test_enemies_follow_their_screens(project: Project) -> None:
    lab = project.labyrinths[0]
    lab.swap_screens(0, 1)
    assert (lab.screens, lab.enemies) == (["B", "A", "A"], [None, BIRD, OWL])
    lab.remove_screen_at(1)
    assert (lab.screens, lab.enemies) == (["B", "A"], [None, OWL])
    lab.add_screen("B")
    assert (lab.screens, lab.enemies) == (["B", "A", "B"], [None, OWL, None])


def test_deleting_a_screen_removes_its_enemies(project: Project) -> None:
    project.labyrinths[0].set_enemy(1, BIRD)
    project.remove_screen("A")
    assert (project.labyrinths[0].screens, project.labyrinths[0].enemies) == (["B"], [BIRD])


def test_saved_and_loaded(project: Project, tmp_path: Path) -> None:
    path = tmp_path / "project.yaml"
    assert save_project_to_yaml(project, path) == (True, None)
    first, second = yaml.safe_load(path.read_text(encoding="utf-8"))["labyrinths"]
    assert first["screens"] == ["A", "B", "A"], "Other tools read a plain list of screen IDs"
    assert first["enemies"] == [{"position": 1, "enemy": 1, "speed": "fast"},
                                {"position": 3, "enemy": "OWL", "speed": "slow"}]
    assert "enemies" not in second
    loaded, error = load_project_from_yaml(path)
    assert error is None
    assert [lab.enemies for lab in loaded.labyrinths] == [[BIRD, None, OWL], [None]]
    assert loaded.resources.enemies == project.resources.enemies


@pytest.mark.parametrize("entries", [
    [{"position": 3, "enemy": 1, "speed": "fast"}],
    [{"position": 0, "enemy": 1, "speed": "fast"}],
    [{"position": 1, "enemy": 1, "speed": "warp"}],
    [{"position": 1, "enemy": 1, "speed": "fast"}, {"position": 1, "enemy": 1, "speed": "slow"}],
])
def test_wrong_entries_are_reported(entries, tmp_path: Path) -> None:
    path = tmp_path / "project.yaml"
    path.write_text(yaml.dump({"labyrinths": [{"id": "L1", "screens": ["A", "B"], "enemies": entries}]}),
                    encoding="utf-8")
    project, error = load_project_from_yaml(path)
    assert project is None
    assert "L1" in error


def test_unknown_enemy_is_an_error(project: Project, library: EnemiesLibrary) -> None:
    validator = ProjectValidator(ObjectsLibrary(), library)
    assert validator.validate_project(project) == []
    project.labyrinths[0].set_enemy(1, EnemyAssignment(enemy=9))
    issues = validator.validate_project(project)
    assert [issue.severity for issue in issues] == ["ERROR"]
    assert "'9'" in issues[0].message and "L1" in issues[0].message


@pytest.fixture
def widget(qapp, project: Project, library: EnemiesLibrary) -> LabyrinthsWidget:
    widget = LabyrinthsWidget(project, library)
    widget.changes = []
    widget.labyrinths_changed.connect(lambda: widget.changes.append(True))
    return widget


def labels(widget: LabyrinthsWidget) -> list:
    return [widget.screen_list.item(i).text() for i in range(widget.screen_list.count())]


def choose(combo, value) -> None:
    index = combo.findData(value)
    assert index >= 0
    combo.setCurrentIndex(index)


def test_list_shows_enemies(widget: LabyrinthsWidget) -> None:
    assert labels(widget) == ["A — jubjub, szybko", "B", "A — OWL, wolno"]


def test_controls_need_a_selected_screen(widget: LabyrinthsWidget) -> None:
    assert not widget.enemy_combo.isEnabled()
    assert not widget.speed_combo.isEnabled()
    widget.screen_list.setCurrentRow(1)
    assert widget.enemy_combo.isEnabled()
    assert not widget.speed_combo.isEnabled(), "No enemy, no speed"
    widget.screen_list.setCurrentRow(2)
    assert (widget.enemy_combo.currentData(), widget.speed_combo.currentData()) == ("OWL", "slow")
    assert widget.changes == [], "Selecting a screen is not an edit"


def test_choosing_enemy_and_speed(widget: LabyrinthsWidget, project: Project) -> None:
    widget.screen_list.setCurrentRow(1)
    choose(widget.enemy_combo, 1)
    assert project.labyrinths[0].enemies[1] == EnemyAssignment(enemy=1, speed="medium")
    choose(widget.speed_combo, "slow")
    assert project.labyrinths[0].enemies[1] == EnemyAssignment(enemy=1, speed="slow")
    assert labels(widget)[1] == "B — jubjub, wolno"
    choose(widget.enemy_combo, None)
    assert project.labyrinths[0].enemies == [BIRD, None, OWL]
    assert labels(widget)[1] == "B"
    assert widget.screen_list.currentRow() == 1
    assert len(widget.changes) == 3


def test_moving_a_screen_moves_its_enemy(widget: LabyrinthsWidget, project: Project) -> None:
    widget.screen_list.setCurrentRow(0)
    widget._move_screen_down()
    assert project.labyrinths[0].enemies == [None, BIRD, OWL]
    assert widget.enemy_combo.currentData() == 1


def test_enemy_missing_from_the_file_is_kept(widget: LabyrinthsWidget, project: Project, library: EnemiesLibrary) -> None:
    lost = EnemyAssignment(enemy=9, speed="fast")
    project.labyrinths[0].set_enemy(1, lost)
    widget.refresh()
    widget.screen_list.setCurrentRow(1)
    assert widget.enemy_combo.currentData() == 9
    choose(widget.speed_combo, "slow")
    assert project.labyrinths[0].enemies[1] == EnemyAssignment(enemy=9, speed="slow")


def test_switching_labyrinths_clears_the_controls(widget: LabyrinthsWidget) -> None:
    widget.screen_list.setCurrentRow(0)
    widget.lab_list.setCurrentRow(1)
    assert not widget.enemy_combo.isEnabled()
    assert widget.enemy_combo.currentData() is None
    assert widget.changes == []


def test_main_window_keeps_lists_in_step_and_reopens_enemies(qapp, project: Project, tmp_path: Path) -> None:
    from labirynt_studio.ui.main_window import MainWindow

    root = Path(__file__).resolve().parent.parent
    project.resources.objects = str(root / "world" / "objects.yaml")
    project.resources.colors = str(root / "world" / "colors.yaml")
    project.resources.charset = str(root / "fonts" / "game.fnt")
    sprites = tmp_path / "birds.json"
    sprites.write_text(json.dumps({"sprites": [{"id": 1, "description": "jubjub"}]}), encoding="utf-8")
    project.resources.enemies = str(sprites)
    path = tmp_path / "project.yaml"
    save_project_to_yaml(project, path)

    window = MainWindow(project_path=str(path))
    widget = window.labyrinths_widget
    assert not window.is_dirty
    assert labels(widget)[0] == "A — jubjub, szybko"
    assert any("'OWL'" in issue.message for issue in window.validator.validate_project(window.project))

    window.project.remove_screen("A")
    window.screens_widget.screens_changed.emit()
    assert labels(widget) == ["B"], "A deleted screen must leave the labyrinth list too"

    widget.screen_list.setCurrentRow(0)
    choose(widget.enemy_combo, 1)
    assert window.is_dirty
    window._action_save_project()
    reopened = MainWindow(project_path=str(path))
    assert labels(reopened.labyrinths_widget) == ["B — jubjub, średnio"]

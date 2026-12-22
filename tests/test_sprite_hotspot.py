"""Hot spots: one optional marked pixel per animation frame."""

from __future__ import annotations

import json
from pathlib import Path
import sys

import pytest
from PySide6.QtCore import QEvent, QPoint, QPointF, Qt
from PySide6.QtGui import QMouseEvent
from PySide6.QtWidgets import QApplication, QMessageBox

from sprite_studio.io import load_project, save_project
from sprite_studio.main import MainWindow
from sprite_studio.models import Frame, Project, Sprite
from sprite_studio.validation import validate_project


def make_project(*hotspots, height: int = 4) -> Project:
    frames = [Frame(pixels=["00000000"] * height, hotspot=h) for h in hotspots]
    return Project(sprites=[Sprite(height=height, frames=frames)])


@pytest.fixture(scope="module")
def qapp():
    return QApplication.instance() or QApplication(sys.argv)


@pytest.fixture
def window(qapp) -> MainWindow:
    win = MainWindow()
    win.project = make_project((2, 1), None)
    win._refresh_all()
    win._on_sprite_selected(win.project.sprites[0])
    return win


def click(win: MainWindow, x: int, y: int, button=Qt.LeftButton) -> None:
    canvas = win.pixel_editor.canvas
    pos = QPointF(QPoint(x * canvas.zoom + 1, y * canvas.zoom + 1))
    canvas.mousePressEvent(QMouseEvent(QEvent.MouseButtonPress, pos, pos, button, button, Qt.NoModifier))
    canvas.mouseReleaseEvent(QMouseEvent(QEvent.MouseButtonRelease, pos, pos, button, Qt.NoButton, Qt.NoModifier))


def test_hotspots_survive_save_and_load(tmp_path: Path) -> None:
    path = tmp_path / "s.sprite.json"
    assert save_project(path, make_project((7, 3), None))
    frames = json.loads(path.read_text(encoding="utf-8"))["sprites"][0]["frames"]
    assert frames[0]["hotspot"] == {"x": 7, "y": 3}
    assert "hotspot" not in frames[1], "Files without hot spots keep their format"
    assert [f.hotspot for f in load_project(path).sprites[0].frames] == [(7, 3), None]


@pytest.mark.parametrize("hotspot,valid", [((0, 0), True), ((7, 3), True), ((8, 0), False), ((0, 4), False), ((-1, 0), False)])
def test_validation_keeps_hotspot_inside_the_frame(hotspot, valid) -> None:
    errors = validate_project(make_project(hotspot))
    assert any("invalid_hotspot" in e for e in errors) != valid


def test_click_sets_and_right_click_clears_with_undo(window: MainWindow) -> None:
    frame = window.current_sprite.frames[0]
    window.pixel_editor.btn_hotspot.click()
    click(window, 7, 3)
    assert frame.hotspot == (7, 3)
    assert frame.pixels == ["00000000"] * 4, "Marking must not draw"
    click(window, 0, 0, Qt.RightButton)
    assert frame.hotspot is None
    window._undo()
    assert frame.hotspot == (7, 3)
    window._undo()
    assert frame.hotspot == (2, 1)


def test_hotspot_mode_stays_on_between_frames_until_a_pen_is_chosen(window: MainWindow) -> None:
    editor = window.pixel_editor
    editor.btn_hotspot.click()
    window._on_frame_selected(1)
    click(window, 5, 2)
    assert window.current_sprite.frames[1].hotspot == (5, 2)
    editor.palette_bar._buttons[1].click()
    assert not editor.btn_hotspot.isChecked()
    click(window, 0, 0)
    assert window.current_sprite.frames[1].pixels[0] == "10000000"
    assert window.current_sprite.frames[1].hotspot == (5, 2)


def test_editor_and_timeline_show_which_frames_have_a_hotspot(window: MainWindow) -> None:
    items = window.timeline.list_widget
    assert "2, 1" in window.pixel_editor.lbl_hotspot.text()
    assert items.item(0).text() != "Frame 0" and items.item(1).text() == "Frame 1"
    window._on_frame_selected(1)
    assert "none" in window.pixel_editor.lbl_hotspot.text()


def test_marker_is_drawn_over_the_marked_pixel(window: MainWindow) -> None:
    canvas = window.pixel_editor.canvas
    marked = canvas.grab().toImage()
    window.current_sprite.frames[0].hotspot = None
    window._refresh_frame()
    plain = canvas.grab().toImage()
    zoom = canvas.zoom
    changed = {(x // zoom, y // zoom) for x in range(8 * zoom) for y in range(4 * zoom)
               if marked.pixel(x, y) != plain.pixel(x, y)}
    assert changed == {(2, 1)}


@pytest.mark.parametrize("operation,expected", [
    (lambda w: w._on_mirror_h_frame(0), (5, 1)),
    (lambda w: w._on_mirror_v_frame(0), (2, 2)),
    (lambda w: w._on_shift_frame("right"), (3, 1)),
    (lambda w: w._on_shift_frame("up"), (2, 0)),
    (lambda w: w._on_prop_height(6), (2, 1)),
    (lambda w: w._on_prop_height(1), None),
])
def test_frame_operations_move_the_hotspot_with_the_picture(window: MainWindow, operation, expected) -> None:
    operation(window)
    assert window.current_sprite.frames[0].hotspot == expected
    window._undo()
    assert window.current_sprite.frames[0].hotspot == (2, 1)


def test_shift_keeps_the_hotspot_inside_the_frame(window: MainWindow) -> None:
    for _ in range(5):
        window._on_shift_frame("left")
    assert window.current_sprite.frames[0].hotspot == (0, 1)


def test_combine_and_split_keep_hotspots(window: MainWindow) -> None:
    first = [Frame(["00000000"], (1, 0)), Frame(["00000000"])]
    second = [Frame(["00000000"], (6, 0)), Frame(["00000000"], (4, 0))]
    assert [f.hotspot for f in Sprite.combine_layer_frames(first, second)] == [(1, 0), (4, 0)]

    window.current_sprite.color_mode = 4
    window.action_split_sprite()
    for part in window.project.sprites[1:]:
        assert [f.hotspot for f in part.frames] == [(2, 1), None]


def test_colour_mode_change_keeps_hotspots(window: MainWindow, monkeypatch) -> None:
    sprite = window.current_sprite
    sprite.color_mode = 4
    sprite.frames[0].pixels[0] = "00000003"
    monkeypatch.setattr("sprite_studio.main.QMessageBox.question",
                        lambda *a, **k: QMessageBox.Yes)
    window._on_prop_color_mode(2)
    assert sprite.frames[0].hotspot == (2, 1)

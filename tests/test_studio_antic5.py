"""Labirynt Studio shows the screens in the proportions of ANTIC mode 5, like the game."""

from __future__ import annotations

from pathlib import Path

import pytest
from PySide6.QtCore import QPointF
from PySide6.QtWidgets import QApplication

from labirynt_studio.model.models import ObjectDefinition, ObjectSize
from labirynt_studio.rendering.charset import Charset
from labirynt_studio.rendering.palette import AtariPalette
from labirynt_studio.rendering.renderer import AtariRenderer

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture(scope="module")
def qapp() -> QApplication:
    return QApplication.instance() or QApplication([])


@pytest.fixture
def renderer() -> AtariRenderer:
    charset = Charset()
    charset.data = bytearray(1024)
    charset.data[8:16] = bytes([0b01_00_00_00, 0, 0, 0, 0, 0, 0, 0b00_00_00_10])   # Character 1
    charset.is_loaded = True
    return AtariRenderer(charset, AtariPalette())


def test_colour_pixels_are_square(renderer: AtariRenderer) -> None:
    img = renderer.render_tile_image(1)
    background = img.pixelColor(4, 4)
    corners = {(x, y) for x in range(img.width()) for y in range(img.height()) if img.pixelColor(x, y) != background}
    assert corners == {(0, 0), (1, 0), (0, 1), (1, 1), (6, 14), (7, 14), (6, 15), (7, 15)}


def test_object_places_tiles_in_rows_of_16_lines(renderer: AtariRenderer) -> None:
    obj = ObjectDefinition(code=1, id="T", size=ObjectSize(2, 2), tiles=[0, 0, 0, 1])
    img = renderer.render_object_image(obj)
    assert (img.width(), img.height()) == (16, 32)
    assert img.pixelColor(8, 16) != img.pixelColor(0, 0)
    assert img.pixelColor(8, 15) == img.pixelColor(0, 0)


def test_canvas_and_mouse_follow_the_new_height(qapp: QApplication) -> None:
    from labirynt_studio.ui.main_window import MainWindow

    window = MainWindow(project_path=str(ROOT / "world" / "project.yaml"))
    canvas = window.canvas
    for index in range(window.zoom_combo.count()):
        window.zoom_combo.setCurrentIndex(index)
        assert (canvas.width(), canvas.height()) == (320 * canvas.zoom, 176 * canvas.zoom)
        assert window.zoom_combo.currentText() == f"{canvas.zoom}× ({canvas.width()}×{canvas.height()})"
        bottom = QPointF(canvas.width() - 1, canvas.height() - 1)
        assert canvas._px_to_char_coord(bottom.x(), bottom.y()) == (38, 10)
        assert canvas._px_to_char_coord(0, 32 * canvas.zoom) == (0, 2)
        assert canvas._px_to_char_coord(0, 32 * canvas.zoom - 1) == (0, 0)


def test_initial_zoom_matches_the_selector(qapp: QApplication) -> None:
    from labirynt_studio.ui.main_window import MainWindow

    window = MainWindow(project_path=str(ROOT / "world" / "project.yaml"))
    assert window.zoom_combo.currentText().startswith(f"{window.canvas.zoom}×")


def test_object_preview_fits_its_frame(qapp: QApplication) -> None:
    from labirynt_studio.ui.main_window import MainWindow

    palette = MainWindow(project_path=str(ROOT / "world" / "project.yaml")).palette_widget
    for row in range(palette.list_widget.count()):
        palette.list_widget.setCurrentRow(row)
        assert palette.preview_label.pixmap().height() <= palette.preview_label.height()

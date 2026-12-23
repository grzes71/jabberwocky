"""Full-screen labyrinth preview in Labirynt Studio and opening a screen from the labyrinth list."""

from __future__ import annotations

from pathlib import Path

import pytest
from PySide6.QtCore import QEvent, Qt
from PySide6.QtGui import QImage, QKeyEvent
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from labirynt_studio.model.models import Labyrinth
from labirynt_studio.rendering.renderer import CHAR_PIXEL_HEIGHT, CHAR_PIXEL_WIDTH, SCREEN_WIDTH_PIXELS
from labirynt_studio.ui.labyrinth_preview import LabyrinthPreview
from labirynt_studio.ui.main_window import MainWindow
from scripts.labirynt_builder import bake_screen_vram

ROOT = Path(__file__).resolve().parent.parent
Key = Qt.Key


@pytest.fixture(scope="module")
def qapp() -> QApplication:
    return QApplication.instance() or QApplication([])


@pytest.fixture
def window(qapp: QApplication) -> MainWindow:
    return MainWindow(project_path=str(ROOT / "world" / "project.yaml"))


@pytest.fixture
def preview(window: MainWindow) -> LabyrinthPreview:
    dialog = LabyrinthPreview(window.project, window.project.labyrinths[0], window.renderer, window.objects_lib)
    dialog.show()
    yield dialog
    dialog.close()


def screen_list(window: MainWindow):
    return window.labyrinths_widget.screen_list


def click(window: MainWindow, row: int) -> None:
    items = screen_list(window)
    items.scrollToItem(items.item(row))
    QTest.mouseClick(items.viewport(), Qt.MouseButton.LeftButton, pos=items.visualItemRect(items.item(row)).center())


def test_screens_look_like_the_ones_baked_by_the_game(window: MainWindow) -> None:
    """Same tiles as the game: empty tiles are transparent, overhanging parts are clipped."""
    renderer = window.renderer
    tiles = {tile: renderer.render_tile_image(tile) for tile in range(256)}
    for screen in window.project.screens:
        image = renderer.render_screen_image(screen, window.objects_lib)
        for offset, tile in enumerate(bake_screen_vram(screen, window.objects_lib)):
            row, col = divmod(offset, 40)
            shown = image.copy(col * CHAR_PIXEL_WIDTH, row * CHAR_PIXEL_HEIGHT, CHAR_PIXEL_WIDTH, CHAR_PIXEL_HEIGHT)
            if tile:
                assert shown == tiles[tile], f"{screen.id} column {col} row {row}"


def test_preview_joins_all_screens_in_order(window: MainWindow, preview: LabyrinthPreview) -> None:
    lab = window.project.labyrinths[0]
    joined = preview.pixmap.toImage().convertToFormat(QImage.Format.Format_ARGB32)
    assert joined.width() == len(lab.screens) * SCREEN_WIDTH_PIXELS
    for position, screen_id in enumerate(lab.screens):
        expected = window.renderer.render_screen_image(window.project.get_screen(screen_id), window.objects_lib)
        assert joined.copy(position * SCREEN_WIDTH_PIXELS, 0, SCREEN_WIDTH_PIXELS, joined.height()) == expected


def test_holding_a_key_scrolls_between_both_ends(preview: LabyrinthPreview) -> None:
    QTest.keyPress(preview, Key.Key_Left)
    QTest.qWait(60)
    assert preview.offset == 0
    QTest.keyRelease(preview, Key.Key_Left)

    QTest.keyPress(preview, Key.Key_Right)
    QTest.qWait(100)
    first = preview.offset
    assert first > 0
    QTest.qWait(100)
    assert preview.offset > first
    QTest.keyRelease(preview, Key.Key_Right)
    stopped = preview.offset
    QTest.qWait(60)
    assert preview.offset == stopped

    preview.scroll(10 ** 6)
    assert preview.offset == preview.max_offset() == preview.pixmap.width() - preview.width() / preview.scale_factor()
    assert preview.current_position() == len(preview.labyrinth.screens) - 1


def test_keyboard_auto_repeat_does_not_interrupt_scrolling(preview: LabyrinthPreview) -> None:
    QTest.keyPress(preview, Key.Key_Right)
    for kind in (QEvent.Type.KeyRelease, QEvent.Type.KeyPress):
        QApplication.sendEvent(
            preview, QKeyEvent(kind, Key.Key_Right, Qt.KeyboardModifier.NoModifier, "", True))
    before = preview.offset
    QTest.qWait(60)
    assert preview.offset > before


def test_escape_closes_the_preview(preview: LabyrinthPreview) -> None:
    QTest.keyClick(preview, Key.Key_Escape)
    assert not preview.isVisible()


def test_view_fills_the_height_with_whole_pixels(window: MainWindow) -> None:
    # Not shown: Windows would shrink a visible window to the size of the monitor
    preview = LabyrinthPreview(window.project, window.project.labyrinths[0], window.renderer, window.objects_lib)
    preview.resize(1920, 1080)
    ratio = preview.devicePixelRatioF()
    assert preview.scale_factor() * ratio == int(1056 * ratio) // 176
    preview.resize(800, 100)
    assert preview.scale_factor() * ratio == 1


def test_labyrinth_narrower_than_the_monitor_does_not_scroll(window: MainWindow) -> None:
    lab = Labyrinth("L", "", [window.project.screens[0].id, "MISSING"])
    dialog = LabyrinthPreview(window.project, lab, window.renderer, window.objects_lib, position=1)
    dialog.resize(3000, 500)        # Not shown, for the same reason
    assert not dialog.grab().isNull()
    assert dialog.offset == 0


def test_preview_button_needs_a_labyrinth_with_screens(window: MainWindow) -> None:
    widget = window.labyrinths_widget
    requests = []
    widget.preview_requested.disconnect()
    widget.preview_requested.connect(lambda lab, position: requests.append((lab.id, position)))
    lab = window.project.labyrinths[1]
    widget.lab_list.setCurrentRow(1)
    widget.btn_preview.click()
    widget.screen_list.setCurrentRow(2)
    widget.btn_preview.click()
    assert requests == [(lab.id, 0), (lab.id, 2)]

    window.project.labyrinths.append(Labyrinth("EMPTY"))
    widget.refresh(select_id="EMPTY")
    assert not widget.btn_preview.isEnabled()
    window.project.labyrinths.clear()
    widget.refresh()
    assert not widget.btn_preview.isEnabled()


def test_preview_opens_full_screen(window: MainWindow, monkeypatch: pytest.MonkeyPatch) -> None:
    opened = []
    monkeypatch.setattr(LabyrinthPreview, "exec", lambda self: opened.append((self.isFullScreen(), self.labyrinth.id)))
    window.labyrinths_widget.btn_preview.click()
    assert opened == [(True, window.project.labyrinths[0].id)]


def test_clicking_a_labyrinth_screen_selects_it_in_the_screen_library(window: MainWindow) -> None:
    window.show()
    lab = window.project.labyrinths[1]
    window.labyrinths_widget.lab_list.setCurrentRow(1)
    library = window.screens_widget.list_widget
    for row in (3, 1):
        click(window, row)
        assert library.currentItem().data(Qt.ItemDataRole.UserRole) == lab.screens[row]
        assert window.canvas.current_screen.id == lab.screens[row]
    assert not window.is_dirty, "Looking at a screen does not change the project"

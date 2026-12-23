"""Podgląd całego labiryntu na pełnym ekranie, przewijany klawiszami lewo/prawo."""

from typing import Optional, Set

from PySide6.QtCore import QElapsedTimer, QRect, QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QKeyEvent, QPainter, QPaintEvent, QPixmap
from PySide6.QtWidgets import QDialog, QWidget

from ..io.objects_loader import ObjectsLibrary
from ..model.models import Labyrinth, Project
from ..rendering.renderer import SCREEN_HEIGHT_PIXELS, SCREEN_WIDTH_PIXELS, AtariRenderer

SCROLL_SPEED = SCREEN_WIDTH_PIXELS      # Piksele Atari na sekundę: jeden ekran na sekundę
TIMER_MS = 15
INFO_HEIGHT = 24                        # Pasek z opisem pod labiryntem
SCROLL_KEYS = {Qt.Key.Key_Left: -1, Qt.Key.Key_Right: 1}


class LabyrinthPreview(QDialog):
    def __init__(self, project: Project, labyrinth: Labyrinth, renderer: AtariRenderer, objects_lib: ObjectsLibrary,
                 position: int = 0, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setWindowTitle(f"Podgląd — {labyrinth.name or labyrinth.id}")
        self.labyrinth = labyrinth
        self.pixmap = self._render(project, renderer, objects_lib)
        self.background = QColor(*renderer.palette.get_rgb(0))
        self.offset = float(position * SCREEN_WIDTH_PIXELS)     # Lewa krawędź widoku w pikselach Atari
        self._held: Set[int] = set()
        self._elapsed = QElapsedTimer()
        self._timer = QTimer(self)
        self._timer.setTimerType(Qt.TimerType.PreciseTimer)
        self._timer.setInterval(TIMER_MS)
        self._timer.timeout.connect(self._tick)

    def _render(self, project: Project, renderer: AtariRenderer, objects_lib: ObjectsLibrary) -> QPixmap:
        """Skleja ekrany labiryntu w jeden obraz. Brakujący ekran zostaje pusty."""
        pixmap = QPixmap(max(1, len(self.labyrinth.screens)) * SCREEN_WIDTH_PIXELS, SCREEN_HEIGHT_PIXELS)
        pixmap.fill(QColor(*renderer.palette.get_rgb(0)))
        painter = QPainter(pixmap)
        for position, screen_id in enumerate(self.labyrinth.screens):
            screen = project.get_screen(screen_id)
            if screen:
                painter.drawImage(position * SCREEN_WIDTH_PIXELS, 0, renderer.render_screen_image(screen, objects_lib))
        painter.end()
        return pixmap

    def scale_factor(self) -> float:
        """Powiększenie z całkowitą liczbą pikseli monitora na piksel Atari, także przy skalowaniu Windows."""
        ratio = self.devicePixelRatioF()
        return max(1, int((self.height() - INFO_HEIGHT) * ratio / SCREEN_HEIGHT_PIXELS)) / ratio

    def max_offset(self) -> float:
        return max(0.0, self.pixmap.width() - self.width() / self.scale_factor())

    def scroll(self, distance: float) -> None:
        self.offset = max(0.0, min(self.offset + distance, self.max_offset()))
        self.update()

    def current_position(self) -> int:
        """Pozycja ekranu, który zajmuje środek widoku."""
        middle = self.offset + min(self.width() / self.scale_factor(), self.pixmap.width()) / 2
        return max(0, min(int(middle // SCREEN_WIDTH_PIXELS), len(self.labyrinth.screens) - 1))

    def _tick(self) -> None:
        direction = sum(SCROLL_KEYS[key] for key in self._held)
        self.scroll(direction * SCROLL_SPEED * self._elapsed.restart() / 1000)

    def _stop(self) -> None:
        self._held.clear()
        self._timer.stop()

    def keyPressEvent(self, event: QKeyEvent) -> None:
        if event.key() not in SCROLL_KEYS:
            super().keyPressEvent(event)        # Esc zamyka okno dialogowe
            return
        if not event.isAutoRepeat():
            self._held.add(event.key())
            if not self._timer.isActive():
                self._elapsed.start()
                self._timer.start()

    def keyReleaseEvent(self, event: QKeyEvent) -> None:
        if event.key() not in SCROLL_KEYS:
            super().keyReleaseEvent(event)
        elif not event.isAutoRepeat():
            self._held.discard(event.key())
            if not self._held:
                self._stop()

    def focusOutEvent(self, event) -> None:
        self._stop()                            # Puszczenie klawisza trafi już do innego okna
        super().focusOutEvent(event)

    def done(self, result: int) -> None:
        self._stop()
        super().done(result)

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self.scroll(0)

    def paintEvent(self, event: QPaintEvent) -> None:
        painter = QPainter(self)
        painter.fillRect(self.rect(), self.background)

        scale, ratio = self.scale_factor(), self.devicePixelRatioF()
        view_height = SCREEN_HEIGHT_PIXELS * scale
        left = max(0.0, (self.width() - self.pixmap.width() * scale) / 2)       # Labirynt węższy niż monitor
        top = max(0.0, (self.height() - INFO_HEIGHT - view_height) / 2)
        first = int(self.offset)
        columns = min(int(self.width() / scale) + 2, self.pixmap.width() - first)
        x = left - (self.offset - first) * scale
        painter.drawPixmap(
            QRectF(round(x * ratio) / ratio, round(top * ratio) / ratio, columns * scale, view_height),
            self.pixmap, QRectF(first, 0, columns, SCREEN_HEIGHT_PIXELS))

        info = QRect(0, self.height() - INFO_HEIGHT, self.width(), INFO_HEIGHT)
        painter.fillRect(info, QColor(30, 30, 30))
        painter.setPen(QColor(200, 200, 200))
        painter.drawText(info, Qt.AlignmentFlag.AlignCenter, self.info_text())

    def info_text(self) -> str:
        position = self.current_position()
        return (f"{self.labyrinth.name or self.labyrinth.id}   |   {self.labyrinth.screens[position]} "
                f"({position + 1}/{len(self.labyrinth.screens)})   |   ← → przewijanie   |   Esc wyjście")

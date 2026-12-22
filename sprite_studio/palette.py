from __future__ import annotations

import math
from typing import Tuple, List
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QPushButton, QLabel, QWidget
)
from PySide6.QtGui import QColor, QPainter, QPen, QMouseEvent
from PySide6.QtCore import Qt, Signal

# GTIA colours of a PAL Atari, one row per hue and one column per luminance (0, 2, .. 14).
# Measured in the atari800 emulator (-pal, default settings) by writing every value to COLBK.
_GTIA_PAL_RGB = (
    "040404 1b1b1b 333333 4f4f4f 686868 898989 ababab d3d3d3",  # 0: grey
    "2c0100 431300 5b2c00 77480b 906124 b08246 d3a468 facc90",  # 1: gold
    "380000 4f0700 671f10 833c2d 9b5446 bc7667 de988a ffc0b1",  # 2: red-orange
    "390000 50040a 681b23 84373f 9d5058 bd7179 e0949c ffbbc3",  # 3: red
    "350024 4c003b 641353 80306f 984988 b96aa9 db8dcb ffb4f3",  # 4: magenta
    "2a0044 41005b 591373 752f8f 8d48a7 ae6ac8 d08cea f8b4ff",  # 5: purple
    "18005a 2f0270 481888 6434a4 7c4dbc 9d6edd c091ff e7b8ff",  # 6: violet
    "00015a 061470 1e2d88 3b49a4 5462bc 7583dd 97a5ff bfcdff",  # 7: blue
    "000a44 00225b 0d3a73 29568f 426fa7 6490c8 86b2ea aed9ff",  # 8: azure
    "001624 002d3b 034653 1e626f 377a88 599ba9 7bbecb a3e5f3",  # 9: teal
    "002200 00390a 015123 1a6d3f 338658 54a779 77c99c 9ff0c3",  # A: sea green
    "002600 003c00 0a5500 27710b 408924 61aa46 84cc68 acf490",  # B: green
    "002100 053800 1d5000 396c00 52840d 74a52f 96c852 beef7a",  # C: yellow-green
    "041700 1b2e00 334600 4f6200 687b06 899c27 abbe4a d3e672",  # D: olive
    "1a0a00 312100 493a00 655600 7e6e0d 9f8f2f c1b252 e8d97a",  # E: mustard
    "2c0100 431300 5b2c00 77480b 906124 b08246 d3a468 facc90",  # F: gold
)


def _build_atari_palette() -> List[Tuple[int, int, int]]:
    """Expand the table to 256 entries; GTIA ignores the lowest luminance bit."""
    palette: List[Tuple[int, int, int]] = []
    for row in _GTIA_PAL_RGB:
        for value in row.split():
            r, g, b = bytes.fromhex(value)
            palette += [(r, g, b)] * 2
    return palette


ATARI_PALETTE_RGB: List[Tuple[int, int, int]] = _build_atari_palette()


def _rgb_to_lab(rgb: Tuple[int, int, int]) -> Tuple[float, float, float]:
    """Convert sRGB to CIELAB, where distance matches perceived colour difference."""
    linear = [
        c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
        for c in (channel / 255.0 for channel in rgb)
    ]
    r, g, b = linear
    xyz = (
        (0.4124 * r + 0.3576 * g + 0.1805 * b) / 0.9505,
        0.2126 * r + 0.7152 * g + 0.0722 * b,
        (0.0193 * r + 0.1192 * g + 0.9505 * b) / 1.089,
    )
    fx, fy, fz = (v ** (1 / 3) if v > 0.008856 else 7.787 * v + 16 / 116 for v in xyz)
    return 116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz)


_ATARI_PALETTE_LAB = [_rgb_to_lab(rgb) for rgb in ATARI_PALETTE_RGB]


def nearest_atari_color(rgb: Tuple[int, int, int]) -> int:
    """Return the (even) Atari colour value that looks closest to an RGB colour."""
    lab = _rgb_to_lab(rgb)
    return min(range(0, 256, 2), key=lambda color: math.dist(lab, _ATARI_PALETTE_LAB[color]))


def get_atari_rgb(color_idx: int) -> QColor:
    """Return QColor for Atari 8-bit color index (0..255)."""
    idx = max(0, min(255, int(color_idx)))
    r, g, b = ATARI_PALETTE_RGB[idx]
    return QColor(r, g, b)

def mix_atari_colors(color1: int, color2: int) -> int:
    """
    Simulate Atari GTIA hardware OR-color mixing (PRIOR bit 5).
    In GTIA hardware, overlapping players perform bitwise OR on the color registers:
    Hue nibble (7-4) and luminance nibble (3-0, effectively 3-1).
    """
    c1 = max(0, min(255, int(color1)))
    c2 = max(0, min(255, int(color2)))
    # Bitwise OR in GTIA register
    mixed = c1 | c2
    return mixed


class AtariColorGridWidget(QWidget):
    color_selected = Signal(int)

    def __init__(self, selected_color: int = 0, parent: QWidget | None = None):
        super().__init__(parent)
        self.selected_color = selected_color
        self.cell_size = 18
        self.setFixedSize(16 * self.cell_size, 16 * self.cell_size)
        self.setMouseTracking(True)

    def set_selected_color(self, color_idx: int) -> None:
        self.selected_color = max(0, min(255, int(color_idx)))
        self.update()

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor(20, 20, 20))

        for hue in range(16):
            for lum in range(16):
                idx = (hue << 4) | lum
                color = get_atari_rgb(idx)
                x = lum * self.cell_size
                y = hue * self.cell_size

                painter.fillRect(x, y, self.cell_size, self.cell_size, color)

                # Draw selection border
                if idx == self.selected_color:
                    painter.setPen(QPen(QColor(255, 255, 255), 2))
                    painter.drawRect(x + 1, y + 1, self.cell_size - 2, self.cell_size - 2)

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.LeftButton:
            col = event.position().x() // self.cell_size
            row = event.position().y() // self.cell_size
            if 0 <= col < 16 and 0 <= row < 16:
                idx = (int(row) << 4) | int(col)
                self.selected_color = idx
                self.color_selected.emit(idx)
                self.update()


class AtariColorDialog(QDialog):
    """Dialog allowing user to choose from the 256 Atari GTIA colors."""

    def __init__(self, initial_color: int = 0, parent: QWidget | None = None, title: str = "Select Atari Color"):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.selected_color = initial_color
        self._setup_ui()

    def _setup_ui(self) -> None:
        layout = QVBoxLayout(self)

        self.info_label = QLabel(f"Selected: ${self.selected_color:02X} ({self.selected_color})")
        layout.addWidget(self.info_label)

        self.grid = AtariColorGridWidget(self.selected_color, self)
        self.grid.color_selected.connect(self._on_color_clicked)
        layout.addWidget(self.grid)

        btn_layout = QHBoxLayout()
        btn_ok = QPushButton("OK")
        btn_ok.clicked.connect(self.accept)
        btn_cancel = QPushButton("Cancel")
        btn_cancel.clicked.connect(self.reject)
        btn_layout.addStretch()
        btn_layout.addWidget(btn_ok)
        btn_layout.addWidget(btn_cancel)
        layout.addLayout(btn_layout)

    def _on_color_clicked(self, color_idx: int) -> None:
        self.selected_color = color_idx
        self.info_label.setText(f"Selected: ${color_idx:02X} ({color_idx})")

    @classmethod
    def get_color(cls, initial_color: int = 0, parent: QWidget | None = None, title: str = "Select Atari Color") -> Tuple[int, bool]:
        dialog = cls(initial_color=initial_color, parent=parent, title=title)
        if dialog.exec() == QDialog.Accepted:
            return dialog.selected_color, True
        return initial_color, False


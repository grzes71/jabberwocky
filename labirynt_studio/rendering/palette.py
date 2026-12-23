"""Obsługa palety kolorów Atari pobieranej z pliku YAML."""

from pathlib import Path
from typing import Dict, List, Tuple, Union
import yaml
from PySide6.QtGui import QColor

from sprite_studio.atari_colors import ATARI_PALETTE_RGB
from ..model.models import LABYRINTH_COLORS

# Domyślne wartości zapasowe
DEFAULT_RGB_PALETTE: Dict[str, Tuple[int, int, int]] = {
    "BACKGROUND": (0, 0, 0),
    "PF0": (140, 70, 0),
    "PF1": (236, 130, 0),
    "PF2": (0, 85, 0),
    "PF3_INV": (0, 0, 176),
}

DEFAULT_ATARI_COLORS: Dict[str, int] = {"BACKGROUND": 0, "PF0": 20, "PF1": 24, "PF2": 194, "PF3_INV": 130}

REGISTER_ORDER = ["BACKGROUND", "PF0", "PF1", "PF2", "PF3_INV"]


class AtariPalette:
    def __init__(self):
        self.raw_rgb: Dict[str, Tuple[int, int, int]] = dict(DEFAULT_RGB_PALETTE)
        self.atari_colors: Dict[str, int] = dict(DEFAULT_ATARI_COLORS)  # Domyślne kolory labiryntów
        self.colors: List[QColor] = [QColor(*self.raw_rgb[reg]) for reg in REGISTER_ORDER]
        self.is_loaded = False

    def load(self, path: Union[str, Path]) -> bool:
        """Wczytuje plik colors.yaml."""
        file_path = Path(path)
        if not file_path.exists():
            return False

        try:
            with open(file_path, "r", encoding="utf-8") as f:
                data = yaml.safe_load(f)
            if not isinstance(data, dict):
                return False

            new_raw: Dict[str, Tuple[int, int, int]] = {}
            new_atari: Dict[str, int] = {}
            for reg in REGISTER_ORDER:
                if reg in data and "rgb" in data[reg]:
                    rgb_list = data[reg]["rgb"]
                    if len(rgb_list) == 3:
                        new_raw[reg] = (int(rgb_list[0]), int(rgb_list[1]), int(rgb_list[2]))
                    else:
                        new_raw[reg] = DEFAULT_RGB_PALETTE[reg]
                else:
                    new_raw[reg] = DEFAULT_RGB_PALETTE[reg]

                if reg in data and "atari" in data[reg]:
                    try:
                        new_atari[reg] = int(data[reg]["atari"]) & 0xFF
                    except (ValueError, TypeError):
                        new_atari[reg] = DEFAULT_ATARI_COLORS[reg]
                else:
                    new_atari[reg] = DEFAULT_ATARI_COLORS[reg]

            self.raw_rgb = new_raw
            self.atari_colors = new_atari
            self.colors = [QColor(*self.raw_rgb[reg]) for reg in REGISTER_ORDER]
            self.is_loaded = True
            return True
        except Exception:
            return False

    def set_labyrinth_colors(self, colors: Dict[str, int]) -> None:
        """Pokazuje kolory labiryntu tak, jak wyświetla je Atari. Brakujące pochodzą z colors.yaml."""
        for reg in LABYRINTH_COLORS:
            self.raw_rgb[reg] = ATARI_PALETTE_RGB[colors.get(reg, self.atari_colors[reg])]
        self.colors = [QColor(*self.raw_rgb[reg]) for reg in REGISTER_ORDER]

    def get_qcolor(self, index: int) -> QColor:
        """Zwraca QColor dla indeksu 0..4."""
        if 0 <= index < len(self.colors):
            return self.colors[index]
        return self.colors[0]

    def get_rgb(self, index: int) -> Tuple[int, int, int]:
        """Zwraca (r, g, b) dla indeksu 0..4."""
        reg = REGISTER_ORDER[index] if 0 <= index < len(REGISTER_ORDER) else REGISTER_ORDER[0]
        return self.raw_rgb[reg]

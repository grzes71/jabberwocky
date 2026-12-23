"""Silnik renderowania grafiki Atari ANTIC Mode 5 dla kafelków, obiektów i ekranów."""

from PySide6.QtGui import QImage, QPainter, QPixmap, QColor
from PySide6.QtCore import Qt

from .charset import Charset
from .palette import AtariPalette
from ..model.models import ObjectDefinition, Screen
from ..io.objects_loader import ObjectsLibrary

# Standardowa geometria ekranu Atari (40x11 znaków w trybie ANTIC 5)
SCREEN_WIDTH_CHARS = 40
SCREEN_HEIGHT_CHARS = 11

CHAR_PIXEL_WIDTH = 8   # 8 pikseli ekranowych (4 piksele barwne, każdy o szerokości 2)
GLYPH_LINES = 8        # Linie wzoru znaku w foncie
CHAR_PIXEL_HEIGHT = GLYPH_LINES * 2  # ANTIC 5 wyświetla każdą linię wzoru dwa razy, więc piksel barwny jest kwadratem 2x2

SCREEN_WIDTH_PIXELS = SCREEN_WIDTH_CHARS * CHAR_PIXEL_WIDTH   # 320 px
SCREEN_HEIGHT_PIXELS = SCREEN_HEIGHT_CHARS * CHAR_PIXEL_HEIGHT # 176 px


class AtariRenderer:
    def __init__(self, charset: Charset, palette: AtariPalette):
        self.charset = charset
        self.palette = palette

    def render_tile_image(self, tile_index: int) -> QImage:
        """
        Renderuje pojedynczy kafelek znaku (8x16 pikseli ekranowych, 4x8 pikseli barwnych).
        """
        img = QImage(CHAR_PIXEL_WIDTH, CHAR_PIXEL_HEIGHT, QImage.Format.Format_ARGB32)
        bg_rgb = self.palette.get_rgb(0)
        img.fill(QColor(*bg_rgb))

        if not self.charset.is_loaded:
            return img

        pixels = self.charset.get_tile_pixels(tile_index)
        for y in range(GLYPH_LINES):
            row = pixels[y]
            for x in range(4):
                color_idx = row[x]
                if color_idx > 0:
                    r, g, b = self.palette.get_rgb(color_idx)
                    qc = QColor(r, g, b)
                    # Każdy piksel barwny to 2x2 piksele ekranowe
                    for px in (x * 2, x * 2 + 1):
                        img.setPixelColor(px, y * 2, qc)
                        img.setPixelColor(px, y * 2 + 1, qc)

        return img

    def render_object_image(self, obj_def: ObjectDefinition) -> QImage:
        """
        Renderuje obiekt na podstawie jego wymiarów (w znakach) i listy tiles.
        """
        w_chars = max(1, obj_def.size.width)
        h_chars = max(1, obj_def.size.height)
        px_w = w_chars * CHAR_PIXEL_WIDTH
        px_h = h_chars * CHAR_PIXEL_HEIGHT

        img = QImage(px_w, px_h, QImage.Format.Format_ARGB32)
        bg_rgb = self.palette.get_rgb(0)
        img.fill(QColor(*bg_rgb))

        painter = QPainter(img)
        for tile_idx, tile in enumerate(obj_def.tiles[:w_chars * h_chars]):
            cy, cx = divmod(tile_idx, w_chars)
            painter.drawImage(cx * CHAR_PIXEL_WIDTH, cy * CHAR_PIXEL_HEIGHT, self.render_tile_image(tile))
        painter.end()

        return img

    def render_object_pixmap(self, obj_def: ObjectDefinition, zoom: int = 2) -> QPixmap:
        """Renderuje obiekt bezpośrednio do QPixmap z uwzględnieniem powiększenia."""
        img = self.render_object_image(obj_def)
        pix = QPixmap.fromImage(img)
        if zoom != 1:
            pix = pix.scaled(pix.width() * zoom, pix.height() * zoom, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.FastTransformation)
        return pix

    def render_screen_image(
        self,
        screen: Screen,
        objects_lib: ObjectsLibrary,
        mode: str = "ATARI"
    ) -> QImage:
        """
        Renderuje cały ekran 40x11 (320x176 pikseli).
        """
        img = QImage(SCREEN_WIDTH_PIXELS, SCREEN_HEIGHT_PIXELS, QImage.Format.Format_ARGB32)
        bg_rgb = self.palette.get_rgb(0)
        img.fill(QColor(*bg_rgb))

        # Rysuj obiekty
        for inst in screen.objects:
            obj_def = objects_lib.get_by_code(inst.code)
            if not obj_def:
                continue

            obj_img = self.render_object_image(obj_def)
            start_px = inst.x * CHAR_PIXEL_WIDTH
            start_py = inst.y * CHAR_PIXEL_HEIGHT

            for oy in range(obj_img.height()):
                target_y = start_py + oy
                if target_y >= SCREEN_HEIGHT_PIXELS:
                    break
                for ox in range(obj_img.width()):
                    target_x = start_px + ox
                    if target_x >= SCREEN_WIDTH_PIXELS:
                        break
                    # Pomiń tło jeśli obiekt nie jest pełny lub rysuj bezpośrednio
                    c = obj_img.pixelColor(ox, oy)
                    img.setPixelColor(target_x, target_y, c)

        return img

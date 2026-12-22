import pytest

from sprite_studio.palette import ATARI_PALETTE_RGB, nearest_atari_color


def test_hues_follow_the_gtia_colour_wheel():
    """Hue nibbles run gold, red, purple, blue, green, as on the real machine."""
    def dominant(color):
        rgb = ATARI_PALETTE_RGB[color]
        return "RGB"[rgb.index(max(rgb))]

    assert dominant(0x24) == "R"
    assert dominant(0x84) == "B"
    assert dominant(0xC4) == "G"


def test_lowest_luminance_bit_is_ignored_like_in_gtia():
    assert len(ATARI_PALETTE_RGB) == 256
    for color in range(0, 256, 2):
        assert ATARI_PALETTE_RGB[color] == ATARI_PALETTE_RGB[color + 1]


@pytest.mark.parametrize("color", [0x00, 0x0E, 0x34, 0x86, 0xC8])
def test_exact_palette_colour_maps_to_itself(color):
    assert nearest_atari_color(ATARI_PALETTE_RGB[color]) == color


def test_primary_png_colours_map_to_matching_hues():
    assert nearest_atari_color((0, 0, 0)) == 0x00
    assert nearest_atari_color((255, 255, 255)) == 0x0E
    assert nearest_atari_color((255, 0, 0)) >> 4 in (0x2, 0x3)
    assert nearest_atari_color((0, 200, 0)) >> 4 in (0xB, 0xC)
    assert nearest_atari_color((40, 40, 220)) >> 4 in (0x6, 0x7, 0x8)

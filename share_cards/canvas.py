from functools import lru_cache
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

FONT_DIR = Path(__file__).parent / 'fonts'
ENLARGEMENT = 2
JPEG_QUALITY = 90


class Canvas:
    def __init__(self, size, color):
        width, height = size
        self._image = Image.new('RGB', (width * ENLARGEMENT, height * ENLARGEMENT), color)
        self._draw = ImageDraw.Draw(self._image)

    def draw_rectangle(self, left, top, right, bottom, color):
        corners = [round(value * ENLARGEMENT) for value in (left, top, right, bottom)]
        corners[2] -= 1
        corners[3] -= 1
        self._draw.rectangle(corners, fill=color)

    def draw_text(self, text, font_name, font_size, color, left, baseline):
        position = (left * ENLARGEMENT, baseline * ENLARGEMENT)
        self._draw.text(position, text, font=_load_font(font_name, font_size), fill=color, anchor='ls')

    def to_jpeg(self):
        output = BytesIO()
        self._image.reduce(ENLARGEMENT).save(output, 'JPEG', quality=JPEG_QUALITY, subsampling=0)
        return output.getvalue()


def measure_width(text, font_name, font_size):
    return _load_font(font_name, font_size).getlength(text) / ENLARGEMENT


def get_letter_heights(font_name, font_size):
    ascent, descent = _load_font(font_name, font_size).getmetrics()
    return ascent / ENLARGEMENT, descent / ENLARGEMENT


@lru_cache(maxsize=128)
def _load_font(font_name, font_size):
    return ImageFont.truetype(FONT_DIR / font_name, font_size * ENLARGEMENT)

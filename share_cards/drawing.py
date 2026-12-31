from dataclasses import dataclass

from .canvas import Canvas, get_letter_heights, measure_width

REGULAR = 'Merriweather-Regular.ttf'
BOLD = 'Merriweather-Bold.ttf'
OBLIQUE = 'Merriweather-Oblique.ttf'
HANDWRITING = 'Caveat-Bold.ttf'

PAPER = '#fdf9f2'
HIGHLIGHT = '#ede3db'
INK = '#1f1f23'
SOFT_INK = '#6d6260'
BROWN = '#7f6a6a'

SITE_NAME = 'Yeni Sözcükler'
SITE_ADDRESS = 'yenisozcukler.com'

POST_SIZE = (1080, 1350)
PREVIEW_SIZE = (1200, 630)
SHRINK_STEP = 0.02


@dataclass
class TextBlock:
    text: str
    font_name: str
    font_size: int
    color: str
    line_height: float
    space_above: int = 0


@dataclass
class Line:
    text: str
    font_name: str
    font_size: int
    color: str
    height: float
    space_above: int


def draw_post_card(word):
    width, height = POST_SIZE
    canvas = Canvas(POST_SIZE, PAPER)

    canvas.draw_text(SITE_NAME, HANDWRITING, 76, INK, left=84, baseline=130)
    canvas.draw_rectangle(84, 172, width - 84, 175, INK)

    details = []
    if word.etymology:
        details.append(TextBlock(f'Köken: {word.etymology}', REGULAR, 30, BROWN, 1.5, space_above=16))
    details.append(TextBlock(word.definition, REGULAR, 48, INK, 1.55, space_above=40))
    if word.example:
        details.append(TextBlock(f'“{word.example}”', OBLIQUE, 39, SOFT_INK, 1.55, space_above=40))

    _draw_entry(
        canvas,
        area=(44, 212, width - 44, height - 150),
        padding=(40, 64),
        title=TextBlock(word.word, BOLD, 136, INK, 1.2),
        details=details,
    )

    canvas.draw_text(SITE_ADDRESS, REGULAR, 34, BROWN, left=84, baseline=height - 74)
    return canvas.to_jpeg()


def draw_preview_card(word):
    width, height = PREVIEW_SIZE
    canvas = Canvas(PREVIEW_SIZE, PAPER)

    canvas.draw_text(SITE_NAME, HANDWRITING, 64, INK, left=72, baseline=78)
    address_left = width - 72 - measure_width(SITE_ADDRESS, REGULAR, 30)
    canvas.draw_text(SITE_ADDRESS, REGULAR, 30, BROWN, left=address_left, baseline=78)
    canvas.draw_rectangle(72, 108, width - 72, 111, INK)

    _draw_entry(
        canvas,
        area=(32, 138, width - 32, height - 32),
        padding=(40, 36),
        title=TextBlock(word.word, BOLD, 136, INK, 1.2),
        details=[TextBlock(word.definition, REGULAR, 46, INK, 1.5, space_above=20)],
    )
    return canvas.to_jpeg()


def _draw_entry(canvas, area, padding, title, details):
    left, top, right, bottom = area
    side_padding, end_padding = padding
    text_width = right - left - 2 * side_padding
    text_height = bottom - top - 2 * end_padding

    lines = _lay_out(title, details, text_width, text_height)
    entry_height = _get_height(lines) + 2 * end_padding
    entry_top = top + (bottom - top - entry_height) / 2
    canvas.draw_rectangle(left, entry_top, right, entry_top + entry_height, HIGHLIGHT)

    line_top = entry_top + end_padding
    for line in lines:
        line_top += line.space_above
        ascent, descent = get_letter_heights(line.font_name, line.font_size)
        baseline = line_top + (line.height - ascent - descent) / 2 + ascent
        canvas.draw_text(line.text, line.font_name, line.font_size, line.color, left + side_padding, baseline)
        line_top += line.height


def _lay_out(title, details, width, height):
    title_line = _fit_on_one_line(title, width)
    scale = 1.0
    lines = [title_line] + _break_into_lines(details, width, scale)
    while _get_height(lines) > height:
        scale -= SHRINK_STEP
        lines = [title_line] + _break_into_lines(details, width, scale)
    return lines


def _fit_on_one_line(block, width):
    font_size = block.font_size
    while measure_width(block.text, block.font_name, font_size) > width:
        font_size -= 2
    return _make_line(block, block.text, font_size, block.space_above)


def _break_into_lines(blocks, width, scale):
    lines = []
    for block in blocks:
        font_size = round(block.font_size * scale)
        space_above = block.space_above
        for text in _wrap(block.text, block.font_name, font_size, width):
            lines.append(_make_line(block, text, font_size, space_above))
            space_above = 0
    return lines


def _make_line(block, text, font_size, space_above):
    height = font_size * block.line_height
    return Line(text, block.font_name, font_size, block.color, height, space_above)


def _wrap(text, font_name, font_size, width):
    lines = []
    line = ''
    for part in text.split():
        longer_line = f'{line} {part}' if line else part
        if line and measure_width(longer_line, font_name, font_size) > width:
            lines.append(line)
            line = part
        else:
            line = longer_line
    lines.append(line)
    return lines


def _get_height(lines):
    return sum(line.space_above + line.height for line in lines)

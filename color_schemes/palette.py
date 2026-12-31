WHITE = '#ffffff'
BLACK = '#000000'
INK = '#16161a'
DARK_PAPER = '#16161b'


def to_rgb(color):
    return int(color[1:3], 16), int(color[3:5], 16), int(color[5:7], 16)


def rgb_list(color):
    red, green, blue = to_rgb(color)
    return f'{red}, {green}, {blue}'


def with_opacity(color, opacity):
    return f'rgba({rgb_list(color)}, {opacity})'


def mix(color, other, amount):
    channels = []
    for channel, other_channel in zip(to_rgb(color), to_rgb(other)):
        channels.append(round(channel + (other_channel - channel) * amount))
    red, green, blue = channels
    return f'#{red:02x}{green:02x}{blue:02x}'


def light_palette(paper, accent):
    card = mix(paper, WHITE, 0.8)
    text = mix(INK, accent, 0.12)
    return {
        'paper': paper,
        'card': card,
        'text': text,
        'quiet_text': mix(text, paper, 0.34),
        'accent': accent,
        'strong_accent': mix(accent, BLACK, 0.17),
        'frame': accent,
        'border': with_opacity(accent, 0.18),
        'field': mix(paper, accent, 0.06),
        'focused_field': WHITE,
        'tag': mix(card, accent, 0.15),
        'hovered_tag': mix(card, accent, 0.24),
        'tag_text': mix(accent, text, 0.35),
    }


def dark_palette(paper, accent):
    card = mix(mix(paper, WHITE, 0.07), accent, 0.03)
    text = mix(WHITE, accent, 0.1)
    return {
        'paper': paper,
        'card': card,
        'text': text,
        'quiet_text': mix(text, paper, 0.36),
        'accent': accent,
        'strong_accent': mix(accent, WHITE, 0.22),
        'frame': accent,
        'border': with_opacity(accent, 0.14),
        'field': mix(paper, WHITE, 0.025),
        'focused_field': mix(paper, WHITE, 0.1),
        'tag': mix(card, accent, 0.1),
        'hovered_tag': mix(card, accent, 0.17),
        'tag_text': mix(text, accent, 0.35),
    }


def preset_from_colors(paper, accent):
    return {
        'light': {'paper': paper, 'accent': accent},
        'dark': {'paper': mix(DARK_PAPER, accent, 0.16), 'accent': mix(accent, paper, 0.5)},
    }


def css_variables(palette):
    paper = palette['paper']
    card = palette['card']
    text = palette['text']
    accent = palette['accent']
    return {
        '--bg-color': paper,
        '--card-bg': card,
        '--card-bg-glass': with_opacity(card, 0.72),
        '--glass-bg': with_opacity(card, 0.65),
        '--text-main': text,
        '--text-muted': palette['quiet_text'],
        '--subtitle-color': palette['quiet_text'],
        '--accent': accent,
        '--accent-rgb': rgb_list(accent),
        '--accent-hover': palette['strong_accent'],
        '--frame-color': with_opacity(palette['frame'], 0.72),
        '--frame-color-faint': with_opacity(palette['frame'], 0.38),
        '--border-light': palette['border'],
        '--border-subtle': with_opacity(accent, 0.08),
        '--shadow-glow': f'0 0 0 1px {with_opacity(accent, 0.08)}',
        '--input-bg': palette['field'],
        '--input-focus-bg': palette['focused_field'],
        '--input-text': text,
        '--input-border': with_opacity(accent, 0.15),
        '--comment-box-bg': palette['field'],
        '--comment-box-text': text,
        '--comment-box-border': with_opacity(accent, 0.15),
        '--comment-btn-bg': accent,
        '--comment-btn-text': paper,
        '--tag-bg': palette['tag'],
        '--tag-bg-hover': palette['hovered_tag'],
        '--tag-text': palette['tag_text'],
        '--tag-selected-bg': accent,
        '--tag-selected-text': card,
        '--count-badge-bg': palette['strong_accent'],
        '--count-badge-text': card,
    }


def css_rule(selector, palette):
    declarations = [f'{name}: {value};' for name, value in css_variables(palette).items()]
    return f'{selector} {{ {" ".join(declarations)} }}\n'


def light_css(preset):
    colors = preset['light']
    palette = light_palette(colors['paper'], colors['accent'])
    palette.update(colors)
    return css_rule(':root', palette)


def dark_css(preset):
    colors = preset['dark']
    palette = dark_palette(colors['paper'], colors['accent'])
    palette.update(colors)
    return css_rule('body.dark-mode', palette)

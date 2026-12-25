from django import template

from color_schemes.palette import dark_css, light_css
from color_schemes.presets import get_preset
from color_schemes.utils import get_live_scheme

register = template.Library()


@register.inclusion_tag('partials/color_scheme.html')
def color_scheme():
    live_scheme = get_live_scheme()
    light_preset = get_preset(live_scheme.light_preset)
    dark_preset = get_preset(live_scheme.dark_preset)
    return {
        'theme_color': light_preset['light']['paper'],
        'css': light_css(light_preset) + dark_css(dark_preset),
    }

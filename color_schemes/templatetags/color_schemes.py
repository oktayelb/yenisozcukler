from django import template

from color_schemes.palette import dark_css, light_css, preset_from_colors
from color_schemes.presets import get_preset
from color_schemes.utils import get_live_scheme

register = template.Library()


@register.inclusion_tag('partials/color_scheme.html', takes_context=True)
def color_scheme(context):
    special_day = context.get('special_day')
    if special_day:
        light_preset = dark_preset = preset_from_colors(special_day['paper'], special_day['accent'])
    else:
        live_scheme = get_live_scheme()
        light_preset = get_preset(live_scheme.light_preset)
        dark_preset = get_preset(live_scheme.dark_preset)
    return {
        'theme_color': light_preset['light']['paper'],
        'css': light_css(light_preset) + dark_css(dark_preset),
    }

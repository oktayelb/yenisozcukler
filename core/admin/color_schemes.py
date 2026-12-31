from django import forms
from django.contrib import admin, messages
from django.db import models
from django.utils import timezone
from django.utils.formats import date_format

from color_schemes.models import ColorScheme
from color_schemes.palette import dark_css, light_css
from color_schemes.presets import PRESETS
from color_schemes.utils import get_live_scheme
from kutlak.special_days import get_period, get_special_day


class ColorSchemeForm(forms.ModelForm):
    def clean(self):
        cleaned_data = super().clean()
        if self.errors:
            return cleaned_data

        starts_on = cleaned_data['starts_on']
        ends_on = cleaned_data['ends_on']

        if starts_on and not ends_on:
            self.add_error('ends_on', 'Başlangıç seçtiyseniz bitişi de seçin.')
        elif ends_on and not starts_on:
            starts_on = timezone.localdate()
            cleaned_data['starts_on'] = starts_on

        if ends_on and ends_on < starts_on:
            self.add_error('ends_on', 'Bitiş günü, başlangıçtan ve bugünden önce olamaz.')
        return cleaned_data


@admin.register(ColorScheme)
class ColorSchemeAdmin(admin.ModelAdmin):
    form = ColorSchemeForm
    list_display = ('__str__', 'period', 'is_live')
    formfield_overrides = {
        models.DateField: {
            'widget': forms.DateInput(format='%Y-%m-%d', attrs={'type': 'date', 'class': 'vTextField'}),
        },
    }
    fieldsets = [
        ('Seçilen düzen', {'fields': ['light_preset', 'dark_preset']}),
        ('Süre', {
            'fields': [('starts_on', 'ends_on')],
            'description': (
                'Boş bırakırsanız düzen, siz yenisini kaydedene kadar yayında kalır. '
                'Gün seçerseniz yalnızca o günlerde yayında olur (bitiş günü dahil), sonra önceki düzene dönülür. '
                'Yalnızca bitiş seçerseniz bugün başlar.'
            ),
        }),
    ]

    @admin.display(description='Süre')
    def period(self, scheme):
        if scheme.ends_on is None:
            return 'Süresiz'
        starts_on = date_format(scheme.starts_on, 'SHORT_DATE_FORMAT')
        ends_on = date_format(scheme.ends_on, 'SHORT_DATE_FORMAT')
        return f'{starts_on} – {ends_on}'

    @admin.display(description='Yayında', boolean=True)
    def is_live(self, scheme):
        return scheme == get_live_scheme()

    def changelist_view(self, request, extra_context=None):
        special_day = get_special_day()
        if special_day and request.method == 'GET':
            last_day = date_format(get_period(special_day)[1], 'j F')
            messages.info(request, (
                f'Şu an "{special_day["name"]}" görünümü yayında ({last_day} dahil). '
                'O bitince buradaki renk düzeniniz geri gelir.'
            ))
        return super().changelist_view(request, extra_context)

    def get_changeform_initial_data(self, request):
        live_scheme = get_live_scheme()
        return {
            'light_preset': live_scheme.light_preset,
            'dark_preset': live_scheme.dark_preset,
        }

    def changeform_view(self, request, object_id=None, form_url='', extra_context=None):
        extra_context = extra_context or {}
        extra_context['presets'] = PRESETS
        extra_context['preset_css'] = {
            slug: {'light': light_css(preset), 'dark': dark_css(preset)}
            for slug, preset in PRESETS.items()
        }
        return super().changeform_view(request, object_id, form_url, extra_context)

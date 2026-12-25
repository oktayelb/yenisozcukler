from django.db import models

from color_schemes.presets import DEFAULT_PRESET, preset_choices


class ColorScheme(models.Model):
    light_preset = models.CharField(
        max_length=40, choices=preset_choices, default=DEFAULT_PRESET, verbose_name='Açık mod',
    )
    dark_preset = models.CharField(
        max_length=40, choices=preset_choices, default=DEFAULT_PRESET, verbose_name='Koyu mod',
    )
    starts_on = models.DateField(null=True, blank=True, verbose_name='Başlangıç günü')
    ends_on = models.DateField(null=True, blank=True, verbose_name='Bitiş günü')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Son kayıt')

    class Meta:
        verbose_name = 'Renk düzeni'
        verbose_name_plural = 'Renk düzenleri'
        ordering = ['-updated_at']

    def __str__(self):
        return f'{self.get_light_preset_display()} / {self.get_dark_preset_display()}'

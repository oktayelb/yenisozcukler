from django.db import models


class SpecialDaySetting(models.Model):
    slug = models.CharField(max_length=40, unique=True)
    is_shown = models.BooleanField(default=True, verbose_name='Sitede göster')

    class Meta:
        verbose_name = 'Özel gün'
        verbose_name_plural = 'Özel günler'
        ordering = ['pk']

    def __str__(self):
        return self.slug

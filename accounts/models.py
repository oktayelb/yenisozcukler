from django.contrib.auth.models import User
from django.db import models


class LegalTextsAcceptance(models.Model):
    user = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name='legal_texts_acceptances', verbose_name='Kullanıcı',
    )
    texts_updated_on = models.DateField(verbose_name='Metnin tarihi')
    accepted_at = models.DateTimeField(auto_now_add=True, verbose_name='Kabul zamanı')

    class Meta:
        verbose_name = 'Yasal metin onayı'
        verbose_name_plural = 'Yasal metin onayları'
        ordering = ['-accepted_at']
        constraints = [
            models.UniqueConstraint(fields=['user', 'texts_updated_on'], name='one_acceptance_per_text'),
        ]

    def __str__(self):
        return f'{self.user.username}: {self.texts_updated_on:%d.%m.%Y}'

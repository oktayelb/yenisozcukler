from django.db import models

from words.models import Word


class InstagramPost(models.Model):
    word = models.OneToOneField(
        Word, on_delete=models.CASCADE, related_name='instagram_post', verbose_name='Sözcük',
    )
    caption = models.TextField(blank=True, verbose_name='Açıklama')
    media_id = models.CharField(max_length=40, blank=True, verbose_name='Instagram numarası')
    shared_at = models.DateTimeField(auto_now_add=True, verbose_name='Paylaşılma zamanı')

    class Meta:
        verbose_name = 'Paylaşılan sözcük'
        verbose_name_plural = 'Paylaşılanlar'
        ordering = ['-shared_at']

    def __str__(self):
        return self.word.word


class UnsharedWord(Word):
    class Meta:
        proxy = True
        verbose_name = 'Paylaşılacak sözcük'
        verbose_name_plural = 'Paylaşılacak sözcükler'

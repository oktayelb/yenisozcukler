from django.db import models
from django.contrib.auth.models import User

from words.models import Word


class Comment(models.Model):
    user = models.ForeignKey(
        User, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True, 
        related_name='comments',
        db_index=True
    )

    word = models.ForeignKey(Word, on_delete=models.CASCADE, related_name='comments')
    comment = models.CharField(max_length=200, blank=False)
    timestamp = models.DateTimeField(auto_now_add=True)
    
    score = models.IntegerField(default=0, db_index=True)

    class Meta:
        indexes = [
            models.Index(fields=['word', 'timestamp']),
        ]

    def __str__(self):
        return f"{self.user or 'Anonim'}: {self.comment[:20]}"

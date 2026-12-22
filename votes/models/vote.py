from django.contrib.auth.models import User
from django.db import models
from django.db.models import Q


class Vote(models.Model):
    VALUE_CHOICES = [
        (1, 'Like'),
        (-1, 'Dislike'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='votes')
    word = models.ForeignKey('words.Word', on_delete=models.CASCADE, null=True, blank=True, related_name='votes')
    comment = models.ForeignKey('comments.Comment', on_delete=models.CASCADE, null=True, blank=True, related_name='votes')
    value = models.SmallIntegerField(choices=VALUE_CHOICES)
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = [('user', 'word'), ('user', 'comment')]
        constraints = [
            models.CheckConstraint(
                name='vote_has_word_or_comment',
                condition=(
                    Q(word__isnull=False, comment__isnull=True) |
                    Q(word__isnull=True, comment__isnull=False)
                ),
            ),
        ]

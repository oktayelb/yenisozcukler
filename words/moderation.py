from django.db import transaction

from notifications.models import Notification


@transaction.atomic
def reject_word(word, reason):
    word.status = 'rejected'
    word.rejection_reason = reason
    word.save(update_fields=['status', 'rejection_reason'])

    if word.user:
        Notification.objects.create(
            recipient=word.user,
            notification_type='word_rejected',
            word=word,
            message=reason,
        )

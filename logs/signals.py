from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver

from .middleware import invalidate_banned_ips
from .models import BannedIP


@receiver(post_save, sender=BannedIP)
@receiver(post_delete, sender=BannedIP)
def refresh_banned_ips(sender, **kwargs):
    invalidate_banned_ips()

from django.utils import timezone

from color_schemes.models import ColorScheme


def get_live_scheme():
    today = timezone.localdate()
    timed_scheme = (
        ColorScheme.objects
        .filter(starts_on__lte=today, ends_on__gte=today)
        .order_by('-starts_on', '-updated_at')
        .first()
    )
    if timed_scheme:
        return timed_scheme

    permanent_scheme = ColorScheme.objects.filter(ends_on__isnull=True).order_by('-updated_at').first()
    return permanent_scheme or ColorScheme()

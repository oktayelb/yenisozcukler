import json
from datetime import timedelta
from pathlib import Path

from django.utils import timezone

from .models import SpecialDaySetting

SPECIAL_DAYS = json.loads((Path(__file__).parent / 'special_days.json').read_text(encoding='utf-8'))
SPECIAL_DAYS_BY_SLUG = {special_day['slug']: special_day for special_day in SPECIAL_DAYS}
ONE_DAY = timedelta(days=1)


def choose_special_day(request):
    previewed_slug = request.GET.get('kutlama')
    if previewed_slug and request.user.is_staff:
        return prepare(SPECIAL_DAYS_BY_SLUG.get(previewed_slug))
    return get_special_day()


def get_special_day():
    today = timezone.localdate()
    tomorrow = today + ONE_DAY

    remembrances = [day for day in SPECIAL_DAYS if day['remembrance'] and is_on(day, today)]
    celebrations = [day for day in SPECIAL_DAYS if not day['remembrance'] and is_on(day, today)]
    early_celebrations = [day for day in SPECIAL_DAYS if not day['remembrance'] and is_on(day, tomorrow)]

    special_days = remembrances + celebrations + early_celebrations
    if not special_days:
        return None

    hidden_slugs = set(SpecialDaySetting.objects.filter(is_shown=False).values_list('slug', flat=True))
    for special_day in special_days:
        if special_day['slug'] not in hidden_slugs:
            return prepare(special_day)
    return None


def prepare(special_day):
    if special_day and 'first_year' in special_day:
        return {**special_day, 'anniversary': timezone.localdate().year - special_day['first_year']}
    return special_day


def get_period(special_day):
    first_day = timezone.localdate()
    if is_celebrated_on(special_day, first_day):
        while is_celebrated_on(special_day, first_day - ONE_DAY):
            first_day -= ONE_DAY
    else:
        for _ in range(400):
            first_day += ONE_DAY
            if is_celebrated_on(special_day, first_day):
                break
        else:
            return None

    last_day = first_day
    while is_celebrated_on(special_day, last_day + ONE_DAY):
        last_day += ONE_DAY
    return first_day, last_day


def is_celebrated_on(special_day, day):
    if is_on(special_day, day):
        return True
    return not special_day['remembrance'] and is_on(special_day, day + ONE_DAY)


def is_on(special_day, day):
    for days_passed in range(special_day.get('length', 1)):
        first_day = day - timedelta(days=days_passed)
        if f'{first_day:%m-%d}' == special_day.get('date'):
            return True
        if first_day.isoformat() in special_day.get('first_days', []):
            return True
    return False

import json
from datetime import timedelta
from pathlib import Path

from django.utils import timezone

SPECIAL_DAYS = json.loads((Path(__file__).parent / 'special_days.json').read_text(encoding='utf-8'))


def get_special_day():
    today = timezone.localdate()
    tomorrow = today + timedelta(days=1)

    remembrances = [day for day in SPECIAL_DAYS if day['remembrance'] and is_on(day, today)]
    celebrations = [day for day in SPECIAL_DAYS if not day['remembrance'] and is_on(day, today)]
    early_celebrations = [day for day in SPECIAL_DAYS if not day['remembrance'] and is_on(day, tomorrow)]

    special_days = remembrances + celebrations + early_celebrations
    if not special_days:
        return None

    special_day = dict(special_days[0])
    if 'first_year' in special_day:
        special_day['anniversary'] = today.year - special_day['first_year']
    return special_day


def is_on(special_day, day):
    for days_passed in range(special_day.get('length', 1)):
        first_day = day - timedelta(days=days_passed)
        if f'{first_day:%m-%d}' == special_day.get('date'):
            return True
        if first_day.isoformat() in special_day.get('first_days', []):
            return True
    return False

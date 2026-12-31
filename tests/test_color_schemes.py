from datetime import UTC, date, datetime, timedelta
from unittest.mock import patch

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from category.models import Category
from color_schemes.models import ColorScheme
from color_schemes.presets import DEFAULT_PRESET, PRESETS
from color_schemes.utils import get_live_scheme
from kutlak.models import SpecialDaySetting
from logs.ban_pass import challenge_page

from .helpers import _make_approved_word


def add_scheme(preset, starts_on=None, ends_on=None):
    return ColorScheme.objects.create(
        light_preset=preset, dark_preset=preset, starts_on=starts_on, ends_on=ends_on,
    )


class LiveSchemeTests(TestCase):
    def setUp(self):
        self.today = timezone.localdate()

    def live_preset(self, days_later=0):
        day = self.today + timedelta(days=days_later)
        with patch('color_schemes.utils.timezone.localdate', return_value=day):
            return get_live_scheme().light_preset

    def add_timed_scheme(self, preset, starts_in, ends_in):
        return add_scheme(
            preset,
            starts_on=self.today + timedelta(days=starts_in),
            ends_on=self.today + timedelta(days=ends_in),
        )

    def test_default_is_live_when_nothing_is_saved(self):
        self.assertEqual(self.live_preset(), DEFAULT_PRESET)

    def test_last_saved_permanent_scheme_is_live(self):
        older = add_scheme('bordo')
        add_scheme('hat')
        self.assertEqual(self.live_preset(), 'hat')

        older.save()
        self.assertEqual(self.live_preset(), 'bordo')

    def test_timed_scheme_goes_back_when_its_period_ends(self):
        add_scheme('bordo')
        self.add_timed_scheme('yilbasi', starts_in=1, ends_in=3)

        self.assertEqual(self.live_preset(days_later=0), 'bordo')
        self.assertEqual(self.live_preset(days_later=1), 'yilbasi')
        self.assertEqual(self.live_preset(days_later=3), 'yilbasi')
        self.assertEqual(self.live_preset(days_later=4), 'bordo')

    def test_day_changes_at_midnight_in_turkey(self):
        add_scheme('yilbasi', starts_on=date(2027, 1, 1), ends_on=date(2027, 1, 1))

        for utc_time, expected in (
            (datetime(2026, 12, 31, 20, 59, tzinfo=UTC), DEFAULT_PRESET),
            (datetime(2026, 12, 31, 21, 0, tzinfo=UTC), 'yilbasi'),
            (datetime(2027, 1, 1, 20, 59, tzinfo=UTC), 'yilbasi'),
            (datetime(2027, 1, 1, 21, 0, tzinfo=UTC), DEFAULT_PRESET),
        ):
            with self.subTest(utc_time), patch('django.utils.timezone.now', return_value=utc_time):
                self.assertEqual(get_live_scheme().light_preset, expected)

    def test_permanent_scheme_saved_during_a_timed_one_waits_for_its_end(self):
        self.add_timed_scheme('yilbasi', starts_in=-1, ends_in=1)
        add_scheme('hat')

        self.assertEqual(self.live_preset(days_later=1), 'yilbasi')
        self.assertEqual(self.live_preset(days_later=2), 'hat')

    def test_overlapping_timed_scheme_that_started_last_is_live(self):
        self.add_timed_scheme('yilbasi', starts_in=2, ends_in=4)
        self.add_timed_scheme('sonbahar', starts_in=1, ends_in=6)

        self.assertEqual(self.live_preset(days_later=1), 'sonbahar')
        self.assertEqual(self.live_preset(days_later=3), 'yilbasi')
        self.assertEqual(self.live_preset(days_later=5), 'sonbahar')

    def test_last_saved_of_two_schemes_starting_the_same_day_is_live(self):
        older = self.add_timed_scheme('yilbasi', starts_in=0, ends_in=2)
        self.add_timed_scheme('sonbahar', starts_in=0, ends_in=2)
        self.assertEqual(self.live_preset(), 'sonbahar')

        older.save()
        self.assertEqual(self.live_preset(), 'yilbasi')


class PageColorTests(TestCase):
    def setUp(self):
        ordinary_day = patch('kutlak.special_days.get_special_day', return_value=None)
        self.get_special_day = ordinary_day.start()
        self.addCleanup(ordinary_day.stop)
        self.word = _make_approved_word()
        self.category = Category.objects.create(name='Duygu', slug='duygu')

    def assertHasColors(self, response, light_preset, dark_preset):
        html = response.content.decode()
        self.assertIn(f":root {{ --bg-color: {PRESETS[light_preset]['light']['paper']};", html)
        self.assertIn(f"body.dark-mode {{ --bg-color: {PRESETS[dark_preset]['dark']['paper']};", html)

    def test_special_day_wins_over_every_scheme_and_leaves_them_untouched(self):
        today = timezone.localdate()
        add_scheme('bordo')
        add_scheme('hat', starts_on=today, ends_on=today)
        self.get_special_day.return_value = {
            'slug': 'cumhuriyet', 'greeting': 'Cumhuriyet Bayramı kutlu olsun', 'anniversary': 104,
            'paper': '#f7f0ec', 'accent': '#a8342f',
        }

        response = self.client.get('/')
        self.assertContains(response, ':root { --bg-color: #f7f0ec;')
        self.assertContains(response, 'Cumhuriyet Bayramı kutlu olsun')
        self.assertContains(response, '104<small>yıl</small>')
        self.assertContains(response, '/static/kutlak/cumhuriyet/scene.webp')

        self.get_special_day.return_value = None
        response = self.client.get('/')
        self.assertHasColors(response, 'hat', 'hat')
        self.assertNotContains(response, 'special-day')

    def test_birthday_cake_has_a_candle_for_each_digit_of_the_age(self):
        self.get_special_day.return_value = {
            'slug': 'dogum-gunu', 'greeting': 'Doğum günümüz kutlu olsun', 'anniversary': 12,
            'paper': '#f8f3ec', 'accent': '#7f6a6a',
        }

        html = self.client.get('/').content.decode()
        first_candle = html.index('/static/kutlak/dogum-gunu/mum-1.webp')
        second_candle = html.index('/static/kutlak/dogum-gunu/mum-2.webp')
        self.assertLess(first_candle, second_candle)
        self.assertEqual(html.count('/mum-'), 2)
        self.assertNotIn('<small>yıl</small>', html)

    def test_only_staff_can_preview_a_special_day(self):
        self.assertNotContains(self.client.get('/?kutlama=cumhuriyet'), 'special-day')

        self.client.force_login(User.objects.create_superuser(username='yonetici', password='pass123'))
        self.assertContains(self.client.get('/?kutlama=cumhuriyet'), '/static/kutlak/cumhuriyet/scene.webp')
        self.get_special_day.return_value = {
            'slug': 'zafer', 'greeting': 'Zafer Bayramı kutlu olsun', 'paper': '#f5f0e6', 'accent': '#9a3b33',
        }
        self.assertNotContains(self.client.get('/?kutlama=yok'), 'special-day')

    def test_every_styled_page_carries_the_live_colors(self):
        ColorScheme.objects.create(light_preset='bordo', dark_preset='hat')

        self.assertHasColors(self.client.get('/'), 'bordo', 'hat')
        self.assertHasColors(self.client.get('/kategori/duygu/'), 'bordo', 'hat')
        self.assertHasColors(self.client.get(f'/sozcuk/{self.word.slug}/'), 'bordo', 'hat')
        self.assertHasColors(
            self.client.get(f'/sozcuk/{self.word.slug}/', headers={'user-agent': 'Googlebot'}), 'bordo', 'hat',
        )
        self.assertHasColors(challenge_page('/'), 'bordo', 'hat')

    def test_change_is_visible_on_the_next_request(self):
        scheme = add_scheme('bordo')
        self.assertHasColors(self.client.get('/'), 'bordo', 'bordo')

        scheme.dark_preset = 'yilbasi'
        scheme.save()
        self.assertHasColors(self.client.get('/'), 'bordo', 'yilbasi')

        scheme.delete()
        self.assertHasColors(self.client.get('/'), DEFAULT_PRESET, DEFAULT_PRESET)

    def test_removed_preset_does_not_break_the_site(self):
        add_scheme('artik-olmayan-duzen')
        self.assertHasColors(self.client.get('/'), DEFAULT_PRESET, DEFAULT_PRESET)

    def test_only_the_home_page_can_be_framed_and_only_by_the_site(self):
        self.assertEqual(self.client.get('/').headers['X-Frame-Options'], 'SAMEORIGIN')
        self.assertEqual(self.client.get('/kategori/duygu/').headers['X-Frame-Options'], 'DENY')


class ColorSchemeAdminTests(TestCase):
    def setUp(self):
        self.client.force_login(User.objects.create_superuser('yonetici', password='x'))
        self.add_url = reverse('admin:color_schemes_colorscheme_add')

    def submit(self, starts_on='', ends_on=''):
        return self.client.post(self.add_url, {
            'light_preset': 'bordo',
            'dark_preset': 'hat',
            'starts_on': starts_on,
            'ends_on': ends_on,
        })

    def test_form_offers_30_presets_and_starts_from_the_live_scheme(self):
        ColorScheme.objects.create(light_preset='bordo', dark_preset='hat')
        response = self.client.get(self.add_url)

        self.assertEqual(len(PRESETS), 30)
        for slug in PRESETS:
            self.assertContains(response, f'data-preset="{slug}" data-mode="both"')
        self.assertEqual(response.context['adminform'].form.initial['light_preset'], 'bordo')
        self.assertEqual(response.context['adminform'].form.initial['dark_preset'], 'hat')

    def test_scheme_without_days_is_permanent(self):
        self.submit()
        scheme = ColorScheme.objects.get()
        self.assertIsNone(scheme.starts_on)
        self.assertIsNone(scheme.ends_on)
        self.assertEqual(get_live_scheme(), scheme)

    def test_scheme_with_only_an_end_starts_today(self):
        today = timezone.localdate()
        self.submit(ends_on=today.isoformat())
        scheme = ColorScheme.objects.get()
        self.assertEqual(scheme.starts_on, today)
        self.assertEqual(scheme.ends_on, today)
        self.assertEqual(get_live_scheme(), scheme)

    def test_saved_days_are_still_selected_when_the_form_is_reopened(self):
        self.submit(starts_on='2100-01-02', ends_on='2100-01-31')
        scheme = ColorScheme.objects.get()
        response = self.client.get(reverse('admin:color_schemes_colorscheme_change', args=[scheme.pk]))
        self.assertContains(response, '<input type="date" name="starts_on" value="2100-01-02"')
        self.assertContains(response, '<input type="date" name="ends_on" value="2100-01-31"')

    def test_invalid_periods_are_rejected(self):
        for period in (
            {'starts_on': '2100-01-01'},
            {'starts_on': '2100-01-02', 'ends_on': '2100-01-01'},
            {'ends_on': '2000-01-01'},
        ):
            with self.subTest(period):
                response = self.submit(**period)
                self.assertIn('ends_on', response.context['adminform'].form.errors)
        self.assertFalse(ColorScheme.objects.exists())

    def test_list_marks_the_live_scheme(self):
        add_scheme('bordo')
        add_scheme('hat', starts_on=timezone.localdate(), ends_on=timezone.localdate() + timedelta(days=1))
        response = self.client.get(reverse('admin:color_schemes_colorscheme_changelist'))
        self.assertContains(response, 'alt="True"', count=1)
        self.assertContains(response, 'Süresiz')


class SpecialDayAdminTests(TestCase):
    def setUp(self):
        self.client.force_login(User.objects.create_superuser(username='yonetici', password='pass123'))
        self.url = reverse('admin:kutlak_specialdaysetting_changelist')
        self.enterContext(patch('kutlak.special_days.timezone.localdate', return_value=date(2027, 5, 19)))

    def test_hidden_day_leaves_its_place_to_the_next_one(self):
        self.assertContains(self.client.get(self.url), '28 Ekim – 29 Ekim 2027')
        self.assertContains(self.client.get('/'), '19 Mayıs kutlu olsun')

        rows = list(SpecialDaySetting.objects.all())
        form = {'form-TOTAL_FORMS': len(rows), 'form-INITIAL_FORMS': len(rows), '_save': 'Kaydet'}
        for index, row in enumerate(rows):
            form[f'form-{index}-id'] = row.pk
            if row.slug != '19-mayis':
                form[f'form-{index}-is_shown'] = 'on'
        self.client.post(self.url, form)
        self.assertContains(self.client.get('/'), 'Kurban Bayramınız kutlu olsun')

        SpecialDaySetting.objects.update(is_shown=False)
        self.assertNotContains(self.client.get('/'), 'special-day')

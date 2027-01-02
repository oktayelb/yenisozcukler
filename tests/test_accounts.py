import json
from datetime import date
from unittest.mock import patch

from django.contrib.auth.hashers import make_password
from django.contrib.auth.models import User
from django.core.cache import cache
from django.test import TestCase, override_settings
from django.urls import reverse

from accounts.legal_texts import must_accept_legal_texts
from accounts.serializers import AuthSerializer

from .helpers import _make_approved_word, _turnstile_fail, _turnstile_ok


class AuthSerializerTests(TestCase):
    def test_valid_data(self):
        s = AuthSerializer(data={'username': 'alice', 'password': 'pass123', 'accepted_legal_texts': True})
        self.assertTrue(s.is_valid(), s.errors)

    def test_password_too_short(self):
        s = AuthSerializer(data={'username': 'alice', 'password': '123', 'cf_turnstile_response': 'tok'})
        self.assertFalse(s.is_valid())
        self.assertIn('password', s.errors)

    def test_password_too_long(self):
        s = AuthSerializer(data={'username': 'alice', 'password': 'a' * 61, 'cf_turnstile_response': 'tok'})
        self.assertFalse(s.is_valid())
        self.assertIn('password', s.errors)

    def test_password_exactly_60_chars(self):
        s = AuthSerializer(data={'username': 'alice', 'password': 'a' * 60, 'accepted_legal_texts': True})
        self.assertTrue(s.is_valid(), s.errors)

    def test_username_too_long(self):
        s = AuthSerializer(data={'username': 'a' * 31, 'password': 'pass123', 'cf_turnstile_response': 'tok'})
        self.assertFalse(s.is_valid())
        self.assertIn('username', s.errors)

    def test_username_anonim_blocked(self):
        s = AuthSerializer(data={'username': 'anonim', 'password': 'pass123', 'cf_turnstile_response': 'tok'})
        self.assertFalse(s.is_valid())

    def test_username_invalid_chars(self):
        s = AuthSerializer(data={'username': 'ali ce!', 'password': 'pass123', 'cf_turnstile_response': 'tok'})
        self.assertFalse(s.is_valid())
        self.assertIn('username', s.errors)


@override_settings(RATELIMIT_ENABLE=False)
class RegisterViewTests(TestCase):

    @patch('core.turnstile.http_requests.post', side_effect=_turnstile_ok)
    def test_register_creates_user_and_logs_in(self, _mock):
        resp = self.client.post(
            reverse('register'),
            data=json.dumps({
                'username': 'newuser', 'password': 'Gecerli-Parola-42',
                'accepted_legal_texts': True, 'cf_turnstile_response': 'tok',
            }),
            content_type='application/json',
        )
        self.assertEqual(resp.status_code, 201)
        self.assertFalse(must_accept_legal_texts(User.objects.get(username='newuser')))

    @patch('core.turnstile.http_requests.post', side_effect=_turnstile_ok)
    def test_register_without_accepting_the_legal_texts(self, _mock):
        resp = self.client.post(
            reverse('register'),
            data=json.dumps({'username': 'newuser', 'password': 'Gecerli-Parola-42', 'cf_turnstile_response': 'tok'}),
            content_type='application/json',
        )
        self.assertEqual(resp.status_code, 400)
        self.assertIn('yasal metinleri', resp.json()['error'])
        self.assertFalse(User.objects.filter(username='newuser').exists())

    @patch('core.turnstile.http_requests.post', side_effect=_turnstile_ok)
    def test_register_duplicate_username(self, _mock):
        User.objects.create_user(username='existing', password='pass123')
        resp = self.client.post(
            reverse('register'),
            data=json.dumps({'username': 'existing', 'password': 'pass123', 'accepted_legal_texts': True, 'cf_turnstile_response': 'tok'}),
            content_type='application/json',
        )
        self.assertEqual(resp.status_code, 400)

    @patch('core.turnstile.http_requests.post', side_effect=_turnstile_ok)
    def test_register_duplicate_username_case_insensitive(self, _mock):
        User.objects.create_user(username='Alice', password='pass123')
        resp = self.client.post(
            reverse('register'),
            data=json.dumps({'username': 'alice', 'password': 'pass123', 'accepted_legal_texts': True, 'cf_turnstile_response': 'tok'}),
            content_type='application/json',
        )
        self.assertEqual(resp.status_code, 400)

    @patch('core.turnstile.http_requests.post', side_effect=_turnstile_fail)
    def test_register_captcha_failure(self, _mock):
        resp = self.client.post(
            reverse('register'),
            data=json.dumps({'username': 'user2', 'password': 'pass123', 'cf_turnstile_response': 'bad'}),
            content_type='application/json',
        )
        self.assertEqual(resp.status_code, 400)
        self.assertFalse(User.objects.filter(username='user2').exists())

@override_settings(RATELIMIT_ENABLE=False)
class LegalTextsUpdateTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(username='uye', password='pass123')

    def assertUpdateWindow(self, is_shown):
        for path in ('/', '/sozcuk/olmayan-sozcuk/'):
            page = self.client.get(path).content.decode()
            self.assertEqual('id="legalTextsUpdateModal"' in page, is_shown, path)

    def test_visitor_does_not_see_the_window(self):
        self.assertUpdateWindow(False)

    def test_member_sees_the_window_until_accepting(self):
        self.client.force_login(self.user)
        self.assertUpdateWindow(True)

        for _ in range(2):
            self.assertEqual(self.client.post(reverse('accept_legal_texts')).status_code, 200)

        self.assertUpdateWindow(False)
        self.assertEqual(self.user.legal_texts_acceptances.count(), 1)

    def test_window_returns_after_the_next_update(self):
        self.client.force_login(self.user)
        self.client.post(reverse('accept_legal_texts'))

        with patch('accounts.legal_texts.LEGAL_TEXTS_UPDATED_ON', date(2030, 5, 6)):
            self.assertUpdateWindow(True)
            self.assertContains(self.client.get('/'), 'Son güncelleme: 6 Mayıs 2030')
            self.client.post(reverse('accept_legal_texts'))
            self.assertUpdateWindow(False)

        self.assertEqual(self.user.legal_texts_acceptances.count(), 2)

    def test_visitor_cannot_accept(self):
        self.assertEqual(self.client.post(reverse('accept_legal_texts')).status_code, 403)


@override_settings(RATELIMIT_ENABLE=False)
class LoginViewTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(username='loginuser', password='correct123')

    @patch('core.turnstile.http_requests.post', side_effect=_turnstile_ok)
    def test_login_success(self, _mock):
        resp = self.client.post(
            reverse('login'),
            data=json.dumps({'username': 'loginuser', 'password': 'correct123', 'cf_turnstile_response': 'tok'}),
            content_type='application/json',
        )
        self.assertEqual(resp.status_code, 200)
        self.assertTrue(resp.json()['success'])

    @patch('core.turnstile.http_requests.post', side_effect=_turnstile_ok)
    def test_login_upgrades_old_pbkdf2_password_to_argon2(self, _mock):
        self.user.password = make_password('correct123', hasher='pbkdf2_sha256')
        self.user.save()

        resp = self.client.post(
            reverse('login'),
            data=json.dumps({'username': 'loginuser', 'password': 'correct123', 'cf_turnstile_response': 'tok'}),
            content_type='application/json',
        )

        self.assertEqual(resp.status_code, 200)
        self.user.refresh_from_db()
        self.assertTrue(self.user.password.startswith('argon2$argon2id$v=19$m=19456,t=2,p=1$'))
        self.assertTrue(self.user.check_password('correct123'))

    @patch('core.turnstile.http_requests.post', side_effect=_turnstile_ok)
    def test_login_wrong_password(self, _mock):
        resp = self.client.post(
            reverse('login'),
            data=json.dumps({'username': 'loginuser', 'password': 'wrong123', 'cf_turnstile_response': 'tok'}),
            content_type='application/json',
        )
        self.assertEqual(resp.status_code, 400)
        self.assertFalse(resp.json()['success'])

    @patch('core.turnstile.http_requests.post', side_effect=_turnstile_ok)
    def test_login_nonexistent_user(self, _mock):
        resp = self.client.post(
            reverse('login'),
            data=json.dumps({'username': 'nobody', 'password': 'pass123', 'cf_turnstile_response': 'tok'}),
            content_type='application/json',
        )
        self.assertEqual(resp.status_code, 400)

class LoginRateLimitTests(TestCase):

    def setUp(self):
        cache.clear()
        self.addCleanup(cache.clear)

    def _login(self, username):
        return self.client.post(
            reverse('login'),
            data=json.dumps({'username': username, 'password': 'wrong123'}),
            content_type='application/json',
        )

    def test_one_ip_trying_many_usernames_is_blocked(self):
        with patch('django_ratelimit.core.time.time', return_value=1_800_000_000):
            for number in range(20):
                self.assertEqual(self._login(f'user{number}').status_code, 400)
            self.assertEqual(self._login('user20').status_code, 429)

    def test_one_username_is_blocked_after_five_attempts(self):
        with patch('django_ratelimit.core.time.time', return_value=1_800_000_000):
            for _ in range(5):
                self.assertEqual(self._login('user').status_code, 400)
            self.assertEqual(self._login('user').status_code, 429)


@override_settings(RATELIMIT_ENABLE=False)
class ChangePasswordTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(username='pwuser', password='correct123')
        self.client.force_login(self.user)

    def _patch(self, current, new):
        return self.client.patch(
            reverse('change_password'),
            data=json.dumps({'current_password': current, 'new_password': new}),
            content_type='application/json',
        )

    def test_successful_change(self):
        resp = self._patch('correct123', 'newpass456')
        self.assertEqual(resp.status_code, 200)
        self.assertTrue(resp.json()['success'])

    def test_wrong_current_password(self):
        resp = self._patch('wrongpass', 'newpass456')
        self.assertEqual(resp.status_code, 400)

    def test_new_password_too_short(self):
        resp = self._patch('correct123', '12345')
        self.assertEqual(resp.status_code, 400)

    def test_new_password_too_long(self):
        resp = self._patch('correct123', 'a' * 61)
        self.assertEqual(resp.status_code, 400)

    def test_current_password_too_long_rejected(self):
        resp = self._patch('a' * 61, 'newpass456')
        self.assertEqual(resp.status_code, 400)

    def test_session_preserved_after_change(self):
        self._patch('correct123', 'newpass456')
        resp = self.client.get(reverse('get_user_profile'))
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()['username'], 'pwuser')

    def test_anonymous_cannot_change_password(self):
        self.client.logout()
        resp = self._patch('correct123', 'newpass456')
        self.assertEqual(resp.status_code, 403)

@override_settings(RATELIMIT_ENABLE=False)
class UserProfileTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(username='profuser', password='pass123')
        _make_approved_word(user=self.user, word='kelime1', definition='tanim', score=5)

    def test_own_profile_when_authenticated(self):
        self.client.force_login(self.user)
        resp = self.client.get(reverse('get_user_profile'))
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data['username'], 'profuser')
        self.assertEqual(data['word_count'], 1)
        self.assertEqual(data['total_score'], 5)

    def test_profile_by_username_param(self):
        resp = self.client.get(reverse('get_user_profile'), {'username': 'profuser'})
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()['username'], 'profuser')

    def test_profile_404_for_unknown_user(self):
        resp = self.client.get(reverse('get_user_profile'), {'username': 'nobody'})
        self.assertEqual(resp.status_code, 404)

    def test_unauthenticated_no_username_param_returns_404(self):
        resp = self.client.get(reverse('get_user_profile'))
        self.assertEqual(resp.status_code, 404)


class AdminLoginFormTests(TestCase):

    def setUp(self):
        self.admin_user = User.objects.create_superuser(
            username='patron', email='', password='Cok-Gizli-1234',
        )

    def test_admin_login_form_redirects_home_without_logging_in(self):
        resp = self.client.post(
            reverse('admin:login'),
            {'username': 'patron', 'password': 'Cok-Gizli-1234'},
        )
        self.assertRedirects(resp, '/', fetch_redirect_response=False)
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_anonymous_admin_visit_ends_on_home(self):
        resp = self.client.get(reverse('admin:index'), follow=True)
        self.assertEqual(resp.redirect_chain[-1][0], '/')

    def test_staff_logged_in_on_site_can_open_admin(self):
        self.client.force_login(self.admin_user)
        resp = self.client.get(reverse('admin:index'))
        self.assertEqual(resp.status_code, 200)

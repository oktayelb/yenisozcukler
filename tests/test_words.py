import json
import time
from unittest.mock import patch

from django.contrib.auth.models import User
from django.core.cache import cache
from django.db import IntegrityError, connection, transaction
from django.test import TestCase, TransactionTestCase, override_settings
from django.urls import reverse

from category.models import Category
from comments.models import Comment
from comments.serializers import CommentCreateSerializer
from core.text import turkish_index_letter, turkish_sort_key
from core.turnstile import TURNSTILE_PASS_SECONDS, TURNSTILE_SESSION_KEY
from notifications.models import Notification
from votes.models import Vote
from words.models import Word
from words.serializers import WordCreateSerializer

from .helpers import _make_approved_word, _make_pending_word, _turnstile_fail, _turnstile_ok


@override_settings(RATELIMIT_ENABLE=False)
class AuthorTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(username='alice', password='pass123')
        self.word = _make_approved_word(user=self.user)
        self.comment = Comment.objects.create(word=self.word, user=self.user, comment='iyi')

    def _get_authors(self):
        word = self.client.get(reverse('get_word_by_slug', args=[self.word.slug])).json()['word']
        comments = self.client.get(reverse('get_comments', args=[self.word.id])).json()['comments']
        return word['author'], comments[0]['author']

    def test_author_is_username(self):
        self.assertEqual(self._get_authors(), ('alice', 'alice'))

    def test_deleted_users_content_has_no_author(self):
        self.user.delete()
        self.assertEqual(self._get_authors(), (None, None))

    def test_word_page_shows_anonim_without_author(self):
        self.user.delete()
        response = self.client.get(f'/sozcuk/{self.word.slug}/', HTTP_USER_AGENT='Googlebot')
        self.assertContains(response, 'Yazar: Anonim')


class WordSlugTests(TestCase):

    def _create_word(self):
        serializer = WordCreateSerializer(data={
            'word': 'çağrı', 'definition': 'tanım', 'example': 'örnek.', 'etymology': 'köken',
        })
        serializer.is_valid(raise_exception=True)
        return serializer.save()

    def test_same_word_gets_numbered_slug(self):
        self.assertEqual(self._create_word().slug, 'cagri')
        self.assertEqual(self._create_word().slug, 'cagri2')


class ForeignWordTests(TestCase):

    def setUp(self):
        self.word = _make_approved_word()

    def test_foreign_word_is_not_sent_to_visitors(self):
        Word.objects.filter(pk=self.word.pk).update(foreign_word='stalker')

        for url in (
            reverse('get_words'),
            reverse('get_word_by_slug', args=[self.word.slug]),
            f'/sozcuk/{self.word.slug}/',
        ):
            self.assertNotContains(self.client.get(url), 'stalker')

    def test_admin_can_fill_it_in(self):
        self.client.force_login(User.objects.create_superuser(username='yonetici', password='pass123'))

        self.client.post(reverse('admin:words_word_change', args=[self.word.pk]), {
            'word': self.word.word, 'slug': self.word.slug, 'definition': self.word.definition,
            'example': self.word.example, 'etymology': self.word.etymology, 'foreign_word': ' Spoiler ',
            'status': 'approved', 'score': 0,
        })

        self.word.refresh_from_db()
        self.assertEqual(self.word.foreign_word, 'spoiler')


class ChangeAuthorAdminActionTests(TestCase):

    def setUp(self):
        self.admin_user = User.objects.create_superuser(username='yonetici', password='pass123')
        self.original_author = User.objects.create_user(username='alice', password='pass123')
        self.word = _make_approved_word(user=self.original_author)
        self.client.force_login(self.admin_user)

    def _change_author(self, new_author_name):
        response = self.client.post(reverse('admin:words_word_changelist'), {
            'action': 'change_author',
            'apply': 'yes',
            'new_author_name': new_author_name,
            '_selected_action': [self.word.pk],
        })
        self.assertEqual(response.status_code, 302)
        self.word.refresh_from_db()

    def test_links_registered_user(self):
        new_author = User.objects.create_user(username='bob', password='pass123')
        self._change_author('Bob')
        self.assertEqual(self.word.user, new_author)

    def test_anonim_removes_author(self):
        self._change_author('Anonim')
        self.assertIsNone(self.word.user)

    def test_unknown_username_changes_nothing(self):
        self._change_author('kimse')
        self.assertEqual(self.word.user, self.original_author)


class RejectWordsAdminActionTests(TestCase):

    def setUp(self):
        self.author = User.objects.create_user(username='alice', password='pass123')
        self.word = _make_pending_word(user=self.author)
        self.client.force_login(User.objects.create_superuser(username='yonetici', password='pass123'))
        self.url = reverse('admin:words_word_changelist') + '?status__exact=pending'

    def _reject(self, **fields):
        data = {'action': 'reject_words', '_selected_action': [self.word.pk]}
        data.update(fields)
        return self.client.post(self.url, data, follow=True)

    def test_first_step_shows_form_and_changes_nothing(self):
        response = self._reject()
        self.assertContains(response, 'name="rejection_reason"')
        self.word.refresh_from_db()
        self.assertEqual(self.word.status, 'pending')

    def test_custom_reason_rejects_and_notifies_author(self):
        response = self._reject(apply='yes', rejection_reason='__custom__', custom_reason='Yazım hatası.')
        self.assertContains(response, '1 word(s) rejected.')
        self.word.refresh_from_db()
        self.assertEqual(self.word.status, 'rejected')
        self.assertEqual(self.word.rejection_reason, 'Yazım hatası.')
        self.assertEqual(self.author.notifications.get().message, 'Yazım hatası.')

    def test_empty_custom_reason_changes_nothing(self):
        self._reject(apply='yes', rejection_reason='__custom__', custom_reason=' ')
        self.word.refresh_from_db()
        self.assertEqual(self.word.status, 'pending')


class WordCreateSerializerTests(TestCase):

    def setUp(self):
        self.category = Category.objects.create(
            name='Teknoloji', slug='teknoloji',
            description='Tech', is_active=True,
        )

    def _valid_data(self, **overrides):
        data = {
            'word': 'yazılım',
            'definition': 'kodlama sanatı',
            'example': 'yazılım geliştirme zordur.',
            'etymology': 'Türkçe köken',
        }
        data.update(overrides)
        return data

    def test_valid_submission(self):
        s = WordCreateSerializer(data=self._valid_data())
        self.assertTrue(s.is_valid(), s.errors)

    def test_invalid_char_in_word(self):
        s = WordCreateSerializer(data=self._valid_data(word='ya@zılım'))
        self.assertFalse(s.is_valid())
        self.assertIn('word', s.errors)

    def test_punctuation_allowed_in_definition(self):
        s = WordCreateSerializer(data=self._valid_data(definition='tanım (mecazi), bkz. şu.'))
        self.assertTrue(s.is_valid(), s.errors)

    def test_invisible_char_in_definition_rejected(self):
        s = WordCreateSerializer(data=self._valid_data(definition='tanım\u200bgizli'))
        self.assertFalse(s.is_valid())
        self.assertIn('definition', s.errors)

    def test_empty_etymology_rejected(self):
        s = WordCreateSerializer(data=self._valid_data(etymology=''))
        self.assertFalse(s.is_valid())
        self.assertIn('etymology', s.errors)

    def test_visitors_cannot_send_a_foreign_word(self):
        s = WordCreateSerializer(data=self._valid_data(foreign_word='spoiler'))
        self.assertTrue(s.is_valid(), s.errors)
        self.assertEqual(s.save().foreign_word, '')

    def test_category_ids_accepted(self):
        s = WordCreateSerializer(data=self._valid_data(category_ids=[self.category.id]))
        self.assertTrue(s.is_valid(), s.errors)

    def test_word_lowercased_turkish(self):
        s = WordCreateSerializer(data=self._valid_data(word='YAZILIM'))
        self.assertTrue(s.is_valid(), s.errors)
        self.assertEqual(s.validated_data['word'], 'yazılım')

class CommentCreateSerializerTests(TestCase):

    def test_valid_comment(self):
        s = CommentCreateSerializer(data={'word_id': 1, 'comment': 'güzel yorum'})
        self.assertTrue(s.is_valid(), s.errors)

    def test_empty_comment_rejected(self):
        s = CommentCreateSerializer(data={'word_id': 1, 'comment': '   '})
        self.assertFalse(s.is_valid())

    def test_comment_too_long(self):
        s = CommentCreateSerializer(data={'word_id': 1, 'comment': 'a' * 201})
        self.assertFalse(s.is_valid())

    def test_comment_exactly_200_chars(self):
        s = CommentCreateSerializer(data={'word_id': 1, 'comment': 'a' * 200})
        self.assertTrue(s.is_valid(), s.errors)

@override_settings(RATELIMIT_ENABLE=False)
class VoteTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(username='voter', password='pass123')
        self.word = _make_approved_word(user=self.user)

    def _vote(self, action, word_id=None):
        word_id = word_id or self.word.id
        return self.client.post(
            reverse('vote', args=['word', word_id]),
            data=json.dumps({'action': action}),
            content_type='application/json',
        )

    def test_anonymous_cannot_vote(self):
        resp = self._vote('like')
        self.assertEqual(resp.status_code, 403)

    def test_like_increases_score(self):
        self.client.force_login(self.user)
        resp = self._vote('like')
        self.assertEqual(resp.status_code, 200)
        self.word.refresh_from_db()
        self.assertEqual(self.word.score, 1)

    def test_dislike_decreases_score(self):
        self.client.force_login(self.user)
        self._vote('like')
        self._vote('dislike')
        self.word.refresh_from_db()
        self.assertEqual(self.word.score, -1)

    def test_like_twice_toggles_off(self):
        self.client.force_login(self.user)
        self._vote('like')
        self._vote('like')
        self.word.refresh_from_db()
        self.assertEqual(self.word.score, 0)

    def test_owner_has_one_notification_for_the_current_vote(self):
        voter = User.objects.create_user(username='other', password='pass123')
        self.client.force_login(voter)

        self._vote('like')
        self._vote('dislike')
        notification = Notification.objects.get(recipient=self.user, actor=voter)
        self.assertEqual(notification.notification_type, 'word_dislike')

        self._vote('dislike')
        self.assertFalse(Notification.objects.filter(recipient=self.user).exists())

    def test_invalid_action_is_rejected(self):
        self.client.force_login(self.user)
        for action in ['explode', None, ['like']]:
            self.assertEqual(self._vote(action).status_code, 400)

    def test_cannot_vote_pending_word(self):
        self.client.force_login(self.user)
        pending = _make_pending_word(user=self.user)
        resp = self._vote('like', word_id=pending.id)
        self.assertEqual(resp.status_code, 404)

    def test_invalid_action_rejected(self):
        self.client.force_login(self.user)
        resp = self._vote('explode')
        self.assertEqual(resp.status_code, 400)

    def test_comment_vote(self):
        self.client.force_login(self.user)
        comment = Comment.objects.create(word=self.word, user=self.user, comment='yorum')
        resp = self.client.post(
            reverse('vote', args=['comment', comment.id]),
            data=json.dumps({'action': 'like'}),
            content_type='application/json',
        )
        self.assertEqual(resp.status_code, 200)
        comment.refresh_from_db()
        self.assertEqual(comment.score, 1)

    def test_invalid_entity_type(self):
        self.client.force_login(self.user)
        resp = self.client.post(
            reverse('vote', args=['planet', self.word.id]),
            data=json.dumps({'action': 'like'}),
            content_type='application/json',
        )
        self.assertEqual(resp.status_code, 404)

    def test_word_and_comment_votes_stay_separate(self):
        self.client.force_login(self.user)
        comment = Comment.objects.create(word=self.word, user=self.user, comment='yorum')
        Vote.objects.create(user=self.user, comment=comment, value=-1)
        self._vote('like')
        self.assertEqual(self.word.votes.get().value, 1)
        self.assertEqual(comment.votes.get().value, -1)

    def test_vote_needs_exactly_one_target(self):
        comment = Comment.objects.create(word=self.word, user=self.user, comment='yorum')
        with self.assertRaises(IntegrityError), transaction.atomic():
            Vote.objects.create(user=self.user, value=1)
        with self.assertRaises(IntegrityError), transaction.atomic():
            Vote.objects.create(user=self.user, word=self.word, comment=comment, value=1)

    def test_user_cannot_have_two_votes_on_one_word(self):
        Vote.objects.create(user=self.user, word=self.word, value=1)
        with self.assertRaises(IntegrityError), transaction.atomic():
            Vote.objects.create(user=self.user, word=self.word, value=-1)

class RateLimitTests(TestCase):

    def setUp(self):
        cache.clear()
        self.addCleanup(cache.clear)

    def test_request_over_limit_gets_json_429(self):
        url = reverse('add_word')
        for _ in range(5):
            resp = self.client.post(url, data='{}', content_type='application/json')
            self.assertEqual(resp.status_code, 400)

        resp = self.client.post(url, data='{}', content_type='application/json')

        self.assertEqual(resp.status_code, 429)
        self.assertFalse(resp.json()['success'])
        self.assertIn('Çok fazla istek', resp.json()['error'])


@override_settings(RATELIMIT_ENABLE=False)
class AddWordTests(TestCase):

    def _valid_payload(self, **overrides):
        data = {
            'word': 'yenikelime',
            'definition': 'yeni bir kelime',
            'example': 'bu yeni bir kelimedir.',
            'etymology': 'Türkçe',
            'cf_turnstile_response': 'tok',
        }
        data.update(overrides)
        return data

    @patch('core.turnstile.http_requests.post', side_effect=_turnstile_ok)
    def test_anonymous_can_submit_word(self, _mock):
        resp = self.client.post(
            reverse('add_word'),
            data=json.dumps(self._valid_payload()),
            content_type='application/json',
        )
        self.assertEqual(resp.status_code, 200)
        self.assertTrue(resp.json()['success'])
        self.assertEqual(Word.objects.filter(word='yenikelime').count(), 1)

    @patch('core.turnstile.http_requests.post', side_effect=_turnstile_ok)
    def test_submitted_word_is_pending(self, _mock):
        self.client.post(
            reverse('add_word'),
            data=json.dumps(self._valid_payload()),
            content_type='application/json',
        )
        word = Word.objects.get(word='yenikelime')
        self.assertEqual(word.status, 'pending')

    @patch('core.turnstile.http_requests.post', side_effect=_turnstile_ok)
    def test_authenticated_word_linked_to_user(self, _mock):
        user = User.objects.create_user(username='writer', password='pass123')
        self.client.force_login(user)
        self.client.post(
            reverse('add_word'),
            data=json.dumps(self._valid_payload()),
            content_type='application/json',
        )
        word = Word.objects.get(word='yenikelime')
        self.assertEqual(word.user, user)

    @patch('core.turnstile.http_requests.post', side_effect=_turnstile_ok)
    def test_logged_in_user_skips_turnstile(self, turnstile_request):
        user = User.objects.create_user(username='writer', password='pass123')
        self.client.force_login(user)
        payload = self._valid_payload()
        del payload['cf_turnstile_response']

        resp = self.client.post(
            reverse('add_word'),
            data=json.dumps(payload),
            content_type='application/json',
        )

        self.assertEqual(resp.status_code, 200)
        self.assertEqual(Word.objects.get(word='yenikelime').user, user)
        turnstile_request.assert_not_called()

    def test_guest_without_turnstile_token_rejected(self):
        payload = self._valid_payload()
        del payload['cf_turnstile_response']

        resp = self.client.post(
            reverse('add_word'),
            data=json.dumps(payload),
            content_type='application/json',
        )

        self.assertEqual(resp.status_code, 400)
        self.assertFalse(Word.objects.filter(word='yenikelime').exists())

    @patch('core.turnstile.http_requests.post', side_effect=_turnstile_ok)
    def test_invalid_word_rejected(self, _mock):
        resp = self.client.post(
            reverse('add_word'),
            data=json.dumps(self._valid_payload(word='bad@word!')),
            content_type='application/json',
        )
        self.assertEqual(resp.status_code, 400)

@override_settings(RATELIMIT_ENABLE=False)
class TurnstileCheckTests(TestCase):

    def _check_turnstile(self):
        return self.client.post(
            reverse('check_turnstile'),
            data=json.dumps({'cf_turnstile_response': 'tok'}),
            content_type='application/json',
        )

    def _add_word_without_token(self, word='yenikelime'):
        return self.client.post(
            reverse('add_word'),
            data=json.dumps({
                'word': word,
                'definition': 'yeni bir kelime',
                'example': 'bu yeni bir kelimedir.',
                'etymology': 'Türkçe',
            }),
            content_type='application/json',
        )

    @patch('core.turnstile.http_requests.post', side_effect=_turnstile_ok)
    def test_pass_allows_exactly_one_word(self, turnstile_request):
        self.assertEqual(self._check_turnstile().status_code, 200)

        self.assertEqual(self._add_word_without_token('ilksözcük').status_code, 200)
        self.assertEqual(self._add_word_without_token('ikincisözcük').status_code, 400)
        self.assertEqual(turnstile_request.call_count, 1)

    @patch('core.turnstile.http_requests.post', side_effect=_turnstile_fail)
    def test_failed_check_gives_no_pass(self, _mock):
        self.assertEqual(self._check_turnstile().status_code, 400)
        self.assertEqual(self._add_word_without_token().status_code, 400)

    @patch('core.turnstile.http_requests.post', side_effect=_turnstile_ok)
    def test_pass_allows_exactly_one_login(self, turnstile_request):
        User.objects.create_user(username='uye', password='pass123')
        login_data = json.dumps({'username': 'uye', 'password': 'pass123'})
        self._check_turnstile()

        response = self.client.post(reverse('login'), data=login_data, content_type='application/json')
        self.assertEqual(response.status_code, 200)
        self.client.logout()

        response = self.client.post(reverse('login'), data=login_data, content_type='application/json')
        self.assertEqual(response.status_code, 400)
        self.assertEqual(turnstile_request.call_count, 1)

    def test_expired_pass_rejected(self):
        session = self.client.session
        session[TURNSTILE_SESSION_KEY] = time.time() - TURNSTILE_PASS_SECONDS - 1
        session.save()
        self.assertEqual(self._add_word_without_token().status_code, 400)


@override_settings(RATELIMIT_ENABLE=False)
class AddCommentTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(username='commenter', password='pass123')
        self.word = _make_approved_word(user=self.user)

    def test_anonymous_cannot_comment(self):
        resp = self.client.post(
            reverse('add_comment'),
            data=json.dumps({'word_id': self.word.id, 'comment': 'güzel'}),
            content_type='application/json',
        )
        self.assertEqual(resp.status_code, 403)

    def test_authenticated_can_comment(self):
        self.client.force_login(self.user)
        resp = self.client.post(
            reverse('add_comment'),
            data=json.dumps({'word_id': self.word.id, 'comment': 'güzel'}),
            content_type='application/json',
        )
        self.assertEqual(resp.status_code, 201)

    def test_cannot_comment_pending_word(self):
        self.client.force_login(self.user)
        pending = _make_pending_word(user=self.user)
        resp = self.client.post(
            reverse('add_comment'),
            data=json.dumps({'word_id': pending.id, 'comment': 'güzel'}),
            content_type='application/json',
        )
        self.assertEqual(resp.status_code, 404)

    def test_empty_comment_rejected(self):
        self.client.force_login(self.user)
        resp = self.client.post(
            reverse('add_comment'),
            data=json.dumps({'word_id': self.word.id, 'comment': ''}),
            content_type='application/json',
        )
        self.assertEqual(resp.status_code, 400)

@override_settings(RATELIMIT_ENABLE=False)
class GetWordsTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(username='worduser', password='pass123')
        _make_approved_word(user=self.user, word='araba', definition='taşıt')
        _make_approved_word(user=self.user, word='bilgisayar', definition='elektronik cihaz', score=10)
        _make_pending_word(user=self.user)

    def test_only_approved_words_returned(self):
        resp = self.client.get(reverse('get_words'))
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(len(resp.json()['words']), 2)

    def test_search_by_word(self):
        resp = self.client.get(reverse('get_words'), {'search': 'araba'})
        words = resp.json()['words']
        self.assertEqual(len(words), 1)
        self.assertEqual(words[0]['word'], 'araba')

    def test_search_by_definition(self):
        resp = self.client.get(reverse('get_words'), {'search': 'taşıt'})
        self.assertEqual(len(resp.json()['words']), 1)

    def test_search_long_query_does_not_crash(self):
        resp = self.client.get(reverse('get_words'), {'search': 'a' * 60})
        self.assertEqual(resp.status_code, 200)

    def test_rejected_word_is_not_served_by_slug(self):
        word = Word.objects.get(word='araba')
        url = reverse('get_word_by_slug', args=[word.slug])
        self.assertEqual(self.client.get(url).status_code, 200)

        Word.objects.filter(id=word.id).update(status='rejected')
        self.assertEqual(self.client.get(url).status_code, 404)

    def test_invalid_limit_falls_back_to_default(self):
        resp = self.client.get(reverse('get_words'), {'limit': 'abc'})
        self.assertEqual(resp.status_code, 200)

    def test_zero_limit_falls_back_to_default(self):
        resp = self.client.get(reverse('get_words'), {'limit': '0'})
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(len(resp.json()['words']), 2)

    def test_limit_capped_at_50(self):
        resp = self.client.get(reverse('get_words'), {'limit': '999'})
        self.assertEqual(resp.status_code, 200)

    def test_sort_score_desc(self):
        resp = self.client.get(reverse('get_words'), {'sort': 'score_desc'})
        scores = [w['score'] for w in resp.json()['words']]
        self.assertEqual(scores, sorted(scores, reverse=True))

    def test_sort_date_asc(self):
        resp = self.client.get(reverse('get_words'), {'sort': 'date_asc'})
        self.assertEqual(resp.status_code, 200)

    def test_invalid_page_returns_empty(self):
        resp = self.client.get(reverse('get_words'), {'page': '9999'})
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()['words'], [])

@override_settings(RATELIMIT_ENABLE=False)
class GetWordsByUsernameTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(username='myuser', password='pass123')
        _make_approved_word(user=self.user, word='kelime1', definition='tanim')
        _make_pending_word(user=self.user)
        _make_approved_word(word='baskasinin')

    def test_returns_only_approved_words_of_that_user(self):
        resp = self.client.get(reverse('get_words'), {'username': 'MyUser'})
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()['total_count'], 1)
        self.assertEqual(resp.json()['words'][0]['word'], 'kelime1')

    def test_unknown_username_returns_empty_list(self):
        resp = self.client.get(reverse('get_words'), {'username': 'kimse'})
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()['words'], [])


class TurkishSortingTests(TestCase):

    def test_sort_follows_turkish_alphabet(self):
        words = ['zeytin', 'çiçek', 'ılık', 'ince', 'cam', 'öğle', 'ok', 'şeker', 'sabah', 'ünlü', 'uzak']
        words.sort(key=turkish_sort_key)
        self.assertEqual(words, ['cam', 'çiçek', 'ılık', 'ince', 'ok', 'öğle', 'sabah', 'şeker', 'uzak', 'ünlü', 'zeytin'])

    def test_sort_ignores_hyphen_and_case(self):
        words = ['ikizlemek', 'İkizle-', 'Ilgın']
        words.sort(key=turkish_sort_key)
        self.assertEqual(words, ['Ilgın', 'İkizle-', 'ikizlemek'])

    def test_index_letter_uses_turkish_uppercase(self):
        self.assertEqual(turkish_index_letter('ince'), 'İ')
        self.assertEqual(turkish_index_letter('ılık'), 'I')
        self.assertEqual(turkish_index_letter('âdet'), 'A')
        self.assertEqual(turkish_index_letter('-ce'), 'C')
        self.assertEqual(turkish_index_letter('xenon'), '#')


@override_settings(RATELIMIT_ENABLE=False)
class WordIndexTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(username='indexuser', password='pass123')
        _make_approved_word(user=self.user, word='çığıran', definition='ses')
        _make_approved_word(user=self.user, word='bilişke', definition='bilgi')
        _make_approved_word(user=self.user, word='cümbüş', definition='eğlence')
        _make_pending_word(user=self.user)

    def test_lists_approved_words_in_turkish_order(self):
        resp = self.client.get(reverse('get_word_index'))
        self.assertEqual(resp.status_code, 200)
        words = [entry['word'] for entry in resp.json()['words']]
        self.assertEqual(words, ['bilişke', 'cümbüş', 'çığıran'])

    def test_entries_carry_slug_definition_and_letter(self):
        entry = self.client.get(reverse('get_word_index')).json()['words'][2]
        self.assertEqual(entry['letter'], 'Ç')
        self.assertEqual(entry['definition'], 'ses')
        self.assertTrue(entry['slug'])

    def test_newly_approved_word_appears_immediately(self):
        self.client.get(reverse('get_word_index'))
        _make_approved_word(user=self.user, word='armağan', definition='hediye')
        words = [entry['word'] for entry in self.client.get(reverse('get_word_index')).json()['words']]
        self.assertEqual(words[0], 'armağan')


@override_settings(RATELIMIT_ENABLE=False)
class AddWordTransactionTests(TransactionTestCase):

    def _add_word(self):
        return self.client.post(
            reverse('add_word'),
            data=json.dumps({
                'word': 'deneme', 'definition': 'tanım', 'example': 'örnek.', 'etymology': 'köken',
                'cf_turnstile_response': 'token',
            }),
            content_type='application/json',
        )

    def test_turnstile_check_runs_outside_transaction(self):
        in_transaction = []

        def fake_verify(token):
            in_transaction.append(connection.in_atomic_block)
            return True

        with patch('words.views.words.passed_turnstile', side_effect=fake_verify):
            self.assertEqual(self._add_word().status_code, 200)
        self.assertEqual(in_transaction, [False])

    def test_telegram_message_is_sent_outside_transaction(self):
        in_transaction = []

        def fake_send(word):
            in_transaction.append(connection.in_atomic_block)

        with patch('words.views.words.passed_turnstile', return_value=True):
            with patch('words.views.words.send_word', side_effect=fake_send):
                self.assertEqual(self._add_word().status_code, 200)
        self.assertEqual(in_transaction, [False])

    def test_word_is_not_saved_when_its_vote_fails(self):
        self.client.force_login(User.objects.create_user(username='writer', password='pass123'))
        with patch('words.views.words.Vote.objects.create', side_effect=IntegrityError):
            with self.assertRaises(IntegrityError):
                self._add_word()
        self.assertFalse(Word.objects.exists())

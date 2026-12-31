from unittest.mock import MagicMock, patch

import requests
from django.contrib.auth.models import User
from django.test import TestCase, override_settings
from django.urls import reverse

from instagram.client import PREPARATION_SECONDS, PUBLISH_SECONDS
from instagram.models import InstagramPost
from share_cards.links import get_post_card_path

from .helpers import _make_approved_word, _make_pending_word

UNSHARED_WORDS = reverse('admin:instagram_unsharedword_changelist')
SHARED_WORDS = reverse('admin:instagram_instagrampost_changelist')


@override_settings(INSTAGRAM_ACCESS_TOKEN='gizli-anahtar', RATELIMIT_ENABLE=False)
class InstagramTests(TestCase):

    def setUp(self):
        self.answers = {
            'me/assigned_instagram_accounts': {'data': [{'id': '77'}]},
            '77/media': {'id': 'kap-1'},
            'kap-1': {'status_code': 'FINISHED'},
            '77/media_publish': {'id': 'gonderi-1'},
        }
        self.requests = []
        self._patch('instagram.client.requests.request', side_effect=self._answer)
        self.now = 0
        self._patch('instagram.client.time.monotonic', side_effect=lambda: self.now)
        self._patch('instagram.client.time.sleep', side_effect=self._pass_time)

        self.word = _make_approved_word(word='yatıştırmalık', definition='kısa ön uyku')
        self.client.force_login(User.objects.create_superuser('yönetici', password='pass123'))

    def _patch(self, target, **kwargs):
        patcher = patch(target, **kwargs)
        self.addCleanup(patcher.stop)
        return patcher.start()

    def _pass_time(self, seconds):
        self.now += seconds

    def _answer(self, method, url, **kwargs):
        path = url.split('/v27.0/')[1]
        self.requests.append((method, path, kwargs))
        answer = self.answers[path]
        if isinstance(answer, Exception):
            raise answer
        return MagicMock(json=lambda: answer)

    def _sent_paths(self):
        return [path for _, path, _ in self.requests]

    def _share(self, caption='Bir açıklama', word=None):
        url = reverse('admin:instagram_unsharedword_change', args=[(word or self.word).pk])
        return self.client.post(url, {'caption': caption}, follow=True)

    def test_page_shows_the_card_and_a_suggested_caption(self):
        response = self.client.get(reverse('admin:instagram_unsharedword_change', args=[self.word.pk]))

        self.assertContains(response, get_post_card_path(self.word))
        self.assertContains(response, 'yatıştırmalık: kısa ön uyku')
        self.assertEqual(self.requests, [])

    def test_admin_shares_a_word_with_their_own_caption(self):
        response = self._share('İlk satır\r\nİkinci satır')

        self.assertContains(response, 'paylaşıldı')
        _, _, container = self.requests[1]
        self.assertEqual(container['data']['image_url'], f'https://yenisozcukler.com{get_post_card_path(self.word)}')
        self.assertEqual(container['data']['caption'], 'İlk satır\nİkinci satır')
        _, last_path, publication = self.requests[-1]
        self.assertEqual(last_path, '77/media_publish')
        self.assertEqual(publication['data'], {'creation_id': 'kap-1'})
        self.assertEqual(InstagramPost.objects.get().media_id, 'gonderi-1')

    def test_key_is_never_in_the_address(self):
        self._share()

        for _, path, kwargs in self.requests:
            self.assertEqual(kwargs['headers'], {'Authorization': 'Bearer gizli-anahtar'})
            self.assertNotIn('gizli-anahtar', f'{path}{kwargs["params"]}{kwargs["data"]}')

    def test_shared_word_moves_to_the_other_list(self):
        self.assertContains(self.client.get(UNSHARED_WORDS), 'yatıştırmalık')

        self._share()

        self.assertNotContains(self.client.get(UNSHARED_WORDS), 'yatıştırmalık')
        self.assertContains(self.client.get(SHARED_WORDS), 'yatıştırmalık')

    def test_word_is_not_shared_twice(self):
        self._share()
        self.requests.clear()

        response = self._share()

        self.assertContains(response, 'zaten paylaşılmış')
        self.assertEqual(self.requests, [])

    def test_pending_word_cannot_be_shared(self):
        pending_word = _make_pending_word()

        self.assertNotContains(self.client.get(UNSHARED_WORDS), pending_word.word)
        self._share(word=pending_word)

        self.assertEqual(self.requests, [])

    def test_refused_post_keeps_the_word_and_the_caption(self):
        self.answers['77/media'] = {'error': {'message': 'Invalid image', 'code': 100}}

        response = self._share('Özenle yazılmış açıklama')

        self.assertContains(response, 'Invalid image')
        self.assertContains(response, 'Özenle yazılmış açıklama')
        self.assertFalse(InstagramPost.objects.exists())
        self.assertNotIn('77/media_publish', self._sent_paths())

    def test_card_instagram_cannot_read_is_not_published(self):
        self.answers['kap-1'] = {'status_code': 'ERROR', 'status': 'Error: 2207052'}

        self.assertContains(self._share(), '2207052')
        self.assertNotIn('77/media_publish', self._sent_paths())
        self.assertFalse(InstagramPost.objects.exists())

    def test_waiting_for_the_card_has_a_limit(self):
        self.answers['kap-1'] = {'status_code': 'IN_PROGRESS'}

        self.assertContains(self._share(), 'zamanında hazırlayamadı')
        self.assertEqual(self.now, PREPARATION_SECONDS)
        self.assertFalse(InstagramPost.objects.exists())

    def test_silence_before_publishing_lets_the_admin_try_again(self):
        self.answers['77/media'] = requests.ReadTimeout()

        response = self._share()

        self.assertContains(response, 'kartı alma')
        self.assertContains(response, 'ReadTimeout')
        self.assertFalse(InstagramPost.objects.exists())

    def test_instagram_has_enough_time_to_fetch_the_card(self):
        self._share()

        timeouts = {path: kwargs['timeout'] for _, path, kwargs in self.requests}
        self.assertEqual(timeouts['77/media'], PREPARATION_SECONDS)
        self.assertEqual(timeouts['77/media_publish'], PUBLISH_SECONDS)

    def test_silence_while_publishing_does_not_risk_a_second_post(self):
        self.answers['77/media_publish'] = requests.Timeout()

        self.assertContains(self._share(), 'paylaşılmış olabilir')
        self.assertEqual(InstagramPost.objects.get().media_id, '')
        self.assertNotContains(self.client.get(UNSHARED_WORDS), 'yatıştırmalık')

    def test_deleting_the_record_brings_the_word_back(self):
        self._share()
        post = InstagramPost.objects.get()

        self.client.post(reverse('admin:instagram_instagrampost_delete', args=[post.pk]), {'post': 'yes'})

        self.assertContains(self.client.get(UNSHARED_WORDS), 'yatıştırmalık')

    def test_caption_limits(self):
        self.assertContains(self._share('a' * 2201), 'errorlist')
        self.assertContains(self._share('#etiket ' * 31), 'en çok 30 etikete')
        self.assertEqual(self.requests, [])

    @override_settings(INSTAGRAM_ACCESS_TOKEN='')
    def test_page_says_when_instagram_is_not_connected(self):
        response = self.client.get(reverse('admin:instagram_unsharedword_change', args=[self.word.pk]))

        self.assertContains(response, 'Instagram bağlı değil')

    def test_visitors_cannot_share(self):
        self.client.force_login(User.objects.create_user('ziyaretçi', password='pass123'))

        self._share()

        self.assertEqual(self.requests, [])
        self.assertFalse(InstagramPost.objects.exists())

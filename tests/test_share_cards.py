from io import BytesIO

from django.test import TestCase, override_settings
from PIL import Image

from share_cards.drawing import POST_SIZE, PREVIEW_SIZE
from share_cards.links import get_post_card_path, get_preview_card_path
from words.models import Word

from .helpers import _make_approved_word, _make_pending_word

INSTAGRAM_WIDEST_RATIO = 1.91
INSTAGRAM_TALLEST_RATIO = 4 / 5


@override_settings(RATELIMIT_ENABLE=False)
class ShareCardTests(TestCase):

    def assertIsCard(self, response, size):
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'image/jpeg')
        image = Image.open(BytesIO(response.content))
        self.assertEqual(image.format, 'JPEG')
        self.assertEqual(image.size, size)

    def test_word_has_a_post_card_and_a_preview_card(self):
        word = _make_approved_word(word='yatıştırmalık')

        self.assertIsCard(self.client.get(get_post_card_path(word)), POST_SIZE)
        self.assertIsCard(self.client.get(get_preview_card_path(word)), PREVIEW_SIZE)

    def test_post_card_has_a_shape_instagram_accepts(self):
        width, height = POST_SIZE

        self.assertGreaterEqual(width / height, INSTAGRAM_TALLEST_RATIO)
        self.assertLessEqual(width / height, INSTAGRAM_WIDEST_RATIO)

    def test_longest_and_shortest_texts_fit(self):
        longest = _make_approved_word(word='ş' * 50, definition='uzun tanım ' * 27)
        Word.objects.filter(pk=longest.pk).update(example='örnek ' * 33, etymology='köken ' * 33)
        shortest = _make_approved_word(word='o', definition='u')
        Word.objects.filter(pk=shortest.pk).update(example='', etymology='')

        for slug in (longest.slug, shortest.slug):
            self.assertIsCard(self.client.get(f'/sozcuk/{slug}/kart.jpg'), POST_SIZE)
            self.assertIsCard(self.client.get(f'/sozcuk/{slug}/onizleme.jpg'), PREVIEW_SIZE)

    def test_only_approved_words_have_cards(self):
        pending_word = _make_pending_word()

        for path in (f'/sozcuk/{pending_word.slug}/kart.jpg', '/sozcuk/olmayan/onizleme.jpg'):
            self.assertEqual(self.client.get(path).status_code, 404)

    def test_card_address_changes_with_the_text(self):
        word = _make_approved_word()
        old_path = get_post_card_path(word)

        word.definition = 'düzeltilmiş tanım'

        self.assertNotEqual(get_post_card_path(word), old_path)

    def test_shared_link_shows_the_preview_card(self):
        word = _make_approved_word()
        image_tag = f'<meta property="og:image" content="https://yenisozcukler.com{get_preview_card_path(word)}">'

        for user_agent in ('Mozilla/5.0 Firefox/156.0', 'WhatsApp/2.23'):
            response = self.client.get(f'/sozcuk/{word.slug}/', HTTP_USER_AGENT=user_agent)
            self.assertContains(response, image_tag)
            self.assertContains(response, '<meta name="twitter:card" content="summary_large_image">')

    def test_homepage_has_no_word_card(self):
        response = self.client.get('/')

        self.assertNotContains(response, 'og:image')
        self.assertContains(response, '<meta name="twitter:card" content="summary">')

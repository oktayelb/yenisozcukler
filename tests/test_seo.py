from django.test import TestCase

from category.models import Category

from .helpers import _make_approved_word, _make_pending_word

HOME_TITLE = '<title>Yeni Sözcükler - Türkçeye Yeni Sözcükler Türet</title>'
HOME_CANONICAL = '<link rel="canonical" href="https://yenisozcukler.com/">'


class PageLabelTests(TestCase):

    def assertHasHomeLabel(self, response):
        self.assertContains(response, HOME_TITLE)
        self.assertContains(response, HOME_CANONICAL)

    def test_homepage_has_its_own_label(self):
        self.assertHasHomeLabel(self.client.get('/'))

    def test_word_page_is_labelled_with_the_word(self):
        word = _make_approved_word()

        response = self.client.get(f'/sozcuk/{word.slug}/')

        self.assertContains(response, f'<title>{word.word} - Yeni Sözcükler</title>')
        self.assertContains(response, f'<meta name="description" content="{word.definition}">')
        self.assertContains(
            response, f'<link rel="canonical" href="https://yenisozcukler.com/sozcuk/{word.slug}/">',
        )
        self.assertNotContains(response, HOME_CANONICAL)

    def test_pending_word_is_not_revealed(self):
        word = _make_pending_word()

        response = self.client.get(f'/sozcuk/{word.slug}/')

        self.assertHasHomeLabel(response)
        self.assertNotContains(response, word.definition)

    def test_unknown_word_has_the_homepage_label(self):
        self.assertHasHomeLabel(self.client.get('/sozcuk/olmayan-sozcuk/'))

    def test_category_page_is_labelled_with_the_category(self):
        Category.objects.create(name='Deneme', slug='deneme')

        response = self.client.get('/kategori/deneme/')

        self.assertContains(response, '<title>Deneme Sözcükleri - Yeni Sözcükler</title>')
        self.assertContains(response, 'content="Deneme kategorisindeki yeni Türkçe sözcükler."')
        self.assertContains(
            response, '<link rel="canonical" href="https://yenisozcukler.com/kategori/deneme/">',
        )

from zlib import crc32

from django.urls import reverse


def get_post_card_path(word):
    return _get_versioned_path('post_card', word)


def get_preview_card_path(word):
    return _get_versioned_path('preview_card', word)


def _get_versioned_path(url_name, word):
    card_text = '\n'.join([word.word, word.definition, word.etymology, word.example])
    version = crc32(card_text.encode())
    return f'{reverse(url_name, args=[word.slug])}?v={version:08x}'

from core.seo import SITE_URL
from share_cards.links import get_post_card_path

from .client import InstagramError, post_image
from .models import InstagramPost

CAPTION_ENDING = 'Daha fazla yeni sözcük: yenisozcukler.com\n\n#yenisözcükler #türkçe #sözcük'


class AlreadySharedError(Exception):
    pass


def suggest_caption(word):
    return f'{word.word}: {word.definition}\n\n{CAPTION_ENDING}'


def share_word(word, caption):
    post, is_new = InstagramPost.objects.get_or_create(word=word, defaults={'caption': caption})
    if not is_new:
        raise AlreadySharedError

    try:
        post.media_id = post_image(
            image_url=f'{SITE_URL}{get_post_card_path(word)}',
            caption=caption,
            alt_text=f'{word.word}: {word.definition}',
        )
    except InstagramError:
        post.delete()
        raise
    post.save(update_fields=['media_id'])

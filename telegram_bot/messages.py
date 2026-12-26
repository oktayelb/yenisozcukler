import logging
import re

from django.conf import settings

from words.models import REJECTION_REASONS, Word

from . import client

logger = logging.getLogger(__name__)

MAX_REASON_LENGTH = 300
NO_BUTTONS = {'inline_keyboard': []}
REASON_PROMPT_REFERENCE = re.compile(r'#(\d+)-(\d+)$')


def send_word(word):
    if settings.DEBUG or not settings.TELEGRAM_BOT_TOKEN:
        return
    try:
        client.send_message(word_text(word), decision_buttons(word))
    except Exception:
        logger.exception('Telegram message for word #%s was not sent', word.id)


def refresh_word(word_id, message_id, show_reasons=False):
    word = Word.objects.filter(pk=word_id).first()
    if word is None:
        client.edit_message(message_id, 'Bu sözcük silinmiş.', NO_BUTTONS)
    elif word.status != 'pending':
        client.edit_message(message_id, word_text(word), NO_BUTTONS)
    elif show_reasons:
        client.edit_message(message_id, word_text(word), reason_buttons(word))
    else:
        client.edit_message(message_id, word_text(word), decision_buttons(word))


def ask_reason(word_id, message_id):
    word = Word.objects.filter(pk=word_id, status='pending').first()
    if word is None:
        return

    text = (
        f'"{word.word}" için ret sebebini yazın (en fazla {MAX_REASON_LENGTH} karakter).\n'
        f'#{word.id}-{message_id}'
    )
    client.send_message(text, {'force_reply': True})


def read_reason_prompt(text):
    reference = REASON_PROMPT_REFERENCE.search(text)
    if reference is None:
        return None
    return int(reference.group(1)), int(reference.group(2))


def word_text(word):
    author = word.user.username if word.user else 'Anonim'
    categories = ', '.join(category.name for category in word.categories.all())
    lines = [
        f'Sözcük: {word.word}',
        f'Tanım: {word.definition}',
        f'Örnek: {word.example}',
        f'Köken: {word.etymology}',
        f'Kategoriler: {categories or "-"}',
        f'Gönderen: {author}',
        '',
        status_text(word),
    ]
    return '\n'.join(lines)


def status_text(word):
    if word.status == 'approved':
        return '✅ Onaylandı'
    if word.status == 'rejected':
        return f'❌ Reddedildi: {word.rejection_reason}'
    pending_count = Word.objects.filter(status='pending').count()
    return f'⏳ Onay bekliyor (bekleyen sözcük: {pending_count})'


def decision_buttons(word):
    return {'inline_keyboard': [[
        {'text': 'Onayla', 'callback_data': f'approve:{word.id}'},
        {'text': 'Reddet', 'callback_data': f'choose_reason:{word.id}'},
    ]]}


def reason_buttons(word):
    rows = []
    for index, (_, label) in enumerate(REJECTION_REASONS):
        rows.append([{'text': label, 'callback_data': f'reject:{word.id}:{index}'}])
    rows.append([{'text': 'Özel sebep yaz...', 'callback_data': f'write_reason:{word.id}'}])
    rows.append([{'text': 'Vazgeç', 'callback_data': f'cancel:{word.id}'}])
    return {'inline_keyboard': rows}

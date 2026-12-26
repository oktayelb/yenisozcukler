import logging

from django.conf import settings
from django.db import transaction
from django.utils.crypto import constant_time_compare
from django_ratelimit.decorators import ratelimit
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from logs.logger import log_activity
from words.models import REJECTION_REASONS, Word
from words.moderation import reject_word

from . import client, messages

logger = logging.getLogger(__name__)


@ratelimit(key='ip', rate='60/m', method='POST')
@api_view(['POST'])
@permission_classes([AllowAny])
def receive(request):
    if not has_valid_secret(request):
        return Response({'success': False, 'error': 'Geçersiz istek.'}, status=403)

    try:
        handle_update(request)
    except Exception:
        logger.exception('Telegram update could not be handled')
    return Response({'success': True})


def handle_update(request):
    button_press = request.data.get('callback_query')
    message = request.data.get('message')
    if button_press and is_moderator_chat(button_press['message']['chat']):
        handle_button_press(request, button_press)
    elif message and is_moderator_chat(message['chat']):
        handle_reply(request, message)


def has_valid_secret(request):
    secret = settings.TELEGRAM_WEBHOOK_SECRET
    if not secret:
        return False
    received = request.headers.get('X-Telegram-Bot-Api-Secret-Token', '')
    return constant_time_compare(received, secret)


def is_moderator_chat(chat):
    return str(chat['id']) == settings.TELEGRAM_CHAT_ID


def handle_button_press(request, button_press):
    parts = button_press['data'].split(':')
    action = parts[0]
    word_id = parts[1]
    message_id = button_press['message']['message_id']

    if action == 'approve':
        approve(request, word_id)
    elif action == 'reject':
        reason_index = int(parts[2])
        reject(request, word_id, REJECTION_REASONS[reason_index][0])
    elif action == 'write_reason':
        messages.ask_reason(word_id, message_id)

    messages.refresh_word(word_id, message_id, show_reasons=(action == 'choose_reason'))
    client.answer_button_press(button_press['id'])


def handle_reply(request, message):
    prompt = message.get('reply_to_message', {}).get('text', '')
    reference = messages.read_reason_prompt(prompt)
    if reference is None:
        return

    word_id, message_id = reference
    reason = message.get('text', '').strip()
    if not reason or len(reason) > messages.MAX_REASON_LENGTH:
        messages.ask_reason(word_id, message_id)
        return

    reject(request, word_id, reason)
    messages.refresh_word(word_id, message_id)


@transaction.atomic
def approve(request, word_id):
    word = get_pending_word(word_id)
    if word is None:
        return
    word.status = 'approved'
    word.save(update_fields=['status'])
    log_activity(request, detail=f'"{word.word}" (#{word.id}) onaylandı')


@transaction.atomic
def reject(request, word_id, reason):
    word = get_pending_word(word_id)
    if word is None:
        return
    reject_word(word, reason)
    log_activity(request, detail=f'"{word.word}" (#{word.id}) reddedildi: {reason}')


def get_pending_word(word_id):
    return Word.objects.select_for_update().filter(pk=word_id, status='pending').first()

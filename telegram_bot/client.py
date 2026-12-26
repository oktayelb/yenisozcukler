import logging

import requests
from django.conf import settings

logger = logging.getLogger(__name__)

API_URL = 'https://api.telegram.org'
TIMEOUT_SECONDS = 5


def call(method, params):
    url = f'{API_URL}/bot{settings.TELEGRAM_BOT_TOKEN}/{method}'
    try:
        result = requests.post(url, json=params, timeout=TIMEOUT_SECONDS).json()
    except requests.RequestException as error:
        logger.error('Telegram %s failed: %s', method, type(error).__name__)
        return False

    if not result.get('ok'):
        logger.error('Telegram refused %s: %s', method, result.get('description'))
        return False
    return True


def send_message(text, reply_markup):
    return call('sendMessage', {
        'chat_id': settings.TELEGRAM_CHAT_ID,
        'text': text,
        'reply_markup': reply_markup,
        'link_preview_options': {'is_disabled': True},
    })


def edit_message(message_id, text, reply_markup):
    return call('editMessageText', {
        'chat_id': settings.TELEGRAM_CHAT_ID,
        'message_id': message_id,
        'text': text,
        'reply_markup': reply_markup,
        'link_preview_options': {'is_disabled': True},
    })


def answer_button_press(press_id):
    return call('answerCallbackQuery', {'callback_query_id': press_id})


def set_webhook(url):
    return call('setWebhook', {
        'url': url,
        'secret_token': settings.TELEGRAM_WEBHOOK_SECRET,
        'allowed_updates': ['message', 'callback_query'],
    })

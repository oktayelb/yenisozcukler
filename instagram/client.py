import logging
import time

import requests
from django.conf import settings

logger = logging.getLogger(__name__)

API_URL = 'https://graph.facebook.com/v27.0'
TIMEOUT_SECONDS = 8
READINESS_CHECKS = 6
SECONDS_BETWEEN_CHECKS = 2


class InstagramError(Exception):
    pass


class NoAnswerError(InstagramError):
    pass


class UnconfirmedPostError(Exception):
    pass


def post_image(image_url, caption, alt_text):
    account_id = _get_account_id()
    container = _call('POST', f'{account_id}/media', {
        'image_url': image_url,
        'caption': caption,
        'alt_text': alt_text,
    })
    _wait_until_ready(container['id'])
    return _publish(account_id, container['id'])


def _get_account_id():
    accounts = _call('GET', 'me/assigned_instagram_accounts', {'fields': 'id'})['data']
    if not accounts:
        raise InstagramError('Anahtar bir Instagram hesabına bağlı değil.')
    return accounts[0]['id']


def _wait_until_ready(container_id):
    for _ in range(READINESS_CHECKS):
        container = _call('GET', container_id, {'fields': 'status_code,status'})
        if container['status_code'] == 'FINISHED':
            return
        if container['status_code'] != 'IN_PROGRESS':
            raise InstagramError(f'Instagram görseli kabul etmedi: {container.get("status")}')
        time.sleep(SECONDS_BETWEEN_CHECKS)
    raise InstagramError('Instagram görseli zamanında hazırlayamadı. Biraz sonra yeniden deneyin.')


def _publish(account_id, container_id):
    try:
        return _call('POST', f'{account_id}/media_publish', {'creation_id': container_id})['id']
    except NoAnswerError as error:
        raise UnconfirmedPostError from error


def _call(method, path, params):
    try:
        result = requests.request(
            method,
            f'{API_URL}/{path}',
            params=params if method == 'GET' else None,
            data=params if method == 'POST' else None,
            headers={'Authorization': f'Bearer {settings.INSTAGRAM_ACCESS_TOKEN}'},
            timeout=TIMEOUT_SECONDS,
        ).json()
    except requests.RequestException as error:
        logger.error('Instagram %s failed: %s', path, type(error).__name__)
        raise NoAnswerError('Instagram yanıt vermedi. Biraz sonra yeniden deneyin.') from error

    if 'error' in result:
        message = result['error'].get('error_user_msg') or result['error'].get('message')
        logger.error('Instagram refused %s: %s', path, message)
        raise InstagramError(f'Instagram kabul etmedi: {message}')
    return result

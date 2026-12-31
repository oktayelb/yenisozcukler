import logging
import time

import requests
from django.conf import settings

logger = logging.getLogger(__name__)

API_URL = 'https://graph.facebook.com/v27.0'
PREPARATION_SECONDS = 20
PUBLISH_SECONDS = 8
SECONDS_BETWEEN_CHECKS = 1


class InstagramError(Exception):
    pass


class NoAnswerError(InstagramError):
    pass


class UnconfirmedPostError(Exception):
    pass


def post_image(image_url, caption, alt_text):
    deadline = time.monotonic() + PREPARATION_SECONDS
    account_id = _get_account_id(deadline)
    container_id = _send_card(account_id, image_url, caption, alt_text, deadline)
    _wait_until_ready(container_id, deadline)
    return _publish(account_id, container_id)


def _get_account_id(deadline):
    answer = _call(
        'hesabı bulma', 'GET', 'me/assigned_instagram_accounts', {'fields': 'id'}, _seconds_until(deadline),
    )
    accounts = answer['data']
    if not accounts:
        raise InstagramError('Anahtar bir Instagram hesabına bağlı değil.')
    return accounts[0]['id']


def _send_card(account_id, image_url, caption, alt_text, deadline):
    card = {'image_url': image_url, 'caption': caption, 'alt_text': alt_text}
    return _call('kartı alma', 'POST', f'{account_id}/media', card, _seconds_until(deadline))['id']


def _wait_until_ready(container_id, deadline):
    while time.monotonic() < deadline:
        container = _call(
            'kartı hazırlama', 'GET', container_id, {'fields': 'status_code,status'}, _seconds_until(deadline),
        )
        if container['status_code'] == 'FINISHED':
            return
        if container['status_code'] != 'IN_PROGRESS':
            raise InstagramError(f'Instagram görseli kabul etmedi: {container.get("status")}')
        time.sleep(SECONDS_BETWEEN_CHECKS)
    raise InstagramError('Instagram görseli zamanında hazırlayamadı. Biraz sonra yeniden deneyin.')


def _publish(account_id, container_id):
    try:
        container = {'creation_id': container_id}
        return _call('yayımlama', 'POST', f'{account_id}/media_publish', container, PUBLISH_SECONDS)['id']
    except NoAnswerError as error:
        raise UnconfirmedPostError from error


def _seconds_until(deadline):
    return max(1, deadline - time.monotonic())


def _call(step, method, path, params, timeout):
    try:
        result = requests.request(
            method,
            f'{API_URL}/{path}',
            params=params if method == 'GET' else None,
            data=params if method == 'POST' else None,
            headers={'Authorization': f'Bearer {settings.INSTAGRAM_ACCESS_TOKEN}'},
            timeout=timeout,
        ).json()
    except requests.RequestException as error:
        logger.error('Instagram %s failed: %s', path, type(error).__name__)
        raise NoAnswerError(
            f'Instagram "{step}" adımında yanıt vermedi ({type(error).__name__}). '
            'Hiçbir şey paylaşılmadı, yeniden deneyebilirsiniz.'
        ) from error

    if 'error' in result:
        message = result['error'].get('error_user_msg') or result['error'].get('message')
        logger.error('Instagram refused %s: %s', path, message)
        raise InstagramError(f'Instagram "{step}" adımını kabul etmedi: {message}')
    return result

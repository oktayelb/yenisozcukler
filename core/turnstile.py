import logging
import time

import requests as http_requests
from decouple import config
from django.conf import settings
from django_ratelimit.decorators import ratelimit
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

logger = logging.getLogger(__name__)

TURNSTILE_SESSION_KEY = 'turnstile_passed_at'
TURNSTILE_PASS_SECONDS = 10 * 60


def verify_turnstile(token):
    if settings.DEBUG:
        return True
    if not token:
        return False
    try:
        resp = http_requests.post(
            'https://challenges.cloudflare.com/turnstile/v0/siteverify',
            data={'secret': config('CLOUDFLARE_SECRET_KEY'), 'response': token},
            timeout=5,
        )
        result = resp.json()
        if not result.get('success', False):
            logger.warning('Turnstile rejected: %s', result.get('error-codes', []))
        return result.get('success', False)
    except http_requests.RequestException as e:
        logger.error('Turnstile request failed: %s', e)
        return False


def use_turnstile_pass(request):
    passed_at = request.session.pop(TURNSTILE_SESSION_KEY, None)
    if passed_at is None:
        return False
    return time.time() - passed_at < TURNSTILE_PASS_SECONDS


def passed_turnstile(request):
    if use_turnstile_pass(request):
        return True
    return verify_turnstile(request.data.get('cf_turnstile_response'))


@ratelimit(key='ip', rate='10/m', method='POST')
@api_view(['POST'])
@permission_classes([AllowAny])
def check(request):
    if not verify_turnstile(request.data.get('cf_turnstile_response')):
        return Response({'success': False, 'error': 'Lütfen robot olmadığınızı doğrulayın.'}, status=400)

    request.session[TURNSTILE_SESSION_KEY] = time.time()
    return Response({'success': True})

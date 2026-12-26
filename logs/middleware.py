import logging
import time
from datetime import timedelta

from django.http import HttpResponseForbidden
from django.utils import timezone

from core.http import get_client_ip, is_public_ip, is_scanner_path

from . import ban_pass
from .logger import log_activity, record_request
from .models import BannedIP

logger = logging.getLogger(__name__)

EXCLUDED_PATHS = ('/static/', '/favicon.ico')
SCANNER_BAN_DAYS = 7


class ActivityLogMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.path.startswith(EXCLUDED_PATHS):
            return self.get_response(request)

        start = time.perf_counter()
        response = self.get_response(request)
        duration_ms = int((time.perf_counter() - start) * 1000)
        try:
            record_request(request, response, duration_ms)
        except Exception:
            logger.warning('aktivite logu yazılamadı', exc_info=True)
        return response


class BannedIPMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        ip = get_client_ip(request)
        if not BannedIP.active().filter(ip=ip).exists():
            return self.get_response(request)
        if request.path == ban_pass.PATH:
            return self.get_response(request)
        if ban_pass.has_pass(request, ip):
            log_activity(request, detail='Yasaklı IP, doğrulanmış tarayıcı')
            return self.get_response(request)
        log_activity(request, 'blocked', detail='Yasaklı IP')
        return ban_pass.blocked_response(request)


class ScannerTrapMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if not is_scanner_path(request.path) or request.user.is_staff:
            return self.get_response(request)

        ip = get_client_ip(request)
        if is_public_ip(ip):
            ban_ip_for_scanning(ip)
            detail = f'Tarama yolu, IP {SCANNER_BAN_DAYS} gün yasaklandı'
        else:
            detail = 'Tarama yolu'
        log_activity(request, 'blocked', detail=detail)
        return HttpResponseForbidden('Erişim Engellendi.')


def ban_ip_for_scanning(ip):
    if BannedIP.active().filter(ip=ip).exists():
        return
    BannedIP.objects.update_or_create(
        ip=ip,
        defaults={
            'reason': 'Tarama yolu isteği (otomatik)',
            'expires_at': timezone.now() + timedelta(days=SCANNER_BAN_DAYS),
        },
    )

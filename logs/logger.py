import atexit
import logging
import os
import queue
import threading
import time
from datetime import timedelta

from decouple import config
from django.conf import settings
from django.db import (
    DataError, InterfaceError, IntegrityError, OperationalError,
    close_old_connections,
)
from django.utils import timezone
from django.utils.functional import empty

from core.http import clean_ip as _clean_ip, get_client_ip, is_bot, is_scanner_path

logger = logging.getLogger(__name__)


def _env(name, default, cast):
    try:
        return config(name, default=default, cast=cast)
    except Exception:
        logger.warning('%s okunamadı, varsayılan kullanılıyor: %r', name, default)
        return default


_DEFAULTS = {
    'ACTIVITY_LOG_ENABLED': _env('ACTIVITY_LOG_ENABLED', True, bool),
    'ACTIVITY_LOG_QUEUE_SIZE': _env('ACTIVITY_LOG_QUEUE_SIZE', 5000, int),
    'ACTIVITY_LOG_BATCH_SIZE': _env('ACTIVITY_LOG_BATCH_SIZE', 100, int),
    'ACTIVITY_LOG_FLUSH_SECONDS': _env('ACTIVITY_LOG_FLUSH_SECONDS', 2.0, float),
    'ACTIVITY_LOG_EXCLUDE_PREFIXES': ('/static/', '/favicon.ico'),
}

_SENTINEL = object()

_queue = None
_worker = None
_worker_pid = None
_lock = threading.Lock()
_atexit_registered = False

_dropped = 0
_last_drop_warning = 0.0

_consecutive_failures = 0
_MAX_CONSECUTIVE_FAILURES = 5
_PAUSE_MIN_SECONDS = 60.0
_PAUSE_MAX_SECONDS = 3600.0
_paused_until = 0.0
_pause_seconds = _PAUSE_MIN_SECONDS

_SALVAGE_MAX_ATTEMPTS = 32
_SALVAGE_SECONDS = 5.0

_ROW_LEVEL_ERRORS = (IntegrityError, DataError, ValueError, TypeError)
_TRANSIENT_ERRORS = (OperationalError, InterfaceError)
_RETRY_SECONDS = 0.5
_MAX_WRITE_ATTEMPTS = 3

_ACTION_MAX_LENGTH = 24


def setting(name):
    return getattr(settings, name, _DEFAULTS[name])


def is_configured():
    return bool(setting('ACTIVITY_LOG_ENABLED'))


def is_enabled():
    if not is_configured():
        return False
    return _paused_until <= time.monotonic()


def log_activity(request, action=None, detail=None, username=None, user=None,
                 set_default=False):
    req = getattr(request, '_request', request)
    if req is None:
        return
    if action is not None:
        if not (set_default and getattr(req, '_activity_action', None)):
            req._activity_action = str(action)[:_ACTION_MAX_LENGTH]
    if detail is not None:
        req._activity_detail = str(detail)[:200]
    if username is not None:
        req._activity_username = str(username)[:150]
    if user is not None:
        pk = getattr(user, 'pk', None)
        if pk is not None:
            req._activity_user_id = pk
            req._activity_user_is_staff = _is_staff(user)
            if not getattr(req, '_activity_username', ''):
                req._activity_username = str(user)[:150]


URL_ACTION_MAP = {
    'login': 'login',
    'register': 'register',
    'logout': 'logout',
    'add_word': 'word_add',
    'check_word_turnstile': 'word_turnstile',
    'add_comment': 'comment_add',
    'vote': 'vote',
    'add_example': 'example_add',
    'change_password': 'password_change',
    'change_username': 'username_change',
    'mark_notifications_read': 'notifications_read',
    'ban_pass': 'ban_pass',
}


def _resolve_action(request, path):
    explicit = getattr(request, '_activity_action', None)
    if explicit:
        return str(explicit)[:_ACTION_MAX_LENGTH]

    match = getattr(request, 'resolver_match', None)
    if match is not None:
        if (match.app_names and 'admin' in match.app_names) or \
                (match.namespaces and 'admin' in match.namespaces):
            return 'admin'
        mapped = URL_ACTION_MAP.get(match.url_name)
        if mapped:
            return mapped

    if path.startswith('/api/'):
        return 'api'
    return 'page_view'


def _is_staff(user):
    return bool(getattr(user, 'is_staff', False) or getattr(user, 'is_superuser', False))


def _resolve_user(request):
    user_id = getattr(request, '_activity_user_id', None)
    username = getattr(request, '_activity_username', '') or ''
    is_staff = getattr(request, '_activity_user_is_staff', False)
    if user_id is not None and username:
        return user_id, username, is_staff

    user = getattr(request, 'user', None)
    if user is None:
        return user_id, username, is_staff

    resolved = getattr(user, '_wrapped', None) is not empty
    if not resolved and settings.SESSION_COOKIE_NAME not in request.COOKIES:
        return user_id, username, is_staff

    if user.is_authenticated:
        if user_id is None:
            user_id = user.pk
        if not username:
            username = user.get_username()
        is_staff = is_staff or _is_staff(user)
    return user_id, username, is_staff


def record_request(request, response, duration_ms):
    if not is_enabled():
        return
    try:
        user_id, username, is_staff = _resolve_user(request)
        if is_staff:
            return
        path = request.path

        payload = {
            'timestamp': timezone.now(),
            'action': _resolve_action(request, path),
            'user_id': user_id,
            'username': (username or '')[:150],
            'ip': get_client_ip(request),
            'method': request.method[:8] if request.method else '',
            'path': path[:300],
            'query': request.META.get('QUERY_STRING', '')[:200],
            'status_code': (getattr(response, 'status_code', 0) or 0) if response is not None else 500,
            'duration_ms': max(0, duration_ms),
            'detail': getattr(request, '_activity_detail', '')[:200],
            'user_agent': (request.META.get('HTTP_USER_AGENT', '') or '')[:200],
        }
    except Exception:
        logger.warning('activity log payload build failed', exc_info=True)
        return

    enqueue(payload)


def enqueue(payload):
    global _dropped, _last_drop_warning
    try:
        q = _ensure_worker()
        q.put_nowait(payload)
    except queue.Full:
        _dropped += 1
        now = time.monotonic()
        if now - _last_drop_warning > 60:
            _last_drop_warning = now
            logger.warning('activity log queue full, %d kayıt düşürüldü', _dropped)
    except Exception:
        logger.warning('activity log enqueue failed', exc_info=True)


def _ensure_worker():
    global _queue, _worker, _worker_pid, _atexit_registered
    pid = os.getpid()
    worker = _worker
    if worker is not None and _worker_pid == pid and worker.is_alive():
        return _queue

    with _lock:
        if _worker is not None and _worker_pid == pid and _worker.is_alive():
            return _queue
        if _queue is None or _worker_pid != pid:
            _queue = queue.Queue(maxsize=setting('ACTIVITY_LOG_QUEUE_SIZE'))
        if not _atexit_registered:
            atexit.register(_shutdown)
            _atexit_registered = True
        _worker_pid = pid
        _worker = threading.Thread(
            target=_run, args=(_queue,), name='activity-log-writer', daemon=True
        )
        _worker.start()
        return _queue


def _drain(q, batch):
    while True:
        try:
            item = q.get_nowait()
        except queue.Empty:
            return
        if item is not _SENTINEL:
            batch.append(item)


def _run(q):
    batch = []
    deadline = None

    while True:
        try:
            batch_size = setting('ACTIVITY_LOG_BATCH_SIZE')
            flush_seconds = setting('ACTIVITY_LOG_FLUSH_SECONDS')

            if deadline is None:
                timeout = None
            else:
                timeout = max(0.0, deadline - time.monotonic())

            try:
                item = q.get(timeout=timeout)
            except queue.Empty:
                item = None

            if item is _SENTINEL:
                _drain(q, batch)
                _flush(batch)
                return

            if item is None:
                _flush(batch)
                deadline = None
            else:
                batch.append(item)
                if deadline is None:
                    deadline = time.monotonic() + flush_seconds
                if len(batch) >= batch_size:
                    _flush(batch)
                    deadline = None
        except Exception:
            logger.warning('activity log writer döngüsü hata verdi', exc_info=True)
            del batch[:]
            deadline = None
            time.sleep(1.0)


def _on_write_success():
    global _consecutive_failures, _pause_seconds
    _consecutive_failures = 0
    _pause_seconds = _PAUSE_MIN_SECONDS


def _on_write_failure(exc):
    global _consecutive_failures, _paused_until, _pause_seconds
    _consecutive_failures += 1
    logger.warning('activity log flush failed (%d): %s', _consecutive_failures, exc)
    if _consecutive_failures < _MAX_CONSECUTIVE_FAILURES:
        return
    _paused_until = time.monotonic() + _pause_seconds
    logger.error(
        'activity log %.0f saniye duraklatıldı (art arda %d yazma hatası)',
        _pause_seconds, _consecutive_failures,
    )
    _pause_seconds = min(_pause_seconds * 2, _PAUSE_MAX_SECONDS)
    _consecutive_failures = 0


def _insert(rows, budget):
    from .models import ActivityLog

    if not rows:
        return 0, 0

    budget['attempts'] += 1
    try:
        ActivityLog.objects.bulk_create(rows, batch_size=200)
        return len(rows), 0
    except Exception as exc:
        budget['error'] = exc
        if len(rows) == 1:
            logger.warning('activity log satırı yazılamadı, düşürüldü: %s', exc)
            return 0, 1
        if not isinstance(exc, _ROW_LEVEL_ERRORS):
            return 0, len(rows)
        if budget['attempts'] >= _SALVAGE_MAX_ATTEMPTS or \
                time.monotonic() >= budget['deadline']:
            return 0, len(rows)

    mid = len(rows) // 2
    ok_a, bad_a = _insert(rows[:mid], budget)
    ok_b, bad_b = _insert(rows[mid:], budget)
    return ok_a + ok_b, bad_a + bad_b


BOT_ONLY_PATHS = ('/robots.txt', '/sitemap.xml')


def _looks_like_bot(item):
    path = item.get('path')
    if path in BOT_ONLY_PATHS or is_scanner_path(path):
        return True
    return is_bot(item.get('user_agent', ''))


def _build_row(item):
    from .models import ActivityLog

    try:
        item['ip'] = _clean_ip(item.get('ip'))
        if 'is_bot' not in item:
            item['is_bot'] = _looks_like_bot(item)
        return ActivityLog(**item)
    except Exception as exc:
        logger.warning('activity log payload kurulamadı, düşürüldü: %s', exc)
        return None


def _flush(batch):
    if not batch:
        return

    rows = []
    for item in batch:
        row = _build_row(item)
        if row is not None:
            rows.append(row)
    del batch[:]
    if not rows:
        return
    try:
        written = dropped = 0
        error = None
        for attempt in range(_MAX_WRITE_ATTEMPTS):
            budget = {
                'attempts': 0,
                'deadline': time.monotonic() + _SALVAGE_SECONDS,
                'error': None,
            }
            written, dropped = _insert(rows, budget)
            error = budget['error']
            if written or not isinstance(error, _TRANSIENT_ERRORS):
                break
            if attempt + 1 < _MAX_WRITE_ATTEMPTS:
                close_old_connections()
                time.sleep(_RETRY_SECONDS)

        if dropped:
            logger.warning('activity log: %d satır kurtarılamadı', dropped)
        if written:
            _on_write_success()
        elif error is not None:
            _on_write_failure(error)
    except Exception as exc:
        _on_write_failure(exc)
    finally:
        close_old_connections()


_PRUNE_CHUNK = 2000


def prune_logs(days, chunk=_PRUNE_CHUNK, max_seconds=None):
    from .models import ActivityLog

    cutoff = timezone.now() - timedelta(days=days)
    stop_at = None if max_seconds is None else time.monotonic() + max_seconds
    deleted = 0
    while True:
        ids = list(
            ActivityLog.objects.filter(timestamp__lt=cutoff)
            .values_list('id', flat=True)[:chunk]
        )
        if not ids:
            return deleted, True
        count, _ = ActivityLog.objects.filter(id__in=ids).delete()
        deleted += count
        if len(ids) < chunk:
            return deleted, True
        if stop_at is not None and time.monotonic() >= stop_at:
            return deleted, False


def _shutdown(timeout=5):
    q = _queue
    if q is None:
        return

    worker = _worker
    if worker is None or not worker.is_alive():
        if q.empty():
            return
        q = _ensure_worker()
        worker = _worker
        if worker is None or not worker.is_alive():
            return

    try:
        q.put_nowait(_SENTINEL)
    except queue.Full:
        worker.join(timeout=timeout)
        return
    worker.join(timeout=timeout)


def flush_now(timeout=5):
    _shutdown(timeout)

from core.http import get_client_ip, is_bot, is_scanner_path

from .models import ActivityLog

URL_ACTION_MAP = {
    'login': 'login',
    'register': 'register',
    'logout': 'logout',
    'accept_legal_texts': 'legal_accept',
    'add_word': 'word_add',
    'check_turnstile': 'turnstile_check',
    'add_comment': 'comment_add',
    'vote': 'vote',
    'change_password': 'password_change',
    'change_username': 'username_change',
    'mark_notifications_read': 'notifications_read',
    'ban_pass': 'ban_pass',
    'receive_telegram_update': 'telegram',
    'post_card': 'share_card',
    'preview_card': 'share_card',
}

BOT_ONLY_PATHS = ('/robots.txt', '/sitemap.xml')


def log_activity(request, action=None, detail=None, username=None, user=None):
    request = getattr(request, '_request', request)
    if action is not None:
        request._activity_action = action
    if detail is not None:
        request._activity_detail = detail
    if username is not None:
        request._activity_username = username
    if user is not None:
        request._activity_user = user


def record_request(request, response, duration_ms):
    user = _get_user(request)
    if user is not None and (user.is_staff or user.is_superuser):
        return

    username = getattr(request, '_activity_username', '')
    if user is not None and not username:
        username = user.username
    detail = getattr(request, '_activity_detail', '')
    user_agent = request.META.get('HTTP_USER_AGENT', '')

    ActivityLog.objects.create(
        action=_get_action(request),
        user=user,
        username=username[:150],
        ip=get_client_ip(request),
        method=request.method[:8],
        path=request.path[:300],
        query=request.META.get('QUERY_STRING', '')[:200],
        status_code=response.status_code,
        duration_ms=duration_ms,
        detail=detail[:200],
        user_agent=user_agent[:200],
        is_bot=_is_bot_request(request.path, user_agent),
    )


def _get_user(request):
    user = getattr(request, '_activity_user', None)
    if user is None:
        user = getattr(request, 'user', None)
    if user is None or not user.is_authenticated:
        return None
    return user


def _get_action(request):
    explicit_action = getattr(request, '_activity_action', None)
    if explicit_action is not None:
        return explicit_action

    match = request.resolver_match
    if match is not None:
        if 'admin' in match.namespaces:
            return 'admin'
        if match.url_name in URL_ACTION_MAP:
            return URL_ACTION_MAP[match.url_name]

    if request.path.startswith('/api/'):
        return 'api'
    return 'page_view'


def _is_bot_request(path, user_agent):
    return path in BOT_ONLY_PATHS or is_scanner_path(path) or is_bot(user_agent)

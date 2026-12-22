# accounts/signals.py

from django.contrib.auth.signals import user_logged_in, user_logged_out, user_login_failed
from django.dispatch import receiver

from logs.logger import log_activity



@receiver(user_logged_in)
def log_user_login(sender, request, user, **kwargs):
    log_activity(request, 'login', username=user.get_username(), user=user)


@receiver(user_logged_out)
def log_user_logout(sender, request, user, **kwargs):

    if user is not None:
        log_activity(request, 'logout', username=user.get_username(), user=user)


@receiver(user_login_failed)
def log_user_login_failed(sender, credentials=None, request=None, **kwargs):
    if request is None:
        return
    username = (credentials or {}).get('username') or ''
    log_activity(request, 'login_failed', username=username, set_default=True)

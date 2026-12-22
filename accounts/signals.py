# accounts/signals.py

from django.contrib.auth.signals import user_logged_in, user_logged_out, user_login_failed
from django.dispatch import receiver

from logs.logger import log_activity


# --- AKTİVİTE LOGU SİNYALLERİ ---
# Bunlar sayesinde admin panelinden yapılan çıkışlar da API'dekilerle
# aynı log satırlarına düşer. Sadece request üzerine etiket koyarlar;
# satırı ActivityLogMiddleware yazar.

@receiver(user_logged_in)
def log_user_login(sender, request, user, **kwargs):
    log_activity(request, 'login', username=user.get_username(), user=user)


@receiver(user_logged_out)
def log_user_logout(sender, request, user, **kwargs):
    # `user`'ı açıkça geçiyoruz: bu sinyalden hemen sonra `logout()`
    # request.user'ı AnonymousUser yapıyor ve satır sahipsiz kalıyordu.
    if user is not None:
        log_activity(request, 'logout', username=user.get_username(), user=user)


@receiver(user_login_failed)
def log_user_login_failed(sender, credentials=None, request=None, **kwargs):
    # authenticate() şifre değişikliği gibi başka akışlarda da çağrılır;
    # o view'lar eylemi önceden işaretlediği için set_default=True kullanıyoruz.
    if request is None:
        return
    username = (credentials or {}).get('username') or ''
    log_activity(request, 'login_failed', username=username, set_default=True)

from decouple import config

REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': [
        'rest_framework.authentication.SessionAuthentication',
    ],
    
    'DEFAULT_PERMISSION_CLASSES': [
        'rest_framework.permissions.IsAuthenticated',
    ]
}

RATELIMIT_IP_META_KEY = 'core.http.get_client_ip'
RATELIMIT_VIEW = 'core.http.rate_limited'
RATELIMIT_ENABLE = config('RATELIMIT_ENABLE', default=True, cast=bool)

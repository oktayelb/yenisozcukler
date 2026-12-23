from .base import DEBUG

CSRF_TRUSTED_ORIGINS = [
    'https://yenisozcukler.com',
    'https://www.yenisozcukler.com',
]

SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
SECURE_REFERRER_POLICY = 'strict-origin-when-cross-origin'
SECURE_CONTENT_TYPE_NOSNIFF = True
SESSION_COOKIE_HTTPONLY = True   
SESSION_COOKIE_SAMESITE = 'Strict'  

PASSWORD_HASHERS = [
    'accounts.hashers.OwaspArgon2PasswordHasher',
    'django.contrib.auth.hashers.PBKDF2PasswordHasher',
]


if DEBUG:
    SECURE_SSL_REDIRECT = False
    SESSION_COOKIE_SECURE = False
    CSRF_COOKIE_SECURE = False
else:
    SECURE_SSL_REDIRECT = True
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_HSTS_SECONDS = 31536000 
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_HSTS_PRELOAD = True

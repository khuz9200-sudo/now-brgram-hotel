"""
Django settings for hotel_management project.
"""

from pathlib import Path
from decouple import config
import os

# Build paths inside the project
BASE_DIR = Path(__file__).resolve().parent.parent

# Security settings
SECRET_KEY = config('SECRET_KEY', default='django-insecure-change-this-in-production')
DEBUG = config('DEBUG', default=False, cast=bool)
ALLOWED_HOSTS = config('ALLOWED_HOSTS', default='localhost,127.0.0.1,0.0.0.0,192.168.1.90,*,khuz.site,www.khuz.site,37.41.24.53').split(',')
if DEBUG:
    CSRF_TRUSTED_ORIGINS = config('CSRF_TRUSTED_ORIGINS', default='https://khuz.site,https://www.khuz.site,http://khuz.site,http://www.khuz.site,http://khuz.site:8000,http://www.khuz.site:8000,http://127.0.0.1:8000,http://0.0.0.0:8000,http://192.168.1.90:8000,http://192.168.1.90,http://37.41.24.53,http://37.41.24.53:8000').split(',')
else:
    # In production/DEBUG=False, ensure local IPs are also trusted if needed for internal access
    CSRF_TRUSTED_ORIGINS = config('CSRF_TRUSTED_ORIGINS', default='https://khuz.site,https://www.khuz.site,http://khuz.site,http://www.khuz.site,http://khuz.site:8000').split(',')
    # Append local IPs automatically if not present in config
    local_origins = ['http://127.0.0.1:8000', 'http://localhost:8000', 'http://192.168.1.90:8000', 'http://192.168.1.90']
    for origin in local_origins:
        if origin not in CSRF_TRUSTED_ORIGINS:
            CSRF_TRUSTED_ORIGINS.append(origin)

# Application definition
INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'django.contrib.humanize',
    
    # Third party apps
    'crispy_forms',
    'crispy_bootstrap5',
    'django_filters',
    'import_export',
    'rest_framework',
    'corsheaders',
    
    # Local apps
    'core',
    'accounts',
    'guests',
    'reservations',
    'invoices',
    'expenses',
    'reports',
    'payroll',
]

MIDDLEWARE = [
    'core.middleware.BlockBotsMiddleware',
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'corsheaders.middleware.CorsMiddleware',
    'django.middleware.locale.LocaleMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    'core.middleware.AuditLogMiddleware',
]

ROOT_URLCONF = 'hotel_management.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                'django.template.context_processors.i18n',
                'core.context_processors.settings_context',
            ],
        },
    },
]

WSGI_APPLICATION = 'hotel_management.wsgi.application'

import dj_database_url

# Database Configuration
# Uses DATABASE_URL environment variable (Render sets this automatically)
# Falls back to local MySQL for development
DATABASES = {
    'default': dj_database_url.config(
        default='mysql://root:@127.0.0.1:3306/hotel_db',
        conn_max_age=600,
        ssl_require=False  # Set to True for production if using Postgres externally, Render internal is usually fine
    )
}

# Ensure engine is correct for local MySQL fallback if URL scheme is mysql
if DATABASES['default']['ENGINE'] == 'django.db.backends.mysql':
    DATABASES['default']['OPTIONS'] = {
        'init_command': "SET sql_mode='STRICT_TRANS_TABLES'",
        'charset': 'utf8mb4',
    }


# Previous fallback (SQLite) - keep for emergencies/debugging
# DATABASES = {
#     'default': {
#         'ENGINE': 'django.db.backends.sqlite3',
#         'NAME': BASE_DIR / 'db.sqlite3',
#     }
# }


# Old Configurations (Commented out)
# DATABASES = {
#     'default': {
#         'ENGINE': 'django.db.backends.postgresql',
#         'NAME': 'hotel_management',
#         'USER': 'postgres',
#         'PASSWORD': '',
#         'HOST': '127.0.0.1',
#         'PORT': '5432',
#         'CONN_MAX_AGE': 300,
#     }
# }

# Old SQLite config (kept for reference)
# import dj_database_url
# db_from_env = dj_database_url.config(
#     default=f'sqlite:///{BASE_DIR / "db.sqlite3"}',
#     conn_max_age=600
# )
# DATABASES['default'] = db_from_env

# Custom User Model
AUTH_USER_MODEL = 'accounts.User'

# Password validation
AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'accounts.validators.FourDigitPasswordValidator'},
]

# CSRF and Session settings for local network
CSRF_COOKIE_HTTPONLY = False
CSRF_COOKIE_SAMESITE = 'Lax'
SESSION_COOKIE_SAMESITE = 'Lax'
CSRF_COOKIE_SECURE = False
SESSION_COOKIE_SECURE = False
CSRF_USE_SESSIONS = False
# CSRF_COOKIE_DOMAIN = 'khuz.site'
# SESSION_COOKIE_DOMAIN = 'khuz.site'
CSRF_COOKIE_DOMAIN = None
SESSION_COOKIE_DOMAIN = None

# Allow local/LAN auth during development.
if DEBUG:
    CSRF_COOKIE_DOMAIN = None
    SESSION_COOKIE_DOMAIN = None

# TRUST PROXIES (Fix for Cloudflare/Tunnel CSRF issues)
SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')

# Internationalization
LANGUAGE_CODE = config('LANGUAGE_CODE', default='ar')
TIME_ZONE = config('TIME_ZONE', default='Asia/Muscat')
USE_I18N = True
USE_L10N = False  # Disable localization to force specific formats
USE_TZ = True

# Date formats (Display & Input)
DATE_FORMAT = 'd/m/Y'
DATETIME_FORMAT = 'd/m/Y H:i'
TIME_FORMAT = 'H:i'

DATE_INPUT_FORMATS = [
    '%d/%m/%Y',
    '%Y-%m-%d',
    '%m/%d/%Y',
    '%d-%m-%Y',
]

DATETIME_INPUT_FORMATS = [
    '%d/%m/%Y %H:%M',
    '%Y-%m-%d %H:%M:%S',
    '%Y-%m-%d %H:%M',
]

LANGUAGES = [
    ('ar', 'العربية'),
    ('en', 'English'),
]

LOCALE_PATHS = [
    BASE_DIR / 'locale',
]

# Static files (CSS, JavaScript, Images)
STATIC_URL = '/static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'
STATICFILES_DIRS = [BASE_DIR / 'static']
STATICFILES_STORAGE = 'whitenoise.storage.CompressedManifestStaticFilesStorage'

# Media files
MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

# Upload limits (base64 ID images can be large)
DATA_UPLOAD_MAX_MEMORY_SIZE = config('DATA_UPLOAD_MAX_MEMORY_SIZE', default=20 * 1024 * 1024, cast=int)

# Default primary key field type
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# Crispy Forms
CRISPY_ALLOWED_TEMPLATE_PACKS = "bootstrap5"
CRISPY_TEMPLATE_PACK = "bootstrap5"

# Login URLs
LOGIN_URL = 'accounts:login'
LOGIN_REDIRECT_URL = 'core:dashboard'
LOGOUT_REDIRECT_URL = 'accounts:login'

# Session settings
SESSION_COOKIE_AGE = 86400  # 24 hours
SESSION_SAVE_EVERY_REQUEST = False  # Changed to False to improve performance (avoids DB write on every request)

# CORS settings
CORS_ALLOW_ALL_ORIGINS = DEBUG
CORS_ALLOWED_ORIGINS = [
    'http://127.0.0.1:8000',
    'http://localhost:8000',
    'http://192.168.1.90:8000',
]
CORS_ALLOW_CREDENTIALS = True

# Plustek SecureScan MDB import
PLUSTEK_MDB_PATH = config(
    'PLUSTEK_MDB_PATH',
    default=r'C:\Users\Public\Documents\Plustek-SecureScan\Result.mdb'
)
PLUSTEK_MDB_PATHS = config(
    'PLUSTEK_MDB_PATHS',
    default=r'C:\Users\Public\Documents\Plustek-SecureScan\Result.mdb;C:\Users\Dell\Downloads\Export.mdb;C:\Users\Public\Downloads\Export.mdb;\\IDRIS-SERVER\Users\Public\Downloads\New folder\Export.mdb'
)
PLUSTEK_MDB_TABLE = config('PLUSTEK_MDB_TABLE', default='Result')
PLUSTEK_MDB_DRIVER = config(
    'PLUSTEK_MDB_DRIVER',
    default='Microsoft Access Driver (*.mdb, *.accdb)'
)

# ---------------------------------------------------------------------------
# Compatibility patch
# ---------------------------------------------------------------------------
# Django 4.2 (pinned by requirements.txt) isn't officially compatible with
# Python 3.14. A known symptom is Django admin crashing with:
#   "'super' object has no attribute 'dicts' ..." from django.template.context.
# Prefer using Python 3.10-3.12, or upgrading Django. This is a safe runtime
# shim to keep templates/admin working for the current environment.
try:
    from core.django_compat import patch_django_template_basecontext_copy

    patch_django_template_basecontext_copy()
except Exception:
    # Never block startup due to a best-effort compatibility shim.
    pass
PLUSTEK_IMAGE_DIR = config(
    'PLUSTEK_IMAGE_DIR',
    default=r'\\IDRIS-SERVER\Users\Public\Downloads\New folder'
)

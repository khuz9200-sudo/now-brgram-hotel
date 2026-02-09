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
ALLOWED_HOSTS = config('ALLOWED_HOSTS', default='localhost,127.0.0.1,khuz.site,www.khuz.site').split(',')
CSRF_TRUSTED_ORIGINS = config('CSRF_TRUSTED_ORIGINS', default='https://khuz.site,https://www.khuz.site,http://127.0.0.1:8000').split(',')

# Application definition
INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    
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

# Database
# Railway provides DATABASE_URL - use it if available
import dj_database_url

db_from_env = dj_database_url.config(
    default=f'sqlite:///{BASE_DIR / "db.sqlite3"}',
    conn_max_age=600
)

DATABASES = {
    'default': db_from_env
}

# Custom User Model
AUTH_USER_MODEL = 'accounts.User'

# Password validation
AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

# Internationalization
LANGUAGE_CODE = config('LANGUAGE_CODE', default='ar')
TIME_ZONE = config('TIME_ZONE', default='Asia/Muscat')
USE_I18N = True
USE_L10N = True
USE_TZ = True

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
SESSION_SAVE_EVERY_REQUEST = True

# CORS settings
CORS_ALLOW_ALL_ORIGINS = DEBUG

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


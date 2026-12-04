import os

from django.urls import reverse_lazy
from decouple import config

# Django settings for cbeamd project.

# Build paths inside the project like this: os.path.join(BASE_DIR, ...)
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

DEBUG = config('DEBUG', default=False, cast=bool)

ALLOWED_HOSTS = config('ALLOWED_HOSTS', default='localhost,127.0.0.1', cast=lambda v: [s.strip() for s in v.split(',')])

ADMINS = (
    ('smile', 'smile@c-base.org'),
)

MANAGERS = ADMINS

# Database configuration
DATABASES = {
    'default': {
        'ENGINE': config('DATABASE_ENGINE', default='django.db.backends.sqlite3'),
        'NAME': config('DATABASE_NAME', default=os.path.join(BASE_DIR, 'c-beam.sqlite')),
        'USER': config('DATABASE_USER', default=''),
        'PASSWORD': config('DATABASE_PASSWORD', default=''),
        'HOST': config('DATABASE_HOST', default=''),
        'PORT': config('DATABASE_PORT', default=''),
    },
}

# Local time zone for this installation. Choices can be found here:
# http://en.wikipedia.org/wiki/List_of_tz_zones_by_name
# although not all choices may be available on all operating systems.
# In a Windows environment this must be set to your system time zone.
TIME_ZONE = 'Europe/Berlin'

# Language code for this installation. All choices can be found here:
# http://www.i18nguy.com/unicode/language-identifiers.html
LANGUAGE_CODE = 'en-us'

SITE_ID = 1

# If you set this to False, Django will make some optimizations so as not
# to load the internationalization machinery.
USE_I18N = True

# If you set this to False, Django will not format dates, numbers and
# calendars according to the current locale.
USE_L10N = True

# If you set this to False, Django will not use timezone-aware datetimes.
USE_TZ = True

# Absolute filesystem path to the directory that will hold user-uploaded files.
# Example: "/home/media/media.lawrence.com/media/"
MEDIA_ROOT = ''

# URL that handles the media served from MEDIA_ROOT. Make sure to use a
# trailing slash.
# Examples: "http://media.lawrence.com/media/", "http://example.com/media/"
MEDIA_URL = ''

# Absolute path to the directory static files should be collected to.
# Don't put anything in this directory yourself; store your static files
# in apps' "static/" subdirectories and in STATICFILES_DIRS.
# Example: "/home/media/media.lawrence.com/static/"
STATIC_ROOT = os.path.join(BASE_DIR, 'static_collected')

# URL prefix for static files.
# Example: "http://media.lawrence.com/static/"
STATIC_URL = '/static/'

# Additional locations of static files
STATICFILES_DIRS = [
    os.path.join(BASE_DIR, "cbeamd/static"),
    os.path.join(BASE_DIR, "cbeamd/assets"),
]

# List of finder classes that know how to find static files in
# various locations.
STATICFILES_FINDERS = (
    'django.contrib.staticfiles.finders.FileSystemFinder',
    'django.contrib.staticfiles.finders.AppDirectoriesFinder',
    # 'django.contrib.staticfiles.finders.DefaultStorageFinder',
)

# Make this unique, and don't share it with anybody.
SECRET_KEY = config('SECRET_KEY')

# List of callables that know how to import templates from various sources.

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    # serves STATIC_ROOT itself, so that /static/ works behind a proxy that
    # has no static location (nginx at the station forwards everything to
    # gunicorn, and django alone serves nothing from /static/ with DEBUG off)
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'cbeamd.middleware.RequestLoggingMiddleware',
    'cbeamd.middleware.SecurityLoggingMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'cbeamd.urls'

# Python dotted path to the WSGI application used by Django's runserver.
WSGI_APPLICATION = 'cbeamd.wsgi.application'

INSTALLED_APPS = (
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.sites',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'cbeamd',
    # 'jsonrpc',  # Temporarily disabled for testing
    'rest_framework',
    'drf_spectacular',
    'bootstrap3',
    'django.contrib.admin',
    'webpack_loader',
    # "fcm_django",
)


REST_FRAMEWORK = {
    # bearer first, so that an unauthenticated request is answered 401 with a
    # Bearer challenge instead of session auth's 403
    'DEFAULT_AUTHENTICATION_CLASSES': [
        'cbeamd.oauth.OAuth2BearerAuthentication',
        'rest_framework.authentication.SessionAuthentication',
    ],
    'DEFAULT_SCHEMA_CLASS': 'drf_spectacular.openapi.AutoSchema',
    'DEFAULT_VERSIONING_CLASS': 'rest_framework.versioning.URLPathVersioning',
    'DEFAULT_VERSION': 'v1',
    'ALLOWED_VERSIONS': ['v1'],
    'VERSION_PARAM': 'version',
}

# oauth2 resource server — see cbeamd/oauth.py. the c-base identity provider
# (django-oauth-toolkit) issues the tokens; c-beam validates them. a blank
# issuer disables bearer authentication.
OAUTH_ISSUER = config('OAUTH_ISSUER', default='')
OAUTH_JWKS_URL = config('OAUTH_JWKS_URL', default='')          # default: <issuer>/.well-known/jwks.json
OAUTH_AUDIENCE = config('OAUTH_AUDIENCE', default='')          # optional, enforced when set
OAUTH_REQUIRED_SCOPE = config('OAUTH_REQUIRED_SCOPE', default='')
OAUTH_USERNAME_CLAIM = config('OAUTH_USERNAME_CLAIM', default='preferred_username')
# rfc 7662 fallback for opaque tokens; needs c-beam's own client credentials at the idp
OAUTH_INTROSPECTION_URL = config('OAUTH_INTROSPECTION_URL', default='')
OAUTH_CLIENT_ID = config('OAUTH_CLIENT_ID', default='')
OAUTH_CLIENT_SECRET = config('OAUTH_CLIENT_SECRET', default='')
# browser login (views/oauth_login.py): authorization code + pkce as the same
# confidential client. endpoints default to the django-oauth-toolkit layout.
OAUTH_AUTHORIZATION_URL = config('OAUTH_AUTHORIZATION_URL', default='')   # <issuer>/authorize/
OAUTH_TOKEN_URL = config('OAUTH_TOKEN_URL', default='')                   # <issuer>/token/
OAUTH_LOGIN_SCOPE = config('OAUTH_LOGIN_SCOPE', default='openid')
OAUTH_REDIRECT_URI = config('OAUTH_REDIRECT_URI', default='')             # default: this host + /oauth/callback/

SPECTACULAR_SETTINGS = {
    'TITLE': 'c-beam API',
    'DESCRIPTION': 'API for c-beam space station management system',
    'VERSION': '1.0.0',
    'SERVE_INCLUDE_SCHEMA': False,
    'COMPONENT_SPLIT_REQUEST': True,
    'SWAGGER_UI_DIST': 'SIDECAR',
    'SWAGGER_UI_FAVICON_HREF': 'SIDECAR',
    'REDOC_DIST': 'SIDECAR',
}


AUTHENTICATION_BACKENDS = (
    'django.contrib.auth.backends.ModelBackend',
)

# the password form is the login page for local accounts; when an idp is
# configured it carries a button for the oauth login on top (views/oauth_login.py)
LOGIN_URL = reverse_lazy('login')
LOGOUT_URL = reverse_lazy('logout')
LOGIN_REDIRECT_URL = reverse_lazy('index')

# Logging Configuration
# the file handlers below open their files when logging is configured, i.e. on
# every process start, and RotatingFileHandler does not create directories. the
# default logs/ dir is gitignored and .dockerignored, so it is missing in a fresh
# clone or bind mount — create it here rather than fail the boot of every worker.
LOG_FILE = config('LOG_FILE', default=os.path.join(BASE_DIR, 'logs', 'c-beam.log'))
ERROR_LOG_FILE = config('ERROR_LOG_FILE', default=os.path.join(BASE_DIR, 'logs', 'c-beam-error.log'))
SECURITY_LOG_FILE = config('SECURITY_LOG_FILE', default=os.path.join(BASE_DIR, 'logs', 'c-beam-security.log'))
for _log_file in (LOG_FILE, ERROR_LOG_FILE, SECURITY_LOG_FILE):
    os.makedirs(os.path.dirname(_log_file), exist_ok=True)

# Firebase Cloud Messaging (push notifications via pyfcm, cbeamd/views/missions.py)
# the service account json is read lazily by pyfcm on the first send, so a
# wrong path only surfaces as "The service account file does not exist" at
# that point. the default matches the bind mount in podman-compose.yml, which
# puts the file at /opt/c-beamd/fcm.json.
# an empty value in .env falls back to the default as well
FCM_SERVICE_ACCOUNT_FILE = config('FCM_SERVICE_ACCOUNT_FILE', default='') or os.path.join(BASE_DIR, 'fcm.json')
# must equal the `project_id` field of that json
FCM_PROJECT_ID = config('FCM_PROJECT_ID', default='') or 'c-beam'

LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'verbose': {
            'format': '{levelname} {asctime} {module} {process:d} {thread:d} {message}',
            'style': '{',
        },
        'simple': {
            'format': '{levelname} {message}',
            'style': '{',
        },
        'json': {
            'format': '{"timestamp": "%(asctime)s", "level": "%(levelname)s", "logger": "%(name)s", "message": "%(message)s"}',
            'class': 'pythonjsonlogger.json.JsonFormatter',
        },
    },
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
            'formatter': 'simple',
        },
        'file': {
            'class': 'logging.handlers.RotatingFileHandler',
            'filename': LOG_FILE,
            'maxBytes': 1024 * 1024 * 10,  # 10MB
            'backupCount': 5,
            'formatter': 'verbose',
        },
        'error_file': {
            'class': 'logging.handlers.RotatingFileHandler',
            'filename': ERROR_LOG_FILE,
            'maxBytes': 1024 * 1024 * 10,  # 10MB
            'backupCount': 5,
            'level': 'ERROR',
            'formatter': 'verbose',
        },
        'security_file': {
            'class': 'logging.handlers.RotatingFileHandler',
            'filename': SECURITY_LOG_FILE,
            'maxBytes': 1024 * 1024 * 10,  # 10MB
            'backupCount': 5,
            'level': 'WARNING',
            'formatter': 'verbose',
        },
    },
    'root': {
        'handlers': ['console', 'file'],
        'level': config('LOG_LEVEL', default='WARNING'),
    },
    'loggers': {
        'django': {
            'handlers': ['console', 'file'],
            'level': config('DJANGO_LOG_LEVEL', default='WARNING'),
            'propagate': False,
        },
        'django.request': {
            'handlers': ['error_file'],
            'level': 'ERROR',
            'propagate': False,
        },
        'django.security': {
            'handlers': ['security_file'],
            'level': 'WARNING',
            'propagate': False,
        },
        'cbeamd': {
            'handlers': ['console', 'file'],
            'level': config('APP_LOG_LEVEL', default='WARNING'),
            'propagate': False,
        },
    },
}


TTSGREETING = "Hallo %s, willkommen an bord"

CRISPY_TEMPLATE_PACK = 'bootstrap3'

# the origins c-beam is served from behind a proxy, e.g. https://c-beam.example.org
CSRF_TRUSTED_ORIGINS = config('CSRF_TRUSTED_ORIGINS', default='', cast=lambda v: [s.strip() for s in v.split(',') if s.strip()])

# Security settings
SECURE_BROWSER_XSS_FILTER = True
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = 'DENY'
SECURE_HSTS_SECONDS = config('SECURE_HSTS_SECONDS', default=0, cast=int)
SECURE_HSTS_INCLUDE_SUBDOMAINS = config('SECURE_HSTS_INCLUDE_SUBDOMAINS', default=False, cast=bool)
SECURE_HSTS_PRELOAD = config('SECURE_HSTS_PRELOAD', default=False, cast=bool)

# cookies: default off so plain-http local development keeps working.
# set both to True in .env wherever c-beam is served over https.
SESSION_COOKIE_SECURE = config('SESSION_COOKIE_SECURE', default=False, cast=bool)
CSRF_COOKIE_SECURE = config('CSRF_COOKIE_SECURE', default=False, cast=bool)
SESSION_COOKIE_HTTPONLY = True

# static files: collected by c-beamd/start into STATIC_ROOT and served from
# there by whitenoise, gzip/brotli-compressed, with short cache headers (no
# manifest storage: the theme's css references files that do not exist, which
# a manifest build would refuse)
STORAGES = {
    'default': {'BACKEND': 'django.core.files.storage.FileSystemStorage'},
    'staticfiles': {'BACKEND': 'whitenoise.storage.CompressedStaticFilesStorage'},
}

# webpack Configuration #######################################################

WEBPACK_LOADER = {
    'DEFAULT': {
        'BUNDLE_DIR_NAME': 'bundles/',
        'STATS_FILE': os.path.join(BASE_DIR, 'cbeamd/webpack-stats.json')
    },
}

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                # Insert your TEMPLATE_CONTEXT_PROCESSORS here or use this
                # list if you haven't customized them:
                'django.contrib.auth.context_processors.auth',
                'django.template.context_processors.debug',
                'django.template.context_processors.i18n',
                'django.template.context_processors.media',
                'django.template.context_processors.static',
                'django.template.context_processors.tz',
                'django.template.context_processors.request',
                'django.contrib.messages.context_processors.messages',
                # the assistant's terminal at the bottom of every page (base.django)
                'cbeamd.assistant.context.assistant',
            ],
        },
    },

]

DEFAULT_AUTO_FIELD = 'django.db.models.AutoField'

try:
    from cbeamd.local_settings import *
except ImportError as e:
    print('Unable to load local_settings.py:', e)


# ---------------------------- #
#    CONFIGURACIÓN CI/CD     #
# ---------------------------- #

from .base import *

# Debug desactivado
DEBUG = False

# Host permitido para pruebas
ALLOWED_HOSTS = ['testserver', 'localhost']

# Base de datos para testing
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': os.getenv('CI_DB_NAME', 'test_mysound'),
        'USER': os.getenv('CI_DB_USER', 'postgres'),
        'PASSWORD': os.getenv('CI_DB_PASSWORD', 'postgres'),
        'HOST': os.getenv('CI_DB_HOST', 'localhost'),
        'PORT': os.getenv('CI_DB_PORT', '5432'),
        'TEST': {
            'NAME': 'test_mysound',
        },
    }
}

# Cache en memoria para pruebas
CACHES = {
    'default': {
        'BACKEND': 'django.core.cache.backends.locmem.LocMemCache',
    }
}

# Channels en memoria para pruebas
CHANNEL_LAYERS = {
    'default': {
        'BACKEND': 'channels.layers.InMemoryChannelLayer',
    }
}

# Celery en modo eager para pruebas
CELERY_TASK_ALWAYS_EAGER = True
CELERY_TASK_EAGER_PROPAGATES = True

# Email backend para pruebas
EMAIL_BACKEND = 'django.core.mail.backends.locmem.EmailBackend'

# Archivos media en memoria
DEFAULT_FILE_STORAGE = 'django.core.files.storage.InMemoryStorage'

# Configuración de pruebas
TEST_RUNNER = 'django.test.runner.DiscoverRunner'

# Desactivar throttling en pruebas
REST_FRAMEWORK['DEFAULT_THROTTLE_CLASSES'] = []
REST_FRAMEWORK['DEFAULT_THROTTLE_RATES'] = {}

# Configuración de seguridad para pruebas
PASSWORD_HASHERS = [
    'django.contrib.auth.hashers.MD5PasswordHasher',
]

# Logging para CI/CD
LOGGING['handlers']['console']['level'] = 'WARNING'
LOGGING['loggers']['django']['handlers'] = ['console']
if 'apps' in LOGGING['loggers']:
    LOGGING['loggers']['apps']['handlers'] = ['console']

print("🔄 Cargando configuración de CI/CD (ci.py)")

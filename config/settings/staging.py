# ---------------------------- #
#  CONFIGURACIÓN STAGING     #
# ---------------------------- #

from .base import *

DEBUG = False

# Hosts permitidos en staging
ALLOWED_HOSTS = [
    "staging.mysound.com",
    "api-staging.mysound.com",
]

# Base de datos para staging
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": os.getenv("STAGING_DB_NAME"),
        "USER": os.getenv("STAGING_DB_USER"),
        "PASSWORD": os.getenv("STAGING_DB_PASSWORD"),
        "HOST": os.getenv("STAGING_DB_HOST"),
        "PORT": os.getenv("STAGING_DB_PORT", "5432"),
    }
}

# Configuración de caché
CACHES = {
    "default": {
        "BACKEND": "django_redis.cache.RedisCache",
        "LOCATION": os.getenv("STAGING_REDIS_URL"),
        "OPTIONS": {
            "CLIENT_CLASS": "django_redis.client.DefaultClient",
        }
    }
}

# Configuración de Celery
CELERY_BROKER_URL = os.getenv("STAGING_CELERY_BROKER_URL")
CELERY_RESULT_BACKEND = os.getenv("STAGING_CELERY_RESULT_BACKEND")

# Configuración de correo
EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
EMAIL_HOST = os.getenv("STAGING_EMAIL_HOST")
EMAIL_PORT = os.getenv("STAGING_EMAIL_PORT", 587)
EMAIL_USE_TLS = True
EMAIL_HOST_USER = os.getenv("STAGING_EMAIL_USER")
EMAIL_HOST_PASSWORD = os.getenv("STAGING_EMAIL_PASSWORD")

# Archivos estáticos y media
STATIC_ROOT = "/var/www/mysound/static/"
MEDIA_ROOT = "/var/www/mysound/media/"

# AWS S3 para archivos media
AWS_ACCESS_KEY_ID = os.getenv("STAGING_AWS_ACCESS_KEY_ID")
AWS_SECRET_ACCESS_KEY = os.getenv("STAGING_AWS_SECRET_ACCESS_KEY")
AWS_STORAGE_BUCKET_NAME = os.getenv("STAGING_AWS_STORAGE_BUCKET_NAME")
AWS_S3_REGION_NAME = os.getenv("STAGING_AWS_S3_REGION_NAME")
AWS_S3_CUSTOM_DOMAIN = f"{AWS_STORAGE_BUCKET_NAME}.s3.amazonaws.com"
AWS_S3_OBJECT_PARAMETERS = {
    "CacheControl": "max-age=86400",
}

# Configuración de seguridad
SECURE_SSL_REDIRECT = True
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_HSTS_SECONDS = 31536000  # 1 año
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True

# Límites y throttling
REST_FRAMEWORK["DEFAULT_THROTTLE_CLASSES"] = [
    "rest_framework.throttling.AnonRateThrottle",
    "rest_framework.throttling.UserRateThrottle",
]
REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"] = {
    "anon": "100/day",
    "user": "1000/day",
}

# CORS
CORS_ALLOWED_ORIGINS = [
    "https://staging.mysound.com",
    "https://api-staging.mysound.com",
]
CORS_ALLOW_CREDENTIALS = True

# Logging específico para staging
LOGGING["handlers"]["file"]["filename"] = "/var/log/mysound/django.log"
LOGGING["loggers"]["django"]["level"] = "INFO"
LOGGING["loggers"]["apps"]["level"] = "INFO"

print("🚀 Cargando configuración de STAGING (staging.py)")

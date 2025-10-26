from .base import * 
import os
from config.database import DATABASES   

# ------------------------------ #
#      CONFIGURACIÓN PRODUCCIÓN  #
# ------------------------------ #

DEBUG = False  


ALLOWED_HOSTS = [
    "mysound.com",
    "api.mysound.com",
    "www.mysound.com",
]

# Base de datos para producción con replicación
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": os.getenv("PROD_DB_NAME"),
        "USER": os.getenv("PROD_DB_USER"),
        "PASSWORD": os.getenv("PROD_DB_PASSWORD"),
        "HOST": os.getenv("PROD_DB_HOST"),
        "PORT": os.getenv("PROD_DB_PORT", "5432"),
    },
    "replica": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": os.getenv("PROD_DB_REPLICA_NAME"),
        "USER": os.getenv("PROD_DB_REPLICA_USER"),
        "PASSWORD": os.getenv("PROD_DB_REPLICA_PASSWORD"),
        "HOST": os.getenv("PROD_DB_REPLICA_HOST"),
        "PORT": os.getenv("PROD_DB_REPLICA_PORT", "5432"),
    }
}

# Database Routing
DATABASE_ROUTERS = ["config.routers.PrimaryReplicaRouter"]

# Redis Cluster
REDIS_CLUSTER = {
    "STARTUP_NODES": [
        {"host": h.strip(), "port": "6379"}
        for h in os.getenv("PROD_REDIS_HOSTS", "localhost").split(",")
    ],
    "PASSWORD": os.getenv("PROD_REDIS_PASSWORD"),
}

# Cache con Redis Cluster
CACHES = {
    "default": {
        "BACKEND": "django_redis.cache.RedisCache",
        "LOCATION": os.getenv("PROD_REDIS_URL"),
        "OPTIONS": {
            "CLIENT_CLASS": "django_redis.client.DefaultClient",
            "CONNECTION_POOL_CLASS": "redis.connection.ClusterConnection",
            "REDIS_CLUSTER_SETTINGS": REDIS_CLUSTER,
        }
    }
}

# Celery con Redis Cluster
CELERY_BROKER_URL = os.getenv("PROD_CELERY_BROKER_URL")
CELERY_RESULT_BACKEND = os.getenv("PROD_CELERY_RESULT_BACKEND")
CELERY_BROKER_TRANSPORT_OPTIONS = {"visibility_timeout": 3600}
CELERY_TASK_ROUTES = {
    "apps.streams.tasks.*": {"queue": "streams"},
    "apps.chat.tasks.*": {"queue": "chat"},
    "apps.users.tasks.*": {"queue": "users"},
}

# Configuración de correo
EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
EMAIL_HOST = os.getenv("PROD_EMAIL_HOST")
EMAIL_PORT = os.getenv("PROD_EMAIL_PORT", 587)
EMAIL_USE_TLS = True
EMAIL_HOST_USER = os.getenv("PROD_EMAIL_USER")
EMAIL_HOST_PASSWORD = os.getenv("PROD_EMAIL_PASSWORD")

# CDN y almacenamiento de archivos
CLOUDFRONT_DOMAIN = os.getenv("PROD_CLOUDFRONT_DOMAIN")
AWS_ACCESS_KEY_ID = os.getenv("PROD_AWS_ACCESS_KEY_ID")
AWS_SECRET_ACCESS_KEY = os.getenv("PROD_AWS_SECRET_ACCESS_KEY")
AWS_STORAGE_BUCKET_NAME = os.getenv("PROD_AWS_STORAGE_BUCKET_NAME")
AWS_S3_CUSTOM_DOMAIN = CLOUDFRONT_DOMAIN
AWS_S3_OBJECT_PARAMETERS = {
    "CacheControl": "max-age=86400",
}
AWS_LOCATION = "static"
STATICFILES_STORAGE = "storages.backends.s3boto3.S3Boto3Storage"
DEFAULT_FILE_STORAGE = "storages.backends.s3boto3.S3Boto3Storage"

# Seguridad
SECURE_SSL_REDIRECT = True
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_HSTS_SECONDS = 31536000  # 1 año
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_BROWSER_XSS_FILTER = True
X_FRAME_OPTIONS = "DENY"

# Rate limiting y throttling
REST_FRAMEWORK["DEFAULT_THROTTLE_CLASSES"] = [
    "rest_framework.throttling.AnonRateThrottle",
    "rest_framework.throttling.UserRateThrottle",
]
REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"] = {
    "anon": "100/day",
    "user": "10000/day",
}

# CORS
CORS_ALLOWED_ORIGINS = [
    "https://mysound.com",
    "https://www.mysound.com",
    "https://api.mysound.com",
]
CORS_ALLOW_CREDENTIALS = True

# Logging
LOGGING["handlers"]["file"]["filename"] = "/var/log/mysound/django.log"
LOGGING["handlers"]["file"]["maxBytes"] = 10485760  # 10MB
LOGGING["handlers"]["file"]["backupCount"] = 10
LOGGING["loggers"]["django"]["level"] = "ERROR"
LOGGING["loggers"]["apps"]["level"] = "ERROR"

# Sentry para monitoreo de errores
import sentry_sdk
from sentry_sdk.integrations.django import DjangoIntegration
from sentry_sdk.integrations.redis import RedisIntegration
from sentry_sdk.integrations.celery import CeleryIntegration

sentry_sdk.init(
    dsn=os.getenv("PROD_SENTRY_DSN"),
    integrations=[
        DjangoIntegration(),
        RedisIntegration(),
        CeleryIntegration(),
    ],
    traces_sample_rate=0.1,
    send_default_pii=False
)

print("🚀 Cargando configuración de PRODUCCIÓN (production.py)")
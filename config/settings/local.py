# ---------------------------- #
#  CONFIGURACIÓN DESARROLLO   #
# ---------------------------- #

from .base import *
import os
from config.database import DATABASES  

# Debugging
DEBUG = True
TEMPLATES[0]["OPTIONS"]["debug"] = True

# Hosts permitidos
ALLOWED_HOSTS = ["localhost", "127.0.0.1", "0.0.0.0"]

# Base de datos para desarrollo
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": os.getenv("DB_NAME", "mysound_dev"),
        "USER": os.getenv("DB_USER", "postgres"),
        "PASSWORD": os.getenv("DB_PASSWORD", "postgres"),
        "HOST": os.getenv("DB_HOST", "localhost"),
        "PORT": os.getenv("DB_PORT", "5432"),
    }
}

# CORS
CORS_ALLOW_ALL_ORIGINS = True
CORS_ALLOW_CREDENTIALS = True

# Configuración de correo para desarrollo
EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"

# Configuración de archivos estáticos
STATICFILES_STORAGE = "django.contrib.staticfiles.storage.StaticFilesStorage"

# Django Debug Toolbar
INSTALLED_APPS += ["debug_toolbar"]
MIDDLEWARE += ["debug_toolbar.middleware.DebugToolbarMiddleware"]
INTERNAL_IPS = ["127.0.0.1"]

# Logging
LOGGING["loggers"]["django"]["level"] = "DEBUG"
if "apps" in LOGGING["loggers"]:
    LOGGING["loggers"]["apps"]["level"] = "DEBUG"

# Desactivar algunas medidas de seguridad en desarrollo
SECURE_SSL_REDIRECT = False
SESSION_COOKIE_SECURE = False
CSRF_COOKIE_SECURE = False

print("⚡ Cargando configuración de DESARROLLO (local.py)")
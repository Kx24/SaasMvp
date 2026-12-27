"""
Django settings - Base configuration
=====================================

Multi-Tenant SaaS Platform
Compatible con Django 5.2+
"""

import os
from pathlib import Path

import dj_database_url
from decouple import config

# =============================================================================
# PATHS
# =============================================================================

BASE_DIR = Path(__file__).resolve().parent.parent.parent

# =============================================================================
# SECURITY
# =============================================================================

SECRET_KEY = config('SECRET_KEY')
DEBUG = config('DEBUG', default=False, cast=bool)

# Cifrado de campos en reposo (#SEC-06): una o más claves Fernet separadas por
# coma; la primera cifra, todas descifran (rotación sin downtime).
FIELD_ENCRYPTION_KEYS = [
    k.strip() for k in os.environ.get('FIELD_ENCRYPTION_KEY', '').split(',') if k.strip()
]

# =============================================================================
# MULTI-TENANT CONFIGURATION
# =============================================================================

# Dominio base para subdominios
BASE_DOMAIN = config('BASE_DOMAIN', default='andesscale.cl')

# Dominio de preview/contingencia (<slug>.PREVIEW_DOMAIN) para el onboarding
# pagado -- separado de BASE_DOMAIN porque en producción BASE_DOMAIN vale
# "onrender.com" (dominio de la plataforma, no resuelve al servicio) (#PREV-01).
# Default = BASE_DOMAIN: en dev/test no hay conflicto (BASE_DOMAIN es un
# placeholder razonable ahí), así que el onboarding sigue creando un Domain
# como antes del fix. production.py pisa esto explícitamente SIN heredar
# BASE_DOMAIN -- ahí sí hay que configurarlo aparte o el onboarding queda
# sin Domain (ver ese archivo).
PREVIEW_DOMAIN = config('PREVIEW_DOMAIN', default=BASE_DOMAIN)

# Tenant por defecto cuando no se detecta ninguno
DEFAULT_TENANT_SLUG = config('DEFAULT_TENANT_SLUG', default=None)

# =============================================================================
# ALLOWED HOSTS
# =============================================================================

# Hosts básicos
ALLOWED_HOSTS = ['*']

# Agregar wildcard para subdominios en producción
if not DEBUG and BASE_DOMAIN != 'localhost':
    ALLOWED_HOSTS.append(f'.{BASE_DOMAIN}')

# Agregar hostname de Render automáticamente
RENDER_EXTERNAL_HOSTNAME = os.environ.get('RENDER_EXTERNAL_HOSTNAME')
if RENDER_EXTERNAL_HOSTNAME:
    ALLOWED_HOSTS.append(RENDER_EXTERNAL_HOSTNAME)

# =============================================================================
# APPLICATIONS
# =============================================================================

INSTALLED_APPS = [
    'apps.core.apps.SecureAdminConfig',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'django.contrib.humanize',
    'django.contrib.sitemaps',

    # Segundo factor para /superadmin/ (SEC-13 / BOLT-87)
    'django_otp',
    'django_otp.plugins.otp_totp',
    'django_otp.plugins.otp_static',

    # Local apps
    'apps.core',
    'apps.tenants',
    'apps.website',
    'apps.accounts',
    'cloudinary',
    'cloudinary_storage',  # Opcional, solo si usas como storage backend
    'apps.orders',
    'apps.marketing',
]

# =============================================================================
# MIDDLEWARE
# =============================================================================

MIDDLEWARE = [
    # #OPS-07: primero, para medir la petición completa
    'apps.core.request_timing.RequestTimingMiddleware',
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django_otp.middleware.OTPMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    # Tenant middleware - después de AuthenticationMiddleware
    'apps.tenants.middleware.TenantMiddleware',
]

ROOT_URLCONF = 'config.urls'
WSGI_APPLICATION = 'config.wsgi.application'

# =============================================================================
# TEMPLATES
# =============================================================================
# 
# Orden de búsqueda de templates:
# 1. TenantTemplateLoader: templates/tenants/{slug}/ y templates/tenants/_default/
# 2. FilesystemLoader: templates/
# 3. AppDirectoriesLoader: apps/*/templates/ (incluye admin/login.html)
#
# IMPORTANTE: APP_DIRS debe ser False cuando se usan loaders personalizados
# =============================================================================

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': False,  # IMPORTANTE: False cuando usamos loaders
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                'apps.tenants.context_processors.client_context',
                'apps.accounts.context_processors.dashboard_permissions',
                'apps.accounts.context_processors.dashboard_menu',
            ],
            'loaders': [
                # 1. Templates por tenant
                'apps.tenants.template_loader.TenantTemplateLoader',
                # 2. Templates globales
                'django.template.loaders.filesystem.Loader',
                # 3. Templates de apps (admin, etc.)
                'django.template.loaders.app_directories.Loader',
            ],
        },
    },
]
# =============================================================================
# CLOUDINARY CONFIGURATION
# Documentación: /docs/CLOUDINARY.md
# =============================================================================

CLOUDINARY_CLOUD_NAME = config('CLOUDINARY_CLOUD_NAME', default='')
CLOUDINARY_API_KEY = config('CLOUDINARY_API_KEY', default='')
CLOUDINARY_API_SECRET = config('CLOUDINARY_API_SECRET', default='')
CLOUDINARY_SECURE = config('CLOUDINARY_SECURE', default=True, cast=bool)

# Estructura de carpetas por tenant
CLOUDINARY_FOLDERS = {
    'sections': 'sections',
    'services': 'services',
    'testimonials': 'testimonials',
    'branding': 'branding',
    'gallery': 'gallery',
}

# Presets de transformación
CLOUDINARY_PRESETS = {
    'thumbnail': {
        'crop': 'fill',
        'width': 300,
        'height': 200,
        'format': 'auto',
        'quality': 'auto',
    },
    'hero': {
        'crop': 'fill',
        'width': 1200,
        'height': 600,
        'format': 'auto',
        'quality': 'auto',
    },
    'service_card': {
        'crop': 'fill',
        'width': 400,
        'height': 300,
        'format': 'auto',
        'quality': 'auto',
    },
    'logo': {
        'crop': 'fit',
        'width': 200,
        'height': 80,
        'format': 'auto',
    },
    'avatar': {
        'crop': 'fill',
        'width': 100,
        'height': 100,
        'format': 'auto',
        'quality': 'auto',
        'radius': 'max',
    },
}

# Límites por defecto para tenants
CLOUDINARY_DEFAULT_LIMITS = {
    'max_media_items': 50,
    'max_media_size_mb': 100,
    'max_file_size_mb': 10,
    'allowed_formats': ['jpg', 'jpeg', 'png', 'gif', 'webp', 'svg'],
}

# Umbrales de alerta
CLOUDINARY_ALERT_THRESHOLDS = {
    'warning': 70,
    'critical': 85,
    'block': 95,
}

# =============================================================================
# DATABASE
# =============================================================================

DATABASES = {
    'default': dj_database_url.config(
        default=f'sqlite:///{BASE_DIR}/db.sqlite3',
        conn_max_age=600,
    )
}

# =============================================================================
# AUTHENTICATION
# =============================================================================

# PERF-01: el primero cifra las claves nuevas; los demás solo verifican las
# antiguas, que se pasan a Argon2 en el siguiente login correcto.
PASSWORD_HASHERS = [
    'apps.accounts.hashers.LightArgon2PasswordHasher',
    'django.contrib.auth.hashers.PBKDF2PasswordHasher',
    'django.contrib.auth.hashers.PBKDF2SHA1PasswordHasher',
    'django.contrib.auth.hashers.ScryptPasswordHasher',
]

AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

# =============================================================================
# INTERNATIONALIZATION
# =============================================================================

LANGUAGE_CODE = 'es-cl'
TIME_ZONE = 'America/Santiago'
USE_I18N = True
USE_TZ = True

# =============================================================================
# STATIC & MEDIA FILES
# =============================================================================

STATIC_URL = '/static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'
STATICFILES_DIRS = [BASE_DIR / 'static']

MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

# WhiteNoise para servir archivos estáticos
STATICFILES_STORAGE = 'whitenoise.storage.CompressedManifestStaticFilesStorage'

# AGREGAR ESTO PARA ARREGLAR LA CARGA DE IMÁGENES
# Esto asegura que cualquier ImageField use Cloudinary si no usas CloudinaryField explícitamente
DEFAULT_FILE_STORAGE = 'cloudinary_storage.storage.MediaCloudinaryStorage'

# =============================================================================
# SESSIONS
# =============================================================================

SESSION_EXPIRE_AT_BROWSER_CLOSE = True
SESSION_COOKIE_AGE = 7200  # 2 horas
SESSION_COOKIE_NAME = 'saasmvp_sessionid'
SESSION_COOKIE_SECURE = not DEBUG
SESSION_COOKIE_HTTPONLY = True

# =============================================================================
# CSRF
# =============================================================================

CSRF_TRUSTED_ORIGINS = []

# Agregar dominios de producción
if BASE_DOMAIN and BASE_DOMAIN != 'localhost':
    CSRF_TRUSTED_ORIGINS.append(f'https://{BASE_DOMAIN}')
    CSRF_TRUSTED_ORIGINS.append(f'https://*.{BASE_DOMAIN}')

# Agregar hostname de Render
if RENDER_EXTERNAL_HOSTNAME:
    CSRF_TRUSTED_ORIGINS.append(f'https://{RENDER_EXTERNAL_HOSTNAME}')

# Desarrollo
if DEBUG:
    CSRF_TRUSTED_ORIGINS.extend([
        'http://localhost:8000',
        'http://127.0.0.1:8000',
    ])

# =============================================================================
# LOGGING
# =============================================================================

LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'verbose': {
            'format': '[{levelname}] {asctime} {name}: {message}',
            'style': '{',
        },
        'simple': {
            'format': '[{levelname}] {message}',
            'style': '{',
        },
    },
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
            'formatter': 'verbose' if DEBUG else 'simple',
        },
    },
    'root': {
        'handlers': ['console'],
        'level': 'DEBUG' if DEBUG else 'INFO',
    },
    'loggers': {
        'django': {
            'handlers': ['console'],
            'level': 'INFO',
            'propagate': False,
        },
        'django.request': {
            'handlers': ['console'],
            'level': 'WARNING',
            'propagate': False,
        },
        'apps.tenants': {
            'handlers': ['console'],
            'level': 'DEBUG' if DEBUG else 'INFO',
            'propagate': False,
        },
        'apps.core.request_timing': {
            'handlers': ['console'],
            'level': 'INFO',
            'propagate': False,
        },
    },
}

# =============================================================================
# OTHER
# =============================================================================

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'


# SEC-13 / BOLT-86: rate limit del login de /superadmin/ (fallos por IP+usuario)
RATE_LIMIT_ADMIN_LOGIN_LIMIT = 5
RATE_LIMIT_ADMIN_LOGIN_PERIOD = 900  # 15 minutos

# SEC-13 / BOLT-87: segundo factor (TOTP) en /superadmin/. Interruptor APAGADO
# por defecto: encenderlo solo tras inscribir el dispositivo con `otp_enroll`.
ADMIN_OTP_REQUIRED = config('ADMIN_OTP_REQUIRED', default=False, cast=bool)
OTP_TOTP_ISSUER = 'AndesScale'

# Cuando un usuario no logueado intenta entrar a una zona protegida, mándalo aquí:
LOGIN_URL = '/superadmin/login/'  

# Opcional: A dónde ir después de loguearse si no hay 'next'
LOGIN_REDIRECT_URL = '/superadmin/nuevo/'





# ==============================================================================
# MERCADO PAGO
# ==============================================================================

MP_PUBLIC_KEY = config('MP_PUBLIC_KEY', default='')
MP_ACCESS_TOKEN = config('MP_ACCESS_TOKEN', default='')
MP_WEBHOOK_SECRET = config('MP_WEBHOOK_SECRET', default='')
MP_SANDBOX = config('MP_SANDBOX', default=True, cast=bool)

# URL base para enlaces
BASE_URL = config('BASE_URL', default='http://localhost:8000')


# ==============================================================================
# EMAIL CONFIGURATION
# ==============================================================================

# Desarrollo: usar consola (no envía emails reales)
EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'

# #MED-01: si es True, EmailService encola en EmailOutbox (DB, rápido)
# en vez de abrir la conexión SMTP dentro del request -- un cron
# (apps/core/management/commands/send_pending_emails.py) hace el envío
# real. False por defecto: en dev/tests el backend de consola/locmem ya
# es instantáneo, no hay nada que diferir.
EMAIL_ASYNC = False

# Producción: usar SMTP real
# EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'
# EMAIL_HOST = config('EMAIL_HOST', default='smtp.gmail.com')
# EMAIL_PORT = config('EMAIL_PORT', default=587, cast=int)
# EMAIL_USE_TLS = True
# EMAIL_HOST_USER = config('EMAIL_HOST_USER', default='')
# EMAIL_HOST_PASSWORD = config('EMAIL_HOST_PASSWORD', default='')

# Remitente por defecto
DEFAULT_FROM_EMAIL = config('DEFAULT_FROM_EMAIL', default='Andesscale <no-reply@andesscale.cl>')

# Email de soporte
SUPPORT_EMAIL = config('SUPPORT_EMAIL', default='soporte@andesscale.cl')
# Tope legal de conservacion de mensajes de contacto (Ley 21.719 art. 14 d, LEY-03).
# Maximo duro para todo tenant activo, con o sin auto_purge_enabled.
CONTACT_MAX_RETENTION_DAYS = 365
# Ordenes y registros de pago: 6 anios por obligacion tributaria (LEY-03, decision del
# dueno 2026-11-15). Cola de correos: 90 dias, principio de proporcionalidad
# (Ley 21.719 art. 14 d).
ORDER_RETENTION_DAYS = 2190
EMAIL_OUTBOX_RETENTION_DAYS = 90
# Dias de anticipacion con que el digest avisa de mensajes sin leer que
# alcanzaran el tope anterior (LEY-08).
CONTACT_PURGE_WARNING_DAYS = 30

# Creditos de Cloudinary (OPS-04): % de uso desde el que se avisa / se alerta.
CLOUDINARY_ALERT_THRESHOLDS = {'warning': 70, 'critical': 90}
# Destino de las alertas operativas de la plataforma (vacio = no se envian).
PLATFORM_ALERT_EMAIL = config('PLATFORM_ALERT_EMAIL', default='')

# Politica de privacidad vigente (LEY-01). Subir la version al cambiar el texto legal.
PRIVACY_POLICY_VERSION = '2026-12-01'
PRIVACY_POLICY_DATE = '1 de diciembre de 2026'
# Slug del tenant de la plataforma (AndesScale es responsable, no encargado).
PLATFORM_TENANT_SLUG = config('PLATFORM_TENANT_SLUG', default='andesscale')

# Tope tecnico de embeds de video (YouTube/Vimeo) por tenant en la biblioteca de medios
# (MOD-01). Los embeds no cuentan para el limite del plan (no son archivos).
MEDIA_MAX_EMBEDS = 200
# Tope tecnico de peso por imagen (MB). El limite del plan es por cantidad (max_images);
# esto solo evita archivos desmedidos.
MEDIA_MAX_IMAGE_MB = 10

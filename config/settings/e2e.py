"""
Settings para la suite Playwright de #TOOL-01 (tests/e2e/).

Extiende development, pero apunta a una DB SQLite descartable propia
-- nunca al db.sqlite3 de desarrollo del usuario. playwright.config.js
la migra y siembra (seed_e2e_tenants) antes de levantar el servidor.
"""
from .development import *  # noqa: F401,F403

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db_e2e.sqlite3',  # noqa: F405
        # Los tests escriben en paralelo: una transacción que lee y luego escribe falla al
        # instante con "database is locked" si no toma el lock de escritura desde el inicio.
        'OPTIONS': {'transaction_mode': 'IMMEDIATE', 'timeout': 20},
    }
}

# Los 3 tenants de la suite se resuelven por Host header (sin DNS real);
# Playwright lo sobreescribe por request, no necesita estar en ALLOWED_HOSTS
# porque TenantMiddleware reemplaza esa validación por lookup en Domain.
ALLOWED_HOSTS = ['*']

# CSP y Permissions-Policy de producción, siempre (#TOOL-09). Sin esto la
# suite Playwright pasó en verde con el EvalError de Alpine que rompió
# andesscale.com en CONS-14. Mismo diccionario y mismo cableado que
# production.py, vía el helper compartido.
from .security_headers import (  # noqa: E402,F401
    CONTENT_SECURITY_POLICY,
    PERMISSIONS_POLICY,
    with_security_middleware,
)

MIDDLEWARE = with_security_middleware(MIDDLEWARE)  # noqa: F405

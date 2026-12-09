"""
CSP y Permissions-Policy (#SEC-02).

Módulo aparte -- no directo en production.py -- para poder testear el
diccionario real con un import normal. production.py exige SECRET_KEY/
EMAIL_HOST_USER/EMAIL_HOST_PASSWORD al importarse (fail-fast, ver
#AUD-07/#AUD-12); este módulo no depende de nada de eso, así que un test
puede importarlo directo sin pasar por subprocess.

Hosts externos reales auditados en el código (no una lista genérica):
Google Fonts (`docs/design-system.md`, #AUD-11), Alpine.js (jsdelivr),
htmx (unpkg), Google Analytics (opcional, `client.settings.google_analytics_id`),
imágenes de Cloudinary (`apps/core/cloudinary_utils.py`).

`style-src`/`script-src` necesitan 'unsafe-inline': los temas usan
bloques `<style>` inline con variables CSS templadas por tenant (`#AUD-11`,
por diseño, no es deuda a limpiar) y hay atributos `onclick=` en
dashboard/templates de tenant -- un nonce no cubre atributos de evento
inline, así que "unsafe-inline" es inevitable sin una reescritura grande
de esos 11 archivos. No es la política más estricta posible; es la que
no rompe nada real hoy.

`script-src` también necesita 'unsafe-eval' (#CONS-14, 2026-11-28):
la build estándar de Alpine.js (`cdn.min.js`) compila cada expresión
(`x-data`, `x-show`, `@click`...) con `new Function()`. Sin 'unsafe-eval'
Alpine tira EvalError en cada directiva y TODO lo interactivo muere en
producción: menú hamburguesa abierto fijo, formulario multistep con los 4
pasos visibles a la vez, panel de servicios que no abre. Pasó en el
primer deploy con esta CSP (cf3ef2e, 2026-11-27) -- desarrollo no carga
CSPMiddleware, por eso no se vio antes. La salida sin 'unsafe-eval' es la
build CSP de Alpine (`@alpinejs/csp`), que exige mover cada expresión
inline a `Alpine.data()` en todos los temas: reescritura grande, queda
como deuda (SEC-20). Con 'unsafe-inline' ya presente, 'unsafe-eval' suma
poca superficie real.

`img-src` permite `blob:` (#CONS-15, 2026-11-29): la vista previa de la
subida de imágenes del dashboard (`URL.createObjectURL`) es un blob: local
del propio navegador; sin él la CSP bloqueaba la vista previa de la Galería
en producción. No abre ningún origen externo.

`connect-src` permite `https://api.cloudinary.com` (MOD-01 parte 2a): la
subida directa y firmada de la pantalla Medios hace un POST desde el navegador
a Cloudinary. `img-src` permite `https://img.youtube.com`: miniaturas de los
videos de YouTube en Medios.

`/checkout/` queda EXCLUIDO a propósito: el SDK de MercadoPago (Checkout
Bricks, ver apps/orders/templates/orders/checkout.html) crea iframes de
Secure Fields cuyo dominio exacto no está documentado públicamente por
MercadoPago de forma confiable -- una CSP mal calibrada ahí puede romper
el cobro en silencio, el mismo tipo de riesgo que ya mordió una vez en
`#AUD-01`. Habilitar CSP en checkout requiere una pasada manual contra
el sandbox real de MP (mismo cabo suelto pendiente que #AUD-07/#PAY-03,
requiere credenciales de test) -- no se hace a ciegas.
"""
from csp.constants import NONE, SELF, UNSAFE_EVAL, UNSAFE_INLINE

CONTENT_SECURITY_POLICY = {
    "EXCLUDE_URL_PREFIXES": ["/checkout/"],
    "DIRECTIVES": {
        "default-src": [SELF],
        "script-src": [
            SELF, UNSAFE_INLINE, UNSAFE_EVAL,
            "https://cdn.jsdelivr.net",
            "https://unpkg.com",
            "https://www.googletagmanager.com",
        ],
        "style-src": [SELF, UNSAFE_INLINE, "https://fonts.googleapis.com"],
        "font-src": [SELF, "https://fonts.gstatic.com"],
        "img-src": [
            SELF, "data:", "blob:", "https://res.cloudinary.com",
            "https://img.youtube.com", "https://www.googletagmanager.com",
        ],
        "connect-src": [
            SELF, "https://api.cloudinary.com",
            "https://www.google-analytics.com", "https://analytics.google.com",
        ],
        "frame-ancestors": [NONE],
        "base-uri": [SELF],
        "form-action": [SELF],
        "object-src": [NONE],
    },
}

# Features que esta app no usa en ningún lado -- deshabilitadas para
# cualquier origen. `payment`/`autoplay`/`fullscreen` quedan sin listar
# a propósito (sin restricción): Checkout Bricks y el video de fondo de
# Rancho Cachimba son los únicos usos reales y restringirlos a ciegas
# corre el mismo riesgo que la CSP de checkout de arriba.
PERMISSIONS_POLICY = {
    "accelerometer": [],
    "ambient-light-sensor": [],
    "camera": [],
    "display-capture": [],
    "encrypted-media": [],
    "geolocation": [],
    "gyroscope": [],
    "magnetometer": [],
    "microphone": [],
    "usb": [],
}


_XFRAME = 'django.middleware.clickjacking.XFrameOptionsMiddleware'
_SECURITY_MIDDLEWARE = (
    'csp.middleware.CSPMiddleware',
    'django_permissions_policy.PermissionsPolicyMiddleware',
)


def with_security_middleware(middleware):
    """
    Devuelve una copia de `middleware` con CSP + Permissions-Policy justo
    después de XFrameOptionsMiddleware. Un solo cableado para producción,
    e2e (#TOOL-09: Playwright corre contra la CSP real) y `DEV_CSP=1` en
    desarrollo -- así ninguno de los tres puede quedar con una CSP distinta.
    """
    result = [m for m in middleware if m not in _SECURITY_MIDDLEWARE]
    index = result.index(_XFRAME) + 1
    result[index:index] = _SECURITY_MIDDLEWARE
    return result

"""
#SEC-02: CSP y Permissions-Policy. Los diccionarios reales viven en
config/settings/security_headers.py (import directo, sin subprocess --
a diferencia de production.py, este módulo no exige env vars).

Estos tests confirman dos cosas separadas:
1. El diccionario en sí tiene la forma esperada (hosts reales auditados
   en el código, no una lista inventada).
2. Con el middleware real activo, una respuesta real de Django lleva el
   header -- y /checkout/ (SDK de MercadoPago, ver el docstring del
   módulo) queda afuera a propósito.
"""
from django.test import TestCase, override_settings
from django.urls import reverse

from apps.tenants.models import Client, Domain
from config.settings import e2e as e2e_settings
from config.settings.security_headers import (
    CONTENT_SECURITY_POLICY,
    PERMISSIONS_POLICY,
    with_security_middleware,
)

CSP_MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    'csp.middleware.CSPMiddleware',
    'django_permissions_policy.PermissionsPolicyMiddleware',
    'apps.tenants.middleware.TenantMiddleware',
]


class SecurityHeadersDictTestCase(TestCase):
    def test_checkout_is_excluded_from_csp(self):
        self.assertIn('/checkout/', CONTENT_SECURITY_POLICY['EXCLUDE_URL_PREFIXES'])

    def test_known_external_hosts_are_allowlisted(self):
        directives = CONTENT_SECURITY_POLICY['DIRECTIVES']
        self.assertIn('https://fonts.googleapis.com', directives['style-src'])
        self.assertIn('https://fonts.gstatic.com', directives['font-src'])
        self.assertIn('https://cdn.jsdelivr.net', directives['script-src'])
        self.assertIn('https://unpkg.com', directives['script-src'])
        self.assertIn('https://res.cloudinary.com', directives['img-src'])

    def test_media_upload_and_youtube_thumbnails_allowed(self):
        """MOD-01 parte 2a: subida directa a Cloudinary y miniaturas de YouTube."""
        directives = CONTENT_SECURITY_POLICY['DIRECTIVES']
        self.assertIn('https://api.cloudinary.com', directives['connect-src'])
        self.assertIn('https://img.youtube.com', directives['img-src'])

    def test_script_src_allows_alpine_standard_build(self):
        """
        #CONS-14: la build estándar de Alpine.js evalúa cada directiva
        con new Function(). Sin 'unsafe-eval' todo lo interactivo de los
        temas (menú móvil, formulario multistep, panel de servicios) muere
        en producción con EvalError.
        """
        self.assertIn("'unsafe-eval'", CONTENT_SECURITY_POLICY['DIRECTIVES']['script-src'])

    def test_img_src_allows_local_blob_previews(self):
        """
        #CONS-15: la vista previa de la subida de la Galería del dashboard
        (partials/gallery_upload_area.html) usa URL.createObjectURL(); sin
        blob: en img-src la CSP de producción la bloquea.
        """
        self.assertIn('blob:', CONTENT_SECURITY_POLICY['DIRECTIVES']['img-src'])

    def test_frame_ancestors_matches_x_frame_options_deny(self):
        self.assertEqual(CONTENT_SECURITY_POLICY['DIRECTIVES']['frame-ancestors'], ["'none'"])

    def test_unused_browser_features_are_disabled(self):
        for feature in ('camera', 'microphone', 'geolocation', 'usb'):
            self.assertEqual(PERMISSIONS_POLICY[feature], [])

    def test_payment_feature_is_not_restricted(self):
        """
        Checkout Bricks podría necesitar la Payment Request API en un
        iframe cross-origin -- no está en la lista curada, a propósito
        (ver docstring de security_headers.py).
        """
        self.assertNotIn('payment', PERMISSIONS_POLICY)


class SecurityMiddlewareWiringTestCase(TestCase):
    """
    #TOOL-09: la CSP no puede ser algo que solo exista en producción. El
    EvalError de Alpine de CONS-14 pasó la suite Playwright entera porque
    config.settings.e2e no cargaba CSPMiddleware.
    """

    def test_inserts_csp_and_permissions_right_after_xframe(self):
        base = ['a', 'django.middleware.clickjacking.XFrameOptionsMiddleware', 'b']
        self.assertEqual(with_security_middleware(base), [
            'a', 'django.middleware.clickjacking.XFrameOptionsMiddleware',
            'csp.middleware.CSPMiddleware',
            'django_permissions_policy.PermissionsPolicyMiddleware', 'b',
        ])
        self.assertEqual(len(base), 3, 'no debe mutar la lista recibida')

    def test_is_idempotent(self):
        once = with_security_middleware(CSP_MIDDLEWARE[:8])
        self.assertEqual(with_security_middleware(once), once)

    def test_e2e_settings_serve_the_production_csp(self):
        self.assertIn('csp.middleware.CSPMiddleware', e2e_settings.MIDDLEWARE)
        self.assertIn('django_permissions_policy.PermissionsPolicyMiddleware', e2e_settings.MIDDLEWARE)
        self.assertIs(e2e_settings.CONTENT_SECURITY_POLICY, CONTENT_SECURITY_POLICY)
        self.assertIs(e2e_settings.PERMISSIONS_POLICY, PERMISSIONS_POLICY)


@override_settings(
    MIDDLEWARE=CSP_MIDDLEWARE,
    CONTENT_SECURITY_POLICY=CONTENT_SECURITY_POLICY,
    PERMISSIONS_POLICY=PERMISSIONS_POLICY,
)
class SecurityHeadersLiveResponseTestCase(TestCase):
    """
    Con el middleware real activo (no solo el diccionario) -- confirma
    que Django efectivamente manda el header en una respuesta real.
    """

    @classmethod
    def setUpTestData(cls):
        cls.client_obj = Client.objects.create(
            name='CSP Test Co', contact_email='contacto@csptest.test',
        )
        Domain.objects.create(
            client=cls.client_obj, domain='csptest.test', domain_type='custom',
            is_primary=True, is_active=True, is_verified=True,
        )

    def test_home_page_carries_csp_header(self):
        response = self.client.get(reverse('home'), HTTP_HOST='csptest.test')
        self.assertIn('Content-Security-Policy', response.headers)
        self.assertIn("frame-ancestors 'none'", response.headers['Content-Security-Policy'])

    def test_home_page_carries_permissions_policy_header(self):
        response = self.client.get(reverse('home'), HTTP_HOST='csptest.test')
        self.assertIn('Permissions-Policy', response.headers)
        self.assertIn('camera=()', response.headers['Permissions-Policy'])

    def test_checkout_path_has_no_csp_header(self):
        response = self.client.get('/checkout/', HTTP_HOST='csptest.test')
        self.assertNotIn('Content-Security-Policy', response.headers)

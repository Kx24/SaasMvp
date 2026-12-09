"""
Rate limit en el login de /superadmin/ (SEC-13 parte 1 / BOLT-86).

El admin no tenía límite de intentos. Ahora 5 fallos por IP+usuario en 15 min
devuelven 429 con el MISMO formulario y error que una credencial inválida
(el bloqueo no filtra información).
"""
import re

from django.contrib import admin
from django.contrib.auth.models import User
from django.core.cache import cache
from django.test import TestCase, override_settings
from django.urls import reverse

from apps.core.admin_site import SecureAdminSite

LIMIT = 5
LOGIN_URL = '/superadmin/login/'


def _errornote(response):
    match = re.search(r'class="errornote">(.*?)</p>', response.content.decode(), re.S)
    return match.group(1).strip() if match else None


@override_settings(RATE_LIMIT_ADMIN_LOGIN_LIMIT=LIMIT, RATE_LIMIT_ADMIN_LOGIN_PERIOD=900)
class AdminLoginRateLimitTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.root = User.objects.create_superuser('root', 'root@test.com', 'pass12345')
        cls.other = User.objects.create_superuser('other', 'other@test.com', 'pass12345')

    def setUp(self):
        cache.clear()

    def _login(self, username='root', password='wrong-password', ip='198.51.100.7'):
        return self.client.post(
            LOGIN_URL, {'username': username, 'password': password, 'next': '/superadmin/'},
            REMOTE_ADDR=ip, HTTP_HOST='localhost',
        )

    def _exhaust(self, username='root', ip='198.51.100.7'):
        for _ in range(LIMIT):
            self.assertEqual(self._login(username, ip=ip).status_code, 200)

    def test_sixth_failed_attempt_returns_429(self):
        self._exhaust()
        self.assertEqual(self._login().status_code, 429)

    def test_correct_password_also_blocked_at_limit(self):
        self._exhaust()
        response = self._login(password='pass12345')
        self.assertEqual(response.status_code, 429)
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_429_is_indistinguishable_from_bad_credentials(self):
        invalid = self._login()
        self.assertIsNotNone(_errornote(invalid))
        cache.clear()
        self._exhaust()
        blocked = self._login()
        self.assertEqual(blocked.status_code, 429)
        self.assertEqual(_errornote(blocked), _errornote(invalid))
        self.assertNotContains(blocked, 'intentos', status_code=429)

    def test_counter_does_not_cross_ips_or_users(self):
        self._exhaust()
        self.assertEqual(self._login(ip='203.0.113.9').status_code, 200)
        self.assertEqual(self._login(username='other').status_code, 200)

    def test_successful_login_under_threshold_redirects_and_resets(self):
        for _ in range(LIMIT - 1):
            self._login()
        self.assertEqual(self._login(password='pass12345').status_code, 302)
        self.client.logout()
        # contador reiniciado: otros LIMIT fallos antes de bloquear
        self._exhaust()
        self.assertEqual(self._login().status_code, 429)

    @override_settings(RATE_LIMIT_ADMIN_LOGIN_LIMIT=2)
    def test_limit_setting_is_respected(self):
        self._login()
        self._login()
        self.assertEqual(self._login().status_code, 429)

    def test_failed_attempts_are_logged_without_plaintext_username(self):
        with self.assertLogs('apps.core.admin_site', level='WARNING') as logs:
            self._login(username='root')
        output = ' '.join(logs.output)
        self.assertNotIn('root', output.replace('rate', ''))
        self.assertNotIn('wrong-password', output)


class SecureAdminSiteTests(TestCase):
    def test_default_site_is_secure_admin_site(self):
        self.assertIsInstance(admin.site, SecureAdminSite)

    def test_index_served_to_logged_superuser(self):
        User.objects.create_superuser('boss', 'boss@test.com', 'pass12345')
        self.client.login(username='boss', password='pass12345')
        response = self.client.get(reverse('admin:index'), HTTP_HOST='localhost')
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Panel de Administración de Tenants')

"""
Segundo factor TOTP en /superadmin/ (SEC-13 parte 2 / BOLT-87).

Apagado por defecto (ADMIN_OTP_REQUIRED=False). Encendido, ni el admin ni las
vistas propias de superadmin aceptan a un usuario sin dispositivo verificado.
"""
import re
from importlib import import_module
from io import StringIO

from django.contrib.auth.models import User
from django.core.cache import cache
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase, override_settings
from django_otp.oath import TOTP


class _LazyModel:
    """Importa el modelo al primer uso: sin `django_otp` en INSTALLED_APPS el
    import falla al cargar el módulo; así los tests cargan y fallan por su cuenta."""

    def __init__(self, module, name):
        self._module, self._name = module, name

    def __getattr__(self, attr):
        return getattr(getattr(import_module(self._module), self._name), attr)


StaticDevice = _LazyModel('django_otp.plugins.otp_static.models', 'StaticDevice')
StaticToken = _LazyModel('django_otp.plugins.otp_static.models', 'StaticToken')
TOTPDevice = _LazyModel('django_otp.plugins.otp_totp.models', 'TOTPDevice')

LOGIN_URL = '/superadmin/login/'
HOST = {'HTTP_HOST': 'localhost'}


def _errornote(response):
    match = re.search(r'class="errornote">(.*?)</p>', response.content.decode(), re.S)
    return match.group(1).strip() if match else None


def _valid_token(device):
    return str(TOTP(device.bin_key, device.step, device.t0, device.digits).token()).zfill(
        device.digits
    )


def _wrong_token(device):
    return str((int(_valid_token(device)) + 1) % 10 ** device.digits).zfill(device.digits)


def _make_device(user):
    return TOTPDevice.objects.create(user=user, name='default', confirmed=True)


class OtpOffByDefaultTests(TestCase):
    def test_setting_default_is_false(self):
        from django.conf import settings
        self.assertFalse(settings.ADMIN_OTP_REQUIRED)

    def test_force_login_superuser_enters_admin(self):
        user = User.objects.create_superuser('root', 'r@test.com', 'pass12345')
        self.client.force_login(user)
        self.assertEqual(self.client.get('/superadmin/', **HOST).status_code, 200)

    def test_force_login_superuser_opens_own_views(self):
        user = User.objects.create_superuser('root', 'r@test.com', 'pass12345')
        self.client.force_login(user)
        self.assertEqual(self.client.get('/tenants/', **HOST).status_code, 200)
        self.assertEqual(self.client.get('/superadmin/nuevo/', **HOST).status_code, 200)


@override_settings(ADMIN_OTP_REQUIRED=True)
class OtpRequiredAdminTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.root = User.objects.create_superuser('root', 'r@test.com', 'pass12345')
        cls.device = _make_device(cls.root)

    def setUp(self):
        cache.clear()

    def _login(self, token, password='pass12345', ip='198.51.100.7'):
        return self.client.post(
            LOGIN_URL,
            {'username': 'root', 'password': password, 'otp_token': token,
             'next': '/superadmin/'},
            REMOTE_ADDR=ip, **HOST,
        )

    def test_unverified_session_redirected_to_admin_login(self):
        self.client.force_login(self.root)
        response = self.client.get('/superadmin/', **HOST)
        self.assertEqual(response.status_code, 302)
        self.assertIn(LOGIN_URL, response['Location'])

    def test_correct_token_enters(self):
        response = self._login(_valid_token(self.device))
        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.client.get('/superadmin/', **HOST).status_code, 200)

    def test_login_form_asks_for_token(self):
        response = self.client.get(LOGIN_URL, **HOST)
        self.assertContains(response, 'name="otp_token"')

    def test_missing_token_rejected(self):
        response = self._login('')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.client.get('/superadmin/', **HOST).status_code, 302)

    def test_wrong_token_gets_generic_message_and_counts(self):
        invalid_pw = self._login('123456', password='mala-clave')
        wrong = self._login(_wrong_token(self.device))
        self.assertEqual(wrong.status_code, 200)
        self.assertEqual(_errornote(wrong), _errornote(invalid_pw))
        self.assertNotIn('_auth_user_id', self.client.session)

    @override_settings(RATE_LIMIT_ADMIN_LOGIN_LIMIT=2)
    def test_wrong_tokens_count_for_rate_limit(self):
        self._login(_wrong_token(self.device))
        self._login(_wrong_token(self.device))
        blocked = self._login(_valid_token(self.device))
        self.assertEqual(blocked.status_code, 429)

    def test_backup_code_works_once(self):
        static = StaticDevice.objects.create(user=self.root, name='backup', confirmed=True)
        code = StaticToken.random_token()
        StaticToken.objects.create(device=static, token=code)
        self.assertEqual(self._login(code).status_code, 302)
        self.client.logout()
        second = self._login(code)
        self.assertEqual(second.status_code, 200)
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_staff_without_device_cannot_enter(self):
        User.objects.create_user('staff', 's@test.com', 'pass12345', is_staff=True)
        response = self.client.post(
            LOGIN_URL,
            {'username': 'staff', 'password': 'pass12345', 'otp_token': '123456',
             'next': '/superadmin/'}, **HOST,
        )
        self.assertEqual(response.status_code, 200)
        self.assertNotIn('_auth_user_id', self.client.session)


@override_settings(ADMIN_OTP_REQUIRED=True)
class OtpRequiredOwnViewsTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.root = User.objects.create_superuser('root', 'r@test.com', 'pass12345')
        cls.device = _make_device(cls.root)

    def test_unverified_superuser_redirected(self):
        self.client.force_login(self.root)
        for url in ('/superadmin/nuevo/', '/tenants/'):
            response = self.client.get(url, **HOST)
            self.assertEqual(response.status_code, 302, url)
            self.assertIn(LOGIN_URL, response['Location'])

    def test_verified_superuser_opens(self):
        self.client.post(
            LOGIN_URL,
            {'username': 'root', 'password': 'pass12345',
             'otp_token': _valid_token(self.device), 'next': '/superadmin/'}, **HOST,
        )
        for url in ('/superadmin/nuevo/', '/tenants/'):
            self.assertEqual(self.client.get(url, **HOST).status_code, 200, url)

    def test_non_superuser_still_redirected(self):
        user = User.objects.create_user('plain', 'p@test.com', 'pass12345', is_staff=True)
        self.client.force_login(user)
        self.assertEqual(self.client.get('/tenants/', **HOST).status_code, 302)


class OtpEnrollCommandTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_superuser('root', 'r@test.com', 'pass12345')

    def _run(self, *args):
        out = StringIO()
        call_command('otp_enroll', *args, stdout=out)
        return out.getvalue()

    def test_creates_confirmed_device_and_prints_uri_and_ten_codes(self):
        output = self._run('root')
        device = TOTPDevice.objects.get(user=self.user)
        self.assertTrue(device.confirmed)
        self.assertIn('otpauth://totp/', output)
        self.assertIn('issuer=AndesScale', output)
        static = StaticDevice.objects.get(user=self.user)
        codes = list(static.token_set.values_list('token', flat=True))
        self.assertEqual(len(codes), 10)
        for code in codes:
            self.assertIn(code, output)

    def test_refuses_when_device_exists(self):
        self._run('root')
        key = TOTPDevice.objects.get(user=self.user).key
        with self.assertRaises(CommandError):
            self._run('root')
        self.assertEqual(TOTPDevice.objects.get(user=self.user).key, key)

    def test_replace_swaps_device(self):
        self._run('root')
        key = TOTPDevice.objects.get(user=self.user).key
        self._run('root', '--replace')
        self.assertEqual(TOTPDevice.objects.filter(user=self.user).count(), 1)
        self.assertNotEqual(TOTPDevice.objects.get(user=self.user).key, key)
        self.assertEqual(StaticToken.objects.filter(device__user=self.user).count(), 10)

    def test_unknown_user_fails_without_secrets(self):
        out = StringIO()
        with self.assertRaises(CommandError):
            call_command('otp_enroll', 'nadie', stdout=out)
        self.assertEqual(out.getvalue(), '')
        self.assertFalse(TOTPDevice.objects.exists())

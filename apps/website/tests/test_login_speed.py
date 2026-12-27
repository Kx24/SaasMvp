"""PERF-01: login rápido (Argon2), entrada directa al dashboard e Inicio sin consultas repetidas."""
from collections import Counter

from django.contrib.auth.hashers import identify_hasher, make_password
from django.contrib.auth.models import User
from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from apps.accounts.models import UserProfile
from apps.tenants.models import Client, ClientSettings, Domain
from apps.website.models import BlockedSubject, ContactSubmission

HOST = 'perf-login.test'
PASSWORD = 'pass12345'


class LoginSpeedTestCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.tenant = Client.objects.create(
            name='Perf', company_name='Perf SpA', contact_email='p@test.com',
            contact_phone='+56900000009', is_active=True,
        )
        Domain.objects.create(client=cls.tenant, domain=HOST, domain_type='custom',
                              is_primary=True, is_active=True, is_verified=True)
        ClientSettings.objects.get_or_create(client=cls.tenant)
        cls.owner = User.objects.create_user(username='perf_owner', password=PASSWORD)
        UserProfile.objects.filter(user=cls.owner).update(client=cls.tenant, role='owner')

    def _login(self, password=PASSWORD, username='perf_owner', host=HOST):
        return self.client.post(reverse('client_login'),
                                {'username': username, 'password': password}, HTTP_HOST=host)

    def test_new_passwords_use_argon2_with_owasp_cost(self):
        hasher = identify_hasher(make_password('x'))
        self.assertEqual(hasher.algorithm, 'argon2')
        # Mínimo OWASP: 19 MiB, 2 pasadas, 1 hilo. El default de Django pide 100 MiB
        # por intento, demasiado para 4 hilos en la instancia de 512 MB.
        self.assertEqual((hasher.memory_cost, hasher.time_cost, hasher.parallelism), (19456, 2, 1))

    def test_old_pbkdf2_password_still_works_and_is_upgraded(self):
        User.objects.filter(pk=self.owner.pk).update(
            password=make_password(PASSWORD, hasher='pbkdf2_sha256'))
        self.assertEqual(self._login().status_code, 302)
        self.owner.refresh_from_db()
        self.assertTrue(self.owner.password.startswith('argon2$'))
        self.client.logout()
        self.assertEqual(self._login().status_code, 302)

    def test_wrong_password_does_not_upgrade_nor_enter(self):
        old = make_password(PASSWORD, hasher='pbkdf2_sha256')
        User.objects.filter(pk=self.owner.pk).update(password=old)
        self.assertEqual(self._login('incorrecta').status_code, 200)
        self.owner.refresh_from_db()
        self.assertEqual(self.owner.password, old)

    def test_already_logged_in_goes_to_dashboard(self):
        self.client.force_login(self.owner)
        response = self.client.get(reverse('client_login'), HTTP_HOST=HOST)
        self.assertRedirects(response, reverse('dashboard'), fetch_redirect_response=False)

    def test_users_without_dashboard_access_go_home(self):
        # Staff sin perfil en este tenant: el dashboard le daría 403.
        User.objects.create_user(username='perf_staff', password=PASSWORD, is_staff=True)
        self.assertRedirects(self._login(username='perf_staff'), reverse('home'),
                             fetch_redirect_response=False)

    def test_superuser_without_tenant_goes_home(self):
        User.objects.create_superuser(username='perf_root', password=PASSWORD, email='r@test.com')
        self.assertRedirects(self._login(username='perf_root', host='localhost'), reverse('home'),
                             fetch_redirect_response=False)

    def test_dashboard_does_not_repeat_queries(self):
        for i, status in enumerate(['new', 'new', 'read']):
            ContactSubmission.objects.create(
                client=self.tenant, name=f'C{i}', email=f'c{i}@test.com',
                subject='s', message='m', status=status)
        ContactSubmission.objects.create(
            client=self.tenant, name='B', email='Bloqueado@test.com', subject='s', message='m')
        BlockedSubject.objects.create(client=self.tenant, email='bloqueado@test.com')
        self.client.force_login(self.owner)
        with CaptureQueriesContext(connection, ) as queries:
            response = self.client.get(reverse('dashboard'), HTTP_HOST=HOST)
        self.assertEqual(response.status_code, 200)
        repeated = [sql for sql, n in Counter(q['sql'] for q in queries).items() if n > 1]
        self.assertEqual(repeated, [])
        self.assertLessEqual(len(queries), 13)
        self.assertEqual(response.context['total_contacts'], 3)
        self.assertEqual(response.context['contacts_today'], 3)
        self.assertEqual(response.context['unread_contacts'], 2)

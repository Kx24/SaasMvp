"""DASH-12d: accesos de Inicio y el mismo nombre en el menú y en cada pantalla."""
import re

from django.contrib.auth.models import User
from django.urls import reverse

from apps.accounts.models import UserProfile
from apps.core.testing import FakeCloudinaryMixin
from apps.tenants.modules import MODULES
from apps.website.models import ContactSubmission

from .test_support_dashboard import DashboardTestCase


class ScreenNameTests(FakeCloudinaryMixin, DashboardTestCase):
    slug = 'mismonombre'

    def test_every_menu_entry_opens_a_screen_with_its_name(self):
        entries = [entry for module in MODULES for entry in module.menu]
        self.assertTrue(entries)
        for entry in entries:
            with self.subTest(entry=entry.label):
                html = self.get(reverse(entry.url_name)).content.decode()
                heading = re.search(r'<h1[^>]*>(.*?)</h1>', html, re.S).group(1).strip()
                title = re.search(r'<title>(.*?)\|', html, re.S).group(1).strip()
                self.assertEqual((heading, title), (entry.label, entry.label))

    def test_breadcrumb_uses_the_menu_name(self):
        html = self.get(reverse('create_service')).content.decode()
        self.assertRegex(html, r'href="%s"[^>]*>Secciones</a>' % reverse('dashboard_sections'))


class HomeShortcutsTests(FakeCloudinaryMixin, DashboardTestCase):
    slug = 'accesos'

    def shortcuts(self):
        html = self.get(reverse('dashboard')).content.decode()
        return re.search(r'<section[^>]*data-section="shortcuts".*?</section>', html, re.S).group(0)

    def login_as(self, role):
        user = User.objects.create_user(username=f'{role}_acc', password='x12345678-acc')
        UserProfile.objects.filter(user=user).update(client=self.tenant, role=role)
        self.client.force_login(user)

    def test_owner_reaches_the_most_used_tasks(self):
        block = self.shortcuts()
        for name in ('dashboard_media', 'create_service', 'dashboard_contacts'):
            self.assertIn(f'href="{reverse(name)}"', block)
        self.assertNotRegex(block.split('>', 1)[0], r'\bhidden\b')

    def test_shows_unread_only_from_this_tenant(self):
        ContactSubmission.objects.create(
            client=self.other, name='Ajeno', email='a@x.test', message='hola')
        self.assertNotIn('sin leer', self.shortcuts())
        ContactSubmission.objects.create(
            client=self.tenant, name='Propio', email='p@x.test', message='hola')
        self.assertIn('1 sin leer', ' '.join(self.shortcuts().split()))

    def test_viewer_does_not_get_actions_that_answer_403(self):
        # Antes el visor veía "Editar secciones", que le respondía 403.
        self.login_as('viewer')
        response = self.get(reverse('dashboard'))
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, 'data-section="shortcuts"')
        self.assertNotContains(response, 'href="%s"' % reverse('dashboard_sections'))

"""DASH-02a: barra inferior móvil generada desde ``dash_menu`` (sin listas fijas)."""
import re
from unittest import mock

from django.contrib.auth.models import User
from django.urls import reverse

from apps.accounts.models import UserProfile
from apps.tenants import modules
from apps.website.tests.test_support_dashboard import DashboardTestCase


def _between(html, start, end):
    i = html.index(start)
    return html[i:html.index(end, i)]


class BottomNavTests(DashboardTestCase):
    slug = 'botnav'

    def page_for(self, role):
        user = User.objects.create_user(username=f'{role}_bn', password='x12345678-bn')
        UserProfile.objects.filter(user=user).update(client=self.tenant, role=role)
        self.client.force_login(User.objects.get(pk=user.pk))
        response = self.get(reverse('dashboard'))
        self.assertEqual(response.status_code, 200)
        html = response.content.decode()
        self.assertIn('id="bottom-nav"', html)
        nav = _between(html, 'id="bottom-nav"', '<!-- /bottom-nav -->')
        more = _between(nav, 'id="bottom-more"', '</details>')
        main = nav[:nav.index('<details')]
        return html, re.findall(r'<a [^>]*>(.*?)</a>', main, re.S), more

    @staticmethod
    def labels(fragments):
        return [re.sub(r'<[^>]+>|\s+', ' ', f).strip() for f in fragments]

    def test_owner_bar_and_more(self):
        html, links, more = self.page_for('owner')
        text = ' '.join(self.labels(links))
        for label in ('Inicio', 'Publicar', 'Mensajes'):
            self.assertIn(label, text)
        self.assertIn('Más', _between(html, 'id="bottom-nav"', '<!-- /bottom-nav -->'))
        for label in ('Portada', 'Secciones', 'Marca', 'Ver sitio', 'Cerrar sesión'):
            self.assertIn(label, more)
        self.assertNotIn('<script', more)

    def test_current_entry_is_marked(self):
        html, _, _ = self.page_for('owner')
        nav = _between(html, 'id="bottom-nav"', '<!-- /bottom-nav -->')
        self.assertEqual(nav.count('aria-current="page"'), 1)

    def test_viewer_has_no_holes(self):
        _, links, more = self.page_for('viewer')
        text = ' '.join(self.labels(links))
        self.assertIn('Inicio', text)
        self.assertIn('Publicar', text)
        self.assertNotIn('Mensajes', text)
        for label in ('Portada', 'Secciones', 'Marca'):
            self.assertNotIn(label, more)
        self.assertIn('Cerrar sesión', more)

    def test_disabled_module_leaves_no_entry(self):
        real = modules.is_enabled
        with mock.patch(
                'apps.accounts.context_processors.is_enabled',
                side_effect=lambda c, k: False if k == 'media' else real(c, k)):
            _, links, _ = self.page_for('owner')
        self.assertNotIn('Publicar', ' '.join(self.labels(links)))

    def test_no_hamburger_drawer_or_htmx(self):
        html, _, _ = self.page_for('owner')
        self.assertNotIn('Abrir menú', html)
        self.assertNotIn('htmx.org', html)
        self.assertNotIn('dashboard-sidebar" x-ref', html)

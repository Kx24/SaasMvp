"""DASH-01: el menú del dashboard se agrupa por tareas desde el registro de módulos."""
from unittest import mock

from django.contrib.auth.models import User
from django.test import RequestFactory, SimpleTestCase
from django.urls import reverse

from apps.accounts.context_processors import dashboard_menu
from apps.accounts.models import UserProfile
from apps.tenants import modules
from apps.website.models import Section
from apps.website.tests.test_support_dashboard import DashboardTestCase


def group_map(groups):
    return {g['key']: [e.url_name for e in g['entries']] for g in groups}


class MenuRegistryTests(SimpleTestCase):
    def test_group_order_is_fixed(self):
        self.assertEqual(
            [key for key, _ in modules.MENU_GROUPS],
            ['inicio', 'publicar', 'mensajes', 'mi_sitio', 'ajustes'])
        self.assertEqual(dict(modules.MENU_GROUPS)['mi_sitio'], 'Mi sitio')

    def test_every_entry_has_a_known_group(self):
        keys = {key for key, _ in modules.MENU_GROUPS}
        for module in modules.MODULES:
            for entry in module.menu:
                self.assertIn(entry.group, keys, entry.label)

    def test_entry_assignment(self):
        by_url = {e.url_name: e for m in modules.MODULES for e in m.menu}
        self.assertEqual(by_url['dashboard'].group, 'inicio')
        self.assertEqual(by_url['dashboard_media'].group, 'publicar')
        self.assertEqual(by_url['dashboard_media'].label, 'Publicar')
        self.assertEqual(by_url['dashboard_contacts'].group, 'mensajes')
        self.assertEqual(by_url['dashboard_portada'].group, 'mi_sitio')
        self.assertEqual(by_url['dashboard_sections'].group, 'mi_sitio')
        self.assertEqual(by_url['dashboard_branding'].group, 'ajustes')

    def test_active_for_marks_parent_entry(self):
        sections = next(
            e for m in modules.MODULES for e in m.menu if e.url_name == 'dashboard_sections')
        self.assertIn('edit_section_dashboard', sections.match_names)
        self.assertIn('dashboard_sections', sections.match_names)


class MenuContextTests(DashboardTestCase):
    slug = 'menugrp'

    def menu_for(self, role):
        user = User.objects.create_user(username=f'{role}_menu', password='x12345678-mn')
        UserProfile.objects.filter(user=user).update(client=self.tenant, role=role)
        user = User.objects.get(pk=user.pk)  # el `profile` cacheado no trae el cliente
        request = RequestFactory().get('/dashboard/')
        request.user = user
        request.client = self.tenant
        return dashboard_menu(request)

    def test_owner_gets_all_groups_in_order(self):
        groups = self.menu_for('owner')['dash_menu']
        self.assertEqual([g['key'] for g in groups],
                         ['inicio', 'publicar', 'mensajes', 'mi_sitio', 'ajustes'])
        self.assertEqual(group_map(groups)['mi_sitio'],
                         ['dashboard_portada', 'dashboard_sections'])
        self.assertEqual(group_map(groups)['ajustes'], ['dashboard_branding'])

    def test_viewer_has_no_empty_groups(self):
        groups = self.menu_for('viewer')['dash_menu']
        self.assertEqual([g['key'] for g in groups], ['inicio', 'publicar'])
        self.assertTrue(all(g['entries'] for g in groups))

    def test_editor_has_no_ajustes(self):
        keys = [g['key'] for g in self.menu_for('editor')['dash_menu']]
        self.assertIn('mi_sitio', keys)
        self.assertNotIn('ajustes', keys)

    def test_disabled_module_hides_entry_unless_visible_when_disabled(self):
        real = modules.is_enabled
        with mock.patch(
                'apps.accounts.context_processors.is_enabled',
                side_effect=lambda c, k: False if k in ('media', 'contact') else real(c, k)):
            keys = [g['key'] for g in self.menu_for('owner')['dash_menu']]
        self.assertNotIn('publicar', keys)  # módulo apagado, sin menu_visible_when_disabled
        self.assertIn('mensajes', keys)  # Contacto lo mantiene visible

    def test_rendered_menu_marks_parent_with_aria_current(self):
        section = Section.objects.create(
            client=self.tenant, section_type='about', title='Q', order=20, is_active=True)
        response = self.get(reverse('edit_section_dashboard', args=[section.id]))
        self.assertEqual(response.status_code, 200)
        html = response.content.decode()
        # Una en el menú lateral y otra en "Más" de la barra inferior (DASH-02a).
        self.assertEqual(html.count('aria-current="page"'), 2)
        idx = html.index('aria-current="page"')
        self.assertIn('Secciones', html[idx:idx + 900])
        self.assertEqual(html.count('<h1'), 1)

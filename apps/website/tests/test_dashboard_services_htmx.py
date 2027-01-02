"""DASH-03a: ocultar, destacar y mover servicios desde la lista, sin recargar (htmx)."""
import json
import re

from django.urls import reverse

from apps.accounts.models import UserProfile
from apps.website.models import Service

from .test_support_dashboard import DashboardTestCase, make_owner


class ServiceListHtmxTests(DashboardTestCase):
    slug = 'dash-acciones'

    def setUp(self):
        super().setUp()
        self.a, self.b, self.c = (
            Service.objects.create(client=self.tenant, name=name, description='d', order=order)
            for name, order in (('Alfa 3H', 10), ('Beta 3H', 20), ('Gama 3H', 30)))
        self.ajeno = Service.objects.create(
            client=self.other, name='Ajeno 3H', description='d', order=10)

    def hx(self, url_name, *args, data=None):
        return self.post(reverse(url_name, args=args), data, headers={'HX-Request': 'true'})

    def move(self, service, direction):
        return self.hx('reorder_services', data={'move': service.pk, 'direction': direction})

    def names(self, client=None):
        return list(Service.objects.filter(client=client or self.tenant)
                    .order_by('order').values_list('name', flat=True))

    def notice(self, response):
        return json.loads(response['HX-Trigger'])['dash:done']

    # ---- respuesta ----

    def test_toggle_active_returns_only_the_updated_list(self):
        response = self.hx('toggle_service_active', self.b.pk)
        self.assertEqual(response.status_code, 200)
        html = response.content.decode()
        self.assertTrue(html.strip().startswith('<div id="service-list"'), html[:80])
        self.assertNotIn('<html', html)
        self.assertEqual(html.count('Oculto</span>'), 1)
        self.assertIn('aria-label="Mostrar Beta 3H"', html)
        self.assertIn('aria-label="Ocultar Alfa 3H"', html)
        self.assertNotIn('Ajeno 3H', html)
        self.assertEqual(self.notice(response), 'Beta 3H: oculto')
        self.b.refresh_from_db()
        self.assertFalse(self.b.is_active)

    def test_toggle_featured_returns_the_updated_list(self):
        response = self.hx('toggle_service_featured', self.a.pk)
        self.assertContains(response, 'Destacado</span>', count=1)
        self.assertEqual(self.notice(response), 'Alfa 3H: destacado')
        self.a.refresh_from_db()
        self.assertTrue(self.a.is_featured)

    def test_toggles_refuse_get(self):
        for name in ('toggle_service_active', 'toggle_service_featured'):
            with self.subTest(name):
                self.assertEqual(self.get(reverse(name, args=[self.a.pk])).status_code, 405)
        self.a.refresh_from_db()
        self.assertEqual((self.a.is_active, self.a.is_featured), (True, False))

    # ---- mover ----

    def test_move_up_and_down(self):
        html = self.move(self.c, 'up').content.decode()
        self.assertEqual(self.names(), ['Alfa 3H', 'Gama 3H', 'Beta 3H'])
        self.assertLess(html.index('Gama 3H'), html.index('Beta 3H'))
        self.move(self.a, 'down')
        self.assertEqual(self.names(), ['Gama 3H', 'Alfa 3H', 'Beta 3H'])

    def test_move_works_when_services_share_the_same_order(self):
        Service.objects.filter(client=self.tenant).update(order=0)
        self.move(self.c, 'up')
        self.assertEqual(self.names(), ['Alfa 3H', 'Gama 3H', 'Beta 3H'])

    def test_move_past_the_ends_changes_nothing(self):
        self.assertEqual(self.move(self.a, 'up').status_code, 200)
        self.assertEqual(self.move(self.c, 'down').status_code, 200)
        self.assertEqual(self.names(), ['Alfa 3H', 'Beta 3H', 'Gama 3H'])

    def test_move_rejects_bad_input_and_other_tenants(self):
        self.assertEqual(self.move(self.a, 'sideways').status_code, 400)
        self.assertEqual(self.hx('reorder_services', data={
            'move': 'x', 'direction': 'up'}).status_code, 400)
        self.assertEqual(self.move(self.ajeno, 'down').status_code, 404)
        self.ajeno.refresh_from_db()
        self.assertEqual(self.ajeno.order, 10)

    def test_move_does_not_touch_other_tenants(self):
        self.move(self.b, 'up')
        self.ajeno.refresh_from_db()
        self.assertEqual(self.ajeno.order, 10)

    # ---- pantalla ----

    def test_page_loads_htmx_from_static_and_sends_csrf(self):
        html = self.get(reverse('dashboard_sections')).content.decode()
        self.assertRegex(html, r'src="/static/js/vendor/htmx\.min[^"]*\.js"')
        self.assertRegex(html, r"""hx-headers='\{"X-CSRFToken": "\w{20,}"\}'""")
        self.assertIn('role="alert"', html)

    def test_first_cannot_go_up_and_last_cannot_go_down(self):
        html = self.get(reverse('dashboard_sections')).content.decode()
        disabled = re.findall(r'<button[^>]*aria-disabled="true"[^>]*>', html)
        self.assertEqual(
            [re.search(r'aria-label="([^"]*)"', tag).group(1) for tag in disabled],
            ['Subir Alfa 3H', 'Bajar Gama 3H'])
        for tag in disabled:
            self.assertNotIn('hx-post', tag)

    def test_viewer_gets_no_actions_and_no_htmx(self):
        user = make_owner(self.tenant, username='viewer-3h')
        UserProfile.objects.filter(user=user).update(role='viewer')
        self.client.force_login(user)
        html = self.get(reverse('dashboard_sections')).content.decode()
        self.assertIn('Alfa 3H', html)
        self.assertNotIn('hx-', html)
        self.assertNotIn('htmx', html)
        self.assertEqual(self.hx('toggle_service_active', self.a.pk).status_code, 403)
        self.assertEqual(self.move(self.b, 'up').status_code, 403)
        self.assertEqual(self.names(), ['Alfa 3H', 'Beta 3H', 'Gama 3H'])

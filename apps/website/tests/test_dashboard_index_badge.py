"""DASH-10: el badge de "Contactos totales" solo aparece con contactos hoy."""
from django.urls import reverse

from apps.website.models import ContactSubmission

from .test_support_dashboard import DashboardTestCase


class IndexBadgeTests(DashboardTestCase):
    slug = 'idxbadge'

    def add_contacts(self, n):
        for i in range(n):
            ContactSubmission.objects.create(
                client=self.tenant, name=f'N{i}', email=f'n{i}@x.test', message='hola')

    def test_sin_contactos_hoy_no_hay_badge(self):
        html = self.get(reverse('dashboard')).content.decode()
        self.assertNotIn('>--<', html.replace(' ', '').replace('\n', ''))
        self.assertNotIn('bg-green-100 px-2 py-1 rounded-full', html)
        self.assertNotIn(' hoy', html)

    def test_con_contactos_hoy_muestra_mas_n_hoy(self):
        self.add_contacts(2)
        html = self.get(reverse('dashboard')).content.decode()
        self.assertIn('+2 hoy', html)

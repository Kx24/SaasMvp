"""
SRV-01: la portada de Servelec nunca queda vacía.

En producción la Section hero tenía slot_key='empty' (default del modelo) y la
foto en `image`; el tema solo dibujaba el fondo. Se ejercita el request real.
"""
import re

import cloudinary
from django.test import TestCase
from django.urls import reverse

from apps.tenants.models import Client, Domain
from apps.website.models import Section

DEFAULT_SUBTITLE = 'Ingeniería y servicios para la industria'
DEFAULT_DESCRIPTION = 'Cuéntanos qué necesitas y te preparamos una cotización.'


class ServelecHeroTest(TestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        # La CI no tiene cloud_name y sin él no se arman las URLs.
        previous = cloudinary.config().cloud_name
        cloudinary.config(cloud_name='test-cloud')
        cls.addClassCleanup(cloudinary.config, cloud_name=previous)

    def _tenant(self, slug='srv', template='themes/servelec'):
        client = Client.objects.create(
            name=f'Empresa {slug}', slug=slug, template=template,
            contact_email=f'c@{slug}.test')
        client.settings.company_name = f'Empresa {slug}'
        client.settings.enable_gallery = False
        client.settings.save()
        Domain.objects.create(client=client, domain=f'{slug}.test', domain_type='custom',
                              is_primary=True, is_active=True, is_verified=True)
        return client

    def _hero(self, slug='srv'):
        """HTML de <section id="hero">, no de toda la página."""
        response = self.client.get(reverse('home'), HTTP_HOST=f'{slug}.test')
        self.assertEqual(response.status_code, 200)
        match = re.search(r'<section id="hero".*?</section>', response.content.decode(), re.S)
        self.assertIsNotNone(match)
        return match.group(0)

    def test_production_row_shows_title_texts_button_and_image(self):
        Section.objects.create(
            client=self._tenant(), section_type='hero', slot_key='empty',
            title='Titular 7Q', subtitle='Bajada 7Q', description='Detalle 7Q',
            image='srv/sections/foto-seccion')
        html = self._hero()
        self.assertEqual(html.count('<h1'), 1)
        for expected in ('Titular 7Q', 'Bajada 7Q', 'Detalle 7Q',
                         'Solicitar cotización', 'href="#contacto"', 'foto-seccion'):
            self.assertIn(expected, html)
        self.assertNotIn(DEFAULT_SUBTITLE, html)
        self.assertNotIn(DEFAULT_DESCRIPTION, html)

    def test_background_image_wins_over_section_image(self):
        Section.objects.create(
            client=self._tenant(), section_type='hero', title='T', slot_key='empty',
            image='srv/sections/foto-seccion', background_image='srv/sections/foto-fondo')
        html = self._hero()
        self.assertIn('foto-fondo', html)
        self.assertNotIn('foto-seccion', html)

    def _assert_defaults(self, html):
        for expected in ('Empresa srv', DEFAULT_SUBTITLE, DEFAULT_DESCRIPTION,
                         'Solicitar cotización'):
            self.assertIn(expected, html)
        self.assertNotIn('<img', html)

    def test_empty_section_shows_default_texts(self):
        Section.objects.create(client=self._tenant(), section_type='hero', title='')
        self._assert_defaults(self._hero())

    def test_missing_section_shows_default_texts(self):
        self._tenant()
        self._assert_defaults(self._hero())

    def test_missing_section_does_not_leak_other_tenant_hero(self):
        self._tenant()
        Section.objects.create(client=self._tenant('otro'), section_type='hero',
                               title='Titular ajeno', image='otro/sections/foto-ajena')
        html = self._hero()
        self.assertNotIn('Titular ajeno', html)
        self.assertNotIn('foto-ajena', html)

    def test_default_theme_does_not_get_servelec_texts(self):
        Section.objects.create(client=self._tenant('def', 'themes/default'),
                               section_type='hero', title='T', slot_key='hero')
        html = self._hero('def')
        self.assertNotIn(DEFAULT_SUBTITLE, html)
        self.assertNotIn(DEFAULT_DESCRIPTION, html)

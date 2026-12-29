"""DASH-12b: barra de guardar, cambios sin guardar y campos sin zoom en el celular."""
import re

from django.urls import reverse

from apps.core.testing import FakeCloudinaryMixin
from apps.website.models import GalleryItem, Section, Service

from .test_support_dashboard import DashboardTestCase

FIELD = re.compile(r'<(input|textarea|select)\b[^>]*>', re.S)
NOT_TYPED = re.compile(r'type="(hidden|file|checkbox|radio|color|submit)"')


class SaveBarTests(FakeCloudinaryMixin, DashboardTestCase):
    slug = 'dash-guardar'
    gallery = True

    def setUp(self):
        super().setUp()
        self.hero = Section.objects.filter(client=self.tenant, section_type='hero').first() or (
            Section.objects.create(client=self.tenant, section_type='hero', title='Hola'))
        self.service = Service.objects.create(client=self.tenant, name='S', description='d')
        self.item = GalleryItem.objects.create(
            client=self.tenant, service=self.service, image='x/y', title='Foto')

    def _forms(self):
        return {
            'servicio nuevo': reverse('create_service'),
            'servicio': reverse('edit_service_dashboard', args=[self.service.id]),
            'sección': reverse('edit_section_dashboard', args=[self.hero.id]),
            'marca': reverse('dashboard_branding'),
            'portada': reverse('dashboard_portada'),
            'foto': reverse('gallery_item_edit', args=[self.item.id]),
        }

    def _html(self, url):
        response = self.get(url)
        self.assertEqual(response.status_code, 200)
        return response.content.decode()

    def test_every_edit_form_has_one_save_bar(self):
        for name, url in self._forms().items():
            with self.subTest(name):
                html = self._html(url)
                self.assertEqual(len(re.findall(r'<form[^>]*\bdata-save-form\b', html)), 1)
                self.assertEqual(html.count('data-save-bar'), 1)
                self.assertIn('js/dashboard/save_form.js', html)

    def test_typed_fields_do_not_make_the_phone_zoom(self):
        # Safari acerca la pantalla si el campo tiene letra de menos de 16 px.
        urls = {**self._forms(), 'galería': reverse('dashboard_gallery'),
                'publicar': reverse('dashboard_media')}
        for name, url in urls.items():
            small = [
                tag.group(0)[:90] for tag in FIELD.finditer(self._html(url))
                if not NOT_TYPED.search(tag.group(0))
                and re.search(r'(?<![:\w-])text-(xs|sm)\b', tag.group(0))]
            with self.subTest(name):
                self.assertEqual(small, [])

    def test_a_form_returned_with_errors_counts_as_unsaved(self):
        url = self._forms()['servicio']
        self.assertNotIn('data-unsaved', self._html(url))
        response = self.post(url, {'name': '', 'description': 'cambio'})
        self.assertContains(response, 'data-unsaved')
        url = self._forms()['sección']
        self.assertNotIn('data-unsaved', self._html(url))
        self.assertContains(self.post(url, {'title': ''}), 'data-unsaved')

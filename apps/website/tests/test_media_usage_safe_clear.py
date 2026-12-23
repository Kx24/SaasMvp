"""MOD-01 3b-1: quitar/reemplazar una imagen no destruye el archivo que Medios usa."""
from unittest import mock

from django.urls import reverse

from apps.website.models import MediaAsset, Section, Service

from .test_support_dashboard import DESTROY, UPLOAD, DashboardTestCase, png_file

PID = 'dash-safe/sections/compartida'
LONG = 'image/upload/v123/' + PID + '.jpg'


class SafeClearTests(DashboardTestCase):
    slug = 'dash-safe'

    def asset(self, value=LONG):
        return MediaAsset.objects.create(
            client=self.tenant, kind='image', image=value, legacy_import=True)

    def section_data(self, **extra):
        return {'title': 'T', 'subtitle': '', 'description': '', 'order': 1,
                'is_active': 'on', **extra}

    def test_clear_section_image_keeps_shared_file(self):
        asset = self.asset()
        section = Section.objects.create(
            client=self.tenant, section_type='about', title='T', image=PID, image_media=asset)
        with mock.patch(DESTROY) as destroy:
            self.post(reverse('edit_section_dashboard', args=[section.id]),
                      self.section_data(clear_image='on'))
        destroy.assert_not_called()
        section.refresh_from_db()
        self.assertFalse(section.image)
        self.assertIsNone(section.image_media)
        self.assertTrue(MediaAsset.objects.filter(pk=asset.pk).exists())

    def test_replace_section_image_keeps_shared_file_and_resets_media(self):
        asset = self.asset()
        section = Section.objects.create(
            client=self.tenant, section_type='about', title='T', image=PID, image_media=asset)
        with mock.patch(DESTROY) as destroy, \
                mock.patch(UPLOAD, return_value={'public_id': 'dash-safe/sections/nueva'}):
            self.post(reverse('edit_section_dashboard', args=[section.id]),
                      {**self.section_data(), 'image': png_file()})
        destroy.assert_not_called()
        section.refresh_from_db()
        self.assertEqual(str(section.image), 'dash-safe/sections/nueva')
        self.assertIsNone(section.image_media)

    def test_clear_service_image_keeps_shared_file(self):
        asset = self.asset()
        service = Service.objects.create(
            client=self.tenant, name='S', image=PID, image_media=asset)
        with mock.patch(DESTROY) as destroy:
            self.post(reverse('edit_service_dashboard', args=[service.id]),
                      {'name': 'S', 'description': 'd', 'order': 1, 'clear_image': 'on'})
        destroy.assert_not_called()
        service.refresh_from_db()
        self.assertFalse(service.image)
        self.assertIsNone(service.image_media)

    def test_clear_service_image_destroys_when_unshared(self):
        service = Service.objects.create(client=self.tenant, name='S', image=PID)
        with mock.patch(DESTROY) as destroy:
            self.post(reverse('edit_service_dashboard', args=[service.id]),
                      {'name': 'S', 'description': 'd', 'order': 1, 'clear_image': 'on'})
        destroy.assert_called_once()

    def test_portada_background_replace_keeps_shared_file(self):
        asset = self.asset()
        hero = Section.objects.create(
            client=self.tenant, section_type='hero', title='', slot_key='hero',
            background_image=PID, background_media=asset)
        with mock.patch(DESTROY) as destroy, \
                mock.patch(UPLOAD, return_value={'public_id': 'dash-safe/sections/fondo'}):
            self.post(reverse('dashboard_portada'),
                      {'action': 'save_hero_config', 'background_image': png_file()})
        destroy.assert_not_called()
        hero.refresh_from_db()
        self.assertEqual(str(hero.background_image), 'dash-safe/sections/fondo')
        self.assertIsNone(hero.background_media)

"""
#CONS-16: las fotos de la Portada (hero) y de la galería de un servicio no
dependen del módulo Galería.

gallery_item_add/edit/delete/toggle atienden a tres dueños (Section hero,
Section gallery y Service), pero llevaban @module_required('gallery'): con
enable_gallery apagado (andesscale en producción) "Agregar foto" de la
Portada daba 404 en /dashboard/gallery/add/. Solo la galería propiamente
tal exige el módulo.
"""
from unittest import mock

from django.urls import reverse

from apps.website.models import GalleryItem, Section, Service

from .test_support_dashboard import UPLOAD, DashboardTestCase, png_file


class HeroImagesWithoutGalleryModuleTests(DashboardTestCase):
    slug = 'dash-hero'
    gallery = False

    def setUp(self):
        super().setUp()
        self.hero = Section.objects.create(
            client=self.tenant, section_type='hero', title='', order=0, slot_key='hero')
        self.hero_item = GalleryItem.objects.create(
            client=self.tenant, section=self.hero, image='dash-hero/gallery/h', title='H')
        self.gallery = Section.objects.create(
            client=self.tenant, section_type='gallery', title='', order=1)
        self.gallery_item = GalleryItem.objects.create(
            client=self.tenant, section=self.gallery, image='dash-hero/gallery/g', title='G')
        self.service = Service.objects.create(client=self.tenant, name='Servicio', is_active=True)

    def test_add_hero_image_works_without_gallery_module(self):
        with mock.patch(UPLOAD, return_value={'public_id': 'dash-hero/gallery/nueva'}):
            response = self.post(reverse('gallery_item_add'),
                                 {'gallery_type': 'hero', 'image': png_file()})
        self.assertRedirects(response, reverse('dashboard_portada'), fetch_redirect_response=False)
        self.assertTrue(GalleryItem.objects.filter(
            client=self.tenant, section=self.hero, image__contains='nueva').exists())

    def test_add_service_image_works_without_gallery_module(self):
        with mock.patch(UPLOAD, return_value={'public_id': 'dash-hero/gallery/srv'}):
            response = self.post(reverse('gallery_item_add'),
                                 {'service_id': self.service.id, 'image': png_file()})
        self.assertEqual(response.status_code, 302)
        self.assertTrue(GalleryItem.objects.filter(client=self.tenant, service=self.service).exists())

    def test_add_to_gallery_still_requires_the_module(self):
        with mock.patch(UPLOAD, return_value={'public_id': 'dash-hero/gallery/x'}) as upload:
            response = self.post(reverse('gallery_item_add'),
                                 {'gallery_type': 'gallery', 'image': png_file()})
        self.assertEqual(response.status_code, 404)
        upload.assert_not_called()

    def test_hero_item_can_be_edited_toggled_and_deleted(self):
        self.assertEqual(self.get(reverse('gallery_item_edit', args=[self.hero_item.id])).status_code, 200)
        self.post(reverse('gallery_item_toggle', args=[self.hero_item.id]))
        self.hero_item.refresh_from_db()
        self.assertFalse(self.hero_item.is_active)
        response = self.post(reverse('gallery_item_delete', args=[self.hero_item.id]))
        self.assertRedirects(response, reverse('dashboard_portada'), fetch_redirect_response=False)
        self.assertFalse(GalleryItem.objects.filter(id=self.hero_item.id).exists())

    def test_gallery_item_routes_still_require_the_module(self):
        for name in ('gallery_item_edit', 'gallery_item_toggle', 'gallery_item_delete'):
            with self.subTest(name=name):
                url = reverse(name, args=[self.gallery_item.id])
                response = self.post(url) if name != 'gallery_item_edit' else self.get(url)
                self.assertEqual(response.status_code, 404)
        self.assertTrue(GalleryItem.objects.filter(id=self.gallery_item.id, is_active=True).exists())

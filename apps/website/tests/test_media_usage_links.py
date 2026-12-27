"""BOLT-98 (MOD-01): cada uso de un medio enlaza a la pantalla donde se cambia."""
from unittest import mock

from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse

from apps.core.cloudinary_utils import media_asset_usages, media_usage_links_map
from apps.website.models import GalleryItem, MediaAsset, Section, Service

from .test_support_dashboard import DashboardTestCase

PID = 'tenants/usl/media/foto'


class MediaUsageLinksTests(DashboardTestCase):
    slug = 'usl'
    gallery = True

    def setUp(self):
        super().setUp()
        self.asset = MediaAsset.objects.create(client=self.tenant, kind='image', image=PID)

    def section(self, kind, client=None, **kwargs):
        return Section.objects.create(
            client=client or self.tenant, section_type=kind, title=kind.title(), **kwargs)

    def links(self):
        return media_usage_links_map(self.tenant, [self.asset.pk])[self.asset.pk]

    def test_each_usage_links_to_its_edit_screen(self):
        about = self.section('about', image_media=self.asset, order=10)
        hero = self.section('hero', background_media=self.asset, slot_key='hero', order=20)
        gallery = self.section('gallery', order=30)
        service = Service.objects.create(
            client=self.tenant, name='Corte', image_media=self.asset)
        photo = GalleryItem.objects.create(
            client=self.tenant, section=hero, media=self.asset, order=1)
        shot = GalleryItem.objects.create(
            client=self.tenant, section=gallery, media=self.asset, order=2)
        links = self.links()
        self.assertEqual([(u['label'], u['url']) for u in links], [
            ('Sección «About»', reverse('edit_section_dashboard', args=[about.pk])),
            ('Fondo de «Hero»', reverse('edit_section_dashboard', args=[hero.pk])),
            ('Servicio «Corte»', reverse('edit_service_dashboard', args=[service.pk])),
            ('Portada', reverse('gallery_item_edit', args=[photo.pk])),
            ('Galería', reverse('gallery_item_edit', args=[shot.pk])),
        ])
        for usage in links:
            self.assertEqual(self.get(usage['url']).status_code, 200, usage['label'])

    def test_every_gallery_photo_keeps_its_own_link(self):
        gallery = self.section('gallery')
        for _ in range(2):
            GalleryItem.objects.create(client=self.tenant, section=gallery, media=self.asset)
        self.assertEqual(len({u['url'] for u in self.links()}), 2)
        self.assertEqual(media_asset_usages(self.asset), ['Galería'])  # rótulos sin repetir

    def test_places_without_edit_screen_have_no_link(self):
        """El fondo solo se edita en el hero; la galería, con su módulo activo."""
        self.section('contact', background_media=self.asset)
        gallery = self.section('gallery')
        GalleryItem.objects.create(client=self.tenant, section=gallery, media=self.asset)
        self.tenant.settings.enable_gallery = False
        self.tenant.settings.save(update_fields=['enable_gallery'])
        self.assertEqual([u['url'] for u in self.links()], [None, None])

    def test_other_tenant_objects_never_appear(self):
        Service.objects.create(client=self.other, name='Ajeno', image_media=self.asset)
        self.section('about', client=self.other, image_media=self.asset)
        self.assertEqual(self.links(), [])
        self.assertEqual(
            media_usage_links_map(self.other, [self.asset.pk])[self.asset.pk][0]['label'],
            'Sección «About»')

    def test_screen_offers_dialog_only_for_media_in_use(self):
        about = self.section('about', image_media=self.asset)
        MediaAsset.objects.create(client=self.tenant, kind='image', image=PID + '-libre')
        response = self.get(reverse('dashboard_media'))
        self.assertContains(response, '<dialog', count=1)
        self.assertContains(response, 'Esta foto se está usando', count=1)
        self.assertContains(response, reverse('edit_section_dashboard', args=[about.pk]))
        self.assertContains(response, "confirm('¿Borrar este medio?", count=2)  # libre + molde

    def test_replacing_gallery_photo_releases_the_media_and_keeps_its_file(self):
        """Seguir "Cambiar" tiene que liberar el medio, sin borrar el archivo que Medios usa."""
        item = GalleryItem.objects.create(
            client=self.tenant, section=self.section('gallery'), media=self.asset, image=PID)
        with mock.patch('cloudinary.uploader.upload', return_value={'public_id': 'nueva'}), \
                mock.patch('cloudinary.uploader.destroy') as destroy, \
                mock.patch('apps.website.views.gallery._image_upload_ok', return_value=True):
            self.post(reverse('gallery_item_edit', args=[item.pk]), {
                'image': SimpleUploadedFile('n.png', b'x', content_type='image/png')})
        destroy.assert_not_called()
        item.refresh_from_db()
        self.assertEqual(str(item.image), 'nueva')
        self.assertIsNone(item.media)
        self.assertEqual(self.links(), [])

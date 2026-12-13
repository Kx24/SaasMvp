"""MOD-01 3b-1: "Usada en…" y borrado de un MediaAsset por un solo camino."""
from unittest import mock

from django.urls import reverse

from apps.core.cloudinary_utils import media_asset_usages
from apps.website.models import GalleryItem, MediaAsset, Section, Service

from .test_support_dashboard import DashboardTestCase

DELETE = 'apps.core.cloudinary_utils.delete_from_cloudinary'
SIGNAL_DELETE = 'apps.core.signals_cloudinary.delete_from_cloudinary'
PID = 'tenants/usg/media/foto'


class MediaUsagesTests(DashboardTestCase):
    slug = 'usg'

    def asset(self, client=None, pid=PID):
        return MediaAsset.objects.create(
            client=client or self.tenant, kind='image', image=pid)

    def test_exact_labels(self):
        asset = self.asset()
        about = Section.objects.create(
            client=self.tenant, section_type='about', title='Sobre nosotros', image_media=asset)
        Section.objects.create(
            client=self.tenant, section_type='contact', title='Contáctanos',
            background_media=asset)
        Service.objects.create(client=self.tenant, name='Corte', image_media=asset)
        hero = Section.objects.create(
            client=self.tenant, section_type='hero', title='', slot_key='hero')
        gallery = Section.objects.create(
            client=self.tenant, section_type='gallery', title='G')
        GalleryItem.objects.create(client=self.tenant, section=hero, media=asset)
        GalleryItem.objects.create(client=self.tenant, section=gallery, media=asset)
        GalleryItem.objects.create(client=self.tenant, section=gallery, media=asset)
        self.assertEqual(media_asset_usages(asset), [
            'Sección «Sobre nosotros»', 'Fondo de «Contáctanos»',
            'Servicio «Corte»', 'Portada', 'Galería'])
        self.assertTrue(about.pk)

    def test_unused_asset_has_no_usages(self):
        self.assertEqual(media_asset_usages(self.asset()), [])

    def test_other_tenant_rows_never_appear(self):
        asset = self.asset()
        Service.objects.create(client=self.other, name='Ajeno', image_media=asset)
        Section.objects.create(
            client=self.other, section_type='about', title='Ajena', image_media=asset)
        self.assertEqual(media_asset_usages(asset), [])

    def test_media_delete_in_use_lists_places_in_message(self):
        asset = self.asset()
        Section.objects.create(
            client=self.tenant, section_type='about', title='Sobre nosotros', image_media=asset)
        Service.objects.create(client=self.tenant, name='Corte', image_media=asset)
        with mock.patch(DELETE) as delete:
            response = self.post(reverse('media_delete', args=[asset.id]), follow=True)
        delete.assert_not_called()
        self.assertTrue(MediaAsset.objects.filter(pk=asset.pk).exists())
        self.assertIn(
            'No se puede borrar: se usa en Sección «Sobre nosotros» · Servicio «Corte». '
            'Quítala primero desde ahí.', self.message_texts(response))

    def test_media_dashboard_shows_usada_en_only_when_in_use(self):
        used = self.asset()
        free = self.asset(pid='tenants/usg/media/libre')
        Section.objects.create(
            client=self.tenant, section_type='about', title='Sobre nosotros', image_media=used)
        response = self.get(reverse('dashboard_media'))
        self.assertContains(response, 'Usada en: Sección «Sobre nosotros»', count=2)  # texto + title
        by_id = {a.pk: a.usages for a in response.context['media_assets']}
        self.assertEqual(by_id[free.pk], [])

    def test_unused_asset_delete_calls_cloudinary_once_and_signal_does_not_repeat(self):
        asset = self.asset()
        with mock.patch(DELETE, return_value={'result': 'ok'}) as delete, \
                mock.patch(SIGNAL_DELETE) as signal_delete:
            self.post(reverse('media_delete', args=[asset.id]))
        delete.assert_called_once_with(PID, resource_type='image')
        signal_delete.assert_not_called()
        self.assertFalse(MediaAsset.objects.filter(pk=asset.pk).exists())

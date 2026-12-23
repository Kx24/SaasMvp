"""MOD-01 parte 3a: una imagen de Cloudinary se borra solo si nadie más la usa."""
from unittest import mock

from django.urls import reverse

from apps.core.cloudinary_utils import public_id_in_use
from apps.website.media import delete_media_asset
from apps.website.models import GalleryItem, MediaAsset, Section
from apps.website.tests.test_support_dashboard import DashboardTestCase

SIGNAL_DELETE = 'apps.core.signals_cloudinary.delete_from_cloudinary'
VIEW_DELETE = 'apps.core.cloudinary_utils.delete_from_cloudinary'
PID = 'tenants/shared-del/gallery/foto'
OK = {'result': 'ok'}


class SharedDeleteTests(DashboardTestCase):
    slug = 'shared-del'

    def setUp(self):
        super().setUp()
        self.section = Section.objects.create(
            client=self.tenant, section_type='gallery', title='G')

    def item(self, public_id=PID):
        return GalleryItem.objects.create(
            client=self.tenant, section=self.section, image=public_id)

    def test_deleting_item_sharing_image_with_asset_skips_cloudinary(self):
        item = self.item()
        MediaAsset.objects.create(client=self.tenant, kind='image', image=PID)
        with mock.patch(SIGNAL_DELETE) as delete:
            item.delete()
        delete.assert_not_called()

    def test_deleting_last_user_calls_cloudinary_once(self):
        item = self.item()
        asset = MediaAsset.objects.create(client=self.tenant, kind='image', image=PID)
        with mock.patch(VIEW_DELETE, return_value=OK) as delete:
            item.delete()
            delete.assert_not_called()
            delete_media_asset(asset)
        delete.assert_called_once_with(PID, resource_type='image')

    def test_public_id_in_use_crosses_tenants_and_respects_exclude(self):
        item = self.item()
        self.assertTrue(public_id_in_use(PID))
        self.assertFalse(public_id_in_use(PID, exclude=(GalleryItem, item.pk)))
        other_section = Section.objects.create(
            client=self.other, section_type='gallery', title='G')
        GalleryItem.objects.create(client=self.other, section=other_section, image=PID)
        self.assertTrue(public_id_in_use(PID, exclude=(GalleryItem, item.pk)))
        self.assertFalse(public_id_in_use('tenants/otro/inexistente'))
        self.assertFalse(public_id_in_use(''))

    def test_view_rejects_imported_asset_still_used_by_section(self):
        asset = MediaAsset.objects.create(
            client=self.tenant, kind='image', image=PID, legacy_import=True)
        Section.objects.filter(pk=self.section.pk).update(image_media=asset)
        with mock.patch(VIEW_DELETE) as view_delete, mock.patch(SIGNAL_DELETE) as sig_delete:
            response = self.post(reverse('media_delete', args=[asset.id]), follow=True)
        view_delete.assert_not_called()
        sig_delete.assert_not_called()
        self.assertTrue(MediaAsset.objects.filter(id=asset.id).exists())
        self.assertIn(
            'No se puede borrar: se usa en Sección «G». Quítala primero desde ahí.',
            self.message_texts(response))

    def test_view_delete_calls_cloudinary_only_once(self):
        asset = MediaAsset.objects.create(client=self.tenant, kind='image', image=PID)
        with mock.patch(VIEW_DELETE, return_value=OK) as view_delete, \
                mock.patch(SIGNAL_DELETE) as sig_delete:
            self.post(reverse('media_delete', args=[asset.id]))
        view_delete.assert_called_once_with(PID, resource_type='image')
        sig_delete.assert_not_called()

    def test_view_delete_keeps_cloudinary_file_used_by_gallery_item(self):
        self.item()
        asset = MediaAsset.objects.create(client=self.tenant, kind='image', image=PID)
        with mock.patch(VIEW_DELETE) as view_delete, mock.patch(SIGNAL_DELETE) as sig_delete:
            self.post(reverse('media_delete', args=[asset.id]))
        view_delete.assert_not_called()
        sig_delete.assert_not_called()
        self.assertFalse(MediaAsset.objects.filter(id=asset.id).exists())

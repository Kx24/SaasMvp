"""MOD-01 3b-1: un solo helper decide si un archivo de Cloudinary se destruye."""
from unittest import mock

from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext

from apps.core import cloudinary_utils as cu
from apps.tenants.models import Client
from apps.website.models import MediaAsset

DELETE = 'apps.core.cloudinary_utils.delete_from_cloudinary'
PID = 'tenants/rel/media/foto'
LONG = 'image/upload/v123/' + PID + '.jpg'


class ReleaseCloudinaryFileTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.tenant = Client.objects.create(
            name='Rel', slug='rel', contact_email='c@rel.test')

    def asset(self, value):
        return MediaAsset.objects.create(client=self.tenant, kind='image', image=value)

    def test_canonical_public_id_strips_prefix_version_and_extension(self):
        for raw in (PID, LONG, 'v9/' + PID, PID + '.webp',
                    'image/private/' + PID, 'image/authenticated/v1/' + PID + '.png'):
            self.assertEqual(cu.canonical_public_id(raw), PID, raw)
        self.assertEqual(cu.canonical_public_id(None), '')

    def test_does_not_destroy_when_another_row_uses_short_form(self):
        self.asset(PID)
        with mock.patch(DELETE) as delete:
            self.assertFalse(cu.release_cloudinary_file(PID))
            self.assertFalse(cu.release_cloudinary_file(LONG))
        delete.assert_not_called()

    def test_does_not_destroy_when_another_row_uses_long_form(self):
        self.asset(LONG)
        with mock.patch(DELETE) as delete:
            self.assertFalse(cu.release_cloudinary_file(PID))
            self.assertFalse(cu.release_cloudinary_file('image/upload/v5/' + PID + '.png'))
        delete.assert_not_called()

    def test_destroys_when_nobody_uses_it(self):
        with mock.patch(DELETE, return_value={'result': 'ok'}) as delete:
            self.assertTrue(cu.release_cloudinary_file(PID))
        delete.assert_called_once_with(PID, resource_type='image')

    def test_exclude_ignores_the_releasing_row(self):
        asset = self.asset(PID)
        with mock.patch(DELETE, return_value={'result': 'ok'}) as delete:
            self.assertTrue(cu.release_cloudinary_file(PID, exclude=(MediaAsset, asset.pk)))
        delete.assert_called_once()

    def test_cloudinary_failure_is_logged_not_raised(self):
        with mock.patch(DELETE, side_effect=RuntimeError('boom')):
            with self.assertLogs('apps.core.cloudinary_utils', level='ERROR'):
                self.assertFalse(cu.release_cloudinary_file(PID))

    def test_public_id_in_use_query_count_is_bounded(self):
        with CaptureQueriesContext(connection) as ctx:
            cu.public_id_in_use('tenants/rel/media/nadie')
        self.assertLessEqual(len(ctx), len(cu._CLOUDINARY_FIELDS))

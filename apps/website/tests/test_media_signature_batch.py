"""BOLT-92 (MOD-01 3b-4): firma por lote para tandas de más de 30 fotos (sin red)."""
from unittest import mock

import cloudinary.utils
from django.contrib.auth.models import User
from django.core.cache import cache
from django.urls import reverse

from apps.accounts.models import UserProfile
from apps.website.models import MediaAsset

from .test_support_dashboard import PASSWORD, DashboardTestCase

SECRET = 'secreto-de-prueba'


class SignatureBatchTests(DashboardTestCase):
    slug = 'med-lote'

    def setUp(self):
        super().setUp()
        cache.clear()
        self.folder = f'tenants/{self.slug}/media'
        self.url = reverse('media_upload_signature_batch')

    def batch(self, count):
        return self.post(self.url, {'count': count})

    def test_returns_count_valid_signatures(self):
        with mock.patch('cloudinary.config') as config:
            config.return_value.api_secret = SECRET
            config.return_value.api_key = 'k'
            config.return_value.cloud_name = 'c'
            response = self.batch(5)
        self.assertEqual(response.status_code, 200)
        signatures = response.json()['signatures']
        self.assertEqual(len(signatures), 5)
        self.assertEqual(len({s['public_id'] for s in signatures}), 5)
        for item in signatures:
            self.assertEqual(item['folder'], self.folder)
            self.assertEqual(item['api_key'], 'k')
            self.assertEqual(item['cloud_name'], 'c')
            self.assertIn('upload_url', item)
            expected = cloudinary.utils.api_sign_request({
                'folder': item['folder'],
                'public_id': item['public_id'],
                'timestamp': item['timestamp'],
                'allowed_formats': item['allowed_formats'],
            }, SECRET)
            self.assertEqual(item['signature'], expected)
        self.assertNotIn(SECRET, response.content.decode())

    def test_trims_to_remaining_quota(self):
        self.tenant.max_images = 3
        self.tenant.save(update_fields=['max_images'])
        MediaAsset.objects.create(client=self.tenant, kind='image', image='x/y')
        response = self.batch(10)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json()['signatures']), 2)

    def test_no_quota_is_403(self):
        self.tenant.max_images = 1
        self.tenant.save(update_fields=['max_images'])
        MediaAsset.objects.create(client=self.tenant, kind='image', image='x/y')
        response = self.batch(3)
        self.assertEqual(response.status_code, 403)
        self.assertIn('error', response.json())

    def test_count_out_of_range_is_400(self):
        for value in ('0', '21', '-1', 'abc', ''):
            with self.subTest(count=value):
                self.assertEqual(self.batch(value).status_code, 400)
        self.assertEqual(self.post(self.url).status_code, 400)

    def test_each_request_adds_one_to_the_limiter(self):
        for _ in range(30):
            self.assertEqual(self.batch(20).status_code, 200)
        self.assertEqual(self.batch(1).status_code, 429)

    def test_viewer_is_403(self):
        viewer = User.objects.create_user(username='lector-lote', password=PASSWORD)
        UserProfile.objects.filter(user=viewer).update(client=self.tenant, role='viewer')
        self.client.force_login(viewer)
        self.assertEqual(self.batch(2).status_code, 403)

    def test_get_is_405(self):
        self.assertEqual(self.get(self.url).status_code, 405)

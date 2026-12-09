"""MOD-01 parte 2b: el uploader de Medios recibe su configuración por data-*."""
from unittest import mock

from django.contrib.auth.models import User
from django.urls import reverse

from apps.accounts.models import UserProfile
from apps.website.models import MediaAsset

from .test_support_dashboard import PASSWORD, DashboardTestCase

SCRIPT = 'js/dashboard/media_upload.js'


class MediaUploaderTests(DashboardTestCase):
    slug = 'med-upl'

    def page(self):
        return self.get(reverse('dashboard_media'))

    def login_as(self, role):
        user = User.objects.create_user(username=f'{role}_{self.slug}', password=PASSWORD)
        UserProfile.objects.filter(user=user).update(client=self.tenant, role=role)
        self.client.force_login(user)

    def set_limit(self, n):
        self.tenant.max_images = n
        self.tenant.save(update_fields=['max_images'])

    def test_owner_gets_uploader_with_urls_and_script(self):
        response = self.page()
        self.assertContains(response, 'id="media-uploader"')
        self.assertContains(response, SCRIPT)
        self.assertContains(response, f'data-sign-url="{reverse("media_upload_signature")}"')
        self.assertContains(response, f'data-confirm-url="{reverse("media_upload_confirm")}"')
        self.assertContains(response, f'data-embed-url="{reverse("media_embed_add")}"')
        self.assertContains(response, 'data-max-mb="10"')
        self.assertContains(response, 'x-data="mediaUploader"')

    def test_remaining_with_limit(self):
        self.set_limit(5)
        MediaAsset.objects.create(
            client=self.tenant, kind=MediaAsset.KIND_IMAGE, image='tenants/med-upl/media/a', format='jpg')
        self.assertContains(self.page(), 'data-remaining="4"')

    def test_remaining_without_limit(self):
        with mock.patch('apps.website.views.media.limit_for', return_value=None):
            response = self.page()
        self.assertContains(response, 'id="media-uploader"')
        self.assertContains(response, 'data-remaining=""')

    def test_remaining_zero_at_limit(self):
        self.set_limit(1)
        MediaAsset.objects.create(
            client=self.tenant, kind=MediaAsset.KIND_IMAGE, image='tenants/med-upl/media/a', format='jpg')
        self.assertContains(self.page(), 'data-remaining="0"')

    def test_viewer_gets_neither_uploader_nor_script(self):
        self.login_as('viewer')
        response = self.page()
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, 'id="media-uploader"')
        self.assertNotContains(response, SCRIPT)

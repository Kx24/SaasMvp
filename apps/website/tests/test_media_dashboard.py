"""MOD-01 parte 2a: pantalla Medios (grilla, contador, permisos) y borrado."""
from unittest import mock

from django.contrib.auth.models import User
from django.urls import reverse

from apps.accounts.models import UserProfile
from apps.website.models import MediaAsset

from .test_support_dashboard import PASSWORD, DashboardTestCase

DELETE = 'apps.core.cloudinary_utils.delete_from_cloudinary'


def make_image(client, public_id, **extra):
    return MediaAsset.objects.create(
        client=client, kind=MediaAsset.KIND_IMAGE, image=public_id, format='jpg', **extra)


def make_embed(client, video_id='dQw4w9WgXcQ', provider='youtube'):
    return MediaAsset.objects.create(
        client=client, kind=MediaAsset.KIND_EMBED, provider=provider, video_id=video_id)


class MediaDashboardBase(DashboardTestCase):
    slug = 'med-dash'

    def login_as(self, role):
        user = User.objects.create_user(username=f'{role}_{self.slug}', password=PASSWORD)
        UserProfile.objects.filter(user=user).update(client=self.tenant, role=role)
        self.client.force_login(user)


class MediaScreenTests(MediaDashboardBase):
    def url(self):
        return reverse('dashboard_media')

    def test_lists_only_own_tenant_media(self):
        make_image(self.tenant, 'tenants/med-dash/media/propia')
        make_image(self.other, 'tenants/med-dash-otro/media/ajena')
        response = self.get(self.url())
        self.assertEqual(response.status_code, 200)
        assets = list(response.context['media_assets'])
        self.assertEqual([a.image.public_id for a in assets], ['tenants/med-dash/media/propia'])

    def test_empty_state(self):
        self.assertContains(self.get(self.url()), 'Todavía no tienes medios')

    def test_counter_and_limit_notice(self):
        self.tenant.max_images = 2
        self.tenant.save(update_fields=['max_images'])
        make_image(self.tenant, 'tenants/med-dash/media/a')
        response = self.get(self.url())
        self.assertContains(response, '1 de 2 fotos')
        self.assertNotContains(response, 'Borra una para subir otra')
        make_image(self.tenant, 'tenants/med-dash/media/b')
        response = self.get(self.url())
        self.assertContains(response, '2 de 2 fotos')
        self.assertContains(response, 'Borra una para subir otra')
        self.assertTrue(response.context['media_at_limit'])

    def test_owner_sees_delete_and_uploader(self):
        asset = make_image(self.tenant, 'tenants/med-dash/media/a')
        response = self.get(self.url())
        self.assertContains(response, 'id="media-uploader"')
        self.assertContains(response, reverse('media_delete', args=[asset.id]))

    def test_editor_sees_uploader_but_no_delete(self):
        asset = make_image(self.tenant, 'tenants/med-dash/media/a')
        self.login_as('editor')
        response = self.get(self.url())
        self.assertContains(response, 'id="media-uploader"')
        self.assertNotContains(response, reverse('media_delete', args=[asset.id]))

    def test_viewer_sees_grid_without_delete_or_uploader(self):
        asset = make_image(self.tenant, 'tenants/med-dash/media/a')
        self.login_as('viewer')
        response = self.get(self.url())
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, reverse('media_delete', args=[asset.id]))
        self.assertNotContains(response, 'id="media-uploader"')

    def test_menu_shows_medios_and_no_galeria(self):
        # BOLT-91: la entrada "Galería" se retiró del menú.
        self.tenant.settings.enable_gallery = True
        self.tenant.settings.save(update_fields=['enable_gallery'])
        html = self.get(reverse('dashboard_media')).content.decode()
        nav = html[html.index('<nav'):html.index('</nav>')]
        self.assertIn(reverse('dashboard_media'), nav)
        self.assertNotIn(reverse('dashboard_gallery'), nav)


class MediaDeleteTests(MediaDashboardBase):
    def url(self, asset):
        return reverse('media_delete', args=[asset.id])

    def test_owner_deletes_image_and_frees_quota(self):
        asset = make_image(self.tenant, 'tenants/med-dash/media/a')
        with mock.patch(DELETE, return_value={'result': 'ok'}) as delete:
            response = self.post(self.url(asset))
        self.assertRedirects(response, reverse('dashboard_media'), fetch_redirect_response=False)
        delete.assert_called_once_with('tenants/med-dash/media/a', resource_type='image')
        self.assertFalse(MediaAsset.objects.filter(id=asset.id).exists())
        follow = self.get(reverse('dashboard_media'))
        self.assertIn('Medio borrado.', self.message_texts(follow))
        self.assertEqual(follow.context['media_used'], 0)

    def test_cloudinary_not_found_counts_as_deleted(self):
        asset = make_image(self.tenant, 'tenants/med-dash/media/a')
        with mock.patch(DELETE, return_value={'result': 'not found'}):
            self.post(self.url(asset))
        self.assertFalse(MediaAsset.objects.filter(id=asset.id).exists())

    def test_embed_deleted_without_cloudinary(self):
        asset = make_embed(self.tenant)
        with mock.patch(DELETE) as delete:
            self.post(self.url(asset))
        delete.assert_not_called()
        self.assertFalse(MediaAsset.objects.filter(id=asset.id).exists())

    def test_cloudinary_error_keeps_asset(self):
        asset = make_image(self.tenant, 'tenants/med-dash/media/a')
        with mock.patch(DELETE, side_effect=RuntimeError('boom')):
            response = self.post(self.url(asset), follow=True)
        self.assertTrue(MediaAsset.objects.filter(id=asset.id).exists())
        self.assertIn('No pudimos borrar el archivo. Inténtalo de nuevo.',
                      self.message_texts(response))

    def test_other_tenant_asset_is_404(self):
        asset = make_image(self.other, 'tenants/med-dash-otro/media/a')
        with mock.patch(DELETE) as delete:
            response = self.post(self.url(asset))
        self.assertEqual(response.status_code, 404)
        delete.assert_not_called()
        self.assertTrue(MediaAsset.objects.filter(id=asset.id).exists())

    def test_editor_and_viewer_rejected(self):
        asset = make_image(self.tenant, 'tenants/med-dash/media/a')
        for role in ('editor', 'viewer'):
            self.login_as(role)
            with mock.patch(DELETE) as delete:
                response = self.post(self.url(asset))
            self.assertEqual(response.status_code, 403, role)
            self.assertTrue(MediaAsset.objects.filter(id=asset.id).exists(), role)
            delete.assert_not_called()

    def test_get_is_405(self):
        asset = make_image(self.tenant, 'tenants/med-dash/media/a')
        self.assertEqual(self.get(self.url(asset)).status_code, 405)
        self.assertTrue(MediaAsset.objects.filter(id=asset.id).exists())

    def test_asset_in_use_by_service_is_rejected(self):
        from apps.website.models import Service

        asset = make_image(self.tenant, 'tenants/med-dash/media/en-uso')
        Service.objects.create(client=self.tenant, name='S', image_media=asset)
        with mock.patch(DELETE) as delete:
            response = self.post(self.url(asset), follow=True)
        delete.assert_not_called()
        self.assertTrue(MediaAsset.objects.filter(id=asset.id).exists())
        self.assertIn('No se puede borrar: se usa en Servicio «S». Quítala primero desde ahí.',
                      self.message_texts(response))

"""BOLT-91 (MOD-01 3b-3): selector de medios (endpoint del pool y asignación por id)."""
from unittest import mock

from django.contrib.auth.models import User
from django.urls import reverse

from apps.accounts.models import UserProfile
from apps.tenants import modules
from apps.website.models import MediaAsset, Section, Service

from .test_support_dashboard import DESTROY, UPLOAD, DashboardTestCase, png_file

PID = 'picker/sections/compartida'
LONG = 'image/upload/v123/' + PID + '.jpg'


def image(client, public_id, **extra):
    return MediaAsset.objects.create(
        client=client, kind=MediaAsset.KIND_IMAGE, image=public_id, format='jpg', **extra)


class PoolEndpointTests(DashboardTestCase):
    slug = 'picker'

    def url(self, **qs):
        base = reverse('media_pool')
        if not qs:
            return base
        return base + '?' + '&'.join(f'{k}={v}' for k, v in qs.items())

    def login_as(self, role):
        user = User.objects.create_user(username=f'{role}_picker', password='x12345678-pk')
        UserProfile.objects.filter(user=user).update(client=self.tenant, role=role)
        self.client.force_login(user)

    def test_paginates_24_newest_first(self):
        for i in range(30):
            image(self.tenant, f'tenants/picker/media/i{i}')
        first = self.get(self.url()).json()
        self.assertEqual(len(first['results']), 24)
        self.assertTrue(first['has_next'])
        ids = [r['id'] for r in first['results']]
        self.assertEqual(ids, sorted(ids, reverse=True))
        second = self.get(self.url(page=2)).json()
        self.assertEqual(len(second['results']), 6)
        self.assertFalse(second['has_next'])
        self.assertEqual(set(first['results'][0]), {'id', 'thumbnail_url', 'alt_text', 'title'})

    def test_only_active_images_of_tenant(self):
        mine = image(self.tenant, 'tenants/picker/media/mia')
        image(self.tenant, 'tenants/picker/media/inactiva', is_active=False)
        image(self.other, 'tenants/picker-otro/media/ajena')
        MediaAsset.objects.create(
            client=self.tenant, kind=MediaAsset.KIND_EMBED, provider='youtube', video_id='abc')
        data = self.get(self.url()).json()
        self.assertEqual([r['id'] for r in data['results']], [mine.id])

    def test_viewer_gets_403(self):
        self.login_as('viewer')
        self.assertEqual(self.get(self.url()).status_code, 403)

    def test_editor_allowed(self):
        self.login_as('editor')
        self.assertEqual(self.get(self.url()).status_code, 200)

    def test_module_off_gives_404(self):
        real = modules.is_enabled
        with mock.patch('apps.tenants.modules.is_enabled',
                        side_effect=lambda c, k: False if k == 'media' else real(c, k)):
            self.assertEqual(self.get(self.url()).status_code, 404)

    def test_gallery_menu_entry_removed(self):
        labels = [e.label for m in modules.MODULES for e in m.menu]
        self.assertNotIn('Galería', labels)
        self.assertIn('Publicar', labels)


class PickerAssignTests(DashboardTestCase):
    slug = 'picker'

    def asset(self, value=LONG, **extra):
        return image(self.tenant, value, **extra)

    def section_data(self, **extra):
        return {'title': 'T', 'subtitle': '', 'description': '', 'order': 1,
                'is_active': 'on', **extra}

    def section(self, **extra):
        return Section.objects.create(
            client=self.tenant, section_type='about', title='T', **extra)

    def test_section_pick_assigns_media_and_releases_old_without_destroy(self):
        asset = self.asset()
        section = self.section(image=PID)
        with mock.patch(DESTROY) as destroy:
            self.post(reverse('edit_section_dashboard', args=[section.id]),
                      self.section_data(image_media_id=asset.id))
        destroy.assert_not_called()
        section.refresh_from_db()
        self.assertEqual(section.image_media_id, asset.id)
        self.assertFalse(section.image)
        self.assertTrue(MediaAsset.objects.filter(pk=asset.pk).exists())

    def test_section_background_pick(self):
        asset = self.asset()
        section = Section.objects.create(
            client=self.tenant, section_type='hero', title='H', background_image=PID)
        with mock.patch(DESTROY) as destroy:
            self.post(reverse('edit_section_dashboard', args=[section.id]),
                      self.section_data(background_media_id=asset.id))
        destroy.assert_not_called()
        section.refresh_from_db()
        self.assertEqual(section.background_media_id, asset.id)
        self.assertFalse(section.background_image)

    def test_section_foreign_asset_404(self):
        foreign = image(self.other, 'tenants/picker-otro/media/ajena')
        section = self.section()
        response = self.post(reverse('edit_section_dashboard', args=[section.id]),
                             self.section_data(image_media_id=foreign.id))
        self.assertEqual(response.status_code, 404)
        section.refresh_from_db()
        self.assertIsNone(section.image_media)

    def test_section_embed_rejected(self):
        embed = MediaAsset.objects.create(
            client=self.tenant, kind=MediaAsset.KIND_EMBED, provider='youtube', video_id='abc')
        section = self.section()
        response = self.post(reverse('edit_section_dashboard', args=[section.id]),
                             self.section_data(image_media_id=embed.id))
        self.assertEqual(response.status_code, 404)
        section.refresh_from_db()
        self.assertIsNone(section.image_media)

    def test_section_inactive_asset_rejected(self):
        asset = self.asset(is_active=False)
        section = self.section()
        response = self.post(reverse('edit_section_dashboard', args=[section.id]),
                             self.section_data(image_media_id=asset.id))
        self.assertEqual(response.status_code, 404)

    def test_section_old_input_upload_clears_media(self):
        asset = self.asset()
        section = self.section(image_media=asset)
        with mock.patch(DESTROY), mock.patch(UPLOAD, return_value={'public_id': 'picker/sections/n'}):
            self.post(reverse('edit_section_dashboard', args=[section.id]),
                      {**self.section_data(), 'image': png_file()})
        section.refresh_from_db()
        self.assertIsNone(section.image_media)
        self.assertEqual(str(section.image), 'picker/sections/n')

    def test_edit_service_pick(self):
        asset = self.asset()
        service = Service.objects.create(client=self.tenant, name='S', image=PID)
        with mock.patch(DESTROY) as destroy:
            self.post(reverse('edit_service_dashboard', args=[service.id]),
                      {'name': 'S', 'description': 'd', 'order': 1, 'image_media_id': asset.id})
        destroy.assert_not_called()
        service.refresh_from_db()
        self.assertEqual(service.image_media_id, asset.id)
        self.assertFalse(service.image)

    def test_edit_service_foreign_404(self):
        foreign = image(self.other, 'tenants/picker-otro/media/ajena')
        service = Service.objects.create(client=self.tenant, name='S')
        response = self.post(reverse('edit_service_dashboard', args=[service.id]),
                             {'name': 'S', 'description': 'd', 'order': 1,
                              'image_media_id': foreign.id})
        self.assertEqual(response.status_code, 404)

    def test_edit_service_old_input_clears_media(self):
        asset = self.asset()
        service = Service.objects.create(client=self.tenant, name='S', image_media=asset)
        with mock.patch(DESTROY), mock.patch(UPLOAD, return_value={'public_id': 'picker/services/n'}):
            self.post(reverse('edit_service_dashboard', args=[service.id]),
                      {'name': 'S', 'description': 'd', 'order': 1, 'image': png_file()})
        service.refresh_from_db()
        self.assertIsNone(service.image_media)

    def test_create_service_pick(self):
        asset = self.asset()
        self.post(reverse('create_service'),
                  {'name': 'Nuevo', 'description': 'd', 'order': 1, 'is_active': 'on',
                   'image_media_id': asset.id})
        service = Service.objects.get(client=self.tenant, name='Nuevo')
        self.assertEqual(service.image_media_id, asset.id)

    def test_create_service_foreign_404(self):
        foreign = image(self.other, 'tenants/picker-otro/media/ajena')
        response = self.post(reverse('create_service'),
                             {'name': 'Nuevo', 'description': 'd', 'order': 1,
                              'image_media_id': foreign.id})
        self.assertEqual(response.status_code, 404)
        self.assertFalse(Service.objects.filter(client=self.tenant, name='Nuevo').exists())

    def test_portada_pick_background(self):
        asset = self.asset()
        hero = Section.objects.create(
            client=self.tenant, section_type='hero', title='', background_image=PID,
            slot_key='hero')
        with mock.patch(DESTROY) as destroy:
            self.post(reverse('dashboard_portada'),
                      {'action': 'save_hero_config', 'background_media_id': asset.id})
        destroy.assert_not_called()
        hero.refresh_from_db()
        self.assertEqual(hero.background_media_id, asset.id)
        self.assertFalse(hero.background_image)

    def test_portada_foreign_404(self):
        foreign = image(self.other, 'tenants/picker-otro/media/ajena')
        response = self.post(reverse('dashboard_portada'),
                             {'action': 'save_hero_config', 'background_media_id': foreign.id})
        self.assertEqual(response.status_code, 404)

    def test_portada_old_input_clears_media(self):
        asset = self.asset()
        hero = Section.objects.create(
            client=self.tenant, section_type='hero', title='', background_media=asset,
            slot_key='hero')
        with mock.patch(DESTROY), mock.patch(UPLOAD, return_value={'public_id': 'picker/sections/bg'}):
            self.post(reverse('dashboard_portada'),
                      {'action': 'save_hero_config', 'background_image': png_file()})
        hero.refresh_from_db()
        self.assertIsNone(hero.background_media)

    def test_edit_forms_render_picker_button(self):
        section = self.section()
        html = self.get(reverse('edit_section_dashboard', args=[section.id])).content.decode()
        self.assertIn('Elegir de tus fotos', html)
        self.assertIn(reverse('media_pool'), html)

"""DASH-11: quitar una foto de donde se usa, desde el aviso de Publicar."""
from unittest import mock

from django.urls import reverse

from apps.accounts.models import UserProfile
from apps.core.cloudinary_utils import media_usage_links_map
from apps.website.models import GalleryItem, MediaAsset, Section, Service

from .test_support_dashboard import DashboardTestCase, make_owner

PID = 'tenants/usc/media/foto'


class MediaUsageClearTests(DashboardTestCase):
    slug = 'usc'
    gallery = True

    def setUp(self):
        super().setUp()
        self.asset = MediaAsset.objects.create(client=self.tenant, kind='image', image=PID)
        patcher = mock.patch('cloudinary.uploader.destroy')
        self.destroy = patcher.start()
        self.addCleanup(patcher.stop)

    def clear(self, place, obj, asset=None):
        return self.post(
            reverse('media_usage_clear', args=[(asset or self.asset).pk]),
            {'place': place, 'object': obj.pk}, headers={'HX-Request': 'true'})

    def links(self):
        return media_usage_links_map(self.tenant, [self.asset.pk])[self.asset.pk]

    def use_theme(self, theme):
        self.tenant.template = theme
        self.tenant.save(update_fields=['template'])

    # ---- quitar ----

    def test_clears_each_place_and_keeps_the_photo(self):
        # Las filas migradas tienen el mismo archivo en el campo viejo: también se vacía,
        # porque si no el sitio lo seguiría mostrando.
        about = Section.objects.create(
            client=self.tenant, section_type='about', title='A', image_media=self.asset, image=PID)
        hero = Section.objects.create(
            client=self.tenant, section_type='hero', title='H',
            background_media=self.asset, background_image=PID)
        service = Service.objects.create(
            client=self.tenant, name='S', description='d', image_media=self.asset, image=PID)
        for place, obj, has in (
                ('section-image', about, 'has_image'),
                ('section-background', hero, 'has_background_image'),
                ('service-image', service, 'has_image')):
            with self.subTest(place):
                self.assertEqual(self.clear(place, obj).status_code, 200)
                fresh = type(obj).objects.get(pk=obj.pk)
                self.assertFalse(getattr(fresh, has)())
        self.assertEqual(self.links(), [])
        self.assertTrue(MediaAsset.objects.filter(pk=self.asset.pk).exists())
        self.destroy.assert_not_called()

    def test_every_offered_place_is_accepted(self):
        Section.objects.create(client=self.tenant, section_type='hero', title='H',
                               image_media=self.asset, background_media=self.asset)
        Service.objects.create(
            client=self.tenant, name='S', description='d', image_media=self.asset)
        links = self.links()
        self.assertEqual(len(links), 3)
        for usage in links:
            self.post(reverse('media_usage_clear', args=[self.asset.pk]),
                      {'place': usage['place'], 'object': usage['object']})
        self.assertEqual(self.links(), [])

    def test_answer_is_the_tile_with_what_is_left(self):
        about = Section.objects.create(
            client=self.tenant, section_type='about', title='Nosotros', image_media=self.asset)
        service = Service.objects.create(
            client=self.tenant, name='Corte', description='d', image_media=self.asset)
        response = self.clear('section-image', about)
        html = response.content.decode()
        self.assertTrue(html.strip().startswith(f'<li id="media-tile-{self.asset.pk}"'), html[:90])
        self.assertIn('Esta foto se está usando', html)
        self.assertIn('Servicio «Corte»', html)
        self.assertNotIn('Nosotros', html)
        self.assertIn('data-reopen', html)

        html = self.clear('service-image', service).content.decode()
        self.assertNotIn('Esta foto se está usando', html)
        self.assertIn('Esta foto ya no se usa', html)
        self.assertIn('data-reopen', html)
        self.assertIn(reverse('media_delete', args=[self.asset.pk]), html)

    def test_another_photo_in_that_place_is_not_touched(self):
        """La pantalla quedó vieja: en ese lugar ya hay otra foto."""
        other = MediaAsset.objects.create(client=self.tenant, kind='image', image=PID + '-2')
        service = Service.objects.create(
            client=self.tenant, name='S', description='d', image_media=other)
        self.assertEqual(self.clear('service-image', service).status_code, 200)
        service.refresh_from_db()
        self.assertEqual(service.image_media, other)

    def test_rejects_unknown_places_get_and_other_tenants(self):
        service = Service.objects.create(
            client=self.tenant, name='S', description='d', image_media=self.asset)
        self.assertEqual(self.clear('client', service).status_code, 400)
        url = reverse('media_usage_clear', args=[self.asset.pk])
        self.assertEqual(self.post(url, {'place': 'service-image', 'object': 'x'}).status_code, 400)
        self.assertEqual(self.get(url).status_code, 405)

        foreign = MediaAsset.objects.create(client=self.other, kind='image', image='tenants/o/media/x')
        theirs = Service.objects.create(
            client=self.other, name='Ajeno', description='d', image_media=foreign)
        self.assertEqual(self.clear('service-image', theirs, asset=foreign).status_code, 404)
        self.clear('service-image', theirs)
        theirs.refresh_from_db()
        self.assertEqual(theirs.image_media, foreign)

    def test_viewer_cannot_clear(self):
        service = Service.objects.create(
            client=self.tenant, name='S', description='d', image_media=self.asset)
        user = make_owner(self.tenant, username='viewer-usc')
        UserProfile.objects.filter(user=user).update(role='viewer')
        self.client.force_login(user)
        self.assertEqual(self.clear('service-image', service).status_code, 403)
        service.refresh_from_db()
        self.assertEqual(service.image_media, self.asset)

    # ---- qué se ofrece ----

    def test_gallery_photos_are_only_changed_not_cleared(self):
        """Quitarla de la galería borraría también su título y su texto."""
        gallery = Section.objects.create(client=self.tenant, section_type='gallery', title='G')
        GalleryItem.objects.create(client=self.tenant, section=gallery, media=self.asset)
        self.assertIsNone(self.links()[0]['place'])
        html = self.get(reverse('dashboard_media')).content.decode()
        self.assertNotIn('aria-label="Quitar', html)
        self.assertIn('aria-label="Cambiar Galería"', html)

    def test_background_the_theme_does_not_draw_says_so(self):
        Section.objects.create(
            client=self.tenant, section_type='hero', title='H', background_media=self.asset)
        self.use_theme('themes/default')
        self.assertTrue(self.links()[0]['visible'])
        self.assertIsNotNone(self.links()[0]['url'])
        self.use_theme('themes/andesscale')
        usage = self.links()[0]
        self.assertEqual((usage['visible'], usage['url']), (False, None))
        html = self.get(reverse('dashboard_media')).content.decode()
        self.assertIn('No se ve en tu sitio', html)
        self.assertIn('aria-label="Quitar Fondo de «H»"', html)
        self.assertNotIn('Pídenos cambiarla', html)

    def test_hero_editor_offers_background_only_if_the_theme_draws_it(self):
        hero = Section.objects.create(client=self.tenant, section_type='hero', title='H')
        url = reverse('edit_section_dashboard', args=[hero.pk])
        self.use_theme('themes/default')
        self.assertContains(self.get(url), 'name="background_media_id"')
        self.use_theme('themes/andesscale')
        self.assertNotContains(self.get(url), 'name="background_media_id"')

    def test_portada_shows_the_hero_image_picked_from_the_library(self):
        Section.objects.create(
            client=self.tenant, section_type='hero', title='H', image_media=self.asset)
        self.use_theme('themes/andesscale')
        response = self.get(reverse('dashboard_portada'))
        self.assertContains(response, 'Imagen actual del hero')
        self.assertContains(response, 'Cambiar imagen')

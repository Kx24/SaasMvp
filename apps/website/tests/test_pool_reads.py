"""
BOLT-90 (MOD-01 3b-2): el sitio público lee las imágenes desde el pool.

Orden: `*_media` (activo, imagen) -> campo viejo -> nada.
"""
from django.test import TestCase
from django.urls import reverse

from apps.core.testing import FakeCloudinaryMixin
from apps.tenants.models import Client, Domain
from apps.website.models import MediaAsset, Section, Service

HOST = 'poolreads.example.test'


def _make_tenant():
    client = Client.objects.create(
        name='Pool Reads', slug='poolreads', contact_email='c@poolreads.example.test')
    Domain.objects.create(
        client=client, domain=HOST, domain_type='custom',
        is_primary=True, is_active=True, is_verified=True)
    return client


def _asset(client, public_id, **kw):
    return MediaAsset.objects.create(
        client=client, kind=MediaAsset.KIND_IMAGE, image=public_id, **kw)


class SectionPoolReadsTest(FakeCloudinaryMixin, TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.tenant = _make_tenant()

    def _section(self, section_type='about', old=None, media=None, bg=None):
        s = Section.objects.create(
            client=self.tenant, section_type=section_type, title='T',
            image=old, image_media=media, background_media=bg)
        return Section.objects.select_related('image_media', 'background_media').get(pk=s.pk)

    def test_pool_wins_over_old_field(self):
        asset = _asset(self.tenant, 'tenants/poolreads/media/nuevo-pool')
        s = self._section(old='tenants/poolreads/sections/viejo-campo', media=asset)
        url = s.get_image_url('about')
        self.assertIn('nuevo-pool', url)
        self.assertNotIn('viejo-campo', url)
        self.assertTrue(s.has_image())

    def test_old_field_when_no_media(self):
        s = self._section(old='tenants/poolreads/sections/viejo-campo')
        self.assertIn('viejo-campo', s.get_image_url('about'))
        self.assertTrue(s.has_image())

    def test_inactive_asset_falls_back_to_old_field(self):
        asset = _asset(self.tenant, 'tenants/poolreads/media/inactivo', is_active=False)
        s = self._section(old='tenants/poolreads/sections/viejo-campo', media=asset)
        url = s.get_image_url('about')
        self.assertIn('viejo-campo', url)
        self.assertNotIn('inactivo', url)

    def test_embed_falls_back_to_old_field(self):
        embed = MediaAsset.objects.create(
            client=self.tenant, kind=MediaAsset.KIND_EMBED,
            provider='youtube', video_id='abc123')
        s = self._section(old='tenants/poolreads/sections/viejo-campo', media=embed)
        self.assertIn('viejo-campo', s.get_image_url('about'))

    def test_no_image_anywhere(self):
        s = self._section()
        self.assertFalse(s.has_image())
        self.assertFalse(s.has_background_image())
        self.assertIn('placeholder-section', s.get_image_url())
        self.assertIsNone(s.get_background_image_url())

    def test_background_reads_pool(self):
        asset = _asset(self.tenant, 'tenants/poolreads/media/fondo-pool')
        s = self._section(section_type='hero', bg=asset)
        self.assertTrue(s.has_background_image())
        self.assertIn('fondo-pool', s.get_background_image_url())


class ServicePoolReadsTest(FakeCloudinaryMixin, TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.tenant = _make_tenant()

    def _service(self, name, old=None, media=None):
        s = Service.objects.create(
            client=self.tenant, name=name, description='d', image=old, image_media=media)
        return Service.objects.select_related('image_media').get(pk=s.pk)

    def test_pool_wins(self):
        asset = _asset(self.tenant, 'tenants/poolreads/media/srv-pool')
        s = self._service('A', old='tenants/poolreads/services/srv-viejo', media=asset)
        self.assertIn('srv-pool', s.get_image_url())
        self.assertTrue(s.has_image())

    def test_old_field_and_inactive_fallback(self):
        s = self._service('B', old='tenants/poolreads/services/srv-viejo')
        self.assertIn('srv-viejo', s.get_image_url())
        off = _asset(self.tenant, 'tenants/poolreads/media/srv-off', is_active=False)
        s2 = self._service('C', old='tenants/poolreads/services/srv-viejo', media=off)
        self.assertIn('srv-viejo', s2.get_image_url())

    def test_no_image(self):
        s = self._service('D')
        self.assertFalse(s.has_image())
        self.assertIn('placeholder-service', s.get_image_url())


class HomePoolReadsTest(FakeCloudinaryMixin, TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.tenant = _make_tenant()
        about_asset = _asset(cls.tenant, 'tenants/poolreads/media/home-about-pool')
        srv_asset = _asset(cls.tenant, 'tenants/poolreads/media/home-srv-pool')
        Section.objects.create(
            client=cls.tenant, section_type='hero', title='Hero', slot_key='hero')
        Section.objects.create(
            client=cls.tenant, section_type='about', title='Nosotros',
            description='x', image_media=about_asset)
        for i in range(3):
            Service.objects.create(
                client=cls.tenant, name=f'Srv {i}', description='d', order=i,
                image_media=srv_asset)

    def _get(self):
        return self.client.get(reverse('home'), HTTP_HOST=HOST)

    def test_home_renders_pool_images(self):
        response = self._get()
        self.assertContains(response, 'home-about-pool')
        self.assertContains(response, 'home-srv-pool')

    def _count(self):
        from django.db import connection
        from django.test.utils import CaptureQueriesContext
        with CaptureQueriesContext(connection) as ctx:
            self._get()
        return len(ctx)

    def test_home_queries_do_not_grow_with_services(self):
        self._get()  # calienta caches
        before = self._count()
        asset = MediaAsset.objects.filter(client=self.tenant).first()
        for i in range(3, 8):
            Service.objects.create(
                client=self.tenant, name=f'Srv {i}', description='d', order=i,
                image_media=asset)
        # Mismo número de consultas con 8 servicios que con 3: sin N+1.
        with self.assertNumQueries(before):
            self._get()

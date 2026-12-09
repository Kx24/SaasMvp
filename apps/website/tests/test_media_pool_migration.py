"""MOD-01 parte 3a: migración de datos 0028 (el pool referencia lo que el sitio usa)."""
import importlib

from django.apps import apps as real_apps
from django.test import TestCase

from apps.tenants.models import Client
from apps.website.models import GalleryItem, MediaAsset, Section, Service

migration = importlib.import_module('apps.website.migrations.0028_media_pool_data')


def make_client(slug):
    return Client.objects.create(name=slug, slug=slug, contact_email=f'c@{slug}.test')


def forward():
    migration.migrate_forward(real_apps, None)


def backward():
    migration.migrate_backward(real_apps, None)


class MediaPoolMigrationTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.a = make_client('pool-a')
        cls.b = make_client('pool-b')
        cls.section = Section.objects.create(
            client=cls.a, section_type='hero', title='H',
            image='tenants/pool-a/sections/img', background_image='tenants/pool-a/sections/bg')
        cls.service = Service.objects.create(
            client=cls.a, name='S', image='tenants/pool-a/services/s')
        cls.item = GalleryItem.objects.create(
            client=cls.a, section=cls.section, image='tenants/pool-a/gallery/g1')

    def test_forward_creates_referenced_legacy_assets(self):
        forward()
        for obj, ref, old in (
            (Section.objects.get(pk=self.section.pk), 'image_media', 'image'),
            (Section.objects.get(pk=self.section.pk), 'background_media', 'background_image'),
            (Service.objects.get(pk=self.service.pk), 'image_media', 'image'),
            (GalleryItem.objects.get(pk=self.item.pk), 'media', 'image'),
        ):
            asset = getattr(obj, ref)
            self.assertIsNotNone(asset, ref)
            self.assertEqual(str(asset.image), str(getattr(obj, old)))
            self.assertEqual(asset.client_id, self.a.pk)
            self.assertEqual(asset.kind, 'image')
            self.assertTrue(asset.legacy_import)
            self.assertTrue(asset.is_active)

    def test_same_tenant_same_image_shares_one_asset(self):
        other = GalleryItem.objects.create(
            client=self.a, section=self.section, image='tenants/pool-a/gallery/g1')
        forward()
        self.assertEqual(
            GalleryItem.objects.get(pk=self.item.pk).media_id,
            GalleryItem.objects.get(pk=other.pk).media_id)
        shared = [m for m in MediaAsset.objects.filter(client=self.a)
                  if str(m.image) == 'tenants/pool-a/gallery/g1']
        self.assertEqual(len(shared), 1)

    def test_two_tenants_same_public_id_get_one_asset_each(self):
        sec_b = Section.objects.create(client=self.b, section_type='gallery', title='G')
        GalleryItem.objects.create(client=self.b, section=sec_b, image='tenants/pool-a/gallery/g1')
        forward()
        assets = [m for m in MediaAsset.objects.all()
                  if str(m.image) == 'tenants/pool-a/gallery/g1']
        self.assertEqual(sorted(a.client_id for a in assets), sorted([self.a.pk, self.b.pk]))

    def _snapshot(self):
        return (
            MediaAsset.objects.count(),
            list(GalleryItem.objects.values_list('media_id', flat=True)),
            list(Section.objects.values_list('image_media_id', 'background_media_id')),
        )

    def test_idempotent(self):
        forward()
        first = self._snapshot()
        forward()
        self.assertEqual(first, self._snapshot())

    def test_rows_without_image_are_skipped(self):
        empty = Service.objects.create(client=self.a, name='Sin imagen')
        sec = Section.objects.create(client=self.b, section_type='about', title='A')
        forward()
        self.assertIsNone(Service.objects.get(pk=empty.pk).image_media_id)
        self.assertIsNone(Section.objects.get(pk=sec.pk).image_media_id)
        self.assertIsNone(Section.objects.get(pk=sec.pk).background_media_id)

    def test_backward_removes_only_legacy_assets(self):
        uploaded = MediaAsset.objects.create(
            client=self.a, kind='image', image='tenants/pool-a/media/up')
        forward()
        backward()
        self.assertEqual(list(MediaAsset.objects.values_list('pk', flat=True)), [uploaded.pk])
        self.assertIsNone(GalleryItem.objects.get(pk=self.item.pk).media_id)
        self.assertIsNone(Section.objects.get(pk=self.section.pk).image_media_id)
        # Los campos viejos siguen intactos.
        self.assertEqual(str(GalleryItem.objects.get(pk=self.item.pk).image),
                         'tenants/pool-a/gallery/g1')

    def test_invariant_every_old_image_has_matching_reference(self):
        forward()
        for model, pairs in (
            (Section, (('image', 'image_media'), ('background_image', 'background_media'))),
            (Service, (('image', 'image_media'),)),
            (GalleryItem, (('image', 'media'),)),
        ):
            for row in model.objects.all():
                for old, ref in pairs:
                    if getattr(row, old):
                        asset = getattr(row, ref)
                        self.assertIsNotNone(asset, (model, old))
                        self.assertEqual(str(asset.image), str(getattr(row, old)))

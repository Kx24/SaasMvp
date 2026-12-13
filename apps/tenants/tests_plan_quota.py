"""BIZ-02: el cupo efectivo sale del plan salvo override del cliente."""
from django.test import TestCase

from apps.orders.models import Plan
from apps.tenants.models import Client, ClientSettings
from apps.tenants.modules import limit_for


class EffectiveQuotaTests(TestCase):
    def setUp(self):
        self.plan = Plan.objects.create(
            name='Enterprise', slug='enterprise', price=1,
            max_images=500, max_services=100,
        )

    def _client(self, **kw):
        return Client.objects.create(name='T', slug='t', **kw)

    def test_override_wins(self):
        c = self._client(plan=self.plan, max_images=7, max_services=3)
        self.assertEqual(c.effective_max_images(), 7)
        self.assertEqual(c.effective_max_services(), 3)

    def test_without_override_uses_plan(self):
        c = self._client(plan=self.plan)
        self.assertEqual(c.effective_max_images(), 500)
        self.assertEqual(c.effective_max_services(), 100)

    def test_without_plan_nor_override_uses_constants(self):
        c = self._client()
        self.assertEqual(c.effective_max_images(), Client.DEFAULT_MAX_IMAGES)
        self.assertEqual(c.effective_max_services(), Client.DEFAULT_MAX_SERVICES)
        self.assertEqual(Client.DEFAULT_MAX_IMAGES, 100)
        self.assertEqual(Client.DEFAULT_MAX_SERVICES, 20)

    def test_limit_for_media_uses_plan(self):
        c = self._client(plan=self.plan)
        self.assertEqual(limit_for(c, 'media'), 500)
        self.assertEqual(limit_for(c, 'services'), 100)

    def test_gallery_takes_minimum_with_gallery_images_limit(self):
        c = self._client(plan=self.plan)
        settings, _ = ClientSettings.objects.get_or_create(client=c)
        settings.gallery_images_limit = 12
        settings.save()
        c.refresh_from_db()
        self.assertEqual(limit_for(c, 'gallery'), 12)

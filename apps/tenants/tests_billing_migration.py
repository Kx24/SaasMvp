"""BIZ-02: migración tenants 0036 (cuota -> custom_renewal_fee, cupos nullable)."""
from decimal import Decimal

from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.test import TransactionTestCase

BEFORE = [('tenants', '0035_client_plan_fk_final'), ('orders', '0005_renewal_price_annual')]
AFTER = [('tenants', '0036_plan_quota_and_custom_renewal_fee')]


class BillingMigrationTests(TransactionTestCase):
    def _migrate(self, target):
        executor = MigrationExecutor(connection)
        executor.migrate(target)
        return executor.loader.project_state(target).apps

    def tearDown(self):
        executor = MigrationExecutor(connection)
        executor.migrate(executor.loader.graph.leaf_nodes())

    def _seed(self):
        apps = self._migrate(BEFORE)
        Plan = apps.get_model('orders', 'Plan')
        Client = apps.get_model('tenants', 'Client')
        plan = Plan.objects.create(
            name='E', slug='e', price=1, max_images=500, max_services=100,
        )
        Client.objects.create(name='a', slug='a', monthly_fee=0, plan=plan,
                              max_images=100, max_services=20)
        Client.objects.create(name='b', slug='b', monthly_fee=50000, plan=plan,
                              max_images=800, max_services=100)
        Client.objects.create(name='c', slug='c', monthly_fee=0,
                              max_images=33, max_services=4)

    def test_forward(self):
        self._seed()
        apps = self._migrate(AFTER)
        Client = apps.get_model('tenants', 'Client')
        a, b, c = (Client.objects.get(slug=s) for s in 'abc')
        self.assertIsNone(a.custom_renewal_fee)
        self.assertEqual(b.custom_renewal_fee, Decimal('50000'))
        self.assertIsNone(a.max_images)
        self.assertIsNone(a.max_services)
        self.assertEqual(b.max_images, 800)
        self.assertIsNone(b.max_services)
        self.assertEqual(c.max_images, 33)
        self.assertEqual(c.max_services, 4)

    def test_backward_restores_values(self):
        self._seed()
        self._migrate(AFTER)
        apps = self._migrate(BEFORE)
        Client = apps.get_model('tenants', 'Client')
        a, b = Client.objects.get(slug='a'), Client.objects.get(slug='b')
        self.assertEqual(a.monthly_fee, 0)
        self.assertEqual(a.max_images, 500)
        self.assertEqual(a.max_services, 100)
        self.assertEqual(b.monthly_fee, Decimal('50000'))
        self.assertEqual(b.max_images, 800)

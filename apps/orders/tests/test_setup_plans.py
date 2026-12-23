"""BIZ-02: setup_plans deja el tarifario y los beneficios con respaldo."""
from django.core.management import call_command
from django.test import TestCase

from apps.orders.models import Plan

PROHIBIDOS = [
    'andesscale.cl', 'telefónico', 'prioritari', 'corporativo', 'avanzado',
    'Backup', 'garantía', 'Sin marca', 'Múltiples', '100%', 'Capacitación',
    'premium',
]


class SetupPlansTests(TestCase):
    def setUp(self):
        call_command('setup_plans', '--force', verbosity=0)

    def test_price_scale(self):
        esperado = {
            'essential': (150000, 96000, 80000),
            'pro': (250000, 120000, 100000),
            'enterprise': (450000, 180000, 150000),
        }
        for slug, (price, cuotas, unico) in esperado.items():
            p = Plan.objects.get(slug=slug)
            self.assertEqual(
                (p.price, p.renewal_price_installments, p.renewal_price_upfront),
                (price, cuotas, unico), slug)

    def test_force_overwrites_existing(self):
        Plan.objects.filter(slug='pro').update(renewal_price_upfront=1)
        call_command('setup_plans', '--force', verbosity=0)
        self.assertEqual(Plan.objects.get(slug='pro').renewal_price_upfront, 100000)

    def test_no_unbacked_benefits(self):
        for plan in Plan.objects.all():
            for feature in plan.features:
                for word in PROHIBIDOS:
                    self.assertNotIn(word, feature, plan.slug)

    def test_essential_mentions_subdomain_and_12_months(self):
        text = ' '.join(Plan.objects.get(slug='essential').features)
        self.assertIn('tunegocio.andesscale.com', text)
        self.assertIn('12 meses', text)

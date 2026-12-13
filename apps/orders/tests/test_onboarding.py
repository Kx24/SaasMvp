"""
Tests de la vista de onboarding.

#AUD-09: onboarding_view llamaba order.start_onboarding() (paid ->
onboarding) incondicionalmente, sin importar el método HTTP. Un simple
GET (link preview de un cliente de correo, prefetch del browser, alguien
solo mirando la página) mutaba el estado de la orden sin que el cliente
hubiera hecho nada.
"""
from django.test import TestCase
from django.urls import reverse

from apps.orders.models import Order, Plan


class OnboardingViewGetTestCase(TestCase):
    def setUp(self):
        self.plan = Plan.objects.create(
            name='Plan Test', slug='plan-test', price=10000,
            available_themes=['themes/default'],
        )
        self.order = Order.objects.create(
            plan=self.plan, email='comprador@test.com', amount=10000,
            status='paid',
        )
        self.order.generate_onboarding_token()

    def test_get_onboarding_form_does_not_mutate_order_status(self):
        url = reverse('onboarding', kwargs={'token': self.order.onboarding_token})

        response = self.client.get(url, HTTP_HOST='localhost')

        self.assertEqual(response.status_code, 200)
        self.order.refresh_from_db()
        self.assertEqual(self.order.status, 'paid')

    def test_post_onboarding_form_still_transitions_to_onboarding_status(self):
        """El POST real (aunque el form sea inválido) sí debe reflejar
        que el cliente empezó a completar el formulario."""
        url = reverse('onboarding', kwargs={'token': self.order.onboarding_token})

        response = self.client.post(url, data={}, HTTP_HOST='localhost')

        self.assertEqual(response.status_code, 200)
        self.order.refresh_from_db()
        self.assertEqual(self.order.status, 'onboarding')


class OnboardingQuotaFromPlanTestCase(TestCase):
    """BIZ-02: el cupo viene del plan; el Client no copia max_*."""

    def test_client_created_has_no_quota_override_and_uses_plan(self):
        from apps.orders.views_onboarding import process_onboarding

        plan = Plan.objects.create(
            name='Plan Q', slug='plan-q', price=10000,
            max_images=77, max_services=11,
        )
        order = Order.objects.create(
            plan=plan, email='q@test.com', amount=10000, status='paid',
        )
        client, _user = process_onboarding(order, {
            'company_name': 'Q SA', 'slug': 'q-sa', 'template': 'default',
        })

        client.refresh_from_db()
        self.assertIsNone(client.max_images)
        self.assertIsNone(client.max_services)
        self.assertEqual(client.effective_max_images(), 77)
        self.assertEqual(client.effective_max_services(), 11)

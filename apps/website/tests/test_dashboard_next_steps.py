"""DASH-01: bloque "Qué sigue" de Inicio, filtrado por permiso del rol (DASH-04)."""
from django.contrib.auth.models import User
from django.urls import reverse

from apps.accounts.models import UserProfile
from apps.core.testing import FakeCloudinaryMixin
from apps.tenants.models import Client, ClientSettings
from apps.website.models import ContactSubmission, MediaAsset
from apps.website.views.branding import build_next_steps

from .test_support_dashboard import DashboardTestCase


class NextStepsTests(FakeCloudinaryMixin, DashboardTestCase):
    slug = 'nextsteps'

    def texts(self, user=None, unread=0):
        # Usuario fresco: el `profile` cacheado de setUpTestData no trae el cliente.
        fresh = User.objects.get(pk=(user or self.owner).pk)
        return [s['text'] for s in build_next_steps(fresh, self.tenant, unread)]

    def user_with_role(self, role):
        user = User.objects.create_user(username=f'{role}_ns', password='x12345678-ns')
        UserProfile.objects.filter(user=user).update(client=self.tenant, role=role)
        return user

    def refresh_tenant(self):
        self.tenant = Client.objects.get(pk=self.tenant.pk)

    def give_logo(self):
        ClientSettings.objects.filter(client=self.tenant).update(logo='tenants/x/logo')
        self.refresh_tenant()

    def under_construction(self):
        Client.objects.filter(pk=self.tenant.pk).update(mode_under_construction=True)
        self.refresh_tenant()

    def add_media(self):
        MediaAsset.objects.create(
            client=self.tenant, kind=MediaAsset.KIND_IMAGE, image='tenants/ns/media/a',
            format='jpg')

    def test_logo_rule_appears_and_disappears(self):
        self.assertIn('Sube tu logo', self.texts())
        self.give_logo()
        self.assertNotIn('Sube tu logo', self.texts())

    def test_photos_rule_appears_and_disappears(self):
        self.assertIn('Sube tus primeras fotos', self.texts())
        self.add_media()
        self.assertNotIn('Sube tus primeras fotos', self.texts())

    def test_unread_rule(self):
        self.assertFalse([t for t in self.texts() if 'sin leer' in t])
        self.assertIn('Tienes 1 mensaje sin leer', self.texts(unread=1))
        self.assertIn('Tienes 4 mensajes sin leer', self.texts(unread=4))

    def test_under_construction_rule(self):
        self.assertNotIn('Tu sitio aún no es público', self.texts())
        self.under_construction()
        steps = build_next_steps(User.objects.get(pk=self.owner.pk), self.tenant, 0)
        self.assertEqual(steps[-1]['text'], 'Tu sitio aún no es público')
        self.assertIsNone(steps[-1]['url'])

    def test_max_three_in_order(self):
        self.under_construction()
        self.assertEqual(
            self.texts(unread=2),
            ['Sube tu logo', 'Sube tus primeras fotos', 'Tienes 2 mensajes sin leer'])

    def test_editor_does_not_see_logo_step(self):
        editor = self.user_with_role('editor')
        texts = self.texts(editor, unread=2)
        self.assertNotIn('Sube tu logo', texts)
        self.assertIn('Sube tus primeras fotos', texts)
        self.assertIn('Tienes 2 mensajes sin leer', texts)

    def test_viewer_sees_only_the_public_notice(self):
        viewer = self.user_with_role('viewer')
        self.assertEqual(self.texts(viewer, unread=5), [])
        self.under_construction()
        self.assertEqual(self.texts(viewer, unread=5), ['Tu sitio aún no es público'])

    def test_view_shows_steps_and_up_to_date(self):
        ContactSubmission.objects.create(
            client=self.tenant, name='A', email='a@x.test', message='hola')
        response = self.get(reverse('dashboard'))
        self.assertContains(response, 'Qué sigue')
        self.assertContains(response, 'Tienes 1 mensaje sin leer')
        self.assertNotContains(response, 'Todo al día')

        self.give_logo()
        self.add_media()
        ContactSubmission.objects.filter(client=self.tenant).update(status='read')
        response = self.get(reverse('dashboard'))
        self.assertContains(response, 'Todo al día')
        self.assertEqual(response.context['next_steps'], [])

    def test_unread_ignores_other_tenants(self):
        ContactSubmission.objects.create(
            client=self.other, name='B', email='b@x.test', message='ajeno')
        self.give_logo()
        self.add_media()
        response = self.get(reverse('dashboard'))
        self.assertEqual(response.context['next_steps'], [])

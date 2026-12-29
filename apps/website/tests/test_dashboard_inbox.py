"""DASH-12c: Mensajes como bandeja: lista compacta y un mensaje por pantalla."""
from django.test import SimpleTestCase
from django.urls import reverse

from apps.accounts.models import UserProfile
from apps.website.models import BlockedSubject, ContactSubmission
from apps.website.phones import tel_number, whatsapp_number

from .test_support_dashboard import DashboardTestCase, make_owner


class PhoneTests(SimpleTestCase):
    def test_whatsapp_number(self):
        cases = {
            '+56 9 1234 5678': '56912345678', '56912345678': '56912345678',
            '9 1234 5678': '56912345678', '09-1234-5678': '56912345678',
            '12345678': '56912345678', '0056 9 1234 5678': '56912345678',
            '+54 9 11 2345 6789': '5491123456789',
            # Fijos de Chile y basura: sin WhatsApp.
            '+56 2 2345 6789': '', '2 2345 6789': '', '123': '', '': '', 'no tengo': '',
            '+' + '1' * 30: '',
        }
        for raw, expected in cases.items():
            with self.subTest(raw):
                self.assertEqual(whatsapp_number(raw), expected)

    def test_tel_number(self):
        cases = {
            '+56 2 2345 6789': '+56223456789', '9 1234 5678': '+56912345678',
            '2 2345 6789': '+56223456789', '600 123 4567': '6001234567',
            'javascript:alert(1)': '', '': '',
        }
        for raw, expected in cases.items():
            with self.subTest(raw):
                self.assertEqual(tel_number(raw), expected)


class InboxTests(DashboardTestCase):
    slug = 'dash-inbox'

    def _msg(self, client=None, **kwargs):
        data = {'name': 'Ana Pérez', 'email': 'ana@ejemplo.test', 'message': 'Hola, necesito\nun presupuesto'}
        return ContactSubmission.objects.create(client=client or self.tenant, **{**data, **kwargs})

    def _url(self, contact):
        return reverse('dashboard_contact', args=[contact.id])

    # ---- lista ----

    def test_list_rows_open_the_message_and_have_no_buttons(self):
        contact = self._msg()
        response = self.get(reverse('dashboard_contacts'))
        self.assertContains(response, f'href="{self._url(contact)}"', count=1)
        self.assertContains(response, 'Hola, necesito')
        self.assertNotContains(response, reverse('mark_contact_read', args=[contact.id]))
        self.assertNotContains(response, reverse('mark_contact_replied', args=[contact.id]))

    def test_list_marks_the_unread_ones(self):
        self._msg()
        self.assertContains(self.get(reverse('dashboard_contacts')), 'Sin leer:')
        ContactSubmission.objects.update(status='read')
        self.assertNotContains(self.get(reverse('dashboard_contacts')), 'Sin leer:')

    def test_filter_is_kept_when_going_back(self):
        contact = self._msg()
        listing = self.get(reverse('dashboard_contacts') + '?status=new')
        self.assertContains(listing, f'href="{self._url(contact)}?status=new"')
        detail = self.get(self._url(contact) + '?status=new')
        self.assertEqual(detail.context['back_url'], reverse('dashboard_contacts') + '?status=new')
        for bad in ('?status=otro', '?status="><script>', ''):
            self.assertEqual(
                self.get(self._url(contact) + bad).context['back_url'], reverse('dashboard_contacts'))

    # ---- abrir ----

    def test_opening_marks_as_read_and_lowers_the_counter(self):
        contact = self._msg()
        response = self.get(self._url(contact))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'un presupuesto')
        self.assertEqual(response.context['unread_contacts'], 0)
        contact.refresh_from_db()
        self.assertEqual(contact.status, 'read')

    def test_opening_does_not_undo_replied(self):
        contact = self._msg(status='replied')
        self.assertNotContains(
            self.get(self._url(contact)), reverse('mark_contact_replied', args=[contact.id]))
        contact.refresh_from_db()
        self.assertEqual(contact.status, 'replied')

    def test_browser_prefetch_does_not_mark_as_read(self):
        contact = self._msg()
        self.client.get(self._url(contact), HTTP_HOST=self.host, HTTP_SEC_PURPOSE='prefetch')
        contact.refresh_from_db()
        self.assertEqual(contact.status, 'new')

    def test_only_visible_messages_of_the_tenant_open(self):
        BlockedSubject.objects.create(client=self.tenant, email='bloqueada@ejemplo.test')
        hidden = {
            'otro tenant': self._msg(client=self.other),
            'spam': self._msg(is_spam=True),
            'bloqueado': self._msg(email='Bloqueada@ejemplo.test'),
        }
        for name, contact in hidden.items():
            with self.subTest(name):
                self.assertEqual(self.get(self._url(contact)).status_code, 404)
                contact.refresh_from_db()
                self.assertEqual(contact.status, 'new')

    def test_viewer_cannot_open_messages(self):
        contact = self._msg()
        user = make_owner(self.tenant, username='viewer-inbox')
        UserProfile.objects.filter(user=user).update(role='viewer')
        self.client.force_login(user)
        self.assertNotEqual(self.get(self._url(contact)).status_code, 200)
        contact.refresh_from_db()
        self.assertEqual(contact.status, 'new')

    # ---- responder ----

    def test_actions_with_mobile_phone(self):
        links = self.get(self._url(self._msg(phone='9 1234 5678', subject='Tablero'))).context['links']
        self.assertEqual(links['tel'], 'tel:+56912345678')
        self.assertTrue(links['whatsapp'].startswith('https://wa.me/56912345678?text=Hola%20Ana'))
        self.assertEqual(links['email'], 'mailto:ana@ejemplo.test?subject=Re%3A%20Tablero')

    def test_actions_without_phone_or_with_landline(self):
        response = self.get(self._url(self._msg()))
        self.assertNotContains(response, 'href="tel:')
        self.assertNotContains(response, 'wa.me')
        response = self.get(self._url(self._msg(phone='+56 2 2345 6789')))
        self.assertContains(response, 'href="tel:+56223456789"')
        self.assertNotContains(response, 'wa.me')

    def test_email_cannot_inject_headers_in_mailto(self):
        links = self.get(self._url(self._msg(email='a?bcc=x@ejemplo.test'))).context['links']
        self.assertTrue(links['email'].startswith('mailto:a%3Fbcc%3Dx@ejemplo.test?subject='))

    def test_home_recent_messages_open_the_message(self):
        contact = self._msg()
        self.assertContains(self.get(reverse('dashboard')), f'href="{self._url(contact)}"')

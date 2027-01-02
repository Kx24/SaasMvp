"""DASH-12a: lista de Secciones y servicios pensada para el celular."""
import re

from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from apps.accounts.models import UserProfile
from apps.core.testing import FakeCloudinaryMixin
from apps.website.models import MediaAsset, Section, Service

from .test_support_dashboard import DashboardTestCase, make_owner


class ContentListTests(FakeCloudinaryMixin, DashboardTestCase):
    slug = 'dash-lista'

    def setUp(self):
        super().setUp()
        self.about = Section.objects.create(
            client=self.tenant, section_type='about', title='Quiénes somos', order=20)
        self.service = Service.objects.create(
            client=self.tenant, name='Tableros 7Q', description='d', order=10)

    def _asset(self, name, **kwargs):
        return MediaAsset.objects.create(
            client=self.tenant, kind=MediaAsset.KIND_IMAGE,
            image=f'tenants/dash-lista/media/{name}', **kwargs)

    def _list(self):
        response = self.get(reverse('dashboard_sections'))
        self.assertEqual(response.status_code, 200)
        return response

    def _login_as(self, role):
        user = make_owner(self.tenant, username=f'{role}-lista')
        UserProfile.objects.filter(user=user).update(role=role)
        self.client.force_login(user)

    def _edit_urls(self):
        return (reverse('edit_section_dashboard', args=[self.about.id]),
                reverse('edit_service_dashboard', args=[self.service.id]))

    # ---- fotos ----

    def test_photos_picked_from_the_library_are_shown(self):
        Section.objects.filter(pk=self.about.pk).update(image_media=self._asset('foto-seccion'))
        Service.objects.filter(pk=self.service.pk).update(image_media=self._asset('foto-servicio'))
        response = self._list()
        self.assertContains(response, 'foto-seccion')
        self.assertContains(response, 'foto-servicio')

    def test_photos_in_the_old_field_are_still_shown(self):
        Section.objects.filter(pk=self.about.pk).update(image='dash-lista/sections/vieja-sec')
        Service.objects.filter(pk=self.service.pk).update(image='dash-lista/services/vieja-svc')
        response = self._list()
        self.assertContains(response, 'vieja-sec')
        self.assertContains(response, 'vieja-svc')

    def test_section_without_image_shows_its_background(self):
        Section.objects.filter(pk=self.about.pk).update(background_media=self._asset('solo-fondo'))
        self.assertContains(self._list(), 'solo-fondo')

    def test_items_without_photo_do_not_show_a_broken_image(self):
        self.assertNotContains(self._list(), 'placeholder-')

    def test_queries_do_not_grow_with_the_number_of_photos(self):
        def count():
            with CaptureQueriesContext(connection) as ctx:
                self._list()
            return len(ctx)

        Service.objects.filter(pk=self.service.pk).update(image_media=self._asset('n0'))
        Section.objects.filter(pk=self.about.pk).update(
            image_media=self._asset('s0'), background_media=self._asset('b0'))
        count()  # calienta cachés
        before = count()
        for n, section_type in enumerate(('hero', 'contact'), start=1):
            Service.objects.create(client=self.tenant, name=f'S{n}', description='d',
                                   image_media=self._asset(f'n{n}'))
            Section.objects.create(client=self.tenant, section_type=section_type, title=f'T{n}',
                                   image_media=self._asset(f's{n}'),
                                   background_media=self._asset(f'b{n}'))
        self.assertEqual(count(), before)

    # ---- acciones ----

    def test_each_row_is_one_link_to_edit(self):
        html = self._list().content.decode()
        for url in self._edit_urls():
            self.assertEqual(html.count(f'href="{url}"'), 1)
            anchor = re.search(rf'<a href="{url}".*?</a>', html, re.S).group(0)
            self.assertRegex(anchor, r'Quiénes somos|Tableros 7Q')

    def test_nothing_depends_on_hover_and_delete_is_not_in_the_list(self):
        response = self._list()
        self.assertNotContains(response, 'group-hover:opacity-100')
        self.assertNotContains(response, 'cursor-grab')
        self.assertNotContains(
            response, reverse('delete_service_dashboard', args=[self.service.id]))

    def test_viewer_sees_the_rows_without_links(self):
        self._login_as('viewer')
        response = self._list()
        self.assertContains(response, 'Quiénes somos')
        self.assertContains(response, 'Tableros 7Q')
        for url in self._edit_urls():
            self.assertNotContains(response, url)

    def test_hidden_items_are_marked(self):
        self.assertNotRegex(self._list().content.decode(), r'Ocult[oa]</span>')
        Section.objects.filter(pk=self.about.pk).update(is_active=False)
        Service.objects.filter(pk=self.service.pk).update(is_active=False)
        response = self._list()
        self.assertContains(response, 'Oculta</span>')
        self.assertContains(response, 'Oculto</span>')

    def test_section_without_title_is_named_by_its_type(self):
        Section.objects.filter(pk=self.about.pk).update(title='')
        self.assertRegex(self._list().content.decode(), r'<h3[^>]*>Sobre Nosotros</h3>')

    def test_section_count_is_spelled_right(self):
        self.assertContains(self._list(), '1 sección')
        Section.objects.create(client=self.tenant, section_type='contact', title='Contacto')
        self.assertContains(self._list(), '2 secciones')

    # ---- eliminar, dentro de la edición ----

    def test_delete_lives_in_the_edit_page(self):
        delete_url = reverse('delete_service_dashboard', args=[self.service.id])
        self.assertContains(self.get(self._edit_urls()[1]), f'href="{delete_url}"')
        self.assertNotContains(self.get(reverse('create_service')), 'Eliminar servicio')

    def test_editor_cannot_see_delete(self):
        self._login_as('editor')
        response = self.get(self._edit_urls()[1])
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(
            response, reverse('delete_service_dashboard', args=[self.service.id]))

    def test_cancelling_the_delete_goes_back_to_the_service(self):
        response = self.get(reverse('delete_service_dashboard', args=[self.service.id]))
        self.assertContains(response, f'href="{self._edit_urls()[1]}"')

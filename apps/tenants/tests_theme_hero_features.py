"""
#CONS-17: la pantalla Portada muestra solo lo que el tema del tenant usa.

Cada tema declara en apps/tenants/themes.py qué partes del hero dibuja
(`background`, `slideshow`, `section_image`). El dueño subió una imagen de
fondo en andesscale y "no aparecía en ningún lado": su tema no la usa.

El primer test mantiene la declaración honesta: renderiza la home real de
cada tema con las tres cosas cargadas y exige que aparezca exactamente lo
declarado. Si alguien cambia un hero.html sin tocar la declaración, falla.
"""
import cloudinary
from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from apps.accounts.models import UserProfile
from apps.tenants import themes
from apps.tenants.models import Client, ClientSettings, Domain
from apps.website.models import GalleryItem, Section

MARKERS = {
    'background': 'marca-fondo',
    'slideshow': 'marca-carrusel',
    'section_image': 'marca-imagen-seccion',
}


class CloudinaryConfiguredMixin:
    """Los marcadores viajan en URLs de Cloudinary: sin cloud_name (CI) no se arman."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        previous = cloudinary.config().cloud_name
        cloudinary.config(cloud_name='test-cloud')
        cls.addClassCleanup(cloudinary.config, cloud_name=previous)


def make_theme_tenant(template, slug):
    client = Client.objects.create(
        name=slug, slug=slug, template=template, contact_email=f'c@{slug}.test',
        is_active=True, mode_under_construction=False, setup_completed=True)
    Domain.objects.create(client=client, domain=f'{slug}.test', domain_type='custom',
                          is_primary=True, is_active=True, is_verified=True)
    ClientSettings.objects.filter(client=client).update(enable_gallery=True, show_default_hero=True)
    hero = Section.objects.create(
        client=client, section_type='hero', title='Hola', order=0, slot_key='hero',
        is_active=True, background_image=f'{slug}/sections/{MARKERS["background"]}',
        image=f'{slug}/sections/{MARKERS["section_image"]}')
    GalleryItem.objects.create(client=client, section=hero, is_active=True,
                               image=f'{slug}/gallery/{MARKERS["slideshow"]}')
    return Client.objects.select_related('settings').get(pk=client.pk)


class ThemeHeroFeaturesMatchTemplatesTest(CloudinaryConfiguredMixin, TestCase):
    def test_each_theme_renders_exactly_what_it_declares(self):
        for template, _label in Client.THEME_CHOICES:
            with self.subTest(theme=template):
                slug = template.split('/')[-1] + '-hero'
                client = make_theme_tenant(template, slug)
                html = self.client.get(reverse('home'), HTTP_HOST=f'{slug}.test').content.decode()
                declared = themes.hero_features(client)
                for feature, marker in MARKERS.items():
                    if feature in declared:
                        self.assertIn(marker, html, f'{template} declara {feature} y no lo dibuja')
                    else:
                        self.assertNotIn(marker, html, f'{template} dibuja {feature} sin declararlo')

    def test_slideshow_needs_the_gallery_flag(self):
        client = make_theme_tenant('themes/servelec', 'srv-flag')
        self.assertIn('slideshow', themes.hero_features(client))
        ClientSettings.objects.filter(client=client).update(enable_gallery=False)
        client = Client.objects.select_related('settings').get(pk=client.pk)
        self.assertNotIn('slideshow', themes.hero_features(client))


class PortadaShowsOnlyThemeFeaturesTest(CloudinaryConfiguredMixin, TestCase):
    def _login_owner(self, client):
        user = User.objects.create_user(username=f'own-{client.slug}', password='x-pass-123')
        UserProfile.objects.filter(user=user).update(client=client, role='owner')
        self.client.force_login(user)

    def test_andesscale_portada_explains_where_the_image_lives(self):
        client = make_theme_tenant('themes/andesscale', 'as-portada')
        self._login_owner(client)
        html = self.client.get(reverse('dashboard_portada'), HTTP_HOST='as-portada.test').content.decode()
        self.assertNotIn('name="background_image"', html)
        self.assertNotIn('Imágenes de portada', html)
        hero = Section.objects.get(client=client, section_type='hero')
        self.assertIn(reverse('edit_section_dashboard', args=[hero.id]), html)

    def test_servelec_portada_keeps_background_and_slideshow(self):
        client = make_theme_tenant('themes/servelec', 'srv-portada')
        self._login_owner(client)
        html = self.client.get(reverse('dashboard_portada'), HTTP_HOST='srv-portada.test').content.decode()
        self.assertIn('name="background_image"', html)
        self.assertIn('Imágenes de portada', html)

    def test_servelec_without_gallery_explains_the_slideshow_is_off(self):
        client = make_theme_tenant('themes/servelec', 'srv-sin-gal')
        ClientSettings.objects.filter(client=client).update(enable_gallery=False)
        self._login_owner(client)
        html = self.client.get(reverse('dashboard_portada'), HTTP_HOST='srv-sin-gal.test').content.decode()
        self.assertIn('name="background_image"', html)
        self.assertNotIn('Imágenes de portada', html)
        self.assertIn('módulo Galería', html)

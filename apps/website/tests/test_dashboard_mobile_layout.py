"""DASH-02b: Publicar e Inicio pensados para el celular (marcas del layout móvil)."""
import re

from django.contrib.auth.models import User
from django.urls import reverse

from apps.accounts.models import UserProfile
from apps.core.testing import FakeCloudinaryMixin
from apps.website.models import MediaAsset

from .test_support_dashboard import DashboardTestCase


def tag_with(html, marker):
    """Etiqueta de apertura que contiene `marker` (para mirar sus clases)."""
    match = re.search(r'<[^>]*%s[^>]*>' % re.escape(marker), html)
    assert match, f'no se encontró {marker}'
    return match.group(0)


class MobileLayoutTests(FakeCloudinaryMixin, DashboardTestCase):
    slug = 'mobilelayout'

    def add_media(self):
        MediaAsset.objects.create(
            client=self.tenant, kind=MediaAsset.KIND_IMAGE, image='tenants/ml/media/a', format='jpg')

    def test_publicar_grid_is_three_square_columns_on_mobile(self):
        self.add_media()
        html = self.get(reverse('dashboard_media')).content.decode()
        grid = tag_with(html, 'id="media-grid"')
        self.assertIn('grid-cols-3', grid)
        self.assertNotIn('grid-cols-2', grid)
        self.assertIn('aspect-square', html)

    def test_publicar_main_button_comes_before_counter_and_grid(self):
        self.add_media()
        html = self.get(reverse('dashboard_media')).content.decode()
        self.assertLess(html.index('Elegir fotos</button>'), html.index('id="media-counter"'))
        self.assertLess(html.index('id="media-counter"'), html.index('id="media-grid"'))

    def test_publicar_button_has_touch_target(self):
        html = self.get(reverse('dashboard_media')).content.decode()
        button = tag_with(html, '@click="$refs.input.click()"')
        self.assertIn('h-12', button)
        self.assertIn('w-full', button)

    def test_publicar_delete_button_is_44px(self):
        self.add_media()
        html = self.get(reverse('dashboard_media')).content.decode()
        self.assertRegex(tag_with(html, 'data-delete-button') if 'data-delete-button' in html
                         else tag_with(html, 'aria-label="Borrar'), r'\bw-11\b')

    def test_inicio_hides_quick_actions_and_site_info_on_mobile(self):
        html = self.get(reverse('dashboard')).content.decode()
        for marker in ('data-section="quick-actions"', 'data-section="site-info"'):
            classes = tag_with(html, marker)
            self.assertRegex(classes, r'\bhidden\b')
            self.assertIn('lg:block', classes)

    def test_inicio_next_steps_first_and_stats_in_two_columns(self):
        html = self.get(reverse('dashboard')).content.decode()
        self.assertLess(html.index('id="next-steps-title"'), html.index('data-section="stats"'))
        stats = tag_with(html, 'data-section="stats"')
        self.assertIn('grid-cols-2', stats)
        self.assertNotIn('grid-cols-1', stats)

    def test_viewer_still_has_no_upload_or_delete(self):
        self.add_media()
        viewer = User.objects.create_user(username='viewer_ml', password='x12345678-ml')
        UserProfile.objects.filter(user=viewer).update(client=self.tenant, role='viewer')
        self.client.force_login(viewer)
        html = self.get(reverse('dashboard_media')).content.decode()
        self.assertIn('grid-cols-3', html)
        self.assertNotIn('id="media-uploader"', html)
        self.assertNotIn('aria-label="Borrar', html)

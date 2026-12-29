"""El dashboard del cliente no usa emojis: los iconos son SVG (pedido del dueño, 2026-12-28)."""
import re
from pathlib import Path

from django.conf import settings
from django.test import SimpleTestCase
from django.urls import reverse

from apps.website.models import Service

from .test_support_dashboard import DashboardTestCase

EMOJI = re.compile('[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF\u2300-\u23FF\uFE0F]')
BASE = Path(settings.BASE_DIR)
SOURCES = (
    ('templates/dashboard', '*.html'),
    ('templates/components/dashboard', '*.html'),
    ('static/js/dashboard', '*.js'),
)


class NoEmojiInSourcesTests(SimpleTestCase):
    def test_templates_and_scripts_have_no_emoji(self):
        found = []
        for folder, pattern in SOURCES:
            files = list((BASE / folder).rglob(pattern))
            self.assertTrue(files, folder)
            for path in files:
                for n, line in enumerate(path.read_text(encoding='utf-8').splitlines(), 1):
                    if EMOJI.search(line):
                        found.append(f'{path.name}:{n}')
        self.assertEqual(found, [])


class NoEmojiFromDataTests(DashboardTestCase):
    slug = 'dash-sin-emoji'

    def test_service_icon_is_not_shown_in_the_list(self):
        # Service.icon guarda un emoji (lo usan los temas públicos); el dashboard dibuja un SVG.
        Service.objects.create(client=self.tenant, name='Tableros', description='d', icon='⚡')
        Service.objects.create(client=self.tenant, name='Clase vieja', description='d', icon='fa-bolt')
        html = self.get(reverse('dashboard_sections')).content.decode()
        self.assertIsNone(EMOJI.search(html))
        self.assertNotIn('fa-bolt', html)

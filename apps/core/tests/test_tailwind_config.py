"""
#CONS-14: los colores de marca de tailwind.config.js tienen que aceptar
modificadores de opacidad.

Con `primary: 'var(--color-primary)'` a secas, Tailwind 3 descarta EN
SILENCIO cada `bg-primary/60`, `ring-primary/20`, `from-primary/10`... (el
build no falla, la clase simplemente no existe en output.css). En
producción eso borró 4 de las 6 barras del gráfico del hero de andesscale
y ~60 usos más en templates/. El test lee el archivo de config como texto
(no hay Node en la suite de Django): basta con que cada color de marca
pase por `<alpha-value>`.
"""
import re
from pathlib import Path

from django.conf import settings
from django.test import SimpleTestCase

CONFIG = Path(settings.BASE_DIR) / 'tailwind.config.js'


class TailwindBrandColorsTest(SimpleTestCase):
    def setUp(self):
        self.text = CONFIG.read_text(encoding='utf-8')

    def test_brand_colors_support_opacity_modifier(self):
        self.assertIn('<alpha-value>', self.text)
        for token in ('primary', 'secondary', 'accent'):
            with self.subTest(token=token):
                self.assertNotRegex(
                    self.text, r"\b%s:\s*'var\(--color-%s\)'" % (token, token),
                    '%s como var() a secas pierde todas las clases %s/NN' % (token, token))

    def test_templates_use_opacity_modifiers_on_brand_colors(self):
        """Si nadie usara `primary/NN` el test anterior no valdría nada."""
        used = 0
        for path in (Path(settings.BASE_DIR) / 'templates').rglob('*.html'):
            used += len(re.findall(r'\b(?:bg|ring|from|to|border)-primary/\d+',
                                   path.read_text(encoding='utf-8')))
        self.assertGreater(used, 10)

"""
#COMP-06: guardián de tokens en los componentes compartidos.

`templates/components/` sirve a todos los temas: un color hex o un
`style=""` ahí es marca de un tenant filtrada a los demás o algo que el
tema no puede cambiar con sus tokens (`docs/design-system.md`). Lo que
existe hoy (las variantes de Servelec de `COMP-04`, fondos con URL
dinámica...) queda congelado en COMPONENT_STYLE_BASELINE.json por archivo,
y la lista **solo puede achicarse**:

- un archivo que supera su conteo (o un archivo nuevo con algo) falla;
- un archivo que baja de su conteo también falla, para que el baseline se
  ajuste en el mismo commit y nadie vuelva a subirlo después.

No hay comando para regenerar el baseline a propósito: se edita a mano,
y solo hacia abajo. Hex = `#rgb`, `#rgba`, `#rrggbb`, `#rrggbbaa` (también
dentro de clases arbitrarias `bg-[#…]` y bloques `<style>`); no cuenta
entidades HTML (`&#8203;`). `:style` (binding de Alpine) no cuenta: es
estado dinámico, no un valor fijo.
"""
import json
import re
from pathlib import Path

from django.conf import settings
from django.test import SimpleTestCase

COMPONENTS = Path(settings.BASE_DIR) / 'templates' / 'components'
BASELINE = Path(__file__).with_name('COMPONENT_STYLE_BASELINE.json')

HEX = re.compile(r'(?<![&\w])#(?:[0-9a-fA-F]{8}|[0-9a-fA-F]{6}|[0-9a-fA-F]{3,4})(?![\w-])')
STYLE_ATTR = re.compile(r'\sstyle\s*=\s*["\']', re.IGNORECASE)


def scan(root=COMPONENTS):
    """{ruta relativa: {'hex': n, 'style': n}} solo para archivos con algo."""
    found = {}
    for path in sorted(root.rglob('*.html')):
        text = path.read_text(encoding='utf-8')
        counts = {'hex': len(HEX.findall(text)), 'style': len(STYLE_ATTR.findall(text))}
        if any(counts.values()):
            found[path.relative_to(root).as_posix()] = counts
    return found


class ComponentTokenGuardTest(SimpleTestCase):
    def test_no_new_hex_colors_or_inline_styles(self):
        baseline = json.loads(BASELINE.read_text(encoding='utf-8'))
        current = scan()
        grew, shrank = [], []
        for rel in sorted(set(baseline) | set(current)):
            for kind in ('hex', 'style'):
                now = current.get(rel, {}).get(kind, 0)
                allowed = baseline.get(rel, {}).get(kind, 0)
                if now > allowed:
                    grew.append(f'{rel}: {kind} {allowed} -> {now}')
                elif now < allowed:
                    shrank.append(f'{rel}: {kind} {allowed} -> {now}')
        self.assertEqual(grew, [], (
            'Color hex o style="" nuevo en templates/components/. Usa tokens de marca '
            '(primary, primary-a11y...) y utilidades Tailwind (docs/design-system.md).'))
        self.assertEqual(shrank, [], (
            'Bien: bajó el conteo. Ajusta COMPONENT_STYLE_BASELINE.json a los valores nuevos '
            'en este mismo commit (solo puede bajar).'))

    def test_detector_catches_hex_and_style_but_not_entities_or_bindings(self):
        samples = {
            '<div class="bg-[#0f3320]">': (1, 0),
            '<p style="color: #fff">': (1, 1),
            '<span>&#8203;</span>': (0, 0),
            '<a href="#contacto">': (0, 0),
            '<div :style="{ height: h }">': (0, 0),
            '<style>.x{color:#1DB954cc}</style>': (1, 0),
        }
        for html, (hexes, styles) in samples.items():
            with self.subTest(html=html):
                self.assertEqual((len(HEX.findall(html)), len(STYLE_ATTR.findall(html))), (hexes, styles))

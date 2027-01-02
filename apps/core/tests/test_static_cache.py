"""
PERF-03: CSS y JS con hash en el nombre y caché larga en producción; htmx solo en el dashboard.

`STATICFILES_STORAGE` dejó de leerse en Django 5.1: producción servía los
estáticos sin hash y con `max-age=60`, así que el celular los volvía a pedir
a cada minuto. Se comprueba con un collectstatic real sobre los settings de
producción, en subprocess (ver test_production_settings.py) y con STATIC_ROOT
temporal.
"""
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from django.test import SimpleTestCase

from config.settings.security_headers import CONTENT_SECURITY_POLICY

from .test_production_settings import (
    BASE_DIR,
    REQUIRED_BASE_ENV,
    REQUIRED_EMAIL_ENV,
)

STATIC_TAG = re.compile(r"""\{%\s*static\s+['"]([^'"]+)['"]""")

# argv: carpeta temporal, rutas (JSON). output.css no está en git (lo compila
# build.sh): la carpeta `src` aporta uno de relleno cuando falta.
SCRIPT = """
import json, sys
from pathlib import Path
import django
django.setup()
from django.conf import settings
tmp = Path(sys.argv[1])
settings.STATIC_ROOT = tmp / 'root'
settings.STATIC_ROOT.mkdir()
settings.STATICFILES_DIRS = [*settings.STATICFILES_DIRS, tmp / 'src']
from django.core.management import call_command
call_command('collectstatic', interactive=False, verbosity=0)
from django.contrib.staticfiles.storage import staticfiles_storage
from django.test import RequestFactory
from whitenoise.middleware import WhiteNoiseMiddleware
middleware = WhiteNoiseMiddleware(lambda request: None)
out = {}
for path in json.loads(sys.argv[2]):
    url = staticfiles_storage.url(path)
    response = middleware(RequestFactory().get(url))
    out[path] = [url, response and response.status_code,
                 response and response.headers.get('Cache-Control', '')]
    if response:
        response.close()
print('RESULT' + json.dumps(out))
"""


def _templates():
    for folder in (BASE_DIR / 'templates', *BASE_DIR.glob('apps/*/templates')):
        yield from folder.rglob('*.html')


class ProductionStaticCacheTestCase(SimpleTestCase):
    def test_every_static_file_is_hashed_and_cached_long_term(self):
        paths = sorted({
            path for template in _templates()
            for path in STATIC_TAG.findall(template.read_text(encoding='utf-8'))
        })
        self.assertIn('css/output.css', paths)

        env = {k: v for k, v in os.environ.items() if not k.startswith('EMAIL_')}
        env.update(REQUIRED_BASE_ENV, **REQUIRED_EMAIL_ENV,
                   DJANGO_SETTINGS_MODULE='config.settings.production')
        with tempfile.TemporaryDirectory() as tmp:
            css = Path(tmp, 'src', 'css', 'output.css')
            css.parent.mkdir(parents=True)
            css.write_text('body{margin:0}', encoding='utf-8')
            result = subprocess.run(
                [sys.executable, '-c', SCRIPT, tmp, json.dumps(paths)],
                cwd=BASE_DIR, env=env, capture_output=True, text=True, timeout=180,
            )
        self.assertEqual(result.returncode, 0, result.stderr[-3000:])

        served = json.loads(result.stdout.split('RESULT')[1])
        for path, (url, status, cache_control) in served.items():
            with self.subTest(path=path):
                self.assertRegex(url, r'\.[0-9a-f]{12}\.(css|js)$')
                self.assertEqual(status, 200)
                self.assertIn('immutable', cache_control)


class HtmxOnlyInDashboardTestCase(SimpleTestCase):
    """htmx solo en el dashboard y desde `static/` (DASH-03a); los sitios públicos no lo cargan."""

    def _offenders(self, pattern, templates):
        return [
            str(t.relative_to(BASE_DIR)) for t in templates
            if re.search(pattern, t.read_text(encoding='utf-8'), re.I)
        ]

    def test_public_templates_do_not_load_htmx(self):
        dashboard = BASE_DIR / 'templates' / 'dashboard'
        public = [t for t in _templates() if dashboard not in t.parents]
        self.assertTrue(public)
        self.assertEqual(self._offenders(r'htmx|\bhx-', public), [])

    def test_no_template_loads_from_unpkg(self):
        self.assertEqual(self._offenders(r'unpkg', _templates()), [])

    def test_csp_no_longer_allows_unpkg(self):
        self.assertNotIn('https://unpkg.com', CONTENT_SECURITY_POLICY['DIRECTIVES']['script-src'])

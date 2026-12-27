"""#OPS-07: una línea de log por petición + gunicorn con hilos."""
import importlib.util
from pathlib import Path
from unittest import mock

from django.conf import settings
from django.test import TestCase, override_settings

LOGGER = 'apps.core.request_timing'
HOST = 'servicio.onrender.com'


class RequestTimingTests(TestCase):
    def test_middleware_is_first(self):
        self.assertEqual(
            settings.MIDDLEWARE[0], 'apps.core.request_timing.RequestTimingMiddleware',
        )

    def test_one_line_with_route_pattern_status_and_ms(self):
        with self.assertLogs(LOGGER, level='INFO') as logs:
            response = self.client.get('/superadmin/login/', HTTP_HOST=HOST)
        self.assertEqual(len(logs.records), 1)
        line = logs.records[0].getMessage()
        self.assertIn('method=GET', line)
        self.assertIn(f'status={response.status_code}', line)
        self.assertIn('route=', line)
        self.assertRegex(line, r'total_ms=\d+ db_ms=\d+ queries=\d+')
        self.assertEqual(logs.records[0].levelname, 'INFO')

    def test_unresolved_route_is_dash(self):
        with self.assertLogs(LOGGER, level='INFO') as logs:
            self.client.get('/no-existe-xyz/', HTTP_HOST=HOST)
        self.assertIn('route=- ', logs.records[0].getMessage())

    def test_real_path_query_and_token_are_not_logged(self):
        token = 'tok3n-secreto-abc123'
        with self.assertLogs(LOGGER, level='INFO') as logs:
            self.client.get(
                f'/reset/uidb64/{token}/?email=a@b.cl&x=1', HTTP_HOST=HOST,
            )
        output = '\n'.join(r.getMessage() for r in logs.records)
        for forbidden in (token, 'a@b.cl', 'email=', 'uidb64'):
            self.assertNotIn(forbidden, output)

    def test_health_is_not_logged(self):
        with self.assertNoLogs(LOGGER, level='DEBUG'):
            self.client.get('/health/', HTTP_HOST=HOST)

    def test_static_is_not_logged(self):
        with self.assertNoLogs(LOGGER, level='DEBUG'):
            self.client.get(f'{settings.STATIC_URL}css/x.css', HTTP_HOST=HOST)

    def test_slow_request_is_warning(self):
        with mock.patch.dict('os.environ', {'SLOW_REQUEST_MS': '-1'}):
            with self.assertLogs(LOGGER, level='INFO') as logs:
                self.client.get('/superadmin/login/', HTTP_HOST=HOST)
        self.assertEqual(logs.records[0].levelname, 'WARNING')

    def test_fast_request_is_info(self):
        with mock.patch.dict('os.environ', {'SLOW_REQUEST_MS': '600000'}):
            with self.assertLogs(LOGGER, level='INFO') as logs:
                self.client.get('/superadmin/login/', HTTP_HOST=HOST)
        self.assertEqual(logs.records[0].levelname, 'INFO')

    def test_counts_queries(self):
        with self.assertLogs(LOGGER, level='INFO') as logs:
            self.client.get('/superadmin/login/', HTTP_HOST=HOST)
        # el middleware de tenant consulta Domain: al menos una consulta
        self.assertNotIn('queries=0', logs.records[0].getMessage())

    @override_settings(DEBUG=False)
    def test_production_settings_route_logger_to_console(self):
        text = (Path(settings.BASE_DIR) / 'config/settings/production.py').read_text(
            encoding='utf-8',
        )
        self.assertIn("'apps.core.request_timing'", text)


class GunicornConfTests(TestCase):
    def test_conf_uses_gthread_with_threads(self):
        path = Path(settings.BASE_DIR) / 'gunicorn.conf.py'
        spec = importlib.util.spec_from_file_location('gunicorn_conf', path)
        conf = importlib.util.module_from_spec(spec)
        with mock.patch.dict('os.environ', clear=False) as env:
            env.pop('GUNICORN_THREADS', None)
            env.pop('WEB_CONCURRENCY', None)
            spec.loader.exec_module(conf)
        self.assertEqual(conf.worker_class, 'gthread')
        self.assertGreater(conf.threads, 1)
        self.assertEqual(conf.workers, 1)
        self.assertEqual(conf.timeout, 60)

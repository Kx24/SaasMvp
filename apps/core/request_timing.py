"""#OPS-07: una línea de log por petición con su duración.

Registra método, patrón de ruta (nunca la ruta real: hay tokens en reset de
contraseña y onboarding), status, ms totales, ms en base de datos y cantidad
de consultas. No registra query string, cuerpo, IP, usuario ni correo.
"""
import logging
import os
import time

from django.conf import settings
from django.db import connection

logger = logging.getLogger('apps.core.request_timing')

EXCLUDED_PATHS = ('/health/',)


def _slow_threshold_ms():
    try:
        return float(os.environ.get('SLOW_REQUEST_MS', 2000))
    except ValueError:
        return 2000.0


def _is_excluded(path):
    if path in EXCLUDED_PATHS:
        return True
    for prefix in (settings.STATIC_URL, settings.MEDIA_URL):
        if prefix and prefix != '/' and path.startswith(prefix):
            return True
    return False


class _QueryTimer:
    def __init__(self):
        self.count = 0
        self.seconds = 0.0

    def __call__(self, execute, sql, params, many, context):
        start = time.perf_counter()
        try:
            return execute(sql, params, many, context)
        finally:
            self.seconds += time.perf_counter() - start
            self.count += 1


class RequestTimingMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if _is_excluded(request.path):
            return self.get_response(request)

        timer = _QueryTimer()
        start = time.perf_counter()
        status = 500
        try:
            with connection.execute_wrapper(timer):
                response = self.get_response(request)
            status = response.status_code
            return response
        finally:
            total_ms = (time.perf_counter() - start) * 1000
            match = getattr(request, 'resolver_match', None)
            route = (getattr(match, 'route', None) or '-') if match else '-'
            level = logging.WARNING if total_ms > _slow_threshold_ms() else logging.INFO
            logger.log(
                level,
                'request method=%s route=%s status=%s total_ms=%.0f db_ms=%.0f queries=%d',
                request.method, route, status, total_ms, timer.seconds * 1000, timer.count,
            )

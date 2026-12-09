"""
Sitio de admin propio (SEC-13 / BOLT-86).

Sustituye al sitio por defecto vía `SecureAdminConfig.default_site`, así
`@admin.register` y `admin.site` siguen funcionando sin tocar ningún admin.py.
"""
import hashlib
import logging
import secrets

from django.conf import settings
from django.contrib import admin

from apps.core.rate_limit import RateLimiter, get_client_ip

logger = logging.getLogger(__name__)


class SecureAdminSite(admin.AdminSite):
    def _login_limiter(self, request, username):
        # Por IP+usuario (el tenant es 'unknown' en el host del sistema).
        username_hash = hashlib.sha256(username.strip().lower().encode()).hexdigest()[:12]
        return RateLimiter(
            request,
            scope='admin_login',
            limit=getattr(settings, 'RATE_LIMIT_ADMIN_LOGIN_LIMIT', 5),
            period=getattr(settings, 'RATE_LIMIT_ADMIN_LOGIN_PERIOD', 900),
            key_extra=username_hash,
        ), username_hash

    def login(self, request, extra_context=None):
        if request.method != 'POST':
            return super().login(request, extra_context)

        username = request.POST.get('username', '')
        limiter, username_hash = self._login_limiter(request, username)

        if limiter.is_exceeded():
            logger.warning(
                'admin login bloqueado por rate limit user=%s ip=%s',
                username_hash, get_client_ip(request),
            )
            # Se fuerza una credencial inválida: ni la contraseña correcta
            # entra y el cuerpo es idéntico al de un fallo normal.
            post = request.POST.copy()
            post['password'] = secrets.token_urlsafe(24)
            request.POST = post
            response = super().login(request, extra_context)
            response.status_code = 429
            return response

        response = super().login(request, extra_context)

        if response.status_code in (301, 302, 303, 307, 308):
            limiter.reset()
        else:
            limiter.increment()
            logger.warning(
                'admin login fallido user=%s ip=%s', username_hash, get_client_ip(request),
            )
        return response

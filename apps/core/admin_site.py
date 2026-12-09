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
from django.core.exceptions import ValidationError
from django_otp.admin import OTPAdminAuthenticationForm
from django_otp.plugins.otp_static.models import StaticDevice
from django_otp.plugins.otp_totp.models import TOTPDevice

from apps.core.rate_limit import RateLimiter, get_client_ip

logger = logging.getLogger(__name__)


class AdminOTPAuthenticationForm(OTPAdminAuthenticationForm):
    """
    Usuario + contraseña + token en un solo paso. El dispositivo se elige por la
    forma del token (6 dígitos = TOTP; otra cosa = código de respaldo) y todo
    fallo del token devuelve el mismo error que una contraseña incorrecta.
    """

    def _verify_token(self, user, token, device=None):
        token = token.replace(' ', '')
        kind = TOTPDevice if (token.isdigit() and len(token) == 6) else StaticDevice
        device = kind.objects.filter(user=user, confirmed=True).first()
        if device is None:
            raise ValidationError('sin dispositivo', code='device_required')
        return super()._verify_token(user, token, device)

    def clean_otp(self, user):
        try:
            super().clean_otp(user)
        except ValidationError:
            raise self.get_invalid_login_error()


def otp_required():
    return getattr(settings, 'ADMIN_OTP_REQUIRED', False)


class SecureAdminSite(admin.AdminSite):
    @property
    def login_form(self):
        return AdminOTPAuthenticationForm if otp_required() else None

    @property
    def login_template(self):
        return 'admin/login_otp.html' if otp_required() else None

    def has_permission(self, request):
        allowed = super().has_permission(request)
        if allowed and otp_required():
            verified = getattr(request.user, 'is_verified', None)
            return bool(verified and verified())
        return allowed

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

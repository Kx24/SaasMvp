"""
Inscribe el segundo factor (TOTP) de un usuario del admin (SEC-13 / BOLT-87).

    python manage.py otp_enroll <username> [--replace]

Imprime la URI otpauth://, la clave en base32 y diez códigos de respaldo, una
sola vez y solo si todo salió bien.
"""
from base64 import b32encode

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django_otp.plugins.otp_static.models import StaticDevice, StaticToken
from django_otp.plugins.otp_totp.models import TOTPDevice

BACKUP_CODES = 10


class Command(BaseCommand):
    help = 'Inscribe un dispositivo TOTP y códigos de respaldo para un usuario del admin.'

    def add_arguments(self, parser):
        parser.add_argument('username')
        parser.add_argument(
            '--replace', action='store_true',
            help='Reemplaza el dispositivo y los códigos de respaldo existentes.',
        )

    def handle(self, *args, **options):
        User = get_user_model()
        try:
            user = User.objects.get(**{User.USERNAME_FIELD: options['username']})
        except User.DoesNotExist:
            raise CommandError('Usuario no encontrado.')

        has_device = (
            TOTPDevice.objects.filter(user=user).exists()
            or StaticDevice.objects.filter(user=user).exists()
        )
        if has_device and not options['replace']:
            raise CommandError(
                'El usuario ya tiene un dispositivo inscrito; usa --replace para reemplazarlo.'
            )

        with transaction.atomic():
            TOTPDevice.objects.filter(user=user).delete()
            StaticDevice.objects.filter(user=user).delete()
            device = TOTPDevice.objects.create(user=user, name='default', confirmed=True)
            static = StaticDevice.objects.create(user=user, name='backup', confirmed=True)
            codes = [StaticToken.random_token() for _ in range(BACKUP_CODES)]
            StaticToken.objects.bulk_create(
                [StaticToken(device=static, token=code) for code in codes]
            )
            uri = device.config_url
            key = b32encode(device.bin_key).decode()

        self.stdout.write(f'URI (para la app autenticadora): {uri}')
        self.stdout.write(f'Clave (base32): {key}')
        self.stdout.write('Códigos de respaldo (de un solo uso; guárdalos fuera del repo):')
        for code in codes:
            self.stdout.write(f'  {code}')

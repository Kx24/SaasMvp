"""
Seed idempotente de los 3 tenants que cubre la suite Playwright de
#TOOL-01 (tests/e2e/): servelec, andesscale, ranchocachimba.

Pensado para correr contra config.settings.e2e (DB SQLite descartable)
antes de levantar el servidor -- nunca contra datos reales. Reusa
update_or_create en vez de provision_tenant porque este último no es
idempotente (CommandError si el slug ya existe) y hace cosas que no
hacen falta acá (copiar carpetas de templates, subir a Cloudinary).

Uso:
    python manage.py seed_e2e_tenants --settings=config.settings.e2e
"""
from django.conf import settings
from django.contrib.auth.models import User
from django.core.management.base import BaseCommand, CommandError

from apps.accounts.models import UserProfile
from apps.tenants.models import Client, Domain
from apps.website.models import ContactSubmission, MediaAsset, Section, Service

# DASH-05: tenant propio para la suite del dashboard (galería activa, un
# usuario owner y un mensaje sin leer). Separado de los 3 de arriba para no
# alterar lo que miden smoke.spec.js y a11y.spec.js. La contraseña es solo
# de desarrollo: este comando se niega a correr con DEBUG=False.
DASHBOARD_TENANT = {
    'slug': 'dash-e2e',
    'name': 'Dashboard E2E',
    'domain': 'dash-e2e.localhost',
    'template': 'themes/default',
    'primary_color': '#0b5fa5',
}
DASHBOARD_OWNER = {'username': 'owner-e2e', 'password': 'e2e-only-owner-pass'}
# MOD-01 parte 2a: un viewer del mismo tenant (ve Medios sin borrar) y un tenant
# aparte sin medios (estado vacío). Contraseñas solo de desarrollo.
DASHBOARD_VIEWER = {'username': 'viewer-e2e', 'password': 'e2e-only-viewer-pass'}
MEDIA_EMPTY_TENANT = {
    'slug': 'media-vacio-e2e',
    'name': 'Medios Vacío E2E',
    'domain': 'media-vacio-e2e.localhost',
    'template': 'themes/default',
    'primary_color': '#0b5fa5',
}
MEDIA_EMPTY_OWNER = {'username': 'owner-vacio-e2e', 'password': DASHBOARD_OWNER['password']}
MEDIA_SEED_IMAGES = ('tenants/dash-e2e/media/e2e-foto-1', 'tenants/dash-e2e/media/e2e-foto-2')
MEDIA_SEED_YOUTUBE_ID = 'dQw4w9WgXcQ'
# BOLT-91: tenant del selector de medios, aparte para que el borrado de media.spec.js no
# le cambie el pool. 3 fotos activas (miniatura ficticia, sin red) y una inactiva.
PICKER_TENANT = {
    'slug': 'picker-e2e',
    'name': 'Selector E2E',
    'domain': 'picker-e2e.localhost',
    'template': 'themes/default',
    'primary_color': '#0b5fa5',
}
PICKER_OWNER = {'username': 'owner-picker-e2e', 'password': DASHBOARD_OWNER['password']}
PICKER_VIEWER = {'username': 'viewer-picker-e2e', 'password': DASHBOARD_VIEWER['password']}
# DASH-03a: tenant propio para ocultar, destacar y mover servicios sin afectar otras suites.
SERVICES_TENANT = {
    'slug': 'servicios-e2e',
    'name': 'Servicios E2E',
    'domain': 'servicios-e2e.localhost',
    'template': 'themes/default',
    'primary_color': '#0b5fa5',
}
SERVICES_OWNER = {'username': 'owner-servicios-e2e', 'password': DASHBOARD_OWNER['password']}
SERVICES_IMAGE = 'tenants/servicios-e2e/media/e2e-en-uso'
PICKER_IMAGES = tuple(f'tenants/picker-e2e/media/e2e-pick-{n}' for n in (1, 2, 3))

# domain usa *.localhost: todo resolver de SO/browser moderno lo manda a
# 127.0.0.1 por RFC 6761 sin tocar /etc/hosts (confirmado en Windows con
# nslookup). Un header Host manual (vía Playwright) no sirve -- Chromium
# rechaza sobreescribir Host con ERR_INVALID_ARGUMENT.
TENANTS = [
    {
        'slug': 'andesscale',
        'name': 'Andes Scale',
        'domain': 'andesscale.localhost',
        'template': 'themes/default',
        'primary_color': '#0ea5e9',
    },
    # TOOL-09: el slug `andesscale` de arriba usa themes/default (cubre ese
    # tema); el tema real de andesscale.com (navbar_stripe, hero con
    # gráfico, multistep) no tenía ningún E2E y fue el que rompió CONS-14.
    {
        'slug': 'andesscale-e2e',
        'name': 'AndesScale Tema E2E',
        'domain': 'andesscale-e2e.localhost',
        'template': 'themes/andesscale',
        'primary_color': '#3b82f6',
    },
    {
        'slug': 'servelec-e2e',
        'name': 'Servelec E2E',
        'domain': 'servelec-e2e.localhost',
        'template': 'themes/servelec',
        'primary_color': '#16a34a',
    },
    {
        'slug': 'ranchocachimba-e2e',
        'name': 'Rancho Cachimba E2E',
        'domain': 'ranchocachimba-e2e.localhost',
        'template': 'ranchocachimba',
        'primary_color': '#064B20',
    },
]


class Command(BaseCommand):
    help = 'Seed idempotente de tenants para la suite Playwright (#TOOL-01)'

    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError(
                'seed_e2e_tenants solo corre con DEBUG=True (crea un usuario con '
                'contraseña de desarrollo): usa --settings=config.settings.e2e.')

        for spec in [*TENANTS, DASHBOARD_TENANT, MEDIA_EMPTY_TENANT, PICKER_TENANT,
                     SERVICES_TENANT]:
            client, _ = Client.objects.update_or_create(
                slug=spec['slug'],
                defaults={
                    'name': spec['name'],
                    'company_name': spec['name'],
                    'contact_email': f"contacto@{spec['slug']}.test",
                    'contact_phone': '+56912345678',
                    'template': spec['template'],
                    'is_active': True,
                    'mode_under_construction': False,
                    'setup_completed': True,
                },
            )

            Domain.objects.update_or_create(
                client=client,
                domain=spec['domain'],
                defaults={
                    'domain_type': 'custom',
                    'is_primary': True,
                    'is_active': True,
                    'is_verified': True,
                },
            )

            # El signal post_save de Client ya crea ClientSettings.
            settings_obj = client.settings
            settings_obj.primary_color = spec['primary_color']
            settings_obj.contact_email = f"contacto@{spec['slug']}.test"
            settings_obj.contact_phone = '+56912345678'
            settings_obj.whatsapp_number = '56912345678'
            settings_obj.save()

            Section.objects.update_or_create(
                client=client, section_type='hero',
                defaults={
                    'title': f"Bienvenido a {spec['name']}",
                    'subtitle': 'Sitio de prueba E2E',
                    'order': 10,
                    'is_active': True,
                },
            )
            Section.objects.update_or_create(
                client=client, section_type='contact',
                defaults={
                    'title': 'Contáctanos',
                    'subtitle': 'Formulario de prueba E2E',
                    'order': 30,
                    'is_active': True,
                },
            )
            Service.objects.update_or_create(
                client=client, name='Servicio E2E',
                defaults={
                    'description': 'Servicio de prueba para la suite Playwright.',
                    'is_active': True,
                    'order': 10,
                },
            )

            if spec is DASHBOARD_TENANT:
                self._seed_dashboard(client)
            elif spec is MEDIA_EMPTY_TENANT:
                self._seed_user(client, MEDIA_EMPTY_OWNER, 'owner')
            elif spec is PICKER_TENANT:
                self._seed_picker(client)
            elif spec is SERVICES_TENANT:
                self._seed_services(client)

            self.stdout.write(self.style.SUCCESS(f"OK: {spec['slug']} -> {spec['domain']}"))

    def _seed_dashboard(self, client):
        client.settings.enable_gallery = True
        client.settings.save(update_fields=['enable_gallery'])
        # Mismas secciones editables que ve el dueño en "Secciones".
        Section.objects.update_or_create(
            client=client, section_type='about',
            defaults={'title': 'Quiénes somos', 'description': 'Texto de prueba E2E',
                      'order': 20, 'is_active': True},
        )
        self._seed_user(client, DASHBOARD_OWNER, 'owner')
        self._seed_user(client, DASHBOARD_VIEWER, 'viewer')
        self._seed_media(client)
        if not ContactSubmission.objects.filter(client=client).exists():
            ContactSubmission.objects.create(
                client=client, name='Visita E2E', email='visita@e2e.test',
                message='Mensaje de prueba E2E')

    def _seed_picker(self, client):
        self._seed_user(client, PICKER_OWNER, 'owner')
        self._seed_user(client, PICKER_VIEWER, 'viewer')
        Section.objects.update_or_create(
            client=client, section_type='about',
            defaults={'title': 'Quiénes somos', 'order': 20, 'is_active': True},
        )
        # DASH-12c: dos mensajes sin leer (el E2E de la bandeja los abre y los marca).
        ContactSubmission.objects.filter(client=client).delete()
        ContactSubmission.objects.create(
            client=client, name='Marta Celular', email='marta@e2e.test', phone='9 1234 5678',
            subject='Presupuesto', message='Primera línea del mensaje\nSegunda línea del mensaje')
        ContactSubmission.objects.create(
            client=client, name='Pedro Sin Teléfono', email='pedro@e2e.test',
            message='Hola, quiero más información sobre los servicios que ofrecen en regiones.')
        inactive = 'tenants/picker-e2e/media/e2e-inactiva'
        # Estado determinista aunque la DB E2E venga de una corrida anterior: el pool queda
        # exactamente con estas fotos y las secciones sin imagen elegida (el último test guarda una).
        MediaAsset.objects.filter(client=client).exclude(
            image__in=[*PICKER_IMAGES, inactive]).delete()
        Section.objects.filter(client=client).update(image_media=None, background_media=None)
        for public_id in PICKER_IMAGES:
            MediaAsset.objects.get_or_create(
                client=client, kind=MediaAsset.KIND_IMAGE, image=public_id,
                defaults={'format': 'jpg', 'alt_text': f'Foto {public_id[-1]}'})
        MediaAsset.objects.get_or_create(
            client=client, kind=MediaAsset.KIND_IMAGE, image=inactive,
            defaults={'format': 'jpg', 'is_active': False})

    def _seed_services(self, client):
        self._seed_user(client, SERVICES_OWNER, 'owner')
        names = ('Servicio E2E', 'Instalación de tableros eléctricos domiciliarios', 'Urgencias')
        for position, name in enumerate(names, start=1):
            Service.objects.update_or_create(
                client=client, name=name,
                defaults={'description': 'Servicio de prueba.', 'is_active': True,
                          'is_featured': False, 'order': position * 10})
        # DASH-11: una foto usada en dos lugares (el E2E la quita de ambos).
        photo, _ = MediaAsset.objects.get_or_create(
            client=client, kind=MediaAsset.KIND_IMAGE, image=SERVICES_IMAGE,
            defaults={'format': 'jpg'})
        Service.objects.filter(client=client, name='Urgencias').update(image_media=photo)
        Section.objects.filter(client=client, section_type='contact').update(image_media=photo)

    def _seed_user(self, client, creds, role):
        user, _ = User.objects.get_or_create(username=creds['username'])
        user.set_password(creds['password'])
        user.save()
        # El profile lo crea el signal de User: update_or_create, no create.
        UserProfile.objects.update_or_create(
            user=user, defaults={'client': client, 'role': role})

    def _seed_media(self, client):
        """2 fotos (public_id ficticio: la miniatura no carga, sin red) y 1 video."""
        for public_id in MEDIA_SEED_IMAGES:
            if not MediaAsset.objects.filter(client=client, image=public_id).exists():
                MediaAsset.objects.create(
                    client=client, kind=MediaAsset.KIND_IMAGE, image=public_id, format='jpg')
        # La primera foto la usa la sección "Quiénes somos" (ficha "Usada en…").
        first = MediaAsset.objects.get(client=client, image=MEDIA_SEED_IMAGES[0])
        Section.objects.filter(client=client, section_type='about').update(image_media=first)
        MediaAsset.objects.get_or_create(
            client=client, kind=MediaAsset.KIND_EMBED, provider='youtube',
            video_id=MEDIA_SEED_YOUTUBE_ID)

# apps/orders/management/commands/setup_plans.py
"""
Management command para crear los planes iniciales.

Uso:
    python manage.py setup_plans
    python manage.py setup_plans --force  # Sobrescribe existentes
"""

from django.core.management.base import BaseCommand

from apps.orders.models import Plan


class Command(BaseCommand):
    help = 'Crea los planes iniciales de Andesscale'
    
    def add_arguments(self, parser):
        parser.add_argument(
            '--force',
            action='store_true',
            help='Sobrescribe planes existentes',
        )
    
    def handle(self, *args, **options):
        force = options['force']
        
        # Tarifario base interno (2026-12-13): no se publica hasta validar con los primeros clientes.
        plans_data = [
            {
                'name': 'Plan Esencial',
                'slug': 'essential',
                'price': 150000,
                'renewal_price_installments': 96000,
                'renewal_price_upfront': 80000,
                'tagline': 'Ideal para comenzar',
                'description': 'Todo lo que necesitas para tener presencia web profesional.',
                'features': [
                    'Sitio web profesional autoadministrable',
                    'Diseño responsive',
                    'Subdominio gratuito (tunegocio.andesscale.com)',
                    'Logo y colores de tu marca',
                    'Formulario de contacto con consentimiento informado y respaldo de mensajes',
                    'Enlace directo a WhatsApp',
                    'SEO base (metadatos y datos estructurados)',
                    '12 meses de hosting y mantención incluidos',
                    'Soporte por email',
                ],
                'available_themes': ['themes/default'],
                'max_services': 10,
                'max_images': 30,
                'max_storage_mb': 50,
                'has_custom_domain': False,
                'has_analytics': False,
                'has_priority_support': False,
                'has_white_label': False,
                'is_active': True,
                'is_featured': False,
                'display_order': 1,
            },
            {
                'name': 'Plan Pro',
                'slug': 'pro',
                'price': 250000,
                'renewal_price_installments': 120000,
                'renewal_price_upfront': 100000,
                'tagline': 'Para negocios en crecimiento',
                'description': 'Más personalización y funcionalidades para destacar.',
                'features': [
                    'Todo lo del Plan Esencial',
                    'Dominio propio .cl incluido el primer año',
                    'Conexión a Google Analytics (la configuramos nosotros)',
                    'Hasta 20 servicios y 100 imágenes',
                ],
                'available_themes': ['themes/default', 'themes/servelec'],
                'max_services': 20,
                'max_images': 100,
                'max_storage_mb': 200,
                'has_custom_domain': True,
                'has_analytics': True,
                'has_priority_support': True,
                'has_white_label': False,
                'is_active': True,
                'is_featured': True,  # Plan destacado
                'display_order': 2,
            },
            {
                'name': 'Plan Enterprise',
                'slug': 'enterprise',
                'price': 450000,
                'renewal_price_installments': 180000,
                'renewal_price_upfront': 150000,
                'tagline': 'Solución completa a medida',
                'description': 'Diseño personalizado y soporte dedicado para tu empresa.',
                'features': [
                    'Todo lo del Plan Pro',
                    'Hasta 100 servicios y 500 imágenes',
                ],
                'available_themes': ['themes/default', 'themes/servelec'],
                'max_services': 100,
                'max_images': 500,
                'max_storage_mb': 1000,
                'has_custom_domain': True,
                'has_analytics': True,
                'has_priority_support': True,
                'has_white_label': True,
                'is_active': True,
                'is_featured': False,
                'display_order': 3,
            },
        ]
        
        created_count = 0
        updated_count = 0
        
        for plan_data in plans_data:
            slug = plan_data['slug']
            
            if Plan.objects.filter(slug=slug).exists():
                if force:
                    Plan.objects.filter(slug=slug).update(**plan_data)
                    updated_count += 1
                    self.stdout.write(
                        self.style.WARNING(f'Plan actualizado: {plan_data["name"]}')
                    )
                else:
                    self.stdout.write(
                        self.style.NOTICE(f'Plan ya existe (omitido): {plan_data["name"]}')
                    )
            else:
                Plan.objects.create(**plan_data)
                created_count += 1
                self.stdout.write(
                    self.style.SUCCESS(f'Plan creado: {plan_data["name"]}')
                )
        
        self.stdout.write('')
        self.stdout.write(
            self.style.SUCCESS(
                f'Completado: {created_count} creados, {updated_count} actualizados'
            )
        )
        self.stdout.write('')
        self.stdout.write('Planes disponibles:')
        for plan in Plan.objects.filter(is_active=True).order_by('display_order'):
            featured = ' ⭐' if plan.is_featured else ''
            self.stdout.write(
                f'  - {plan.name}: ${plan.price:,.0f} CLP'
                f' | renovación cuotas ${plan.renewal_price_installments:,.0f}'
                f' | pago único ${plan.renewal_price_upfront:,.0f}{featured}'
            )

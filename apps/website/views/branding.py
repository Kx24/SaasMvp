import logging

from django.contrib import messages
from django.db.models import Count, Min, Q
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import timezone

from apps.accounts.decorators import tenant_permission_required
from apps.accounts.permissions import has_dashboard_permission
from apps.core.cloudinary_utils import release_cloudinary_file
from apps.core.template_resolver import render_tenant_template
from apps.tenants.fonts import FONT_CHOICES
from apps.tenants.forms import BrandingForm
from apps.tenants.models import ClientSettings
from apps.tenants.themes import hero_features

from ..forms import GalleryItemForm
from ..models import (
    ContactSubmission,
    DataSubjectRequest,
    GalleryItem,
    MediaAsset,
    Section,
    Service,
    exclude_blocked,
)
from ._shared import _image_upload_ok, picked_pool_image

logger = logging.getLogger(__name__)


# ============================================================
# DASHBOARD PRINCIPAL
# ============================================================

MAX_NEXT_STEPS = 3


def build_next_steps(user, client, unread_count):
    """"Qué sigue" de Inicio (DASH-01): hasta 3 pasos, filtrados por permiso del rol."""
    steps = []

    def can(action):
        return has_dashboard_permission(user, client, action)

    settings_obj = getattr(client, 'settings', None)
    if can('manage_branding') and not getattr(settings_obj, 'logo', None):
        steps.append({'text': 'Sube tu logo', 'url': reverse('dashboard_branding')})
    if can('edit_content') and not MediaAsset.objects.filter(client=client).exists():
        steps.append({'text': 'Sube tus primeras fotos', 'url': reverse('dashboard_media')})
    if can('view_contacts') and unread_count:
        noun = 'mensaje' if unread_count == 1 else 'mensajes'
        steps.append({
            'text': f'Tienes {unread_count} {noun} sin leer',
            'url': reverse('dashboard_contacts'),
        })
    if can('view_dashboard') and client.mode_under_construction:
        steps.append({'text': 'Tu sitio aún no es público', 'url': None})
    return steps[:MAX_NEXT_STEPS]

@tenant_permission_required('view_dashboard')
def dashboard(request):
    """
    Vista principal del dashboard.
    """
    client = request.client
    today = timezone.localdate()
    
    # Métricas
    visible_contacts = exclude_blocked(
        ContactSubmission.objects.filter(client=client, is_spam=False), client)
    contact_counts = visible_contacts.aggregate(
        total=Count('id'),
        today=Count('id', filter=Q(created_at__date=today)),
        unread=Count('id', filter=Q(status='new')),
    )
    unread_count = contact_counts['unread']
    # El menú (`dashboard_menu`) muestra este mismo número: no lo vuelve a consultar.
    request.unread_contacts = unread_count
    
    total_services = Service.objects.filter(client=client, is_active=True).count()
    total_sections = Section.objects.filter(client=client, is_active=True).count()
    
    # Contactos recientes (últimos 5)
    # (datos personales de terceros: solo para roles con `view_contacts`)
    if has_dashboard_permission(request.user, client, 'view_contacts'):
        recent_contacts = visible_contacts.order_by('-created_at', '-id')[:5]
    else:
        recent_contacts = []

    # Solicitudes de derechos abiertas (LEY-02): mismo permiso que los contactos
    open_data_requests = 0
    next_data_request_due = None
    if has_dashboard_permission(request.user, client, 'view_contacts'):
        open_requests = DataSubjectRequest.objects.filter(
            client=client, status__in=DataSubjectRequest.OPEN_STATUSES,
        ).aggregate(total=Count('id'), next_due=Min('due_at'))
        open_data_requests = open_requests['total']
        next_data_request_due = open_requests['next_due']

    context = {
        'next_steps': build_next_steps(request.user, client, unread_count),
        'open_data_requests': open_data_requests,
        'next_data_request_due': next_data_request_due,
        'client': client,
        'total_contacts': contact_counts['total'],
        'contacts_today': contact_counts['today'],
        'total_services': total_services,
        'total_sections': total_sections,
        'recent_contacts': recent_contacts,
    }
    
    # Dashboard usa template del tenant si existe
    return render_tenant_template(request, 'dashboard/index.html', context)

@tenant_permission_required('manage_branding')
def dashboard_branding(request):
    """
    Vista de personalización: colores, logo, info empresa, redes sociales, SEO.
    """
    client = request.client

    # Obtener o crear settings del cliente
    settings_obj, created = ClientSettings.objects.get_or_create(client=client)

    if request.method == 'POST':
        form = BrandingForm(request.POST, request.FILES, instance=settings_obj)
        if form.is_valid():
            form.save()
            messages.success(request, 'Cambios guardados correctamente')
            return redirect('dashboard_branding')
        else:
            messages.error(request, 'Revisa los campos con errores')
    else:
        form = BrandingForm(instance=settings_obj)

    context = {
        'client': client,
        'settings': settings_obj,
        'form': form,
        'font_choices': FONT_CHOICES,
    }
    return render(request, 'dashboard/branding.html', context)


@tenant_permission_required('edit_content')
def dashboard_portada(request):
    """
    Vista de Portada: imagen de fondo del hero default + toggle show_default_hero
    + gestión de imágenes hero del cliente.
    """
    client = request.client
    settings = client.settings

    hero_section, _ = Section.objects.get_or_create(
        client=client,
        section_type='hero',
        defaults={'title': '', 'subtitle': '', 'description': '', 'order': 0,
                  'slot_key': 'hero'}
    )

    hero_items = list(
        GalleryItem.objects.filter(
            client=client,
            section=hero_section,
        ).order_by('order', 'created_at')
    )

    hero_limit = settings.hero_images_limit
    hero_used = len(hero_items)

    if request.method == 'POST':
        action = request.POST.get('action')

        # ── Guardar imagen de fondo + toggle ──
        if action == 'save_hero_config':
            picked_background = picked_pool_image(request, 'background_media_id')
            # Toggle show_default_hero
            settings.show_default_hero = 'show_default_hero' in request.POST
            settings.save(update_fields=['show_default_hero'])

            # Imagen de fondo — manejo manual Cloudinary
            if 'background_image' in request.FILES and not _image_upload_ok(
                    request, request.FILES['background_image']):
                return redirect('dashboard_portada')
            if 'background_image' in request.FILES:
                try:
                    import cloudinary.uploader
                    old_background = (
                        str(hero_section.background_image) if hero_section.background_image else '')
                    result = cloudinary.uploader.upload(
                        request.FILES['background_image'],
                        folder=f"{client.slug}/sections",
                        resource_type='image',
                        transformation=[{
                            'width': 2000, 'crop': 'limit',
                            'fetch_format': 'auto', 'quality': 'auto',
                        }],
                    )
                    hero_section.background_image = result['public_id']
                    hero_section.background_media = None
                    hero_section.save(update_fields=['background_image', 'background_media'])
                    # Después de guardar: si un medio de Medios usa el archivo, se conserva.
                    release_cloudinary_file(old_background, exclude=(Section, hero_section.pk))
                except Exception as e:
                    logger.error(f"[Portada] Error subiendo background: {e}")
                    messages.error(request, 'Error al subir la imagen de fondo.')
                    return redirect('dashboard_portada')

            elif picked_background:
                old_background = (
                    str(hero_section.background_image) if hero_section.background_image else '')
                hero_section.background_media = picked_background
                hero_section.background_image = None
                hero_section.save(update_fields=['background_image', 'background_media'])
                release_cloudinary_file(old_background, exclude=(Section, hero_section.pk))

            messages.success(request, 'Configuración de portada guardada.')
            return redirect('dashboard_portada')

    context = {
        'client': client,
        'settings': settings,
        'hero_section': hero_section,
        'hero_features': hero_features(client),  # CONS-17
        'hero_items': hero_items,
        'hero_limit': hero_limit,
        'hero_at_limit': hero_used >= hero_limit,
        'hero_used': hero_used,
        'upload_form': GalleryItemForm(),
    }
    return render(request, 'dashboard/portada.html', context)

import logging

from django.contrib import messages
from django.shortcuts import redirect

from apps.accounts.decorators import tenant_permission_required
from apps.core.cloudinary_utils import release_cloudinary_file
from apps.core.template_resolver import render_tenant_template
from apps.core.tenant_objects import tenant_object_or_404
from apps.tenants.modules import limit_for
from apps.tenants.themes import hero_features

from ..forms import SectionForm
from ..models import Section
from ._shared import _image_upload_ok, dashboard_services, picked_pool_image

logger = logging.getLogger(__name__)

# ============================================================
# DASHBOARD - SECCIONES
# ============================================================

@tenant_permission_required('view_dashboard')
def dashboard_sections(request):
    """
    Lista de secciones editables (hero, about, contact) + servicios
    """
    sections = Section.objects.filter(
        client=request.client
    ).exclude(section_type='service').select_related(
        'image_media', 'background_media').order_by('order')
    
    services = dashboard_services(request.client)

    services_limit = limit_for(request.client, 'services')
    context = {
        'client': request.client,
        'sections': sections,
        'services': services,
        'services_used': len(services),
        'services_limit': services_limit,
        'services_at_limit': services_limit is not None and len(services) >= services_limit,
    }
    return render_tenant_template(request, 'dashboard/sections.html', context)


@tenant_permission_required('edit_content')
def edit_section_dashboard(request, section_id):
    """
    Editar una sección desde el dashboard
    """
    section = tenant_object_or_404(request, Section, id=section_id)

    if request.method == 'POST':
        form = SectionForm(request.POST, instance=section)
        if form.is_valid():
            picked_image = picked_pool_image(request, 'image_media_id')
            picked_background = picked_pool_image(request, 'background_media_id')
            section = form.save(commit=False)
            old_image = str(section.image) if section.image else ''
            old_background = str(section.background_image) if section.background_image else ''
            release_old = False

            # --- Eliminar imagen ---
            if request.POST.get('clear_image') and (section.image or section.image_media_id):
                section.image = None
                section.image_media = None
                release_old = True

            # --- Subir nueva imagen ---
            elif 'image' in request.FILES and _image_upload_ok(request, request.FILES['image']):
                try:
                    import cloudinary.uploader
                    uploaded_file = request.FILES['image']
                    folder = f"{request.client.slug}/sections"
                    result = cloudinary.uploader.upload(
                        uploaded_file,
                        folder=folder,
                        resource_type="image"
                    )
                    section.image = result['public_id']
                    section.image_media = None
                    release_old = bool(old_image)
                except Exception as e:
                    logger.error(f"[Section] Error subiendo imagen a Cloudinary: {e}")
                    messages.error(request, 'Error al subir la imagen. Los demás cambios sí fueron guardados.')

            # --- Elegir del pool (una sola fuente: se libera el campo viejo) ---
            elif picked_image:
                section.image_media = picked_image
                section.image = None
                release_old = bool(old_image)

            release_background = False
            if picked_background:
                section.background_media = picked_background
                section.background_image = None
                release_background = bool(old_background)

            section.save()
            # Después de guardar: si un medio de Medios usa el archivo, se conserva.
            if release_old:
                release_cloudinary_file(old_image, exclude=(Section, section.pk))
            if release_background:
                release_cloudinary_file(old_background, exclude=(Section, section.pk))
            messages.success(
                request,
                f'Sección "{section.get_section_type_display()}" actualizada correctamente'
            )
            return redirect('dashboard_sections')
    else:
        form = SectionForm(instance=section)

    context = {
        'client': request.client,
        'section': section,
        'form': form,
        'hero_features': hero_features(request.client),
    }
    return render_tenant_template(request, 'dashboard/edit_section.html', context)

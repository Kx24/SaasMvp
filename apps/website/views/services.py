import json
import logging

from django.contrib import messages
from django.db import transaction
from django.http import Http404, HttpResponseBadRequest, JsonResponse
from django.shortcuts import redirect
from django.views.decorators.http import require_POST

from apps.accounts.decorators import tenant_permission_required
from apps.core.cloudinary_utils import release_cloudinary_file
from apps.core.template_resolver import render_tenant_template
from apps.core.tenant_objects import tenant_object_or_404
from apps.tenants.modules import ModuleLimitReached, check_limit, is_enabled, limit_for

from ..forms import ServiceForm
from ..models import GalleryItem, Service
from ._shared import _image_upload_ok, dashboard_services, picked_pool_image

logger = logging.getLogger(__name__)

# ============================================================
# DASHBOARD - SERVICIOS
# ============================================================

@tenant_permission_required('edit_content')
def create_service_dashboard(request):
    """Crear servicio desde dashboard"""
    try:
        check_limit(request.client, 'services')
    except ModuleLimitReached as exc:
        messages.error(request, exc.message)
        return redirect('dashboard_sections')

    if request.method == 'POST':
        form = ServiceForm(request.POST)
        if form.is_valid():
            picked = picked_pool_image(request, 'image_media_id')
            service = form.save(commit=False)
            service.client = request.client

            # --- Subir imagen manualmente ---
            if 'image' in request.FILES and _image_upload_ok(request, request.FILES['image']):
                try:
                    import cloudinary.uploader
                    uploaded_file = request.FILES['image']
                    folder = f"{request.client.slug}/services"
                    result = cloudinary.uploader.upload(
                        uploaded_file,
                        folder=folder,
                        resource_type="image"
                    )
                    service.image = result['public_id']
                except Exception as e:
                    logger.error(f"[Service] Error subiendo imagen a Cloudinary: {e}")
                    messages.error(request, 'Error al subir la imagen. El servicio fue creado sin imagen.')
            elif picked:
                service.image_media = picked

            service.save()
            messages.success(request, f'Servicio "{service.name}" creado correctamente')
            return redirect('dashboard_sections')
    else:
        form = ServiceForm()

    context = {
        'client': request.client,
        'form': form,
    }
    return render_tenant_template(request, 'dashboard/edit_service.html', context)


@tenant_permission_required('edit_content')
def edit_service_dashboard(request, service_id):
    """Editar servicio desde dashboard"""
    service = tenant_object_or_404(request, Service, id=service_id)

    if request.method == 'POST':
        # Excluimos 'image' del form para manejarlo manualmente (evita bug con TemporaryUploadedFile en Cloudinary)
        form = ServiceForm(request.POST, instance=service)
        if form.is_valid():
            picked = picked_pool_image(request, 'image_media_id')
            service = form.save(commit=False)
            old_image = str(service.image) if service.image else ''
            release_old = False

            # --- Eliminar imagen ---
            if request.POST.get('clear_image') and (service.image or service.image_media_id):
                service.image = None
                service.image_media = None
                release_old = True

            # --- Subir nueva imagen ---
            elif 'image' in request.FILES and _image_upload_ok(request, request.FILES['image']):
                try:
                    import cloudinary.uploader
                    uploaded_file = request.FILES['image']
                    folder = f"{request.client.slug}/services"
                    result = cloudinary.uploader.upload(
                        uploaded_file,
                        folder=folder,
                        resource_type="image"
                    )
                    service.image = result['public_id']
                    service.image_media = None
                    release_old = bool(old_image)
                except Exception as e:
                    logger.error(f"[Service] Error subiendo imagen a Cloudinary: {e}")
                    messages.error(request, 'Error al subir la imagen. Los demás cambios sí fueron guardados.')

            # --- Elegir del pool (una sola fuente: se libera el campo viejo) ---
            elif picked:
                service.image_media = picked
                service.image = None
                release_old = bool(old_image)

            service.save()
            if release_old:
                release_cloudinary_file(old_image, exclude=(Service, service.pk))
            messages.success(request, f'Servicio "{service.name}" actualizado correctamente')
            return redirect('dashboard_sections')
    else:
        form = ServiceForm(instance=service)

    gallery_enabled = is_enabled(request.client, 'gallery')
    gallery_items = []
    gallery_limit = 0
    if gallery_enabled:
        gallery_items = list(
            GalleryItem.objects.filter(client=request.client, service=service)
            .order_by('order', 'created_at')
        )
        gallery_limit = limit_for(request.client, 'gallery')

    context = {
        'client': request.client,
        'service': service,
        'form': form,
        'gallery_enabled': gallery_enabled,
        'gallery_items': gallery_items,
        'gallery_limit': gallery_limit,
        'gallery_used': len(gallery_items),
        'gallery_at_limit': len(gallery_items) >= gallery_limit if gallery_enabled else False,
    }
    return render_tenant_template(request, 'dashboard/edit_service.html', context)


@tenant_permission_required('delete_content')
def delete_service_dashboard(request, service_id):
    """Eliminar servicio desde dashboard"""
    service = tenant_object_or_404(request, Service, id=service_id)
    
    if request.method == 'POST':
        name = service.name
        service.delete()
        messages.success(request, f'Servicio "{name}" eliminado')
        return redirect('dashboard_sections')
    
    context = {
        'client': request.client,
        'service': service,
    }
    return render_tenant_template(request, 'dashboard/service_confirm_delete.html', context)


def _is_htmx(request):
    return request.headers.get('HX-Request') == 'true'


def _service_list(request, notice):
    """La lista actualizada, para reemplazarla en la pantalla (DASH-03a).

    ``notice`` lo anuncia el lector de pantalla (js/dashboard/htmx_notice.js).
    """
    response = render_tenant_template(request, 'dashboard/partials/service_list.html', {
        'client': request.client,
        'services': dashboard_services(request.client),
    })
    response['HX-Trigger'] = json.dumps({'dash:done': notice})
    return response


@tenant_permission_required('edit_content')
@require_POST
def toggle_service(request, service_id):
    """Activar / desactivar un servicio"""
    service = tenant_object_or_404(request, Service, id=service_id)
    service.is_active = not service.is_active
    service.save(update_fields=['is_active'])

    if _is_htmx(request):
        return _service_list(
            request, f'{service.name}: {"visible" if service.is_active else "oculto"}')

    return JsonResponse({
        'success': True,
        'is_active': service.is_active,
        'message': f'Servicio {"activado" if service.is_active else "desactivado"}'
    })


@tenant_permission_required('edit_content')
@require_POST
def toggle_service_featured(request, service_id):
    """Destacar / quitar destacado de un servicio"""
    service = tenant_object_or_404(request, Service, id=service_id)
    service.is_featured = not service.is_featured
    service.save(update_fields=['is_featured'])

    if _is_htmx(request):
        return _service_list(
            request, f'{service.name}: {"destacado" if service.is_featured else "sin destacar"}')

    return JsonResponse({
        'success': True,
        'is_featured': service.is_featured,
        'message': f'Servicio {"destacado" if service.is_featured else "no destacado"}'
    })


def _move_service(request):
    """Sube o baja un servicio un lugar (``move`` = id, ``direction`` = up/down)."""
    step = {'up': -1, 'down': 1}.get(request.POST.get('direction'))
    raw_id = request.POST.get('move', '')
    if step is None or not raw_id.isdecimal():
        return HttpResponseBadRequest('Movimiento no válido.')

    with transaction.atomic():
        # Sin select_related: Postgres no permite FOR UPDATE sobre un LEFT JOIN.
        services = list(dashboard_services(request.client).select_related(None).select_for_update())
        index = next((i for i, s in enumerate(services) if s.pk == int(raw_id)), None)
        if index is None:
            raise Http404('Servicio no encontrado.')
        target = index + step
        if 0 <= target < len(services):
            services[index], services[target] = services[target], services[index]
            # Se renumera todo: puede haber servicios con el mismo orden.
            for position, service in enumerate(services, start=1):
                service.order = position * 10
            Service.objects.bulk_update(services, ['order'])
            index = target

    return _service_list(request, f'{services[index].name}: lugar {index + 1} de {len(services)}')


@tenant_permission_required('edit_content')
def reorder_services(request):
    """Reordenar servicios: un lugar arriba o abajo (htmx) o el orden completo (JSON)"""
    if request.method == 'POST' and _is_htmx(request):
        return _move_service(request)

    if request.method == 'POST':
        data = json.loads(request.body)
        order_data = data.get('order', [])

        for item in order_data:
            service = tenant_object_or_404(request, Service, id=item['id'])
            service.order = item['order']
            service.save(update_fields=['order'])

        return JsonResponse({
            'success': True,
            'message': 'Orden actualizado'
        })

    return JsonResponse({
        'success': False,
        'message': 'Método no permitido'
    })


# =============================================================================
# ALIAS PARA COMPATIBILIDAD CON urls.py
# =============================================================================
create_service = create_service_dashboard
toggle_service_active = toggle_service

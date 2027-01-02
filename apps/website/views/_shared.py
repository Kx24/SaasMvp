import logging

from django.contrib import messages

from apps.core.cloudinary_utils import validate_image_file
from apps.core.tenant_objects import tenant_object_or_404

logger = logging.getLogger(__name__)


def _image_upload_ok(request, uploaded_file) -> bool:
    """
    Valida una imagen subida desde el dashboard antes de enviarla a
    Cloudinary (SEC-11). Si no sirve, deja el motivo en messages y
    devuelve False; la vista decide qué hacer con el resto del formulario.
    """
    ok, error = validate_image_file(uploaded_file)
    if not ok:
        messages.error(request, f'No se subió la imagen: {error}')
    return ok


def dashboard_services(client):
    """Servicios del cliente en el orden de la lista del dashboard (visibles y ocultos)."""
    from ..models import Service

    return Service.objects.filter(client=client).select_related(
        'image_media').order_by('order', 'name', 'pk')


def picked_pool_image(request, field):
    """Imagen del pool elegida en el selector de medios (BOLT-91), o None.

    ``field`` es el nombre del input oculto (``image_media_id`` o
    ``background_media_id``). Solo imágenes activas del tenant; cualquier otra
    cosa (otro tenant, embed, inactiva, id inválido) da 404.
    """
    from django.http import Http404

    from ..models import MediaAsset

    raw = (request.POST.get(field) or '').strip()
    if not raw:
        return None
    if not raw.isdigit():
        raise Http404('Medio no válido.')
    return tenant_object_or_404(
        request, MediaAsset, id=int(raw), kind=MediaAsset.KIND_IMAGE, is_active=True)

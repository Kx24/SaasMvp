"""MOD-01 parte 1b: subida firmada a Cloudinary y alta de embeds (endpoints JSON).

El servidor fija carpeta y public_id, y no confía en el aviso del navegador:
consulta a Cloudinary antes de crear el ``MediaAsset``.
"""
import logging
import time
import uuid

import cloudinary
import cloudinary.api
import cloudinary.utils
from django.conf import settings
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.http import HttpResponseBadRequest, JsonResponse
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from apps.accounts.decorators import tenant_permission_required
from apps.core.cloudinary_utils import (
    delete_from_cloudinary,
    get_cloudinary_folder,
    media_usage_links_map,
    release_cloudinary_file,
    usage_labels,
)
from apps.core.rate_limit import RateLimiter
from apps.core.tenant_objects import tenant_object_or_404
from apps.tenants.modules import (
    ModuleLimitReached,
    check_limit,
    limit_for,
    module_required,
    usage_for,
)

from ..media import MediaAssetInUse, delete_media_asset, parse_video_url
from ..models import MediaAsset, Section, Service

logger = logging.getLogger(__name__)

ALLOWED_FORMATS = ('jpg', 'jpeg', 'png', 'webp', 'heic')
SIGNATURE_LIMIT = 30
SIGNATURE_PERIOD = 600
BATCH_MAX = 20


def _error(message, status):
    return JsonResponse({'error': message}, status=status)


def _limit_error(client):
    try:
        check_limit(client, 'media')
    except ModuleLimitReached as exc:
        return _error(exc.message, 403)
    return None


def _discard(public_id):
    try:
        delete_from_cloudinary(public_id)
    except Exception:
        logger.exception('No se pudo borrar %s de Cloudinary', public_id)


def _asset_payload(asset):
    return {
        'id': asset.id,
        'kind': asset.kind,
        'thumbnail_url': asset.thumbnail_url(),
    }


def _signed_params(client):
    """Un juego de parámetros firmados; carpeta y public_id los fija el servidor."""
    params = {
        'folder': get_cloudinary_folder(client.slug, 'media'),
        'public_id': uuid.uuid4().hex,
        'timestamp': int(time.time()),
        'allowed_formats': ','.join(ALLOWED_FORMATS),
    }
    config = cloudinary.config()
    signature = cloudinary.utils.api_sign_request(params, config.api_secret)
    return {
        'signature': signature,
        'timestamp': params['timestamp'],
        'api_key': config.api_key,
        'cloud_name': config.cloud_name,
        'folder': params['folder'],
        'public_id': params['public_id'],
        'allowed_formats': params['allowed_formats'],
        'upload_url': f'https://api.cloudinary.com/v1_1/{config.cloud_name}/image/upload',
    }


def _signature_throttled(request):
    limiter = RateLimiter(
        request, scope='media_sign', limit=SIGNATURE_LIMIT, period=SIGNATURE_PERIOD
    )
    if limiter.is_exceeded():
        return _error('Demasiados intentos. Espera unos minutos.', 429)
    limiter.increment()
    return None


@require_POST
@tenant_permission_required('edit_content')
@module_required('media')
def media_upload_signature(request):
    client = request.client
    throttled = _signature_throttled(request)
    if throttled:
        return throttled

    blocked = _limit_error(client)
    if blocked:
        return blocked

    return JsonResponse(_signed_params(client))


@require_POST
@tenant_permission_required('edit_content')
@module_required('media')
def media_upload_signature_batch(request):
    """Hasta ``BATCH_MAX`` firmas en un request; cada request suma 1 al limitador."""
    client = request.client
    throttled = _signature_throttled(request)
    if throttled:
        return throttled

    try:
        count = int(request.POST.get('count', ''))
    except ValueError:
        count = 0
    if not 1 <= count <= BATCH_MAX:
        return _error(f'La cantidad debe estar entre 1 y {BATCH_MAX}.', 400)

    blocked = _limit_error(client)
    if blocked:
        return blocked

    limit = limit_for(client, 'media')
    if limit is not None:
        count = min(count, max(limit - usage_for(client, 'media'), 0))
    return JsonResponse({'signatures': [_signed_params(client) for _ in range(count)]})


@require_POST
@tenant_permission_required('edit_content')
@module_required('media')
def media_upload_confirm(request):
    client = request.client
    public_id = (request.POST.get('public_id') or '').strip()
    folder = get_cloudinary_folder(client.slug, 'media')
    if not public_id.startswith(f'{folder}/') or '..' in public_id:
        return _error('Archivo no válido.', 400)

    existing = MediaAsset.objects.filter(
        client=client, kind=MediaAsset.KIND_IMAGE, image=public_id
    ).first()
    if existing:
        return JsonResponse(_asset_payload(existing), status=200)

    try:
        resource = cloudinary.api.resource(public_id)
    except Exception:
        return _error('No se encontró el archivo subido.', 400)

    max_mb = settings.MEDIA_MAX_IMAGE_MB
    size = resource.get('bytes') or 0
    fmt = (resource.get('format') or '').lower()
    if size > max_mb * 1024 * 1024:
        _discard(public_id)
        return _error(f'La imagen supera el máximo de {max_mb} MB.', 400)
    if fmt not in ALLOWED_FORMATS:
        _discard(public_id)
        return _error('Formato no permitido. Usa JPG, PNG, WebP o HEIC.', 400)

    blocked = _limit_error(client)
    if blocked:
        _discard(public_id)
        return blocked

    asset = MediaAsset.objects.create(
        client=client,
        kind=MediaAsset.KIND_IMAGE,
        image=public_id,
        bytes=size,
        width=resource.get('width'),
        height=resource.get('height'),
        format=fmt,
        uploaded_by=request.user,
    )
    return JsonResponse(_asset_payload(asset), status=201)


@require_POST
@tenant_permission_required('edit_content')
@module_required('media')
def media_embed_add(request):
    client = request.client
    try:
        provider, video_id = parse_video_url(request.POST.get('url'))
    except ValidationError as exc:
        return _error(' '.join(exc.messages), 400)

    def payload(asset):
        return {**_asset_payload(asset), 'embed_url': asset.embed_url()}

    existing = MediaAsset.objects.filter(
        client=client, kind=MediaAsset.KIND_EMBED, provider=provider, video_id=video_id
    ).first()
    if existing:
        return JsonResponse(payload(existing), status=200)

    embeds = MediaAsset.objects.filter(client=client, kind=MediaAsset.KIND_EMBED).count()
    if embeds >= settings.MEDIA_MAX_EMBEDS:
        return _error('Alcanzaste el máximo de videos embebidos.', 403)

    asset = MediaAsset.objects.create(
        client=client,
        kind=MediaAsset.KIND_EMBED,
        provider=provider,
        video_id=video_id,
        uploaded_by=request.user,
    )
    return JsonResponse(payload(asset), status=201)


# ============================================================
# MOD-01 parte 2a: pantalla "Medios" y borrado
# ============================================================

def _add_usages(client, assets):
    """Deja en cada medio ``usage_links`` y ``usages`` (rótulos), como los pide media_tile.html."""
    links = media_usage_links_map(client, [a.pk for a in assets])
    for asset in assets:
        asset.usage_links = links[asset.pk]
        asset.usages = usage_labels(asset.usage_links)


@tenant_permission_required('view_dashboard')
@module_required('media')
def dashboard_media(request):
    client = request.client
    used = usage_for(client, 'media')
    limit = limit_for(client, 'media')
    assets = list(
        MediaAsset.objects.filter(client=client, is_active=True).order_by('-created_at'))
    _add_usages(client, assets)
    return render(request, 'dashboard/media.html', {
        'media_assets': assets,
        'media_used': used,
        'media_limit': limit,
        'media_at_limit': limit is not None and used >= limit,
        # Cupo restante para el uploader; None = sin tope.
        'media_remaining': None if limit is None else max(limit - used, 0),
        'media_max_mb': settings.MEDIA_MAX_IMAGE_MB,
        'media_formats': ','.join(ALLOWED_FORMATS),
    })


@require_POST
@tenant_permission_required('delete_content')
@module_required('media')
def media_delete(request, asset_id):
    asset = tenant_object_or_404(request, MediaAsset, id=asset_id)
    try:
        delete_media_asset(asset)
    except MediaAssetInUse as exc:
        messages.error(
            request,
            f"No se puede borrar: se usa en {' · '.join(exc.usages)}. "
            'Quítala primero desde ahí.',
        )
        return redirect('dashboard_media')
    except Exception:
        logger.exception('No se pudo borrar %s de Cloudinary', asset.image)
        messages.error(request, 'No pudimos borrar el archivo. Inténtalo de nuevo.')
        return redirect('dashboard_media')
    messages.success(request, 'Medio borrado.')
    return redirect('dashboard_media')


# Lugar -> (modelo, referencia al pool, campo viejo). Los arma media_usage_links_map.
USAGE_PLACES = {
    'section-image': (Section, 'image_media', 'image'),
    'section-background': (Section, 'background_media', 'background_image'),
    'service-image': (Service, 'image_media', 'image'),
}


@require_POST
@tenant_permission_required('edit_content')
@module_required('media')
def media_usage_clear(request, asset_id):
    """Quita la foto de un lugar del sitio (DASH-11). Responde su ficha, para htmx.

    Si en ese lugar ya hay otra foto (pantalla vieja), no cambia nada.
    """
    asset = tenant_object_or_404(request, MediaAsset, id=asset_id)
    raw_id = request.POST.get('object', '')
    place = USAGE_PLACES.get(request.POST.get('place'))
    if place is None or not raw_id.isdecimal():
        return HttpResponseBadRequest('Lugar no válido.')

    model, media_field, old_field = place
    obj = model.objects.filter(
        client=request.client, pk=int(raw_id), **{media_field: asset}).first()
    if obj:
        old_file = str(getattr(obj, old_field) or '')
        setattr(obj, media_field, None)
        # El campo viejo también: sin la referencia al pool, el sitio mostraría ese.
        setattr(obj, old_field, None)
        obj.save(update_fields=[media_field, old_field])
        release_cloudinary_file(old_file, exclude=(model, obj.pk))

    _add_usages(request.client, [asset])
    return render(request, 'dashboard/partials/media_tile.html', {'asset': asset, 'reopen': True})


# ============================================================
# MOD-01 3b-3: datos del selector de medios (modal con la grilla del pool)
# ============================================================

POOL_PAGE_SIZE = 24


@tenant_permission_required('edit_content')
@module_required('media')
def media_pool(request):
    assets = MediaAsset.objects.filter(
        client=request.client, kind=MediaAsset.KIND_IMAGE, is_active=True
    ).order_by('-created_at', '-id')
    paginator = Paginator(assets, POOL_PAGE_SIZE)
    page = paginator.get_page(request.GET.get('page'))
    return JsonResponse({
        'results': [
            {'id': a.id, 'thumbnail_url': a.thumbnail_url(),
             'alt_text': a.alt_text, 'title': a.title}
            for a in page.object_list
        ],
        'has_next': page.has_next(),
        'page': page.number,
    })

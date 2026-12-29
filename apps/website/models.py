# =============================================================================
# apps/website/models.py
# =============================================================================
# CAMBIOS RESPECTO A LA VERSIÓN ANTERIOR:
#
#   - get_section_upload_path / get_service_upload_path ELIMINADOS.
#     Reemplazados por cloudinary_upload_path('resource_type') de cloudinary_utils.
#
#   - CloudinaryField ahora usa folder=cloudinary_upload_path('...') en lugar
#     de upload_to, lo que garantiza la estructura:
#     tenants/{tenant_slug}/{resource_type}/{filename}
#
#   - get_image_url() sin cambios de interfaz — sigue funcionando igual en templates.
#
# PARA AGREGAR NUEVOS MODELOS (Gallery, Catalog, etc.):
#   1. Definir el modelo con CloudinaryField usando cloudinary_upload_path('gallery')
#   2. Si tiene video Cloudinary: CloudinaryField('video', resource_type='video', folder=...)
#   3. Si tiene video externo (YouTube/Vimeo): URLField normal
#   4. No tocar cloudinary_utils.py ni cloudinary_tags.py — ya soportan los nuevos tipos.
#   + is_default:   marca la imagen seed provista al entregar el sitio.
#                   Siempre disponible como fallback — no depende de is_active.
#                   Protegida contra eliminación en la vista del dashboard.
#
# #DEUDA-02 (Fase 1): GalleryItem.gallery_type (enum fijo hero/gallery) se
#   reemplazó por FKs a Section/Service — el rol sale de a qué está linkeada
#   la imagen, no de un campo propio. Ver docstring de GalleryItem.
# =============================================================================

from datetime import timedelta

from cloudinary.models import CloudinaryField
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone
from django.utils.text import slugify

from apps.core.cloudinary_utils import cloudinary_upload_path
from apps.tenants.managers import TenantAwareManager

# =============================================================================
# SECTION MODEL
# =============================================================================

def _pool_or_field(media, field):
    """Valor a pasar a get_cloudinary_url: la imagen del asset del pool si es
    una imagen activa; si no, el campo viejo (o None)."""
    if (
        media is not None
        and media.is_active
        and media.kind == MediaAsset.KIND_IMAGE
        and media.image
    ):
        return media.image
    return field or None


def _thumbnail_url(source):
    """Miniatura cuadrada de las listas del dashboard (56 px en pantallas de alta densidad)."""
    if not source:
        return None
    from apps.core.cloudinary_utils import get_cloudinary_url
    return get_cloudinary_url(source, 'thumbnail', width=168, height=168)


class Section(models.Model):
    """
    Secciones de contenido editables del sitio.

    Cada cliente tiene un conjunto fijo de secciones predefinidas.
    No se crean secciones arbitrarias - solo se editan las existentes.

    Estructura en Cloudinary: tenants/{slug}/sections/
    """

    SECTION_TYPES = [
        ('hero',    'Hero / Banner Principal'),
        ('about',   'Sobre Nosotros'),
        ('service', 'Servicio Individual'),
        ('contact', 'Contacto'),
        ('gallery', 'Galería de Imágenes'), 
    ]

    # --- CORE ---
    client = models.ForeignKey(
        'tenants.Client',
        on_delete=models.CASCADE,
        related_name='sections'
    )

    section_type = models.CharField(
        max_length=50,
        choices=SECTION_TYPES,
        help_text="Tipo de sección (predefinido)"
    )

    # --- CONTENIDO ---
    title = models.CharField(max_length=200)
    subtitle = models.CharField(max_length=300, blank=True)
    description = models.TextField(blank=True)

    # --- MULTIMEDIA ---
    # Las imágenes se guardan en: tenants/{tenant_slug}/sections/
    image = CloudinaryField(
        'image',
        folder=cloudinary_upload_path('sections'),
        blank=True,
        null=True,
        help_text="Imagen de la sección → Cloudinary: tenants/{slug}/sections/"
    )

    background_image = CloudinaryField(
        'background_image',
        folder=cloudinary_upload_path('sections'),
        blank=True,
        null=True,
        help_text='Imagen de fondo del hero → Cloudinary: tenants/{slug}/sections/',
        )

    # MOD-01 parte 3a: referencia al pool; las lecturas siguen en los campos viejos.
    image_media = models.ForeignKey(
        'website.MediaAsset', on_delete=models.SET_NULL, null=True, blank=True,
        related_name='+', help_text='Medio del pool equivalente a image (MOD-01 3a).',
    )
    background_media = models.ForeignKey(
        'website.MediaAsset', on_delete=models.SET_NULL, null=True, blank=True,
        related_name='+', help_text='Medio del pool equivalente a background_image (MOD-01 3a).',
    )

    # --- CONFIGURACIÓN ---
    order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    SLOT_KEY_CHOICES = [
        ('hero',    'Hero / Portada'),
        ('gallery', 'Galería de imágenes'),
        ('profile', 'Perfil / Profesionales'),
        ('empty',   'Sin overlay'),
    ]

    slot_key = models.CharField(
        max_length=50,
        choices=SLOT_KEY_CHOICES,
        default='empty',
        help_text='Define qué slot de contenido se renderiza sobre las imágenes.',
    )

    # --- METADATA ---
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    # --- MANAGER ---
    objects = TenantAwareManager()

    class Meta:
        unique_together = [['client', 'section_type']]
        ordering = ['order', 'section_type']
        verbose_name = 'Sección'
        verbose_name_plural = 'Secciones'
        indexes = [
            models.Index(fields=['client', 'section_type']),
            models.Index(fields=['client', 'is_active']),
        ]

    def __str__(self):
        return f"{self.client.name} - {self.get_section_type_display()}"

    def save(self, *args, **kwargs):
        if not self.order:
            from django.db.models import Max
            max_order = Section.objects.filter(client=self.client).aggregate(
                Max('order')
            )['order__max']
            self.order = (max_order or 0) + 10
        super().save(*args, **kwargs)

    def has_image(self):
        return bool(_pool_or_field(self.image_media, self.image))

    def has_background_image(self):
        return bool(_pool_or_field(self.background_media, self.background_image))

    def get_image_url(self, preset='hero'):
        """
        URL de la imagen con preset: primero el pool (image_media), luego el
        campo viejo, y si no hay ninguno, un placeholder.
        """
        source = _pool_or_field(self.image_media, self.image)
        if not source:
            return '/static/img/placeholder-section.jpg'
        from apps.core.cloudinary_utils import get_cloudinary_url
        return get_cloudinary_url(source, preset)

    def get_about_image_url(self):
        """Atajo para templates (no pueden pasar argumentos): preset 'about'."""
        return self.get_image_url('about')

    def get_thumbnail_url(self):
        """Miniatura para el dashboard: imagen de la sección o, si no tiene, su fondo. None sin foto."""
        return _thumbnail_url(
            _pool_or_field(self.image_media, self.image)
            or _pool_or_field(self.background_media, self.background_image))

    def get_background_image_url(self, preset='hero'):
        source = _pool_or_field(self.background_media, self.background_image)
        if not source:
            return None
        from apps.core.cloudinary_utils import get_cloudinary_url
        return get_cloudinary_url(source, preset)


# =============================================================================
# SERVICE MODEL
# =============================================================================

class Service(models.Model):
    """
    Servicios ofrecidos por el cliente.

    Estructura en Cloudinary: tenants/{slug}/services/
    """

    # --- CORE ---
    client = models.ForeignKey(
        'tenants.Client',
        on_delete=models.CASCADE,
        related_name='services'
    )

    # --- CONTENIDO ---
    name = models.CharField(max_length=200)

    slug = models.SlugField(
        max_length=250,
        blank=True,
        help_text="URL amigable (se genera automáticamente)"
    )

    description = models.TextField(help_text="Descripción breve del servicio")

    full_description = models.TextField(
        blank=True,
        default='',
        help_text="Descripción completa del servicio"
    )

    icon = models.CharField(
        max_length=50,
        blank=True,
        default='⚡',
        help_text="Emoji o clase de icono (ej: 'fa-bolt')"
    )

    # --- MULTIMEDIA ---
    # Las imágenes se guardan en: tenants/{tenant_slug}/services/
    image = CloudinaryField(
        'image',
        folder=cloudinary_upload_path('services'),
        blank=True,
        null=True,
        help_text="Imagen del servicio → Cloudinary: tenants/{slug}/services/"
    )

    # MOD-01 parte 3a: referencia al pool; las lecturas siguen en el campo viejo.
    image_media = models.ForeignKey(
        'website.MediaAsset', on_delete=models.SET_NULL, null=True, blank=True,
        related_name='+', help_text='Medio del pool equivalente a image (MOD-01 3a).',
    )

    # --- PRICING ---
    price_text = models.CharField(
        max_length=100,
        blank=True,
        help_text="Ej: 'Desde $50.000' o 'Consultar precio'"
    )

    # --- CONFIGURACIÓN ---
    order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)
    is_featured = models.BooleanField(default=False)

    # --- METADATA ---
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    # --- MANAGER ---
    objects = TenantAwareManager()

    class Meta:
        unique_together = [['client', 'slug']]
        ordering = ['order', 'name']
        verbose_name = 'Servicio'
        verbose_name_plural = 'Servicios'
        indexes = [
            models.Index(fields=['client', 'slug']),
            # (client, is_active, order) reemplaza a (client, is_active):
            # el prefijo (client, is_active) sigue sirviendo cualquier
            # query que no use 'order', y esta versión además cubre el
            # .order_by('order') de home() sin un sort aparte (#MED-03).
            models.Index(fields=['client', 'is_active', 'order']),
            models.Index(fields=['client', 'is_featured']),
        ]

    def __str__(self):
        return f"{self.client.name} - {self.name}"

    def save(self, *args, **kwargs):
        if not self.slug:
            base_slug = slugify(self.name)
            slug = base_slug
            counter = 1
            while Service.objects.filter(
                client=self.client, slug=slug
            ).exclude(pk=self.pk).exists():
                slug = f"{base_slug}-{counter}"
                counter += 1
            self.slug = slug

        if not self.order:
            from django.db.models import Max
            max_order = Service.objects.filter(client=self.client).aggregate(
                Max('order')
            )['order__max']
            self.order = (max_order or 0) + 10

        super().save(*args, **kwargs)

    def has_image(self):
        return bool(_pool_or_field(self.image_media, self.image))

    def get_image_url(self, preset='service_card'):
        """
        URL de la imagen con preset: pool (image_media) → campo viejo → placeholder.

        Presets recomendados: 'service_card', 'service_detail', 'thumbnail'
        """
        source = _pool_or_field(self.image_media, self.image)
        if not source:
            return '/static/img/placeholder-service.jpg'
        from apps.core.cloudinary_utils import get_cloudinary_url
        return get_cloudinary_url(source, preset)

    def get_thumbnail_url(self):
        """Miniatura para el dashboard, o None si no tiene foto."""
        return _thumbnail_url(_pool_or_field(self.image_media, self.image))


# =============================================================================
# INSTRUCCIONES DE INTEGRACIÓN:
#
#   Reemplaza SOLO la clase ContactSubmission en tu models.py actual.
#   Los modelos Section, Service y el bloque de ejemplos NO cambian.
#
# CAMBIOS:
#   + form_source:  choices controlados (hero/footer/page/modal)
#   + is_spam:      bool, marcado por honeypot — no elimina, oculta
#   + subject:      ya existía, ahora lo genera el form automáticamente
#   + mark_as_spam: ya existía, ahora también setea is_spam=True
#   + Índice nuevo: (client, is_spam) para queries del dashboard
# =============================================================================
 
 
class ContactSubmission(models.Model):
    """
    Mensajes de contacto recibidos del formulario del sitio.
 
    form_source identifica desde qué sección llegó el mensaje.
    is_spam es seteado por el honeypot del form — el registro se conserva
    para auditoría pero no aparece en el dashboard normal.
    """
 
    STATUS_CHOICES = [
        ('new',     'Nuevo'),
        ('read',    'Leído'),
        ('replied', 'Respondido'),
        ('spam',    'Spam'),
    ]
 
    FORM_SOURCE_CHOICES = [
        ('hero',   'Hero / Banner principal'),
        ('footer', 'Footer del sitio'),
        ('page',   'Página de contacto'),
        ('modal',  'Modal emergente'),
    ]
 
    client = models.ForeignKey(
        'tenants.Client',
        on_delete=models.CASCADE,
        related_name='contact_submissions'
    )
 
    # --- DATOS DEL USUARIO ---
    name    = models.CharField(max_length=200)
    email   = models.EmailField()
    phone   = models.CharField(max_length=50, blank=True)
    company = models.CharField(max_length=200, blank=True)
    subject = models.CharField(max_length=300, blank=True)
    message = models.TextField()
 
    # --- ESTADO Y ORIGEN ---
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='new'
    )
 
    # Campo legacy — conservado para compatibilidad
    source = models.CharField(max_length=50, default='website')
 
    # Nuevo: origen específico dentro del sitio
    form_source = models.CharField(
        max_length=20,
        choices=FORM_SOURCE_CHOICES,
        default='page',
        help_text='Sección del sitio desde donde se envió el formulario'
    )
 
    # Nuevo: marcado por honeypot
    is_spam = models.BooleanField(
        default=False,
        help_text='Marcado como spam por el honeypot. Conservado para auditoría.'
    )
 
    # --- METADATA TÉCNICA ---
    ip_address = models.GenericIPAddressField(blank=True, null=True)
    # Prueba del consentimiento (Ley 21.719, art. 12) — LEY-01
    consent_at = models.DateTimeField(null=True, blank=True)
    consent_policy_version = models.CharField(max_length=20, blank=True)
 
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
 
    objects = TenantAwareManager()
 
    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Mensaje de Contacto'
        verbose_name_plural = 'Mensajes de Contacto'
        indexes = [
            models.Index(fields=['client', 'status']),
            models.Index(fields=['client', '-created_at']),
            models.Index(fields=['client', 'is_spam']),   # nuevo
        ]
 
    def __str__(self):
        return f"{self.name} - {self.created_at.strftime('%d/%m/%Y')}"
 
    @property
    def is_unread(self):
        return self.status == 'new'

    def mark_as_read(self):
        self.status = 'read'
        self.save(update_fields=['status', 'updated_at'])
 
    def mark_as_replied(self):
        self.status = 'replied'
        self.save(update_fields=['status', 'updated_at'])
 
    def mark_as_spam(self):
        """Marca como spam manual desde el dashboard."""
        self.status = 'spam'
        self.is_spam = True
        self.save(update_fields=['status', 'is_spam', 'updated_at'])

# =============================================================================
# EJEMPLO: MODELOS FUTUROS
# Copiar este bloque como base para nuevas secciones.
# =============================================================================

# class CatalogItem(models.Model):
#     """
#     Ítem de catálogo de productos.
#     Estructura en Cloudinary: tenants/{slug}/catalog/
#     """
#     client      = models.ForeignKey('tenants.Client', on_delete=models.CASCADE, related_name='catalog')
#     name        = models.CharField(max_length=200)
#     description = models.TextField(blank=True)
#     price_text  = models.CharField(max_length=100, blank=True)
#     order       = models.PositiveIntegerField(default=0)
#
#     image = CloudinaryField(
#         'image',
#         folder=cloudinary_upload_path('catalog'),
#         blank=True, null=True,
#     )
#
#     objects = TenantAwareManager()
#
#     def get_image_url(self, preset='catalog_card'):
#         if not self.image:
#             return '/static/img/placeholder.jpg'
#         from apps.core.cloudinary_utils import get_cloudinary_url
#         return get_cloudinary_url(self.image, preset)
#
#     class Meta:
#         ordering = ['order', 'name']
#         verbose_name = 'Producto de Catálogo'


class GalleryItem(models.Model):
    """
    Ítem de imagen del pool único del tenant (#DEUDA-02).

    El "rol" de una imagen ya no es un enum propio (gallery_type, retirado):
    sale de a qué está linkeada.
      - section    → el rol es section.section_type (hero, gallery, o
                     cualquier otro SECTION_TYPES futuro, sin tocar este
                     modelo de nuevo).
      - service    → foto de la galería de ese Service (capacidad nueva:
                     antes Service.image era un único CloudinaryField).
    Exactamente uno de los dos debe estar seteado (ver clean()) — nunca
    ambos, nunca ninguno.

    is_default=True marca la imagen seed entregada al provisionar el sitio.
    Esta imagen siempre está disponible como fallback del hero,
    independientemente de is_active. El cliente puede ocultarla
    (is_active=False) pero no eliminarla desde el dashboard.

    Los límites de imágenes por tipo se controlan desde:
      ClientSettings.hero_images_limit    (default: 3)
      ClientSettings.gallery_images_limit (default: 20, también aplica a
                                            galerías de Service)

    Estructura en Cloudinary: tenants/{slug}/gallery/

    Uso en template — portada:
        {% get_hero_images as hero_items %}
        Hero slideshow con hero_items, fallback al default si está vacío.

    Uso en template — galería:
        {% get_gallery as gallery_items %}
        {% include 'components/hero_gallery.html' with items=gallery_items mode="gallery" layout="grid" %}
    """

    # --- CORE ---
    client = models.ForeignKey(
        'tenants.Client',
        on_delete=models.CASCADE,
        related_name='gallery',
        verbose_name='Cliente',
    )

    # --- DUEÑO (exactamente uno, ver clean()) ---
    section = models.ForeignKey(
        'Section',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='gallery_items',
        verbose_name='Sección',
        help_text='El rol de la imagen (portada, galería, etc.) sale del section_type de esta sección.',
    )

    service = models.ForeignKey(
        'Service',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='gallery_items',
        verbose_name='Servicio',
        help_text='Foto de la galería de este servicio.',
    )

    is_default = models.BooleanField(
        default=False,
        verbose_name='Imagen por defecto',
        help_text='Imagen seed entregada al provisionar el sitio. '
                  'Siempre disponible como fallback. No eliminable desde el dashboard.',
    )
 
    # --- CONTENIDO ---
    title = models.CharField(
        max_length=200,
        blank=True,
        verbose_name='Título',
        help_text='Título opcional visible en la galería o sobre la imagen.',
    )
 
    caption = models.TextField(
        blank=True,
        verbose_name='Descripción',
        help_text='Descripción breve visible bajo la imagen o en overlay.',
    )
 
    # --- MULTIMEDIA ---
    image = CloudinaryField(
        'Imagen',
        folder=cloudinary_upload_path('gallery'),
        blank=False,
        null=False,
        help_text='Imagen → Cloudinary: tenants/{slug}/gallery/',
    )

    # MOD-01 parte 3a: referencia al pool; las lecturas siguen en image.
    media = models.ForeignKey(
        'website.MediaAsset', on_delete=models.SET_NULL, null=True, blank=True,
        related_name='+', help_text='Medio del pool equivalente a image (MOD-01 3a).',
    )


    # --- CONFIGURACIÓN ---
    cta_text = models.CharField(
        max_length=100,
        blank=True,
        verbose_name='Texto del botón',
        help_text='Ej: "Solicitar cotización", "Ver servicios". Solo aplica en portada.',
        )

    cta_url = models.CharField(
        max_length=200,
        blank=True,
        verbose_name='URL del botón',
        help_text='Ancla interna: "#contacto". URL relativa: "/servicios/". '
                'URL externa: "https://...". Vacío = botón no se renderiza.',
    )

    order = models.PositiveIntegerField(
        default=0,
        verbose_name='Orden',
        help_text='Menor número aparece primero.',
    )
 
    is_active = models.BooleanField(
        default=True,
        verbose_name='Activa',
        help_text='Desactiva para ocultar esta imagen sin eliminarla.',
    )
 
    # --- METADATA ---
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Creado')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Actualizado')
 
    # --- MANAGER ---
    objects = TenantAwareManager()
 
    class Meta:
        ordering = ['section', 'service', 'order', 'created_at']
        verbose_name = 'Imagen'
        verbose_name_plural = 'Imágenes del sitio'
        indexes = [
            models.Index(fields=['client', 'section', 'is_active']),
            models.Index(fields=['client', 'service', 'is_active']),
            models.Index(fields=['client', 'is_default']),
        ]

    @property
    def role(self):
        """Rol de la imagen, derivado del dueño (reemplaza el gallery_type viejo)."""
        if self.section_id:
            return self.section.section_type
        if self.service_id:
            return 'service'
        return 'sin_dueño'

    def clean(self):
        super().clean()
        if bool(self.section_id) == bool(self.service_id):
            raise ValidationError(
                'Debe estar linkeada a exactamente una Section o un Service (no ambos, no ninguno).'
            )
        if self.section_id and self.section.client_id != self.client_id:
            raise ValidationError('La Section pertenece a otro cliente.')
        if self.service_id and self.service.client_id != self.client_id:
            raise ValidationError('El Service pertenece a otro cliente.')

    def __str__(self):
        label = self.title if self.title else f'Imagen #{self.pk}'
        default_tag = ' [default]' if self.is_default else ''
        return f"{self.client.name} — {self.role} — {label}{default_tag}"

    def save(self, *args, **kwargs):
        self.full_clean()
        # Auto-asignar order al final dentro del mismo dueño si no se especifica
        if not self.order:
            from django.db.models import Max
            owner_filter = {'client': self.client}
            if self.section_id:
                owner_filter['section_id'] = self.section_id
            else:
                owner_filter['service_id'] = self.service_id
            max_order = GalleryItem.objects.filter(**owner_filter).aggregate(Max('order'))['order__max']
            self.order = (max_order or 0) + 10
        super().save(*args, **kwargs)
 
    def get_image_url(self, preset='gallery_card'):
        """
        Retorna URL de imagen con transformaciones Cloudinary aplicadas.
 
        Args:
            preset: 'gallery_card'  → 800×600, fill, auto quality  (grillas)
                    'gallery_full'  → 1920×1080, limit, auto quality (hero/lightbox)
                    'thumbnail'     → tamaño reducido (dashboard, previews)
 
        Returns:
            URL transformada de Cloudinary o placeholder estático
        """
        if not self.image:
            return '/static/img/placeholder-gallery.jpg'
        from apps.core.cloudinary_utils import get_cloudinary_url
        return get_cloudinary_url(self.image, preset)

# =============================================================================
# SOLICITUDES DE DERECHOS DEL TITULAR (LEY-02, Ley 21.719 art. 4 a 11)
# =============================================================================

class DataSubjectRequest(models.Model):
    """
    Solicitud de un titular para ejercer sus derechos sobre datos personales.

    El responsable debe poder demostrar qué se pidió y qué se respondió, y
    responder dentro de 30 días corridos (`due_at`). No guarda user-agent.
    La identidad del solicitante NO se verifica en el formulario: la respuesta
    va al correo indicado.
    """

    RESPONSE_DAYS = 30

    TYPE_CHOICES = [
        ('access',        'Acceso'),
        ('rectification', 'Rectificación'),
        ('erasure',       'Supresión'),
        ('objection',     'Oposición'),
        ('portability',   'Portabilidad'),
        ('blocking',      'Bloqueo temporal'),
    ]
    STATUS_CHOICES = [
        ('received',    'Recibida'),
        ('in_progress', 'En curso'),
        ('resolved',    'Resuelta'),
        ('rejected',    'Rechazada'),
    ]
    OPEN_STATUSES = ('received', 'in_progress')
    CLOSED_STATUSES = ('resolved', 'rejected')

    client = models.ForeignKey(
        'tenants.Client',
        on_delete=models.CASCADE,
        related_name='data_subject_requests',
    )
    request_type = models.CharField(max_length=20, choices=TYPE_CHOICES)
    name = models.CharField(max_length=200)
    email = models.EmailField()
    detail = models.TextField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='received')
    received_at = models.DateTimeField(auto_now_add=True)
    due_at = models.DateTimeField(blank=True, null=True, editable=False)
    resolved_at = models.DateTimeField(blank=True, null=True)
    response_notes = models.TextField(
        blank=True,
        help_text='Qué se respondió. Obligatorio al resolver o rechazar.',
    )
    ip_address = models.GenericIPAddressField(blank=True, null=True)

    objects = TenantAwareManager()

    class Meta:
        ordering = ['due_at']
        verbose_name = 'Solicitud de datos personales'
        verbose_name_plural = 'Solicitudes de datos personales'
        indexes = [
            models.Index(fields=['client', 'status']),
        ]

    def __str__(self):
        return f"{self.get_request_type_display()} - {self.email}"

    def clean(self):
        super().clean()
        if self.status in self.CLOSED_STATUSES and not (self.response_notes or '').strip():
            raise ValidationError({
                'response_notes': 'Indica qué se respondió para resolver o rechazar la solicitud.',
            })

    def save(self, *args, **kwargs):
        if self.due_at is None:
            self.due_at = (self.received_at or timezone.now()) + timedelta(days=self.RESPONSE_DAYS)
        if self.status in self.CLOSED_STATUSES and self.resolved_at is None:
            self.resolved_at = timezone.now()
        update_fields = kwargs.get('update_fields')
        if update_fields is not None:
            kwargs['update_fields'] = set(update_fields) | {'due_at', 'resolved_at'}
        super().save(*args, **kwargs)

    @property
    def is_open(self):
        return self.status in self.OPEN_STATUSES

    @property
    def days_left(self):
        """Días enteros hasta `due_at` (negativo si ya venció)."""
        if self.due_at is None:
            return None
        return (self.due_at - timezone.now()).days


class BlockedSubject(models.Model):
    """
    Bloqueo temporal de los datos de una persona (Ley 21.719, art. 8 ter).

    Mientras exista, los ContactSubmission de ese correo se ocultan del
    dashboard, el digest y los contadores, y no se purgan.
    """

    client = models.ForeignKey(
        'tenants.Client',
        on_delete=models.CASCADE,
        related_name='blocked_subjects',
    )
    email = models.EmailField()
    blocked_at = models.DateTimeField(auto_now_add=True)
    reason = models.CharField(max_length=300, blank=True)

    objects = TenantAwareManager()

    class Meta:
        verbose_name = 'Titular bloqueado'
        verbose_name_plural = 'Titulares bloqueados'
        constraints = [
            models.UniqueConstraint(fields=['client', 'email'], name='uniq_blocked_subject_client_email'),
        ]

    def save(self, *args, **kwargs):
        self.email = (self.email or '').strip().lower()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.email} (bloqueado)"


def exclude_blocked(queryset, client):
    """Quita de un queryset de ContactSubmission los de correos bloqueados en `client`."""
    from django.db.models.functions import Lower

    blocked = list(BlockedSubject.objects.filter(client=client).values_list('email', flat=True))
    if not blocked:
        return queryset
    return queryset.annotate(_email_lc=Lower('email')).exclude(_email_lc__in=blocked)



# =============================================================================
# MEDIA ASSET (MOD-01 parte 1a): biblioteca de medios del tenant
# =============================================================================

class MediaAsset(models.Model):
    """Imagen (Cloudinary) o embed de video (YouTube/Vimeo) de la biblioteca del tenant.

    Sin dueño: en la parte 3 de MOD-01 GalleryItem, Section y Service apuntarán aquí.
    Del embed se guarda solo el ID, nunca la URL ni el HTML pegado.
    """

    KIND_IMAGE = 'image'
    KIND_EMBED = 'embed'
    KIND_CHOICES = [(KIND_IMAGE, 'Imagen'), (KIND_EMBED, 'Video embebido')]
    PROVIDER_CHOICES = [('youtube', 'YouTube'), ('vimeo', 'Vimeo')]

    client = models.ForeignKey(
        'tenants.Client', on_delete=models.CASCADE, related_name='media'
    )
    kind = models.CharField(max_length=10, choices=KIND_CHOICES)
    image = CloudinaryField(
        'image', folder=cloudinary_upload_path('media'), blank=True, null=True
    )
    provider = models.CharField(max_length=10, choices=PROVIDER_CHOICES, blank=True)
    video_id = models.CharField(max_length=20, blank=True)

    title = models.CharField(max_length=200, blank=True)
    alt_text = models.CharField(max_length=300, blank=True)
    bytes = models.PositiveIntegerField(null=True, blank=True)
    width = models.PositiveIntegerField(null=True, blank=True)
    height = models.PositiveIntegerField(null=True, blank=True)
    format = models.CharField(max_length=20, blank=True)
    uploaded_by = models.ForeignKey(
        'auth.User', on_delete=models.SET_NULL, null=True, blank=True,
        related_name='+',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    is_active = models.BooleanField(default=True)
    # Creado al migrar imágenes que el sitio ya usaba (MOD-01 3a): no cuenta en el cupo.
    legacy_import = models.BooleanField(default=False)

    objects = TenantAwareManager()

    class Meta:
        verbose_name = 'Medio'
        verbose_name_plural = 'Medios'
        ordering = ['-created_at']
        indexes = [
            models.Index(
                fields=['client', 'kind', 'created_at'], name='media_client_kind_idx'
            ),
        ]

    def __str__(self):
        return self.title or f'{self.kind} #{self.pk}'

    def clean(self):
        if self.kind == self.KIND_IMAGE:
            if not self.image:
                raise ValidationError({'image': 'Una imagen requiere el archivo.'})
            if self.provider or self.video_id:
                raise ValidationError('Una imagen no lleva proveedor ni ID de video.')
        elif self.kind == self.KIND_EMBED:
            if not self.provider or not self.video_id:
                raise ValidationError('Un video embebido requiere proveedor e ID.')
            if self.image:
                raise ValidationError('Un video embebido no lleva imagen.')
        else:
            raise ValidationError({'kind': 'Tipo de medio inválido.'})

    def embed_url(self):
        if self.kind != self.KIND_EMBED:
            return None
        if self.provider == 'youtube':
            return f'https://www.youtube-nocookie.com/embed/{self.video_id}'
        if self.provider == 'vimeo':
            return f'https://player.vimeo.com/video/{self.video_id}?dnt=1'
        return None

    def thumbnail_url(self):
        if self.kind == self.KIND_EMBED:
            if self.provider == 'youtube':
                return f'https://img.youtube.com/vi/{self.video_id}/hqdefault.jpg'
            return None
        if not self.image:
            return None
        from apps.core.cloudinary_utils import get_cloudinary_url

        return get_cloudinary_url(self.image, 'thumbnail')

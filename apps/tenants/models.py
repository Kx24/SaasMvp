"""
Modelos para el sistema Multi-Tenant con soporte Multi-Dominio.

Arquitectura:
- Client: El tenant/cliente principal
- Domain: Múltiples dominios por cliente (subdominios + custom domains)
- ClientSettings: Configuración de branding, SEO, etc.
- ClientEmailSettings: Configuración de email por tenant
- FormConfig: Configuración de formulario de contacto por tenant
"""
from cloudinary.models import CloudinaryField
from django.db import models
from django.utils.text import slugify

from apps.core.fields import EncryptedTextField

from .fonts import FONT_CHOICES


# ==============================================================================
class Client(models.Model):
    # ... (Campos de identificación y empresa se mantienen igual) ...
    name = models.CharField(
        max_length=100,
        help_text="Nombre interno del cliente (ej: 'Servelec Ingeniería')"
    )
    
    slug = models.SlugField(
        max_length=100,
        unique=True,
        help_text="Identificador único (ej: 'servelec-ingenieria')"
    )
    
    company_name = models.CharField(
        max_length=200,
        blank=True,
        help_text="Nombre legal/comercial de la empresa"
    )
    
    contact_email = models.EmailField(blank=True, help_text="Email principal")
    contact_phone = models.CharField(max_length=20, blank=True, help_text="Teléfono")
    
    # ==================== NIVEL 3: TEMAS Y PLANES ====================
    
    # Estas opciones deben coincidir con las carpetas en templates/themes/
    # #DEUDA-03: 'themes/industrial' se retiro (no tenia carpeta real, ver
    # apps/tenants/tests_theme_consistency.py); 'servelec' se unifico bajo
    # templates/themes/ junto al resto.
    THEME_CHOICES = [
        ('themes/default',  'Tema Base (Servicios Profesionales)'),
        ('themes/servelec', 'Electricidad (Servelec)'),
        ('themes/andesscale', 'Plataforma (AndesScale)'),
    ]

    template = models.CharField(
        max_length=50,
        choices=THEME_CHOICES,
        default='themes/default',
        help_text="Carpeta del tema visual a utilizar"
    )

    # Plan contratado (BIZ-04). Los cupos salen del plan; max_images/max_services
    # en Client son overrides opcionales (ver effective_max_*).
    plan = models.ForeignKey(
        'orders.Plan',
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='clients',
        help_text="Plan contratado por el cliente"
    )

    # ==================== ESTADO Y BILLING ====================
    is_active = models.BooleanField(default=True)
    mode_under_construction = models.BooleanField(
        default=False,
        help_text="Si está activo, sirve la página temporal 'En construcción' en lugar del sitio."
    )
    setup_completed = models.BooleanField(default=False)
    setup_fee_paid = models.BooleanField(default=False)
    custom_renewal_fee = models.DecimalField(
        max_digits=10, decimal_places=2, null=True, blank=True, default=None,
        help_text="Renovación pactada con el cliente. Vacío = usa el valor del plan",
    )
    last_payment_date = models.DateField(null=True, blank=True)
    next_payment_due = models.DateField(null=True, blank=True)
    
    # ==================== LÍMITES ====================
    # Overrides opcionales; vacío = usa el valor del plan.
    max_images = models.IntegerField(
        null=True, blank=True, default=None,
        help_text="Vacío = usa el valor del plan",
    )
    max_services = models.IntegerField(
        null=True, blank=True, default=None,
        help_text="Vacío = usa el valor del plan",
    )
    
    # ==================== METADATA ====================
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    notes = models.TextField(blank=True)
    
    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Cliente'
        verbose_name_plural = 'Clientes'
    
    def __str__(self):
        return f"{self.name} ({self.slug})"

    DEFAULT_MAX_IMAGES = 100
    DEFAULT_MAX_SERVICES = 20

    def effective_max_images(self):
        """Override del cliente -> cupo del plan -> constante."""
        if self.max_images is not None:
            return self.max_images
        if self.plan_id:
            return self.plan.max_images
        return self.DEFAULT_MAX_IMAGES

    def effective_max_services(self):
        """Override del cliente -> cupo del plan -> constante."""
        if self.max_services is not None:
            return self.max_services
        if self.plan_id:
            return self.plan.max_services
        return self.DEFAULT_MAX_SERVICES
    
    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        if not self.company_name:
            self.company_name = self.name
        super().save(*args, **kwargs)

   
    @property
    def primary_domain(self):
        """Retorna el dominio primario del cliente"""
        domain = self.domains.filter(is_primary=True, is_active=True).first()
        if not domain:
            domain = self.domains.filter(is_active=True).first()
        return domain
    
    @property
    def all_domains(self):
        """Lista de todos los dominios activos"""
        return list(self.domains.filter(is_active=True).values_list('domain', flat=True))
    
    def get_absolute_url(self):
        """URL del sitio del cliente"""
        if self.primary_domain:
            return f"https://{self.primary_domain.domain}"
        return None


# ==============================================================================
# DOMAIN - Dominios asociados a un cliente
# ==============================================================================

class Domain(models.Model):
    """
    Dominios asociados a un cliente.
    
    Permite:
    - Múltiples dominios por cliente
    - Subdominios (cliente.tuapp.cl)
    - Dominios personalizados (www.cliente.com)
    - Marcar dominio primario
    """
    
    DOMAIN_TYPE_CHOICES = [
        ('subdomain', 'Subdominio (*.tuapp.cl)'),
        ('custom', 'Dominio Personalizado'),
    ]
    
    client = models.ForeignKey(
        Client,
        on_delete=models.CASCADE,
        related_name='domains',
        help_text="Cliente al que pertenece este dominio"
    )
    
    domain = models.CharField(
        max_length=255,
        unique=True,
        db_index=True,
        help_text="Dominio completo (ej: cliente.tuapp.cl o www.cliente.com)"
    )
    
    domain_type = models.CharField(
        max_length=20,
        choices=DOMAIN_TYPE_CHOICES,
        default='subdomain'
    )
    
    is_primary = models.BooleanField(
        default=False,
        help_text="¿Es el dominio principal? (usado en emails, SEO, etc.)"
    )
    
    is_active = models.BooleanField(
        default=True,
        help_text="¿Está activo este dominio?"
    )
    
    ssl_enabled = models.BooleanField(
        default=True,
        help_text="¿SSL configurado?"
    )
    
    # Verificación de dominio (para custom domains)
    is_verified = models.BooleanField(
        default=False,
        help_text="¿Dominio verificado? (DNS configurado)"
    )

    is_preview = models.BooleanField(
        default=False,
        help_text="Dominio de preview/contingencia: si el cliente está en "
                   "mode_under_construction, este dominio sigue mostrando "
                   "el sitio real (#PREV-03)."
    )

    verification_token = models.CharField(
        max_length=64,
        blank=True,
        help_text="Token para verificación DNS"
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-is_primary', 'domain']
        verbose_name = 'Dominio'
        verbose_name_plural = 'Dominios'
        indexes = [
            models.Index(fields=['domain']),
            models.Index(fields=['client', 'is_active']),
            # Cubre Client.primary_domain (filter is_primary+is_active) y
            # el dedup de save() (filter client+is_primary) -- el índice
            # de arriba no incluye is_primary (#MED-03).
            models.Index(fields=['client', 'is_primary', 'is_active']),
        ]
    
    def __str__(self):
        primary = " (primario)" if self.is_primary else ""
        return f"{self.domain}{primary}"
    
    def save(self, *args, **kwargs):
        # Si es el primer dominio del cliente, hacerlo primario
        if not self.pk:
            if not self.client.domains.exists():
                self.is_primary = True
        
        # Si se marca como primario, desmarcar los demás
        if self.is_primary:
            Domain.objects.filter(
                client=self.client, 
                is_primary=True
            ).exclude(pk=self.pk).update(is_primary=False)
        
        # Auto-detectar tipo de dominio
        from django.conf import settings
        base_domain = getattr(settings, 'BASE_DOMAIN', 'tuapp.cl')
        if self.domain.endswith(f'.{base_domain}'):
            self.domain_type = 'subdomain'
        else:
            self.domain_type = 'custom'
        
        super().save(*args, **kwargs)


# ==============================================================================
# CLIENT SETTINGS - Configuración de branding y SEO
# ==============================================================================

class ClientSettings(models.Model):
    """
    Configuración y branding del cliente.
    
    OneToOne con Client - cada cliente tiene exactamente una configuración.
    """
    
    client = models.OneToOneField(
        Client,
        on_delete=models.CASCADE,
        related_name='settings'
    )
    
    # ==================== BRANDING ====================
    # CAMBIO: Usamos CloudinaryField para gestionar las imágenes correctamente
    # Estructura en Cloudinary: tenants/{tenant_slug}/branding/
    logo = CloudinaryField(
        verbose_name='Logo principal',
        folder='branding',
        blank=True,
        null=True,
    )

    logo_footer = CloudinaryField(
        verbose_name='Logo footer (blanco)',
        folder='branding',
        blank=True,
        null=True,
        help_text='Logo alternativo para el footer',
    )

    favicon = CloudinaryField(
        verbose_name='Favicon',
        folder='branding',
        blank=True,
        null=True,
    )
    
    primary_color = models.CharField(max_length=7, default='#3B82F6')
    secondary_color = models.CharField(max_length=7, default='#1E40AF')
    accent_color = models.CharField(max_length=7, default='#F59E0B')
    font_family = models.CharField(max_length=100, choices=FONT_CHOICES, default='Inter')

    # CTA principal del navbar compartido (BOLT-07, análisis de diseño #RC-20).
    # CharField (no URLField) a propósito: permite anclas tipo '#contacto'.
    # Sin navbar_cta_text el navbar no muestra botón (comportamiento previo).
    navbar_cta_text = models.CharField(
        max_length=60, blank=True, default='',
        help_text="Texto del botón CTA del navbar (vacío = sin botón)",
    )
    navbar_cta_url = models.CharField(
        max_length=255, blank=True, default='',
        help_text="Destino del CTA: URL o ancla (ej: '#contacto')",
    )
    
    # ==================== INFORMACIÓN ====================
    company_name = models.CharField(max_length=200, blank=True)
    tagline = models.CharField(max_length=200, blank=True)
    description = models.TextField(blank=True)
    
    contact_email = models.EmailField(blank=True)
    contact_phone = models.CharField(max_length=20, blank=True)
    address = models.TextField(blank=True)
    
    # ==================== SEO ====================
    meta_title = models.CharField(max_length=60, blank=True)
    meta_description = models.CharField(max_length=160, blank=True)
    meta_keywords = models.CharField(max_length=255, blank=True)
    
    # ==================== ANALYTICS ====================
    google_analytics_id = models.CharField(max_length=50, blank=True)
    facebook_pixel_id = models.CharField(max_length=50, blank=True)
    
    # ==================== REDES SOCIALES ====================
    facebook_url = models.URLField(blank=True)
    instagram_url = models.URLField(blank=True)
    twitter_url = models.URLField(blank=True)
    linkedin_url = models.URLField(blank=True)
    youtube_url = models.URLField(blank=True)
    whatsapp_number = models.CharField(max_length=20, blank=True)
    
    # ==================== FEATURES ====================
    enable_contact_form = models.BooleanField(default=True)
    enable_gallery = models.BooleanField(
        default=False,
        verbose_name='Galería de imágenes',
        help_text='Activa el módulo de imágenes (portada y galería) para este cliente.',
    )

    show_default_hero = models.BooleanField(
    default=True,
    verbose_name='Mostrar diseño base en portada',
    help_text='Muestra el hero por defecto junto a las imágenes del cliente. '
              'Si está desactivado, solo se muestran las imágenes subidas.',
    )
    
    hero_images_limit = models.PositiveIntegerField(
        default=3,
        verbose_name='Límite de imágenes de portada',
        help_text='Máximo de imágenes que el cliente puede subir para la portada. '
                  'La imagen default no cuenta dentro de este límite.',
    )
 
    gallery_images_limit = models.PositiveIntegerField(
        default=20,
        verbose_name='Límite de imágenes de galería',
        help_text='Máximo de imágenes que el cliente puede subir a la galería.',
    )
    # Campo legacy para compatibilidad
    social_media = models.JSONField(default=dict, blank=True)
    
    class Meta:
        verbose_name = 'Configuración del Cliente'
        verbose_name_plural = 'Configuraciones de Clientes'
    
    def __str__(self):
        return f"Settings - {self.client.name}"
    
    def save(self, *args, **kwargs):
        # Sincronizar company_name con cliente si está vacío
        if not self.company_name and self.client:
            self.company_name = self.client.company_name or self.client.name
        super().save(*args, **kwargs)

        # ==================== HELPERS ====================

    def get_logo_url(self, preset='logo'):
        """Retorna URL del logo con transformación aplicada."""
        if not self.logo:
            return None
        from apps.core.cloudinary_utils import get_cloudinary_url
        return get_cloudinary_url(self.logo, preset)

    def get_logo_footer_url(self, preset='logo_footer'):
        """Retorna URL del logo del footer."""
        if not self.logo_footer:
            return self.get_logo_url(preset)  # Fallback al logo principal
        from apps.core.cloudinary_utils import get_cloudinary_url
        return get_cloudinary_url(self.logo_footer, preset)

    def get_favicon_url(self):
        """Retorna URL del favicon (64x64)."""
        if not self.favicon:
            return None
        from apps.core.cloudinary_utils import get_cloudinary_url
        return get_cloudinary_url(self.favicon, 'favicon')    

    # ==================== DIGEST & PURGA ====================
 
    digest_enabled = models.BooleanField(
        default=False,
        help_text='Activar resumen periódico de mensajes por email',
    )
 
    digest_frequency = models.CharField(
        max_length=10,
        default='weekly',
        choices=[
            ('daily',  'Diario'),
            ('weekly', 'Semanal'),
        ],
        help_text='Con qué frecuencia enviar el resumen (lunes para semanal)',
    )
 
    auto_purge_enabled = models.BooleanField(
        default=False,
        help_text='Eliminar mensajes leídos/respondidos antiguos automáticamente',
    )
 
    inbox_retention_days = models.PositiveIntegerField(
        default=30,
        help_text='Días a retener mensajes antes de purgar (mínimo 7)',
    )
    
# ==============================================================================
# CLIENT EMAIL SETTINGS - Configuración de email
# ==============================================================================

class ClientEmailSettings(models.Model):
    """
    Configuración de email por tenant.
    
    Define cómo cada cliente maneja las notificaciones:
    - SMTP propio (ej: Zoho, Gmail, etc.)
    - Provider externo (SendGrid, Resend, etc.)
    - Solo dashboard (sin email)
    """
    
    # ==================== PROVIDERS ====================
    PROVIDER_CHOICES = [
        ('none', 'Sin email (solo dashboard)'),
        ('smtp', 'SMTP personalizado'),
        ('sendgrid', 'SendGrid'),
        ('resend', 'Resend'),
        ('mailgun', 'Mailgun'),
        ('ses', 'Amazon SES'),
    ]
    
    NOTIFY_MODE_CHOICES = [
        ('dashboard', 'Solo dashboard'),
        ('email', 'Solo email'),
        ('both', 'Dashboard + Email'),
    ]
    
    # ==================== RELACIÓN ====================
    client = models.OneToOneField(
        Client,
        on_delete=models.CASCADE,
        related_name='email_settings'
    )
    
    # ==================== CONFIGURACIÓN GENERAL ====================
    provider = models.CharField(
        max_length=20,
        choices=PROVIDER_CHOICES,
        default='none',
        help_text="Proveedor de email a utilizar"
    )
    
    notify_mode = models.CharField(
        max_length=20,
        choices=NOTIFY_MODE_CHOICES,
        default='dashboard',
        help_text="Cómo notificar nuevos contactos"
    )
    
    is_active = models.BooleanField(
        default=True,
        help_text="¿Está activo el envío de emails?"
    )
    
    # ==================== SMTP CONFIG ====================
    smtp_host = models.CharField(
        max_length=255,
        blank=True,
        help_text="Servidor SMTP (ej: smtp.zoho.com)"
    )
    
    smtp_port = models.IntegerField(
        default=587,
        help_text="Puerto SMTP (587 para TLS, 465 para SSL)"
    )
    
    smtp_username = models.CharField(
        max_length=255,
        blank=True,
        help_text="Usuario SMTP"
    )
    
    smtp_password = EncryptedTextField(
        blank=True,
        help_text="Contraseña SMTP (se almacena cifrada con FIELD_ENCRYPTION_KEY)"
    )
    
    smtp_use_tls = models.BooleanField(
        default=True,
        help_text="Usar TLS (recomendado)"
    )
    
    smtp_use_ssl = models.BooleanField(
        default=False,
        help_text="Usar SSL (alternativa a TLS)"
    )
    
    # ==================== API PROVIDERS ====================
    api_key = EncryptedTextField(
        blank=True,
        help_text="API Key para SendGrid, Resend, etc. (se almacena cifrada)"
    )
    
    # ==================== EMAILS ====================
    from_email = models.EmailField(
        blank=True,
        help_text="Email remitente (ej: contacto@empresa.cl)"
    )
    
    from_name = models.CharField(
        max_length=100,
        blank=True,
        help_text="Nombre del remitente (ej: 'Servelec Ingeniería')"
    )
    
    reply_to = models.EmailField(
        blank=True,
        help_text="Email para respuestas (si es diferente del remitente)"
    )
    
    # ==================== DESTINATARIOS ====================
    notify_emails = models.TextField(
        blank=True,
        help_text="Emails a notificar (uno por línea). Si está vacío, usa contact_email del cliente."
    )
    
    # ==================== TEMPLATES ====================
    email_subject_template = models.CharField(
        max_length=200,
        default="Nuevo contacto de {name}",
        help_text="Asunto del email. Variables: {name}, {email}, {subject}"
    )
    
    send_copy_to_sender = models.BooleanField(
        default=False,
        help_text="¿Enviar copia al remitente del formulario?"
    )
    
    # ==================== TESTING ====================
    test_mode = models.BooleanField(
        default=False,
        help_text="Modo prueba: loguea pero no envía emails"
    )
    
    last_test_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text="Última prueba de conexión"
    )
    
    last_test_success = models.BooleanField(
        default=False,
        help_text="¿Última prueba exitosa?"
    )
    
    last_test_error = models.TextField(
        blank=True,
        help_text="Error de la última prueba"
    )
    
    # ==================== METADATA ====================
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'Configuración de Email'
        verbose_name_plural = 'Configuraciones de Email'
    
    def __str__(self):
        return f"Email Settings - {self.client.name} ({self.get_provider_display()})"
    
    def get_notify_emails_list(self):
        """Retorna lista de emails a notificar."""
        if self.notify_emails:
            return [e.strip() for e in self.notify_emails.strip().split('\n') if e.strip()]
        if self.client.contact_email:
            return [self.client.contact_email]
        return []
    
    def get_from_email(self):
        """Retorna el email remitente con nombre."""
        email = self.from_email or self.client.contact_email or 'noreply@example.com'
        name = self.from_name or self.client.name
        return f'"{name}" <{email}>'
    
    def can_send_email(self):
        """Verifica si está configurado para enviar emails."""
        if not self.is_active:
            return False
        if self.notify_mode == 'dashboard':
            return False
        if self.provider == 'none':
            return False
        if self.provider == 'smtp' and not all([self.smtp_host, self.smtp_username]):
            return False
        if self.provider in ['sendgrid', 'resend', 'mailgun', 'ses'] and not self.api_key:
            return False
        return True


# ==============================================================================
# FORM CONFIG - Configuración de formulario de contacto
# ==============================================================================

class FormConfig(models.Model):
    """
    Configuración del formulario de contacto por tenant.
    
    Cada tenant puede activar/desactivar campos y personalizarlos.
    """
    
    client = models.OneToOneField(
        Client,
        on_delete=models.CASCADE,
        related_name='form_config'
    )
    
    # ==================== CAMPOS BÁSICOS (siempre visibles) ====================
    # Nombre - siempre requerido
    name_label = models.CharField(
        max_length=50, 
        default='Nombre completo',
        help_text="Etiqueta del campo nombre"
    )
    name_placeholder = models.CharField(
        max_length=100, 
        default='Tu nombre',
        blank=True
    )
    
    # Email - siempre requerido
    email_label = models.CharField(
        max_length=50, 
        default='Email',
    )
    email_placeholder = models.CharField(
        max_length=100, 
        default='tu@email.com',
        blank=True
    )
    
    # Mensaje - siempre requerido
    message_label = models.CharField(
        max_length=50, 
        default='Mensaje',
    )
    message_placeholder = models.CharField(
        max_length=200, 
        default='¿En qué podemos ayudarte?',
        blank=True
    )
    message_rows = models.IntegerField(
        default=4,
        help_text="Número de filas del textarea"
    )
    
    # ==================== CAMPOS OPCIONALES ====================
    
    # Teléfono
    show_phone = models.BooleanField(default=True, help_text="Mostrar campo teléfono")
    phone_required = models.BooleanField(default=False, help_text="¿Es obligatorio?")
    phone_label = models.CharField(max_length=50, default='Teléfono')
    phone_placeholder = models.CharField(max_length=100, default='+56 9 1234 5678', blank=True)
    
    # Empresa/Compañía
    show_company = models.BooleanField(default=False, help_text="Mostrar campo empresa")
    company_required = models.BooleanField(default=False)
    company_label = models.CharField(max_length=50, default='Empresa')
    company_placeholder = models.CharField(max_length=100, default='Tu empresa', blank=True)
    
    # Asunto (dropdown)
    show_subject = models.BooleanField(default=True, help_text="Mostrar selector de asunto")
    subject_required = models.BooleanField(default=False)
    subject_label = models.CharField(max_length=50, default='Asunto')
    subject_options = models.TextField(
        default='Consulta general\nSolicitar cotización\nSoporte técnico\nOtro',
        help_text="Opciones del dropdown, una por línea"
    )
    
    # Dirección
    show_address = models.BooleanField(default=False, help_text="Mostrar campo dirección")
    address_required = models.BooleanField(default=False)
    address_label = models.CharField(max_length=50, default='Dirección')
    address_placeholder = models.CharField(max_length=100, default='Tu dirección', blank=True)
    
    # Ciudad/Comuna
    show_city = models.BooleanField(default=False, help_text="Mostrar campo ciudad")
    city_required = models.BooleanField(default=False)
    city_label = models.CharField(max_length=50, default='Ciudad/Comuna')
    city_placeholder = models.CharField(max_length=100, default='', blank=True)
    
    # Presupuesto
    show_budget = models.BooleanField(default=False, help_text="Mostrar selector de presupuesto")
    budget_required = models.BooleanField(default=False)
    budget_label = models.CharField(max_length=50, default='Presupuesto estimado')
    budget_options = models.TextField(
        default='Menos de $100.000\n$100.000 - $500.000\n$500.000 - $1.000.000\nMás de $1.000.000\nNo definido',
        help_text="Opciones del dropdown, una por línea",
        blank=True
    )
    
    # Urgencia
    show_urgency = models.BooleanField(default=False, help_text="Mostrar selector de urgencia")
    urgency_required = models.BooleanField(default=False)
    urgency_label = models.CharField(max_length=50, default='Urgencia')
    urgency_options = models.TextField(
        default='Normal\nUrgente\nMuy urgente (24h)',
        help_text="Opciones del dropdown, una por línea",
        blank=True
    )
    
    # Cómo nos conociste
    show_source = models.BooleanField(default=False, help_text="Mostrar ¿Cómo nos conociste?")
    source_required = models.BooleanField(default=False)
    source_label = models.CharField(max_length=50, default='¿Cómo nos conociste?')
    source_options = models.TextField(
        default='Google\nRedes sociales\nRecomendación\nOtro',
        help_text="Opciones del dropdown, una por línea",
        blank=True
    )
    
    # ==================== CONFIGURACIÓN DEL FORMULARIO ====================
    
    submit_button_text = models.CharField(
        max_length=50, 
        default='Enviar mensaje',
        help_text="Texto del botón de envío"
    )
    
    success_message = models.TextField(
        default='¡Gracias por contactarnos! Te responderemos a la brevedad.',
        help_text="Mensaje mostrado después de enviar"
    )
    
    privacy_text = models.CharField(
        max_length=200,
        default='Al enviar, aceptas nuestra política de privacidad.',
        blank=True,
        help_text="Texto de privacidad bajo el botón"
    )
    
    # ==================== METADATA ====================
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'Configuración de Formulario'
        verbose_name_plural = 'Configuraciones de Formularios'
    
    def __str__(self):
        return f"FormConfig - {self.client.name}"
    
    def get_subject_options_list(self):
        """Retorna lista de opciones de asunto."""
        if self.subject_options:
            return [opt.strip() for opt in self.subject_options.strip().split('\n') if opt.strip()]
        return []
    
    def get_budget_options_list(self):
        """Retorna lista de opciones de presupuesto."""
        if self.budget_options:
            return [opt.strip() for opt in self.budget_options.strip().split('\n') if opt.strip()]
        return []
    
    def get_urgency_options_list(self):
        """Retorna lista de opciones de urgencia."""
        if self.urgency_options:
            return [opt.strip() for opt in self.urgency_options.strip().split('\n') if opt.strip()]
        return []
    
    def get_source_options_list(self):
        """Retorna lista de opciones de fuente."""
        if self.source_options:
            return [opt.strip() for opt in self.source_options.strip().split('\n') if opt.strip()]
        return []
    
    def get_active_fields(self):
        """Retorna lista de campos activos para el formulario."""
        fields = ['name', 'email']  # Siempre presentes
        
        if self.show_phone:
            fields.append('phone')
        if self.show_company:
            fields.append('company')
        if self.show_subject:
            fields.append('subject')
        if self.show_address:
            fields.append('address')
        if self.show_city:
            fields.append('city')
        if self.show_budget:
            fields.append('budget')
        if self.show_urgency:
            fields.append('urgency')
        if self.show_source:
            fields.append('source')
        
        fields.append('message')  # Siempre al final
        
        return fields
"""
URLs para la aplicación website
Incluye: home, dashboard, auth (se importa desde auth_urls), y edición inline
"""
from django.urls import path

from apps.website.views import dashboard_branding

from . import views

urlpatterns = [
    # ============================================================
    # PÁGINA PRINCIPAL
    # ============================================================
    path('', views.home, name='home'),
    path('privacidad/', views.privacy_policy, name='privacy_policy'),
    path('privacidad/solicitud/', views.data_subject_request, name='data_subject_request'),

    
    # ============================================================
    # DASHBOARD (requiere login)
    # ============================================================
    path('dashboard/', views.dashboard, name='dashboard'),
    path('dashboard/sections/', views.dashboard_sections, name='dashboard_sections'),
    path('dashboard/contacts/', views.dashboard_contacts, name='dashboard_contacts'),
    path('dashboard/contacts/<int:contact_id>/', views.dashboard_contact, name='dashboard_contact'),
    path('dashboard/branding/', dashboard_branding, name='dashboard_branding'),
    path('dashboard/portada/', views.dashboard_portada, name='dashboard_portada'),
    
    # ============================================================
    # ACCIONES DE CONTACTOS (desde dashboard)
    # ============================================================
    path('contact/<int:contact_id>/read/', views.mark_contact_read, name='mark_contact_read'),
    path('contact/<int:contact_id>/replied/', views.mark_contact_replied, name='mark_contact_replied'),
    
    # ============================================================
    # FORMULARIO DE CONTACTO (público)
    # ============================================================
    path('contact/submit/', views.contact_submit, name='contact_submit'),
    
    # ============================================================
    # DASHBOARD - SECCIONES #card 15
    # ============================================================
    path('dashboard/section/<int:section_id>/edit/', views.edit_section_dashboard, name='edit_section_dashboard'),

    # ============================================================
    # DASHBOARD - SERVICIOS CRUD
    # ============================================================
    path('dashboard/service/create/', views.create_service, name='create_service'),
    path('dashboard/service/<int:service_id>/edit/', views.edit_service_dashboard, name='edit_service_dashboard'),
    path('dashboard/service/<int:service_id>/delete/', views.delete_service_dashboard, name='delete_service_dashboard'),

    # ============================================================
    # DASHBOARD - SERVICIOS AJAX
    # ============================================================
    path('dashboard/service/<int:service_id>/toggle-active/', views.toggle_service_active, name='toggle_service_active'),
    path('dashboard/service/<int:service_id>/toggle-featured/', views.toggle_service_featured, name='toggle_service_featured'),
    path('dashboard/services/reorder/', views.reorder_services, name='reorder_services'),
    path('dashboard/gallery/', views.dashboard_gallery, name='dashboard_gallery'), #Lineas galería
    path('dashboard/gallery/add/', views.gallery_item_add, name='gallery_item_add'),
    path('dashboard/gallery/<int:item_id>/edit/', views.gallery_item_edit, name='gallery_item_edit'),
    path('dashboard/gallery/<int:item_id>/delete/', views.gallery_item_delete, name='gallery_item_delete'),
    path('dashboard/gallery/<int:item_id>/toggle/', views.gallery_item_toggle, name='gallery_item_toggle'),
    path('dashboard/media/', views.dashboard_media, name='dashboard_media'),
    path('dashboard/media/<int:asset_id>/borrar/', views.media_delete, name='media_delete'),
    path('dashboard/media/<int:asset_id>/quitar/', views.media_usage_clear, name='media_usage_clear'),
    path('dashboard/media/firma/', views.media_upload_signature, name='media_upload_signature'),
    path('dashboard/media/firma-lote/', views.media_upload_signature_batch,
         name='media_upload_signature_batch'),
    path('dashboard/media/confirmar/', views.media_upload_confirm, name='media_upload_confirm'),
    path('dashboard/media/pool/', views.media_pool, name='media_pool'),
    path('dashboard/media/embed/', views.media_embed_add, name='media_embed_add'),

]
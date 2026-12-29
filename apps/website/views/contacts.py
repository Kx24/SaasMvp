import logging
from urllib.parse import quote

from django.contrib import messages
from django.http import Http404
from django.shortcuts import redirect
from django.urls import reverse

from apps.accounts.decorators import tenant_permission_required
from apps.accounts.permissions import has_dashboard_permission
from apps.core.template_resolver import render_tenant_template
from apps.core.tenant_objects import tenant_object_or_404

from ..models import ContactSubmission, exclude_blocked
from ..phones import tel_number, whatsapp_number

logger = logging.getLogger(__name__)




# ============================================================
# DASHBOARD - CONTACTOS
# ============================================================

FILTERS = [('', 'Todos'), ('new', 'Nuevos'), ('read', 'Leídos'), ('replied', 'Respondidos')]


def _visible_contacts(request):
    """Mensajes del tenant que se muestran: sin spam ni correos bloqueados."""
    return exclude_blocked(
        ContactSubmission.objects.filter(client=request.client, is_spam=False),
        request.client,
    )


def _status_filter(request):
    status = request.GET.get('status', '')
    return status if status in dict(FILTERS) else ''


def _reply_links(contact, client):
    """Enlaces para responder. Todo lo escrito por el visitante va escapado para la URL."""
    company = client.company_name or client.name
    greeting = f'Hola {contact.name}, te escribo de {company} por tu mensaje.'
    subject = f'Re: {contact.subject}' if contact.subject else f'Tu mensaje a {company}'
    tel = tel_number(contact.phone)
    whatsapp = whatsapp_number(contact.phone)
    return {
        'email': f"mailto:{quote(contact.email, safe='@+')}?subject={quote(subject, safe='')}",
        'tel': f'tel:{tel}' if tel else '',
        'whatsapp': f"https://wa.me/{whatsapp}?text={quote(greeting, safe='')}" if whatsapp else '',
    }


@tenant_permission_required('view_contacts')
def dashboard_contacts(request):
    """Bandeja de mensajes de contacto"""
    contacts = _visible_contacts(request).order_by('-created_at')
    status_filter = _status_filter(request)
    if status_filter:
        contacts = contacts.filter(status=status_filter)

    context = {
        'client': request.client,
        'contacts': contacts,
        'status_filter': status_filter,
        'filters': FILTERS,
    }
    return render_tenant_template(request, 'dashboard/contacts.html', context)


@tenant_permission_required('view_contacts')
def dashboard_contact(request, contact_id):
    """Un mensaje. Abrirlo lo marca como leído (DASH-12c), salvo si es una precarga del navegador."""
    contact = tenant_object_or_404(request, ContactSubmission, id=contact_id)
    if not _visible_contacts(request).filter(pk=contact.pk).exists():
        raise Http404('Mensaje oculto (spam o correo bloqueado)')
    prefetch = 'prefetch' in request.headers.get('Sec-Purpose', '')
    if contact.is_unread and not prefetch and has_dashboard_permission(
            request.user, request.client, 'manage_contacts'):
        contact.mark_as_read()

    status_filter = _status_filter(request)
    back_url = reverse('dashboard_contacts')
    context = {
        'client': request.client,
        'contact': contact,
        'links': _reply_links(contact, request.client),
        'back_url': f'{back_url}?status={status_filter}' if status_filter else back_url,
    }
    return render_tenant_template(request, 'dashboard/contact_detail.html', context)


@tenant_permission_required('manage_contacts')
def mark_contact_read(request, contact_id):
    """Marcar contacto como leído"""
    if request.method == 'POST':
        contact = tenant_object_or_404(request, ContactSubmission, id=contact_id)
        contact.mark_as_read()
        messages.success(request, 'Contacto marcado como leído')
    
    return redirect('dashboard_contacts')


@tenant_permission_required('manage_contacts')
def mark_contact_replied(request, contact_id):
    """Marcar contacto como respondido"""
    if request.method == 'POST':
        contact = tenant_object_or_404(request, ContactSubmission, id=contact_id)
        contact.mark_as_replied()
        messages.success(request, 'Contacto marcado como respondido')
    
    return redirect('dashboard_contacts')

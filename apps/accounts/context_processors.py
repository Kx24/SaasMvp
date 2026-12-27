from apps.accounts.permissions import dashboard_permissions_for, has_dashboard_permission
from apps.tenants.modules import DIRECT_MENU_GROUPS, MENU_GROUPS, MODULES, is_enabled


def dashboard_menu(request):
    """Expone ``dash_menu``: grupos de menú (``key``, ``label``, ``entries``, ``direct``).

    Una entrada aparece si su módulo está activo (o es
    ``menu_visible_when_disabled``) y el rol permite su permiso. Los grupos van en el
    orden de ``MENU_GROUPS`` y no se incluyen si quedan sin entradas (DASH-01).
    """
    user = getattr(request, 'user', None)
    if user is None or not user.is_authenticated:
        return {}
    client = getattr(request, 'client', None)
    entries = []
    for module in MODULES:
        if not (is_enabled(client, module.key) or module.menu_visible_when_disabled):
            continue
        for entry in module.menu:
            if has_dashboard_permission(user, client, entry.permission):
                entries.append(entry)
    entries.sort(key=lambda e: e.order)
    groups = []
    for key, label in MENU_GROUPS:
        group_entries = [e for e in entries if e.group == key]
        if group_entries:
            groups.append({
                'key': key,
                'label': label,
                'entries': group_entries,
                'direct': key in DIRECT_MENU_GROUPS and len(group_entries) == 1,
            })
    context = {
        'dash_menu': groups,
        # BOLT-91: el selector de medios solo se ofrece con el módulo y permiso de edición.
        'media_picker': is_enabled(client, 'media')
        and has_dashboard_permission(user, client, 'edit_content'),
    }
    if client is not None and any(e.url_name == 'dashboard_contacts' for e in entries):
        # Contador de "Mensajes" del menú: nuevos, sin spam ni correos bloqueados.
        # El Inicio ya lo calculó y lo deja en el request (PERF-01).
        unread = getattr(request, 'unread_contacts', None)
        if unread is None:
            from apps.website.models import ContactSubmission, exclude_blocked

            unread = exclude_blocked(
                ContactSubmission.objects.filter(client=client, status='new', is_spam=False),
                client,
            ).count()
        context['unread_contacts'] = unread
    return context


def dashboard_permissions(request):
    """Expone ``dash_perms`` (acción -> bool) a las plantillas del dashboard.

    Solo comodidad de interfaz: el 403 de ``tenant_permission_required``
    es la defensa real.
    """
    user = getattr(request, 'user', None)
    if user is None or not user.is_authenticated:
        return {}
    return {'dash_perms': dashboard_permissions_for(user, getattr(request, 'client', None))}

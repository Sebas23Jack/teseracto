from django.db import models
from django.contrib.auth.models import Permission
from menu.models import Menu, AccesoMenu


def _es_activo(request_path, url):
    if not url or url == '#':
        return False
    return request_path.rstrip('/') == url.rstrip('/')


def _serializar_hijo(hijo, request_path):
    url = hijo.url or '#'
    return {
        'nombre':    hijo.nombre,
        'url':       url,
        'icono':     hijo.icono,
        'badge':     getattr(hijo, 'badge', None),
        'is_active': _es_activo(request_path, url),
    }


def _serializar_padre(padre, children_s, request_path):
    url = padre.url or '#'
    return {
        'menu':       padre,
        'url':        url,
        'children':   children_s,
        'has_active': any(c['is_active'] for c in children_s) if children_s else _es_activo(request_path, url),
    }


def menus_context(request):
    if not request.user.is_authenticated:
        return {'menus': []}

    ruta = request.path

    if request.user.is_superuser:
        menu_structure = []
        padres = Menu.objects.filter(padre__isnull=True).order_by('orden', 'id')

        for padre in padres:
            hijos = Menu.objects.filter(padre=padre).order_by('orden', 'id')
            hijos_s = [_serializar_hijo(h, ruta) for h in hijos]
            menu_structure.append(_serializar_padre(padre, hijos_s, ruta))

        return {'menus': menu_structure}

    grupos_ids = request.user.groups.values_list('id', flat=True)

    acceso_menu_ids = set(
        AccesoMenu.objects.filter(
            grupo_id__in=grupos_ids
        ).values_list('menu_id', flat=True)
    )

    todos_permisos_ids = (
        set(request.user.user_permissions.values_list('id', flat=True)) |
        set(Permission.objects.filter(group__in=request.user.groups.all()).values_list('id', flat=True))
    )

    cond_acceso = (
        models.Q(id__in=acceso_menu_ids) |
        models.Q(permission_required__id__in=todos_permisos_ids)
    )

    menus_visibles_ids = set(
        Menu.objects.filter(estado=True).filter(cond_acceso).values_list('id', flat=True)
    )

    menu_structure = []
    padres = Menu.objects.filter(padre__isnull=True, estado=True).order_by('orden', 'id')

    for padre in padres:
        hijos_visibles = list(
            Menu.objects.filter(padre=padre, estado=True).filter(cond_acceso).order_by('orden', 'id')
        )

        if hijos_visibles:
            hijos_s = [_serializar_hijo(h, ruta) for h in hijos_visibles]
            menu_structure.append(_serializar_padre(padre, hijos_s, ruta))

        elif padre.id in menus_visibles_ids:
            menu_structure.append(_serializar_padre(padre, [], ruta))

    return {'menus': menu_structure}

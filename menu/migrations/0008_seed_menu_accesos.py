from django.db import migrations


MENUS = [
    # (id, nombre, padre_id, url, icono, orden, permiso)
    (1, "Dashboard", None, "#", "fas fa-speedometer", 10, None),
    (2, "Dashboard Admin", 1, "/dashboard_admin/", "fas fa-shield-alt", 5, "empresa.view_empresa"),
    (3, "Dashboard Compras", 1, "/dashboard/compras/", "fas fa-cart-shopping", 10, None),
    (4, "Dashboard Empleado", 1, "/dashboard/employee/", "fas fa-user-tie", 15, None),
    (5, "Ventas", None, "#", "fas fa-cash-register", 20, None),
    (6, "Nueva Venta", 5, "/ventas/nueva/", "fas fa-plus-circle", 5, "ventas.add_venta"),
    (7, "Lista de Ventas", 5, "/ventas/", "fas fa-list-ul", 10, "ventas.view_venta"),
    (8, "Nueva Proforma", 5, "/ventas/proforma/", "fas fa-file-invoice", 15, "ventas.add_venta"),
    (9, "Inventario", None, "#", "fas fa-boxes-stacked", 30, None),
    (10, "Productos", 9, "/productos/", "fas fa-box", 5, "inventario.view_producto"),
    (11, "Categorias", 9, "/categorias/", "fas fa-tags", 10, "inventario.view_categoria"),
    (12, "Marcas", 9, "/marcas/", "fas fa-bookmark", 15, "inventario.view_marca"),
    (13, "Unidades", 9, "/unidades/", "fas fa-ruler-combined", 20, "inventario.view_unidadmedida"),
    (14, "Bodegas", 9, "/bodegas/", "fas fa-warehouse", 25, "inventario.view_bodega"),
    (15, "Compras", None, "#", "fas fa-truck", 40, None),
    (16, "Nueva Compra", 15, "/nueva/", "fas fa-plus-circle", 5, "inventario.add_compra"),
    (17, "Lista de Compras", 15, "/compras/", "fas fa-list-ul", 10, "inventario.view_compra"),
    (18, "Caja", None, "#", "fas fa-money-bill-wave", 50, None),
    (19, "Cajas", 18, "/cajas/", "fas fa-cash", 5, "caja.view_caja"),
    (20, "Nueva Caja", 18, "/cajas/nueva/", "fas fa-plus-circle", 10, "caja.add_caja"),
    (21, "Empresa", None, "#", "fas fa-building", 60, None),
    (22, "Empresas", 21, "/empresas/", "fas fa-building-columns", 5, "empresa.view_empresa"),
    (23, "Configuraciones", 21, "/configuraciones/", "fas fa-gear", 10, "empresa.view_configuracion"),
    (24, "Usuarios", None, "#", "fas fa-users", 70, None),
    (25, "Empleados", 24, "/empleados/", "fas fa-id-badge", 5, "usuario.view_empleado"),
    (26, "Grupos", 24, "/grupos/", "fas fa-user-group", 10, "auth.view_group"),
    (27, "Editar Perfil", 24, "/editar-perfil/", "fas fa-user-pen", 15, None),
    (28, "Cambiar Clave", 24, "/cambiar-clave/", "fas fa-key", 20, None),
    (29, "Clientes", 24, "/clientes/", "fas fa-user-plus", 25, "usuario.view_cliente"),
    (30, "Proveedores", 24, "/proveedores/", "fas fa-truck-field", 30, "usuario.view_proveedor"),
    (31, "Asistente", None, "#", "fas fa-robot", 45, None),
    (32, "Chat", 31, "/asistente/", "fas fa-comments", 5, None),
    (33, "Reportes", 31, "/asistente/reportes/", "fas fa-file-pdf", 10, None),
]

# menu_id -> grupos con acceso
ACCESOS = {
    1: ["Admin", "Vendedor", "Jefe de Compras"],
    2: ["Admin"],
    3: ["Admin", "Vendedor", "Jefe de Compras"],
    4: ["Admin", "Vendedor", "Jefe de Compras"],
    5: ["Admin", "Vendedor"],
    6: ["Admin", "Vendedor"],
    7: ["Admin", "Vendedor", "Jefe de Compras"],
    8: ["Admin", "Vendedor"],
    9: ["Admin", "Vendedor", "Jefe de Compras"],
    10: ["Admin", "Vendedor", "Jefe de Compras"],
    11: ["Admin", "Vendedor", "Jefe de Compras"],
    12: ["Admin", "Vendedor", "Jefe de Compras"],
    13: ["Admin", "Vendedor", "Jefe de Compras"],
    14: ["Admin", "Vendedor", "Jefe de Compras"],
    15: ["Admin", "Jefe de Compras"],
    16: ["Admin", "Jefe de Compras"],
    17: ["Admin", "Jefe de Compras"],
    18: ["Admin", "Vendedor"],
    19: ["Admin", "Vendedor"],
    20: ["Admin"],
    21: ["Admin"],
    22: ["Admin"],
    23: ["Admin", "Vendedor"],
    24: ["Admin"],
    25: ["Admin"],
    26: ["Admin"],
    27: ["Admin", "Vendedor", "Jefe de Compras"],
    28: ["Admin", "Vendedor", "Jefe de Compras"],
    29: ["Admin", "Vendedor"],
    30: ["Admin", "Vendedor", "Jefe de Compras"],
    31: ["Admin", "Vendedor", "Jefe de Compras"],
    32: ["Admin", "Vendedor", "Jefe de Compras"],
    33: ["Admin", "Vendedor", "Jefe de Compras"],
}


def seed_menu_accesos(apps, schema_editor):
    Menu = apps.get_model("menu", "Menu")
    AccesoMenu = apps.get_model("menu", "AccesoMenu")
    Group = apps.get_model("auth", "Group")
    Permission = apps.get_model("auth", "Permission")

    def get_perm(codigo):
        if not codigo:
            return None
        app_label, _, codename = codigo.partition(".")
        return Permission.objects.filter(
            content_type__app_label=app_label, codename=codename
        ).first()

    creados = {}
    for menu_id, nombre, padre_id, url, icono, orden, permiso in MENUS:
        menu, _ = Menu.objects.get_or_create(
            id=menu_id,
            defaults={
                "nombre": nombre,
                "url": url,
                "icono": icono,
                "orden": orden,
                "estado": True,
                "usuario_crea": 1,
                "permission_required": get_perm(permiso),
            },
        )
        Menu.objects.filter(id=menu_id).update(
            nombre=nombre, url=url, icono=icono, orden=orden,
            estado=True, permission_required=get_perm(permiso),
        )
        creados[menu_id] = menu

    for menu_id, _, padre_id, *_ in MENUS:
        if padre_id and creados[menu_id].padre_id != padre_id:
            creados[menu_id].padre = creados[padre_id]
            creados[menu_id].save(update_fields=["padre"])

    for menu_id, grupos in ACCESOS.items():
        for nombre_grupo in grupos:
            grupo = Group.objects.filter(name=nombre_grupo).first()
            if grupo is None:
                continue
            AccesoMenu.objects.get_or_create(menu=creados[menu_id], grupo=grupo)


def reverse_seed(apps, schema_editor):
    Menu = apps.get_model("menu", "Menu")
    AccesoMenu = apps.get_model("menu", "AccesoMenu")
    AccesoMenu.objects.filter(menu_id__in=[m[0] for m in MENUS]).delete()
    Menu.objects.filter(id__in=[m[0] for m in MENUS]).delete()


class Migration(migrations.Migration):
    dependencies = [
        ("menu", "0007_update_iconos_fa"),
    ]
    operations = [
        migrations.RunPython(seed_menu_accesos, reverse_seed),
    ]

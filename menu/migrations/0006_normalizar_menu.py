from django.db import migrations


MENUS = [
    # (id, nombre, padre_id, url, icono, orden, permiso)
    (1, "Dashboard", None, "#", "bi bi-speedometer2", 10, None),
    (2, "Dashboard Admin", 1, "/dashboard_admin/", "bi bi-shield-lock", 5, "empresa.view_empresa"),
    (3, "Dashboard Compras", 1, "/dashboard/compras/", "bi bi-cart", 10, None),
    (4, "Dashboard Empleado", 1, "/dashboard/employee/", "bi bi-person-badge", 15, None),
    (5, "Ventas", None, "#", "bi bi-cart-check", 20, None),
    (6, "Nueva Venta", 5, "/ventas/nueva/", "bi bi-plus-circle", 5, "ventas.add_venta"),
    (7, "Lista de Ventas", 5, "/ventas/", "bi bi-list-ul", 10, "ventas.view_venta"),
    (8, "Nueva Proforma", 5, "/ventas/proforma/", "bi bi-file-earmark-text", 15, "ventas.add_venta"),
    (9, "Inventario", None, "#", "bi bi-boxes", 30, None),
    (10, "Productos", 9, "/productos/", "bi bi-box", 5, "inventario.view_producto"),
    (11, "Categorias", 9, "/categorias/", "bi bi-tags", 10, "inventario.view_categoria"),
    (12, "Marcas", 9, "/marcas/", "bi bi-bookmark", 15, "inventario.view_marca"),
    (13, "Unidades", 9, "/unidades/", "bi bi-rulers", 20, "inventario.view_unidadmedida"),
    (14, "Bodegas", 9, "/bodegas/", "bi bi-building", 25, "inventario.view_bodega"),
    (15, "Compras", None, "#", "bi bi-truck", 40, None),
    (16, "Nueva Compra", 15, "/nueva/", "bi bi-plus-circle", 5, "inventario.add_compra"),
    (17, "Lista de Compras", 15, "/compras/", "bi bi-list-ul", 10, "inventario.view_compra"),
    (18, "Caja", None, "#", "bi bi-cash-stack", 50, None),
    (19, "Cajas", 18, "/cajas/", "bi bi-cash", 5, "caja.view_caja"),
    (20, "Nueva Caja", 18, "/cajas/nueva/", "bi bi-plus-circle", 10, "caja.add_caja"),
    (21, "Empresa", None, "#", "bi bi-building", 60, None),
    (22, "Empresas", 21, "/empresas/", "bi bi-building-gear", 5, "empresa.view_empresa"),
    (23, "Configuraciones", 21, "/configuraciones/", "bi bi-gear", 10, "empresa.view_configuracion"),
    (24, "Usuarios", None, "#", "bi bi-people", 70, None),
    (25, "Empleados", 24, "/empleados/", "bi bi-person-badge", 5, "usuario.view_empleado"),
    (26, "Grupos", 24, "/grupos/", "bi bi-diagram-2", 10, "auth.view_group"),
    (27, "Editar Perfil", 24, "/editar-perfil/", "bi bi-person-gear", 15, None),
    (28, "Cambiar Clave", 24, "/cambiar-clave/", "bi bi-key", 20, None),
    (29, "Clientes", 24, "/clientes/", "bi bi-people-fill", 25, "usuario.view_cliente"),
    (30, "Proveedores", 24, "/proveedores/", "bi bi-truck", 30, "usuario.view_proveedor"),
    (31, "Asistente", None, "#", "fas fa-robot", 45, None),
    (32, "Chat", 31, "/asistente/", "fas fa-comments", 5, None),
    (33, "Reportes", 31, "/asistente/reportes/", "fas fa-file-pdf", 10, None),
]

ACCESOS = {
    "Admin": [m[0] for m in MENUS],
    "Vendedor": [1, 4, 5, 6, 7, 8, 9, 10, 18, 19, 24, 27, 28, 29, 31, 32, 33],
    "Jefe de Compras": [1, 3, 4, 9, 10, 11, 12, 13, 14, 15, 16, 17, 24, 27, 28, 30, 31, 32, 33],
}

PERMISOS = {
    "Admin": None,  # todos
    "Vendedor": [
        "ventas.view_venta", "ventas.add_venta", "ventas.change_venta",
        "ventas.view_ventadetalle", "ventas.add_ventadetalle",
        "ventas.view_pago", "ventas.add_pago", "ventas.change_pago",
        "ventas.view_detallepago", "ventas.add_detallepago",
        "usuario.view_cliente", "usuario.add_cliente", "usuario.change_cliente",
        "usuario.view_proveedor",
        "inventario.view_producto", "inventario.view_bodegaproducto",
        "inventario.view_categoria", "inventario.view_marca",
        "inventario.view_unidadmedida", "inventario.view_kardex",
        "inventario.view_bodega",
        "caja.view_caja", "caja.view_cajamovimiento",
        "caja.view_institucionfinanciera",
    ],
    "Jefe de Compras": [
        "inventario.view_compra", "inventario.add_compra", "inventario.change_compra",
        "inventario.view_compradetalle", "inventario.add_compradetalle",
        "inventario.view_detallepagocompra", "inventario.add_detallepagocompra",
        "inventario.view_proveedorproducto", "inventario.add_proveedorproducto",
        "inventario.change_proveedorproducto",
        "inventario.view_producto", "inventario.view_bodega",
        "inventario.view_categoria", "inventario.view_marca",
        "inventario.view_unidadmedida", "inventario.view_kardex",
        "inventario.view_bodegaproducto", "inventario.add_bodegaproducto",
        "inventario.change_bodegaproducto",
        "usuario.view_proveedor", "usuario.add_proveedor", "usuario.change_proveedor",
        "ventas.view_venta", "ventas.view_ventadetalle", "ventas.view_pago",
    ],
}


def normalizar(apps, schema_editor):
    Menu = apps.get_model("menu", "Menu")
    AccesoMenu = apps.get_model("menu", "AccesoMenu")
    Group = apps.get_model("auth", "Group")
    Permission = apps.get_model("auth", "Permission")

    def get_perm(codigo):
        app_label, _, codename = codigo.partition(".")
        return Permission.objects.filter(
            content_type__app_label=app_label, codename=codename
        ).first()

    AccesoMenu.objects.all().delete()
    Menu.objects.all().delete()

    creados = {}
    for menu_id, nombre, padre_id, url, icono, orden, permiso in MENUS:
        menu = Menu.objects.create(
            id=menu_id,
            nombre=nombre,
            url=url,
            icono=icono,
            orden=orden,
            estado=True,
            usuario_crea=1,
            permission_required=get_perm(permiso) if permiso else None,
        )
        creados[menu_id] = menu
    for menu_id, _, padre_id, *_ in MENUS:
        if padre_id:
            creados[menu_id].padre = creados[padre_id]
            creados[menu_id].save()

    for nombre, menu_ids in ACCESOS.items():
        grupo, _ = Group.objects.get_or_create(name=nombre)
        codigos = PERMISOS[nombre]
        if codigos is None:
            permisos = list(Permission.objects.all())
        else:
            permisos = []
            for c in codigos:
                app_label, _, codename = c.partition(".")
                permisos.extend(
                    Permission.objects.filter(
                        content_type__app_label=app_label, codename=codename
                    )
                )
        grupo.permissions.add(*permisos)
        for menu_id in menu_ids:
            AccesoMenu.objects.get_or_create(menu=creados[menu_id], grupo=grupo)

    try:
        schema_editor.execute(
            "SELECT setval(pg_get_serial_sequence('menu','id'), COALESCE(MAX(id),1)) FROM menu"
        )
    except Exception:
        pass


def reverse_normalizar(apps, schema_editor):
    Menu = apps.get_model("menu", "Menu")
    Menu.objects.all().delete()


class Migration(migrations.Migration):
    dependencies = [
        ("menu", "0005_seed_grupos_accesos"),
    ]
    operations = [
        migrations.RunPython(normalizar, reverse_normalizar),
    ]

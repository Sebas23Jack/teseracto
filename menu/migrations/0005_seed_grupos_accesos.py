from django.db import migrations


def seed_grupos(apps, schema_editor):
    Group = apps.get_model("auth", "Group")
    Permission = apps.get_model("auth", "Permission")
    Menu = apps.get_model("menu", "Menu")
    AccesoMenu = apps.get_model("menu", "AccesoMenu")

    def get_perms(codigos):
        app_label, _, codename = codigos.partition(".")
        return Permission.objects.filter(
            content_type__app_label=app_label, codename=codename
        )

    def crear_grupo(nombre, codigos):
        grupo, creado = Group.objects.get_or_create(name=nombre)
        permisos = []
        for c in codigos:
            permisos.extend(get_perms(c))
        if permisos:
            grupo.permissions.add(*permisos)
        return grupo

    def accesos(grupo, menu_ids):
        menus = Menu.objects.filter(id__in=menu_ids)
        for menu in menus:
            AccesoMenu.objects.get_or_create(menu=menu, grupo=grupo)

    # Orden canonico del menu (verificacion/ordenamiento)
    ordenes = {
        1: 10, 2: 5, 3: 10, 4: 15,
        5: 20, 6: 5, 7: 10, 8: 15,
        9: 30, 10: 5, 11: 10, 12: 15, 13: 20, 14: 25,
        15: 40, 16: 5, 17: 10,
        18: 50, 19: 5, 20: 10,
        21: 60, 22: 5, 23: 10,
        24: 70, 25: 5, 26: 10, 27: 15, 28: 20, 29: 25, 30: 30,
        31: 45, 32: 5, 33: 10,
    }
    for menu_id, orden in ordenes.items():
        Menu.objects.filter(id=menu_id).update(orden=orden)

    # --- ADMIN: todos los permisos y todos los menus ---
    admin = crear_grupo(
        "Admin",
        [f"{p.content_type.app_label}.{p.codename}" for p in Permission.objects.all()],
    )
    accesos(admin, list(ordenes.keys()))

    # --- VENDEDOR: punto de venta ---
    vendedor = crear_grupo(
        "Vendedor",
        [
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
    )
    accesos(
        vendedor,
        [1, 4, 5, 6, 7, 8, 9, 10, 18, 19, 24, 27, 28, 29, 31, 32, 33],
    )

    # --- JEFE DE COMPRAS ---
    jefe_compras = crear_grupo(
        "Jefe de Compras",
        [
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
    )
    accesos(
        jefe_compras,
        [1, 3, 4, 9, 10, 11, 12, 13, 14, 15, 16, 17, 24, 27, 28, 30, 31, 32, 33],
    )


def reverse_seed(apps, schema_editor):
    Group = apps.get_model("auth", "Group")
    Group.objects.filter(name__in=["Admin", "Vendedor", "Jefe de Compras"]).delete()


class Migration(migrations.Migration):
    dependencies = [
        ("menu", "0004_add_asistente_menus"),
    ]
    operations = [
        migrations.RunPython(seed_grupos, reverse_seed),
    ]

from django.db import migrations


def crear_kardex_menu(apps, schema_editor):
    Menu = apps.get_model("menu", "Menu")
    AccesoMenu = apps.get_model("menu", "AccesoMenu")
    Group = apps.get_model("auth", "Group")
    Permission = apps.get_model("auth", "Permission")

    permiso = Permission.objects.filter(
        content_type__app_label="inventario", codename="view_kardex"
    ).first()
    inventario = Menu.objects.filter(id=9).first()

    menu, _ = Menu.objects.get_or_create(
        id=35,
        defaults={
            "padre": inventario,
            "permission_required": permiso,
            "nombre": "Kardex",
            "url": "/kardex/",
            "icono": "fas fa-book",
            "orden": 30,
            "estado": True,
            "usuario_crea": 1,
        },
    )

    for nombre in ("Admin", "Vendedor", "Jefe de Compras"):
        grupo = Group.objects.filter(name=nombre).first()
        if grupo:
            AccesoMenu.objects.get_or_create(menu=menu, grupo=grupo)


def reversa(apps, schema_editor):
    Menu = apps.get_model("menu", "Menu")
    Menu.objects.filter(id=35).delete()


class Migration(migrations.Migration):
    dependencies = [
        ("menu", "0010_fix_menu_sequence"),
    ]
    operations = [
        migrations.RunPython(crear_kardex_menu, reversa),
    ]

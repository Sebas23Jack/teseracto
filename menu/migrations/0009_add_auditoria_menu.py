from django.db import migrations


def add_auditoria_menu(apps, schema_editor):
    Menu = apps.get_model("menu", "Menu")
    AccesoMenu = apps.get_model("menu", "AccesoMenu")
    Group = apps.get_model("auth", "Group")
    Permission = apps.get_model("auth", "Permission")

    permiso = Permission.objects.filter(
        content_type__app_label="auditoria", codename="view_auditoria"
    ).first()

    menu, creado = Menu.objects.get_or_create(
        id=34,
        defaults={
            "nombre": "Auditoría",
            "padre_id": 24,
            "url": "/auditoria/",
            "icono": "fas fa-clipboard-list",
            "orden": 35,
            "estado": True,
            "usuario_crea": 1,
            "permission_required": permiso,
        },
    )
    Menu.objects.filter(id=34).update(
        nombre="Auditoría",
        padre_id=24,
        url="/auditoria/",
        icono="fas fa-clipboard-list",
        orden=35,
        estado=True,
        permission_required=permiso,
    )

    admin = Group.objects.filter(name="Admin").first()
    if admin:
        AccesoMenu.objects.get_or_create(menu=menu, grupo=admin)


def reverse_add(apps, schema_editor):
    Menu = apps.get_model("menu", "Menu")
    Menu.objects.filter(id=34).delete()


class Migration(migrations.Migration):
    dependencies = [
        ("menu", "0008_seed_menu_accesos"),
    ]
    operations = [
        migrations.RunPython(add_auditoria_menu, reverse_add),
    ]

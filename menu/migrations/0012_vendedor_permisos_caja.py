from django.db import migrations

CAJA_PERMISOS = [
    "view_caja",
    "view_cajamovimiento",
    "view_institucionfinanciera",
    "change_caja",
]


def vendedor_permisos_caja(apps, schema_editor):
    Group = apps.get_model("auth", "Group")
    Permission = apps.get_model("auth", "Permission")

    vendedor = Group.objects.filter(name="Vendedor").first()
    if not vendedor:
        return

    permisos = Permission.objects.filter(
        content_type__app_label="caja", codename__in=CAJA_PERMISOS
    )
    vendedor.permissions.add(*permisos)


def reversa(apps, schema_editor):
    Group = apps.get_model("auth", "Group")
    Permission = apps.get_model("auth", "Permission")

    vendedor = Group.objects.filter(name="Vendedor").first()
    if not vendedor:
        return

    permisos = Permission.objects.filter(
        content_type__app_label="caja", codename__in=CAJA_PERMISOS
    )
    vendedor.permissions.remove(*permisos)


class Migration(migrations.Migration):
    dependencies = [
        ("menu", "0011_kardex_menu"),
        ("caja", "0004_caja_arqueo_realizado"),
    ]
    operations = [
        migrations.RunPython(vendedor_permisos_caja, reversa),
    ]
from django.db import migrations


def add_asistente_menus(apps, schema_editor):
    Menu = apps.get_model('menu', 'Menu')

    if Menu.objects.filter(id=31).exists():
        return

    padre = Menu.objects.create(id=31, nombre='Asistente', url='#', icono='fas fa-robot', orden=45, estado=True, usuario_crea=1)
    Menu.objects.create(id=32, padre=padre, nombre='Chat', url='/asistente/', icono='fas fa-comments', orden=5, estado=True, usuario_crea=1)
    Menu.objects.create(id=33, padre=padre, nombre='Reportes', url='/asistente/reportes/', icono='fas fa-file-pdf', orden=10, estado=True, usuario_crea=1)


def reverse_add(apps, schema_editor):
    Menu = apps.get_model('menu', 'Menu')
    Menu.objects.filter(id__in=[31, 32, 33]).delete()


class Migration(migrations.Migration):
    dependencies = [
        ('menu', '0003_add_cliente_proveedor_menus'),
    ]
    operations = [
        migrations.RunPython(add_asistente_menus, reverse_add),
    ]

from django.db import migrations


def add_cliente_proveedor_menus(apps, schema_editor):
    Menu = apps.get_model('menu', 'Menu')
    Permission = apps.get_model('auth', 'Permission')

    if Menu.objects.filter(id=29).exists():
        return

    u = Menu.objects.get(id=24)

    def get_perm(codename):
        try:
            return Permission.objects.get(codename=codename)
        except Permission.DoesNotExist:
            return None

    Menu.objects.create(id=29, padre=u, nombre='Clientes', url='/clientes/', icono='bi bi-people-fill', orden=25, estado=True, usuario_crea=1, permission_required=get_perm('usuario.view_cliente'))
    Menu.objects.create(id=30, padre=u, nombre='Proveedores', url='/proveedores/', icono='bi bi-truck', orden=30, estado=True, usuario_crea=1, permission_required=get_perm('usuario.view_proveedor'))


def reverse_add(apps, schema_editor):
    Menu = apps.get_model('menu', 'Menu')
    Menu.objects.filter(id__in=[29, 30]).delete()


class Migration(migrations.Migration):
    dependencies = [
        ('menu', '0002_seed_menus'),
    ]
    operations = [
        migrations.RunPython(add_cliente_proveedor_menus, reverse_add),
    ]

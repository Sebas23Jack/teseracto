from django.db import migrations


def seed_menus(apps, schema_editor):
    Menu = apps.get_model('menu', 'Menu')
    Permission = apps.get_model('auth', 'Permission')

    def get_perm(codename):
        try:
            return Permission.objects.get(codename=codename)
        except Permission.DoesNotExist:
            return None

    # --- Dashboard ---
    d = Menu.objects.create(id=1, nombre='Dashboard', url='#', icono='bi bi-speedometer2', orden=10, estado=True, usuario_crea=1)
    Menu.objects.create(id=2, padre=d, nombre='Dashboard Admin', url='/dashboard_admin/', icono='bi bi-shield-lock', orden=5, estado=True, usuario_crea=1, permission_required=get_perm('empresa.view_empresa'))
    Menu.objects.create(id=3, padre=d, nombre='Dashboard Compras', url='/dashboard/compras/', icono='bi bi-cart', orden=10, estado=True, usuario_crea=1)
    Menu.objects.create(id=4, padre=d, nombre='Dashboard Empleado', url='/dashboard/employee/', icono='bi bi-person-badge', orden=15, estado=True, usuario_crea=1)

    # --- Ventas ---
    v = Menu.objects.create(id=5, nombre='Ventas', url='#', icono='bi bi-cart-check', orden=20, estado=True, usuario_crea=1)
    Menu.objects.create(id=6, padre=v, nombre='Nueva Venta', url='/ventas/nueva/', icono='bi bi-plus-circle', orden=5, estado=True, usuario_crea=1, permission_required=get_perm('ventas.add_venta'))
    Menu.objects.create(id=7, padre=v, nombre='Lista de Ventas', url='/ventas/', icono='bi bi-list-ul', orden=10, estado=True, usuario_crea=1, permission_required=get_perm('ventas.view_venta'))
    Menu.objects.create(id=8, padre=v, nombre='Nueva Proforma', url='/ventas/proforma/', icono='bi bi-file-earmark-text', orden=15, estado=True, usuario_crea=1, permission_required=get_perm('ventas.add_venta'))

    # --- Inventario ---
    i = Menu.objects.create(id=9, nombre='Inventario', url='#', icono='bi bi-boxes', orden=30, estado=True, usuario_crea=1)
    Menu.objects.create(id=10, padre=i, nombre='Productos', url='/productos/', icono='bi bi-box', orden=5, estado=True, usuario_crea=1, permission_required=get_perm('inventario.view_producto'))
    Menu.objects.create(id=11, padre=i, nombre='Categorias', url='/categorias/', icono='bi bi-tags', orden=10, estado=True, usuario_crea=1, permission_required=get_perm('inventario.view_categoria'))
    Menu.objects.create(id=12, padre=i, nombre='Marcas', url='/marcas/', icono='bi bi-bookmark', orden=15, estado=True, usuario_crea=1, permission_required=get_perm('inventario.view_marca'))
    Menu.objects.create(id=13, padre=i, nombre='Unidades', url='/unidades/', icono='bi bi-rulers', orden=20, estado=True, usuario_crea=1, permission_required=get_perm('inventario.view_unidadmedida'))
    Menu.objects.create(id=14, padre=i, nombre='Bodegas', url='/bodegas/', icono='bi bi-building', orden=25, estado=True, usuario_crea=1, permission_required=get_perm('inventario.view_bodega'))

    # --- Compras ---
    c = Menu.objects.create(id=15, nombre='Compras', url='#', icono='bi bi-truck', orden=40, estado=True, usuario_crea=1)
    Menu.objects.create(id=16, padre=c, nombre='Nueva Compra', url='/nueva/', icono='bi bi-plus-circle', orden=5, estado=True, usuario_crea=1, permission_required=get_perm('inventario.add_compra'))
    Menu.objects.create(id=17, padre=c, nombre='Lista de Compras', url='/compras/', icono='bi bi-list-ul', orden=10, estado=True, usuario_crea=1, permission_required=get_perm('inventario.view_compra'))

    # --- Caja ---
    j = Menu.objects.create(id=18, nombre='Caja', url='#', icono='bi bi-cash-stack', orden=50, estado=True, usuario_crea=1)
    Menu.objects.create(id=19, padre=j, nombre='Cajas', url='/cajas/', icono='bi bi-cash', orden=5, estado=True, usuario_crea=1, permission_required=get_perm('caja.view_caja'))
    Menu.objects.create(id=20, padre=j, nombre='Nueva Caja', url='/cajas/nueva/', icono='bi bi-plus-circle', orden=10, estado=True, usuario_crea=1, permission_required=get_perm('caja.add_caja'))

    # --- Empresa ---
    e = Menu.objects.create(id=21, nombre='Empresa', url='#', icono='bi bi-building', orden=60, estado=True, usuario_crea=1)
    Menu.objects.create(id=22, padre=e, nombre='Empresas', url='/empresas/', icono='bi bi-building-gear', orden=5, estado=True, usuario_crea=1, permission_required=get_perm('empresa.view_empresa'))
    Menu.objects.create(id=23, padre=e, nombre='Configuraciones', url='/configuraciones/', icono='bi bi-gear', orden=10, estado=True, usuario_crea=1, permission_required=get_perm('empresa.view_configuracion'))

    # --- Usuarios ---
    u = Menu.objects.create(id=24, nombre='Usuarios', url='#', icono='bi bi-people', orden=70, estado=True, usuario_crea=1)
    Menu.objects.create(id=25, padre=u, nombre='Empleados', url='/empleados/', icono='bi bi-person-badge', orden=5, estado=True, usuario_crea=1, permission_required=get_perm('usuario.view_empleado'))
    Menu.objects.create(id=26, padre=u, nombre='Grupos', url='/grupos/', icono='bi bi-diagram-2', orden=10, estado=True, usuario_crea=1, permission_required=get_perm('auth.view_group'))
    Menu.objects.create(id=27, padre=u, nombre='Editar Perfil', url='/editar-perfil/', icono='bi bi-person-gear', orden=15, estado=True, usuario_crea=1)
    Menu.objects.create(id=28, padre=u, nombre='Cambiar Clave', url='/cambiar-clave/', icono='bi bi-key', orden=20, estado=True, usuario_crea=1)
    Menu.objects.create(id=29, padre=u, nombre='Clientes', url='/clientes/', icono='bi bi-people-fill', orden=25, estado=True, usuario_crea=1, permission_required=get_perm('usuario.view_cliente'))
    Menu.objects.create(id=30, padre=u, nombre='Proveedores', url='/proveedores/', icono='bi bi-truck', orden=30, estado=True, usuario_crea=1, permission_required=get_perm('usuario.view_proveedor'))


def reverse_menus(apps, schema_editor):
    Menu = apps.get_model('menu', 'Menu')
    Menu.objects.all().delete()


class Migration(migrations.Migration):
    dependencies = [
        ('menu', '0001_initial'),
        ('contenttypes', '0002_remove_content_type_name'),
        ('auth', '0012_alter_user_first_name_max_length'),
    ]
    operations = [
        migrations.RunPython(seed_menus, reverse_menus),
    ]

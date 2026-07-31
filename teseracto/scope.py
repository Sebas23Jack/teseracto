from django.db import models
from usuario.models import Empleado, Proveedor
from empresa.models import Empresa


def get_empresa_id(user):
    if user.is_superuser:
        return None
    try:
        empleado = user.empleado
        if empleado and empleado.sucursal:
            return empleado.sucursal.empresa_id
    except Exception:
        pass
    return None


def get_sucursal_id(user):
    if user.is_superuser:
        return None
    try:
        empleado = user.empleado
        if empleado and empleado.sucursal:
            return empleado.sucursal_id
    except Exception:
        pass
    return None


def get_empleado(user):
    if user.is_superuser:
        return None
    try:
        return user.empleado
    except Exception:
        return None


def scope_empresa_q(user, field='empresa_id'):
    eid = get_empresa_id(user)
    if eid is None:
        return models.Q()
    return models.Q(**{field: eid})


def scope_proveedor_empresa(user):
    eid = get_empresa_id(user)
    if eid is None:
        return models.Q()
    pids = list(Proveedor.objects.filter(empresa_id=eid).values_list('id', flat=True))
    return models.Q(proveedor_id__in=pids) if pids else models.Q(pk__in=[])


def scope_cliente_empresa(user):
    eid = get_empresa_id(user)
    if eid is None:
        return models.Q()
    from ventas.models import Venta
    cids = list(Venta.objects.filter(
        usuario__sucursal__empresa_id=eid
    ).values_list('cliente_id', flat=True).distinct())
    return models.Q(id__in=cids) if cids else models.Q(pk__in=[])


def scope_categoria_empresa(user):
    eid = get_empresa_id(user)
    if eid is None:
        return models.Q()
    from inventario.models import Producto
    cids = list(Producto.objects.filter(empresa_id=eid).values_list('categoria_id', flat=True).distinct())
    return models.Q(id__in=cids) if cids else models.Q(pk__in=[])


def scope_marca_empresa(user):
    eid = get_empresa_id(user)
    if eid is None:
        return models.Q()
    from inventario.models import Producto
    mids = list(Producto.objects.filter(empresa_id=eid).values_list('marca_id', flat=True).distinct())
    return models.Q(id__in=mids) if mids else models.Q(pk__in=[])


def scope_unidad_empresa(user):
    eid = get_empresa_id(user)
    if eid is None:
        return models.Q()
    from inventario.models import Producto
    uids = list(Producto.objects.filter(empresa_id=eid).values_list('unidad_medida_id', flat=True).distinct())
    return models.Q(id__in=uids) if uids else models.Q(pk__in=[])

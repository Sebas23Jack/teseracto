from datetime import timedelta

from django.db.models import Sum, Count, F, Q, Value, DecimalField, Subquery, OuterRef
from django.db.models.functions import TruncMonth, Coalesce
from django.http import JsonResponse
from django.shortcuts import render, redirect
from django.utils import timezone
from django.contrib.auth.decorators import login_required, permission_required
from django.contrib import messages

from empresa.models import Empresa, Sucursal
from usuario.models import Proveedor, Cliente
from inventario.models import Producto, Compra, CompraDetalle
from ventas.models import Venta, VentaDetalle, Pago, DetallePago
from caja.models import Caja

DEC = DecimalField(max_digits=14, decimal_places=2)


def _sucursales_ids(empresa_id):
    return list(Sucursal.objects.filter(empresa_id=empresa_id).values_list('id', flat=True))


def _cajas_ids(sucursales_ids):
    return list(Caja.objects.filter(sucursal_codigo__in=sucursales_ids).values_list('id', flat=True))


def _proveedores_ids(empresa_id):
    return list(Proveedor.objects.filter(empresa_id=empresa_id).values_list('id', flat=True))


def get_dashboard_data(empresa_id):
    """Calcula todos los KPIs / series de gráficos / tablas para una empresa."""

    hoy = timezone.localdate()
    inicio_mes = hoy.replace(day=1)
    hace_6_meses = (inicio_mes - timedelta(days=1)).replace(day=1)
    for _ in range(5):
        hace_6_meses = (hace_6_meses - timedelta(days=1)).replace(day=1)

    sucursales_ids = _sucursales_ids(empresa_id)
    cajas_ids = _cajas_ids(sucursales_ids)
    proveedores_ids = _proveedores_ids(empresa_id)

    ventas_qs = Venta.objects.filter(caja_id__in=cajas_ids).exclude(estado='ANULADA')
    compras_qs = Compra.objects.filter(proveedor_id__in=proveedores_ids).exclude(estado_compra='ANULADA')
    productos_qs = Producto.objects.filter(Q(empresa_id=empresa_id) | Q(empresa_id__isnull=True))

    ventas_mes = ventas_qs.filter(fecha__date__gte=inicio_mes)
    ventas_hoy = ventas_qs.filter(fecha__date=hoy)
    compras_mes = compras_qs.filter(fecha_documento__date__gte=inicio_mes)

    total_ventas_mes = ventas_mes.aggregate(t=Coalesce(Sum('total'), Value(0), output_field=DEC))['t']
    total_ventas_hoy = ventas_hoy.aggregate(t=Coalesce(Sum('total'), Value(0), output_field=DEC))['t']
    num_ventas_mes = ventas_mes.count()
    ticket_promedio = (total_ventas_mes / num_ventas_mes) if num_ventas_mes else 0

    total_compras_mes = compras_mes.aggregate(t=Coalesce(Sum('total'), Value(0), output_field=DEC))['t']

    utilidad_mes = VentaDetalle.objects.filter(
        venta__in=ventas_mes
    ).aggregate(
        u=Coalesce(
            Sum((F('precio_unitario') - F('precio_compra')) * F('cantidad'), output_field=DEC),
            Value(0), output_field=DEC
        )
    )['u']

    productos_stock_bajo = productos_qs.filter(estado=True, stock__lte=F('stock_minimo')).count()
    total_productos = productos_qs.filter(estado=True).count()

    clientes_activos = Cliente.objects.filter(estado=True).count()

    caja_saldo = Caja.objects.filter(id__in=cajas_ids, estado_caja=True).aggregate(
        efectivo=Coalesce(Sum('efectivo'), Value(0), output_field=DEC),
        transferencia=Coalesce(Sum('transferencia'), Value(0), output_field=DEC),
        cheque=Coalesce(Sum('cheque'), Value(0), output_field=DEC),
    )

    creditos_pendientes = DetallePago.objects.filter(
        pago__venta__in=ventas_qs, estado='PENDIENTE'
    ).aggregate(
        saldo=Coalesce(Sum(F('monto_cuota') - F('monto_pagado'), output_field=DEC), Value(0), output_field=DEC)
    )['saldo']

    ventas_por_mes = (
        ventas_qs.filter(fecha__date__gte=hace_6_meses)
        .annotate(mes=TruncMonth('fecha'))
        .values('mes')
        .annotate(total=Coalesce(Sum('total'), Value(0), output_field=DEC))
        .order_by('mes')
    )
    meses_labels = [v['mes'].strftime('%b %Y') for v in ventas_por_mes]
    meses_valores = [float(v['total']) for v in ventas_por_mes]

    top_productos = (
        VentaDetalle.objects.filter(venta__in=ventas_mes)
        .values('nombre_producto')
        .annotate(cantidad=Coalesce(Sum('cantidad'), Value(0), output_field=DEC))
        .order_by('-cantidad')[:5]
    )
    top_prod_labels = [p['nombre_producto'] for p in top_productos]
    top_prod_valores = [float(p['cantidad']) for p in top_productos]
    total_top = sum(top_prod_valores) or 1
    top_prod_tabla = [
        {
            'pos': i + 1,
            'nombre': p['nombre_producto'],
            'cantidad': float(p['cantidad']),
            'porcentaje': round(float(p['cantidad']) / total_top * 100, 1),
        }
        for i, p in enumerate(top_productos)
    ]

    ventas_forma_pago = (
        ventas_mes.values('tipo_venta')
        .annotate(total=Coalesce(Sum('total'), Value(0), output_field=DEC))
    )
    forma_pago_labels = [dict(Venta.TIPO_CHOICES).get(v['tipo_venta'], v['tipo_venta']) for v in ventas_forma_pago]
    forma_pago_valores = [float(v['total']) for v in ventas_forma_pago]

    ventas_por_sucursal = (
        ventas_mes.values('caja__sucursal_codigo')
        .annotate(total=Coalesce(Sum('total'), Value(0), output_field=DEC))
        .order_by('-total')
    )
    sucursal_map = {s.id: s.nombre for s in Sucursal.objects.filter(id__in=sucursales_ids)}
    sucursal_labels = [sucursal_map.get(v['caja__sucursal_codigo'], 'Sin sucursal') for v in ventas_por_sucursal]
    sucursal_valores = [float(v['total']) for v in ventas_por_sucursal]

    ultimas_ventas = list(
        ventas_qs.select_related('cliente').order_by('-fecha_crea')[:10].values(
            'numero_comprobante', 'fecha', 'total', 'estado',
            'cliente__first_name', 'cliente__last_name', 'cliente__username'
        )
    )
    tabla_ventas = []
    for v in ultimas_ventas:
        nombre_cliente = (f"{v['cliente__first_name']} {v['cliente__last_name']}".strip()
                           or v['cliente__username'])
        tabla_ventas.append({
            'numero_comprobante': v['numero_comprobante'],
            'cliente': nombre_cliente,
            'fecha': v['fecha'].strftime('%d/%m/%Y %H:%M') if v['fecha'] else '',
            'total': float(v['total']),
            'estado': v['estado'],
        })

    return {
        'kpis': {
            'total_ventas_mes': float(total_ventas_mes),
            'total_ventas_hoy': float(total_ventas_hoy),
            'num_ventas_mes': num_ventas_mes,
            'ticket_promedio': float(ticket_promedio),
            'total_compras_mes': float(total_compras_mes),
            'utilidad_mes': float(utilidad_mes),
            'productos_stock_bajo': productos_stock_bajo,
            'total_productos': total_productos,
            'clientes_activos': clientes_activos,
            'caja_efectivo': float(caja_saldo['efectivo']),
            'caja_transferencia': float(caja_saldo['transferencia']),
            'caja_cheque': float(caja_saldo['cheque']),
            'caja_total': float(caja_saldo['efectivo'] + caja_saldo['transferencia'] + caja_saldo['cheque']),
            'creditos_pendientes': float(creditos_pendientes),
        },
        'charts': {
            'ventas_mensuales': {'labels': meses_labels, 'valores': meses_valores},
            'top_productos': {'labels': top_prod_labels, 'valores': top_prod_valores, 'tabla': top_prod_tabla},
            'forma_pago': {'labels': forma_pago_labels, 'valores': forma_pago_valores},
            'por_sucursal': {'labels': sucursal_labels, 'valores': sucursal_valores},
        },
        'tabla_ventas': tabla_ventas,
    }


@login_required
@permission_required('empresa.view_empresa', raise_exception=True)
def dashboard_view(request):
    """Renderiza la página completa del dashboard (primera carga)."""
    empresas = Empresa.objects.filter(estado=True).order_by('nombre')
    empresa_id = request.GET.get('empresa_id') or (empresas.order_by('id').first().id if empresas.exists() else None)

    data = get_dashboard_data(empresa_id) if empresa_id else {
        'kpis': {}, 'charts': {}, 'tabla_ventas': []
    }

    context = {
        'title': 'Panel de Control',
        'empresas': empresas,
        'empresa_seleccionada_id': int(empresa_id) if empresa_id else None,
        'data': data,
    }
    return render(request, 'dashboard_admin.html', context)


@login_required
@permission_required('empresa.view_empresa', raise_exception=True)
def dashboard_data_api(request):
    """Endpoint AJAX: devuelve JSON con los datos para la empresa solicitada.
    Usado por el combo box de la esquina superior derecha al cambiar de empresa.
    """
    empresa_id = request.GET.get('empresa_id')
    if not empresa_id:
        return JsonResponse({'error': 'empresa_id requerido'}, status=400)
    data = get_dashboard_data(empresa_id)
    return JsonResponse(data)


@login_required
def compras_dashboard(request):
    from django.db.models import Count
    from django.db.models.functions import TruncMonth
    empresa_id = None
    try:
        empleado = request.user.empleado
        if empleado and empleado.sucursal:
            empresa_id = empleado.sucursal.empresa_id
    except Exception:
        pass
    if not empresa_id:
        messages.error(request, 'No se pudo determinar tu empresa.')
        return render(request, 'compras_dashboard.html', {'data': {}})

    proveedores_ids = _proveedores_ids(empresa_id)
    compras_qs = Compra.objects.filter(proveedor_id__in=proveedores_ids)

    hoy = timezone.localdate()
    inicio_mes = hoy.replace(day=1)
    hace_6_meses = (inicio_mes - timedelta(days=1)).replace(day=1)
    for _ in range(5):
        hace_6_meses = (hace_6_meses - timedelta(days=1)).replace(day=1)

    compras_pendientes = compras_qs.filter(estado_compra='PENDIENTE').count()
    compras_autorizadas = compras_qs.filter(estado_compra='AUTORIZADA').count()
    compras_pagadas = compras_qs.filter(estado_compra='PAGADA').count()
    compras_recibidas = compras_qs.filter(estado_compra='COMPLETA').count()
    total_compras = compras_qs.count()
    compras_mes = compras_qs.filter(fecha_documento__gte=inicio_mes).aggregate(
        total=Coalesce(Sum('total'), Value(0), output_field=DEC)
    )['total']
    total_productos = Producto.objects.filter(empresa_id=empresa_id, estado=True).count()
    stock_bajo = Producto.objects.filter(empresa_id=empresa_id, estado=True, stock__lte=F('stock_minimo')).count()

    # Compras por mes (últimos 6 meses)
    compras_por_mes = (
        compras_qs.filter(fecha_documento__gte=hace_6_meses)
        .annotate(mes=TruncMonth('fecha_documento'))
        .values('mes')
        .annotate(total=Coalesce(Sum('total'), Value(0), output_field=DEC))
        .order_by('mes')
    )
    compras_meses_labels = [v['mes'].strftime('%b %Y') for v in compras_por_mes]
    compras_meses_valores = [float(v['total']) for v in compras_por_mes]

    # Compras por estado
    estado_counts = compras_qs.values('estado_compra').annotate(cnt=Count('id'))
    estado_map = {e['estado_compra']: e['cnt'] for e in estado_counts}

    # Top proveedores
    proveedor_nombre_sq = Proveedor.objects.filter(
        id=OuterRef('proveedor_id')
    ).values('first_name')[:1]

    top_proveedores_raw = (
        compras_qs
        .annotate(prov_nombre=Subquery(proveedor_nombre_sq))
        .values('proveedor_id', 'prov_nombre')
        .annotate(total=Coalesce(Sum('total'), Value(0), output_field=DEC))
        .order_by('-total')[:5]
    )
    top_prov_labels = [
        (p['prov_nombre'] or f'Proveedor #{p["proveedor_id"]}') for p in top_proveedores_raw
    ]
    top_prov_valores = [float(p['total']) for p in top_proveedores_raw]

    proveedor_nombre_sq = Proveedor.objects.filter(
        id=OuterRef('proveedor_id')
    ).values('first_name')[:1]

    compras_recientes = compras_qs.annotate(
        prov_nombre=Subquery(proveedor_nombre_sq)
    ).order_by('-fecha_crea')[:10]

    context = {
        'compras_pendientes': compras_pendientes,
        'compras_autorizadas': compras_autorizadas,
        'compras_pagadas': compras_pagadas,
        'compras_recibidas': compras_recibidas,
        'total_compras': total_compras,
        'compras_mes': float(compras_mes),
        'total_productos': total_productos,
        'stock_bajo': stock_bajo,
        'compras_meses_labels': compras_meses_labels,
        'compras_meses_valores': compras_meses_valores,
        'estado_map': estado_map,
        'top_prov_labels': top_prov_labels,
        'top_prov_valores': top_prov_valores,
        'compras_recientes': compras_recientes,
    }
    return render(request, 'compras_dashboard.html', context)


@login_required
def employee_dashboard(request):
    from django.db.models.functions import TruncDay, TruncMonth
    empresa_id = None
    sucursal = None
    empleado = None
    try:
        empleado = request.user.empleado
        if empleado:
            sucursal = empleado.sucursal
            if sucursal:
                empresa_id = sucursal.empresa_id
    except Exception:
        pass

    hoy = timezone.localdate()
    inicio_mes = hoy.replace(day=1)

    ventas_hoy = Venta.objects.none()
    ventas_mes = Venta.objects.none()
    caja_actual = None

    if empleado:
        caja_actual = Caja.objects.filter(empleado=empleado, estado=True, estado_caja=True).first()
        ventas_hoy = Venta.objects.filter(usuario=empleado, fecha__date=hoy).exclude(estado='ANULADA')
        ventas_mes = Venta.objects.filter(usuario=empleado, fecha__date__gte=inicio_mes).exclude(estado='ANULADA')

    total_ventas_hoy = ventas_hoy.aggregate(t=Coalesce(Sum('total'), Value(0), output_field=DEC))['t']
    num_ventas_hoy = ventas_hoy.count()
    total_ventas_mes = ventas_mes.aggregate(t=Coalesce(Sum('total'), Value(0), output_field=DEC))['t']
    num_ventas_mes = ventas_mes.count()
    ticket_promedio_mes = (total_ventas_mes / num_ventas_mes) if num_ventas_mes else 0

    creditos_mes = ventas_mes.filter(tipo_venta='CREDITO').count()
    contado_mes = ventas_mes.filter(tipo_venta='CONTADO').count()

    # Ventas por día del mes
    ventas_por_dia = (
        ventas_mes.annotate(dia=TruncDay('fecha'))
        .values('dia')
        .annotate(total=Coalesce(Sum('total'), Value(0), output_field=DEC))
        .order_by('dia')
    )
    dias_labels = [v['dia'].strftime('%d/%m') for v in ventas_por_dia]
    dias_valores = [float(v['total']) for v in ventas_por_dia]

    # Ventas por método de pago
    metodo_pago = (
        ventas_mes.values('metodo_pago')
        .annotate(total=Coalesce(Sum('total'), Value(0), output_field=DEC))
    )
    metodo_labels = [dict(Venta.FORMA_PAGO).get(v['metodo_pago'], v['metodo_pago']) for v in metodo_pago]
    metodo_valores = [float(v['total']) for v in metodo_pago]

    context = {
        'caja_actual': caja_actual,
        'empleado': empleado,
        'sucursal': sucursal,
        'total_ventas_hoy': float(total_ventas_hoy),
        'num_ventas_hoy': num_ventas_hoy,
        'total_ventas_mes': float(total_ventas_mes),
        'num_ventas_mes': num_ventas_mes,
        'ticket_promedio_mes': float(ticket_promedio_mes),
        'creditos_mes': creditos_mes,
        'contado_mes': contado_mes,
        'dias_labels': dias_labels,
        'dias_valores': dias_valores,
        'metodo_labels': metodo_labels,
        'metodo_valores': metodo_valores,
        'ventas_recientes': ventas_mes.order_by('-fecha')[:10],
    }
    return render(request, 'employee_dashboard.html', context)


@login_required
def redirect_dashboard(request):
    try:
        empleado = request.user.empleado
        if empleado:
            user = request.user
            if user.is_superuser or user.groups.filter(name='Admin').exists():
                return redirect('dashboard_admin')
            elif user.groups.filter(name__icontains='compra').exists():
                return redirect('compras_dashboard')
            else:
                return redirect('employee_dashboard')
    except Exception:
        pass
    return redirect('dashboard_admin')

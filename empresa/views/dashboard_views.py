from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.db.models import Sum, Count, Q
from django.utils import timezone
from datetime import timedelta
from decimal import Decimal
from empresa.models import Empresa, Sucursal
from inventario.models import Producto, Compra, Venta, Kardex
from usuario.models import Empleado, Cliente, Proveedor
from caja.models import Caja

@login_required
def dashboard_admin(request):
    # Solo para superusuarios (puedes cambiarlo)
    if not request.user.is_superuser:
        return render(request, '403.html', status=403)

    hoy = timezone.now()
    inicio_mes = hoy.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    inicio_semana = hoy - timedelta(days=hoy.weekday())  # Lunes de esta semana

    # ========== 1. MÉTRICAS PRINCIPALES ==========
    total_empresas = Empresa.objects.filter(estado=True).count()
    total_sucursales = Sucursal.objects.filter(estado=True).count()
    total_productos = Producto.objects.filter(estado=True).count()
    total_clientes = Cliente.objects.filter(estado=True).count()
    total_proveedores = Proveedor.objects.filter(estado=True).count()
    total_empleados = Empleado.objects.filter(estado=True).count()
    total_cajas = Caja.objects.filter(estado=True).count()

    # ========== 2. VENTAS Y COMPRAS DEL MES ==========
    ventas_mes = Venta.objects.filter(fecha_crea__gte=inicio_mes, estado='FACTURADA')
    total_ventas_mes = ventas_mes.count()
    monto_ventas_mes = ventas_mes.aggregate(total=Sum('total'))['total'] or 0

    compras_mes = Compra.objects.filter(fecha_crea__gte=inicio_mes, estado='PROCESADA')
    total_compras_mes = compras_mes.count()
    monto_compras_mes = compras_mes.aggregate(total=Sum('total'))['total'] or 0

    # ========== 3. INGRESOS Y GASTOS TOTALES ==========
    ingresos_totales = Venta.objects.filter(estado='FACTURADA').aggregate(total=Sum('total'))['total'] or 0
    gastos_totales = Compra.objects.filter(estado='PROCESADA').aggregate(total=Sum('total'))['total'] or 0
    beneficio = ingresos_totales - gastos_totales

    # ========== 4. META DE VENTAS (ejemplo: objetivo mensual) ==========
    meta_ventas = Decimal('100000.00')  # Objetivo de ventas del mes
    porcentaje_meta = (monto_ventas_mes / meta_ventas * 100) if meta_ventas else 0
    status_meta = 'success' if porcentaje_meta >= 70 else 'warning' if porcentaje_meta >= 40 else 'danger'

    # ========== 5. TENDENCIA DE VENTAS (últimos 7 días) ==========
    dias = []
    ventas_dia = []
    for i in range(6, -1, -1):
        dia = hoy - timedelta(days=i)
        inicio_dia = dia.replace(hour=0, minute=0, second=0, microsecond=0)
        fin_dia = dia.replace(hour=23, minute=59, second=59, microsecond=999999)
        total_dia = Venta.objects.filter(
            fecha_crea__range=(inicio_dia, fin_dia),
            estado='FACTURADA'
        ).aggregate(total=Sum('total'))['total'] or 0
        dias.append(dia.strftime('%d/%m'))
        ventas_dia.append(float(total_dia))

    # ========== 6. PRODUCTOS MÁS VENDIDOS ==========
    from django.db.models import Sum as SumModel
    top_productos = Venta.objects.filter(estado='FACTURADA').values(
        'detalles__producto_id', 'detalles__nombre_producto'
    ).annotate(
        total_vendido=SumModel('detalles__cantidad'),
        total_ingresos=SumModel('detalles__total_venta')
    ).order_by('-total_vendido')[:5]

    # ========== 7. ÚLTIMAS VENTAS ==========
    ultimas_ventas = Venta.objects.filter(estado='FACTURADA').order_by('-fecha_crea')[:8]

    # ========== 8. ALERTAS ==========
    alertas = []
    # Productos con stock bajo (menos del 20% del stock máximo)
    productos_bajo_stock = Producto.objects.filter(
        estado=True,
        stock__lte=0.2 
    )[:5]
    if productos_bajo_stock:
        alertas.append({
            'tipo': 'warning',
            'mensaje': f'⚠️ {productos_bajo_stock.count()} productos tienen stock bajo. Revise el inventario.'
        })
    # Ventas del mes vs mes anterior
    mes_anterior = inicio_mes - timedelta(days=1)
    mes_anterior_inicio = mes_anterior.replace(day=1)
    ventas_mes_anterior = Venta.objects.filter(
        fecha_crea__range=(mes_anterior_inicio, inicio_mes - timedelta(seconds=1)),
        estado='FACTURADA'
    ).aggregate(total=Sum('total'))['total'] or 0
    if ventas_mes_anterior > 0:
        crecimiento = (monto_ventas_mes - ventas_mes_anterior) / ventas_mes_anterior * 100
        if crecimiento < -10:
            alertas.append({
                'tipo': 'danger',
                'mensaje': f'📉 Las ventas cayeron un {abs(crecimiento):.1f}% respecto al mes anterior.'
            })
        elif crecimiento > 20:
            alertas.append({
                'tipo': 'success',
                'mensaje': f'📈 Las ventas crecieron un {crecimiento:.1f}% respecto al mes anterior.'
            })

    # ========== 9. CONTEXTO ==========
    context = {
        # Métricas generales
        'total_empresas': total_empresas,
        'total_sucursales': total_sucursales,
        'total_productos': total_productos,
        'total_clientes': total_clientes,
        'total_proveedores': total_proveedores,
        'total_empleados': total_empleados,
        'total_cajas': total_cajas,

        # Ventas y compras del mes
        'total_ventas_mes': total_ventas_mes,
        'monto_ventas_mes': monto_ventas_mes,
        'total_compras_mes': total_compras_mes,
        'monto_compras_mes': monto_compras_mes,

        # Financiero
        'ingresos_totales': ingresos_totales,
        'gastos_totales': gastos_totales,
        'beneficio': beneficio,
        'meta_ventas': meta_ventas,
        'porcentaje_meta': porcentaje_meta,
        'status_meta': status_meta,

        # Gráficos
        'dias': dias,
        'ventas_dia': ventas_dia,

        # Top productos
        'top_productos': top_productos,

        # Últimas ventas
        'ultimas_ventas': ultimas_ventas,

        # Alertas
        'alertas': alertas,
    }
    return render(request, 'dashboard_admin.html', context)
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, permission_required
from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.db.models import Sum
from django.http import JsonResponse
from django.utils import timezone
from datetime import timedelta
from decimal import Decimal
import json
import os
from django.conf import settings
from django.template.loader import render_to_string
from xhtml2pdf import pisa

from io import BytesIO
from django.core.files.base import ContentFile

from .models import Venta, VentaDetalle, Pago, DetallePago
from caja.models import Caja, CajaMovimiento
from usuario.models import Cliente, Empresa
from inventario.models import Producto, BodegaProducto, Bodega, Kardex
from auditoria.models import Auditoria
from usuario.models import Empleado
from .forms import VentaForm
from empresa.models import ConfiguracionEmpresa


def _requiere_empleado(request):
    """True si el usuario es superusuario o es un empleado registrado."""
    if request.user.is_superuser:
        return True
    try:
        return request.user.empleado is not None
    except Exception:
        return False


def _get_venta_scoped(request, pk, **extra):
    """Obtiene una venta verificando que el usuario (no superusuario) sea quien la registro."""
    venta = get_object_or_404(Venta, pk=pk, **extra)
    if request.user.is_superuser:
        return venta
    try:
        empleado = request.user.empleado
        if empleado is not None and venta.usuario_id == empleado.id:
            return venta
    except Exception:
        pass
    raise PermissionDenied('No tienes acceso a esta venta.')

def _obtener_config_credito(empresa_id):
    defaults = {'entrada_pct': Decimal(20), 'interes': Decimal(5), 'cuotas': 6}
    if not empresa_id:
        return defaults
    for key, field in [('ENTRADA', 'entrada_pct'), ('INTERES', 'interes'), ('CUOTAS', 'cuotas')]:
        try:
            ce = ConfiguracionEmpresa.objects.filter(
                empresa_id=empresa_id, configuracion__descripcion=key, estado=True
            ).first()
            if ce and ce.valor:
                val = ce.valor.replace(',', '.')
                if field == 'cuotas':
                    defaults[field] = int(Decimal(val))
                else:
                    defaults[field] = Decimal(val)
        except Exception:
            pass
    return defaults

def generar_numero_comprobante():
    from datetime import datetime
    ahora = datetime.now()
    prefijo = f"FAC-{ahora.strftime('%Y%m%d')}"
    ultimo = Venta.objects.filter(numero_comprobante__startswith=prefijo).order_by('-id').first()
    if ultimo:
        num = int(ultimo.numero_comprobante.split('-')[-1]) + 1
    else:
        num = 1
    return f"{prefijo}-{str(num).zfill(6)}"

def generar_numero_proforma():
    from datetime import datetime
    ahora = datetime.now()
    prefijo = f"PRO-{ahora.strftime('%Y%m%d')}"
    ultimo = Venta.objects.filter(numero_comprobante__startswith=prefijo).order_by('-id').first()
    if ultimo:
        num = int(ultimo.numero_comprobante.split('-')[-1]) + 1
    else:
        num = 1
    return f"{prefijo}-{str(num).zfill(6)}"

def generar_contrato_pdf(venta, cliente, empresa, pago=None):
    if pago is None:
        pago = getattr(venta, 'credito', None)

    context = {
        'venta': venta,
        'cliente': cliente,
        'empresa': empresa,
        'detalles': venta.detalles.all(),
        'pago': pago,
        'fecha': timezone.now(),
    }
    html_string = render_to_string('contrato_pdf.html', context)
    result = BytesIO()
    pdf = pisa.pisaDocument(BytesIO(html_string.encode('UTF-8')), result)
    if pdf.err:
        return None
    return ContentFile(result.getvalue(), f'contrato_{venta.numero_comprobante}.pdf')

def generar_factura_pdf(venta, cliente, empresa):
    context = {
        'venta': venta,
        'cliente': cliente,
        'empresa': empresa,
        'detalles': venta.detalles.all(),
        'fecha': timezone.now(),
    }
    html_string = render_to_string('factura_pdf.html', context)
    result = BytesIO()
    pdf = pisa.pisaDocument(BytesIO(html_string.encode('UTF-8')), result)
    if pdf.err:
        return None
    return ContentFile(result.getvalue(), f'factura_{venta.numero_comprobante}.pdf')

def generar_proforma_pdf(venta, cliente, empresa):
    context = {
        'venta': venta,
        'cliente': cliente,
        'empresa': empresa,
        'detalles': venta.detalles.all(),
        'fecha': timezone.now(),
    }
    html_string = render_to_string('proforma_pdf.html', context)
    result = BytesIO()
    pdf = pisa.pisaDocument(BytesIO(html_string.encode('UTF-8')), result)
    if pdf.err:
        return None
    return ContentFile(result.getvalue(), f'proforma_{venta.numero_comprobante}.pdf')

def generar_pagare_pdf(cuota, pago, venta, cliente, empresa):
    context = {
        'cuota': cuota,
        'pago': pago,
        'venta': venta,
        'cliente': cliente,
        'empresa': empresa,
        'detalles': venta.detalles.all(),
        'monto_pagado': cuota.monto_pagado,
        'fecha': timezone.now(),
    }
    html_string = render_to_string('pagare_pdf.html', context)
    result = BytesIO()
    pdf = pisa.pisaDocument(BytesIO(html_string.encode('UTF-8')), result)
    if pdf.err:
        return None
    return ContentFile(result.getvalue(), f'pagare_{venta.numero_comprobante}_cuota{cuota.numero_cuota}.pdf')

@login_required
@permission_required('ventas.view_venta', raise_exception=True)
def generar_contrato_pdf_view(request, pk):
    venta = _get_venta_scoped(request, pk)
    try:
        cliente = venta.cliente
        empresa = Empresa.objects.first()
        pago = venta.credito
    except Exception:
        messages.error(request, 'No se pudo obtener los datos para el contrato.')
        return redirect('venta_detail', pk=pk)

    if not pago.contrato_pdf:
        pdf_file = generar_contrato_pdf(venta, cliente, empresa, pago)
        if not pdf_file:
            messages.error(request, 'Error al generar el contrato PDF.')
            return redirect('venta_detail', pk=pk)
        pago.contrato_pdf.save(pdf_file.name, pdf_file, save=True)

    return redirect(f"{request.path.replace('/contrato/', '/')}?show=contrato")

@login_required
@permission_required('ventas.view_venta', raise_exception=True)
def venta_list(request):
    qs = Venta.objects.select_related('cliente', 'usuario')
    if not request.user.is_superuser:
        try:
            empleado = request.user.empleado
        except (Empleado.DoesNotExist, AttributeError):
            messages.warning(request, 'Tu usuario no está vinculado a un empleado.')
            return render(request, 'venta_list.html', {'ventas': []})
        qs = qs.filter(usuario=empleado)
    ventas = qs.order_by('-fecha').all()
    return render(request, 'venta_list.html', {'ventas': ventas})

@login_required
@permission_required('ventas.view_venta', raise_exception=True)
def venta_detail(request, pk):
    venta = _get_venta_scoped(request, pk)
    return render(request, 'venta_detail.html', {'venta': venta})

@login_required
@permission_required('ventas.add_venta', raise_exception=True)
def venta_create(request):
    es_admin = request.user.is_superuser or request.user.groups.filter(name='Admin').exists()
    if es_admin:
        messages.info(request, 'Los administradores solo pueden ver las ventas, no crearlas.')
        return redirect('venta_list')

    try:
        empleado = request.user.empleado
    except (Empleado.DoesNotExist, AttributeError):
        messages.error(request, 'Tu usuario no esta vinculado a un empleado.')
        return redirect('venta_list')

    caja = Caja.objects.filter(empleado=empleado, estado=True, estado_caja=True).first()
    if not caja:
        tiene_caja = Caja.objects.filter(empleado=empleado, estado=True).exists()
        if tiene_caja:
            messages.error(request, 'No tienes una caja abierta. Abre tu caja antes de realizar una venta.')
        else:
            messages.error(request, 'No tienes una caja asignada. Solicita al administrador que te asigne una caja.')
        return redirect('venta_list')

    sucursal = empleado.sucursal
    empresa_id = sucursal.empresa_id if sucursal else None
    empresa = Empresa.objects.filter(id=empresa_id).first() if empresa_id else None
    config = _obtener_config_credito(empresa_id)

    publico_general, _ = Cliente.objects.get_or_create(
        cedula='9999999999',
        defaults={
            'username': 'publico_general',
            'first_name': 'Publico',
            'last_name': 'General',
            'usuario_crea': request.user.id,
        }
    )

    es_proforma = request.POST.get('es_proforma') == 'on' if request.method == 'POST' else False

    if request.method == 'POST':
        form = VentaForm(request.POST)
        if form.is_valid():
            es_proforma = form.cleaned_data.get('es_proforma', False)
            observacion = form.cleaned_data.get('observacion', '')
            tipo_venta = form.cleaned_data.get('tipo_venta', 'CONTADO')
            metodo_pago = form.cleaned_data.get('metodo_pago', 'EFECTIVO')

            cliente_id = request.POST.get('cliente_id')
            if cliente_id:
                cliente = get_object_or_404(Cliente, pk=cliente_id, estado=True)
            else:
                cliente = publico_general

            productos_json = request.POST.get('productos_data', '[]')
            try:
                productos = json.loads(productos_json)
            except json.JSONDecodeError:
                messages.error(request, 'Datos de productos inválidos.')
                return render(request, 'venta_form.html', {
                    'form': form, 'caja': caja, 'publico_general': publico_general,
                    'config': config, 'es_proforma': es_proforma,
                })

            if not productos:
                messages.error(request, 'Debe agregar al menos un producto.')
                return render(request, 'venta_form.html', {
                    'form': form, 'caja': caja, 'publico_general': publico_general,
                    'config': config, 'es_proforma': es_proforma,
                })

            for item in productos:
                prod_sin_precio = get_object_or_404(Producto, pk=item['producto_id'], estado=True)
                if prod_sin_precio.precio_venta_cliente <= 0 or prod_sin_precio.precio_venta_distribuidor <= 0:
                    messages.error(
                        request,
                        f'El producto "{prod_sin_precio.nombre}" no tiene definido el precio de cliente y distribuidor, '
                        'no se puede vender. Defina sus precios antes de registrar la venta.'
                    )
                    return render(request, 'venta_form.html', {
                        'form': form, 'caja': caja, 'publico_general': publico_general,
                        'config': config, 'es_proforma': es_proforma,
                    })

            form_ctx = {
                'form': form, 'caja': caja, 'publico_general': publico_general,
                'config': config, 'es_proforma': es_proforma,
            }

            monto_pagado_val = request.POST.get('monto_pagado', '0').strip()
            monto_pagado = Decimal(monto_pagado_val) if monto_pagado_val else Decimal('0')

            with transaction.atomic():
                subtotal = Decimal(0)
                for item in productos:
                    prod = get_object_or_404(Producto, pk=item['producto_id'], estado=True)
                    cant = Decimal(str(item['cantidad']))
                    precio_unit = Decimal(str(item['precio']))
                    subtotal += cant * precio_unit
                total = subtotal

                if es_proforma:
                    if tipo_venta == 'CREDITO':
                        if cliente == publico_general:
                            messages.error(request, 'Las proformas a crédito requieren un cliente real.')
                            return render(request, 'venta_form.html', form_ctx)

                    venta = Venta(
                        usuario=empleado,
                        caja=None,
                        cliente=cliente,
                        tipo_venta=tipo_venta,
                        metodo_pago=metodo_pago,
                        subtotal=subtotal,
                        total=total,
                        observacion=observacion,
                        fecha=timezone.now(),
                        estado='PROFORMA',
                        numero_comprobante=generar_numero_proforma(),
                    )
                    venta.save()

                    for item in productos:
                        prod = get_object_or_404(Producto, pk=item['producto_id'], estado=True)
                        cant = Decimal(str(item['cantidad']))
                        precio_unit = Decimal(str(item['precio']))
                        VentaDetalle.objects.create(
                            venta=venta, producto=prod, nombre_producto=prod.nombre,
                            cantidad=cant, precio_compra=prod.precio_compra,
                            precio_unitario=precio_unit, subtotal=cant * precio_unit,
                        )

                    if tipo_venta == 'CREDITO':
                        config_credito = _obtener_config_credito(empresa_id)
                        interes_anual = config_credito.get('interes', Decimal('5'))
                        num_cuotas = config_credito.get('cuotas', 6)

                        entrada_calc = total * interes_anual * num_cuotas / Decimal('1200')
                        entrada_min = total * Decimal('50') / Decimal('100')
                        entrada = max(entrada_calc, entrada_min)
                        saldo_financiado = total - entrada

                        if interes_anual > 0 and num_cuotas > 0:
                            i = (interes_anual / Decimal(100)) / Decimal(12)
                            if i > 0:
                                factor = pow(1 + i, num_cuotas)
                                monto_cuota = saldo_financiado * i * factor / (factor - 1)
                            else:
                                monto_cuota = saldo_financiado / num_cuotas
                        else:
                            monto_cuota = saldo_financiado / num_cuotas if num_cuotas > 0 else Decimal(0)

                        monto_total_credito = monto_cuota * num_cuotas
                        fecha_inicio = timezone.now().date()
                        fecha_fin = fecha_inicio + timedelta(days=num_cuotas * 30)

                        Pago.objects.create(
                            venta=venta, forma_pago='CREDITO', entrada=entrada,
                            saldo_financiado=saldo_financiado,
                            porcentaje_interes=interes_anual, numero_cuotas=num_cuotas,
                            monto_cuota=monto_cuota, monto_total=monto_total_credito,
                            fecha_inicio=fecha_inicio, fecha_fin=fecha_fin,
                            estado='PENDIENTE', usuario_crea=request.user.id,
                        )

                    Auditoria.objects.create(
                        tabla_afectada='venta', operacion='CREATE',
                        registro_id=venta.id,
                        datos_nuevos={'numero_comprobante': venta.numero_comprobante, 'total': str(total)},
                        usuario_crea=request.user.id,
                        descripcion=f'Proforma {venta.numero_comprobante} creada',
                    )

                    if empresa:
                        pdf = generar_proforma_pdf(venta, cliente, empresa)
                        if pdf:
                            venta.factura_pdf.save(pdf.name, pdf, save=True)

                    messages.success(request, f'Proforma {venta.numero_comprobante} creada exitosamente.')
                    return redirect('venta_detail', pk=venta.id)

                if not caja:
                    messages.error(request, 'No tienes una caja abierta. Abre una caja para registrar ventas.')
                    return render(request, 'venta_form.html', form_ctx)

                if tipo_venta == 'CREDITO':
                    if total < 100:
                        messages.error(request, 'Las ventas a crédito requieren un monto mínimo de $100.')
                        return render(request, 'venta_form.html', form_ctx)
                    if cliente == publico_general:
                        messages.error(request, 'No se puede realizar una venta a crédito con el cliente "Público General".')
                        return render(request, 'venta_form.html', form_ctx)
                    if not cliente.acepta_credito:
                        messages.error(request, f'{cliente.get_full_name()} no acepta ventas a crédito.')
                        return render(request, 'venta_form.html', form_ctx)
                    if not cliente.estado_credito:
                        messages.error(request, f'{cliente.get_full_name()} esta bloqueado para compras a crédito.')
                        return render(request, 'venta_form.html', form_ctx)
                    saldo_actual = Pago.objects.filter(
                        venta__cliente=cliente, estado__in=['PENDIENTE', 'PAGANDO', 'VENCIDO']
                    ).aggregate(total=Sum('saldo_financiado'))['total'] or Decimal('0')
                    saldo_actual += total
                    if cliente.limite_credito > 0 and saldo_actual > cliente.limite_credito:
                        disponible = cliente.limite_credito - (saldo_actual - total)
                        messages.error(request, f'{cliente.get_full_name()} excede su límite de crédito (${cliente.limite_credito}). Disponible: ${disponible}.')
                        return render(request, 'venta_form.html', form_ctx)

                if tipo_venta == 'CONTADO' and monto_pagado < total:
                    messages.error(request, 'El monto pagado es menor al total de la venta.')
                    return render(request, 'venta_form.html', form_ctx)

                if monto_pagado < 0:
                    messages.error(request, 'El monto pagado no puede ser negativo.')
                    return render(request, 'venta_form.html', form_ctx)

                detalles_data = []
                if sucursal:
                    bodegas_sucursal = list(Bodega.objects.filter(sucursal=sucursal, estado=True))
                else:
                    bodegas_sucursal = list(Bodega.objects.filter(estado=True))
                bodega_ids = [b.id for b in bodegas_sucursal]
                bodega_referencia = bodegas_sucursal[0] if bodegas_sucursal else None

                for item in productos:
                    prod = get_object_or_404(Producto, pk=item['producto_id'], estado=True)
                    cant = Decimal(str(item['cantidad']))
                    precio_unit = Decimal(str(item['precio']))
                    subtotal_det = cant * precio_unit

                    bodegas_producto = list(
                        BodegaProducto.objects.filter(
                            bodega_id__in=bodega_ids, producto=prod, estado=True,
                        ).order_by('-stock')
                    ) if bodega_ids else []

                    stock_disponible = sum(bp.stock for bp in bodegas_producto) if bodegas_producto else prod.stock

                    if cant > stock_disponible:
                        messages.error(request, f'Stock insuficiente para {prod.nombre} ({stock_disponible} disponibles).')
                        return render(request, 'venta_form.html', form_ctx)

                    restante = cant
                    deducciones = []
                    for bp in bodegas_producto:
                        if restante <= 0:
                            break
                        tomar = bp.stock if bp.stock <= restante else restante
                        if tomar > 0:
                            deducciones.append((bp, tomar))
                            restante -= tomar

                    detalles_data.append({
                        'producto': prod, 'cantidad': cant, 'precio_unitario': precio_unit,
                        'subtotal': subtotal_det, 'precio_compra': prod.precio_compra,
                        'deducciones': deducciones,
                    })

                venta = Venta(
                    usuario=empleado, caja=caja, cliente=cliente,
                    tipo_venta=tipo_venta, metodo_pago=metodo_pago,
                    subtotal=subtotal, total=total, observacion=observacion,
                    fecha=timezone.now(), estado='REGISTRADA',
                    numero_comprobante=generar_numero_comprobante(),
                )
                venta.save()

                Auditoria.objects.create(
                    tabla_afectada='venta', operacion='CREATE',
                    registro_id=venta.id,
                    datos_nuevos={'numero_comprobante': venta.numero_comprobante, 'total': str(total)},
                    usuario_crea=request.user.id,
                    descripcion=f'Venta {venta.numero_comprobante} creada',
                )

                for det in detalles_data:
                    prod = det['producto']
                    VentaDetalle.objects.create(
                        venta=venta, producto=prod, nombre_producto=prod.nombre,
                        cantidad=det['cantidad'], precio_compra=det['precio_compra'],
                        precio_unitario=det['precio_unitario'], subtotal=det['subtotal'],
                    )
                    if det['deducciones']:
                        for bp, cantidad_tomada in det['deducciones']:
                            bp.stock -= int(cantidad_tomada)
                            bp.save()
                            Kardex.objects.create(
                                bodega_codigo=bp.bodega_id, venta_codigo=venta.id,
                                producto_codigo=prod.id, tipo_movimiento='S',
                                detalle=f'Venta {venta.numero_comprobante}',
                                cantidad_salida=cantidad_tomada,
                                costo_unitario_salida=det['precio_compra'],
                                costo_total_salida=cantidad_tomada * det['precio_compra'],
                                estado='REGISTRADA', usuario_crea=request.user.id,
                                usuario_actualiza=request.user.id,
                            )
                    else:
                        Kardex.objects.create(
                            bodega_codigo=bodega_referencia.id if bodega_referencia else None,
                            venta_codigo=venta.id, producto_codigo=prod.id,
                            tipo_movimiento='S', detalle=f'Venta {venta.numero_comprobante}',
                            cantidad_salida=det['cantidad'],
                            costo_unitario_salida=det['precio_compra'],
                            costo_total_salida=det['cantidad'] * det['precio_compra'],
                            estado='REGISTRADA', usuario_crea=request.user.id,
                            usuario_actualiza=request.user.id,
                        )
                    prod.stock -= det['cantidad']
                    prod.save()

                if tipo_venta == 'CONTADO':
                    CajaMovimiento.objects.create(
                        caja=caja, motivo=f'Venta {venta.numero_comprobante}',
                        detalle='Venta al contado', monto=total,
                        tipo='VENTA', forma_pago=metodo_pago,
                        saldo_anterior_efectivo=caja.efectivo,
                        saldo_anterior_transferencia=caja.transferencia,
                        saldo_anterior_cheque=caja.cheque,
                        usuario_crea=request.user.id,
                    )
                    if metodo_pago == 'EFECTIVO':
                        caja.efectivo += total
                    elif metodo_pago == 'TRANSFERENCIA':
                        caja.transferencia += total
                    elif metodo_pago == 'CHEQUE':
                        caja.cheque += total
                    caja.monto_total = caja.efectivo + caja.transferencia + caja.cheque
                    caja.save()

                elif tipo_venta == 'CREDITO':
                    config_credito = _obtener_config_credito(empresa_id)
                    interes_anual = config_credito.get('interes', Decimal('5'))
                    num_cuotas = config_credito.get('cuotas', 6)

                    if num_cuotas <= 3:
                        entrada_pct = Decimal('30')
                    elif num_cuotas <= 6:
                        entrada_pct = Decimal('50')
                    elif num_cuotas <= 12:
                        entrada_pct = Decimal('60')
                    else:
                        entrada_pct = Decimal('70')
                    entrada = total * entrada_pct / Decimal('100')
                    saldo_financiado = total - entrada

                    if interes_anual > 0 and num_cuotas > 0:
                        i = (interes_anual / Decimal(100)) / Decimal(12)
                        if i > 0:
                            factor = pow(1 + i, num_cuotas)
                            monto_cuota = saldo_financiado * i * factor / (factor - 1)
                        else:
                            monto_cuota = saldo_financiado / num_cuotas
                    else:
                        monto_cuota = saldo_financiado / num_cuotas if num_cuotas > 0 else Decimal(0)

                    monto_total_credito = monto_cuota * num_cuotas
                    fecha_inicio = timezone.now().date()
                    fecha_fin = fecha_inicio + timedelta(days=num_cuotas * 30)

                    pago = Pago.objects.create(
                        venta=venta, forma_pago='CREDITO', entrada=entrada,
                        saldo_financiado=saldo_financiado,
                        porcentaje_interes=interes_anual, numero_cuotas=num_cuotas,
                        monto_cuota=monto_cuota, monto_total=monto_total_credito,
                        fecha_inicio=fecha_inicio, fecha_fin=fecha_fin,
                        estado='PENDIENTE', usuario_crea=request.user.id,
                    )

                    for ci in range(1, num_cuotas + 1):
                        DetallePago.objects.create(
                            pago=pago, numero_cuota=ci,
                            fecha_vencimiento=fecha_inicio + timedelta(days=30 * ci),
                            monto_cuota=monto_cuota, estado='PENDIENTE',
                            usuario_crea=request.user.id,
                        )

                    if entrada > 0:
                        DetallePago.objects.create(
                            pago=pago, numero_cuota=0,
                            fecha_vencimiento=timezone.now().date(),
                            fecha_pago=timezone.now().date(),
                            monto_cuota=entrada,
                            monto_pagado=entrada,
                            estado='PAGADO',
                            observacion='Pago inicial (entrada)',
                            usuario_crea=request.user.id,
                        )
                        CajaMovimiento.objects.create(
                            caja=caja,
                            motivo=f'Entrada crédito venta {venta.numero_comprobante}',
                            monto=entrada, tipo='VENTA', forma_pago=metodo_pago,
                            saldo_anterior_efectivo=caja.efectivo,
                            saldo_anterior_transferencia=caja.transferencia,
                            saldo_anterior_cheque=caja.cheque,
                            usuario_crea=request.user.id,
                        )
                        if metodo_pago == 'EFECTIVO':
                            caja.efectivo += entrada
                        elif metodo_pago == 'TRANSFERENCIA':
                            caja.transferencia += entrada
                        elif metodo_pago == 'CHEQUE':
                            caja.cheque += entrada
                        caja.monto_total = caja.efectivo + caja.transferencia + caja.cheque
                        caja.save()

                    if cliente != publico_general and empresa:
                        pdf_file = generar_contrato_pdf(venta, cliente, empresa, pago=pago)
                        if pdf_file:
                            pago.contrato_pdf.save(pdf_file.name, pdf_file, save=True)

                if empresa:
                    if tipo_venta == 'CONTADO':
                        pdf_factura = generar_factura_pdf(venta, cliente, empresa)
                        if pdf_factura:
                            venta.factura_pdf.save(pdf_factura.name, pdf_factura, save=True)

                messages.success(request, f'Venta {venta.numero_comprobante} registrada exitosamente.')
                return redirect('venta_detail', pk=venta.id)
    else:
        form = VentaForm(initial={'metodo_pago': 'EFECTIVO'})

    context = {
        'form': form,
        'caja': caja,
        'publico_general': publico_general,
        'config': config,
        'es_proforma': False,
    }
    return render(request, 'venta_form.html', context)


@login_required
@permission_required('ventas.add_venta', raise_exception=True)
def convertir_proforma_a_venta(request, pk):
    venta = _get_venta_scoped(request, pk, estado='PROFORMA')
    es_admin = request.user.is_superuser or request.user.groups.filter(name='Admin').exists()
    if es_admin:
        messages.info(request, 'Los administradores solo pueden ver las ventas, no crearlas.')
        return redirect('venta_detail', pk=pk)

    try:
        empleado = request.user.empleado
    except (Empleado.DoesNotExist, AttributeError):
        messages.error(request, 'Tu usuario no esta vinculado a un empleado.')
        return redirect('venta_list')

    caja = Caja.objects.filter(empleado=empleado, estado=True, estado_caja=True).first()
    if not caja:
        messages.error(request, 'No tienes una caja abierta. Abre una caja para convertir la proforma.')
        return redirect('venta_detail', pk=pk)

    sucursal = empleado.sucursal
    empresa_id = sucursal.empresa_id if sucursal else None
    empresa = Empresa.objects.filter(id=empresa_id).first() if empresa_id else None

    publico_general = Cliente.objects.filter(cedula='9999999999').first()

    if request.method == 'POST':
        tipo_venta = request.POST.get('tipo_venta', 'CONTADO')
        metodo_pago = request.POST.get('metodo_pago', 'EFECTIVO')
        cliente_id = request.POST.get('cliente_id')
        monto_pagado_val = request.POST.get('monto_pagado', '0').strip()
        monto_pagado = Decimal(monto_pagado_val) if monto_pagado_val else Decimal('0')

        if cliente_id:
            cliente = get_object_or_404(Cliente, pk=cliente_id, estado=True)
        else:
            cliente = publico_general

        total = venta.total

        if tipo_venta == 'CREDITO':
            if total < 100:
                messages.error(request, 'Las ventas a crédito requieren un monto mínimo de $100.')
                return redirect('venta_detail', pk=pk)
            if cliente == publico_general:
                messages.error(request, 'No se puede realizar una venta a crédito con "Público General".')
                return redirect('venta_detail', pk=pk)
            if not cliente.acepta_credito:
                messages.error(request, f'{cliente.get_full_name()} no acepta ventas a crédito.')
                return redirect('venta_detail', pk=pk)
            if not cliente.estado_credito:
                messages.error(request, f'{cliente.get_full_name()} esta bloqueado para compras a crédito.')
                return redirect('venta_detail', pk=pk)
            saldo_actual = Pago.objects.filter(
                venta__cliente=cliente, estado__in=['PENDIENTE', 'PAGANDO', 'VENCIDO']
            ).aggregate(total=Sum('saldo_financiado'))['total'] or Decimal('0')
            saldo_actual += total
            if cliente.limite_credito > 0 and saldo_actual > cliente.limite_credito:
                disponible = cliente.limite_credito - (saldo_actual - total)
                messages.error(request, f'{cliente.get_full_name()} excede su límite de crédito (${cliente.limite_credito}). Disponible: ${disponible}.')
                return redirect('venta_detail', pk=pk)

        if tipo_venta == 'CONTADO' and monto_pagado < total:
            messages.error(request, 'El monto pagado es menor al total de la venta.')
            return redirect('venta_detail', pk=pk)

        with transaction.atomic():
            if sucursal:
                bodegas_sucursal = list(Bodega.objects.filter(sucursal=sucursal, estado=True))
            else:
                bodegas_sucursal = list(Bodega.objects.filter(estado=True))
            bodega_ids = [b.id for b in bodegas_sucursal]
            bodega_referencia = bodegas_sucursal[0] if bodegas_sucursal else None

            for det in venta.detalles.all():
                prod = det.producto
                cant = det.cantidad
                bodegas_producto = list(
                    BodegaProducto.objects.filter(
                        bodega_id__in=bodega_ids, producto=prod, estado=True,
                    ).order_by('-stock')
                ) if bodega_ids else []

                stock_disponible = sum(bp.stock for bp in bodegas_producto) if bodegas_producto else prod.stock
                if cant > stock_disponible:
                    messages.error(request, f'Stock insuficiente para {prod.nombre} ({stock_disponible} disponibles).')
                    return redirect('venta_detail', pk=pk)

                restante = cant
                for bp in bodegas_producto:
                    if restante <= 0:
                        break
                    tomar = bp.stock if bp.stock <= restante else restante
                    if tomar > 0:
                        bp.stock -= int(tomar)
                        bp.save()
                        restante -= tomar
                        Kardex.objects.create(
                            bodega_codigo=bp.bodega_id, venta_codigo=venta.id,
                            producto_codigo=prod.id, tipo_movimiento='S',
                            detalle=f'Venta {venta.numero_comprobante} (convertida de proforma)',
                            cantidad_salida=tomar, costo_unitario_salida=det.precio_compra,
                            costo_total_salida=tomar * det.precio_compra,
                            estado='REGISTRADA', usuario_crea=request.user.id,
                            usuario_actualiza=request.user.id,
                        )
                prod.stock -= cant
                prod.save()

            comprobante = generar_numero_comprobante()
            Venta.objects.filter(pk=venta.pk).update(
                cliente=cliente, tipo_venta=tipo_venta, metodo_pago=metodo_pago,
                estado='REGISTRADA', caja=caja, numero_comprobante=comprobante,
            )
            venta.refresh_from_db()

            Auditoria.objects.create(
                tabla_afectada='venta', operacion='UPDATE',
                registro_id=venta.id,
                datos_nuevos={'numero_comprobante': comprobante, 'estado': 'REGISTRADA'},
                usuario_crea=request.user.id,
                descripcion=f'Proforma {venta.numero_comprobante} convertida a venta',
            )

            if tipo_venta == 'CONTADO':
                CajaMovimiento.objects.create(
                    caja=caja, motivo=f'Venta {venta.numero_comprobante}',
                    detalle='Venta al contado (proforma convertida)', monto=total,
                    tipo='VENTA', forma_pago=metodo_pago,
                    saldo_anterior_efectivo=caja.efectivo,
                    saldo_anterior_transferencia=caja.transferencia,
                    saldo_anterior_cheque=caja.cheque,
                    usuario_crea=request.user.id,
                )
                if metodo_pago == 'EFECTIVO':
                    caja.efectivo += total
                elif metodo_pago == 'TRANSFERENCIA':
                    caja.transferencia += total
                elif metodo_pago == 'CHEQUE':
                    caja.cheque += total
                caja.monto_total = caja.efectivo + caja.transferencia + caja.cheque
                caja.save()

            elif tipo_venta == 'CREDITO':
                config_credito = _obtener_config_credito(empresa_id)
                interes_anual = config_credito.get('interes', Decimal('5'))
                num_cuotas = config_credito.get('cuotas', 6)

                if num_cuotas <= 3:
                    entrada_pct = Decimal('30')
                elif num_cuotas <= 6:
                    entrada_pct = Decimal('50')
                elif num_cuotas <= 12:
                    entrada_pct = Decimal('60')
                else:
                    entrada_pct = Decimal('70')
                entrada = total * entrada_pct / Decimal('100')
                saldo_financiado = total - entrada

                if interes_anual > 0 and num_cuotas > 0:
                    i = (interes_anual / Decimal(100)) / Decimal(12)
                    if i > 0:
                        factor = pow(1 + i, num_cuotas)
                        monto_cuota = saldo_financiado * i * factor / (factor - 1)
                    else:
                        monto_cuota = saldo_financiado / num_cuotas
                else:
                    monto_cuota = saldo_financiado / num_cuotas if num_cuotas > 0 else Decimal(0)

                monto_total_credito = monto_cuota * num_cuotas
                fecha_inicio = timezone.now().date()
                fecha_fin = fecha_inicio + timedelta(days=num_cuotas * 30)

                pago = Pago.objects.create(
                    venta=venta, forma_pago='CREDITO', entrada=entrada,
                    saldo_financiado=saldo_financiado,
                    porcentaje_interes=interes_anual, numero_cuotas=num_cuotas,
                    monto_cuota=monto_cuota, monto_total=monto_total_credito,
                    fecha_inicio=fecha_inicio, fecha_fin=fecha_fin,
                    estado='PENDIENTE', usuario_crea=request.user.id,
                )

                for ci in range(1, num_cuotas + 1):
                    DetallePago.objects.create(
                        pago=pago, numero_cuota=ci,
                        fecha_vencimiento=fecha_inicio + timedelta(days=30 * ci),
                        monto_cuota=monto_cuota, estado='PENDIENTE',
                        usuario_crea=request.user.id,
                    )

                if entrada > 0:
                    DetallePago.objects.create(
                        pago=pago, numero_cuota=0,
                        fecha_vencimiento=timezone.now().date(),
                        fecha_pago=timezone.now().date(),
                        monto_cuota=entrada,
                        monto_pagado=entrada,
                        estado='PAGADO',
                        observacion='Pago inicial (entrada)',
                        usuario_crea=request.user.id,
                    )
                    CajaMovimiento.objects.create(
                        caja=caja,
                        motivo=f'Entrada crédito venta {venta.numero_comprobante}',
                        monto=entrada, tipo='VENTA', forma_pago=metodo_pago,
                        saldo_anterior_efectivo=caja.efectivo,
                        saldo_anterior_transferencia=caja.transferencia,
                        saldo_anterior_cheque=caja.cheque,
                        usuario_crea=request.user.id,
                    )
                    if metodo_pago == 'EFECTIVO':
                        caja.efectivo += entrada
                    elif metodo_pago == 'TRANSFERENCIA':
                        caja.transferencia += entrada
                    elif metodo_pago == 'CHEQUE':
                        caja.cheque += entrada
                    caja.monto_total = caja.efectivo + caja.transferencia + caja.cheque
                    caja.save()

                if cliente != publico_general and empresa:
                    pdf_file = generar_contrato_pdf(venta, cliente, empresa, pago=pago)
                    if pdf_file:
                        pago.contrato_pdf.save(pdf_file.name, pdf_file, save=True)

            if empresa:
                if tipo_venta == 'CONTADO':
                    pdf_factura = generar_factura_pdf(venta, cliente, empresa)
                    if pdf_factura:
                        venta.factura_pdf.save(pdf_factura.name, pdf_factura, save=True)

        messages.success(request, f'Proforma convertida a venta {venta.numero_comprobante} exitosamente.')
        return redirect('venta_detail', pk=venta.id)

    return redirect('venta_detail', pk=pk)

def _stock_por_producto_sucursal(user):
    from teseracto.scope import get_sucursal_id
    sucursal_id = get_sucursal_id(user)
    bodegas = Bodega.objects.filter(estado=True)
    if sucursal_id is not None:
        bodegas = bodegas.filter(sucursal_id=sucursal_id)
    bodega_ids = list(bodegas.values_list('id', flat=True))
    stock_map = {}
    if bodega_ids:
        for bp in BodegaProducto.objects.filter(bodega_id__in=bodega_ids, estado=True):
            stock_map[bp.producto_id] = stock_map.get(bp.producto_id, 0) + bp.stock
    return stock_map

@login_required
def api_producto_codigo_barras(request):
    if not _requiere_empleado(request):
        return JsonResponse({'success': False, 'mensaje': 'No autorizado'}, status=403)
    codigo = request.GET.get('codigo', '')
    stock_map = _stock_por_producto_sucursal(request.user)
    try:
        producto = Producto.objects.get(codigo=codigo, estado=True)
        stock = stock_map.get(producto.id, producto.stock)
        data = {
            'id': producto.id,
            'nombre': producto.nombre,
            'codigo': producto.codigo,
            'precio': float(producto.precio_venta_cliente),
            'precio_cliente': float(producto.precio_venta_cliente),
            'precio_distribuidor': float(producto.precio_venta_distribuidor),
            'precio_oferta': float(producto.precio_venta_promocion),
            'stock': int(stock),
        }
        return JsonResponse({'success': True, 'producto': data})
    except Producto.DoesNotExist:
        return JsonResponse({'success': False, 'mensaje': 'Producto no encontrado'})

from usuario.forms import ClienteCrearForm
@login_required
def api_crear_cliente(request):
    if not _requiere_empleado(request):
        return JsonResponse({'error': 'No autorizado'}, status=403)
    if request.method == 'POST':
        form = ClienteCrearForm(request.POST)
        if form.is_valid():
            cliente = form.save(commit=False)
            cliente.usuario_crea = request.user.id
            cliente.set_password('cliente123')
            cliente.save()
            return JsonResponse({
                'success': True,
                'id': cliente.id,
                'texto': cliente.get_full_name()
            })
        else:
            return JsonResponse({'success': False, 'errors': form.errors.as_json()})
    return JsonResponse({'success': False})

@login_required
def api_buscar_cliente(request):
    if not _requiere_empleado(request):
        return JsonResponse({'error': 'No autorizado'}, status=403)
    q = request.GET.get('q', '')
    clientes = Cliente.objects.filter(
        first_name__icontains=q
    ) | Cliente.objects.filter(
        last_name__icontains=q
    ) | Cliente.objects.filter(
        cedula__icontains=q
    )
    clientes = clientes.filter(estado=True).distinct()[:20]
    data = [{'id': c.id, 'texto': f"{c.get_full_name()} ({c.cedula})"} for c in clientes]
    return JsonResponse(data, safe=False)

@login_required
def api_buscar_producto(request):
    if not _requiere_empleado(request):
        return JsonResponse({'error': 'No autorizado'}, status=403)
    q = request.GET.get('q', '')
    stock_map = _stock_por_producto_sucursal(request.user)
    productos = Producto.objects.filter(
        nombre__icontains=q
    ) | Producto.objects.filter(
        codigo__icontains=q
    )
    productos = productos.filter(estado=True).distinct()[:50]
    data = []
    for p in productos:
        stock = stock_map.get(p.id, p.stock)
        if stock <= 0:
            continue
        if p.precio_venta_cliente <= 0 or p.precio_venta_distribuidor <= 0:
            continue
        data.append({
            'id': p.id,
            'nombre': p.nombre,
            'codigo': p.codigo,
            'precio': float(p.precio_venta_cliente),
            'precio_cliente': float(p.precio_venta_cliente),
            'precio_distribuidor': float(p.precio_venta_distribuidor),
            'precio_oferta': float(p.precio_venta_promocion),
            'stock': int(stock),
        })
    return JsonResponse(data, safe=False)

@login_required
def api_registrar_pago_cuota(request):
    if request.method != 'POST':
        return JsonResponse({'error': 'Método no permitido'}, status=405)

    cuota_id = request.POST.get('cuota_id')
    monto_str = request.POST.get('monto_pagado', '0')
    observacion = request.POST.get('observacion', '')

    if not cuota_id:
        return JsonResponse({'error': 'Debe seleccionar una cuota'}, status=400)

    try:
        monto_pagado = Decimal(monto_str)
    except Exception:
        return JsonResponse({'error': 'Monto inválido'}, status=400)

    if monto_pagado <= 0:
        return JsonResponse({'error': 'El monto debe ser mayor a 0'}, status=400)

    try:
        cuota = DetallePago.objects.select_related('pago', 'pago__venta', 'pago__venta__caja').get(pk=cuota_id)
    except DetallePago.DoesNotExist:
        return JsonResponse({'error': 'Cuota no encontrada'}, status=404)

    if not request.user.is_superuser:
        try:
            empleado = request.user.empleado
            if empleado is None or cuota.pago.venta.usuario_id != empleado.id:
                return JsonResponse({'error': 'No autorizado para registrar este pago'}, status=403)
        except Exception:
            return JsonResponse({'error': 'No autorizado'}, status=403)

    if cuota.estado == 'PAGADO':
        return JsonResponse({'error': 'Esta cuota ya esta pagada'}, status=400)

    restante = cuota.monto_cuota - cuota.monto_pagado
    if monto_pagado > restante:
        monto_pagado = restante

    with transaction.atomic():
        cuota.monto_pagado += monto_pagado
        if cuota.monto_pagado >= cuota.monto_cuota:
            cuota.estado = 'PAGADO'
            cuota.fecha_pago = timezone.now().date()
        else:
            cuota.estado = 'PENDIENTE'
        cuota.usuario_actualiza = request.user.id
        cuota.save(update_fields=['monto_pagado', 'estado', 'fecha_pago', 'usuario_actualiza', 'fecha_actualiza'])

        pago = cuota.pago
        todas_pagadas = not pago.cuotas.filter(estado__in=['PENDIENTE', 'VENCIDO']).exists()
        if todas_pagadas:
            pago.estado = 'CANCELADO'
        else:
            hay_pagando = pago.cuotas.filter(monto_pagado__gt=0, estado='PENDIENTE').exists()
            if hay_pagando:
                pago.estado = 'PAGANDO'
        pago.usuario_actualiza = request.user.id
        pago.save(update_fields=['estado', 'usuario_actualiza', 'fecha_actualiza'])

        venta = pago.venta
        caja = venta.caja
        CajaMovimiento.objects.create(
            caja=caja,
            motivo=f'Pago cuota {cuota.numero_cuota} - Venta {venta.numero_comprobante}',
            detalle=f'Pago cuota {cuota.numero_cuota}' + (f' - {observacion}' if observacion else ''),
            monto=monto_pagado,
            tipo='VENTA',
            forma_pago='EFECTIVO',
            saldo_anterior_efectivo=caja.efectivo,
            saldo_anterior_transferencia=caja.transferencia,
            saldo_anterior_cheque=caja.cheque,
            usuario_crea=request.user.id,
        )
        caja.efectivo += monto_pagado
        caja.monto_total = caja.efectivo + caja.transferencia + caja.cheque
        caja.save(update_fields=['efectivo', 'monto_total', 'fecha_actualiza'])

        Auditoria.objects.create(
            tabla_afectada='detalle_pago',
            operacion='UPDATE',
            registro_id=cuota.id,
            datos_nuevos={'monto_pagado': str(cuota.monto_pagado), 'estado': cuota.estado},
            usuario_crea=request.user.id,
            descripcion=f'Pago de cuota {cuota.numero_cuota} de venta {venta.numero_comprobante} por ${monto_pagado}'
        )

        empresa = Empresa.objects.first()
        cliente = venta.cliente
        pagare_pdf = generar_pagare_pdf(cuota, pago, venta, cliente, empresa)
        if pagare_pdf:
            cuota.comprobante.save(pagare_pdf.name, pagare_pdf, save=True)

        if todas_pagadas and venta.estado == 'REGISTRADA':
            Venta.objects.filter(pk=venta.pk).update(estado='FACTURADA')
            if empresa and not venta.factura_pdf:
                pdf_file = generar_factura_pdf(venta, cliente, empresa)
                if pdf_file:
                    venta.factura_pdf.save(pdf_file.name, pdf_file, save=True)

    mensaje = f'Cuota {cuota.numero_cuota} pagada exitosamente.'
    if not todas_pagadas:
        mensaje += f' Restante: ${restante - monto_pagado:.2f}'
    else:
        mensaje = 'Todas las cuotas han sido pagadas. Crédito cancelado. Factura generada.'

    return JsonResponse({'success': True, 'mensaje': mensaje})


from django.http import HttpResponse

@login_required
@permission_required('ventas.view_venta', raise_exception=True)
def generar_factura_pdf_view(request, pk):
    venta = _get_venta_scoped(request, pk)
    try:
        cliente = venta.cliente
        empresa = Empresa.objects.first()
    except Exception:
        messages.error(request, 'No se pudo obtener los datos para la factura.')
        return redirect('venta_detail', pk=pk)

    if not venta.factura_pdf:
        if venta.estado == 'PROFORMA':
            pdf_file = generar_proforma_pdf(venta, cliente, empresa)
            filename = f'proforma_{venta.numero_comprobante}.pdf'
        else:
            pdf_file = generar_factura_pdf(venta, cliente, empresa)
            filename = f'factura_{venta.numero_comprobante}.pdf'

        if not pdf_file:
            messages.error(request, 'Error al generar el PDF.')
            return redirect('venta_detail', pk=pk)

        venta.factura_pdf.save(filename, pdf_file, save=True)

    show_type = 'proforma' if venta.estado == 'PROFORMA' else 'factura'
    return redirect(f"/ventas/{pk}/?show={show_type}")

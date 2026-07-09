from decimal import Decimal
from django.db import transaction
from .models import (Producto,
    Compra, CompraDetalle, DetallePagoCompra,
    Venta, VentaDetalle, Pago, DetallePago,
    BodegaProducto, Kardex
)

def calcular_precio_venta(producto, tipo_cliente):
    """Calcula precio de venta según tipo de cliente"""
    if tipo_cliente == 'CLIENTE':
        return producto.precio_venta_cliente
    elif tipo_cliente == 'DISTRIBUIDOR':
        return producto.precio_venta_distribuidor
    elif tipo_cliente == 'PROMOCION':
        return producto.precio_venta_promocion
    return producto.precio_venta_cliente


@transaction.atomic
def registrar_compra(compra_data, detalles_data, pagos_data, usuario_id):
    """Registra una compra completa con sus detalles y pagos"""
    # Crear compra
    compra = Compra.objects.create(
        codigo_compra=compra_data.get('codigo_compra'),
        proveedor_id=compra_data.get('proveedor_id'),
        usuario_codigo=usuario_id,
        numero_autorizacion=compra_data.get('numero_autorizacion', ''),
        estado_compra='REGISTRADA',
        base_imponible=compra_data.get('base_imponible', 0),
        impuesto_1=compra_data.get('impuesto_1', 0),
        impuesto_2=compra_data.get('impuesto_2', 0),
        impuesto_3=compra_data.get('impuesto_3', 0),
        sub_total=compra_data.get('sub_total', 0),
        descuento=compra_data.get('descuento', 0),
        total=compra_data.get('total', 0),
        forma_pago=compra_data.get('forma_pago'),
        numero_cuotas=compra_data.get('numero_cuotas', 0),
        porcentaje_interes=compra_data.get('porcentaje_interes', 0),
        monto_cuota=compra_data.get('monto_cuota', 0),
        total_con_interes=compra_data.get('total_con_interes', 0),
        tipo='C',
        fecha_contable=compra_data.get('fecha_contable'),
        fecha_documento=compra_data.get('fecha_documento'),
        estado='PROCESADA'
    )

    # Crear detalles y actualizar stock
    for det in detalles_data:
        # Calcular total
        total = det.get('cantidad', 0) * det.get('precio', 0)
        CompraDetalle.objects.create(
            compra=compra,
            producto_id=det['producto_id'],
            nombre_producto=det['nombre_producto'],
            cantidad=det['cantidad'],
            precio=det['precio'],
            total=total,
            detalles=det.get('detalles', '')
        )

        # Actualizar stock del producto
        producto = Producto.objects.get(id=det['producto_id'])
        producto.stock += det['cantidad']
        producto.precio_compra = det['precio']  # Actualizar último precio de compra
        producto.save()

        # Registrar en Kardex (entrada)
        Kardex.objects.create(
            bodega_codigo=compra_data.get('bodega_id'),
            compra_codigo=compra.id,
            producto_codigo=det['producto_id'],
            tipo_movimiento='E',
            detalle=f"Compra {compra.codigo_compra}",
            cantidad_entrada=det['cantidad'],
            costo_unitario_entrada=det['precio'],
            costo_total_entrada=total,
            fecha_contable=compra.fecha_contable,
            fecha_documento=compra.fecha_documento,
            usuario_crea=usuario_id,
            usuario_actualiza=usuario_id
        )

        # Actualizar en bodega_producto si existe
        try:
            bp = BodegaProducto.objects.get(
                bodega_id=compra_data.get('bodega_id'),
                producto_id=det['producto_id']
            )
            bp.stock += det['cantidad']
            bp.save()
        except BodegaProducto.DoesNotExist:
            pass  # No está asignado a esa bodega

    # Crear pagos
    for pago in pagos_data:
        DetallePagoCompra.objects.create(
            compra=compra,
            numero_cuota=pago.get('numero_cuota', 1),
            forma_pago=pago['forma_pago'],
            monto=pago['monto'],
            descripcion=pago.get('descripcion', ''),
            usuario_crea=usuario_id,
            usuario_actualiza=usuario_id
        )

    return compra


@transaction.atomic
def registrar_venta(venta_data, detalles_data, pago_data, detalles_pago_data, usuario_id):
    """Registra una venta completa con sus detalles y pagos"""
    # Crear venta
    venta = Venta.objects.create(
        usuario_codigo=usuario_id,
        caja_codigo=venta_data.get('caja_id'),
        cliente_id=venta_data.get('cliente_id'),
        numero_comprobante=venta_data.get('numero_comprobante'),
        base_imponible=venta_data.get('base_imponible', 0),
        iva=venta_data.get('iva', 0),
        sub_total=venta_data.get('sub_total', 0),
        descuento=venta_data.get('descuento', 0),
        total=venta_data.get('total', 0),
        forma_pago=venta_data.get('forma_pago'),
        numero_cuotas=venta_data.get('numero_cuotas', 0),
        porcentaje_interes=venta_data.get('porcentaje_interes', 0),
        entrada=venta_data.get('entrada', 0),
        monto_cuota=venta_data.get('monto_cuota', 0),
        monto_pago_total=venta_data.get('monto_pago_total', 0),
        fecha=venta_data.get('fecha'),
        estado='FACTURADA'
    )

    # Crear detalles y actualizar stock
    for det in detalles_data:
        total = det.get('cantidad', 0) * det.get('precio_venta', 0)
        VentaDetalle.objects.create(
            venta=venta,
            producto_id=det['producto_id'],
            nombre_producto=det['nombre_producto'],
            cantidad=det['cantidad'],
            precio_compra=det.get('precio_compra', 0),
            precio_venta=det['precio_venta'],
            total_venta=total,
            detalles=det.get('detalles', '')
        )

        # Descontar stock del producto
        producto = Producto.objects.get(id=det['producto_id'])
        producto.stock -= det['cantidad']
        producto.save()

        # Registrar en Kardex (salida)
        Kardex.objects.create(
            bodega_codigo=venta_data.get('bodega_id'),
            venta_codigo=venta.id,
            producto_codigo=det['producto_id'],
            tipo_movimiento='S',
            detalle=f"Venta {venta.numero_comprobante}",
            cantidad_salida=det['cantidad'],
            costo_unitario_salida=det.get('precio_compra', 0),
            costo_total_salida=det.get('precio_compra', 0) * det['cantidad'],
            fecha_contable=venta.fecha,
            fecha_documento=venta.fecha,
            usuario_crea=usuario_id,
            usuario_actualiza=usuario_id
        )

        # Actualizar en bodega_producto
        try:
            bp = BodegaProducto.objects.get(
                bodega_id=venta_data.get('bodega_id'),
                producto_id=det['producto_id']
            )
            bp.stock -= det['cantidad']
            bp.save()
        except BodegaProducto.DoesNotExist:
            pass

    # Crear pago cabecera
    pago = Pago.objects.create(
        venta=venta,
        forma_pago=pago_data.get('forma_pago'),
        numero_cuotas=pago_data.get('numero_cuotas', 0),
        porcentaje_interes=pago_data.get('porcentaje_interes', 0),
        entrada=pago_data.get('entrada', 0),
        monto_cuota=pago_data.get('monto_cuota', 0),
        monto_pago_total=pago_data.get('monto_pago_total', 0),
        archivo_contrato=pago_data.get('archivo_contrato', ''),
        usuario_crea=usuario_id,
        usuario_actualiza=usuario_id
    )

    # Crear detalles de pago
    for det_pago in detalles_pago_data:
        DetallePago.objects.create(
            pago=pago,
            numero_cuota=det_pago.get('numero_cuota', 1),
            forma_pago=det_pago['forma_pago'],
            monto=det_pago['monto'],
            descripcion=det_pago.get('descripcion', ''),
            fecha_pago=det_pago.get('fecha_pago'),
            usuario_crea=usuario_id,
            usuario_actualiza=usuario_id
        )

    return venta
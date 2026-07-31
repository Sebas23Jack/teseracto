from django.db import models
from decimal import Decimal
from usuario.models import *
from caja.models import *
class Venta(models.Model):

    ESTADO_CHOICES = (
        ("PROFORMA", "Proforma"),
        ("REGISTRADA", "Registrada"),
        ("FACTURADA", "Facturada"),
        ("ANULADA", "Anulada"),
    )

    TIPO_CHOICES = (
        ("CONTADO", "Contado"),
        ("CREDITO", "Crédito"),
    )
    FORMA_PAGO = (
        ('EFECTIVO', 'Efectivo'),
        ('TRANSFERENCIA', 'Transferencia'),
        ('CHEQUE', 'Cheque'),
    ) 
    metodo_pago = models.CharField(max_length=20, choices=FORMA_PAGO, default='EFECTIVO')
    usuario = models.ForeignKey(
        Empleado,
        on_delete=models.PROTECT,
        related_name="ventas"
    )

    caja = models.ForeignKey(
        Caja,
        on_delete=models.PROTECT,
        related_name="ventas", null= True, blank= True
    )

    cliente = models.ForeignKey(
        Cliente,
        on_delete=models.PROTECT,
        related_name="ventas"
    )

    tipo_venta = models.CharField(
        max_length=10,
        choices=TIPO_CHOICES,
        default="CONTADO"
    )

    numero_comprobante = models.CharField(
        max_length=30,
        unique=True
    )

    clave_acceso = models.CharField(
        max_length=80,
        blank=True
    )

    numero_autorizacion = models.CharField(
        max_length=80,
        blank=True
    )

    estado_autorizacion = models.CharField(
        max_length=40,
        blank=True
    )

    base_imponible = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0.00")
    )

    iva = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0.00")
    )

    descuento = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0.00")
    )

    subtotal = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0.00")
    )

    total = models.DecimalField(
        max_digits=12,
        decimal_places=2
    )

    factura_pdf = models.FileField(
        upload_to="ventas/facturas/",
        blank=True,
        null=True
    )

    xml_sri = models.FileField(
        upload_to="ventas/xml/",
        blank=True,
        null=True
    )

    observacion = models.TextField(
        blank=True
    )

    fecha = models.DateTimeField()

    estado = models.CharField(
        max_length=20,
        choices=ESTADO_CHOICES,
        default="REGISTRADA"
    )

    fecha_crea = models.DateTimeField(auto_now_add=True)

    fecha_actualiza = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "venta"
        ordering = ["-id"]

    def __str__(self):
        return self.numero_comprobante

class Pago(models.Model):

    FORMA_CHOICES = (
        ("EFECTIVO", "Efectivo"),
        ("TRANSFERENCIA", "Transferencia"),
        ("TARJETA", "Tarjeta"),
        ("CHEQUE", "Cheque"),
        ("CREDITO", "Crédito"),
    )

    ESTADO_CHOICES = (
        ("PENDIENTE", "Pendiente"),
        ("PAGANDO", "Pagando"),
        ("CANCELADO", "Cancelado"),
        ("VENCIDO", "Vencido"),
    )

    venta = models.OneToOneField(
        Venta,
        on_delete=models.CASCADE,
        related_name="credito"
    )

    forma_pago = models.CharField(
        max_length=20,
        choices=FORMA_CHOICES
    )

    entrada = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0
    )

    saldo_financiado = models.DecimalField(
        max_digits=12,
        decimal_places=2
    )

    porcentaje_interes = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=0
    )

    numero_cuotas = models.PositiveIntegerField()

    monto_cuota = models.DecimalField(
        max_digits=12,
        decimal_places=2
    )

    monto_total = models.DecimalField(
        max_digits=12,
        decimal_places=2
    )

    fecha_inicio = models.DateField()

    fecha_fin = models.DateField()

    contrato_pdf = models.FileField(
        upload_to="ventas/contratos/",
        blank=True,
        null=True
    )

    estado = models.CharField(
        max_length=20,
        choices=ESTADO_CHOICES,
        default="PENDIENTE"
    )

    usuario_crea = models.IntegerField()
    usuario_actualiza = models.IntegerField(null=True, blank=True)

    fecha_crea = models.DateTimeField(auto_now_add=True)

    fecha_actualiza = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "pago"

    def __str__(self):
        return f"Crédito {self.venta.numero_comprobante}"

class DetallePago(models.Model):

    ESTADO_CHOICES = (
        ("PENDIENTE", "Pendiente"),
        ("PAGADO", "Pagado"),
        ("VENCIDO", "Vencido"),
    )

    pago = models.ForeignKey(
        Pago,
        on_delete=models.CASCADE,
        related_name="cuotas"
    )

    numero_cuota = models.PositiveIntegerField()

    fecha_vencimiento = models.DateField()

    fecha_pago = models.DateField(
        blank=True,
        null=True
    )

    monto_cuota = models.DecimalField(
        max_digits=12,
        decimal_places=2
    )

    interes_generado = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0
    )

    mora = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0
    )

    descuento = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0
    )

    monto_pagado = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0
    )

    comprobante = models.FileField(
        upload_to="ventas/comprobantes/",
        blank=True,
        null=True
    )

    observacion = models.TextField(
        blank=True
    )

    estado = models.CharField(
        max_length=20,
        choices=ESTADO_CHOICES,
        default="PENDIENTE"
    )

    
    usuario_crea = models.IntegerField()
    usuario_actualiza = models.IntegerField(null=True, blank=True)

    fecha_crea = models.DateTimeField(auto_now_add=True)

    fecha_actualiza = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "detalle_pago"
        ordering = ["numero_cuota"]
        unique_together = ("pago", "numero_cuota")

    def __str__(self):
        return f"Cuota {self.numero_cuota}"

from inventario.models import *

class VentaDetalle(models.Model):

    venta = models.ForeignKey(
        Venta,
        on_delete=models.CASCADE,
        related_name="detalles"
    )

    producto = models.ForeignKey(
        Producto,
        on_delete=models.PROTECT
    )

    nombre_producto = models.CharField(
        max_length=250
    )

    descripcion = models.TextField(blank=True)

    cantidad = models.DecimalField(
        max_digits=12,
        decimal_places=2
    )

    precio_compra = models.DecimalField(
        max_digits=12,
        decimal_places=2
    )

    precio_unitario = models.DecimalField(
        max_digits=12,
        decimal_places=2
    )

    descuento = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0
    )

    iva = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0
    )

    subtotal = models.DecimalField(
        max_digits=12,
        decimal_places=2
    )

    class Meta:
        db_table = "venta_detalle"
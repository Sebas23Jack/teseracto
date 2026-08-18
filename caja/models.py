from django.db import models
from usuario.models import Empleado
from empresa.models import Empresa
from django.db import models


class InstitucionFinanciera(models.Model):
    nombre = models.CharField(max_length=255)
    descripcion = models.CharField(max_length=100)
    estado = models.BooleanField(default=True)

    usuario_crea = models.IntegerField()
    usuario_actualiza = models.IntegerField(null=True, blank=True)
    fecha_crea = models.DateTimeField(auto_now_add=True)
    fecha_actualiza = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'institucion_financiera'
        verbose_name = 'Institución Financiera'
        verbose_name_plural = 'Instituciones Financieras'
        ordering = ['nombre']

    def __str__(self):
        return self.nombre


class Caja(models.Model):
    
    empleado = models.ForeignKey(Empleado,on_delete=models.SET_NULL, null=True, blank=True)

    empresa = models.ForeignKey(Empresa, on_delete=models.SET_NULL, null=True, blank=True, related_name='cajas')

    nombre = models.CharField(max_length=100)
    
    sucursal_codigo = models.IntegerField(null=True, blank=True)

    efectivo = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0
    )

    transferencia = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0
    )

    cheque = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0
    )

    monto_total = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0
    )
    monto_fisico_arqueo = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0
    )

    monto_fisico_cheque_arqueo = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0
    )

    monto_fisico_transferencia_arqueo = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0
    )
    
    estado_caja = models.BooleanField(default=True)

    estado = models.BooleanField(default=True)

    usuario_crea = models.IntegerField()
    usuario_actualiza = models.IntegerField(null=True, blank=True)
    fecha_crea = models.DateTimeField(auto_now_add=True)
    fecha_actualiza = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'caja'
        verbose_name = 'Caja'
        verbose_name_plural = 'Cajas'
        ordering = ['nombre']

    def __str__(self):
        return self.nombre


class CajaMovimiento(models.Model):
    caja = models.ForeignKey(
        Caja,
        on_delete=models.CASCADE,
        related_name='movimientos'
    )

    motivo = models.CharField(max_length=100)

    detalle = models.CharField(max_length=255,null=True, blank=True)

    monto = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0
    )
    saldo_faltante = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0
    )
    saldo_sobrante = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0
    )
    TIPO_MOVIMIENTO = (
        ('APERTURA', 'Apertura'),
        ('CIERRE', 'Cierre'),
        ('ARQUEO', 'Arqueo'),
        ('RETIRO', 'Retiro'),
        ('DEPOSITO', 'Depósito'),
        ('COMPRA', 'Compra'),
        ('OTRO', 'Otro'),
    )

    FORMA_PAGO = (
        ('EFECTIVO', 'Efectivo'),
        ('TRANSFERENCIA', 'Transferencia'),
        ('CHEQUE', 'Cheque'),
    )

    tipo = models.CharField(max_length=20, choices=TIPO_MOVIMIENTO, default='OTRO')
    forma_pago = models.CharField(max_length=20, choices=FORMA_PAGO, default='EFECTIVO')
    saldo_anterior_efectivo = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    saldo_anterior_transferencia = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    saldo_anterior_cheque = models.DecimalField(max_digits=12, decimal_places=2, default=0)

    institucion_financiera = models.ForeignKey(
        InstitucionFinanciera,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='movimientos'
    )

    usuario_crea = models.IntegerField()
    usuario_actualiza = models.IntegerField(null=True, blank=True)
    fecha_crea = models.DateTimeField(auto_now_add=True)
    fecha_actualiza = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'caja_movimientos'
        verbose_name = 'Movimiento de Caja'
        verbose_name_plural = 'Movimientos de Caja'
        ordering = ['-fecha_crea']

    def __str__(self):
        return f'{self.caja.nombre} - {self.motivo} - ${self.monto}'
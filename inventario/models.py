from django.db import models
from empresa.models import Sucursal


class Bodega(models.Model):
    id = models.AutoField(primary_key=True)
    sucursal = models.ForeignKey(Sucursal,on_delete=models.SET_NULL, null=True, blank=True)
    nombre = models.CharField(max_length=75)
    TIPOS = [
        ('PRINCIPAL', 'Principal'),
        ('SECUNDARIA', 'Secundaria'),
        ('ALMACEN', 'Almacén'),
        ('OFICINA', 'Oficina'),
        ('OTRO', 'Otro'),
    ]
    tipo = models.CharField(max_length=20, choices=TIPOS, default='PRINCIPAL')
    estado = models.BooleanField(default=True)
    usuario_crea = models.IntegerField()
    usuario_actualiza = models.IntegerField(null=True, blank=True)
    fecha_crea = models.DateTimeField(auto_now_add=True)
    fecha_actualiza = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'bodega'

    def __str__(self):
        return self.nombre



from django.db import models
from django.core.validators import MinValueValidator

class Categoria(models.Model):
    id = models.AutoField(primary_key=True)
    categoria_padre = models.ForeignKey(
        'self',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='subcategorias'
    )
    nombre = models.CharField(max_length=100)
    descripcion = models.TextField(blank=True, null=True)
    estado = models.BooleanField(default=True)
    usuario_crea = models.IntegerField()
    usuario_actualiza = models.IntegerField(null=True, blank=True)
    fecha_crea = models.DateTimeField(auto_now_add=True)
    fecha_actualiza = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'categoria'
        verbose_name = 'Categoría'
        verbose_name_plural = 'Categorías'
        ordering = ['nombre']

    def __str__(self):
        return self.nombre


class Marca(models.Model):
    id = models.AutoField(primary_key=True)
    nombre = models.CharField(max_length=100)
    descripcion = models.TextField(blank=True, null=True)
    estado = models.BooleanField(default=True)
    usuario_crea = models.IntegerField()
    usuario_actualiza = models.IntegerField(null=True, blank=True)
    fecha_crea = models.DateTimeField(auto_now_add=True)
    fecha_actualiza = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'marca'
        verbose_name = 'Marca'
        verbose_name_plural = 'Marcas'
        ordering = ['nombre']

    def __str__(self):
        return self.nombre


class UnidadMedida(models.Model):
    id = models.AutoField(primary_key=True)
    nombre = models.CharField(max_length=50, unique=True)
    abreviatura = models.CharField(max_length=10, unique=True)
    estado = models.BooleanField(default=True)
    usuario_crea = models.IntegerField()
    usuario_actualiza = models.IntegerField(null=True, blank=True)
    fecha_crea = models.DateTimeField(auto_now_add=True)
    fecha_actualiza = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'unidad_medida'
        verbose_name = 'Unidad de Medida'
        verbose_name_plural = 'Unidades de Medida'
        ordering = ['nombre']

    def __str__(self):
        return f"{self.nombre} ({self.abreviatura})"


class Producto(models.Model):
    TIPO_CHOICES = (
        ('F', 'Físico'),
        ('S', 'Servicio'),
    )

    id = models.AutoField(primary_key=True)
    codigo = models.CharField(max_length=20, unique=True)
    categoria = models.ForeignKey(Categoria, on_delete=models.CASCADE, related_name='productos')
    unidad_medida = models.ForeignKey(UnidadMedida, on_delete=models.CASCADE, related_name='productos')
    marca = models.ForeignKey(Marca, on_delete=models.CASCADE, related_name='productos')
    nombre = models.CharField(max_length=150)
    modelo = models.CharField(max_length=255, blank=True, null=True)
    descripcion = models.TextField(blank=True, null=True)
    stock_minimo = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    stock_maximo = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    empresa_id = models.IntegerField(null=True, blank=True)
    stock = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    precio_compra = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    porcentaje_cliente = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    precio_venta_cliente = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    porcentaje_distribuidor = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    precio_venta_distribuidor = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    porcentaje_promocion = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    precio_venta_promocion = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    tipo = models.CharField(max_length=1, choices=TIPO_CHOICES, default='F')
    estado = models.BooleanField(default=True)
    usuario_crea = models.IntegerField()
    usuario_actualiza = models.IntegerField(null=True, blank=True)
    fecha_crea = models.DateTimeField(auto_now_add=True)
    fecha_actualiza = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'producto'
        verbose_name = 'Producto'
        verbose_name_plural = 'Productos'
        ordering = ['nombre']

    def __str__(self):
        return f"{self.codigo} - {self.nombre}"

    def generar_codigo(self):
        """Genera código: CAT-001 (según categoría)"""
        categoria_codigo = self.categoria.nombre[:3].upper() if self.categoria else 'PRO'
        ultimo = Producto.objects.filter(
            categoria=self.categoria,
            codigo__startswith=f"{categoria_codigo}-"
        ).order_by('-codigo').first()
        if ultimo:
            num = int(ultimo.codigo.split('-')[1]) + 1
        else:
            num = 1
        return f"{categoria_codigo}-{str(num).zfill(3)}"


class BodegaProducto(models.Model):    
    id = models.AutoField(primary_key=True)
    bodega_id = models.IntegerField(null=True, blank=True)
    producto = models.ForeignKey('Producto', on_delete=models.CASCADE, db_column='producto_id')
    stock = models.IntegerField()
    precio_compra = models.DecimalField(max_digits=12, decimal_places=2)
    porcentaje_cliente = models.DecimalField(max_digits=5, decimal_places=2)
    precio_venta_cliente = models.DecimalField(max_digits=12, decimal_places=2)
    porcentaje_distribuidor = models.DecimalField(max_digits=5, decimal_places=2)
    precio_venta_distribuidor = models.DecimalField(max_digits=12, decimal_places=2)
    porcentaje_promocion = models.DecimalField(max_digits=5, decimal_places=2)
    precio_venta_promocion = models.DecimalField(max_digits=12, decimal_places=2)
    estado = models.BooleanField(default=True)
    usuario_crea = models.IntegerField()
    usuario_actualiza = models.IntegerField(null=True, blank=True)
    fecha_crea = models.DateTimeField(auto_now_add=True)
    fecha_actualiza = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'bodega_producto'
        unique_together = (('bodega_id', 'producto_id'),)
        verbose_name = 'Producto por Bodega'
        verbose_name_plural = 'Productos por Bodega'

    def __str__(self):
        return f"Bodega {self.bodega_id} - Producto {self.producto_id}"


class Compra(models.Model):
    ESTADO_CHOICES = (
        ('PENDIENTE', 'Pendiente'),
        ('PAGADA', 'Pagada'),
        ('RECIBIDA', 'Recibida'),
        ('ANULADA', 'Anulada'),
        ('COMPLETA', 'Completa'),
    )
    TIPO_CHOICES = (
        ('ACTIVO CORRIENTE', 'Activo Corriente'),
        ('ACTIVO FIJO', 'Activo Fijo'),
    )

    id = models.AutoField(primary_key=True)
    codigo_compra = models.CharField(max_length=20, unique=True)
    proveedor_id = models.IntegerField()
    usuario_codigo = models.IntegerField()
    numero_autorizacion = models.CharField(max_length=255, blank=True, null=True)
    estado_compra = models.CharField(
        max_length=25,
        choices=ESTADO_CHOICES,
        default='Pendiente',
        verbose_name='Estado de compra'
    )
    base_imponible = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    impuesto_1 = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    impuesto_2 = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    impuesto_3 = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    sub_total = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    descuento = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    total = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    tipo = models.CharField(
        max_length=25,
        choices=TIPO_CHOICES,
        default='ACTIVO CORRIENTE',
        verbose_name='Tipo de compra'
    )
    fecha_contable = models.DateTimeField()
    proforma = models.ImageField(upload_to='compras/', blank=True, null=True, verbose_name='Compra')
    fecha_documento = models.DateTimeField()
    estado = models.BooleanField(default=True)
    fecha_crea = models.DateTimeField(auto_now_add=True)
    fecha_actualiza = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'compra'
        ordering = ['-fecha_crea']

    def __str__(self):
        return f"Compra {self.codigo_compra}"


class CompraDetalle(models.Model):
    id = models.AutoField(primary_key=True)
    compra = models.ForeignKey(Compra, on_delete=models.CASCADE, related_name='detalles')
    producto_id = models.IntegerField()
    nombre_producto = models.CharField(max_length=150)
    detalles = models.TextField(blank=True, null=True)
    cantidad = models.DecimalField(max_digits=12, decimal_places=2)
    precio = models.DecimalField(max_digits=12, decimal_places=2)
    total = models.DecimalField(max_digits=12, decimal_places=2, default=0)

    class Meta:
        db_table = 'compra_detalle'

    def __str__(self):
        return f"{self.compra.codigo_compra} - {self.nombre_producto}"


class DetallePagoCompra(models.Model):
    FORMA_CHOICES = (
        ('EFECTIVO', 'Efectivo'),
        ('TRANSFERENCIA', 'Transferencia'),
        ('CHEQUE', 'Cheque'),
    )
    id = models.AutoField(primary_key=True)
    compra_id = models.ForeignKey(Compra, on_delete=models.CASCADE, related_name='pagos')
    forma_pago = models.CharField(
        max_length=25,
        choices=FORMA_CHOICES,
        default='Efectivo',
        verbose_name='Forma de pago'
    )
    monto = models.DecimalField(max_digits=12, decimal_places=2)
    descripcion = models.CharField(max_length=200, blank=True, null=True)
    estado = models.BooleanField(default=False)
    usuario_crea = models.IntegerField()
    usuario_actualiza = models.IntegerField(null=True, blank=True)
    fecha_crea = models.DateTimeField(auto_now_add=True)
    fecha_actualiza = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'detalle_pago_compra'

    def __str__(self):
        return f"Cuota {self.numero_cuota} - ${self.monto}"


class Venta(models.Model):
    ESTADO_CHOICES = (
        ('REGISTRADA', 'Registrada'),
        ('FACTURADA', 'Facturada'),
        ('ANULADA', 'Anulada'),
    )

    id = models.AutoField(primary_key=True)
    usuario_codigo = models.IntegerField()
    caja_codigo = models.IntegerField()
    cliente_id = models.IntegerField()
    numero_comprobante = models.CharField(max_length=255)
    clave_acceso = models.CharField(max_length=255, blank=True, null=True)
    numero_autorizacion = models.CharField(max_length=255, blank=True, null=True)
    estado_autorizacion = models.CharField(max_length=255, blank=True, null=True)
    base_imponible = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    iva = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    sub_total = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    descuento = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    total = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    forma_pago = models.CharField(max_length=255)
    numero_cuotas = models.IntegerField(default=0)
    porcentaje_interes = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    entrada = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    monto_cuota = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    monto_pago_total = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    archivo_contrato = models.CharField(max_length=255, blank=True, null=True)
    fecha = models.DateTimeField()
    estado = models.CharField(max_length=20, choices=ESTADO_CHOICES, default='REGISTRADA')
    fecha_crea = models.DateTimeField(auto_now_add=True)
    fecha_actualiza = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'venta'
        ordering = ['-fecha_crea']

    def __str__(self):
        return f"Venta {self.numero_comprobante}"


class VentaDetalle(models.Model):
    id = models.AutoField(primary_key=True)
    venta = models.ForeignKey(Venta, on_delete=models.CASCADE, related_name='detalles')
    producto_id = models.IntegerField()
    nombre_producto = models.CharField(max_length=150)
    detalles = models.TextField(blank=True, null=True)
    cantidad = models.DecimalField(max_digits=12, decimal_places=2)
    precio_compra = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    precio_venta = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    total_venta = models.DecimalField(max_digits=12, decimal_places=2, default=0)

    class Meta:
        db_table = 'venta_detalle'

    def __str__(self):
        return f"{self.venta.numero_comprobante} - {self.nombre_producto}"


class Pago(models.Model):
    id = models.AutoField(primary_key=True)
    venta = models.ForeignKey(Venta, on_delete=models.CASCADE, related_name='pagos')
    forma_pago = models.CharField(max_length=255)
    numero_cuotas = models.IntegerField(default=0)
    porcentaje_interes = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    entrada = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    monto_cuota = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    monto_pago_total = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    archivo_contrato = models.CharField(max_length=255, blank=True, null=True)
    estado = models.CharField(max_length=20, default='REGISTRADA')
    usuario_crea = models.IntegerField()
    usuario_actualiza = models.IntegerField(null=True, blank=True)
    fecha_crea = models.DateTimeField(auto_now_add=True)
    fecha_actualiza = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'pago'

    def __str__(self):
        return f"Pago Venta {self.venta.id}"


class DetallePago(models.Model):
    id = models.AutoField(primary_key=True)
    pago = models.ForeignKey(Pago, on_delete=models.CASCADE, related_name='detalles')
    numero_cuota = models.IntegerField()
    forma_pago = models.CharField(max_length=1)
    monto = models.DecimalField(max_digits=12, decimal_places=2)
    descripcion = models.CharField(max_length=200, blank=True, null=True)
    archivo_comprobante = models.CharField(max_length=255, blank=True, null=True)
    fecha_pago = models.DateField(blank=True, null=True)
    fecha_comprobante = models.DateField(blank=True, null=True)
    estado = models.BooleanField(default=True)
    usuario_crea = models.IntegerField()
    usuario_actualiza = models.IntegerField(null=True, blank=True)
    fecha_crea = models.DateTimeField(auto_now_add=True)
    fecha_actualiza = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'detalle_pago'

    def __str__(self):
        return f"Cuota {self.numero_cuota} - ${self.monto}"


class Kardex(models.Model):
    TIPO_MOVIMIENTO = (
        ('E', 'Entrada'),
        ('S', 'Salida'),
    )

    id = models.AutoField(primary_key=True)
    bodega_codigo = models.IntegerField(blank=True, null=True)
    compra_codigo = models.IntegerField(blank=True, null=True)
    venta_codigo = models.IntegerField(blank=True, null=True)
    producto_codigo = models.IntegerField()
    tipo_movimiento = models.CharField(max_length=1, choices=TIPO_MOVIMIENTO)
    detalle = models.CharField(max_length=255)
    cantidad_entrada = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    costo_unitario_entrada = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    costo_total_entrada = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    cantidad_salida = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    costo_unitario_salida = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    costo_total_salida = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    fecha_contable = models.DateTimeField()
    fecha_documento = models.DateTimeField()
    estado = models.CharField(max_length=20, default='REGISTRADA')
    usuario_crea = models.IntegerField()
    usuario_actualiza = models.IntegerField(null=True, blank=True)
    fecha_crea = models.DateTimeField(auto_now_add=True)
    fecha_actualiza = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'kardex'
        ordering = ['-fecha_crea']

    def __str__(self):
        return f"Kardex {self.id} - {self.get_tipo_movimiento_display()}"
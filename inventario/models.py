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


class UnidadMedida(models.Model):
    id = models.AutoField(primary_key=True)
    nombre = models.CharField(max_length=30, unique=True)
    abreviatura = models.CharField(max_length=10, unique=True)
    estado = models.BooleanField(default=True)
    usuario_crea = models.IntegerField()
    usuario_actualiza = models.IntegerField(null=True, blank=True)
    fecha_crea = models.DateTimeField(auto_now_add=True)
    fecha_actualiza = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'unidad_medida'

    def __str__(self):
        return self.nombre


class CategoriaProducto(models.Model):
    id = models.AutoField(primary_key=True)
    nombre = models.CharField(max_length=100)
    descripcion = models.TextField()
    estado = models.BooleanField(default=True)
    usuario_crea = models.IntegerField()
    usuario_actualiza = models.IntegerField(null=True, blank=True)
    fecha_crea = models.DateTimeField(auto_now_add=True)
    fecha_actualiza = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'categoria_producto'

    def __str__(self):
        return self.nombre

class SubcategoriaProducto(models.Model):
    id = models.AutoField(primary_key=True)
    categoria = models.ForeignKey(
        CategoriaProducto,
        on_delete=models.PROTECT,
        db_column='categoria_id',
        related_name='subcategorias'
    )
    nombre = models.CharField(max_length=100)
    descripcion = models.TextField(blank=True)
    estado = models.BooleanField(default=True)
    usuario_crea = models.IntegerField()
    usuario_actualiza = models.IntegerField(null=True, blank=True)
    fecha_crea = models.DateTimeField(auto_now_add=True)
    fecha_actualiza = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'subcategoria_producto'

    def __str__(self):
        return f'{self.categoria.nombre} - {self.nombre}'

class Producto(models.Model):
    id = models.IntegerField(primary_key=True)
    codigo = models.CharField(max_length=50)
    nombre = models.CharField(max_length=150)
    marca = models.CharField(max_length=100, blank=True)
    modelo = models.CharField(max_length=100, blank=True)
    descripcion = models.TextField()
    subcategoria = models.ForeignKey(
        SubcategoriaProducto,
        on_delete=models.PROTECT,
        db_column='subcategoria_id'
    )
    unidad_medida = models.ForeignKey(
        UnidadMedida,
        on_delete=models.PROTECT,
        db_column='unidad_medida_id'
    )
    empresa_id = models.IntegerField(
        null=True,
        blank=True
    )

    stock_minimo = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0,
        null=True,
        blank=True
    )

    stock_maximo = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0,
        null=True,
        blank=True
    )

    estado = models.BooleanField(default=True)
    usuario_crea = models.IntegerField()
    usuario_actualiza = models.IntegerField(null=True, blank=True)
    fecha_crea = models.DateTimeField(auto_now_add=True)
    fecha_actualiza = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'producto'
        indexes = [
            models.Index(fields=['subcategoria']),
        ]

    def __str__(self):
        return self.nombre
    

class BodegaProducto(models.Model):
    id = models.AutoField(primary_key=True)
    bodega = models.ForeignKey(
        Bodega,
        on_delete=models.CASCADE,
        db_column='bodega_id'
    )
    producto = models.ForeignKey(
        Producto,
        on_delete=models.CASCADE,
        db_column='producto_id'
    )
    stock = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0
    )
    precio_compra = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0
    )
    precio_venta_clientes = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0
    )
    precio_porcentaje_clientes = models.DecimalField(
        max_digits=3,
        decimal_places=2,
        default=0
    )
    precio_venta_promocion = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0
    )
    precio_porcentaje_promocion = models.DecimalField(
        max_digits=3,
        decimal_places=2,
        default=0
    )
    precio_venta_distribuidor = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0
    )
    precio_porcentaje_distribuidor = models.DecimalField(
        max_digits=3,
        decimal_places=2,
        default=0
    )
    estado = models.BooleanField(default=True)
    usuario_crea = models.IntegerField()
    usuario_actualiza = models.IntegerField(null=True, blank=True)
    fecha_crea = models.DateTimeField(auto_now_add=True)
    fecha_actualiza = models.DateTimeField(auto_now=True)
    class Meta:
        db_table = 'bodega_producto'
        unique_together = ('bodega', 'producto')
        indexes = [
            models.Index(fields=['bodega']),
            models.Index(fields=['producto']),
        ]

    def __str__(self):
        return f'{self.bodega.nombre} - {self.producto.nombre}'

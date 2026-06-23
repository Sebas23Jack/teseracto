from django.db import models
from django.db import models


class Localidad(models.Model):
    nombre = models.CharField(max_length=100)

    padre = models.ForeignKey(
        'self',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='hijos'
    )

    TIPO_CHOICES = (
        ('PROVINCIA', 'Provincia'),
        ('CANTON', 'Ciudad'),
    )

    tipo = models.CharField(
        max_length=20,
        choices=TIPO_CHOICES
    )

    def __str__(self):
        return self.nombre
    
class Empresa(models.Model):
    id = models.AutoField(primary_key=True)
    nombre = models.CharField(max_length=30)
    ruc = models.CharField(max_length=13, unique=True, blank=True, null=True)    
    localidad = models.ForeignKey(Localidad, on_delete=models.CASCADE, null=True, blank=True)
    direccion = models.TextField(blank=True, max_length=200)
    telefono = models.CharField(max_length=10, blank=True)
    email = models.EmailField(max_length=254, blank=True)
    logo = models.ImageField(upload_to='empresa/', blank=True, null=True, verbose_name='Logo')
    estado = models.BooleanField(default=True)
    usuario_crea = models.IntegerField()
    usuario_actualiza = models.IntegerField(null=True, blank=True)
    fecha_crea = models.DateTimeField(auto_now_add=True)
    fecha_actualiza = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'empresa'

    def __str__(self):
        return self.nombre

    
class Sucursal(models.Model):
    id = models.AutoField(primary_key=True)
    empresa = models.ForeignKey(Empresa, on_delete=models.CASCADE, db_column='empresa_id')
    nombre = models.CharField(max_length=30)
    localidad = models.ForeignKey(Localidad, on_delete=models.CASCADE, null=True, blank=True)
    direccion = models.TextField(blank=True)
    telefono = models.CharField(max_length=10, blank=True)
    estado = models.BooleanField(default=True)
    usuario_crea = models.IntegerField()
    usuario_actualiza = models.IntegerField(null=True, blank=True)
    fecha_crea = models.DateTimeField(auto_now_add=True)
    fecha_actualiza = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'sucursal'
        indexes = [models.Index(fields=['empresa'], name='idx_sucursal_empresa')]

    def __str__(self):
        return f"{self.nombre} - {self.empresa.nombre}"

    

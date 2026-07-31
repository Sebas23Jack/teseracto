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
        ('CANTON', 'Canton'),
        ('PARROQUIA', 'Parroquia'),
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


class Configuracion(models.Model):
    id = models.AutoField(primary_key=True)
    id_auxiliar = models.IntegerField()
    nombre = models.CharField(max_length=180,)
    descripcion = models.CharField(max_length=50, unique=True, )
    estado = models.BooleanField(
        default=True,
    )
    usuario_crea = models.IntegerField()
    usuario_actualiza = models.IntegerField()
    fecha_crea = models.DateTimeField(
        auto_now_add=True,
    )
    fecha_actualiza = models.DateTimeField(
        auto_now=True,
    )

    class Meta:
        db_table = 'configuracion'
        verbose_name = 'Configuración'
        verbose_name_plural = 'Configuraciones'
        ordering = ['nombre']
        indexes = [
            models.Index(fields=['descripcion'], name='idx_config_descripcion'),
            models.Index(fields=['estado'], name='idx_config_estado'),
        ]

    def __str__(self):
        return f"{self.nombre} ({self.descripcion})"


class ConfiguracionEmpresa(models.Model):
    empresa = models.ForeignKey(
        Empresa,
        on_delete=models.CASCADE,
        related_name='configuraciones_asignadas',
        db_column='empresa_id'
    )
    configuracion = models.ForeignKey(
        Configuracion,
        on_delete=models.CASCADE,
        related_name='empresas_asignadas',
        db_column='configuracion_id'
    )
    valor = models.CharField(max_length=200, blank=True, null=True)
    estado = models.BooleanField(default=True)
    usuario_crea = models.IntegerField()
    usuario_actualiza = models.IntegerField(null=True, blank=True)
    fecha_crea = models.DateTimeField(auto_now_add=True)
    fecha_actualiza = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'configuracion_empresa'
        unique_together = (('empresa', 'configuracion'),)
        verbose_name = 'Configuración por Empresa'
        verbose_name_plural = 'Configuraciones por Empresa'
        ordering = ['empresa', 'configuracion']

    def __str__(self):
        return f"{self.empresa.nombre} - {self.configuracion.nombre}"
    

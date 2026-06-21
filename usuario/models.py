from django.db import models
from django.contrib.auth.models import AbstractUser
from empresa.models import Empresa, Sucursal,Localidad

class Persona(AbstractUser):
    id = models.AutoField(primary_key=True)
    telefono = models.CharField(max_length=10, blank=True)    
    localidad = models.ForeignKey(Localidad, on_delete=models.CASCADE, null=True, blank=True)
    direccion = models.TextField(blank=True)
    observaciones = models.TextField(blank=True)
    estado = models.BooleanField(default=True)
    usuario_crea = models.IntegerField(null=True, blank=True)
    usuario_actualiza = models.IntegerField(null=True, blank=True)
    fecha_crea = models.DateTimeField(auto_now_add=True)
    fecha_actualiza = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'persona'
        verbose_name = 'Persona'
        verbose_name_plural = 'Personas'

    def __str__(self):
        return self.get_full_name() or self.username

class Cliente(Persona):
    limite_credito = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0
    )
    tipo_persona = models.CharField(
        max_length=20,
        choices=[
            ('NATURAL', 'Natural'),
            ('JURIDICA', 'Jurídica')
        ],
        default='NATURAL'
    )

    class Meta:
        db_table = 'cliente'

    def __str__(self):
        return f"Cliente: {self.get_full_name() or self.username}"

class Proveedor(Persona):
    ruc = models.CharField(
        max_length=20,
        unique=True,
        blank=True,
        null=True
    )
    condiciones_pago = models.CharField(
        max_length=100,
        blank=True
    )
    empresa = models.ForeignKey(
        Empresa,
        on_delete=models.CASCADE,
        related_name='proveedores'
    )

    class Meta:
        db_table = 'proveedor'
        indexes = [
            models.Index(fields=['empresa'], name='idx_proveedor_empresa'),
            models.Index(fields=['ruc'], name='idx_proveedor_ruc'),
        ]

    def __str__(self):
        return f"Proveedor: {self.get_full_name() or self.username}"

class Empleado(Persona):
    sucursal = models.ForeignKey(
        Sucursal,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='empleados'
    )
    cargo = models.CharField(max_length=50, blank=True)
    fecha_ingreso = models.DateField(blank=True, null=True)

    class Meta:
        db_table = 'empleado'
        indexes = [
            models.Index(fields=['sucursal'], name='idx_empleado_sucursal')
        ]

    def __str__(self):
        return f"{self.get_full_name()} - {self.cargo or 'Sin cargo'}"
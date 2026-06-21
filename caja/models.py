from django.db import models
from usuario.models import Empleado

# Create your models here.
class Caja(models.Model):
    id = models.AutoField(primary_key=True)
    empleado = models.ForeignKey(
        Empleado,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='empleado_cajas'
    )
    nombre = models.CharField(max_length=100)
    monto_actual = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    estado = models.BooleanField(default=True)
    usuario_crea = models.IntegerField()
    usuario_actualiza = models.IntegerField(null=True, blank=True)
    fecha_crea = models.DateTimeField(auto_now_add=True)
    fecha_actualiza = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'caja'

    def __str__(self):
        return f"{self.nombre} - {self.empleado.nombre}"
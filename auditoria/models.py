from django.db import models

class Auditoria(models.Model):
    id = models.AutoField(primary_key=True)
    tabla_afectada = models.CharField(max_length=100)
    operacion = models.CharField(max_length=20)
    registro_id = models.IntegerField(null=True, blank=True)
    datos_anteriores = models.JSONField(blank=True, null=True)
    datos_nuevos = models.JSONField(blank=True, null=True)
    estado = models.BooleanField(default=True)
    usuario_crea = models.IntegerField(null=True, blank=True)
    usuario_actualiza = models.IntegerField(null=True, blank=True)
    descripcion = models.TextField(blank=True)
    fecha_crea = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'auditoria'
        indexes = [
            models.Index(fields=['tabla_afectada', 'fecha_crea'], name='idx_auditoria_tabla_fecha'),
        ]
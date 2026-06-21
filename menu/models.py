# empresa/models.py
from django.db import models
from django.contrib.auth.models import Group, Permission 

class Menu(models.Model):
    id = models.AutoField(primary_key=True)
    padre = models.ForeignKey(
        'self', 
        on_delete=models.CASCADE, 
        null=True, 
        blank=True, 
        related_name='hijos'
    )
    permission_required = models.ForeignKey(
        Permission,
        on_delete=models.SET_NULL,
        null=True, blank=True,
        verbose_name="Permiso requerido",
        help_text="Permiso específico necesario para acceder a este menú"
    )
    nombre = models.CharField(max_length=100, blank=True)
    url = models.CharField(max_length=200, blank=True)
    icono = models.CharField(max_length=50, blank=True)
    orden = models.PositiveIntegerField(default=0, help_text="Orden de visualización")
    estado = models.BooleanField(default=True)
    usuario_crea = models.IntegerField()
    usuario_actualiza = models.IntegerField(null=True, blank=True)
    fecha_crea = models.DateTimeField(auto_now_add=True)
    fecha_actualiza = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'menu'
        verbose_name = 'Menú'
        verbose_name_plural = 'Menús'
        ordering = ['orden', 'id']

    def __str__(self):
        return self.nombre or f"Menú {self.id}"
    
    def get_hijos_visibles(self, user):
        """Retorna los hijos que el usuario puede ver"""
        if user.is_superuser:
            return self.hijos.filter(estado=True)
        
        grupos_ids = user.groups.values_list('id', flat=True)
        return self.hijos.filter(
            estado=True,
            accesos__grupo_id__in=grupos_ids,
            accesos__permitir=True
        ).distinct()
    
    def es_accesible_para(self, user):
        """Verifica si el usuario tiene acceso a este menú"""
        if user.is_superuser:
            return True
        
        return AccesoMenu.objects.filter(
            menu=self,
            grupo__in=user.groups.all(),
        ).exists()


class AccesoMenu(models.Model):
    id = models.AutoField(primary_key=True)
    menu = models.ForeignKey(
        Menu, 
        on_delete=models.CASCADE,
        verbose_name='Menú',
        related_name='accesos'
    )
    grupo = models.ForeignKey(
        Group, 
        on_delete=models.CASCADE,
        verbose_name='Grupo',
        related_name='accesos_menu'
    )

    class Meta:
        db_table = 'acceso_menu'
        verbose_name = 'Acceso a Menú'
        verbose_name_plural = 'Accesos a Menús'
        unique_together = [['menu', 'grupo']]

    def __str__(self):
        return f"{self.menu.nombre} - {self.grupo.name}"
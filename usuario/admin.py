from django.contrib import admin
from .models import Persona,Cliente,Proveedor,Empleado
# Register your models here.
admin.site.register(Persona)
admin.site.register(Cliente)
admin.site.register(Proveedor)
admin.site.register(Empleado)
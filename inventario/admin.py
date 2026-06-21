from django.contrib import admin
from .models import UnidadMedida, CategoriaProducto, SubcategoriaProducto, Bodega
# Register your models here.
admin.site.register(UnidadMedida)
admin.site.register(CategoriaProducto) 
admin.site.register(SubcategoriaProducto)
admin.site.register(Bodega)
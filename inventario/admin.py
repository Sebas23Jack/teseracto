from django.contrib import admin
from .models import  Bodega,BodegaProducto, Categoria, Marca, UnidadMedida, Producto
# Register your models here.
admin.site.register(Bodega)
admin.site.register(BodegaProducto)
admin.site.register(Categoria)
admin.site.register(Marca)
admin.site.register(UnidadMedida)
admin.site.register(Producto)
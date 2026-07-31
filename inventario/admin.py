from django.contrib import admin
from .models import  Bodega,BodegaProducto, Categoria, Marca, UnidadMedida, Producto, ProveedorProducto, Compra, DetallePagoCompra
# Register your models here.
admin.site.register(Bodega)
admin.site.register(BodegaProducto)
admin.site.register(Categoria)
admin.site.register(Marca)
admin.site.register(UnidadMedida)
admin.site.register(Producto)
admin.site.register(ProveedorProducto)
admin.site.register(Compra)
admin.site.register(DetallePagoCompra)
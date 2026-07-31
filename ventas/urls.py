from django.urls import path
from . import views

urlpatterns = [
    path('ventas/', views.venta_list, name='venta_list'),
    path('ventas/nueva/', views.venta_create, name='venta_create'),
    path('ventas/<int:pk>/', views.venta_detail, name='venta_detail'),
    path('ventas/<int:pk>/factura/', views.generar_factura_pdf_view, name='generar_factura'),
    path('ventas/<int:pk>/contrato/', views.generar_contrato_pdf_view, name='generar_contrato'),
    path('ventas/<int:pk>/convertir/', views.convertir_proforma_a_venta, name='convertir_proforma'),
    path('ventas/api/pago/cuota/', views.api_registrar_pago_cuota, name='api_registrar_pago_cuota'),
    path('ventas/api/producto/codigo/', views.api_producto_codigo_barras, name='api_producto_codigo'),
    path('ventas/api/cliente/crear/', views.api_crear_cliente, name='api_crear_cliente'),
    path('ventas/api/cliente/buscar/', views.api_buscar_cliente, name='api_buscar_cliente'),
    path('ventas/api/producto/buscar/', views.api_buscar_producto, name='api_buscar_producto'),
]

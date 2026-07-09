from django.urls import path
from . import views

urlpatterns = [
    path('bodegas/', views.bodega_list, name='bodega_list'),
    path('bodegas/crear/', views.bodega_create, name='bodega_create'),
    path('bodegas/editar/<int:pk>/', views.bodega_edit, name='bodega_edit'),
    path('bodegas/toggle-estado/<int:pk>/', views.bodega_toggle_estado, name='bodega_toggle_estado'),

    path('categorias/', views.categoria_list, name='categoria_list'),
    path('categorias/crear/', views.categoria_create, name='categoria_create'),
    path('categorias/editar/<int:pk>/', views.categoria_edit, name='categoria_edit'),
    path('subcategorias/crear/', views.subcategoria_create, name='subcategoria_create'),
    path('subcategorias/editar/<int:pk>/', views.subcategoria_edit, name='subcategoria_edit'),
    path('categorias/toggle_estado/<int:pk>/', views.categoria_toggle_estado, name='categoria_toggle_estado'),

    path('marcas/', views.marca_list, name='marca_list'),
    path('marcas/crear/', views.marca_create, name='marca_create'),
    path('marcas/editar/<int:pk>/', views.marca_edit, name='marca_edit'),
    path('marcas/toggle_estado/<int:pk>/', views.marca_toggle_estado, name='marca_toggle_estado'),

    path('unidades/', views.unidadmedida_list, name='unidadmedida_list'),
    path('unidades/crear/', views.unidadmedida_create, name='unidadmedida_create'),
    path('unidades/editar/<int:pk>/', views.unidadmedida_edit, name='unidadmedida_edit'),
    path('unidades/toggle_estado/<int:pk>/', views.unidadmedida_toggle_estado, name='unidadmedida_toggle_estado'),
    
    path('productos/', views.producto_list, name='producto_list'),
    path('productos/crear/', views.producto_create, name='producto_create'),
    path('productos/editar/<int:pk>/', views.producto_edit, name='producto_edit'),
    path('productos/precios/<int:pk>/', views.producto_precios, name='producto_precios'),
    path('productos/toggle_estado/<int:pk>/', views.producto_toggle_estado, name='producto_toggle_estado'),

    path('bodegas/productos_asignados/<int:bodega_id>/', views.bodega_productos_asignados, name='bodega_productos_asignados'),
    path('bodegas/asignar_producto/<int:bodega_id>/', views.bodega_asignar_producto, name='bodega_asignar_producto'),
]
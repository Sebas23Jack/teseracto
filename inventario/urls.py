from django.urls import path
from . import views

urlpatterns = [
    path('bodegas/', views.bodega_list, name='bodega_list'),
    path('bodegas/crear/', views.bodega_create, name='bodega_create'),
    path('bodegas/editar/<int:pk>/', views.bodega_edit, name='bodega_edit'),
    path('bodegas/toggle-estado/<int:pk>/', views.bodega_toggle_estado, name='bodega_toggle_estado'),
    path('unidades/', views.unidadmedida_list, name='unidadmedida_list'),
    path('unidades/crear/', views.unidadmedida_create, name='unidadmedida_create'),
    path('unidades/editar/<int:pk>/', views.unidadmedida_edit, name='unidadmedida_edit'),
    path('unidades/toggle-estado/<int:pk>/', views.unidadmedida_toggle_estado, name='unidadmedida_toggle_estado'),
    path('categorias/', views.categoria_list, name='categoria_list'),
    path('categorias/crear/', views.categoria_create, name='categoria_create'),
    path('categorias/editar/<int:pk>/', views.categoria_edit, name='categoria_edit'),
    path('categorias/toggle-estado/<int:pk>/', views.categoria_toggle_estado, name='categoria_toggle_estado'),
    path('subcategorias/', views.subcategoria_list, name='subcategoria_list'),
    path('subcategorias/crear/', views.subcategoria_create, name='subcategoria_create'),
    path('subcategorias/editar/<int:pk>/', views.subcategoria_edit, name='subcategoria_edit'),
    path('subcategorias/toggle-estado/<int:pk>/', views.subcategoria_toggle_estado, name='subcategoria_toggle_estado'),
]
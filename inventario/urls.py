from django.urls import path
from . import views

urlpatterns = [
    path('bodegas/', views.bodega_list, name='bodega_list'),
    path('bodegas/crear/', views.bodega_create, name='bodega_create'),
    path('bodegas/editar/<int:pk>/', views.bodega_edit, name='bodega_edit'),
    path('bodegas/toggle-estado/<int:pk>/', views.bodega_toggle_estado, name='bodega_toggle_estado'),
]
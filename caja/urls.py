from django.urls import path
from . import views

urlpatterns = [
    path('cajas/', views.caja_list, name='caja_list'),
    path('cajas/crear/', views.caja_create, name='caja_create'),
    path('cajas/editar/<int:pk>/', views.caja_edit, name='caja_edit'),
    path('cajas/toggle-estado/<int:pk>/', views.caja_toggle_estado, name='caja_toggle_estado'),
]
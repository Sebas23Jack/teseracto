from django.urls import path
from . import views

urlpatterns = [
    path('cajas/', views.caja_list, name='caja_list'),
    path('cajas/nueva/', views.caja_create, name='caja_create'),
    path('cajas/<int:pk>/editar/', views.caja_edit, name='caja_edit'),
    path('cajas/<int:pk>/historial/', views.caja_historial, name='caja_historial'),
    path('cajas/<int:pk>/abrir/', views.caja_abrir, name='caja_abrir'),
    path('cajas/<int:pk>/arqueo/', views.caja_arqueo, name='caja_arqueo'),
    path('cajas/<int:pk>/cerrar/', views.caja_cerrar, name='caja_cerrar'),
    path('cajas/<int:pk>/movimiento/', views.caja_movimiento, name='caja_movimiento'),
    path('cajas/<int:pk>/desactivar/', views.caja_desactivar, name='caja_desactivar'),

]
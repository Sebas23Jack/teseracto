from django.urls import path
from empresa.views import views, dashboard_views

urlpatterns = [
    path('empresas/', views.empresa_list, name='empresa_list'),
    path('empresas/crear/', views.empresa_create, name='empresa_create'),
    path('empresas/editar/<int:pk>/', views.empresa_edit, name='empresa_edit'),
    path('empresas/cambiar-estado/<int:pk>/', views.empresa_toggle_estado, name='empresa_toggle_estado'),
    path('empresas/<int:empresa_pk>/sucursales/', views.sucursal_list, name='sucursal_list'),
    path('empresas/<int:empresa_pk>/sucursales/crear/', views.sucursal_create, name='sucursal_create'),
    path('empresas/<int:empresa_pk>/sucursales/editar/<int:pk>/', views.sucursal_edit, name='sucursal_edit'),
    path('empresas/<int:empresa_pk>/sucursales/cambiar-estado/<int:pk>/', views.sucursal_toggle_estado, name='sucursal_toggle_estado'),
]
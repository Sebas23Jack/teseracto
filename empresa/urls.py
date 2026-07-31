from django.urls import path
from empresa.views import views, dashboard_views

urlpatterns = [
    path('dashboard/', dashboard_views.redirect_dashboard, name='dashboard'),
    path('dashboard_admin/', dashboard_views.dashboard_view, name='dashboard_admin'),
    path('dashboard/compras/', dashboard_views.compras_dashboard, name='compras_dashboard'),
    path('dashboard/employee/', dashboard_views.employee_dashboard, name='employee_dashboard'),
    path('dashboard/data/', dashboard_views.dashboard_data_api, name='dashboard_data'),
    
    path('empresas/', views.empresa_list, name='empresa_list'),
    path('empresas/crear/', views.empresa_create, name='empresa_create'),
    path('empresas/editar/<int:pk>/', views.empresa_edit, name='empresa_edit'),
    path('empresas/cambiar-estado/<int:pk>/', views.empresa_toggle_estado, name='empresa_toggle_estado'),
    path('empresas/<int:empresa_pk>/sucursales/', views.sucursal_list, name='sucursal_list'),
    path('empresas/<int:empresa_pk>/sucursales/crear/', views.sucursal_create, name='sucursal_create'),
    path('empresas/<int:empresa_pk>/sucursales/editar/<int:pk>/', views.sucursal_edit, name='sucursal_edit'),
    path('empresas/<int:empresa_pk>/sucursales/cambiar-estado/<int:pk>/', views.sucursal_toggle_estado, name='sucursal_toggle_estado'),
    path('configuraciones/', views.configuracion_list, name='configuracion_list'),
    path('configuraciones/crear/', views.configuracion_create, name='configuracion_create'),
    path('configuraciones/editar/<int:pk>/', views.configuracion_edit, name='configuracion_edit'),
    path('configuraciones/toggle-estado/<int:pk>/', views.configuracion_toggle_estado, name='configuracion_toggle_estado'),
    
    path('empresas/<int:empresa_pk>/configuraciones/asignar/', views.asignar_configuraciones, name='asignar_configuraciones'),
    path('empresas/<int:empresa_pk>/configuraciones/asignar/crear', views.asignacion_crear, name='asignacion_crear'),
    path('empresas/<int:empresa_pk>/configuraciones/asignar/editar/<int:pk>/', views.asignacion_editar, name='asignacion_editar'),
    path('empresas/<int:empresa_pk>/configuraciones/asignar/toggle_estado/<int:pk>/', views.asignacion_toggle_estado, name='asignacion_toggle_estado'),

    path('sucursales/<int:sucursal_codigo>/cajas/', views.caja_list_sucursal, name='caja_list_sucursal'),
    path('sucursales/<int:sucursal_codigo>/cajas/asignar/', views.caja_asignar_sucursal, name='caja_asignar_sucursal'),
    path('sucursales/<int:sucursal_codigo>/cajas/quitar/<int:caja_id>/', views.caja_quitar_sucursal, name='caja_quitar_sucursal'),
]

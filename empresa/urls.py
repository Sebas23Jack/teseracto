from django.urls import path
from . import views
from empresa.views import dashboard_views, views
urlpatterns = [    
    path('dashboard/', dashboard_views.Dashboard, name='dashboard'),
    path('empresa/editar/', views.empresa_edit, name='empresa_edit'),

    path('sucursales/', views.sucursal_list, name='sucursal_list'),
    path('sucursales/crear/', views.sucursal_create, name='sucursal_create'),
    path('sucursales/editar/<int:pk>/', views.sucursal_edit, name='sucursal_edit'),
    path('sucursales/toggle-estado/<int:pk>/', views.sucursal_toggle_estado, name='sucursal_toggle_estado'),
]
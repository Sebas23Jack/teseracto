from django.urls import path
from . import views

urlpatterns = [
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('empleados/', views.empleado_list, name='empleado_list'),
    path('empleados/crear/', views.empleado_create, name='empleado_create'),
    path('empleados/editar/<int:pk>/', views.empleado_edit, name='empleado_edit'),
    path('empleados/toggle_estado/<int:pk>/', views.empleado_toggle_estado, name='empleado_toggle_estado'),
    path('empleados/reenviar_credenciales/<int:pk>/', views.empleado_reenviar_credenciales, name='empleado_reenviar_credenciales'),
    path('empleados/asignar_roles/<int:pk>/', views.empleado_asignar_roles, name='empleado_asignar_roles'),
    path('grupos/', views.grupo_list, name='grupo_list'),
    path('grupos/crear/', views.grupo_create, name='grupo_create'),
    path('grupos/editar/<int:pk>/', views.grupo_edit, name='grupo_edit'),
    path('api/permissions/', views.get_all_permissions, name='get_all_permissions'),
    path('empleados/asignar-caja/<int:pk>/', views.empleado_asignar_caja, name='empleado_asignar_caja'),
]
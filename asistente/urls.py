from django.urls import path

from . import views

urlpatterns = [
    path("asistente/", views.asistente_view, name="asistente"),
    path("asistente/estado/", views.estado_view, name="asistente_estado"),
    path("asistente/reportes/", views.reportes_view, name="asistente_reportes"),
    path("asistente/reportes/<str:nombre>/", views.descargar_reporte_view, name="asistente_descargar_reporte"),
    path("asistente/reportes/<str:nombre>/eliminar/", views.eliminar_reporte_view, name="asistente_eliminar_reporte"),
]

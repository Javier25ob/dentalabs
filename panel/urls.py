from django.urls import path

from . import views

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("reportes/", views.reportes, name="reportes"),
    path("reportes/trabajos.csv", views.reporte_trabajos, name="reporte_trabajos"),
    path("reportes/inventario.csv", views.reporte_inventario, name="reporte_inventario"),
    path("reportes/entregas.csv", views.reporte_entregas, name="reporte_entregas"),
    path("notificaciones/", views.notificaciones, name="notificaciones"),
    path("notificaciones/<int:pk>/", views.notificacion_abrir, name="notificacion_abrir"),
    path("notificaciones/leer-todas/", views.notificaciones_leer_todas, name="notificaciones_leer_todas"),
]

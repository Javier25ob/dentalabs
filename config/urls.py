"""Rutas principales: cada módulo tiene su propio archivo urls.py."""
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("cuentas.urls")),      # login, logout, usuarios
    path("", include("panel.urls")),        # dashboard, reportes, notificaciones
    path("clientes/", include("clientes.urls")),
    path("trabajos/", include("trabajos.urls")),
    path("pedidos/", include("pedidos.urls")),
    path("inventario/", include("inventario.urls")),
    path("citas/", include("citas.urls")),
]

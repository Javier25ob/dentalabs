from django.urls import path

from . import views

urlpatterns = [
    path("", views.clientes_lista, name="clientes"),
    path("nuevo/", views.cliente_crear, name="cliente_crear"),
    path("<int:pk>/", views.cliente_detalle, name="cliente_detalle"),
    path("<int:pk>/editar/", views.cliente_editar, name="cliente_editar"),
]

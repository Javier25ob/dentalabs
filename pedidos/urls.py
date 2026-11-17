from django.urls import path

from . import views

urlpatterns = [
    path("", views.pedidos_lista, name="pedidos"),
    path("nuevo/", views.pedido_crear, name="pedido_crear"),
    path("entregas/", views.entregas_lista, name="entregas"),
    path("<int:pk>/", views.pedido_detalle, name="pedido_detalle"),
    path("<int:pk>/editar/", views.pedido_editar, name="pedido_editar"),
    path("<int:pk>/agregar/", views.pedido_agregar_trabajos, name="pedido_agregar_trabajos"),
    path("<int:pk>/quitar/<int:trabajo_pk>/", views.pedido_quitar_trabajo, name="pedido_quitar_trabajo"),
    path("<int:pk>/estado/", views.pedido_estado, name="pedido_estado"),
    path("<int:pk>/entregar/", views.pedido_entregar, name="pedido_entregar"),
]

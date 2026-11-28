from django.urls import path

from . import views

urlpatterns = [
    path("", views.inventario_lista, name="inventario"),
    path("nuevo/", views.material_crear, name="material_crear"),
    path("<int:pk>/", views.material_detalle, name="material_detalle"),
    path("<int:pk>/editar/", views.material_editar, name="material_editar"),
    path("<int:pk>/movimiento/", views.movimiento_crear, name="movimiento_crear"),
]

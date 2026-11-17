from django.urls import path

from . import views

urlpatterns = [
    path("", views.trabajos_lista, name="trabajos"),
    path("nuevo/", views.trabajo_crear, name="trabajo_crear"),
    path("<int:pk>/", views.trabajo_detalle, name="trabajo_detalle"),
    path("<int:pk>/editar/", views.trabajo_editar, name="trabajo_editar"),
    path("<int:pk>/estado/", views.trabajo_estado, name="trabajo_estado"),
]

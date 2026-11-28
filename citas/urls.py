from django.urls import path

from . import views

urlpatterns = [
    path("", views.citas_lista, name="citas"),
    path("nueva/", views.cita_crear, name="cita_crear"),
    path("<int:pk>/", views.cita_detalle, name="cita_detalle"),
    path("<int:pk>/editar/", views.cita_editar, name="cita_editar"),
    path("<int:pk>/estado/", views.cita_estado, name="cita_estado"),
]

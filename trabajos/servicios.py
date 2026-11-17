"""
Lógica de negocio de los trabajos. Se deja aquí (y no en las vistas) para
poder usarla desde varios lugares, por ejemplo al registrar una entrega.
"""
from django.urls import reverse

from panel.utils import notificar_gestion

from .models import HistorialEstado, Trabajo


def cambiar_estado(trabajo, nuevo_estado, usuario, nota=""):
    """
    Cambia el estado de un trabajo y deja constancia en el historial.
    Si el trabajo queda TERMINADO, avisa a propietarios y administradores.
    """
    anterior = trabajo.estado
    trabajo.estado = nuevo_estado
    trabajo.save()

    HistorialEstado.objects.create(
        trabajo=trabajo,
        estado_anterior=anterior,
        estado_nuevo=nuevo_estado,
        usuario=usuario,
        nota=nota,
    )

    if nuevo_estado == Trabajo.TERMINADO:
        notificar_gestion(
            f"El trabajo {trabajo.codigo} ({trabajo.paciente}) quedó terminado.",
            reverse("trabajo_detalle", args=[trabajo.pk]),
        )


def registrar_creacion(trabajo, usuario):
    """Primera línea del historial: cuando se recibe el trabajo."""
    HistorialEstado.objects.create(
        trabajo=trabajo,
        estado_anterior="",
        estado_nuevo=trabajo.estado,
        usuario=usuario,
        nota="Trabajo registrado",
    )

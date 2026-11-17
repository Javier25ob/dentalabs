"""Funciones para crear notificaciones desde cualquier módulo."""
from django.contrib.auth.models import User

from cuentas.models import Perfil

from .models import Notificacion


def notificar(usuarios, mensaje, enlace=""):
    """Crea una notificación para cada usuario de la lista."""
    for usuario in usuarios:
        Notificacion.objects.create(usuario=usuario, mensaje=mensaje, enlace=enlace)


def notificar_gestion(mensaje, enlace=""):
    """Avisa a los propietarios y administradores."""
    usuarios = User.objects.filter(
        is_active=True,
        perfil__rol__in=[Perfil.PROPIETARIO, Perfil.ADMINISTRADOR],
    )
    notificar(usuarios, mensaje, enlace)

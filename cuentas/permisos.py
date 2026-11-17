"""
Control de acceso por rol.

Uso en una vista:
    @rol_requerido("PROPIETARIO", "ADMINISTRADOR")
    def mi_vista(request): ...
Si el usuario no tiene alguno de esos roles, se le avisa y se le
devuelve al dashboard.
"""
from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect

from .models import Perfil

# Grupos de roles que usamos en varias vistas
GESTION = (Perfil.PROPIETARIO, Perfil.ADMINISTRADOR)
SOLO_PROPIETARIO = (Perfil.PROPIETARIO,)


def rol_de(usuario):
    """Devuelve el rol del usuario (o None si no ha iniciado sesión)."""
    if not usuario.is_authenticated:
        return None
    perfil = getattr(usuario, "perfil", None)
    return perfil.rol if perfil else Perfil.TECNICO


def rol_requerido(*roles_permitidos):
    def decorador(vista):
        @wraps(vista)
        @login_required
        def envoltura(request, *args, **kwargs):
            if rol_de(request.user) not in roles_permitidos:
                messages.error(request, "No tienes permiso para entrar a esa sección.")
                return redirect("dashboard")
            return vista(request, *args, **kwargs)
        return envoltura
    return decorador

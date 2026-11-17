"""
Variables que quedan disponibles en TODAS las plantillas:
  - notificaciones_sin_leer: número que se muestra en la campana
  - rol_actual: rol del usuario, para mostrar u ocultar opciones del menú
"""
from cuentas.permisos import rol_de

from .models import Notificacion


def notificaciones(request):
    if not request.user.is_authenticated:
        return {}
    sin_leer = Notificacion.objects.filter(usuario=request.user, leida=False).count()
    return {"notificaciones_sin_leer": sin_leer, "rol_actual": rol_de(request.user)}

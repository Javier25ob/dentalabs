"""Lógica de las citas: choques de horario y recordatorios."""
from datetime import timedelta

from django.urls import reverse
from django.utils import timezone

from panel.utils import notificar, notificar_gestion

from .models import Cita


def hay_choque(responsable, inicio, duracion_min, excluir_pk=None):
    """True si el responsable ya tiene otra cita programada que se cruza con este horario."""
    if responsable is None:
        return False
    fin = inicio + timedelta(minutes=duracion_min)
    otras = Cita.objects.filter(responsable=responsable, estado=Cita.PROGRAMADA)
    if excluir_pk:
        otras = otras.exclude(pk=excluir_pk)
    # Dos citas se cruzan si una empieza antes de que la otra termine
    return any(c.fecha_hora < fin and c.fin > inicio for c in otras.filter(
        fecha_hora__lt=fin, fecha_hora__gt=inicio - timedelta(days=1)))


def generar_recordatorios(horas=24):
    """
    Avisa (una sola vez) de las citas que ocurren dentro de las próximas `horas`.
    Se ejecuta con: python manage.py enviar_recordatorios  (o programándolo cada hora).
    Devuelve cuántas citas se avisaron.
    """
    ahora = timezone.now()
    pendientes = Cita.objects.filter(
        estado=Cita.PROGRAMADA, recordatorio_enviado=False,
        fecha_hora__gte=ahora, fecha_hora__lte=ahora + timedelta(hours=horas),
    ).select_related("cliente", "responsable")
    total = 0
    for cita in pendientes:
        hora = timezone.localtime(cita.fecha_hora).strftime("%d/%m %H:%M")
        texto = f"Recordatorio: {cita.get_tipo_display().lower()} con {cita.cliente.nombre} el {hora}."
        enlace = reverse("cita_detalle", args=[cita.pk])
        if cita.responsable:
            notificar([cita.responsable], texto, enlace)
        else:
            notificar_gestion(texto, enlace)
        cita.recordatorio_enviado = True
        cita.save(update_fields=["recordatorio_enviado"])
        total += 1
    return total

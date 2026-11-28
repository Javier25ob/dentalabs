from datetime import timedelta

from django.contrib.auth.models import User
from django.db import models
from django.utils import timezone


class Cita(models.Model):
    """Una cita con un cliente: prueba de un trabajo, entrega, recogida o reunión."""
    PRUEBA = "PRUEBA"
    ENTREGA = "ENTREGA"
    RECOGIDA = "RECOGIDA"
    REUNION = "REUNION"
    TIPOS = [(PRUEBA, "Prueba de trabajo"), (ENTREGA, "Entrega"),
             (RECOGIDA, "Recogida de impresiones/modelos"), (REUNION, "Reunión")]

    PROGRAMADA = "PROGRAMADA"
    REALIZADA = "REALIZADA"
    CANCELADA = "CANCELADA"
    ESTADOS = [(PROGRAMADA, "Programada"), (REALIZADA, "Realizada"), (CANCELADA, "Cancelada")]

    cliente = models.ForeignKey("clientes.Cliente", on_delete=models.PROTECT, related_name="citas")
    trabajo = models.ForeignKey("trabajos.Trabajo", on_delete=models.SET_NULL, null=True, blank=True,
                                related_name="citas")
    tipo = models.CharField(max_length=10, choices=TIPOS, default=PRUEBA)
    fecha_hora = models.DateTimeField("Fecha y hora")
    duracion_min = models.PositiveIntegerField("Duración (minutos)", default=30)
    estado = models.CharField(max_length=10, choices=ESTADOS, default=PROGRAMADA)
    responsable = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True,
                                    related_name="citas_asignadas")
    nota = models.CharField(max_length=200, blank=True)
    recordatorio_enviado = models.BooleanField(default=False)
    creado_por = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name="citas_creadas")
    creado = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["fecha_hora"]

    @property
    def fin(self):
        return self.fecha_hora + timedelta(minutes=self.duracion_min)

    @property
    def clase_estado(self):
        return {self.PROGRAMADA: "primary", self.REALIZADA: "success", self.CANCELADA: "secondary"}[self.estado]

    @property
    def vencida(self):
        """Programada cuya hora ya pasó sin marcarse como realizada."""
        return self.estado == self.PROGRAMADA and self.fin < timezone.now()

    def __str__(self):
        return f"{self.get_tipo_display()} · {self.cliente.nombre} · {self.fecha_hora:%d/%m/%Y %H:%M}"

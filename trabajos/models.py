from django.contrib.auth.models import User
from django.db import models
from django.utils import timezone


class Trabajo(models.Model):
    """Una pieza o prótesis dental que el laboratorio fabrica para un cliente."""

    # Tipos de trabajo
    CORONA = "CORONA"
    PUENTE = "PUENTE"
    PROTESIS_TOTAL = "PROTESIS_TOTAL"
    PROTESIS_PARCIAL = "PROTESIS_PARCIAL"
    CARILLA = "CARILLA"
    INCRUSTACION = "INCRUSTACION"
    OTRO = "OTRO"
    TIPOS = [
        (CORONA, "Corona"),
        (PUENTE, "Puente"),
        (PROTESIS_TOTAL, "Prótesis total"),
        (PROTESIS_PARCIAL, "Prótesis parcial"),
        (CARILLA, "Carilla"),
        (INCRUSTACION, "Incrustación"),
        (OTRO, "Otro"),
    ]

    # Estados por los que pasa un trabajo (de izquierda a derecha)
    RECIBIDO = "RECIBIDO"
    EN_PROCESO = "EN_PROCESO"
    EN_PRUEBA = "EN_PRUEBA"
    TERMINADO = "TERMINADO"
    ENTREGADO = "ENTREGADO"
    ESTADOS = [
        (RECIBIDO, "Recibido"),
        (EN_PROCESO, "En proceso"),
        (EN_PRUEBA, "En prueba"),
        (TERMINADO, "Terminado"),
        (ENTREGADO, "Entregado"),
    ]

    cliente = models.ForeignKey("clientes.Cliente", on_delete=models.PROTECT, related_name="trabajos")
    pedido = models.ForeignKey("pedidos.Pedido", on_delete=models.SET_NULL,
                               null=True, blank=True, related_name="trabajos")
    paciente = models.CharField("Paciente", max_length=150)
    tipo = models.CharField(max_length=20, choices=TIPOS, default=CORONA)
    descripcion = models.TextField("Descripción", blank=True)
    color = models.CharField("Color / tono", max_length=30, blank=True)
    fecha_recepcion = models.DateField("Fecha de recepción", default=timezone.localdate)
    fecha_entrega_estimada = models.DateField("Entrega estimada")
    estado = models.CharField(max_length=15, choices=ESTADOS, default=RECIBIDO)
    tecnico = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True,
                                related_name="trabajos_asignados", verbose_name="Técnico asignado")
    precio = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    creado_por = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True,
                                   related_name="trabajos_creados")
    creado = models.DateTimeField(auto_now_add=True)
    actualizado = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["fecha_entrega_estimada", "id"]

    @property
    def codigo(self):
        return f"T-{self.pk:04d}"

    @property
    def esta_vencido(self):
        """True si ya pasó la fecha de entrega y todavía no se ha entregado."""
        return self.estado != self.ENTREGADO and self.fecha_entrega_estimada < timezone.localdate()

    @property
    def clase_estado(self):
        """Color del distintivo (badge) de Bootstrap según el estado."""
        return {
            self.RECIBIDO: "secondary",
            self.EN_PROCESO: "primary",
            self.EN_PRUEBA: "warning",
            self.TERMINADO: "info",
            self.ENTREGADO: "success",
        }[self.estado]

    def __str__(self):
        return f"{self.codigo} - {self.get_tipo_display()} ({self.paciente})"


class HistorialEstado(models.Model):
    """
    Guarda CADA cambio de estado de un trabajo: quién lo hizo y cuándo.
    Esto es la trazabilidad del proyecto.
    """
    trabajo = models.ForeignKey(Trabajo, on_delete=models.CASCADE, related_name="historial")
    estado_anterior = models.CharField(max_length=15, blank=True)
    estado_nuevo = models.CharField(max_length=15)
    usuario = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    fecha = models.DateTimeField(auto_now_add=True)
    nota = models.CharField(max_length=200, blank=True)

    class Meta:
        ordering = ["-fecha", "-id"]
        verbose_name_plural = "historial de estados"

    @property
    def nombre_estado(self):
        """Nombre legible del estado nuevo (ej. 'En proceso')."""
        return dict(Trabajo.ESTADOS).get(self.estado_nuevo, self.estado_nuevo)

    def __str__(self):
        return f"{self.trabajo.codigo}: {self.estado_anterior} -> {self.estado_nuevo}"

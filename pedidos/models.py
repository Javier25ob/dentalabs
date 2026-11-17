from django.contrib.auth.models import User
from django.db import models
from django.db.models import Sum
from django.utils import timezone


class Pedido(models.Model):
    """
    Un pedido agrupa varios trabajos dentales de un mismo cliente
    (por ejemplo: 3 coronas y 1 puente que se entregan juntos).
    """
    PENDIENTE = "PENDIENTE"
    EN_PREPARACION = "EN_PREPARACION"
    LISTO = "LISTO"
    ENTREGADO = "ENTREGADO"
    CANCELADO = "CANCELADO"
    ESTADOS = [
        (PENDIENTE, "Pendiente"),
        (EN_PREPARACION, "En preparación"),
        (LISTO, "Listo para entregar"),
        (ENTREGADO, "Entregado"),
        (CANCELADO, "Cancelado"),
    ]

    cliente = models.ForeignKey("clientes.Cliente", on_delete=models.PROTECT, related_name="pedidos")
    fecha = models.DateField(default=timezone.localdate)
    fecha_entrega_estimada = models.DateField("Entrega estimada", null=True, blank=True)
    estado = models.CharField(max_length=15, choices=ESTADOS, default=PENDIENTE)
    observaciones = models.TextField(blank=True)
    creado_por = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    creado = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-fecha", "-id"]

    @property
    def numero(self):
        return f"P-{self.pk:04d}"

    @property
    def clase_estado(self):
        """Color del distintivo (badge) de Bootstrap según el estado."""
        return {
            self.PENDIENTE: "secondary",
            self.EN_PREPARACION: "primary",
            self.LISTO: "info",
            self.ENTREGADO: "success",
            self.CANCELADO: "danger",
        }[self.estado]

    def total(self):
        """Suma de los precios de los trabajos del pedido."""
        return self.trabajos.aggregate(t=Sum("precio"))["t"] or 0

    def __str__(self):
        return f"{self.numero} - {self.cliente.nombre}"


class Entrega(models.Model):
    """Registro de cuándo y a quién se le entregó un pedido."""
    pedido = models.ForeignKey(Pedido, on_delete=models.CASCADE, related_name="entregas")
    fecha = models.DateTimeField(default=timezone.now)
    entregado_por = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    recibido_por = models.CharField("Recibido por", max_length=150)
    observaciones = models.TextField(blank=True)

    class Meta:
        ordering = ["-fecha"]

    def __str__(self):
        return f"Entrega de {self.pedido.numero}"

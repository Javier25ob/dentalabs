from django.contrib.auth.models import User
from django.db import models


class Notificacion(models.Model):
    """Aviso dirigido a un usuario (aparece en la campana del menú)."""
    usuario = models.ForeignKey(User, on_delete=models.CASCADE, related_name="notificaciones")
    mensaje = models.CharField(max_length=250)
    enlace = models.CharField(max_length=200, blank=True)  # a dónde lleva al hacer clic
    leida = models.BooleanField(default=False)
    creada = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-creada", "-id"]
        verbose_name_plural = "notificaciones"

    def __str__(self):
        return f"{self.usuario.username}: {self.mensaje[:40]}"

from django.contrib.auth.models import User
from django.db import models


class Perfil(models.Model):
    """
    Datos extra de cada usuario. Django ya trae la tabla User (usuario y
    contraseña); aquí solo agregamos el ROL, que define qué puede hacer.
    """
    PROPIETARIO = "PROPIETARIO"
    ADMINISTRADOR = "ADMINISTRADOR"
    TECNICO = "TECNICO"
    ROLES = [
        (PROPIETARIO, "Propietario"),
        (ADMINISTRADOR, "Administrador"),
        (TECNICO, "Técnico"),
    ]

    usuario = models.OneToOneField(User, on_delete=models.CASCADE, related_name="perfil")
    rol = models.CharField(max_length=15, choices=ROLES, default=TECNICO)
    telefono = models.CharField(max_length=20, blank=True)

    def __str__(self):
        return f"{self.usuario.username} ({self.get_rol_display()})"

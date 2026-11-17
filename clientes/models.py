from django.db import models


class Cliente(models.Model):
    """Un odontólogo o consultorio que le manda trabajos al laboratorio."""
    nombre = models.CharField("Nombre del odontólogo", max_length=150)
    consultorio = models.CharField(max_length=150, blank=True)
    telefono = models.CharField("Teléfono", max_length=20, blank=True)
    correo = models.EmailField(blank=True)
    direccion = models.CharField("Dirección", max_length=200, blank=True)
    ciudad = models.CharField(max_length=80, default="Aguachica")
    activo = models.BooleanField(default=True)
    creado = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["nombre"]

    def __str__(self):
        if self.consultorio:
            return f"{self.nombre} — {self.consultorio}"
        return self.nombre

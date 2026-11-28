from django import forms
from django.contrib.auth.models import User
from django.utils import timezone

from clientes.models import Cliente
from config.formularios import BootstrapMixin, campo_fecha_hora
from trabajos.models import Trabajo

from .models import Cita
from .servicios import hay_choque


class CitaForm(BootstrapMixin, forms.ModelForm):
    class Meta:
        model = Cita
        fields = ["cliente", "tipo", "trabajo", "fecha_hora", "duracion_min", "responsable", "nota"]
        widgets = {"fecha_hora": campo_fecha_hora()}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["fecha_hora"].input_formats = ["%Y-%m-%dT%H:%M", "%Y-%m-%d %H:%M"]
        self.fields["cliente"].queryset = Cliente.objects.filter(activo=True)
        self.fields["trabajo"].queryset = Trabajo.objects.exclude(estado=Trabajo.ENTREGADO)
        self.fields["trabajo"].label_from_instance = lambda t: f"{t.codigo} · {t.paciente}"
        self.fields["trabajo"].empty_label = "— Ninguno —"
        self.fields["trabajo"].required = False
        self.fields["responsable"].queryset = User.objects.filter(is_active=True).order_by("first_name")
        self.fields["responsable"].label_from_instance = lambda u: u.get_full_name() or u.username
        self.fields["responsable"].empty_label = "— Sin asignar —"
        self.fields["duracion_min"].min_value = 5

    def clean(self):
        datos = super().clean()
        cliente, trabajo = datos.get("cliente"), datos.get("trabajo")
        if cliente and trabajo and trabajo.cliente_id != cliente.pk:
            self.add_error("trabajo", "Ese trabajo no pertenece al cliente elegido.")
        inicio, duracion = datos.get("fecha_hora"), datos.get("duracion_min")
        if inicio and duracion:
            if not self.instance.pk and inicio < timezone.now():
                self.add_error("fecha_hora", "La cita no puede quedar en el pasado.")
            elif hay_choque(datos.get("responsable"), inicio, duracion, self.instance.pk):
                self.add_error("fecha_hora", "El responsable ya tiene otra cita en ese horario.")
        return datos

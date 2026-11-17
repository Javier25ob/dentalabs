from django import forms

from config.formularios import BootstrapMixin

from .models import Cliente


class ClienteForm(BootstrapMixin, forms.ModelForm):
    class Meta:
        model = Cliente
        fields = ["nombre", "consultorio", "telefono", "correo", "direccion", "ciudad", "activo"]

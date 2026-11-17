from django import forms
from django.contrib.auth.models import User

from clientes.models import Cliente
from config.formularios import BootstrapMixin, campo_fecha

from .models import Trabajo


class TrabajoForm(BootstrapMixin, forms.ModelForm):
    class Meta:
        model = Trabajo
        fields = ["cliente", "paciente", "tipo", "descripcion", "color",
                  "fecha_recepcion", "fecha_entrega_estimada", "tecnico", "precio"]
        widgets = {
            "fecha_recepcion": campo_fecha(),
            "fecha_entrega_estimada": campo_fecha(),
            "descripcion": forms.Textarea(attrs={"rows": 3}),
        }

    def __init__(self, *args, puede_precio=True, **kwargs):
        super().__init__(*args, **kwargs)
        # Solo se pueden elegir clientes activos (más el actual si se está editando)
        clientes = Cliente.objects.filter(activo=True)
        if self.instance.pk:
            clientes = Cliente.objects.filter(activo=True) | Cliente.objects.filter(pk=self.instance.cliente_id)
        self.fields["cliente"].queryset = clientes.distinct()

        # Solo se pueden asignar usuarios activos, mostrando su nombre completo
        self.fields["tecnico"].queryset = User.objects.filter(is_active=True).order_by("first_name")
        self.fields["tecnico"].label_from_instance = lambda u: u.get_full_name() or u.username
        self.fields["tecnico"].empty_label = "— Sin asignar —"

        # Los técnicos no ven ni modifican el precio
        if not puede_precio:
            del self.fields["precio"]

    def clean(self):
        datos = super().clean()
        recepcion = datos.get("fecha_recepcion")
        entrega = datos.get("fecha_entrega_estimada")
        if recepcion and entrega and entrega < recepcion:
            self.add_error("fecha_entrega_estimada",
                           "La entrega no puede ser antes de la fecha de recepción.")
        return datos


class CambiarEstadoForm(BootstrapMixin, forms.Form):
    # No se incluye "Entregado": la entrega se registra desde el módulo de Pedidos
    estado = forms.ChoiceField(
        label="Nuevo estado",
        choices=[(c, n) for c, n in Trabajo.ESTADOS if c != Trabajo.ENTREGADO],
    )
    nota = forms.CharField(label="Nota (opcional)", max_length=200, required=False)

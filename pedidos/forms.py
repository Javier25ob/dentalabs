from django import forms

from clientes.models import Cliente
from config.formularios import BootstrapMixin, campo_fecha
from trabajos.models import Trabajo

from .models import Entrega, Pedido


class PedidoForm(BootstrapMixin, forms.ModelForm):
    class Meta:
        model = Pedido
        fields = ["cliente", "fecha", "fecha_entrega_estimada", "observaciones"]
        widgets = {
            "fecha": campo_fecha(),
            "fecha_entrega_estimada": campo_fecha(),
            "observaciones": forms.Textarea(attrs={"rows": 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["cliente"].queryset = Cliente.objects.filter(activo=True)
        if self.instance.pk:
            # Un pedido ya creado no cambia de cliente (sus trabajos son de ese cliente)
            self.fields["cliente"].disabled = True


class AgregarTrabajosForm(BootstrapMixin, forms.Form):
    trabajos = forms.ModelMultipleChoiceField(
        label="Trabajos disponibles del cliente",
        queryset=Trabajo.objects.none(),
        widget=forms.CheckboxSelectMultiple,
    )

    def __init__(self, *args, pedido, **kwargs):
        super().__init__(*args, **kwargs)
        # Solo trabajos del mismo cliente que aún no están en ningún pedido
        self.fields["trabajos"].queryset = Trabajo.objects.filter(
            cliente=pedido.cliente, pedido__isnull=True
        ).exclude(estado=Trabajo.ENTREGADO)
        self.fields["trabajos"].label_from_instance = (
            lambda t: f"{t.codigo} · {t.paciente} · {t.get_tipo_display()} ({t.get_estado_display()})"
        )


class CambiarEstadoPedidoForm(BootstrapMixin, forms.Form):
    # "Entregado" se alcanza solo registrando la entrega
    estado = forms.ChoiceField(
        label="Estado",
        choices=[(c, n) for c, n in Pedido.ESTADOS if c != Pedido.ENTREGADO],
    )


class EntregaForm(BootstrapMixin, forms.ModelForm):
    class Meta:
        model = Entrega
        fields = ["recibido_por", "observaciones"]
        widgets = {"observaciones": forms.Textarea(attrs={"rows": 3})}

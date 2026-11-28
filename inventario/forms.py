from decimal import Decimal

from django import forms

from config.formularios import BootstrapMixin
from trabajos.models import Trabajo

from .models import Material, MovimientoInventario


class MaterialForm(BootstrapMixin, forms.ModelForm):
    class Meta:
        model = Material
        fields = ["nombre", "categoria", "unidad", "stock_minimo", "costo_unitario", "proveedor", "activo"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # El stock inicial solo se pide al crear; después cambia únicamente con movimientos
        if not self.instance.pk:
            self.fields["stock_inicial"] = forms.DecimalField(
                label="Stock inicial", min_value=Decimal("0"), max_digits=10, decimal_places=2,
                initial=0, widget=forms.NumberInput(attrs={"class": "form-control", "step": "0.01"}))
            self.order_fields(["nombre", "categoria", "unidad", "stock_inicial", "stock_minimo",
                               "costo_unitario", "proveedor", "activo"])


class MovimientoForm(BootstrapMixin, forms.ModelForm):
    class Meta:
        model = MovimientoInventario
        fields = ["tipo", "cantidad", "trabajo", "nota"]
        widgets = {"cantidad": forms.NumberInput(attrs={"step": "0.01", "min": "0"})}

    def __init__(self, *args, puede_gestionar=True, **kwargs):
        super().__init__(*args, **kwargs)
        # Los técnicos solo registran salidas (uso de material)
        if not puede_gestionar:
            self.fields["tipo"].choices = [(MovimientoInventario.SALIDA, "Salida (uso en un trabajo)")]
        self.fields["trabajo"].queryset = Trabajo.objects.exclude(estado=Trabajo.ENTREGADO)
        self.fields["trabajo"].label_from_instance = lambda t: f"{t.codigo} · {t.paciente}"
        self.fields["trabajo"].empty_label = "— Ninguno —"
        self.fields["trabajo"].required = False
        self.fields["cantidad"].min_value = Decimal("0")

    def clean_cantidad(self):
        cantidad = self.cleaned_data["cantidad"]
        if cantidad < 0:
            raise forms.ValidationError("La cantidad no puede ser negativa.")
        return cantidad

    def clean(self):
        datos = super().clean()
        if datos.get("tipo") in (MovimientoInventario.ENTRADA, MovimientoInventario.SALIDA) \
                and datos.get("cantidad") == 0:
            self.add_error("cantidad", "La cantidad debe ser mayor que cero.")
        return datos

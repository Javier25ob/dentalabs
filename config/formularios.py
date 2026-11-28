"""Utilidades compartidas por todos los formularios."""
from django import forms


class BootstrapMixin:
    """
    Le agrega las clases de Bootstrap a todos los campos del formulario
    para que se vean bonitos sin repetir código en cada formulario.
    """
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for campo in self.fields.values():
            widget = campo.widget
            if isinstance(widget, forms.CheckboxInput):
                clase = "form-check-input"
            elif isinstance(widget, (forms.Select, forms.SelectMultiple)):
                clase = "form-select"
            else:
                clase = "form-control"
            widget.attrs["class"] = (widget.attrs.get("class", "") + " " + clase).strip()


def campo_fecha():
    """Campo de fecha con el calendario del navegador."""
    return forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d")


def campo_fecha_hora():
    """Campo de fecha y hora con el selector del navegador."""
    return forms.DateTimeInput(attrs={"type": "datetime-local"}, format="%Y-%m-%dT%H:%M")

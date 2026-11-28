from django import forms
from django.contrib.auth.forms import AuthenticationForm, PasswordChangeForm, UserCreationForm
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password

from config.formularios import BootstrapMixin

from .models import Perfil


class LoginForm(BootstrapMixin, AuthenticationForm):
    """Formulario de inicio de sesión con el estilo de Bootstrap."""


class UsuarioForm(BootstrapMixin, forms.Form):
    """
    Sirve para crear y para editar usuarios. Al crear, la contraseña es
    obligatoria; al editar, solo se cambia si se escribe una nueva.
    """
    username = forms.CharField(label="Usuario", max_length=150)
    first_name = forms.CharField(label="Nombre", max_length=150)
    last_name = forms.CharField(label="Apellido", max_length=150, required=False)
    email = forms.EmailField(label="Correo", required=False)
    rol = forms.ChoiceField(label="Rol", choices=Perfil.ROLES)
    password = forms.CharField(label="Contraseña", required=False,
                               widget=forms.PasswordInput(render_value=False))
    activo = forms.BooleanField(label="Usuario activo", required=False, initial=True)

    def __init__(self, *args, usuario=None, **kwargs):
        self.usuario = usuario  # el usuario que se está editando (None si es nuevo)
        super().__init__(*args, **kwargs)
        if usuario is None:
            self.fields["password"].required = True

    def clean_username(self):
        nombre = self.cleaned_data["username"].strip()
        repetido = User.objects.filter(username__iexact=nombre)
        if self.usuario:
            repetido = repetido.exclude(pk=self.usuario.pk)
        if repetido.exists():
            raise forms.ValidationError("Ya existe un usuario con ese nombre.")
        return nombre

    def clean_password(self):
        clave = self.cleaned_data["password"]
        if clave:
            validate_password(clave)  # aplica las reglas de contraseña segura
        return clave


class RegistroForm(BootstrapMixin, UserCreationForm):
    """Registro público: crea siempre un usuario con rol Técnico (el menor permiso)."""
    class Meta:
        model = User
        fields = ["first_name", "last_name", "username", "email"]
        labels = {"first_name": "Nombre", "last_name": "Apellido", "username": "Usuario", "email": "Correo"}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["first_name"].required = True
        self.fields["password1"].label = "Contraseña"
        self.fields["password2"].label = "Repite la contraseña"
        for campo in self.fields.values():
            campo.widget.attrs["class"] = "form-control"

    def clean_username(self):
        nombre = self.cleaned_data["username"].strip()
        if User.objects.filter(username__iexact=nombre).exists():
            raise forms.ValidationError("Ese usuario ya existe.")
        return nombre


class CambiarClaveForm(BootstrapMixin, PasswordChangeForm):
    """Cambio de contraseña con el estilo de Bootstrap."""
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["old_password"].label = "Contraseña actual"
        self.fields["new_password1"].label = "Contraseña nueva"
        self.fields["new_password2"].label = "Repite la contraseña nueva"

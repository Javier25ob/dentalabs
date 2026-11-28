from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import PasswordChangeView
from django.urls import reverse_lazy
from django.contrib.auth.models import User
from django.shortcuts import get_object_or_404, redirect, render

from .forms import CambiarClaveForm, RegistroForm, UsuarioForm
from .models import Perfil
from .permisos import SOLO_PROPIETARIO, rol_requerido


@rol_requerido(*SOLO_PROPIETARIO)
def usuarios_lista(request):
    usuarios = User.objects.select_related("perfil").order_by("username")
    return render(request, "cuentas/usuarios_lista.html", {"usuarios": usuarios})


@rol_requerido(*SOLO_PROPIETARIO)
def usuario_crear(request):
    form = UsuarioForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        datos = form.cleaned_data
        usuario = User.objects.create_user(
            username=datos["username"],
            password=datos["password"],
            first_name=datos["first_name"],
            last_name=datos["last_name"],
            email=datos["email"],
            is_active=datos["activo"],
        )
        # El perfil ya se creó solo (señal); aquí le ponemos el rol elegido
        usuario.perfil.rol = datos["rol"]
        usuario.perfil.save()
        messages.success(request, f"Usuario {usuario.username} creado correctamente.")
        return redirect("usuarios")
    return render(request, "cuentas/usuario_form.html", {"form": form, "titulo": "Nuevo usuario"})


@rol_requerido(*SOLO_PROPIETARIO)
def usuario_editar(request, pk):
    usuario = get_object_or_404(User, pk=pk)
    inicial = {
        "username": usuario.username,
        "first_name": usuario.first_name,
        "last_name": usuario.last_name,
        "email": usuario.email,
        "rol": usuario.perfil.rol,
        "activo": usuario.is_active,
    }
    form = UsuarioForm(request.POST or None, initial=inicial, usuario=usuario)
    if request.method == "POST" and form.is_valid():
        datos = form.cleaned_data
        # Seguridad: el propietario no puede quitarse a sí mismo el acceso
        if usuario == request.user and (not datos["activo"] or datos["rol"] != Perfil.PROPIETARIO):
            form.add_error(None, "No puedes desactivarte ni quitarte el rol de Propietario a ti mismo.")
        else:
            usuario.username = datos["username"]
            usuario.first_name = datos["first_name"]
            usuario.last_name = datos["last_name"]
            usuario.email = datos["email"]
            usuario.is_active = datos["activo"]
            if datos["password"]:
                usuario.set_password(datos["password"])
            usuario.save()
            usuario.perfil.rol = datos["rol"]
            usuario.perfil.save()
            messages.success(request, "Usuario actualizado.")
            return redirect("usuarios")
    return render(request, "cuentas/usuario_form.html",
                  {"form": form, "titulo": f"Editar usuario: {usuario.username}"})


def registro(request):
    """Cualquier persona puede crear su cuenta; nace con rol Técnico (el propietario puede subirla)."""
    if request.user.is_authenticated:
        return redirect("dashboard")
    form = RegistroForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        usuario = form.save()  # la señal crea el Perfil con rol TECNICO por defecto
        login(request, usuario)
        messages.success(request, "¡Cuenta creada! Bienvenido a DentaLabs.")
        return redirect("dashboard")
    return render(request, "registration/registro.html", {"form": form})


class CambiarClaveView(PasswordChangeView):
    form_class = CambiarClaveForm
    template_name = "registration/cambiar_clave.html"
    success_url = reverse_lazy("dashboard")

    def form_valid(self, form):
        messages.success(self.request, "Tu contraseña fue cambiada correctamente.")
        return super().form_valid(form)

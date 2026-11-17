from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone

from clientes.models import Cliente
from config.utils import paginar
from cuentas.models import Perfil
from cuentas.permisos import GESTION, rol_de
from panel.utils import notificar

from .forms import CambiarEstadoForm, TrabajoForm
from .models import Trabajo
from .servicios import cambiar_estado, registrar_creacion


@login_required
def trabajos_lista(request):
    trabajos = Trabajo.objects.select_related("cliente", "tecnico")

    # Filtros. Por defecto se muestran los trabajos que aún no se entregan.
    q = request.GET.get("q", "").strip()
    estado = request.GET.get("estado", "ACTIVOS")
    cliente = request.GET.get("cliente", "")
    solo_mios = request.GET.get("mios") == "1"
    solo_vencidos = request.GET.get("vencidos") == "1"

    if q:
        trabajos = trabajos.filter(
            Q(paciente__icontains=q) | Q(cliente__nombre__icontains=q) | Q(descripcion__icontains=q)
        )
    if estado == "ACTIVOS":
        trabajos = trabajos.exclude(estado=Trabajo.ENTREGADO)
    elif estado:
        trabajos = trabajos.filter(estado=estado)
    if cliente:
        trabajos = trabajos.filter(cliente_id=cliente)
    if solo_mios:
        trabajos = trabajos.filter(tecnico=request.user)
    if solo_vencidos:
        trabajos = trabajos.exclude(estado=Trabajo.ENTREGADO).filter(
            fecha_entrega_estimada__lt=timezone.localdate())

    pagina, filtros = paginar(request, trabajos)
    contexto = {
        "pagina": pagina, "filtros": filtros, "q": q, "estado": estado,
        "cliente_id": cliente, "solo_mios": solo_mios, "solo_vencidos": solo_vencidos,
        "estados": Trabajo.ESTADOS, "clientes": Cliente.objects.all(),
    }
    return render(request, "trabajos/lista.html", contexto)


@login_required
def trabajo_crear(request):
    puede_precio = rol_de(request.user) in GESTION

    inicial = {}
    if request.GET.get("cliente"):
        inicial["cliente"] = request.GET["cliente"]
    if rol_de(request.user) == Perfil.TECNICO:
        inicial["tecnico"] = request.user.pk  # el técnico se asigna a sí mismo

    form = TrabajoForm(request.POST or None, initial=inicial, puede_precio=puede_precio)
    if request.method == "POST" and form.is_valid():
        trabajo = form.save(commit=False)
        trabajo.creado_por = request.user
        trabajo.save()
        registrar_creacion(trabajo, request.user)
        _avisar_tecnico(trabajo, request.user)
        messages.success(request, f"Trabajo {trabajo.codigo} registrado.")
        return redirect("trabajo_detalle", pk=trabajo.pk)
    return render(request, "trabajos/form.html", {"form": form, "titulo": "Registrar trabajo dental"})


@login_required
def trabajo_detalle(request, pk):
    trabajo = get_object_or_404(Trabajo.objects.select_related("cliente", "tecnico", "pedido"), pk=pk)
    form = CambiarEstadoForm(initial={"estado": trabajo.estado})
    contexto = {
        "trabajo": trabajo,
        "historial": trabajo.historial.select_related("usuario"),
        "form_estado": form,
        "puede_ver_precio": rol_de(request.user) in GESTION,
    }
    return render(request, "trabajos/detalle.html", contexto)


@login_required
def trabajo_editar(request, pk):
    trabajo = get_object_or_404(Trabajo, pk=pk)
    tecnico_anterior = trabajo.tecnico_id
    puede_precio = rol_de(request.user) in GESTION

    form = TrabajoForm(request.POST or None, instance=trabajo, puede_precio=puede_precio)
    if request.method == "POST" and form.is_valid():
        trabajo = form.save()
        if trabajo.tecnico_id != tecnico_anterior:
            _avisar_tecnico(trabajo, request.user)
        messages.success(request, "Trabajo actualizado.")
        return redirect("trabajo_detalle", pk=trabajo.pk)
    return render(request, "trabajos/form.html",
                  {"form": form, "titulo": f"Editar trabajo {trabajo.codigo}", "trabajo": trabajo})


@login_required
def trabajo_estado(request, pk):
    """Recibe el formulario de 'cambiar estado' del detalle del trabajo."""
    trabajo = get_object_or_404(Trabajo, pk=pk)
    if request.method != "POST":
        return redirect("trabajo_detalle", pk=pk)

    if trabajo.estado == Trabajo.ENTREGADO:
        messages.error(request, "Este trabajo ya fue entregado y no se puede modificar.")
        return redirect("trabajo_detalle", pk=pk)

    form = CambiarEstadoForm(request.POST)
    if form.is_valid():
        nuevo = form.cleaned_data["estado"]
        if nuevo == trabajo.estado:
            messages.info(request, "El trabajo ya estaba en ese estado.")
        else:
            cambiar_estado(trabajo, nuevo, request.user, form.cleaned_data["nota"])
            messages.success(request, f"Estado actualizado a «{trabajo.get_estado_display()}».")
    else:
        messages.error(request, "Estado no válido.")
    return redirect("trabajo_detalle", pk=pk)


def _avisar_tecnico(trabajo, quien_asigna):
    """Si se asignó un técnico distinto a quien registra, se le avisa."""
    if trabajo.tecnico and trabajo.tecnico != quien_asigna:
        notificar(
            [trabajo.tecnico],
            f"Se te asignó el trabajo {trabajo.codigo} ({trabajo.paciente}).",
            reverse("trabajo_detalle", args=[trabajo.pk]),
        )

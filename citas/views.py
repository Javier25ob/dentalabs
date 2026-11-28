from datetime import timedelta

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone

from config.utils import paginar
from cuentas.permisos import GESTION, rol_de, rol_requerido
from panel.utils import notificar

from .forms import CitaForm
from .models import Cita


@login_required
def citas_lista(request):
    citas = Cita.objects.select_related("cliente", "responsable", "trabajo")
    vista = request.GET.get("ver", "proximas")
    estado = request.GET.get("estado", "")
    solo_mias = request.GET.get("mias") == "1"
    ahora = timezone.now()

    if vista == "hoy":
        hoy = timezone.localdate()
        citas = citas.filter(fecha_hora__date=hoy)
    elif vista == "semana":
        citas = citas.filter(fecha_hora__gte=ahora.replace(hour=0, minute=0),
                             fecha_hora__lt=ahora + timedelta(days=7))
    elif vista == "proximas":
        citas = citas.filter(estado=Cita.PROGRAMADA, fecha_hora__gte=ahora - timedelta(hours=1))
    # "todas": sin filtro de fecha (se ordena de la más reciente a la más antigua)
    if vista == "todas":
        citas = citas.order_by("-fecha_hora")
    if estado:
        citas = citas.filter(estado=estado)
    if solo_mias:
        citas = citas.filter(responsable=request.user)

    pagina, filtros = paginar(request, citas)
    return render(request, "citas/lista.html", {
        "pagina": pagina, "filtros": filtros, "vista": vista, "estado": estado,
        "solo_mias": solo_mias, "estados": Cita.ESTADOS,
        "puede_gestionar": rol_de(request.user) in GESTION,
    })


@rol_requerido(*GESTION)
def cita_crear(request):
    inicial = {}
    if request.GET.get("cliente"):
        inicial["cliente"] = request.GET["cliente"]
    if request.GET.get("trabajo"):
        inicial["trabajo"] = request.GET["trabajo"]
    form = CitaForm(request.POST or None, initial=inicial)
    if request.method == "POST" and form.is_valid():
        cita = form.save(commit=False)
        cita.creado_por = request.user
        cita.save()
        if cita.responsable and cita.responsable != request.user:
            notificar([cita.responsable], f"Se te asignó una cita: {cita}.",
                      reverse("cita_detalle", args=[cita.pk]))
        messages.success(request, "Cita programada.")
        return redirect("cita_detalle", pk=cita.pk)
    return render(request, "citas/form.html", {"form": form, "titulo": "Programar cita"})


@rol_requerido(*GESTION)
def cita_editar(request, pk):
    cita = get_object_or_404(Cita, pk=pk)
    if cita.estado != Cita.PROGRAMADA:
        messages.error(request, "Solo se pueden editar citas programadas.")
        return redirect("cita_detalle", pk=pk)
    fecha_anterior = cita.fecha_hora
    form = CitaForm(request.POST or None, instance=cita)
    if request.method == "POST" and form.is_valid():
        cita = form.save(commit=False)
        if cita.fecha_hora != fecha_anterior:
            cita.recordatorio_enviado = False  # si cambia la hora, se vuelve a recordar
        cita.save()
        messages.success(request, "Cita actualizada.")
        return redirect("cita_detalle", pk=pk)
    return render(request, "citas/form.html", {"form": form, "titulo": "Editar cita", "cita": cita})


@login_required
def cita_detalle(request, pk):
    cita = get_object_or_404(Cita.objects.select_related("cliente", "trabajo", "responsable", "creado_por"), pk=pk)
    return render(request, "citas/detalle.html", {
        "cita": cita, "puede_gestionar": rol_de(request.user) in GESTION})


@login_required
def cita_estado(request, pk):
    """Marca una cita como realizada o cancelada (gestión, o el responsable de la cita)."""
    cita = get_object_or_404(Cita, pk=pk)
    if request.method != "POST":
        return redirect("cita_detalle", pk=pk)
    puede = rol_de(request.user) in GESTION or cita.responsable_id == request.user.pk
    nuevo = request.POST.get("estado")
    if not puede:
        messages.error(request, "No tienes permiso para cambiar esta cita.")
    elif cita.estado != Cita.PROGRAMADA:
        messages.error(request, "Esta cita ya está cerrada.")
    elif nuevo not in (Cita.REALIZADA, Cita.CANCELADA):
        messages.error(request, "Estado no válido.")
    else:
        cita.estado = nuevo
        cita.save(update_fields=["estado"])
        messages.success(request, f"Cita marcada como «{cita.get_estado_display().lower()}».")
    return redirect("cita_detalle", pk=pk)

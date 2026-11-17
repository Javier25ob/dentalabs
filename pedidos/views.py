from django.contrib import messages
from django.db import transaction
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse

from config.utils import paginar
from cuentas.permisos import GESTION, rol_requerido
from panel.utils import notificar_gestion
from trabajos.models import HistorialEstado, Trabajo

from .forms import AgregarTrabajosForm, CambiarEstadoPedidoForm, EntregaForm, PedidoForm
from .models import Entrega, Pedido


@rol_requerido(*GESTION)
def pedidos_lista(request):
    pedidos = Pedido.objects.select_related("cliente").annotate(num_trabajos=Count("trabajos"))
    q = request.GET.get("q", "").strip()
    estado = request.GET.get("estado", "")
    if q:
        pedidos = pedidos.filter(Q(cliente__nombre__icontains=q) | Q(cliente__consultorio__icontains=q))
    if estado:
        pedidos = pedidos.filter(estado=estado)
    pagina, filtros = paginar(request, pedidos)
    return render(request, "pedidos/lista.html", {
        "pagina": pagina, "filtros": filtros, "q": q, "estado": estado, "estados": Pedido.ESTADOS,
    })


@rol_requerido(*GESTION)
def pedido_crear(request):
    inicial = {"cliente": request.GET["cliente"]} if request.GET.get("cliente") else {}
    form = PedidoForm(request.POST or None, initial=inicial)
    if request.method == "POST" and form.is_valid():
        pedido = form.save(commit=False)
        pedido.creado_por = request.user
        pedido.save()
        messages.success(request, f"Pedido {pedido.numero} creado. Ahora agrégale trabajos.")
        return redirect("pedido_detalle", pk=pedido.pk)
    return render(request, "pedidos/form.html", {"form": form, "titulo": "Nuevo pedido"})


@rol_requerido(*GESTION)
def pedido_editar(request, pk):
    pedido = get_object_or_404(Pedido, pk=pk)
    if pedido.estado in (Pedido.ENTREGADO, Pedido.CANCELADO):
        messages.error(request, "Un pedido entregado o cancelado no se puede editar.")
        return redirect("pedido_detalle", pk=pk)
    form = PedidoForm(request.POST or None, instance=pedido)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Pedido actualizado.")
        return redirect("pedido_detalle", pk=pk)
    return render(request, "pedidos/form.html", {"form": form, "titulo": f"Editar pedido {pedido.numero}"})


@rol_requerido(*GESTION)
def pedido_detalle(request, pk):
    pedido = get_object_or_404(Pedido.objects.select_related("cliente"), pk=pk)
    trabajos = pedido.trabajos.select_related("tecnico")
    abierto = pedido.estado not in (Pedido.ENTREGADO, Pedido.CANCELADO)
    todos_terminados = trabajos.exists() and not trabajos.exclude(estado=Trabajo.TERMINADO).exists()
    return render(request, "pedidos/detalle.html", {
        "pedido": pedido,
        "trabajos": trabajos,
        "entregas": pedido.entregas.select_related("entregado_por"),
        "abierto": abierto,
        "puede_entregar": abierto and todos_terminados,
        "form_estado": CambiarEstadoPedidoForm(initial={"estado": pedido.estado}),
        "form_entrega": EntregaForm(),
    })


@rol_requerido(*GESTION)
def pedido_agregar_trabajos(request, pk):
    pedido = get_object_or_404(Pedido, pk=pk)
    if pedido.estado in (Pedido.ENTREGADO, Pedido.CANCELADO):
        messages.error(request, "Este pedido ya está cerrado.")
        return redirect("pedido_detalle", pk=pk)
    form = AgregarTrabajosForm(request.POST or None, pedido=pedido)
    if request.method == "POST" and form.is_valid():
        elegidos = form.cleaned_data["trabajos"]
        for trabajo in elegidos:
            trabajo.pedido = pedido
            trabajo.save()
        messages.success(request, f"Se agregaron {len(elegidos)} trabajo(s) al pedido.")
        return redirect("pedido_detalle", pk=pk)
    return render(request, "pedidos/agregar_trabajos.html", {"form": form, "pedido": pedido})


@rol_requerido(*GESTION)
def pedido_quitar_trabajo(request, pk, trabajo_pk):
    pedido = get_object_or_404(Pedido, pk=pk)
    if request.method == "POST" and pedido.estado not in (Pedido.ENTREGADO, Pedido.CANCELADO):
        trabajo = get_object_or_404(Trabajo, pk=trabajo_pk, pedido=pedido)
        trabajo.pedido = None
        trabajo.save()
        messages.success(request, f"{trabajo.codigo} se quitó del pedido.")
    return redirect("pedido_detalle", pk=pk)


@rol_requerido(*GESTION)
def pedido_estado(request, pk):
    pedido = get_object_or_404(Pedido, pk=pk)
    if request.method == "POST" and pedido.estado not in (Pedido.ENTREGADO, Pedido.CANCELADO):
        form = CambiarEstadoPedidoForm(request.POST)
        if form.is_valid():
            pedido.estado = form.cleaned_data["estado"]
            pedido.save()
            messages.success(request, f"Pedido en estado «{pedido.get_estado_display()}».")
    return redirect("pedido_detalle", pk=pk)


@rol_requerido(*GESTION)
def pedido_entregar(request, pk):
    """Registra la entrega: el pedido y todos sus trabajos pasan a ENTREGADO."""
    pedido = get_object_or_404(Pedido, pk=pk)
    trabajos = pedido.trabajos.all()
    if request.method != "POST":
        return redirect("pedido_detalle", pk=pk)

    if pedido.estado in (Pedido.ENTREGADO, Pedido.CANCELADO):
        messages.error(request, "Este pedido ya está cerrado.")
    elif not trabajos.exists() or trabajos.exclude(estado=Trabajo.TERMINADO).exists():
        messages.error(request, "Solo se puede entregar cuando todos los trabajos del pedido están terminados.")
    else:
        form = EntregaForm(request.POST)
        if form.is_valid():
            with transaction.atomic():  # o se hace todo, o no se hace nada
                entrega = form.save(commit=False)
                entrega.pedido = pedido
                entrega.entregado_por = request.user
                entrega.save()
                for trabajo in trabajos:
                    HistorialEstado.objects.create(
                        trabajo=trabajo, estado_anterior=trabajo.estado,
                        estado_nuevo=Trabajo.ENTREGADO, usuario=request.user,
                        nota=f"Entrega del pedido {pedido.numero}",
                    )
                trabajos.update(estado=Trabajo.ENTREGADO)
                pedido.estado = Pedido.ENTREGADO
                pedido.save()
            notificar_gestion(f"Se entregó el pedido {pedido.numero} a {pedido.cliente.nombre}.",
                              reverse("pedido_detalle", args=[pedido.pk]))
            messages.success(request, f"Entrega del pedido {pedido.numero} registrada.")
        else:
            messages.error(request, "Indica quién recibe el pedido.")
    return redirect("pedido_detalle", pk=pk)


@rol_requerido(*GESTION)
def entregas_lista(request):
    listos = Pedido.objects.filter(estado=Pedido.LISTO).select_related("cliente")
    entregas = Entrega.objects.select_related("pedido__cliente", "entregado_por")
    pagina, filtros = paginar(request, entregas)
    return render(request, "pedidos/entregas.html",
                  {"listos": listos, "pagina": pagina, "filtros": filtros})

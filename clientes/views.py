from django.contrib import messages
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render

from config.utils import paginar
from cuentas.permisos import GESTION, rol_requerido

from .forms import ClienteForm
from .models import Cliente


@rol_requerido(*GESTION)
def clientes_lista(request):
    clientes = Cliente.objects.annotate(total_trabajos=Count("trabajos")).order_by("nombre")

    # Filtros de la barra de búsqueda
    q = request.GET.get("q", "").strip()
    estado = request.GET.get("estado", "")
    if q:
        clientes = clientes.filter(
            Q(nombre__icontains=q) | Q(consultorio__icontains=q) | Q(telefono__icontains=q)
        )
    if estado == "activos":
        clientes = clientes.filter(activo=True)
    elif estado == "inactivos":
        clientes = clientes.filter(activo=False)

    pagina, filtros = paginar(request, clientes)
    return render(request, "clientes/lista.html",
                  {"pagina": pagina, "filtros": filtros, "q": q, "estado": estado})


@rol_requerido(*GESTION)
def cliente_crear(request):
    form = ClienteForm(request.POST or None, initial={"activo": True})
    if request.method == "POST" and form.is_valid():
        cliente = form.save()
        messages.success(request, f"Cliente «{cliente.nombre}» registrado.")
        return redirect("cliente_detalle", pk=cliente.pk)
    return render(request, "clientes/form.html", {"form": form, "titulo": "Nuevo cliente"})


@rol_requerido(*GESTION)
def cliente_editar(request, pk):
    cliente = get_object_or_404(Cliente, pk=pk)
    form = ClienteForm(request.POST or None, instance=cliente)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Datos del cliente actualizados.")
        return redirect("cliente_detalle", pk=cliente.pk)
    return render(request, "clientes/form.html",
                  {"form": form, "titulo": f"Editar cliente: {cliente.nombre}", "cliente": cliente})


@rol_requerido(*GESTION)
def cliente_detalle(request, pk):
    cliente = get_object_or_404(Cliente, pk=pk)
    contexto = {
        "cliente": cliente,
        "trabajos": cliente.trabajos.order_by("-fecha_recepcion")[:15],
        "pedidos": cliente.pedidos.order_by("-fecha")[:10],
    }
    return render(request, "clientes/detalle.html", contexto)

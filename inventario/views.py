from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import F, Q
from django.shortcuts import get_object_or_404, redirect, render

from config.utils import paginar
from cuentas.permisos import GESTION, rol_de, rol_requerido

from .forms import MaterialForm, MovimientoForm
from .models import Material, MovimientoInventario
from .servicios import StockInsuficiente, registrar_movimiento


@login_required
def inventario_lista(request):
    materiales = Material.objects.all()
    q = request.GET.get("q", "").strip()
    categoria = request.GET.get("categoria", "")
    solo_bajo = request.GET.get("bajo") == "1"
    if q:
        materiales = materiales.filter(Q(nombre__icontains=q) | Q(proveedor__icontains=q))
    if categoria:
        materiales = materiales.filter(categoria=categoria)
    if solo_bajo:
        materiales = materiales.filter(activo=True, stock_actual__lte=F("stock_minimo"))
    else:
        materiales = materiales.filter(activo=True)
    pagina, filtros = paginar(request, materiales)
    return render(request, "inventario/lista.html", {
        "pagina": pagina, "filtros": filtros, "q": q, "categoria": categoria, "solo_bajo": solo_bajo,
        "categorias": Material.CATEGORIAS,
        "total_bajo": Material.objects.filter(activo=True, stock_actual__lte=F("stock_minimo")).count(),
        "puede_gestionar": rol_de(request.user) in GESTION,
    })


@rol_requerido(*GESTION)
def material_crear(request):
    form = MaterialForm(request.POST or None, initial={"activo": True})
    if request.method == "POST" and form.is_valid():
        material = form.save(commit=False)
        stock_inicial = form.cleaned_data["stock_inicial"]
        material.stock_actual = 0
        material.save()
        if stock_inicial > 0:
            registrar_movimiento(material, MovimientoInventario.ENTRADA, stock_inicial,
                                 request.user, "Stock inicial")
        messages.success(request, f"Material «{material.nombre}» registrado.")
        return redirect("material_detalle", pk=material.pk)
    return render(request, "inventario/form.html", {"form": form, "titulo": "Nuevo material"})


@rol_requerido(*GESTION)
def material_editar(request, pk):
    material = get_object_or_404(Material, pk=pk)
    form = MaterialForm(request.POST or None, instance=material)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Material actualizado.")
        return redirect("material_detalle", pk=pk)
    return render(request, "inventario/form.html",
                  {"form": form, "titulo": f"Editar material: {material.nombre}", "material": material})


@login_required
def material_detalle(request, pk):
    material = get_object_or_404(Material, pk=pk)
    movimientos = material.movimientos.select_related("usuario", "trabajo")
    pagina, filtros = paginar(request, movimientos, 10)
    return render(request, "inventario/detalle.html", {
        "material": material, "pagina": pagina, "filtros": filtros,
        "puede_gestionar": rol_de(request.user) in GESTION,
    })


@login_required
def movimiento_crear(request, pk):
    material = get_object_or_404(Material, pk=pk, activo=True)
    puede_gestionar = rol_de(request.user) in GESTION
    form = MovimientoForm(request.POST or None, puede_gestionar=puede_gestionar,
                          initial={"tipo": MovimientoInventario.SALIDA})
    if request.method == "POST" and form.is_valid():
        datos = form.cleaned_data
        try:
            registrar_movimiento(material, datos["tipo"], datos["cantidad"], request.user,
                                 datos["nota"], datos["trabajo"])
        except StockInsuficiente as error:
            form.add_error("cantidad", str(error))
        else:
            messages.success(request, "Movimiento registrado.")
            return redirect("material_detalle", pk=pk)
    return render(request, "inventario/movimiento_form.html", {"form": form, "material": material})

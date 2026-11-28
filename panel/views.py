import csv
from datetime import timedelta

from django import forms
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Count, F
from django.db.models.functions import TruncMonth
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from citas.models import Cita
from clientes.models import Cliente
from config.formularios import BootstrapMixin, campo_fecha
from config.utils import paginar
from cuentas.permisos import GESTION, rol_de, rol_requerido
from inventario.models import Material
from pedidos.models import Entrega, Pedido
from trabajos.models import Trabajo


@login_required
def dashboard(request):
    hoy = timezone.localdate()
    es_gestion = rol_de(request.user) in GESTION
    trabajos = Trabajo.objects.select_related("cliente", "tecnico")
    activos = trabajos.exclude(estado=Trabajo.ENTREGADO)

    por_estado = {c: 0 for c, _ in Trabajo.ESTADOS}
    for fila in trabajos.values("estado").annotate(n=Count("id")):
        por_estado[fila["estado"]] = fila["n"]

    # Trabajos recibidos en los últimos 6 meses (para la gráfica de barras)
    desde = (hoy.replace(day=1) - timedelta(days=150)).replace(day=1)
    por_mes = {f["mes"].strftime("%Y-%m"): f["n"] for f in
               trabajos.filter(fecha_recepcion__gte=desde)
               .annotate(mes=TruncMonth("fecha_recepcion")).values("mes").annotate(n=Count("id"))}
    meses, cantidades = [], []
    anio, mes = desde.year, desde.month
    for _ in range(6):
        meses.append(f"{anio}-{mes:02d}")
        cantidades.append(por_mes.get(f"{anio}-{mes:02d}", 0))
        mes += 1
        if mes > 12:
            anio, mes = anio + 1, 1

    contexto = {
        "total_activos": activos.count(),
        "vencidos": activos.filter(fecha_entrega_estimada__lt=hoy).count(),
        "terminados": por_estado[Trabajo.TERMINADO],
        "mis_trabajos": activos.filter(tecnico=request.user).count(),
        "clientes_activos": Cliente.objects.filter(activo=True).count() if es_gestion else None,
        "pedidos_abiertos": Pedido.objects.exclude(
            estado__in=[Pedido.ENTREGADO, Pedido.CANCELADO]).count() if es_gestion else None,
        "materiales_bajos": Material.objects.filter(activo=True, stock_actual__lte=F("stock_minimo")).count(),
        "citas_hoy": Cita.objects.filter(estado=Cita.PROGRAMADA, fecha_hora__date=hoy)
                     .select_related("cliente").order_by("fecha_hora"),
        "proximos": activos.filter(fecha_entrega_estimada__gte=hoy).order_by("fecha_entrega_estimada")[:6],
        "atrasados": activos.filter(fecha_entrega_estimada__lt=hoy).order_by("fecha_entrega_estimada")[:6],
        "grafica_estados": {
            "etiquetas": [n for _, n in Trabajo.ESTADOS],
            "valores": [por_estado[c] for c, _ in Trabajo.ESTADOS],
        },
        "grafica_meses": {"etiquetas": meses, "valores": cantidades},
    }
    return render(request, "panel/dashboard.html", contexto)


# ---------- Reportes ----------
class FiltroReporteForm(BootstrapMixin, forms.Form):
    desde = forms.DateField(label="Desde", required=False, widget=campo_fecha())
    hasta = forms.DateField(label="Hasta", required=False, widget=campo_fecha())
    cliente = forms.ModelChoiceField(label="Cliente", required=False, queryset=Cliente.objects.all(),
                                     empty_label="Todos")


def _filtrar(form, consulta, campo_fecha_nombre):
    """Aplica al reporte los filtros que llenó el usuario."""
    if form.is_valid():
        d = form.cleaned_data
        if d["desde"]:
            consulta = consulta.filter(**{f"{campo_fecha_nombre}__gte": d["desde"]})
        if d["hasta"]:
            consulta = consulta.filter(**{f"{campo_fecha_nombre}__lte": d["hasta"]})
        if d["cliente"]:
            consulta = consulta.filter(cliente=d["cliente"])
    return consulta


def _csv(nombre, encabezado, filas):
    respuesta = HttpResponse(content_type="text/csv; charset=utf-8")
    respuesta["Content-Disposition"] = f'attachment; filename="{nombre}.csv"'
    respuesta.write("﻿")  # para que Excel muestre bien las tildes
    escritor = csv.writer(respuesta)
    escritor.writerow(encabezado)
    escritor.writerows(filas)
    return respuesta


@rol_requerido(*GESTION)
def reportes(request):
    return render(request, "panel/reportes.html", {
        "form": FiltroReporteForm(request.GET or None),
        "consulta": request.GET.urlencode(),
    })


@rol_requerido(*GESTION)
def reporte_trabajos(request):
    form = FiltroReporteForm(request.GET)
    trabajos = _filtrar(form, Trabajo.objects.select_related("cliente", "tecnico"), "fecha_recepcion")
    filas = [[t.codigo, t.fecha_recepcion, t.cliente.nombre, t.paciente, t.get_tipo_display(),
              t.get_estado_display(), t.fecha_entrega_estimada or "",
              (t.tecnico.get_full_name() or t.tecnico.username) if t.tecnico else "", t.precio]
             for t in trabajos]
    return _csv("reporte_trabajos",
                ["Código", "Recepción", "Cliente", "Paciente", "Tipo", "Estado",
                 "Entrega estimada", "Técnico", "Precio"], filas)


@rol_requerido(*GESTION)
def reporte_inventario(request):
    filas = [[m.nombre, m.get_categoria_display(), m.get_unidad_display(), m.stock_actual, m.stock_minimo,
              "Sí" if m.bajo_stock else "No", m.costo_unitario, m.valor_en_stock, m.proveedor]
             for m in Material.objects.filter(activo=True)]
    return _csv("reporte_inventario",
                ["Material", "Categoría", "Unidad", "Stock actual", "Stock mínimo", "Stock bajo",
                 "Costo unitario", "Valor en stock", "Proveedor"], filas)


@rol_requerido(*GESTION)
def reporte_entregas(request):
    form = FiltroReporteForm(request.GET)
    entregas = Entrega.objects.select_related("pedido__cliente", "entregado_por")
    if form.is_valid():
        d = form.cleaned_data
        if d["desde"]:
            entregas = entregas.filter(fecha__date__gte=d["desde"])
        if d["hasta"]:
            entregas = entregas.filter(fecha__date__lte=d["hasta"])
        if d["cliente"]:
            entregas = entregas.filter(pedido__cliente=d["cliente"])
    filas = [[e.pedido.numero, timezone.localtime(e.fecha).strftime("%Y-%m-%d %H:%M"),
              e.pedido.cliente.nombre, e.recibido_por,
              (e.entregado_por.get_full_name() or e.entregado_por.username) if e.entregado_por else "",
              e.pedido.total()] for e in entregas]
    return _csv("reporte_entregas",
                ["Pedido", "Fecha", "Cliente", "Recibido por", "Entregado por", "Total"], filas)


# ---------- Notificaciones ----------
@login_required
def notificaciones(request):
    lista = request.user.notificaciones.all()
    pagina, filtros = paginar(request, lista, 15)
    return render(request, "panel/notificaciones.html", {"pagina": pagina, "filtros": filtros})


@login_required
def notificacion_abrir(request, pk):
    """Marca la notificación como leída y lleva al usuario a lo que avisa."""
    n = get_object_or_404(request.user.notificaciones, pk=pk)
    n.leida = True
    n.save()
    return redirect(n.enlace or "notificaciones")


@login_required
def notificaciones_leer_todas(request):
    if request.method == "POST":
        request.user.notificaciones.filter(leida=False).update(leida=True)
        messages.success(request, "Todas las notificaciones quedaron como leídas.")
    return redirect("notificaciones")

"""Lógica del inventario: así se actualiza el stock y se generan las alertas."""
from decimal import Decimal

from django.db import transaction
from django.urls import reverse

from panel.utils import notificar_gestion

from .models import Material, MovimientoInventario


class StockInsuficiente(Exception):
    """Se intentó sacar más material del que hay."""


@transaction.atomic
def registrar_movimiento(material, tipo, cantidad, usuario, nota="", trabajo=None):
    """
    Registra un movimiento y actualiza el stock del material.
    - ENTRADA suma, SALIDA resta (no puede dejar el stock negativo),
      AJUSTE reemplaza el stock por la cantidad contada.
    Si el stock cruza hacia el mínimo, avisa a propietarios y administradores.
    """
    cantidad = Decimal(cantidad)
    # select_for_update bloquea la fila para que dos personas no pisen el stock
    material = Material.objects.select_for_update().get(pk=material.pk)
    estaba_bajo = material.bajo_stock

    if tipo == MovimientoInventario.ENTRADA:
        material.stock_actual += cantidad
    elif tipo == MovimientoInventario.SALIDA:
        if cantidad > material.stock_actual:
            raise StockInsuficiente(
                f"Solo hay {material.stock_actual} {material.get_unidad_display().lower()} de {material.nombre}.")
        material.stock_actual -= cantidad
    else:  # AJUSTE
        material.stock_actual = cantidad
    material.save()

    movimiento = MovimientoInventario.objects.create(
        material=material, tipo=tipo, cantidad=cantidad, stock_resultante=material.stock_actual,
        usuario=usuario, nota=nota, trabajo=trabajo,
    )

    if material.bajo_stock and not estaba_bajo:
        notificar_gestion(
            f"Stock bajo: {material.nombre} quedó en {material.stock_actual} "
            f"{material.get_unidad_display().lower()} (mínimo {material.stock_minimo}).",
            reverse("material_detalle", args=[material.pk]),
        )
    return movimiento

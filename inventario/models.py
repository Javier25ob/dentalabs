from decimal import Decimal

from django.contrib.auth.models import User
from django.db import models


class Material(models.Model):
    """Un insumo del laboratorio (cerámica, resina, acrílico, yeso...)."""
    CERAMICA = "CERAMICA"
    RESINA = "RESINA"
    ACRILICO = "ACRILICO"
    METAL = "METAL"
    YESO = "YESO"
    OTRO = "OTRO"
    CATEGORIAS = [
        (CERAMICA, "Cerámica"),
        (RESINA, "Resina"),
        (ACRILICO, "Acrílico"),
        (METAL, "Metal"),
        (YESO, "Yeso"),
        (OTRO, "Otro"),
    ]
    UNIDADES = [("UND", "Unidad"), ("G", "Gramos"), ("KG", "Kilogramos"),
                ("ML", "Mililitros"), ("CAJA", "Caja")]

    nombre = models.CharField(max_length=120)
    categoria = models.CharField(max_length=10, choices=CATEGORIAS, default=OTRO)
    unidad = models.CharField(max_length=5, choices=UNIDADES, default="UND")
    stock_actual = models.DecimalField("Stock actual", max_digits=10, decimal_places=2, default=0)
    stock_minimo = models.DecimalField("Stock mínimo", max_digits=10, decimal_places=2, default=0,
                                       help_text="Cuando el stock llegue a este valor se genera una alerta.")
    costo_unitario = models.DecimalField("Costo unitario", max_digits=10, decimal_places=2, default=0)
    proveedor = models.CharField(max_length=120, blank=True)
    activo = models.BooleanField(default=True)
    creado = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["nombre"]

    @property
    def bajo_stock(self):
        """True si el stock llegó al mínimo (o está por debajo)."""
        return self.stock_actual <= self.stock_minimo

    @property
    def valor_en_stock(self):
        return self.stock_actual * self.costo_unitario

    def __str__(self):
        return f"{self.nombre} ({self.get_unidad_display()})"


class MovimientoInventario(models.Model):
    """
    Cada vez que entra, sale o se corrige un material se guarda una línea
    aquí. Así el stock siempre se puede explicar (trazabilidad).
    """
    ENTRADA = "ENTRADA"
    SALIDA = "SALIDA"
    AJUSTE = "AJUSTE"
    TIPOS = [
        (ENTRADA, "Entrada (compra o reposición)"),
        (SALIDA, "Salida (uso en un trabajo)"),
        (AJUSTE, "Ajuste (conteo físico)"),
    ]

    material = models.ForeignKey(Material, on_delete=models.PROTECT, related_name="movimientos")
    tipo = models.CharField(max_length=7, choices=TIPOS)
    cantidad = models.DecimalField(max_digits=10, decimal_places=2,
                                   help_text="En un ajuste: la cantidad real contada.")
    stock_resultante = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    trabajo = models.ForeignKey("trabajos.Trabajo", on_delete=models.SET_NULL, null=True, blank=True,
                                related_name="materiales_usados")
    usuario = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    fecha = models.DateTimeField(auto_now_add=True)
    nota = models.CharField(max_length=200, blank=True)

    class Meta:
        ordering = ["-fecha", "-id"]
        verbose_name_plural = "movimientos de inventario"

    @property
    def clase_tipo(self):
        return {self.ENTRADA: "success", self.SALIDA: "warning", self.AJUSTE: "info"}[self.tipo]

    def __str__(self):
        return f"{self.get_tipo_display()} · {self.material.nombre} · {self.cantidad}"

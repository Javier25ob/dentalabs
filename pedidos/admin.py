from django.contrib import admin

from .models import Entrega, Pedido

admin.site.register(Pedido)
admin.site.register(Entrega)

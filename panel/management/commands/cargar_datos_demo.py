"""
Carga datos de ejemplo (ficticios) para probar y demostrar el sistema.
Uso:  python manage.py cargar_datos_demo
"""
import random
from datetime import timedelta
from decimal import Decimal

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from clientes.models import Cliente
from cuentas.models import Perfil
from panel.utils import notificar
from pedidos.models import Entrega, Pedido
from trabajos.models import HistorialEstado, Trabajo

CLIENTES = [
    ("Dra. Laura Mendoza", "Consultorio Sonrisa Plena", "3101234501"),
    ("Dr. Andrés Pacheco", "Odontología Integral Pacheco", "3101234502"),
    ("Dra. Marcela Ríos", "Clínica Dental Ríos", "3101234503"),
    ("Dr. Felipe Cárdenas", "Cárdenas & Asociados", "3101234504"),
    ("Dra. Natalia Quintero", "Dental Center Aguachica", "3101234505"),
    ("Dr. Sergio Barrios", "Consultorio Barrios", "3101234506"),
    ("Dra. Camila Villero", "Sonrisas del Cesar", "3101234507"),
    ("Dr. Iván Arrieta", "Clínica Arrieta", "3101234508"),
]
PACIENTES = ["Carlos Pérez", "María Gómez", "Luis Torres", "Ana Suárez", "Jorge Ramos", "Paola Díaz",
             "Mateo Ortiz", "Sofía Castro", "Héctor Vega", "Lucía Peña", "Pedro Navarro", "Elena Mora"]
TIPOS = [Trabajo.CORONA, Trabajo.PUENTE, Trabajo.PROTESIS_TOTAL, Trabajo.PROTESIS_PARCIAL,
         Trabajo.CARILLA, Trabajo.INCRUSTACION]
PRECIOS = {Trabajo.CORONA: 180000, Trabajo.PUENTE: 520000, Trabajo.PROTESIS_TOTAL: 850000,
           Trabajo.PROTESIS_PARCIAL: 600000, Trabajo.CARILLA: 250000, Trabajo.INCRUSTACION: 160000}


class Command(BaseCommand):
    help = "Crea usuarios, clientes, trabajos, pedidos y entregas de ejemplo."

    @transaction.atomic
    def handle(self, *args, **opciones):
        if Cliente.objects.exists():
            self.stdout.write(self.style.WARNING("Ya hay datos; no se cargó nada."))
            return
        random.seed(7)
        hoy = timezone.localdate()

        usuarios = {}
        for username, nombre, apellido, rol in [
            ("propietario", "Pedro", "Mejía", Perfil.PROPIETARIO),
            ("admin", "Andrea", "Lozano", Perfil.ADMINISTRADOR),
            ("tecnico", "Julián", "Torres", Perfil.TECNICO),
        ]:
            u = User.objects.create_user(username, f"{username}@dentalabs.test", "dentalabs123",
                                         first_name=nombre, last_name=apellido)
            u.perfil.rol = rol
            u.perfil.save()
            usuarios[username] = u

        clientes = [Cliente.objects.create(nombre=n, consultorio=c, telefono=t,
                                           direccion=f"Calle {random.randint(1, 12)} # {random.randint(2, 30)}-{random.randint(1, 99)}")
                    for n, c, t in CLIENTES]

        trabajos = []
        for i in range(26):
            cliente = random.choice(clientes)
            tipo = random.choice(TIPOS)
            # Los trabajos en curso son recientes; los ya entregados (16-18) son más antiguos
            antiguo = 16 <= i < 19
            recepcion = hoy - timedelta(days=random.randint(30, 150) if antiguo else random.randint(0, 20))
            t = Trabajo.objects.create(
                cliente=cliente, paciente=random.choice(PACIENTES), tipo=tipo,
                descripcion="Trabajo de ejemplo", color=random.choice(["A1", "A2", "A3", "B1", "C2"]),
                fecha_recepcion=recepcion, fecha_entrega_estimada=recepcion + timedelta(days=random.randint(8, 25)),
                tecnico=random.choice([usuarios["tecnico"], usuarios["admin"], None]),
                precio=Decimal(PRECIOS[tipo]), creado_por=usuarios["admin"], estado=Trabajo.RECIBIDO,
            )
            HistorialEstado.objects.create(trabajo=t, estado_anterior="", estado_nuevo=Trabajo.RECIBIDO,
                                           usuario=usuarios["admin"], nota="Trabajo registrado")
            trabajos.append(t)

        def mover(t, *estados):
            for e in estados:
                HistorialEstado.objects.create(trabajo=t, estado_anterior=t.estado, estado_nuevo=e,
                                               usuario=usuarios["tecnico"])
                t.estado = e
            t.save()

        # Distintos avances para que el panel se vea realista
        for t in trabajos[:6]:
            mover(t, Trabajo.EN_PROCESO)
        for t in trabajos[6:10]:
            mover(t, Trabajo.EN_PROCESO, Trabajo.EN_PRUEBA)
        for t in trabajos[10:16]:
            mover(t, Trabajo.EN_PROCESO, Trabajo.EN_PRUEBA, Trabajo.TERMINADO)

        # Pedido ya entregado
        cli = clientes[0]
        entregados = trabajos[16:19]
        p1 = Pedido.objects.create(cliente=cli, fecha=hoy - timedelta(days=40), estado=Pedido.ENTREGADO,
                                   creado_por=usuarios["admin"])
        for t in entregados:
            t.cliente, t.pedido = cli, p1
            t.save()
            mover(t, Trabajo.EN_PROCESO, Trabajo.TERMINADO, Trabajo.ENTREGADO)
        Entrega.objects.create(pedido=p1, entregado_por=usuarios["admin"], recibido_por="Recepción consultorio")

        # Pedido listo para entregar
        cli2 = clientes[1]
        p2 = Pedido.objects.create(cliente=cli2, fecha=hoy - timedelta(days=5), estado=Pedido.LISTO,
                                   fecha_entrega_estimada=hoy + timedelta(days=1), creado_por=usuarios["admin"])
        for t in trabajos[19:22]:
            t.cliente, t.pedido = cli2, p2
            t.save()
            mover(t, Trabajo.EN_PROCESO, Trabajo.TERMINADO)

        # Pedido en preparación
        cli3 = clientes[2]
        p3 = Pedido.objects.create(cliente=cli3, fecha=hoy - timedelta(days=2), estado=Pedido.EN_PREPARACION,
                                   creado_por=usuarios["admin"])
        for t in trabajos[22:24]:
            t.cliente, t.pedido = cli3, p3
            t.save()

        notificar([usuarios["tecnico"]], "Se te asignó el trabajo T-0003.", "")
        notificar([usuarios["propietario"], usuarios["admin"]],
                  f"El pedido {p2.numero} está listo para entregar.", f"/pedidos/{p2.pk}/")

        self.stdout.write(self.style.SUCCESS("Datos de ejemplo cargados."))
        self.stdout.write("Usuarios: propietario / admin / tecnico  ·  contraseña: dentalabs123")

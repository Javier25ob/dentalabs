import datetime

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from clientes.models import Cliente
from cuentas.models import Perfil
from pedidos.models import Pedido
from trabajos.models import Trabajo


def crear_usuario(nombre, rol):
    u = User.objects.create_user(nombre, password="clave12345", first_name=nombre.capitalize())
    u.perfil.rol = rol
    u.perfil.save()
    return u


class BaseTest(TestCase):
    def setUp(self):
        self.prop = crear_usuario("prop", Perfil.PROPIETARIO)
        self.admin = crear_usuario("adm", Perfil.ADMINISTRADOR)
        self.tec = crear_usuario("tec", Perfil.TECNICO)
        self.cliente = Cliente.objects.create(nombre="Dra. Prueba")

    def trabajo(self, **extra):
        datos = dict(cliente=self.cliente, paciente="Paciente X", tipo=Trabajo.CORONA,
                     fecha_recepcion=timezone.localdate(),
                     fecha_entrega_estimada=timezone.localdate() + datetime.timedelta(days=7), precio=100000)
        datos.update(extra)
        return Trabajo.objects.create(**datos)


class PermisosTest(BaseTest):
    def test_login_obligatorio(self):
        r = self.client.get(reverse("trabajos"))
        self.assertEqual(r.status_code, 302)
        self.assertIn("/login/", r.url)

    def test_tecnico_no_entra_a_clientes_ni_usuarios(self):
        self.client.force_login(self.tec)
        for nombre in ("clientes", "pedidos", "reportes", "usuarios"):
            r = self.client.get(reverse(nombre))
            self.assertEqual(r.status_code, 302, nombre)

    def test_administrador_no_gestiona_usuarios(self):
        self.client.force_login(self.admin)
        self.assertEqual(self.client.get(reverse("usuarios")).status_code, 302)
        self.assertEqual(self.client.get(reverse("clientes")).status_code, 200)

    def test_propietario_gestiona_usuarios(self):
        self.client.force_login(self.prop)
        self.assertEqual(self.client.get(reverse("usuarios")).status_code, 200)

    def test_tecnico_no_ve_precio(self):
        t = self.trabajo(precio=777000)
        self.client.force_login(self.tec)
        r = self.client.get(reverse("trabajo_detalle", args=[t.pk]))
        self.assertNotContains(r, "777")
        r = self.client.get(reverse("trabajo_crear"))
        self.assertNotContains(r, 'name="precio"')

    def test_perfil_se_crea_solo(self):
        u = User.objects.create_user("nuevo", password="x")
        self.assertEqual(u.perfil.rol, Perfil.TECNICO)


class TrabajosTest(BaseTest):
    def test_cambio_de_estado_guarda_historial(self):
        t = self.trabajo()
        self.client.force_login(self.tec)
        self.client.post(reverse("trabajo_estado", args=[t.pk]), {"estado": "EN_PROCESO", "nota": "Inicia"})
        t.refresh_from_db()
        self.assertEqual(t.estado, Trabajo.EN_PROCESO)
        h = t.historial.get()
        self.assertEqual((h.estado_anterior, h.estado_nuevo, h.usuario), ("RECIBIDO", "EN_PROCESO", self.tec))

    def test_terminado_notifica_a_gestion(self):
        t = self.trabajo()
        self.client.force_login(self.tec)
        self.client.post(reverse("trabajo_estado", args=[t.pk]), {"estado": "TERMINADO"})
        self.assertEqual(self.prop.notificaciones.count(), 1)
        self.assertEqual(self.admin.notificaciones.count(), 1)
        self.assertEqual(self.tec.notificaciones.count(), 0)

    def test_no_se_puede_marcar_entregado_desde_el_trabajo(self):
        t = self.trabajo()
        self.client.force_login(self.admin)
        self.client.post(reverse("trabajo_estado", args=[t.pk]), {"estado": "ENTREGADO"})
        t.refresh_from_db()
        self.assertEqual(t.estado, Trabajo.RECIBIDO)

    def test_asignar_tecnico_lo_notifica(self):
        self.client.force_login(self.admin)
        self.client.post(reverse("trabajo_crear"), {
            "cliente": self.cliente.pk, "paciente": "Ana", "tipo": "CORONA", "descripcion": "",
            "color": "A2", "fecha_recepcion": "2026-11-01", "fecha_entrega_estimada": "2026-11-10",
            "tecnico": self.tec.pk, "precio": "150000"})
        self.assertEqual(Trabajo.objects.count(), 1)
        self.assertEqual(self.tec.notificaciones.count(), 1)

    def test_entrega_antes_de_recepcion_es_invalida(self):
        self.client.force_login(self.admin)
        r = self.client.post(reverse("trabajo_crear"), {
            "cliente": self.cliente.pk, "paciente": "Ana", "tipo": "CORONA",
            "fecha_recepcion": "2026-11-10", "fecha_entrega_estimada": "2026-11-01", "precio": "1"})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(Trabajo.objects.count(), 0)

    def test_vencido(self):
        ayer = timezone.localdate() - datetime.timedelta(days=1)
        self.assertTrue(self.trabajo(fecha_entrega_estimada=ayer).esta_vencido)


class PedidosTest(BaseTest):
    def armar_pedido(self, estados):
        p = Pedido.objects.create(cliente=self.cliente)
        for e in estados:
            self.trabajo(pedido=p, estado=e)
        return p

    def test_no_entrega_si_hay_trabajos_sin_terminar(self):
        p = self.armar_pedido([Trabajo.TERMINADO, Trabajo.EN_PROCESO])
        self.client.force_login(self.admin)
        self.client.post(reverse("pedido_entregar", args=[p.pk]), {"recibido_por": "Recepción"})
        p.refresh_from_db()
        self.assertEqual(p.estado, Pedido.PENDIENTE)
        self.assertEqual(p.entregas.count(), 0)

    def test_entrega_completa(self):
        p = self.armar_pedido([Trabajo.TERMINADO, Trabajo.TERMINADO])
        self.client.force_login(self.admin)
        self.client.post(reverse("pedido_entregar", args=[p.pk]), {"recibido_por": "Recepción"})
        p.refresh_from_db()
        self.assertEqual(p.estado, Pedido.ENTREGADO)
        self.assertEqual(p.entregas.count(), 1)
        self.assertEqual(p.trabajos.filter(estado=Trabajo.ENTREGADO).count(), 2)
        self.assertEqual(sum(t.historial.count() for t in p.trabajos.all()), 2)

    def test_total_del_pedido(self):
        p = self.armar_pedido([Trabajo.RECIBIDO, Trabajo.RECIBIDO])
        self.assertEqual(p.total(), 200000)

    def test_solo_se_agregan_trabajos_del_mismo_cliente(self):
        otro = Cliente.objects.create(nombre="Otro")
        ajeno = self.trabajo(cliente=otro)
        p = Pedido.objects.create(cliente=self.cliente)
        self.client.force_login(self.admin)
        self.client.post(reverse("pedido_agregar_trabajos", args=[p.pk]), {"trabajos": [ajeno.pk]})
        ajeno.refresh_from_db()
        self.assertIsNone(ajeno.pedido)


class ReportesYNotificacionesTest(BaseTest):
    def test_csv_trabajos(self):
        self.trabajo(paciente="Ñandú Pérez")
        self.client.force_login(self.admin)
        r = self.client.get(reverse("reporte_trabajos"))
        self.assertEqual(r["Content-Type"], "text/csv; charset=utf-8")
        texto = r.content.decode("utf-8-sig")
        self.assertIn("Ñandú Pérez", texto)
        self.assertTrue(texto.startswith("Código"))

    def test_csv_prohibido_para_tecnico(self):
        self.client.force_login(self.tec)
        self.assertEqual(self.client.get(reverse("reporte_trabajos")).status_code, 302)

    def test_marcar_notificacion_leida(self):
        from panel.utils import notificar
        notificar([self.tec], "Hola", "/trabajos/")
        n = self.tec.notificaciones.get()
        self.client.force_login(self.tec)
        r = self.client.get(reverse("notificacion_abrir", args=[n.pk]))
        n.refresh_from_db()
        self.assertTrue(n.leida)
        self.assertEqual(r.url, "/trabajos/")

    def test_no_se_abre_notificacion_ajena(self):
        from panel.utils import notificar
        notificar([self.prop], "Privada")
        n = self.prop.notificaciones.get()
        self.client.force_login(self.tec)
        self.assertEqual(self.client.get(reverse("notificacion_abrir", args=[n.pk])).status_code, 404)

    def test_dashboard_carga_para_cada_rol(self):
        self.trabajo()
        for u in (self.prop, self.admin, self.tec):
            self.client.force_login(u)
            self.assertEqual(self.client.get(reverse("dashboard")).status_code, 200)

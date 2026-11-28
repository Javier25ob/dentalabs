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


# ---------- Inventario ----------
from decimal import Decimal  # noqa: E402

from citas.models import Cita  # noqa: E402
from citas.servicios import generar_recordatorios  # noqa: E402
from inventario.models import Material, MovimientoInventario  # noqa: E402
from inventario.servicios import StockInsuficiente, registrar_movimiento  # noqa: E402
from panel.models import Notificacion  # noqa: E402


class InventarioTest(BaseTest):
    def setUp(self):
        super().setUp()
        self.mat = Material.objects.create(nombre="Yeso", unidad="KG", stock_actual=10, stock_minimo=4)

    def test_entrada_suma_y_salida_resta(self):
        registrar_movimiento(self.mat, MovimientoInventario.ENTRADA, 5, self.admin)
        registrar_movimiento(self.mat, MovimientoInventario.SALIDA, 3, self.tec)
        self.mat.refresh_from_db()
        self.assertEqual(self.mat.stock_actual, Decimal("12"))
        self.assertEqual(self.mat.movimientos.count(), 2)

    def test_no_permite_stock_negativo(self):
        with self.assertRaises(StockInsuficiente):
            registrar_movimiento(self.mat, MovimientoInventario.SALIDA, 11, self.tec)
        self.mat.refresh_from_db()
        self.assertEqual(self.mat.stock_actual, Decimal("10"))

    def test_alerta_stock_bajo_una_sola_vez(self):
        registrar_movimiento(self.mat, MovimientoInventario.SALIDA, 7, self.tec)  # queda en 3
        registrar_movimiento(self.mat, MovimientoInventario.SALIDA, 1, self.tec)  # sigue bajo
        self.assertEqual(Notificacion.objects.filter(usuario=self.prop, mensaje__startswith="Stock bajo").count(), 1)
        self.assertFalse(Notificacion.objects.filter(usuario=self.tec).exists())

    def test_ajuste_reemplaza_stock(self):
        registrar_movimiento(self.mat, MovimientoInventario.AJUSTE, 6, self.admin, "Conteo")
        self.mat.refresh_from_db()
        self.assertEqual(self.mat.stock_actual, Decimal("6"))

    def test_tecnico_no_crea_materiales_pero_si_registra_salidas(self):
        self.client.login(username="tec", password="clave12345")
        self.assertEqual(self.client.get(reverse("material_crear")).status_code, 302)
        r = self.client.post(reverse("movimiento_crear", args=[self.mat.pk]),
                             {"tipo": "SALIDA", "cantidad": "2", "nota": "uso"})
        self.assertEqual(r.status_code, 302)
        self.mat.refresh_from_db()
        self.assertEqual(self.mat.stock_actual, Decimal("8"))

    def test_tecnico_no_puede_hacer_entradas(self):
        self.client.login(username="tec", password="clave12345")
        r = self.client.post(reverse("movimiento_crear", args=[self.mat.pk]),
                             {"tipo": "ENTRADA", "cantidad": "2", "nota": ""})
        self.assertEqual(r.status_code, 200)  # el formulario rechaza la opción
        self.mat.refresh_from_db()
        self.assertEqual(self.mat.stock_actual, Decimal("10"))

    def test_crear_material_con_stock_inicial_y_reporte(self):
        self.client.login(username="adm", password="clave12345")
        r = self.client.post(reverse("material_crear"), {
            "nombre": "Cerámica", "categoria": "CERAMICA", "unidad": "G", "stock_inicial": "50",
            "stock_minimo": "10", "costo_unitario": "400", "proveedor": "X", "activo": "on"})
        self.assertEqual(r.status_code, 302)
        m = Material.objects.get(nombre="Cerámica")
        self.assertEqual(m.stock_actual, Decimal("50"))
        r = self.client.get(reverse("reporte_inventario"))
        self.assertIn("Cerámica", r.content.decode("utf-8"))


# ---------- Citas ----------
class CitasTest(BaseTest):
    def datos(self, **extra):
        inicio = timezone.localtime() + datetime.timedelta(days=1)
        d = {"cliente": self.cliente.pk, "tipo": "PRUEBA", "trabajo": "",
             "fecha_hora": inicio.strftime("%Y-%m-%dT%H:%M"), "duracion_min": 30,
             "responsable": self.tec.pk, "nota": ""}
        d.update(extra)
        return d

    def test_crear_cita_y_notificar_responsable(self):
        self.client.login(username="adm", password="clave12345")
        r = self.client.post(reverse("cita_crear"), self.datos())
        self.assertEqual(r.status_code, 302)
        self.assertEqual(Cita.objects.count(), 1)
        self.assertTrue(Notificacion.objects.filter(usuario=self.tec).exists())

    def test_rechaza_cita_en_el_pasado(self):
        self.client.login(username="adm", password="clave12345")
        ayer = (timezone.localtime() - datetime.timedelta(days=1)).strftime("%Y-%m-%dT%H:%M")
        r = self.client.post(reverse("cita_crear"), self.datos(fecha_hora=ayer))
        self.assertEqual(r.status_code, 200)
        self.assertEqual(Cita.objects.count(), 0)

    def test_rechaza_choque_de_horario_del_responsable(self):
        self.client.login(username="adm", password="clave12345")
        self.client.post(reverse("cita_crear"), self.datos())
        r = self.client.post(reverse("cita_crear"), self.datos())  # misma hora y responsable
        self.assertEqual(r.status_code, 200)
        self.assertEqual(Cita.objects.count(), 1)

    def test_tecnico_no_programa_pero_si_cierra_su_cita(self):
        self.client.login(username="adm", password="clave12345")
        self.client.post(reverse("cita_crear"), self.datos())
        cita = Cita.objects.get()
        self.client.logout()
        self.client.login(username="tec", password="clave12345")
        self.assertEqual(self.client.get(reverse("cita_crear")).status_code, 302)
        self.client.post(reverse("cita_estado", args=[cita.pk]), {"estado": "REALIZADA"})
        cita.refresh_from_db()
        self.assertEqual(cita.estado, Cita.REALIZADA)

    def test_recordatorios_se_envian_una_sola_vez(self):
        Cita.objects.create(cliente=self.cliente, fecha_hora=timezone.now() + datetime.timedelta(hours=5),
                            responsable=self.tec)
        Cita.objects.create(cliente=self.cliente, fecha_hora=timezone.now() + datetime.timedelta(days=3),
                            responsable=self.tec)
        self.assertEqual(generar_recordatorios(), 1)
        self.assertEqual(generar_recordatorios(), 0)
        self.assertEqual(Notificacion.objects.filter(usuario=self.tec).count(), 1)


# ---------- Cuenta: registro y cambio de contraseña ----------
class CuentaTest(BaseTest):
    def test_registro_crea_tecnico_y_entra(self):
        r = self.client.post(reverse("registro"), {
            "first_name": "Ana", "last_name": "Ruiz", "username": "ana", "email": "",
            "password1": "ClaveSegura2026", "password2": "ClaveSegura2026"})
        self.assertEqual(r.status_code, 302)
        u = User.objects.get(username="ana")
        self.assertEqual(u.perfil.rol, Perfil.TECNICO)
        self.assertEqual(self.client.get(reverse("dashboard")).status_code, 200)

    def test_registro_no_permite_elegir_rol(self):
        self.client.post(reverse("registro"), {
            "first_name": "Eve", "username": "eve", "rol": "PROPIETARIO",
            "password1": "ClaveSegura2026", "password2": "ClaveSegura2026"})
        self.assertEqual(User.objects.get(username="eve").perfil.rol, Perfil.TECNICO)

    def test_registro_rechaza_usuario_repetido(self):
        r = self.client.post(reverse("registro"), {
            "first_name": "X", "username": "PROP",
            "password1": "ClaveSegura2026", "password2": "ClaveSegura2026"})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(User.objects.filter(username__iexact="prop").count(), 1)

    def test_cambiar_clave(self):
        self.client.login(username="tec", password="clave12345")
        r = self.client.post(reverse("cambiar_clave"), {
            "old_password": "clave12345", "new_password1": "NuevaClave2026", "new_password2": "NuevaClave2026"})
        self.assertEqual(r.status_code, 302)
        self.tec.refresh_from_db()
        self.assertTrue(self.tec.check_password("NuevaClave2026"))

    def test_cambiar_clave_exige_la_actual_y_sesion(self):
        self.assertEqual(self.client.get(reverse("cambiar_clave")).status_code, 302)
        self.client.login(username="tec", password="clave12345")
        r = self.client.post(reverse("cambiar_clave"), {
            "old_password": "incorrecta", "new_password1": "NuevaClave2026", "new_password2": "NuevaClave2026"})
        self.assertEqual(r.status_code, 200)
        self.tec.refresh_from_db()
        self.assertTrue(self.tec.check_password("clave12345"))

# Manual de usuario — DentaLabs

*Precisión digital para tu laboratorio dental*

## 1. Ingresar
Abre la dirección de la aplicación, escribe tu usuario y contraseña y pulsa **Ingresar**. Según tu rol verás más o menos opciones en el menú superior.

| Rol | Qué puede hacer |
|---|---|
| Propietario | Todo, incluida la gestión de usuarios |
| Administrador | Clientes, trabajos, pedidos, entregas, inventario, citas y reportes |
| Técnico | Sus trabajos, salidas de material y sus citas (no ve precios) |

## 2. Inicio (panel)
Muestra trabajos en curso, vencidos, terminados sin entregar, los asignados a ti, materiales con stock bajo y las citas de hoy, más dos gráficas y las próximas entregas.

## 3. Trabajos
1. **Trabajos → Registrar trabajo**: elige cliente, paciente, tipo, fechas y técnico.
2. Abre un trabajo para ver su historial y **cambiar el estado** (Recibido → En proceso → Terminado). La entrega se registra desde Pedidos.

## 4. Clientes y pedidos (Propietario/Administrador)
- **Clientes**: registra consultorios u odontólogos; puedes inactivarlos sin borrarlos.
- **Pedidos**: agrupa trabajos de un mismo cliente, cámbialo de estado y, cuando esté listo, **registra la entrega** (quién recibe). Los trabajos pasan a Entregado.

## 5. Inventario
1. **Inventario** lista los materiales; las etiquetas rojas «Bajo» indican stock en el mínimo o menos. Filtra por nombre, categoría o «Solo stock bajo».
2. **Nuevo material** (gestión): nombre, categoría, unidad, stock inicial, stock mínimo, costo y proveedor.
3. Dentro de un material pulsa **Registrar movimiento**:
   - *Entrada*: compra o reposición (suma).
   - *Salida*: uso en un trabajo (resta; no deja el stock en negativo).
   - *Ajuste*: conteo físico (fija el stock a la cantidad contada).
   Los técnicos solo registran salidas.
4. Cuando un material llega al mínimo, propietarios y administradores reciben una notificación.
5. **Reportes → Inventario actual** descarga el stock en CSV (Excel).

## 6. Citas
1. **Citas → Programar cita** (gestión): cliente, tipo, fecha y hora, duración, responsable y, si aplica, el trabajo relacionado.
2. No se aceptan citas en el pasado ni dos citas cruzadas para el mismo responsable.
3. Vistas: **Hoy, Esta semana, Próximas, Todas**; filtro «Solo mis citas».
4. En el detalle, el responsable o la gestión pueden **marcar realizada** o **cancelar**.
5. El responsable recibe una notificación al asignarle la cita y un recordatorio 24 horas antes.

## 7. Reportes y notificaciones
- **Reportes**: trabajos, entregas e inventario en CSV, con filtros de fecha y cliente.
- La campana del menú muestra avisos; al abrirlos se marcan como leídos.

## 8. Preguntas frecuentes
- *No veo una opción del menú*: tu rol no la incluye.
- *No puedo editar un trabajo entregado*: queda cerrado para conservar el historial.
- *El stock no cuadra*: registra un **ajuste** con el conteo real; queda en el historial.

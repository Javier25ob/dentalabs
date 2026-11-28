# DentaLabs — Gestión de laboratorios dentales (Aguachica, Cesar)

Aplicación web hecha con **Django (Python)** + **Bootstrap**, con base de datos **PostgreSQL en Supabase**.

## Módulos
Clientes · Trabajos dentales (con historial de estados) · Pedidos · Entregas · **Inventario de materiales** (entradas, salidas, ajustes y alerta de stock bajo) · **Citas** (agenda, choques de horario y recordatorios) · Dashboard · Reportes (CSV) · Notificaciones · Usuarios y roles (Propietario, Administrador, Técnico).

## Instalación (en el computador)
```bash
python -m venv venv
venv\Scripts\activate          # Windows   (Linux/Mac: source venv/bin/activate)
pip install -r requirements.txt
copy .env.example .env         # Linux/Mac: cp .env.example .env
```

### Opción A — Con Supabase (recomendada)
1. Crea un proyecto en https://supabase.com y guarda la contraseña de la base de datos.
2. En Supabase: botón **Connect** → pestaña **Session pooler** → copia la URI.
3. Pégala en `.env` en `DATABASE_URL=` (reemplaza `[TU-CLAVE]` por tu contraseña).
4. Crea las tablas y carga datos de ejemplo:
```bash
python manage.py migrate
python manage.py cargar_datos_demo
python manage.py runserver
```
5. Abre http://127.0.0.1:8000 · (opcional) pega `supabase/habilitar_rls.sql` en el SQL Editor de Supabase.

### Opción B — Sin Supabase (prueba rápida)
Deja `DATABASE_URL` vacío en `.env`: usa un archivo SQLite local. Mismos comandos de arriba.

## Usuarios de demostración (contraseña `dentalabs123`)
| Usuario | Rol | Puede |
|---|---|---|
| `propietario` | Propietario | Todo, incluida la gestión de usuarios |
| `admin` | Administrador | Clientes, trabajos, pedidos, entregas, reportes |
| `tecnico` | Técnico | Ver/registrar trabajos y cambiar su estado (no ve precios); registrar salidas de material; ver y cerrar sus citas |

Para tu propio usuario: `python manage.py createsuperuser` (queda como Propietario).

## Recordatorios de citas
Las notificaciones de citas (próximas 24 h) se generan con:
```bash
python manage.py enviar_recordatorios
```
Ejecútalo una vez al día o cada hora (en Windows: Programador de tareas).

## Si ya tenías la base de datos creada
Después de actualizar el código ejecuta `python manage.py migrate` (crea las tablas de inventario y citas).
Con el Supabase del proyecto ya quedaron aplicadas.

## Pruebas automáticas
```bash
python manage.py test
```

33 pruebas: permisos, trabajos, pedidos, reportes, notificaciones, inventario y citas.

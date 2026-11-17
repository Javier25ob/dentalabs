# Guía para explicar DentaLabs

## 1. La idea en una frase
Un sistema web donde el laboratorio registra los trabajos dentales de sus clientes, los agrupa en pedidos, sigue su estado hasta la entrega y consulta reportes.

## 2. Arquitectura: Django usa MVT
| Parte | Qué es | Dónde está |
|---|---|---|
| **Model** | Tablas de la base de datos escritas como clases Python | `*/models.py` |
| **View** | La lógica: recibe la petición, consulta, decide qué mostrar | `*/views.py` |
| **Template** | El HTML que ve el usuario (Bootstrap) | `templates/` |
| **URL** | Dirección → vista | `*/urls.py` |

**Flujo de una petición:** el navegador pide `/trabajos/` → `urls.py` busca la vista → la vista consulta el modelo (ORM) → entrega los datos a la plantilla → se devuelve el HTML.

## 3. Carpetas (una app por módulo)
`cuentas` (login, roles) · `clientes` · `trabajos` · `pedidos` (pedidos + entregas) · `panel` (dashboard, reportes, notificaciones) · `config` (ajustes generales).

## 4. Base de datos (Supabase = PostgreSQL en la nube)
- **Cliente** 1—N **Trabajo** · **Cliente** 1—N **Pedido** · **Pedido** 1—N **Trabajo** · **Pedido** 1—N **Entrega**
- **Trabajo** 1—N **HistorialEstado** (trazabilidad: quién cambió el estado y cuándo)
- **User** 1—1 **Perfil** (rol) · **User** 1—N **Notificacion**
- Se conecta con una sola variable, `DATABASE_URL`, y las tablas se crean con `python manage.py migrate`.

## 5. Roles y seguridad
- Autenticación de Django (contraseñas cifradas). Decorador `rol_requerido` en `cuentas/permisos.py` protege cada vista.
- El técnico no ve precios ni módulos administrativos. Formularios con token CSRF.
- Supabase: Row Level Security activado para que la API pública no exponga datos.

## 6. Reglas de negocio importantes
1. Cada cambio de estado de un trabajo queda en el historial.
2. Al quedar un trabajo **Terminado**, se notifica a propietario y administrador.
3. Un pedido solo se entrega cuando **todos** sus trabajos están Terminados; al entregar, pedido y trabajos pasan a Entregado (en una transacción).
4. Un pedido solo acepta trabajos del mismo cliente.

## 7. Preguntas probables del jurado
- **¿Por qué Django?** Trae autenticación, ORM, formularios y panel admin; menos código, más seguridad.
- **¿Por qué Supabase?** Es PostgreSQL gestionado y gratuito para empezar; copias de seguridad y acceso desde la nube sin montar servidor.
- **¿Cómo se protege la información?** Roles, login, CSRF, contraseñas con hash, RLS en Supabase.
- **¿Cómo escala?** Se agregan módulos como apps nuevas (por ejemplo citas o inventario) sin tocar lo existente.
- **¿Cómo lo probaron?** 21 pruebas automáticas (permisos, historial, entregas, reportes, notificaciones).
- **¿Qué falta?** Citas e inventario (objetivos del anteproyecto), notificaciones por correo/WhatsApp, despliegue en la nube.

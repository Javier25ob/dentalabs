from django.apps import AppConfig


class CuentasConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "cuentas"

    def ready(self):
        # Activa la señal que crea el Perfil automáticamente
        from . import signals  # noqa: F401

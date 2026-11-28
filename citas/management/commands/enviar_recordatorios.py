from django.core.management.base import BaseCommand

from citas.servicios import generar_recordatorios


class Command(BaseCommand):
    help = "Genera las notificaciones de las citas de las próximas 24 horas (ejecutar cada hora)."

    def add_arguments(self, parser):
        parser.add_argument("--horas", type=int, default=24)

    def handle(self, *args, **opciones):
        total = generar_recordatorios(opciones["horas"])
        self.stdout.write(self.style.SUCCESS(f"{total} recordatorio(s) generado(s)."))

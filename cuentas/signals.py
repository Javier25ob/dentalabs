from django.contrib.auth.models import User
from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import Perfil


@receiver(post_save, sender=User)
def crear_perfil(sender, instance, created, **kwargs):
    """Cada vez que se crea un usuario nuevo, se le crea su perfil con rol."""
    if created:
        # El superusuario (el que se crea con createsuperuser) es Propietario
        rol = Perfil.PROPIETARIO if instance.is_superuser else Perfil.TECNICO
        Perfil.objects.get_or_create(usuario=instance, defaults={"rol": rol})

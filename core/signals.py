from django.db.models.signals import post_save
from django.dispatch import receiver
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.contrib.contenttypes.models import ContentType

from .models import (
    PerfilUsuario,
    Tienda,
    Activo,
    OrdenTrabajoInstalacion,
    DetalleOrdenInstalacion,
    OrdenTrabajoMantenimiento,
    OrdenTrabajoBaja,
    DetalleOrdenTrabajoBaja,
    OrdenTrabajoTraspaso,
    DetalleOrdenTrabajoTraspaso,
)

User = get_user_model()


def crear_grupo_administradores():
    grupo, _ = Group.objects.get_or_create(name="Administradores")

    modelos = [
        Tienda,
        Activo,
        PerfilUsuario,
        OrdenTrabajoInstalacion,
        DetalleOrdenInstalacion,
        OrdenTrabajoMantenimiento,
        OrdenTrabajoBaja,
        DetalleOrdenTrabajoBaja,
        OrdenTrabajoTraspaso,
        DetalleOrdenTrabajoTraspaso,
    ]

    permisos = []
    for modelo in modelos:
        content_type = ContentType.objects.get_for_model(modelo)
        permisos_modelo = Permission.objects.filter(
            content_type=content_type,
            codename__in=[
                f"view_{modelo._meta.model_name}",
                f"add_{modelo._meta.model_name}",
                f"change_{modelo._meta.model_name}",
                f"delete_{modelo._meta.model_name}",
            ]
        )
        permisos.extend(list(permisos_modelo))

    grupo.permissions.set(permisos)
    return grupo


def crear_grupo_instaladores():
    grupo, _ = Group.objects.get_or_create(name="Instaladores")

    modelos = [
        OrdenTrabajoInstalacion,
        DetalleOrdenInstalacion,
        OrdenTrabajoMantenimiento,
        OrdenTrabajoBaja,
        DetalleOrdenTrabajoBaja,
        OrdenTrabajoTraspaso,
        DetalleOrdenTrabajoTraspaso,
    ]

    permisos = []
    for modelo in modelos:
        content_type = ContentType.objects.get_for_model(modelo)
        permisos_modelo = Permission.objects.filter(
            content_type=content_type,
            codename__in=[
                f"view_{modelo._meta.model_name}",
                f"change_{modelo._meta.model_name}",
            ]
        )
        permisos.extend(list(permisos_modelo))

    grupo.permissions.set(permisos)
    return grupo


@receiver(post_save, sender=User)
def crear_perfil_automatico(sender, instance, created, **kwargs):
    if created:
        PerfilUsuario.objects.get_or_create(
            usuario=instance,
            defaults={"rol": PerfilUsuario.ROL_INSTALADOR}
        )


@receiver(post_save, sender=PerfilUsuario)
def sincronizar_usuario_con_rol(sender, instance, **kwargs):
    usuario = instance.usuario
    rol = instance.rol

    grupo_admin = crear_grupo_administradores()
    grupo_instalador = crear_grupo_instaladores()

    usuario.groups.remove(grupo_admin, grupo_instalador)

    usuario.is_active = True
    usuario.is_staff = True

    if rol == PerfilUsuario.ROL_ADMINISTRADOR:
        usuario.groups.add(grupo_admin)
    elif rol == PerfilUsuario.ROL_INSTALADOR:
        usuario.groups.add(grupo_instalador)

    usuario.save(update_fields=["is_active", "is_staff"])
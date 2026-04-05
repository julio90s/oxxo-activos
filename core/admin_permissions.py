from .models import PerfilUsuario


def obtener_perfil(user):
    if not user or not user.is_authenticated:
        return None

    perfil = PerfilUsuario.objects.filter(usuario=user).first()
    if perfil:
        return perfil

    return getattr(user, "perfil", None)


def obtener_rol(user):
    if not user or not user.is_authenticated:
        return None

    if user.is_superuser:
        return "ADMINISTRADOR"

    perfil = obtener_perfil(user)
    if perfil:
        return perfil.rol

    return None


def es_superuser(user):
    return bool(user and user.is_authenticated and user.is_superuser)


def es_admin(user):
    return bool(
        user
        and user.is_authenticated
        and (user.is_superuser or obtener_rol(user) == PerfilUsuario.ROL_ADMINISTRADOR)
    )


def es_instalador(user):
    return bool(
        user
        and user.is_authenticated
        and obtener_rol(user) == PerfilUsuario.ROL_INSTALADOR
    )


def solo_admin_modulo(user):
    return es_superuser(user) or es_admin(user)


def puede_ver_orden(user, orden=None):
    if es_superuser(user) or es_admin(user):
        return True

    if es_instalador(user):
        if orden is None:
            return True

        if hasattr(orden, "usuario_instalador_id"):
            return orden.usuario_instalador_id == user.id

        if hasattr(orden, "tecnico_asignado_id"):
            return orden.tecnico_asignado_id == user.id

    return False


def puede_editar_orden(user, orden=None):
    if es_superuser(user) or es_admin(user):
        return True

    if es_instalador(user):
        if orden is None:
            return True

        if hasattr(orden, "usuario_instalador_id"):
            return orden.usuario_instalador_id == user.id

        if hasattr(orden, "tecnico_asignado_id"):
            return orden.tecnico_asignado_id == user.id

    return False


def puede_crear_orden(user):
    return es_superuser(user) or es_admin(user)


def puede_eliminar_orden(user):
    return es_superuser(user) or es_admin(user)


def puede_ver_detalle(user, detalle=None):
    if es_superuser(user) or es_admin(user):
        return True

    if es_instalador(user):
        if detalle is None:
            return True

        if hasattr(detalle, "orden_instalacion") and detalle.orden_instalacion:
            return detalle.orden_instalacion.usuario_instalador_id == user.id

        if hasattr(detalle, "orden_baja") and detalle.orden_baja:
            return detalle.orden_baja.tecnico_asignado_id == user.id

        if hasattr(detalle, "orden_traspaso") and detalle.orden_traspaso:
            return detalle.orden_traspaso.tecnico_asignado_id == user.id

    return False


def puede_editar_detalle(user, detalle=None):
    return puede_ver_detalle(user, detalle)
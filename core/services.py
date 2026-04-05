from .models import LogAuditoria, PerfilUsuario
from datetime import date, datetime
from decimal import Decimal
from uuid import UUID


CAMPOS_AUDITABLES_POR_DEFECTO = [
    "estatus",
    "ubicacion",
    "usuario_instalador",
    "tecnico_asignado",
    "tienda_origen",
    "tienda_destino",
    "activo",
    "placa",
    "numero_serie",
    "comentarios",
    "descripcion",
    "motivo_baja",
    "resultado",
    "observaciones",
]


def obtener_rol_usuario(usuario):
    if not usuario:
        return ""

    if getattr(usuario, "is_superuser", False):
        return "SUPERUSUARIO"

    perfil = PerfilUsuario.objects.filter(usuario=usuario).first()
    if perfil and perfil.rol:
        return perfil.rol

    perfil_cache = getattr(usuario, "perfil", None)
    if perfil_cache and getattr(perfil_cache, "rol", None):
        return perfil_cache.rol

    return ""


def obtener_ip_request(request):
    if not request:
        return None

    x_forwarded_for = request.META.get("HTTP_X_FORWARDED_FOR")
    if x_forwarded_for:
        return x_forwarded_for.split(",")[0].strip()

    return request.META.get("REMOTE_ADDR")


def obtener_nombre_entidad(obj):
    if not obj:
        return ""
    return obj.__class__.__name__


def obtener_referencia_objeto(obj):
    if not obj:
        return ""

    for campo in ["folio", "placa", "numero_serie", "codigo_cr", "username", "id"]:
        if hasattr(obj, campo):
            valor = getattr(obj, campo, None)
            if valor not in [None, ""]:
                return str(valor)

    return str(obj)


from datetime import date, datetime


def normalizar_valor(valor):
    if valor is None:
        return None

    if isinstance(valor, (date, datetime)):
        return valor.isoformat()

    if isinstance(valor, Decimal):
        return float(valor)

    if isinstance(valor, UUID):
        return str(valor)

    if hasattr(valor, "pk") and hasattr(valor, "__class__") and not isinstance(valor, type):
        return {
            "id": valor.pk,
            "texto": str(valor),
        }

    if isinstance(valor, dict):
        return {
            str(k): normalizar_valor(v)
            for k, v in valor.items()
        }

    if isinstance(valor, (list, tuple, set)):
        return [normalizar_valor(v) for v in valor]

    return valor

def snapshot_objeto(obj, campos=None):
    if not obj:
        return {}

    if campos is None:
        campos = []

    snapshot = {}

    for campo in campos:
        if not hasattr(obj, campo):
            continue

        valor = getattr(obj, campo, None)
        snapshot[campo] = normalizar_valor(valor)

    return snapshot


def detectar_cambios(obj_anterior, obj_nuevo, campos=None):
    if not obj_nuevo:
        return {}, {}

    if campos is None:
        campos = CAMPOS_AUDITABLES_POR_DEFECTO

    anterior = snapshot_objeto(obj_anterior, campos) if obj_anterior else {}
    nuevo = snapshot_objeto(obj_nuevo, campos)

    valor_anterior = {}
    valor_nuevo = {}

    for campo in campos:
        if anterior.get(campo) != nuevo.get(campo):
            valor_anterior[campo] = anterior.get(campo)
            valor_nuevo[campo] = nuevo.get(campo)

    return valor_anterior, valor_nuevo


def construir_detalle_legible(
    accion,
    entidad,
    referencia="",
    valor_anterior=None,
    valor_nuevo=None,
):
    referencia_txt = f" ({referencia})" if referencia else ""

    if accion == LogAuditoria.ACCION_CREACION:
        return f"Se creó el registro {entidad}{referencia_txt}."

    if accion == LogAuditoria.ACCION_ELIMINACION:
        return f"Se eliminó el registro {entidad}{referencia_txt}."

    if accion == LogAuditoria.ACCION_CAMBIO_ESTATUS:
        anterior = valor_anterior.get("estatus") if valor_anterior else None
        nuevo = valor_nuevo.get("estatus") if valor_nuevo else None
        return f"Se cambió el estatus de {entidad}{referencia_txt} de '{anterior}' a '{nuevo}'."

    if accion == LogAuditoria.ACCION_CAMBIO_UBICACION:
        anterior = valor_anterior.get("ubicacion") if valor_anterior else None
        nuevo = valor_nuevo.get("ubicacion") if valor_nuevo else None
        return f"Se cambió la ubicación de {entidad}{referencia_txt} de '{anterior}' a '{nuevo}'."

    if accion == LogAuditoria.ACCION_ASIGNACION_TECNICO:
        anterior = None
        nuevo = None

        if valor_anterior:
            anterior = valor_anterior.get("usuario_instalador") or valor_anterior.get("tecnico_asignado")

        if valor_nuevo:
            nuevo = valor_nuevo.get("usuario_instalador") or valor_nuevo.get("tecnico_asignado")

        return f"Se reasignó técnico en {entidad}{referencia_txt} de '{anterior}' a '{nuevo}'."

    return f"Se registró la acción '{accion}' sobre {entidad}{referencia_txt}."


def registrar_log_auditoria(
    *,
    usuario=None,
    accion,
    entidad,
    entidad_id=None,
    referencia="",
    detalle="",
    valor_anterior=None,
    valor_nuevo=None,
    request=None,
    observaciones="",
):
    if not entidad:
        return None

    username = usuario.username if usuario else ""
    rol = obtener_rol_usuario(usuario)
    ip_origen = obtener_ip_request(request)

    return LogAuditoria.objects.create(
        usuario=usuario,
        username=username,
        rol=rol,
        accion=accion,
        entidad=entidad,
        entidad_id=entidad_id,
        referencia=referencia,
        detalle=detalle or f"Se registró la acción '{accion}' sobre '{entidad}'.",
        valor_anterior=valor_anterior,
        valor_nuevo=valor_nuevo,
        ip_origen=ip_origen,
        observaciones=observaciones,
    )


def registrar_evento_objeto(
    *,
    usuario=None,
    accion,
    obj=None,
    obj_anterior=None,
    request=None,
    campos_auditar=None,
    detalle_personalizado=None,
    observaciones="",
):
    if obj is None:
        return None

    entidad = obtener_nombre_entidad(obj)
    referencia = obtener_referencia_objeto(obj)

    valor_anterior, valor_nuevo = detectar_cambios(
        obj_anterior,
        obj,
        campos=campos_auditar or CAMPOS_AUDITABLES_POR_DEFECTO,
    )

    detalle = detalle_personalizado or construir_detalle_legible(
        accion=accion,
        entidad=entidad,
        referencia=referencia,
        valor_anterior=valor_anterior,
        valor_nuevo=valor_nuevo,
    )

    return registrar_log_auditoria(
        usuario=usuario,
        accion=accion,
        entidad=entidad,
        entidad_id=obj.pk,
        referencia=referencia,
        detalle=detalle,
        valor_anterior=valor_anterior if valor_anterior else None,
        valor_nuevo=valor_nuevo if valor_nuevo else None,
        request=request,
        observaciones=observaciones,
    )


def obtener_instancia_anterior(model_class, pk):
    if not pk:
        return None

    try:
        return model_class.objects.get(pk=pk)
    except model_class.DoesNotExist:
        return None


def determinar_accion_principal(obj_anterior, obj_nuevo):
    if obj_anterior is None:
        return LogAuditoria.ACCION_CREACION

    if hasattr(obj_nuevo, "estatus") and getattr(obj_anterior, "estatus", None) != getattr(obj_nuevo, "estatus", None):
        return LogAuditoria.ACCION_CAMBIO_ESTATUS

    if hasattr(obj_nuevo, "ubicacion") and getattr(obj_anterior, "ubicacion_id", None) != getattr(obj_nuevo, "ubicacion_id", None):
        return LogAuditoria.ACCION_CAMBIO_UBICACION

    if hasattr(obj_nuevo, "usuario_instalador") and getattr(obj_anterior, "usuario_instalador_id", None) != getattr(obj_nuevo, "usuario_instalador_id", None):
        return LogAuditoria.ACCION_ASIGNACION_TECNICO

    if hasattr(obj_nuevo, "tecnico_asignado") and getattr(obj_anterior, "tecnico_asignado_id", None) != getattr(obj_nuevo, "tecnico_asignado_id", None):
        return LogAuditoria.ACCION_ASIGNACION_TECNICO

    return LogAuditoria.ACCION_EDICION
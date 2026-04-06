# Django core
from django import forms
from django.contrib import messages
from django.contrib.auth import authenticate, login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.db.models import Q, Count
from django.db import transaction

from django.forms.models import model_to_dict
from django.http import HttpResponse, HttpResponseForbidden
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone
from django.views.decorators.http import require_POST
from django.core.exceptions import ValidationError


# Python estándar
from datetime import timedelta
from collections import OrderedDict

# Local (tu app)
from .forms import (
    ActivoForm,
    TiendaForm,
    OrdenTrabajoInstalacionForm,
    OrdenTrabajoMantenimientoForm,
    OrdenTrabajoBajaForm,
    OrdenTrabajoTraspasoForm,
)
from .models import (
    Activo,
    OrdenTrabajoInstalacion,
    DetalleOrdenInstalacion,
    OrdenTrabajoMantenimiento,
    OrdenTrabajoBaja,
    DetalleOrdenTrabajoBaja,
    OrdenTrabajoTraspaso,
    DetalleOrdenTrabajoTraspaso,
    LogAuditoria,
    PerfilUsuario,
    Tienda,
)
from .admin_permissions import (
    puede_ver_orden,
    puede_editar_orden,
    puede_crear_orden,
    es_admin,
    es_instalador,
)

class ActivoForm(forms.ModelForm):
    class Meta:
        model = Activo
        fields = [
            "requisicion",
            "placa",
            "numero_serie",
            "tipo",
            "marca",
            "modelo",
            "estatus",
            "ubicacion",
            "observaciones",
        ]
        widgets = {
            "requisicion": forms.TextInput(attrs={"class": "input"}),
            "placa": forms.TextInput(attrs={"class": "input"}),
            "numero_serie": forms.TextInput(attrs={"class": "input"}),
            "tipo": forms.TextInput(attrs={"class": "input"}),
            "marca": forms.TextInput(attrs={"class": "input"}),
            "modelo": forms.TextInput(attrs={"class": "input"}),
            "estatus": forms.Select(attrs={"class": "select"}),
            "ubicacion": forms.Select(attrs={"class": "select"}),
            "observaciones": forms.Textarea(attrs={"class": "textarea", "rows": 4}),
        }


def login_view(request):
    if request.user.is_authenticated:
        return redirect("dashboard")

    error = None

    if request.method == "POST":
        usuario = request.POST.get("usuario", "").strip()
        password = request.POST.get("password", "")

        user = authenticate(request, username=usuario, password=password)

        if user is not None:
            login(request, user)
            return redirect("dashboard")
        else:
            error = "Usuario o contraseña incorrectos."

    return render(request, "core/login.html", {"error": error})


@login_required
def home(request):
    return redirect("dashboard")


@login_required
def dashboard(request):
    user = request.user

    es_usuario_admin = es_admin(user)
    es_usuario_instalador = es_instalador(user)

    if es_usuario_admin:
        total_activos = Activo.objects.count()
        activos_disponibles = Activo.objects.filter(
            estatus=Activo.ESTATUS_DISPONIBLE
        ).count()
        activos_asignados = Activo.objects.filter(
            estatus=Activo.ESTATUS_ASIGNADO
        ).count()
        activos_inactivos = Activo.objects.filter(
            estatus=Activo.ESTATUS_INACTIVO
        ).count()
        activos_baja = Activo.objects.filter(
            estatus=Activo.ESTATUS_BAJA
        ).count()

        activos_con_fallas_o_pendientes = OrdenTrabajoMantenimiento.objects.filter(
            Q(
                estatus__in=[
                    OrdenTrabajoMantenimiento.ESTATUS_ASIGNADA,
                    OrdenTrabajoMantenimiento.ESTATUS_EN_REVISION,
                    OrdenTrabajoMantenimiento.ESTATUS_EN_MANTENIMIENTO,
                ]
            )
            | Q(
                estatus=OrdenTrabajoMantenimiento.ESTATUS_COMPLETADA,
                resultado=OrdenTrabajoMantenimiento.RESULTADO_PENDIENTE,
            )
        ).values("activo_id").distinct().count()

        movimientos_recientes = LogAuditoria.objects.select_related(
            "usuario"
        ).order_by("-fecha_evento")[:10]

        ordenes_instalacion_activas = OrdenTrabajoInstalacion.objects.filter(
            estatus__in=[
                OrdenTrabajoInstalacion.ESTATUS_ASIGNADA,
                OrdenTrabajoInstalacion.ESTATUS_EN_PROCESO,
            ]
        ).count()

        ordenes_mantenimiento_activas = OrdenTrabajoMantenimiento.objects.filter(
            estatus__in=[
                OrdenTrabajoMantenimiento.ESTATUS_ASIGNADA,
                OrdenTrabajoMantenimiento.ESTATUS_EN_REVISION,
                OrdenTrabajoMantenimiento.ESTATUS_EN_MANTENIMIENTO,
            ]
        ).count()

        ordenes_baja_activas = OrdenTrabajoBaja.objects.filter(
            estatus__in=[
                OrdenTrabajoBaja.ESTATUS_CREADA,
                OrdenTrabajoBaja.ESTATUS_ASIGNADA,
                OrdenTrabajoBaja.ESTATUS_RECOGIDA,
                OrdenTrabajoBaja.ESTATUS_RECIBIDA_EN_CENTRAL,
            ]
        ).count()

        ordenes_traspaso_activas = OrdenTrabajoTraspaso.objects.filter(
            estatus__in=[
                OrdenTrabajoTraspaso.ESTATUS_CREADA,
                OrdenTrabajoTraspaso.ESTATUS_ASIGNADA,
                OrdenTrabajoTraspaso.ESTATUS_EN_TRANSITO,
            ]
        ).count()

        context = {
            "titulo_dashboard": "Dashboard general",
            "es_admin": True,
            "es_instalador": False,
            "total_activos": total_activos,
            "activos_disponibles": activos_disponibles,
            "activos_asignados": activos_asignados,
            "activos_inactivos": activos_inactivos,
            "activos_baja": activos_baja,
            "activos_con_fallas_o_pendientes": activos_con_fallas_o_pendientes,
            "movimientos_recientes": movimientos_recientes,
            "ordenes_instalacion_activas": ordenes_instalacion_activas,
            "ordenes_mantenimiento_activas": ordenes_mantenimiento_activas,
            "ordenes_baja_activas": ordenes_baja_activas,
            "ordenes_traspaso_activas": ordenes_traspaso_activas,
        }
        return render(request, "core/dashboard.html", context)

    if es_usuario_instalador:
        ordenes_instalacion_asignadas = OrdenTrabajoInstalacion.objects.filter(
            usuario_instalador=user
        ).count()

        ordenes_instalacion_pendientes = OrdenTrabajoInstalacion.objects.filter(
            usuario_instalador=user,
            estatus__in=[
                OrdenTrabajoInstalacion.ESTATUS_ASIGNADA,
                OrdenTrabajoInstalacion.ESTATUS_EN_PROCESO,
            ]
        ).count()

        ordenes_mantenimiento_asignadas = OrdenTrabajoMantenimiento.objects.filter(
            tecnico_asignado=user
        ).count()

        ordenes_mantenimiento_pendientes = OrdenTrabajoMantenimiento.objects.filter(
            tecnico_asignado=user,
            estatus__in=[
                OrdenTrabajoMantenimiento.ESTATUS_ASIGNADA,
                OrdenTrabajoMantenimiento.ESTATUS_EN_REVISION,
                OrdenTrabajoMantenimiento.ESTATUS_EN_MANTENIMIENTO,
            ]
        ).count()

        ordenes_baja_asignadas = OrdenTrabajoBaja.objects.filter(
            tecnico_asignado=user
        ).count()

        ordenes_baja_pendientes = OrdenTrabajoBaja.objects.filter(
            tecnico_asignado=user,
            estatus__in=[
                OrdenTrabajoBaja.ESTATUS_ASIGNADA,
                OrdenTrabajoBaja.ESTATUS_RECOGIDA,
                OrdenTrabajoBaja.ESTATUS_RECIBIDA_EN_CENTRAL,
            ]
        ).count()

        ordenes_traspaso_asignadas = OrdenTrabajoTraspaso.objects.filter(
            tecnico_asignado=user
        ).count()

        ordenes_traspaso_pendientes = OrdenTrabajoTraspaso.objects.filter(
            tecnico_asignado=user,
            estatus__in=[
                OrdenTrabajoTraspaso.ESTATUS_ASIGNADA,
                OrdenTrabajoTraspaso.ESTATUS_EN_TRANSITO,
            ]
        ).count()

        movimientos_recientes = LogAuditoria.objects.filter(
            usuario=user
        ).select_related("usuario").order_by("-fecha_evento")[:10]

        total_ordenes_asignadas = (
            ordenes_instalacion_asignadas
            + ordenes_mantenimiento_asignadas
            + ordenes_baja_asignadas
            + ordenes_traspaso_asignadas
        )

        total_ordenes_pendientes = (
            ordenes_instalacion_pendientes
            + ordenes_mantenimiento_pendientes
            + ordenes_baja_pendientes
            + ordenes_traspaso_pendientes
        )

        context = {
            "titulo_dashboard": "Mi panel de trabajo",
            "es_admin": False,
            "es_instalador": True,
            "total_ordenes_asignadas": total_ordenes_asignadas,
            "total_ordenes_pendientes": total_ordenes_pendientes,
            "ordenes_instalacion_asignadas": ordenes_instalacion_asignadas,
            "ordenes_instalacion_pendientes": ordenes_instalacion_pendientes,
            "ordenes_mantenimiento_asignadas": ordenes_mantenimiento_asignadas,
            "ordenes_mantenimiento_pendientes": ordenes_mantenimiento_pendientes,
            "ordenes_baja_asignadas": ordenes_baja_asignadas,
            "ordenes_baja_pendientes": ordenes_baja_pendientes,
            "ordenes_traspaso_asignadas": ordenes_traspaso_asignadas,
            "ordenes_traspaso_pendientes": ordenes_traspaso_pendientes,
            "movimientos_recientes": movimientos_recientes,
        }
        return render(request, "core/dashboard.html", context)

    context = {
        "titulo_dashboard": "Dashboard",
        "es_admin": False,
        "es_instalador": False,
        "movimientos_recientes": LogAuditoria.objects.none(),
    }
    return render(request, "core/dashboard.html", context)


@login_required
def activos_lista(request):
    user = request.user

    if not es_admin(user):
        return redirect("dashboard")

    busqueda = request.GET.get("q", "").strip()
    estatus = request.GET.get("estatus", "").strip()
    tipo = request.GET.get("tipo", "").strip()
    ubicacion = request.GET.get("ubicacion", "").strip()

    activos = Activo.objects.select_related("ubicacion").all().order_by("placa")

    if busqueda:
        activos = activos.filter(
            Q(placa__icontains=busqueda)
            | Q(numero_serie__icontains=busqueda)
            | Q(tipo__icontains=busqueda)
            | Q(marca__icontains=busqueda)
            | Q(modelo__icontains=busqueda)
            | Q(ubicacion__nombre__icontains=busqueda)
            | Q(ubicacion__codigo_cr__icontains=busqueda)
        )

    if estatus:
        activos = activos.filter(estatus=estatus)

    if tipo:
        activos = activos.filter(tipo__iexact=tipo)

    if ubicacion:
        activos = activos.filter(ubicacion_id=ubicacion)

    tipos_disponibles = (
        Activo.objects.exclude(tipo__isnull=True)
        .exclude(tipo__exact="")
        .values_list("tipo", flat=True)
        .distinct()
        .order_by("tipo")
    )

    ubicaciones_disponibles = Tienda.objects.all().order_by("nombre")

    context = {
        "titulo_dashboard": "Activos",
        "es_admin": es_admin(user),
        "es_instalador": es_instalador(user),
        "activos": activos,
        "busqueda": busqueda,
        "estatus_seleccionado": estatus,
        "tipo_seleccionado": tipo,
        "ubicacion_seleccionada": ubicacion,
        "estatus_choices": Activo.ESTATUS_CHOICES,
        "tipos_disponibles": tipos_disponibles,
        "ubicaciones_disponibles": ubicaciones_disponibles,
        "total_activos_filtrados": activos.count(),
    }
    return render(request, "core/activos/lista.html", context)


@login_required
def activo_detalle(request, activo_id):
    user = request.user

    if not es_admin(user):
        return redirect("dashboard")

    activo = get_object_or_404(
        Activo.objects.select_related("ubicacion"),
        pk=activo_id
    )

    historial = LogAuditoria.objects.filter(
        Q(referencia=activo.placa) |
        Q(entidad="Activo", entidad_id=activo.id)
    ).order_by("-fecha_evento")

    ordenes_instalacion = DetalleOrdenInstalacion.objects.filter(
        activo=activo
    ).select_related(
        "orden_instalacion",
        "orden_instalacion__tienda_origen",
        "orden_instalacion__tienda_destino",
        "orden_instalacion__usuario_instalador",
    ).order_by("-orden_instalacion__fecha_creacion")

    ordenes_mantenimiento = OrdenTrabajoMantenimiento.objects.filter(
        activo=activo
    ).select_related(
        "tecnico_asignado"
    ).order_by("-fecha_creacion")

    ordenes_baja = DetalleOrdenTrabajoBaja.objects.filter(
        activo=activo
    ).select_related(
        "orden_baja",
        "orden_baja__tecnico_asignado",
        "orden_baja__tienda_central",
    ).order_by("-orden_baja__fecha_creacion")

    ordenes_traspaso = DetalleOrdenTrabajoTraspaso.objects.filter(
        activo=activo
    ).select_related(
        "orden_traspaso",
        "orden_traspaso__tecnico_asignado",
        "orden_traspaso__tienda_origen",
        "orden_traspaso__tienda_destino",
    ).order_by("-orden_traspaso__fecha_creacion")

    total_movimientos = historial.count()

    total_mantenimientos = ordenes_mantenimiento.count()

    total_ordenes = (
        ordenes_instalacion.count()
        + ordenes_mantenimiento.count()
        + ordenes_baja.count()
        + ordenes_traspaso.count()
    )

    ultima_actividad = historial.first()

    context = {
        "titulo_dashboard": f"Activo {activo.placa}",
        "es_admin": es_admin(user),
        "es_instalador": es_instalador(user),
        "activo": activo,
        "historial": historial,
        "ordenes_instalacion": ordenes_instalacion,
        "ordenes_mantenimiento": ordenes_mantenimiento,
        "ordenes_baja": ordenes_baja,
        "ordenes_traspaso": ordenes_traspaso,
        "total_movimientos": total_movimientos,
        "total_mantenimientos": total_mantenimientos,
        "total_ordenes": total_ordenes,
        "ultima_actividad": ultima_actividad,
    }
    return render(request, "core/activos/detalle.html", context)


@login_required
def activo_crear(request):
    user = request.user

    if not es_admin(user):
        return redirect("dashboard")

    if request.method == "POST":
        form = ActivoForm(request.POST)
        if form.is_valid():
            activo = form.save()
            messages.success(request, f"Activo {activo.placa} creado correctamente.")
            return redirect("activo_detalle", activo_id=activo.id)
        messages.error(request, "No se pudo crear el activo. Revisa los campos.")
    else:
        form = ActivoForm()

    context = {
        "titulo_dashboard": "Nuevo activo",
        "es_admin": es_admin(user),
        "es_instalador": es_instalador(user),
        "form": form,
        "modo_edicion": False,
    }
    return render(request, "core/activos/form.html", context)


@login_required
def activo_editar(request, activo_id):
    user = request.user

    if not es_admin(user):
        return redirect("dashboard")

    activo = get_object_or_404(Activo, pk=activo_id)

    if request.method == "POST":
        form = ActivoForm(request.POST, instance=activo)
        if form.is_valid():
            activo = form.save()
            messages.success(request, f"Activo {activo.placa} actualizado correctamente.")
            return redirect("activo_detalle", activo_id=activo.id)
        messages.error(request, "No se pudo actualizar el activo. Revisa los campos.")
    else:
        form = ActivoForm(instance=activo)

    context = {
        "titulo_dashboard": f"Editar activo {activo.placa}",
        "es_admin": es_admin(user),
        "es_instalador": es_instalador(user),
        "form": form,
        "activo": activo,
        "modo_edicion": True,
    }
    return render(request, "core/activos/form.html", context)

@login_required
def activo_crear(request):
    usuario = request.user
    perfil = getattr(usuario, "perfil", None)
    rol = getattr(perfil, "rol", None)

    es_admin = usuario.is_superuser or rol == "ADMINISTRADOR"

    if not es_admin:
        return HttpResponseForbidden("No tienes permisos para crear activos.")

    if request.method == "POST":
        form = ActivoForm(request.POST)
        if form.is_valid():
            activo = form.save(commit=False)
            activo.estatus = Activo.ESTATUS_DISPONIBLE
            activo.save()

            LogAuditoria.objects.create(
                usuario=request.user,
                accion=LogAuditoria.ACCION_CREACION,
                entidad="Activo",
                entidad_id=activo.pk,
                referencia=activo.placa,
                detalle=(
                    f"Se creó el activo {activo.placa} "
                    f"con número de serie {activo.numero_serie} "
                    f"en la ubicación inicial {activo.ubicacion.nombre}."
                ),
                valor_nuevo={
                    "requisicion": activo.requisicion,
                    "placa": activo.placa,
                    "numero_serie": activo.numero_serie,
                    "tipo": activo.tipo,
                    "marca": activo.marca,
                    "modelo": activo.modelo,
                    "estatus": activo.estatus,
                    "ubicacion": str(activo.ubicacion),
                },
            )

            messages.success(request, "Activo creado correctamente.")
            return redirect("activos_lista")
        else:
            messages.error(request, "Corrige los errores del formulario.")
    else:
        form = ActivoForm()

    return render(request, "core/activos/activo_form.html", {
        "form": form,
        "titulo": "Crear activo",
        "subtitulo": "Alta de nuevo activo tecnológico",
    })

@login_required
def activo_editar(request, activo_id):
    usuario = request.user
    perfil = getattr(usuario, "perfil", None)
    rol = getattr(perfil, "rol", None)

    es_admin = usuario.is_superuser or rol == "ADMINISTRADOR"

    if not es_admin:
        return HttpResponseForbidden("No tienes permisos para editar activos.")

    activo = get_object_or_404(Activo, pk=activo_id)

    valores_anteriores = {
        "requisicion": activo.requisicion,
        "placa": activo.placa,
        "numero_serie": activo.numero_serie,
        "tipo": activo.tipo,
        "marca": activo.marca,
        "modelo": activo.modelo,
        "estatus": activo.estatus,
        "ubicacion": str(activo.ubicacion) if activo.ubicacion else None,
        "observaciones": activo.observaciones,
    }

    if request.method == "POST":
        form = ActivoForm(request.POST, instance=activo)
        if form.is_valid():
            activo_actualizado = form.save()

            valores_nuevos = {
                "requisicion": activo_actualizado.requisicion,
                "placa": activo_actualizado.placa,
                "numero_serie": activo_actualizado.numero_serie,
                "tipo": activo_actualizado.tipo,
                "marca": activo_actualizado.marca,
                "modelo": activo_actualizado.modelo,
                "estatus": activo_actualizado.estatus,
                "ubicacion": str(activo_actualizado.ubicacion) if activo_actualizado.ubicacion else None,
                "observaciones": activo_actualizado.observaciones,
            }

            hubo_cambios = valores_anteriores != valores_nuevos

            if hubo_cambios:
                LogAuditoria.objects.create(
                    usuario=request.user,
                    accion=LogAuditoria.ACCION_EDICION,
                    entidad="Activo",
                    entidad_id=activo_actualizado.pk,
                    referencia=activo_actualizado.placa,
                    detalle=f"Se editó el activo {activo_actualizado.placa}.",
                    valor_anterior=valores_anteriores,
                    valor_nuevo=valores_nuevos,
                )

            messages.success(request, "Activo actualizado correctamente.")
            return redirect("activo_detalle", activo_id=activo_actualizado.pk)
        else:
            messages.error(request, "Corrige los errores del formulario.")
    else:
        form = ActivoForm(instance=activo)

    return render(request, "core/activos/activo_editar.html", {
        "form": form,
        "activo": activo,
        "titulo": "Editar activo",
        "subtitulo": f"Actualiza la información del activo {activo.placa}",
    })
#############################
@login_required
@require_POST
def activo_dar_baja(request, activo_id):
    user = request.user

    if not (user.is_superuser or es_admin(user)):
        return HttpResponseForbidden("No tienes permisos para dar de baja activos.")

    activo = get_object_or_404(Activo.objects.select_related("ubicacion"), pk=activo_id)

    if activo.estatus == Activo.ESTATUS_BAJA:
        messages.warning(request, f"El activo {activo.placa} ya se encuentra dado de baja.")
        return redirect("activo_detalle", activo_id=activo.id)

    # Validaciones defensivas para no romper órdenes/procesos activos
    tiene_instalacion_activa = DetalleOrdenInstalacion.objects.filter(
        activo=activo,
        orden_instalacion__estatus__in=[
            OrdenTrabajoInstalacion.ESTATUS_ASIGNADA,
            OrdenTrabajoInstalacion.ESTATUS_EN_PROCESO,
        ]
    ).exists()

    tiene_mantenimiento_activo = OrdenTrabajoMantenimiento.objects.filter(
        activo=activo,
        estatus__in=[
            OrdenTrabajoMantenimiento.ESTATUS_ASIGNADA,
            OrdenTrabajoMantenimiento.ESTATUS_EN_REVISION,
            OrdenTrabajoMantenimiento.ESTATUS_EN_MANTENIMIENTO,
        ]
    ).exists()

    tiene_baja_activa = DetalleOrdenTrabajoBaja.objects.filter(
        activo=activo,
        orden_baja__estatus__in=[
            OrdenTrabajoBaja.ESTATUS_CREADA,
            OrdenTrabajoBaja.ESTATUS_ASIGNADA,
            OrdenTrabajoBaja.ESTATUS_RECOGIDA,
            OrdenTrabajoBaja.ESTATUS_RECIBIDA_EN_CENTRAL,
        ]
    ).exists()

    tiene_traspaso_activo = DetalleOrdenTrabajoTraspaso.objects.filter(
        activo=activo,
        orden_traspaso__estatus__in=[
            OrdenTrabajoTraspaso.ESTATUS_CREADA,
            OrdenTrabajoTraspaso.ESTATUS_ASIGNADA,
            OrdenTrabajoTraspaso.ESTATUS_EN_TRANSITO,
        ]
    ).exists()

    if (
        tiene_instalacion_activa
        or tiene_mantenimiento_activo
        or tiene_baja_activa
        or tiene_traspaso_activo
    ):
        messages.error(
            request,
            (
                f"No se puede dar de baja el activo {activo.placa} porque "
                "tiene una orden o proceso activo relacionado."
            )
        )
        return redirect("activo_detalle", activo_id=activo.id)

    estatus_anterior = activo.estatus
    ubicacion_anterior = str(activo.ubicacion) if activo.ubicacion else None

    activo.estatus = Activo.ESTATUS_BAJA
    activo.save(update_fields=["estatus"])

    LogAuditoria.objects.create(
        usuario=request.user,
        accion=LogAuditoria.ACCION_CAMBIO_ESTATUS,
        entidad="Activo",
        entidad_id=activo.pk,
        referencia=activo.placa,
        detalle=(
            f"El activo {activo.placa} fue dado de baja desde el frontend. "
            f"Estatus anterior: {estatus_anterior}. "
            f"Ubicación actual conservada: {ubicacion_anterior}."
        ),
        valor_anterior={
            "estatus": estatus_anterior,
            "ubicacion": ubicacion_anterior,
        },
        valor_nuevo={
            "estatus": activo.estatus,
            "ubicacion": ubicacion_anterior,
        },
        observaciones="Baja lógica ejecutada desde la vista de detalle del activo.",
    )

    messages.success(request, f"El activo {activo.placa} fue dado de baja correctamente.")
    return redirect("activo_detalle", activo_id=activo.id)

######
# ==============================
# TIENDAS
# ==============================

@login_required
def tiendas_lista(request):
    user = request.user

    if not es_admin(user):
        return redirect("dashboard")

    q = request.GET.get("q", "").strip()
    plaza = request.GET.get("plaza", "").strip()
    estatus = request.GET.get("estatus", "").strip()

    tiendas = Tienda.objects.all().order_by("nombre")

    if q:
        tiendas = tiendas.filter(
            Q(nombre__icontains=q) |
            Q(codigo_cr__icontains=q)
        )

    if plaza:
        tiendas = tiendas.filter(plaza__icontains=plaza)

    if estatus:
        tiendas = tiendas.filter(estatus=estatus)

    context = {
        "titulo_dashboard": "Tiendas",
        "tiendas": tiendas,
        "q": q,
        "plaza": plaza,
        "estatus": estatus,
        "estatus_choices": Tienda.ESTATUS_CHOICES,
        "total": tiendas.count(),
        "es_admin": es_admin(user),
        "es_instalador": es_instalador(user),
    }

    return render(request, "core/tiendas/lista.html", context)


@login_required
def tienda_detalle(request, tienda_id):
    user = request.user

    if not es_admin(user):
        return redirect("dashboard")

    tienda = get_object_or_404(Tienda, pk=tienda_id)

    activos = Activo.objects.filter(ubicacion=tienda).order_by("placa")

    historial = LogAuditoria.objects.filter(
        entidad="Tienda",
        entidad_id=tienda.id
    ).order_by("-fecha_evento")

    context = {
        "tienda": tienda,
        "activos": activos,
        "historial": historial,
        "es_admin": es_admin(user),
        "es_instalador": es_instalador(user),
    }

    return render(request, "core/tiendas/detalle.html", context)


@login_required
def tienda_crear(request):
    if not es_admin(request.user):
        return HttpResponseForbidden()

    if request.method == "POST":
        form = TiendaForm(request.POST)
        if form.is_valid():
            tienda = form.save()

            LogAuditoria.objects.create(
                usuario=request.user,
                accion=LogAuditoria.ACCION_CREACION,
                entidad="Tienda",
                entidad_id=tienda.pk,
                referencia=tienda.codigo_cr,
                detalle=f"Se creó la tienda {tienda.nombre} ({tienda.codigo_cr}).",
                valor_nuevo={
                    "nombre": tienda.nombre,
                    "codigo_cr": tienda.codigo_cr,
                    "plaza": tienda.plaza,
                    "estatus": tienda.estatus,
                }
            )

            messages.success(request, "Tienda creada correctamente.")
            return redirect("tiendas_lista")

    else:
        form = TiendaForm()

    return render(request, "core/tiendas/form.html", {
        "form": form,
        "titulo_dashboard": "Nueva tienda",
        "modo_edicion": False,
        "es_admin": es_admin(request.user),
        "es_instalador": es_instalador(request.user),
    })


@login_required
def tienda_editar(request, tienda_id):
    if not es_admin(request.user):
        return HttpResponseForbidden()

    tienda = get_object_or_404(Tienda, pk=tienda_id)

    valores_anteriores = {
        "nombre": tienda.nombre,
        "codigo_cr": tienda.codigo_cr,
        "plaza": tienda.plaza,
        "estatus": tienda.estatus,
    }

    if request.method == "POST":
        form = TiendaForm(request.POST, instance=tienda)
        form.fields["codigo_cr"].disabled = True

        if form.is_valid():
            tienda = form.save()

            valores_nuevos = {
                "nombre": tienda.nombre,
                "codigo_cr": tienda.codigo_cr,
                "plaza": tienda.plaza,
                "estatus": tienda.estatus,
            }

            if valores_anteriores != valores_nuevos:
                LogAuditoria.objects.create(
                    usuario=request.user,
                    accion=LogAuditoria.ACCION_EDICION,
                    entidad="Tienda",
                    entidad_id=tienda.pk,
                    referencia=tienda.codigo_cr,
                    detalle=f"Se editó la tienda {tienda.nombre}.",
                    valor_anterior=valores_anteriores,
                    valor_nuevo=valores_nuevos,
                )

            messages.success(request, "Tienda actualizada.")
            return redirect("tienda_detalle", tienda_id=tienda.id)

    else:
        form = TiendaForm(instance=tienda)
        form.fields["codigo_cr"].disabled = True

    return render(request, "core/tiendas/form.html", {
        "form": form,
        "tienda": tienda,
        "titulo_dashboard": "Editar tienda",
        "modo_edicion": True,
        "es_admin": es_admin(request.user),
        "es_instalador": es_instalador(request.user),
    })

@login_required
@require_POST
def tienda_cambiar_estatus(request, tienda_id):
    user = request.user

    if not es_admin(user):
        return HttpResponseForbidden("No tienes permisos para cambiar el estatus de tiendas.")

    tienda = get_object_or_404(Tienda, pk=tienda_id)

    estatus_anterior = tienda.estatus

    if tienda.estatus == Tienda.ESTATUS_ACTIVA:
        tiene_activos = Activo.objects.filter(ubicacion=tienda).exists()

        if tiene_activos:
            messages.error(
                request,
                f"No se puede desactivar la tienda {tienda.nombre} porque tiene activos asignados."
            )
            return redirect("tienda_detalle", tienda_id=tienda.id)

        tienda.estatus = Tienda.ESTATUS_INACTIVA
        accion = LogAuditoria.ACCION_CAMBIO_ESTATUS
        detalle = f"La tienda {tienda.nombre} ({tienda.codigo_cr}) fue marcada como INACTIVA."
        mensaje = "Tienda desactivada correctamente."
    else:
        tienda.estatus = Tienda.ESTATUS_ACTIVA
        accion = LogAuditoria.ACCION_CAMBIO_ESTATUS
        detalle = f"La tienda {tienda.nombre} ({tienda.codigo_cr}) fue reactivada."
        mensaje = "Tienda activada correctamente."

    tienda.save(update_fields=["estatus"])

    LogAuditoria.objects.create(
        usuario=request.user,
        accion=accion,
        entidad="Tienda",
        entidad_id=tienda.pk,
        referencia=tienda.codigo_cr,
        detalle=detalle,
        valor_anterior={
            "estatus": estatus_anterior,
        },
        valor_nuevo={
            "estatus": tienda.estatus,
        },
        observaciones="Cambio de estatus realizado desde el frontend de tiendas.",
    )

    messages.success(request, mensaje)
    return redirect("tienda_detalle", tienda_id=tienda.id)
###
def _aplicar_filtros_auditoria(request, queryset):
    q = request.GET.get("q", "").strip()
    username = request.GET.get("username", "").strip()
    rol = request.GET.get("rol", "").strip()
    accion = request.GET.get("accion", "").strip()
    entidad = request.GET.get("entidad", "").strip()
    referencia = request.GET.get("referencia", "").strip()
    fecha_desde = request.GET.get("fecha_desde", "").strip()
    fecha_hasta = request.GET.get("fecha_hasta", "").strip()
    solo_hoy = request.GET.get("hoy", "").strip()
    recientes = request.GET.get("recientes", "").strip()
    solo_mias = request.GET.get("mias", "").strip()

    logs = queryset

    if q:
        logs = logs.filter(
            Q(detalle__icontains=q) |
            Q(username__icontains=q) |
            Q(rol__icontains=q) |
            Q(entidad__icontains=q) |
            Q(referencia__icontains=q) |
            Q(observaciones__icontains=q)
        )

    if username:
        logs = logs.filter(username__icontains=username)

    if rol:
        logs = logs.filter(rol=rol)

    if accion:
        logs = logs.filter(accion=accion)

    if entidad:
        logs = logs.filter(entidad__iexact=entidad)

    if referencia:
        logs = logs.filter(referencia__icontains=referencia)

    if fecha_desde:
        logs = logs.filter(fecha_evento__date__gte=fecha_desde)

    if fecha_hasta:
        logs = logs.filter(fecha_evento__date__lte=fecha_hasta)

    if solo_hoy == "1":
        logs = logs.filter(fecha_evento__date=timezone.localdate())

    if recientes == "1":
        limite = timezone.now() - timedelta(days=7)
        logs = logs.filter(fecha_evento__gte=limite)

    if solo_mias == "1":
        logs = logs.filter(usuario=request.user)

    return logs


def _obtener_metricas_auditoria(logs):
    hoy = timezone.localdate()
    limite_reciente = timezone.now() - timedelta(days=7)

    total_movimientos = logs.count()
    movimientos_hoy = logs.filter(fecha_evento__date=hoy).count()

    usuarios_activos_recientes = (
        logs.filter(fecha_evento__gte=limite_reciente)
        .exclude(username__isnull=True)
        .exclude(username__exact="")
        .values("username")
        .distinct()
        .count()
    )

    entidad_top = (
        logs.values("entidad")
        .annotate(total=Count("id"))
        .order_by("-total", "entidad")
        .first()
    )

    ultima_accion_relevante = logs.first()

    return {
        "total_movimientos": total_movimientos,
        "movimientos_hoy": movimientos_hoy,
        "usuarios_activos_recientes": usuarios_activos_recientes,
        "entidad_top": entidad_top,
        "ultima_accion_relevante": ultima_accion_relevante,
    }


def _obtener_datos_graficas_auditoria(logs):
    top_acciones = list(
        logs.values("accion")
        .annotate(total=Count("id"))
        .order_by("-total", "accion")[:8]
    )

    acciones_labels = []
    acciones_data = []
    for item in top_acciones:
        acciones_labels.append(item["accion"])
        acciones_data.append(item["total"])

    top_entidades = list(
        logs.values("entidad")
        .annotate(total=Count("id"))
        .order_by("-total", "entidad")[:8]
    )

    entidades_labels = []
    entidades_data = []
    for item in top_entidades:
        entidades_labels.append(item["entidad"])
        entidades_data.append(item["total"])

    dias = OrderedDict()
    hoy = timezone.localdate()

    for offset in range(6, -1, -1):
        fecha = hoy - timedelta(days=offset)
        dias[fecha.isoformat()] = 0

    conteo_por_dia = (
        logs.filter(fecha_evento__date__gte=hoy - timedelta(days=6))
        .values("fecha_evento__date")
        .annotate(total=Count("id"))
        .order_by("fecha_evento__date")
    )

    for item in conteo_por_dia:
        clave = item["fecha_evento__date"].isoformat()
        if clave in dias:
            dias[clave] = item["total"]

    dias_labels = list(dias.keys())
    dias_data = list(dias.values())

    return {
        "grafica_acciones_labels": acciones_labels,
        "grafica_acciones_data": acciones_data,
        "grafica_entidades_labels": entidades_labels,
        "grafica_entidades_data": entidades_data,
        "grafica_dias_labels": dias_labels,
        "grafica_dias_data": dias_data,
    }
###
@login_required
def auditoria_lista(request):
    user = request.user

    if not es_admin(user):
        return redirect("dashboard")

    base_logs = LogAuditoria.objects.select_related("usuario").all().order_by("-fecha_evento")
    logs_filtrados = _aplicar_filtros_auditoria(request, base_logs)

    metricas = _obtener_metricas_auditoria(logs_filtrados)
    graficas = _obtener_datos_graficas_auditoria(logs_filtrados)

    roles_disponibles = (
        LogAuditoria.objects.exclude(rol__isnull=True)
        .exclude(rol__exact="")
        .values_list("rol", flat=True)
        .distinct()
        .order_by("rol")
    )

    entidades_disponibles = (
        LogAuditoria.objects.exclude(entidad__isnull=True)
        .exclude(entidad__exact="")
        .values_list("entidad", flat=True)
        .distinct()
        .order_by("entidad")
    )

    context = {
        "titulo_dashboard": "Auditoría",
        "es_admin": es_admin(user),
        "es_instalador": es_instalador(user),

        "logs": logs_filtrados[:300],

        "q": request.GET.get("q", "").strip(),
        "username": request.GET.get("username", "").strip(),
        "rol": request.GET.get("rol", "").strip(),
        "accion": request.GET.get("accion", "").strip(),
        "entidad": request.GET.get("entidad", "").strip(),
        "referencia": request.GET.get("referencia", "").strip(),
        "fecha_desde": request.GET.get("fecha_desde", "").strip(),
        "fecha_hasta": request.GET.get("fecha_hasta", "").strip(),
        "solo_hoy": request.GET.get("hoy", "").strip(),
        "recientes": request.GET.get("recientes", "").strip(),
        "solo_mias": request.GET.get("mias", "").strip(),

        "roles_disponibles": roles_disponibles,
        "entidades_disponibles": entidades_disponibles,
        "acciones_disponibles": LogAuditoria.ACCION_CHOICES,
        "filtros_querystring": request.GET.urlencode(),
    }

    context.update(metricas)
    context.update(graficas)

    return render(request, "core/auditoria/lista.html", context)

@login_required
def auditoria_detalle(request, log_id):
    user = request.user

    if not es_admin(user):
        return redirect("dashboard")

    log = get_object_or_404(
        LogAuditoria.objects.select_related("usuario"),
        pk=log_id
    )

    context = {
        "titulo_dashboard": f"Auditoría #{log.id}",
        "es_admin": es_admin(user),
        "es_instalador": es_instalador(user),
        "log": log,
    }

    return render(request, "core/auditoria/detalle.html", context)

@login_required
def auditoria_exportar_excel(request):
    user = request.user

    if not es_admin(user):
        return redirect("dashboard")

    try:
        from openpyxl import Workbook
    except ImportError:
        messages.error(request, "No está instalado openpyxl. Instálalo para exportar a Excel.")
        return redirect("auditoria_lista")

    base_logs = LogAuditoria.objects.select_related("usuario").all().order_by("-fecha_evento")
    logs = _aplicar_filtros_auditoria(request, base_logs)

    wb = Workbook()
    ws = wb.active
    ws.title = "Auditoria"

    encabezados = [
        "Fecha y hora",
        "Usuario",
        "Rol",
        "Accion",
        "Entidad",
        "Entidad ID",
        "Referencia",
        "Detalle",
        "Valor anterior",
        "Valor nuevo",
        "IP origen",
        "Observaciones",
    ]

    ws.append(encabezados)

    for log in logs:
        ws.append([
            log.fecha_evento.strftime("%Y-%m-%d %H:%M:%S") if log.fecha_evento else "",
            log.username or "",
            log.rol or "",
            log.accion or "",
            log.entidad or "",
            log.entidad_id or "",
            log.referencia or "",
            log.detalle or "",
            str(log.valor_anterior) if log.valor_anterior else "",
            str(log.valor_nuevo) if log.valor_nuevo else "",
            log.ip_origen or "",
            log.observaciones or "",
        ])

    for column_cells in ws.columns:
        max_length = 0
        column_letter = column_cells[0].column_letter
        for cell in column_cells:
            cell_value = str(cell.value) if cell.value is not None else ""
            if len(cell_value) > max_length:
                max_length = len(cell_value)
        ws.column_dimensions[column_letter].width = min(max_length + 2, 45)

    response = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    response["Content-Disposition"] = 'attachment; filename="auditoria.xlsx"'
    wb.save(response)

    return response

def _orden_instalacion_audit_payload(orden):
    return {
        "folio": orden.folio,
        "estatus": orden.estatus,
        "prioridad": orden.prioridad,
        "descripcion": orden.descripcion,
        "usuario_creador": orden.usuario_creador.username if orden.usuario_creador else None,
        "usuario_instalador": orden.usuario_instalador.username if orden.usuario_instalador else None,
        "tienda_origen": str(orden.tienda_origen) if orden.tienda_origen else None,
        "tienda_destino": str(orden.tienda_destino) if orden.tienda_destino else None,
        "fecha_programada_instalacion": (
            orden.fecha_programada_instalacion.isoformat()
            if orden.fecha_programada_instalacion else None
        ),
        "comentarios": orden.comentarios,
    }


def _registrar_log_orden_instalacion(usuario, accion, orden, detalle, valor_anterior=None, valor_nuevo=None, observaciones=""):
    LogAuditoria.objects.create(
        usuario=usuario,
        accion=accion,
        entidad="OrdenTrabajoInstalacion",
        entidad_id=orden.pk,
        referencia=orden.folio,
        detalle=detalle,
        valor_anterior=valor_anterior,
        valor_nuevo=valor_nuevo,
        observaciones=observaciones or None,
    )


def _registrar_log_detalle_instalacion(usuario, accion, orden, activo, detalle_texto):
    LogAuditoria.objects.create(
        usuario=usuario,
        accion=accion,
        entidad="DetalleOrdenInstalacion",
        entidad_id=orden.pk,
        referencia=f"{orden.folio} - {activo.placa}",
        detalle=detalle_texto,
        valor_nuevo={
            "orden": orden.folio,
            "activo": activo.placa,
        },
    )
##
def _puede_ver_orden_mantenimiento(usuario, orden):
    if usuario.is_superuser or es_admin(usuario):
        return True

    if es_instalador(usuario):
        if orden is None:
            return True
        return orden.tecnico_asignado_id == usuario.id

    return False


def _puede_editar_orden_mantenimiento(usuario, orden):
    if usuario.is_superuser or es_admin(usuario):
        return True

    if es_instalador(usuario):
        if orden is None:
            return True
        return orden.tecnico_asignado_id == usuario.id

    return False


def _puede_crear_orden_mantenimiento(usuario):
    return usuario.is_superuser or es_admin(usuario)


def _orden_mantenimiento_audit_payload(orden):
    return {
        "folio": orden.folio,
        "estatus": orden.estatus,
        "tipo_mantenimiento": orden.tipo_mantenimiento,
        "activo": orden.activo.placa if orden.activo else None,
        "tecnico_asignado": orden.tecnico_asignado.username if orden.tecnico_asignado else None,
        "usuario_creador": orden.usuario_creador.username if orden.usuario_creador else None,
        "motivo_falla": orden.motivo_falla,
        "diagnostico": orden.diagnostico,
        "trabajo_realizado": orden.trabajo_realizado,
        "resultado": orden.resultado,
        "fecha_programada": orden.fecha_programada.isoformat() if orden.fecha_programada else None,
        "fecha_inicio": orden.fecha_inicio.isoformat() if orden.fecha_inicio else None,
        "fecha_fin": orden.fecha_fin.isoformat() if orden.fecha_fin else None,
        "observaciones": orden.observaciones,
    }


def _registrar_log_orden_mantenimiento(
    usuario,
    accion,
    orden,
    detalle,
    valor_anterior=None,
    valor_nuevo=None,
    observaciones="",
):
    LogAuditoria.objects.create(
        usuario=usuario,
        accion=accion,
        entidad="OrdenTrabajoMantenimiento",
        entidad_id=orden.pk,
        referencia=orden.folio,
        detalle=detalle,
        valor_anterior=valor_anterior,
        valor_nuevo=valor_nuevo,
        observaciones=observaciones or None,
    )
##

@login_required
def ordenes_instalacion_lista(request):
    user = request.user

    if not (es_admin(user) or es_instalador(user)):
        return redirect("dashboard")

    q = request.GET.get("q", "").strip()
    folio = request.GET.get("folio", "").strip()
    estatus = request.GET.get("estatus", "").strip()
    prioridad = request.GET.get("prioridad", "").strip()
    usuario_instalador = request.GET.get("usuario_instalador", "").strip()
    tienda_origen = request.GET.get("tienda_origen", "").strip()
    tienda_destino = request.GET.get("tienda_destino", "").strip()
    fecha_desde = request.GET.get("fecha_desde", "").strip()
    fecha_hasta = request.GET.get("fecha_hasta", "").strip()
    solo_activas = request.GET.get("activas", "").strip()
    solo_completadas = request.GET.get("completadas", "").strip()
    solo_canceladas = request.GET.get("canceladas", "").strip()
    solo_mias = request.GET.get("mias", "").strip()

    ordenes = OrdenTrabajoInstalacion.objects.select_related(
        "usuario_creador",
        "usuario_instalador",
        "tienda_origen",
        "tienda_destino",
    ).annotate(
        total_activos=Count("detalles", distinct=True)
    ).order_by("-fecha_creacion")

    if es_instalador(user):
        ordenes = ordenes.filter(usuario_instalador=user)

    if q:
        ordenes = ordenes.filter(
            Q(folio__icontains=q)
            | Q(descripcion__icontains=q)
            | Q(comentarios__icontains=q)
            | Q(usuario_creador__username__icontains=q)
            | Q(usuario_instalador__username__icontains=q)
            | Q(tienda_origen__nombre__icontains=q)
            | Q(tienda_origen__codigo_cr__icontains=q)
            | Q(tienda_destino__nombre__icontains=q)
            | Q(tienda_destino__codigo_cr__icontains=q)
        )

    if folio:
        ordenes = ordenes.filter(folio__icontains=folio)

    if estatus:
        ordenes = ordenes.filter(estatus=estatus)

    if prioridad:
        ordenes = ordenes.filter(prioridad=prioridad)

    if usuario_instalador and es_admin(user):
        ordenes = ordenes.filter(usuario_instalador_id=usuario_instalador)

    if tienda_origen:
        ordenes = ordenes.filter(tienda_origen_id=tienda_origen)

    if tienda_destino:
        ordenes = ordenes.filter(tienda_destino_id=tienda_destino)

    if fecha_desde:
        ordenes = ordenes.filter(fecha_programada_instalacion__gte=fecha_desde)

    if fecha_hasta:
        ordenes = ordenes.filter(fecha_programada_instalacion__lte=fecha_hasta)

    if solo_activas == "1":
        ordenes = ordenes.filter(
            estatus__in=[
                OrdenTrabajoInstalacion.ESTATUS_ASIGNADA,
                OrdenTrabajoInstalacion.ESTATUS_EN_PROCESO,
            ]
        )

    if solo_completadas == "1":
        ordenes = ordenes.filter(estatus=OrdenTrabajoInstalacion.ESTATUS_COMPLETADA)

    if solo_canceladas == "1":
        ordenes = ordenes.filter(estatus=OrdenTrabajoInstalacion.ESTATUS_CANCELADA)

    if solo_mias == "1":
        ordenes = ordenes.filter(usuario_instalador=user)

    base_kpi = OrdenTrabajoInstalacion.objects.all()
    if es_instalador(user):
        base_kpi = base_kpi.filter(usuario_instalador=user)

    total_activas = base_kpi.filter(
        estatus__in=[
            OrdenTrabajoInstalacion.ESTATUS_ASIGNADA,
            OrdenTrabajoInstalacion.ESTATUS_EN_PROCESO,
        ]
    ).count()

    total_completadas = base_kpi.filter(
        estatus=OrdenTrabajoInstalacion.ESTATUS_COMPLETADA
    ).count()

    total_canceladas = base_kpi.filter(
        estatus=OrdenTrabajoInstalacion.ESTATUS_CANCELADA
    ).count()

    context = {
        "titulo_dashboard": "Órdenes de instalación",
        "es_admin": es_admin(user),
        "es_instalador": es_instalador(user),
        "ordenes": ordenes,
        "total": ordenes.count(),
        "total_activas": total_activas,
        "total_completadas": total_completadas,
        "total_canceladas": total_canceladas,
        "q": q,
        "folio": folio,
        "estatus": estatus,
        "prioridad": prioridad,
        "usuario_instalador": usuario_instalador,
        "tienda_origen": tienda_origen,
        "tienda_destino": tienda_destino,
        "fecha_desde": fecha_desde,
        "fecha_hasta": fecha_hasta,
        "solo_activas": solo_activas,
        "solo_completadas": solo_completadas,
        "solo_canceladas": solo_canceladas,
        "solo_mias": solo_mias,
        "estatus_choices": OrdenTrabajoInstalacion.ESTATUS_CHOICES,
        "prioridad_choices": OrdenTrabajoInstalacion.PRIORIDAD_CHOICES,
        "tiendas": Tienda.objects.all().order_by("nombre"),
        "instaladores": User.objects.filter(
            perfil__rol=PerfilUsuario.ROL_INSTALADOR
        ).order_by("username"),
    }
    return render(request, "core/ordenes_instalacion/lista.html", context)

@login_required
def orden_instalacion_detalle(request, orden_id):
    user = request.user

    orden = get_object_or_404(
        OrdenTrabajoInstalacion.objects.select_related(
            "usuario_creador",
            "usuario_instalador",
            "tienda_origen",
            "tienda_destino",
        ),
        pk=orden_id
    )

    if not puede_ver_orden(user, orden):
        return redirect("dashboard")

    detalles = orden.detalles.select_related("activo", "activo__ubicacion").order_by("activo__placa")

    historial = LogAuditoria.objects.filter(
        Q(entidad="OrdenTrabajoInstalacion", entidad_id=orden.id)
        | Q(referencia=orden.folio)
        | Q(referencia__icontains=orden.folio)
    ).order_by("-fecha_evento")

    total_activos = detalles.count()
    activos_disponibles = detalles.filter(activo__estatus=Activo.ESTATUS_DISPONIBLE).count()
    activos_asignados = detalles.filter(activo__estatus=Activo.ESTATUS_ASIGNADO).count()
    ultima_actividad = historial.first()

    context = {
        "titulo_dashboard": f"Orden {orden.folio}",
        "es_admin": es_admin(user),
        "es_instalador": es_instalador(user),
        "orden": orden,
        "detalles": detalles,
        "historial": historial,
        "total_activos": total_activos,
        "activos_disponibles": activos_disponibles,
        "activos_asignados": activos_asignados,
        "ultima_actividad": ultima_actividad,
        "puede_editar": puede_editar_orden(user, orden),
    }
    return render(request, "core/ordenes_instalacion/detalle.html", context)


@login_required
def orden_instalacion_crear(request):
    user = request.user

    if not puede_crear_orden(user):
        return redirect("dashboard")

    if request.method == "POST":
        form = OrdenTrabajoInstalacionForm(request.POST, request_user=user)
        if form.is_valid():
            activos = list(form.cleaned_data.get("activos", []))

            orden = form.save(commit=False)
            orden.usuario_creador = user
            orden.save()

            for activo in activos:
                detalle = DetalleOrdenInstalacion(
                    orden_instalacion=orden,
                    activo=activo
                )
                detalle.save()

                _registrar_log_detalle_instalacion(
                    user,
                    LogAuditoria.ACCION_AGREGAR_DETALLE,
                    orden,
                    activo,
                    f"Se agregó el activo {activo.placa} a la orden de instalación {orden.folio}."
                )

            _registrar_log_orden_instalacion(
                user,
                LogAuditoria.ACCION_CREACION,
                orden,
                f"Se creó la orden de instalación {orden.folio}.",
                valor_nuevo=_orden_instalacion_audit_payload(orden),
                observaciones="Creación desde frontend de órdenes de instalación."
            )

            messages.success(request, f"Orden {orden.folio} creada correctamente.")
            return redirect("orden_instalacion_detalle", orden_id=orden.id)

        messages.error(request, "No se pudo crear la orden. Revisa los campos.")
    else:
        form = OrdenTrabajoInstalacionForm(request_user=user)

    context = {
        "titulo_dashboard": "Nueva orden de instalación",
        "es_admin": es_admin(user),
        "es_instalador": es_instalador(user),
        "form": form,
        "modo_edicion": False,
        "orden": None,
    }
    return render(request, "core/ordenes_instalacion/form.html", context)


@login_required
def orden_instalacion_editar(request, orden_id):
    user = request.user

    orden = get_object_or_404(
        OrdenTrabajoInstalacion.objects.select_related(
            "usuario_creador",
            "usuario_instalador",
            "tienda_origen",
            "tienda_destino",
        ),
        pk=orden_id
    )

    if not puede_editar_orden(user, orden):
        return redirect("dashboard")

    valor_anterior = _orden_instalacion_audit_payload(orden)
    activos_anteriores = list(orden.detalles.values_list("activo_id", flat=True))

    if request.method == "POST":
        form = OrdenTrabajoInstalacionForm(request.POST, instance=orden, request_user=user)
        if form.is_valid():
            activos_nuevos = list(form.cleaned_data.get("activos", []))

            orden = form.save()

            activos_nuevos_ids = [activo.id for activo in activos_nuevos]

            ids_agregar = set(activos_nuevos_ids) - set(activos_anteriores)
            ids_quitar = set(activos_anteriores) - set(activos_nuevos_ids)

            if ids_quitar:
                detalles_quitar = DetalleOrdenInstalacion.objects.filter(
                    orden_instalacion=orden,
                    activo_id__in=ids_quitar
                ).select_related("activo")

                for detalle in detalles_quitar:
                    activo = detalle.activo
                    detalle.delete()
                    LogAuditoria.objects.create(
                        usuario=user,
                        accion=LogAuditoria.ACCION_ELIMINAR_DETALLE,
                        entidad="DetalleOrdenInstalacion",
                        entidad_id=orden.pk,
                        referencia=f"{orden.folio} - {activo.placa}",
                        detalle=f"Se quitó el activo {activo.placa} de la orden de instalación {orden.folio}.",
                    )

            if ids_agregar:
                activos_agregar = Activo.objects.filter(id__in=ids_agregar)
                for activo in activos_agregar:
                    detalle = DetalleOrdenInstalacion(
                        orden_instalacion=orden,
                        activo=activo
                    )
                    detalle.save()

                    _registrar_log_detalle_instalacion(
                        user,
                        LogAuditoria.ACCION_AGREGAR_DETALLE,
                        orden,
                        activo,
                        f"Se agregó el activo {activo.placa} a la orden de instalación {orden.folio}."
                    )

            valor_nuevo = _orden_instalacion_audit_payload(orden)

            accion = LogAuditoria.ACCION_EDICION
            if valor_anterior.get("estatus") != valor_nuevo.get("estatus"):
                accion = LogAuditoria.ACCION_CAMBIO_ESTATUS

            _registrar_log_orden_instalacion(
                user,
                accion,
                orden,
                f"Se actualizó la orden de instalación {orden.folio}.",
                valor_anterior=valor_anterior,
                valor_nuevo=valor_nuevo,
                observaciones="Edición desde frontend de órdenes de instalación."
            )

            messages.success(request, f"Orden {orden.folio} actualizada correctamente.")
            return redirect("orden_instalacion_detalle", orden_id=orden.id)

        messages.error(request, "No se pudo actualizar la orden. Revisa los campos.")
    else:
        form = OrdenTrabajoInstalacionForm(instance=orden, request_user=user)

    context = {
        "titulo_dashboard": f"Editar orden {orden.folio}",
        "es_admin": es_admin(user),
        "es_instalador": es_instalador(user),
        "form": form,
        "modo_edicion": True,
        "orden": orden,
    }
    return render(request, "core/ordenes_instalacion/form.html", context)

@login_required
def ordenes_mantenimiento_lista(request):
    user = request.user

    if not (es_admin(user) or es_instalador(user) or user.is_superuser):
        return redirect("dashboard")

    q = request.GET.get("q", "").strip()
    folio = request.GET.get("folio", "").strip()
    estatus = request.GET.get("estatus", "").strip()
    tipo_mantenimiento = request.GET.get("tipo_mantenimiento", "").strip()
    tecnico_asignado = request.GET.get("tecnico_asignado", "").strip()
    activo = request.GET.get("activo", "").strip()
    tienda = request.GET.get("tienda", "").strip()
    fecha_desde = request.GET.get("fecha_desde", "").strip()
    fecha_hasta = request.GET.get("fecha_hasta", "").strip()
    solo_activas = request.GET.get("activas", "").strip()
    solo_completadas = request.GET.get("completadas", "").strip()
    solo_canceladas = request.GET.get("canceladas", "").strip()
    solo_mias = request.GET.get("mias", "").strip()

    ordenes = OrdenTrabajoMantenimiento.objects.select_related(
        "usuario_creador",
        "tecnico_asignado",
        "activo",
        "activo__ubicacion",
    ).order_by("-fecha_creacion")

    if es_instalador(user):
        ordenes = ordenes.filter(tecnico_asignado=user)

    if q:
        ordenes = ordenes.filter(
            Q(folio__icontains=q)
            | Q(motivo_falla__icontains=q)
            | Q(diagnostico__icontains=q)
            | Q(trabajo_realizado__icontains=q)
            | Q(observaciones__icontains=q)
            | Q(usuario_creador__username__icontains=q)
            | Q(tecnico_asignado__username__icontains=q)
            | Q(activo__placa__icontains=q)
            | Q(activo__numero_serie__icontains=q)
            | Q(activo__marca__icontains=q)
            | Q(activo__modelo__icontains=q)
            | Q(activo__ubicacion__nombre__icontains=q)
            | Q(activo__ubicacion__codigo_cr__icontains=q)
        )

    if folio:
        ordenes = ordenes.filter(folio__icontains=folio)

    if estatus:
        ordenes = ordenes.filter(estatus=estatus)

    if tipo_mantenimiento:
        ordenes = ordenes.filter(tipo_mantenimiento=tipo_mantenimiento)

    if tecnico_asignado and (es_admin(user) or user.is_superuser):
        ordenes = ordenes.filter(tecnico_asignado_id=tecnico_asignado)

    if activo:
        ordenes = ordenes.filter(activo_id=activo)

    if tienda:
        ordenes = ordenes.filter(activo__ubicacion_id=tienda)

    if fecha_desde:
        ordenes = ordenes.filter(fecha_programada__gte=fecha_desde)

    if fecha_hasta:
        ordenes = ordenes.filter(fecha_programada__lte=fecha_hasta)

    if solo_activas == "1":
        ordenes = ordenes.filter(
            estatus__in=[
                OrdenTrabajoMantenimiento.ESTATUS_ASIGNADA,
                OrdenTrabajoMantenimiento.ESTATUS_EN_REVISION,
                OrdenTrabajoMantenimiento.ESTATUS_EN_MANTENIMIENTO,
            ]
        )

    if solo_completadas == "1":
        ordenes = ordenes.filter(
            estatus=OrdenTrabajoMantenimiento.ESTATUS_COMPLETADA
        )

    if solo_canceladas == "1" and hasattr(OrdenTrabajoMantenimiento, "ESTATUS_CANCELADA"):
        ordenes = ordenes.filter(
            estatus=OrdenTrabajoMantenimiento.ESTATUS_CANCELADA
        )

    if solo_mias == "1":
        ordenes = ordenes.filter(tecnico_asignado=user)

    base_kpi = OrdenTrabajoMantenimiento.objects.all()
    if es_instalador(user):
        base_kpi = base_kpi.filter(tecnico_asignado=user)

    total_activas = base_kpi.filter(
        estatus__in=[
            OrdenTrabajoMantenimiento.ESTATUS_ASIGNADA,
            OrdenTrabajoMantenimiento.ESTATUS_EN_REVISION,
            OrdenTrabajoMantenimiento.ESTATUS_EN_MANTENIMIENTO,
        ]
    ).count()

    total_completadas = base_kpi.filter(
        estatus=OrdenTrabajoMantenimiento.ESTATUS_COMPLETADA
    ).count()

    total_canceladas = 0
    if hasattr(OrdenTrabajoMantenimiento, "ESTATUS_CANCELADA"):
        total_canceladas = base_kpi.filter(
            estatus=OrdenTrabajoMantenimiento.ESTATUS_CANCELADA
        ).count()

    pendientes_resultado = 0
    if hasattr(OrdenTrabajoMantenimiento, "RESULTADO_PENDIENTE"):
        pendientes_resultado = base_kpi.filter(
            resultado=OrdenTrabajoMantenimiento.RESULTADO_PENDIENTE
        ).count()

    context = {
        "titulo_dashboard": "Órdenes de mantenimiento",
        "es_admin": es_admin(user) or user.is_superuser,
        "es_instalador": es_instalador(user),
        "ordenes": ordenes,
        "total": ordenes.count(),
        "total_activas": total_activas,
        "total_completadas": total_completadas,
        "total_canceladas": total_canceladas,
        "pendientes_resultado": pendientes_resultado,
        "q": q,
        "folio": folio,
        "estatus": estatus,
        "tipo_mantenimiento": tipo_mantenimiento,
        "tecnico_asignado": tecnico_asignado,
        "activo": activo,
        "tienda": tienda,
        "fecha_desde": fecha_desde,
        "fecha_hasta": fecha_hasta,
        "solo_activas": solo_activas,
        "solo_completadas": solo_completadas,
        "solo_canceladas": solo_canceladas,
        "solo_mias": solo_mias,
        "estatus_choices": getattr(OrdenTrabajoMantenimiento, "ESTATUS_CHOICES", []),
        "tipo_mantenimiento_choices": getattr(OrdenTrabajoMantenimiento, "TIPO_MANTENIMIENTO_CHOICES", []),
        "resultado_choices": getattr(OrdenTrabajoMantenimiento, "RESULTADO_CHOICES", []),
        "tecnicos": User.objects.filter(
            perfil__rol=PerfilUsuario.ROL_INSTALADOR
        ).order_by("username"),
        "activos": Activo.objects.select_related("ubicacion").order_by("placa"),
        "tiendas": Tienda.objects.all().order_by("nombre"),
    }

    return render(request, "core/ordenes_mantenimiento/lista.html", context)


@login_required
def orden_mantenimiento_detalle(request, orden_id):
    user = request.user

    orden = get_object_or_404(
        OrdenTrabajoMantenimiento.objects.select_related(
            "usuario_creador",
            "tecnico_asignado",
            "activo",
            "activo__ubicacion",
        ),
        pk=orden_id
    )

    if not _puede_ver_orden_mantenimiento(user, orden):
        return redirect("dashboard")

    historial = LogAuditoria.objects.filter(
        Q(entidad="OrdenTrabajoMantenimiento", entidad_id=orden.id)
        | Q(referencia=orden.folio)
        | Q(referencia__icontains=orden.folio)
        | Q(entidad="Activo", entidad_id=orden.activo_id)
    ).order_by("-fecha_evento")

    ultima_actividad = historial.first()

    context = {
        "titulo_dashboard": f"Orden {orden.folio}",
        "es_admin": es_admin(user) or user.is_superuser,
        "es_instalador": es_instalador(user),
        "orden": orden,
        "activo": orden.activo,
        "historial": historial,
        "ultima_actividad": ultima_actividad,
        "puede_editar": _puede_editar_orden_mantenimiento(user, orden),
    }

    return render(request, "core/ordenes_mantenimiento/detalle.html", context)


@login_required
def orden_mantenimiento_crear(request):
    user = request.user

    if not _puede_crear_orden_mantenimiento(user):
        return redirect("dashboard")

    if request.method == "POST":
        form = OrdenTrabajoMantenimientoForm(request.POST, request_user=user)
        if form.is_valid():
            orden = form.save(commit=False)
            orden.usuario_creador = user
            orden.save()

            _registrar_log_orden_mantenimiento(
                user,
                LogAuditoria.ACCION_CREACION,
                orden,
                f"Se creó la orden de mantenimiento {orden.folio}.",
                valor_nuevo=_orden_mantenimiento_audit_payload(orden),
                observaciones="Creación desde frontend de órdenes de mantenimiento.",
            )

            messages.success(request, f"Orden {orden.folio} creada correctamente.")
            return redirect("orden_mantenimiento_detalle", orden_id=orden.id)

        messages.error(request, "No se pudo crear la orden. Revisa los campos.")
    else:
        form = OrdenTrabajoMantenimientoForm(request_user=user)

    context = {
        "titulo_dashboard": "Nueva orden de mantenimiento",
        "es_admin": es_admin(user) or user.is_superuser,
        "es_instalador": es_instalador(user),
        "form": form,
        "modo_edicion": False,
        "orden": None,
    }

    return render(request, "core/ordenes_mantenimiento/form.html", context)


@login_required
def orden_mantenimiento_editar(request, orden_id):
    user = request.user

    orden = get_object_or_404(
        OrdenTrabajoMantenimiento.objects.select_related(
            "usuario_creador",
            "tecnico_asignado",
            "activo",
            "activo__ubicacion",
        ),
        pk=orden_id
    )

    if not _puede_editar_orden_mantenimiento(user, orden):
        return redirect("dashboard")

    valor_anterior = _orden_mantenimiento_audit_payload(orden)

    if request.method == "POST":
        form = OrdenTrabajoMantenimientoForm(
            request.POST,
            instance=orden,
            request_user=user,
        )
        if form.is_valid():
            orden = form.save()
            valor_nuevo = _orden_mantenimiento_audit_payload(orden)

            accion = LogAuditoria.ACCION_EDICION
            if valor_anterior.get("estatus") != valor_nuevo.get("estatus"):
                accion = LogAuditoria.ACCION_CAMBIO_ESTATUS

            _registrar_log_orden_mantenimiento(
                user,
                accion,
                orden,
                f"Se actualizó la orden de mantenimiento {orden.folio}.",
                valor_anterior=valor_anterior,
                valor_nuevo=valor_nuevo,
                observaciones="Edición desde frontend de órdenes de mantenimiento.",
            )

            messages.success(request, f"Orden {orden.folio} actualizada correctamente.")
            return redirect("orden_mantenimiento_detalle", orden_id=orden.id)

        messages.error(request, "No se pudo actualizar la orden. Revisa los campos.")
    else:
        form = OrdenTrabajoMantenimientoForm(instance=orden, request_user=user)

    context = {
        "titulo_dashboard": f"Editar orden {orden.folio}",
        "es_admin": es_admin(user) or user.is_superuser,
        "es_instalador": es_instalador(user),
        "form": form,
        "modo_edicion": True,
        "orden": orden,
    }

    return render(request, "core/ordenes_mantenimiento/form.html", context)

# ============================================================
# ÓRDENES DE BAJA
# ============================================================

def _puede_ver_orden_baja(usuario, orden):
    if usuario.is_superuser or es_admin(usuario):
        return True

    if es_instalador(usuario):
        if orden is None:
            return True
        return orden.tecnico_asignado_id == usuario.id

    return False


def _puede_editar_orden_baja(usuario, orden):
    if usuario.is_superuser or es_admin(usuario):
        return True

    if es_instalador(usuario):
        if orden is None:
            return True
        return orden.tecnico_asignado_id == usuario.id

    return False


def _puede_crear_orden_baja(usuario):
    return usuario.is_superuser or es_admin(usuario)


def _orden_baja_audit_payload(orden):
    return {
        "folio": orden.folio,
        "estatus": orden.estatus,
        "motivo_baja": orden.motivo_baja,
        "motivo_detalle": orden.motivo_detalle,
        "usuario_creador": orden.usuario_creador.username if orden.usuario_creador else None,
        "tecnico_asignado": orden.tecnico_asignado.username if orden.tecnico_asignado else None,
        "tienda_central": str(orden.tienda_central) if orden.tienda_central else None,
        "fecha_programada_recoleccion": (
            orden.fecha_programada_recoleccion.isoformat()
            if orden.fecha_programada_recoleccion else None
        ),
        "fecha_recogida": (
            orden.fecha_recogida.isoformat()
            if orden.fecha_recogida else None
        ),
        "fecha_recibida_central": (
            orden.fecha_recibida_central.isoformat()
            if orden.fecha_recibida_central else None
        ),
        "fecha_completada": (
            orden.fecha_completada.isoformat()
            if orden.fecha_completada else None
        ),
        "observaciones": orden.observaciones,
    }


def _registrar_log_orden_baja(
    usuario,
    accion,
    orden,
    detalle,
    valor_anterior=None,
    valor_nuevo=None,
    observaciones="",
):
    LogAuditoria.objects.create(
        usuario=usuario,
        accion=accion,
        entidad="OrdenTrabajoBaja",
        entidad_id=orden.pk,
        referencia=orden.folio,
        detalle=detalle,
        valor_anterior=valor_anterior,
        valor_nuevo=valor_nuevo,
        observaciones=observaciones or None,
    )


def _registrar_log_detalle_baja(usuario, accion, orden, activo, detalle_texto):
    LogAuditoria.objects.create(
        usuario=usuario,
        accion=accion,
        entidad="DetalleOrdenTrabajoBaja",
        entidad_id=orden.pk,
        referencia=f"{orden.folio} - {activo.placa}",
        detalle=detalle_texto,
        valor_nuevo={
            "orden": orden.folio,
            "activo": activo.placa,
        },
    )


@login_required
def ordenes_baja_lista(request):
    user = request.user

    if not (es_admin(user) or es_instalador(user) or user.is_superuser):
        return redirect("dashboard")

    q = request.GET.get("q", "").strip()
    folio = request.GET.get("folio", "").strip()
    estatus = request.GET.get("estatus", "").strip()
    motivo_baja = request.GET.get("motivo_baja", "").strip()
    tecnico_asignado = request.GET.get("tecnico_asignado", "").strip()
    activo = request.GET.get("activo", "").strip()
    tienda = request.GET.get("tienda", "").strip()
    fecha_desde = request.GET.get("fecha_desde", "").strip()
    fecha_hasta = request.GET.get("fecha_hasta", "").strip()
    solo_activas = request.GET.get("activas", "").strip()
    solo_completadas = request.GET.get("completadas", "").strip()
    solo_canceladas = request.GET.get("canceladas", "").strip()
    solo_mias = request.GET.get("mias", "").strip()

    ordenes = OrdenTrabajoBaja.objects.select_related(
        "usuario_creador",
        "tecnico_asignado",
        "tienda_central",
    ).prefetch_related(
        "detalles_baja",
        "detalles_baja__activo",
    ).annotate(
        total_activos=Count("detalles_baja", distinct=True)
    ).order_by("-fecha_creacion")

    if es_instalador(user):
        ordenes = ordenes.filter(tecnico_asignado=user)

    if q:
        ordenes = ordenes.filter(
            Q(folio__icontains=q)
            | Q(motivo_detalle__icontains=q)
            | Q(observaciones__icontains=q)
            | Q(usuario_creador__username__icontains=q)
            | Q(tecnico_asignado__username__icontains=q)
            | Q(tienda_central__nombre__icontains=q)
            | Q(detalles_baja__activo__placa__icontains=q)
            | Q(detalles_baja__activo__numero_serie__icontains=q)
        )

    if folio:
        ordenes = ordenes.filter(folio__icontains=folio)

    if estatus:
        ordenes = ordenes.filter(estatus=estatus)

    if motivo_baja:
        ordenes = ordenes.filter(motivo_baja=motivo_baja)

    if tecnico_asignado:
        ordenes = ordenes.filter(tecnico_asignado_id=tecnico_asignado)

    if activo:
        ordenes = ordenes.filter(
            Q(detalles_baja__activo__placa__icontains=activo)
            | Q(detalles_baja__activo__numero_serie__icontains=activo)
        )

    if tienda:
        ordenes = ordenes.filter(tienda_central_id=tienda)

    if fecha_desde:
        ordenes = ordenes.filter(fecha_creacion__date__gte=fecha_desde)

    if fecha_hasta:
        ordenes = ordenes.filter(fecha_creacion__date__lte=fecha_hasta)

    if solo_activas:
        ordenes = ordenes.filter(
            estatus__in=[
                OrdenTrabajoBaja.ESTATUS_CREADA,
                OrdenTrabajoBaja.ESTATUS_ASIGNADA,
                OrdenTrabajoBaja.ESTATUS_RECOGIDA,
                OrdenTrabajoBaja.ESTATUS_RECIBIDA_EN_CENTRAL,
            ]
        )

    if solo_completadas:
        ordenes = ordenes.filter(estatus=OrdenTrabajoBaja.ESTATUS_COMPLETADA)

    if solo_canceladas:
        ordenes = ordenes.filter(estatus=OrdenTrabajoBaja.ESTATUS_CANCELADA)

    if solo_mias and es_instalador(user):
        ordenes = ordenes.filter(tecnico_asignado=user)

    ordenes = list(ordenes.distinct())

    for orden in ordenes:
        primer_detalle = orden.detalles_baja.first()
        orden.primer_activo_resumen = primer_detalle.activo if primer_detalle else None

    base_kpis = OrdenTrabajoBaja.objects.all()
    if es_instalador(user):
        base_kpis = base_kpis.filter(tecnico_asignado=user)

    context = {
        "titulo_dashboard": "Órdenes de baja",
        "es_admin": es_admin(user) or user.is_superuser,
        "es_instalador": es_instalador(user),
        "ordenes": ordenes,
        "total_ordenes": base_kpis.count(),
        "ordenes_activas": base_kpis.filter(
            estatus__in=[
                OrdenTrabajoBaja.ESTATUS_CREADA,
                OrdenTrabajoBaja.ESTATUS_ASIGNADA,
                OrdenTrabajoBaja.ESTATUS_RECOGIDA,
                OrdenTrabajoBaja.ESTATUS_RECIBIDA_EN_CENTRAL,
            ]
        ).count(),
        "ordenes_completadas": base_kpis.filter(
            estatus=OrdenTrabajoBaja.ESTATUS_COMPLETADA
        ).count(),
        "ordenes_canceladas": base_kpis.filter(
            estatus=OrdenTrabajoBaja.ESTATUS_CANCELADA
        ).count(),
        "tecnicos": User.objects.filter(
            perfil__rol=PerfilUsuario.ROL_INSTALADOR
        ).order_by("username").distinct(),
        "tiendas": Tienda.objects.all().order_by("nombre"),
        "estatus_choices": OrdenTrabajoBaja.ESTATUS_CHOICES,
        "motivo_choices": OrdenTrabajoBaja.MOTIVO_CHOICES,
    }

    return render(request, "core/ordenes_baja/lista.html", context)


@login_required
def orden_baja_detalle(request, orden_id):
    user = request.user

    orden = get_object_or_404(
        OrdenTrabajoBaja.objects.select_related(
            "usuario_creador",
            "tecnico_asignado",
            "tienda_central",
        ),
        pk=orden_id
    )

    if not _puede_ver_orden_baja(user, orden):
        return redirect("dashboard")

    detalles = orden.detalles_baja.select_related(
        "activo",
        "activo__ubicacion",
    ).order_by("activo__placa")

    historial = LogAuditoria.objects.filter(
        Q(entidad="OrdenTrabajoBaja", entidad_id=orden.id)
        | Q(referencia=orden.folio)
        | Q(referencia__icontains=orden.folio)
        | Q(entidad="DetalleOrdenTrabajoBaja", entidad_id=orden.id)
        | Q(entidad="Activo", entidad_id__in=detalles.values_list("activo_id", flat=True))
    ).order_by("-fecha_evento")

    total_activos = detalles.count()
    activos_baja = detalles.filter(activo__estatus=Activo.ESTATUS_BAJA).count()
    activos_asignados = detalles.filter(activo__estatus=Activo.ESTATUS_ASIGNADO).count()
    activos_disponibles = detalles.filter(activo__estatus=Activo.ESTATUS_DISPONIBLE).count()
    ultima_actividad = historial.first()

    context = {
        "titulo_dashboard": f"Orden {orden.folio}",
        "es_admin": es_admin(user) or user.is_superuser,
        "es_instalador": es_instalador(user),
        "orden": orden,
        "detalles": detalles,
        "historial": historial,
        "total_activos": total_activos,
        "activos_baja": activos_baja,
        "activos_asignados": activos_asignados,
        "activos_disponibles": activos_disponibles,
        "ultima_actividad": ultima_actividad,
        "puede_editar": _puede_editar_orden_baja(user, orden),
    }

    return render(request, "core/ordenes_baja/detalle.html", context)


@login_required
def orden_baja_crear(request):
    user = request.user

    if not _puede_crear_orden_baja(user):
        return redirect("dashboard")

    if request.method == "POST":
        form = OrdenTrabajoBajaForm(request.POST, request_user=user)

        if form.is_valid():
            try:
                with transaction.atomic():
                    activos = list(form.cleaned_data.get("activos", []))

                    orden = form.save(commit=False)
                    orden.usuario_creador = user
                    orden.save()

                    for activo in activos:
                        detalle = DetalleOrdenTrabajoBaja(
                            orden_baja=orden,
                            activo=activo,
                        )
                        detalle.save()

                        _registrar_log_detalle_baja(
                            user,
                            LogAuditoria.ACCION_AGREGAR_DETALLE,
                            orden,
                            activo,
                            f"Se agregó el activo {activo.placa} a la orden de baja {orden.folio}."
                        )

                    _registrar_log_orden_baja(
                        user,
                        LogAuditoria.ACCION_CREACION,
                        orden,
                        f"Se creó la orden de baja {orden.folio}.",
                        valor_nuevo=_orden_baja_audit_payload(orden),
                        observaciones="Creación desde frontend de órdenes de baja.",
                    )

                messages.success(request, f"Orden {orden.folio} creada correctamente.")
                return redirect("orden_baja_detalle", orden_id=orden.id)

            except ValidationError as e:
                if hasattr(e, "message_dict"):
                    if "activo" in e.message_dict:
                        for error in e.message_dict["activo"]:
                            form.add_error("activos", error)
                    else:
                        for campo, errores in e.message_dict.items():
                            for error in errores:
                                if campo in form.fields:
                                    form.add_error(campo, error)
                                else:
                                    form.add_error(None, error)
                else:
                    for error in e.messages:
                        form.add_error(None, error)

                messages.error(request, "No se pudo crear la orden. Revisa los activos seleccionados.")

        else:
            messages.error(request, "No se pudo crear la orden. Revisa los campos.")
    else:
        form = OrdenTrabajoBajaForm(request_user=user)

    context = {
        "titulo_dashboard": "Nueva orden de baja",
        "es_admin": es_admin(user) or user.is_superuser,
        "es_instalador": es_instalador(user),
        "form": form,
        "modo_edicion": False,
        "orden": None,
    }

    return render(request, "core/ordenes_baja/form.html", context)


@login_required
def orden_baja_editar(request, orden_id):
    user = request.user

    orden = get_object_or_404(
        OrdenTrabajoBaja.objects.select_related(
            "usuario_creador",
            "tecnico_asignado",
            "tienda_central",
        ),
        pk=orden_id
    )

    if not _puede_editar_orden_baja(user, orden):
        return redirect("dashboard")

    valor_anterior = _orden_baja_audit_payload(orden)
    activos_anteriores = list(orden.detalles_baja.values_list("activo_id", flat=True))

    if request.method == "POST":
        form = OrdenTrabajoBajaForm(
            request.POST,
            instance=orden,
            request_user=user,
        )

        if form.is_valid():
            try:
                with transaction.atomic():
                    activos_nuevos = list(form.cleaned_data.get("activos", []))

                    orden = form.save()

                    activos_nuevos_ids = [activo.id for activo in activos_nuevos]

                    ids_agregar = set(activos_nuevos_ids) - set(activos_anteriores)
                    ids_quitar = set(activos_anteriores) - set(activos_nuevos_ids)

                    if ids_quitar:
                        detalles_quitar = DetalleOrdenTrabajoBaja.objects.filter(
                            orden_baja=orden,
                            activo_id__in=ids_quitar
                        ).select_related("activo")

                        for detalle in detalles_quitar:
                            activo = detalle.activo
                            detalle.delete()

                            LogAuditoria.objects.create(
                                usuario=user,
                                accion=LogAuditoria.ACCION_ELIMINAR_DETALLE,
                                entidad="DetalleOrdenTrabajoBaja",
                                entidad_id=orden.pk,
                                referencia=f"{orden.folio} - {activo.placa}",
                                detalle=f"Se quitó el activo {activo.placa} de la orden de baja {orden.folio}.",
                            )

                    if ids_agregar:
                        activos_agregar = Activo.objects.filter(id__in=ids_agregar)

                        for activo in activos_agregar:
                            detalle = DetalleOrdenTrabajoBaja(
                                orden_baja=orden,
                                activo=activo
                            )
                            detalle.save()

                            _registrar_log_detalle_baja(
                                user,
                                LogAuditoria.ACCION_AGREGAR_DETALLE,
                                orden,
                                activo,
                                f"Se agregó el activo {activo.placa} a la orden de baja {orden.folio}."
                            )

                    valor_nuevo = _orden_baja_audit_payload(orden)

                    accion = LogAuditoria.ACCION_EDICION
                    if valor_anterior.get("estatus") != valor_nuevo.get("estatus"):
                        accion = LogAuditoria.ACCION_CAMBIO_ESTATUS

                    _registrar_log_orden_baja(
                        user,
                        accion,
                        orden,
                        f"Se actualizó la orden de baja {orden.folio}.",
                        valor_anterior=valor_anterior,
                        valor_nuevo=valor_nuevo,
                        observaciones="Edición desde frontend de órdenes de baja.",
                    )

                messages.success(request, f"Orden {orden.folio} actualizada correctamente.")
                return redirect("orden_baja_detalle", orden_id=orden.id)

            except ValidationError as e:
                if hasattr(e, "message_dict"):
                    if "activo" in e.message_dict:
                        for error in e.message_dict["activo"]:
                            form.add_error("activos", error)
                    else:
                        for campo, errores in e.message_dict.items():
                            for error in errores:
                                if campo in form.fields:
                                    form.add_error(campo, error)
                                else:
                                    form.add_error(None, error)
                else:
                    for error in e.messages:
                        form.add_error(None, error)

                messages.error(request, "No se pudo actualizar la orden. Revisa los activos seleccionados.")

        else:
            messages.error(request, "No se pudo actualizar la orden. Revisa los campos.")
    else:
        form = OrdenTrabajoBajaForm(instance=orden, request_user=user)

    context = {
        "titulo_dashboard": f"Editar orden {orden.folio}",
        "es_admin": es_admin(user) or user.is_superuser,
        "es_instalador": es_instalador(user),
        "form": form,
        "modo_edicion": True,
        "orden": orden,
    }

    return render(request, "core/ordenes_baja/form.html", context)

def _orden_traspaso_audit_payload(orden):
    return {
        "folio": orden.folio,
        "estatus": orden.estatus,
        "usuario_creador": orden.usuario_creador.username if orden.usuario_creador else None,
        "tecnico_asignado": orden.tecnico_asignado.username if orden.tecnico_asignado else None,
        "tienda_origen": orden.tienda_origen.nombre if orden.tienda_origen else None,
        "tienda_destino": orden.tienda_destino.nombre if orden.tienda_destino else None,
        "fecha_programada_traspaso": (
            orden.fecha_programada_traspaso.isoformat()
            if orden.fecha_programada_traspaso else None
        ),
        "fecha_salida": orden.fecha_salida.isoformat() if orden.fecha_salida else None,
        "fecha_recepcion": orden.fecha_recepcion.isoformat() if orden.fecha_recepcion else None,
        "fecha_completada": orden.fecha_completada.isoformat() if orden.fecha_completada else None,
        "observaciones": orden.observaciones,
    }


def _registrar_log_orden_traspaso(
    usuario,
    accion,
    orden,
    detalle,
    valor_anterior=None,
    valor_nuevo=None,
    observaciones="",
):
    LogAuditoria.objects.create(
        usuario=usuario,
        accion=accion,
        entidad="OrdenTrabajoTraspaso",
        entidad_id=orden.pk,
        referencia=orden.folio,
        detalle=detalle,
        valor_anterior=valor_anterior,
        valor_nuevo=valor_nuevo,
        observaciones=observaciones or None,
    )


def _registrar_log_detalle_traspaso(usuario, accion, orden, activo, detalle_texto):
    LogAuditoria.objects.create(
        usuario=usuario,
        accion=accion,
        entidad="DetalleOrdenTrabajoTraspaso",
        entidad_id=orden.pk,
        referencia=f"{orden.folio} - {activo.placa}",
        detalle=detalle_texto,
        valor_nuevo={
            "orden": orden.folio,
            "activo": activo.placa,
        },
    )


@login_required
def ordenes_traspaso_lista(request):
    user = request.user

    if not (es_admin(user) or es_instalador(user)):
        return redirect("dashboard")

    q = request.GET.get("q", "").strip()
    folio = request.GET.get("folio", "").strip()
    estatus = request.GET.get("estatus", "").strip()
    tecnico_asignado = request.GET.get("tecnico_asignado", "").strip()
    activo = request.GET.get("activo", "").strip()
    tienda_origen = request.GET.get("tienda_origen", "").strip()
    tienda_destino = request.GET.get("tienda_destino", "").strip()
    fecha_desde = request.GET.get("fecha_desde", "").strip()
    fecha_hasta = request.GET.get("fecha_hasta", "").strip()
    solo_activas = request.GET.get("activas", "").strip()
    solo_completadas = request.GET.get("completadas", "").strip()
    solo_canceladas = request.GET.get("canceladas", "").strip()
    solo_mias = request.GET.get("mias", "").strip()

    ordenes = OrdenTrabajoTraspaso.objects.select_related(
        "usuario_creador",
        "tecnico_asignado",
        "tienda_origen",
        "tienda_destino",
    ).annotate(
        total_activos=Count("detalles_traspaso", distinct=True)
    ).order_by("-fecha_creacion")

    if es_instalador(user):
        ordenes = ordenes.filter(tecnico_asignado=user)

    if q:
        ordenes = ordenes.filter(
            Q(folio__icontains=q) |
            Q(observaciones__icontains=q) |
            Q(usuario_creador__username__icontains=q) |
            Q(tecnico_asignado__username__icontains=q) |
            Q(tienda_origen__nombre__icontains=q) |
            Q(tienda_origen__codigo_cr__icontains=q) |
            Q(tienda_destino__nombre__icontains=q) |
            Q(tienda_destino__codigo_cr__icontains=q) |
            Q(detalles_traspaso__activo__placa__icontains=q) |
            Q(detalles_traspaso__activo__numero_serie__icontains=q)
        )

    if folio:
        ordenes = ordenes.filter(folio__icontains=folio)

    if estatus:
        ordenes = ordenes.filter(estatus=estatus)

    if tecnico_asignado and es_admin(user):
        ordenes = ordenes.filter(tecnico_asignado_id=tecnico_asignado)

    if activo:
        ordenes = ordenes.filter(
            Q(detalles_traspaso__activo__placa__icontains=activo) |
            Q(detalles_traspaso__activo__numero_serie__icontains=activo)
        )

    if tienda_origen:
        ordenes = ordenes.filter(tienda_origen_id=tienda_origen)

    if tienda_destino:
        ordenes = ordenes.filter(tienda_destino_id=tienda_destino)

    if fecha_desde:
        ordenes = ordenes.filter(fecha_programada_traspaso__gte=fecha_desde)

    if fecha_hasta:
        ordenes = ordenes.filter(fecha_programada_traspaso__lte=fecha_hasta)

    if solo_activas == "1":
        ordenes = ordenes.filter(
            estatus__in=[
                OrdenTrabajoTraspaso.ESTATUS_CREADA,
                OrdenTrabajoTraspaso.ESTATUS_ASIGNADA,
                OrdenTrabajoTraspaso.ESTATUS_EN_TRANSITO,
            ]
        )

    if solo_completadas == "1":
        ordenes = ordenes.filter(estatus=OrdenTrabajoTraspaso.ESTATUS_COMPLETADA)

    if solo_canceladas == "1":
        ordenes = ordenes.filter(estatus=OrdenTrabajoTraspaso.ESTATUS_CANCELADA)

    if solo_mias == "1":
        ordenes = ordenes.filter(tecnico_asignado=user)

    ordenes = ordenes.distinct()

    for orden in ordenes:
        primer_detalle = orden.detalles_traspaso.select_related("activo").first()
        orden.primer_activo_resumen = primer_detalle.activo if primer_detalle else None

    base_kpi = OrdenTrabajoTraspaso.objects.all()
    if es_instalador(user):
        base_kpi = base_kpi.filter(tecnico_asignado=user)

    context = {
        "titulo_dashboard": "Órdenes de traspaso",
        "es_admin": es_admin(user),
        "es_instalador": es_instalador(user),
        "ordenes": ordenes,
        "total": ordenes.count(),
        "total_activas": base_kpi.filter(
            estatus__in=[
                OrdenTrabajoTraspaso.ESTATUS_CREADA,
                OrdenTrabajoTraspaso.ESTATUS_ASIGNADA,
                OrdenTrabajoTraspaso.ESTATUS_EN_TRANSITO,
            ]
        ).count(),
        "total_completadas": base_kpi.filter(
            estatus=OrdenTrabajoTraspaso.ESTATUS_COMPLETADA
        ).count(),
        "total_canceladas": base_kpi.filter(
            estatus=OrdenTrabajoTraspaso.ESTATUS_CANCELADA
        ).count(),
        "estatus_choices": OrdenTrabajoTraspaso.ESTATUS_CHOICES,
        "tiendas": Tienda.objects.all().order_by("nombre"),
        "tecnicos": User.objects.filter(
            perfil__rol=PerfilUsuario.ROL_INSTALADOR
        ).order_by("username").distinct(),
    }

    return render(request, "core/ordenes_traspaso/lista.html", context)


@login_required
def orden_traspaso_detalle(request, orden_id):
    user = request.user

    orden = get_object_or_404(
        OrdenTrabajoTraspaso.objects.select_related(
            "usuario_creador",
            "tecnico_asignado",
            "tienda_origen",
            "tienda_destino",
        ),
        pk=orden_id
    )

    if not puede_ver_orden(user, orden):
        return redirect("dashboard")

    detalles = orden.detalles_traspaso.select_related(
        "activo",
        "activo__ubicacion",
    ).order_by("activo__placa")

    historial = LogAuditoria.objects.filter(
        Q(entidad="OrdenTrabajoTraspaso", entidad_id=orden.id) |
        Q(referencia=orden.folio) |
        Q(referencia__icontains=orden.folio) |
        Q(entidad="DetalleOrdenTrabajoTraspaso", entidad_id=orden.id) |
        Q(entidad="Activo", entidad_id__in=detalles.values_list("activo_id", flat=True))
    ).order_by("-fecha_evento")

    total_activos = detalles.count()
    activos_disponibles = detalles.filter(activo__estatus=Activo.ESTATUS_DISPONIBLE).count()
    activos_asignados = detalles.filter(activo__estatus=Activo.ESTATUS_ASIGNADO).count()
    ultima_actividad = historial.first()

    context = {
        "titulo_dashboard": f"Orden {orden.folio}",
        "es_admin": es_admin(user),
        "es_instalador": es_instalador(user),
        "orden": orden,
        "detalles": detalles,
        "historial": historial,
        "total_activos": total_activos,
        "activos_disponibles": activos_disponibles,
        "activos_asignados": activos_asignados,
        "ultima_actividad": ultima_actividad,
        "puede_editar": puede_editar_orden(user, orden),
    }

    return render(request, "core/ordenes_traspaso/detalle.html", context)


@login_required
def orden_traspaso_crear(request):
    user = request.user

    if not puede_crear_orden(user):
        return redirect("dashboard")

    if request.method == "POST":
        form = OrdenTrabajoTraspasoForm(request.POST, request_user=user)

        if form.is_valid():
            try:
                with transaction.atomic():
                    activos = list(form.cleaned_data.get("activos", []))

                    orden = form.save(commit=False)
                    orden.usuario_creador = user
                    orden.save()

                    for activo in activos:
                        detalle = DetalleOrdenTrabajoTraspaso(
                            orden_traspaso=orden,
                            activo=activo,
                        )
                        detalle.save()

                        _registrar_log_detalle_traspaso(
                            user,
                            LogAuditoria.ACCION_AGREGAR_DETALLE,
                            orden,
                            activo,
                            f"Se agregó el activo {activo.placa} a la orden de traspaso {orden.folio}."
                        )

                    _registrar_log_orden_traspaso(
                        user,
                        LogAuditoria.ACCION_CREACION_ORDEN_TRASPASO,
                        orden,
                        f"Se creó la orden de traspaso {orden.folio}.",
                        valor_nuevo=_orden_traspaso_audit_payload(orden),
                        observaciones="Creación desde frontend de órdenes de traspaso.",
                    )

                messages.success(request, f"Orden {orden.folio} creada correctamente.")
                return redirect("orden_traspaso_detalle", orden_id=orden.id)

            except ValidationError as e:
                if hasattr(e, "message_dict"):
                    if "activo" in e.message_dict:
                        for error in e.message_dict["activo"]:
                            form.add_error("activos", error)
                    else:
                        for campo, errores in e.message_dict.items():
                            for error in errores:
                                if campo in form.fields:
                                    form.add_error(campo, error)
                                else:
                                    form.add_error(None, error)
                else:
                    for error in e.messages:
                        form.add_error(None, error)

                messages.error(request, "No se pudo crear la orden. Revisa los activos seleccionados.")
        else:
            messages.error(request, "No se pudo crear la orden. Revisa los campos.")
    else:
        form = OrdenTrabajoTraspasoForm(request_user=user)

    context = {
        "titulo_dashboard": "Nueva orden de traspaso",
        "es_admin": es_admin(user),
        "es_instalador": es_instalador(user),
        "form": form,
        "modo_edicion": False,
        "orden": None,
    }

    return render(request, "core/ordenes_traspaso/form.html", context)


@login_required
def orden_traspaso_editar(request, orden_id):
    user = request.user

    orden = get_object_or_404(
        OrdenTrabajoTraspaso.objects.select_related(
            "usuario_creador",
            "tecnico_asignado",
            "tienda_origen",
            "tienda_destino",
        ),
        pk=orden_id
    )

    if not puede_editar_orden(user, orden):
        return redirect("dashboard")

    valor_anterior = _orden_traspaso_audit_payload(orden)
    activos_anteriores = list(orden.detalles_traspaso.values_list("activo_id", flat=True))

    if request.method == "POST":
        form = OrdenTrabajoTraspasoForm(
            request.POST,
            instance=orden,
            request_user=user,
        )

        if form.is_valid():
            try:
                with transaction.atomic():
                    activos_nuevos = list(form.cleaned_data.get("activos", []))

                    orden = form.save()

                    activos_nuevos_ids = [activo.id for activo in activos_nuevos]

                    ids_agregar = set(activos_nuevos_ids) - set(activos_anteriores)
                    ids_quitar = set(activos_anteriores) - set(activos_nuevos_ids)

                    if ids_quitar:
                        detalles_quitar = DetalleOrdenTrabajoTraspaso.objects.filter(
                            orden_traspaso=orden,
                            activo_id__in=ids_quitar
                        ).select_related("activo")

                        for detalle in detalles_quitar:
                            activo = detalle.activo
                            detalle.delete()

                            LogAuditoria.objects.create(
                                usuario=user,
                                accion=LogAuditoria.ACCION_ELIMINAR_DETALLE,
                                entidad="DetalleOrdenTrabajoTraspaso",
                                entidad_id=orden.pk,
                                referencia=f"{orden.folio} - {activo.placa}",
                                detalle=f"Se quitó el activo {activo.placa} de la orden de traspaso {orden.folio}.",
                            )

                    if ids_agregar:
                        activos_agregar = Activo.objects.filter(id__in=ids_agregar)

                        for activo in activos_agregar:
                            detalle = DetalleOrdenTrabajoTraspaso(
                                orden_traspaso=orden,
                                activo=activo
                            )
                            detalle.save()

                            _registrar_log_detalle_traspaso(
                                user,
                                LogAuditoria.ACCION_AGREGAR_DETALLE,
                                orden,
                                activo,
                                f"Se agregó el activo {activo.placa} a la orden de traspaso {orden.folio}."
                            )

                    valor_nuevo = _orden_traspaso_audit_payload(orden)

                    if valor_anterior != valor_nuevo or ids_agregar or ids_quitar:
                        accion_log = LogAuditoria.ACCION_EDICION
                        detalle_log = f"Se actualizó la orden de traspaso {orden.folio}."

                        if valor_anterior.get("estatus") != valor_nuevo.get("estatus"):
                            accion_log = LogAuditoria.ACCION_CAMBIO_ESTATUS_ORDEN_TRASPASO
                            detalle_log = (
                                f"La orden de traspaso {orden.folio} cambió de "
                                f"{valor_anterior.get('estatus')} a {valor_nuevo.get('estatus')}."
                            )

                        _registrar_log_orden_traspaso(
                            user,
                            accion_log,
                            orden,
                            detalle_log,
                            valor_anterior=valor_anterior,
                            valor_nuevo=valor_nuevo,
                            observaciones="Edición desde frontend de órdenes de traspaso.",
                        )

                messages.success(request, f"Orden {orden.folio} actualizada correctamente.")
                return redirect("orden_traspaso_detalle", orden_id=orden.id)

            except ValidationError as e:
                if hasattr(e, "message_dict"):
                    if "activo" in e.message_dict:
                        for error in e.message_dict["activo"]:
                            form.add_error("activos", error)
                    else:
                        for campo, errores in e.message_dict.items():
                            for error in errores:
                                if campo in form.fields:
                                    form.add_error(campo, error)
                                else:
                                    form.add_error(None, error)
                else:
                    for error in e.messages:
                        form.add_error(None, error)

                messages.error(request, "No se pudo actualizar la orden. Revisa los activos seleccionados.")
        else:
            messages.error(request, "No se pudo actualizar la orden. Revisa los campos.")
    else:
        form = OrdenTrabajoTraspasoForm(instance=orden, request_user=user)

    context = {
        "titulo_dashboard": f"Editar {orden.folio}",
        "es_admin": es_admin(user),
        "es_instalador": es_instalador(user),
        "form": form,
        "modo_edicion": True,
        "orden": orden,
    }

    return render(request, "core/ordenes_traspaso/form.html", context)
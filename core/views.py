from django import forms
from django.contrib import messages
from django.contrib.auth import authenticate, login
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.shortcuts import render, redirect, get_object_or_404
from django.http import HttpResponseForbidden
from .forms import ActivoForm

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
    Tienda,
)
from .admin_permissions import es_admin, es_instalador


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
        usuario = request.POST.get("usuario")
        password = request.POST.get("password")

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
from django.contrib import admin
from django.contrib.auth import get_user_model
#
from .models import (
    Tienda,
    Activo,
    PerfilUsuario,
    LogAuditoria,
    OrdenTrabajoInstalacion,
    DetalleOrdenInstalacion,
    OrdenTrabajoMantenimiento,
    OrdenTrabajoBaja,
    DetalleOrdenTrabajoBaja,
    OrdenTrabajoTraspaso,
    DetalleOrdenTrabajoTraspaso,
)

from .services import (
    obtener_instancia_anterior,
    determinar_accion_principal,
    registrar_evento_objeto,
    registrar_log_auditoria,
    obtener_referencia_objeto,
)
#
from .admin_permissions import (
    es_superuser,
    es_admin,
    es_instalador,
    solo_admin_modulo,
    puede_ver_orden,
    puede_editar_orden,
    puede_crear_orden,
    puede_eliminar_orden,
    puede_ver_detalle,
    puede_editar_detalle,
)

from .admin_inlines import (
    DetalleOrdenInline,
    DetalleOrdenBajaInline,
    DetalleOrdenTraspasoInline,
)

User = get_user_model()
#-------------------------------------------------------------
class AuditoriaAdminMixin:
    campos_auditar = None

    def get_campos_auditar(self, request, obj=None):
        return self.campos_auditar or []

    def save_model(self, request, obj, form, change):
        obj_anterior = None

        if change and obj.pk:
            obj_anterior = obtener_instancia_anterior(obj.__class__, obj.pk)

        super().save_model(request, obj, form, change)

        accion = determinar_accion_principal(obj_anterior, obj)

        registrar_evento_objeto(
            usuario=request.user,
            accion=accion,
            obj=obj,
            obj_anterior=obj_anterior,
            request=request,
            campos_auditar=self.get_campos_auditar(request, obj),
        )

    def delete_model(self, request, obj):
        referencia = obtener_referencia_objeto(obj)
        entidad = obj.__class__.__name__
        entidad_id = obj.pk
        detalle = f"Se eliminó el registro {entidad} ({referencia})."

        registrar_log_auditoria(
            usuario=request.user,
            accion=LogAuditoria.ACCION_ELIMINACION,
            entidad=entidad,
            entidad_id=entidad_id,
            referencia=referencia,
            detalle=detalle,
            request=request,
        )

        super().delete_model(request, obj)
####
    def save_formset(self, request, form, formset, change):
        instances = formset.save(commit=False)

        # Registrar eliminaciones primero
        for obj in formset.deleted_objects:
            referencia = obtener_referencia_objeto(obj)
            entidad = obj.__class__.__name__
            detalle = f"Se eliminó el detalle {entidad} ({referencia})."

            registrar_log_auditoria(
                usuario=request.user,
                accion=LogAuditoria.ACCION_ELIMINAR_DETALLE,
                entidad=entidad,
                entidad_id=obj.pk,
                referencia=referencia,
                detalle=detalle,
                request=request,
            )

            obj.delete()

        # Registrar altas y ediciones
        for instance in instances:
            obj_anterior = None
            accion = LogAuditoria.ACCION_AGREGAR_DETALLE

            if instance.pk:
                obj_anterior = obtener_instancia_anterior(instance.__class__, instance.pk)
                accion = LogAuditoria.ACCION_EDICION

            instance.save()

            registrar_evento_objeto(
                usuario=request.user,
                accion=accion,
                obj=instance,
                obj_anterior=obj_anterior,
                request=request,
                campos_auditar=("activo", "observaciones"),
            )

        formset.save_m2m()    


#--------------------------------------
@admin.register(LogAuditoria)
class LogAuditoriaAdmin(admin.ModelAdmin):
    list_display = (
        "fecha_evento",
        "username",
        "rol",
        "accion",
        "entidad",
        "referencia",
    )
    list_filter = (
        "accion",
        "rol",
        "entidad",
        "fecha_evento",
    )
    search_fields = (
        "username",
        "rol",
        "accion",
        "entidad",
        "referencia",
        "detalle",
    )
    readonly_fields = (
        "usuario",
        "username",
        "rol",
        "accion",
        "entidad",
        "entidad_id",
        "referencia",
        "detalle",
        "valor_anterior",
        "valor_nuevo",
        "ip_origen",
        "observaciones",
        "fecha_evento",
    )

    fieldsets = (
        ("Información general", {
            "fields": (
                "fecha_evento",
                "usuario",
                "username",
                "rol",
                "accion",
            )
        }),
        ("Entidad afectada", {
            "fields": (
                "entidad",
                "entidad_id",
                "referencia",
            )
        }),
        ("Detalle", {
            "fields": (
                "detalle",
                "valor_anterior",
                "valor_nuevo",
                "observaciones",
                "ip_origen",
            )
        }),
    )

    def has_module_permission(self, request):
        return solo_admin_modulo(request.user)

    def has_view_permission(self, request, obj=None):
        return solo_admin_modulo(request.user)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

# ==============================
# TIENDA
# ==============================
@admin.register(Tienda)
class TiendaAdmin(AuditoriaAdminMixin, admin.ModelAdmin):
    list_display = ("codigo_cr", "nombre", "plaza", "ciudad", "estado")
    search_fields = ("codigo_cr", "nombre", "plaza", "ciudad", "estado")
    list_filter = ("plaza", "estado")
    campos_auditar = ("codigo_cr", "nombre", "plaza", "ciudad", "estado")

    def has_module_permission(self, request):
        return solo_admin_modulo(request.user)

    def has_view_permission(self, request, obj=None):
        return solo_admin_modulo(request.user)

    def has_add_permission(self, request):
        return solo_admin_modulo(request.user)

    def has_change_permission(self, request, obj=None):
        return solo_admin_modulo(request.user)

    def has_delete_permission(self, request, obj=None):
        return solo_admin_modulo(request.user)


# ==============================
# ACTIVO
# ==============================
@admin.register(Activo)
class ActivoAdmin(AuditoriaAdminMixin, admin.ModelAdmin):
    list_display = ("placa", "numero_serie", "tipo", "marca", "modelo", "estatus", "ubicacion")
    search_fields = ("placa", "numero_serie", "tipo", "marca", "modelo", "ubicacion__nombre", "ubicacion__codigo_cr")
    list_filter = ("estatus", "ubicacion", "tipo", "marca")
    campos_auditar = ("placa", "numero_serie", "tipo", "marca", "modelo", "estatus", "ubicacion")

    def has_module_permission(self, request):
        return solo_admin_modulo(request.user)

    def has_view_permission(self, request, obj=None):
        return solo_admin_modulo(request.user)

    def has_add_permission(self, request):
        return solo_admin_modulo(request.user)

    def has_change_permission(self, request, obj=None):
        return solo_admin_modulo(request.user)

    def has_delete_permission(self, request, obj=None):
        return solo_admin_modulo(request.user)


# ==============================
# PERFIL USUARIO
# ==============================
@admin.register(PerfilUsuario)
class PerfilUsuarioAdmin(AuditoriaAdminMixin, admin.ModelAdmin):
    list_display = ("usuario", "rol")
    list_filter = ("rol",)
    search_fields = ("usuario__username", "usuario__first_name", "usuario__last_name")
    campos_auditar = ("usuario", "rol")

    def has_module_permission(self, request):
        return solo_admin_modulo(request.user)

    def has_view_permission(self, request, obj=None):
        return solo_admin_modulo(request.user)

    def has_add_permission(self, request):
        return solo_admin_modulo(request.user)

    def has_change_permission(self, request, obj=None):
        return solo_admin_modulo(request.user)

    def has_delete_permission(self, request, obj=None):
        return solo_admin_modulo(request.user)


# ==============================
# DETALLE ORDEN INSTALACIÓN
# ==============================
@admin.register(DetalleOrdenInstalacion)
class DetalleOrdenInstalacionAdmin(AuditoriaAdminMixin, admin.ModelAdmin):
    list_display = ("orden_instalacion", "activo")
    search_fields = ("orden_instalacion__folio", "activo__placa", "activo__numero_serie")
    autocomplete_fields = ("orden_instalacion", "activo")
    campos_auditar = ("orden_instalacion", "activo")

    def get_queryset(self, request):
        qs = super().get_queryset(request)

        if es_superuser(request.user) or es_admin(request.user):
            return qs

        if es_instalador(request.user):
            return qs.filter(orden_instalacion__usuario_instalador=request.user)

        return qs.none()

    def has_module_permission(self, request):
        return es_superuser(request.user) or es_admin(request.user) or es_instalador(request.user)

    def has_view_permission(self, request, obj=None):
        return puede_ver_detalle(request.user, obj)

    def has_change_permission(self, request, obj=None):
        return puede_editar_detalle(request.user, obj)

    def has_add_permission(self, request):
        return es_superuser(request.user) or es_admin(request.user)

    def has_delete_permission(self, request, obj=None):
        return es_superuser(request.user) or es_admin(request.user)

    def get_readonly_fields(self, request, obj=None):
        if es_superuser(request.user) or es_admin(request.user):
            return ()

        if es_instalador(request.user):
            return ("orden_instalacion", "activo")

        return ("orden_instalacion", "activo")


# ==============================
# DETALLE ORDEN BAJA
# ==============================
@admin.register(DetalleOrdenTrabajoBaja)
class DetalleOrdenTrabajoBajaAdmin(AuditoriaAdminMixin, admin.ModelAdmin):
    list_display = ("orden_baja", "activo")
    search_fields = ("orden_baja__folio", "activo__placa", "activo__numero_serie")
    autocomplete_fields = ("orden_baja", "activo")
    campos_auditar = ("orden_baja", "activo", "observaciones")

    def get_queryset(self, request):
        qs = super().get_queryset(request)

        if es_superuser(request.user) or es_admin(request.user):
            return qs

        if es_instalador(request.user):
            return qs.filter(orden_baja__tecnico_asignado=request.user)

        return qs.none()

    def has_module_permission(self, request):
        return es_superuser(request.user) or es_admin(request.user) or es_instalador(request.user)

    def has_view_permission(self, request, obj=None):
        if es_superuser(request.user) or es_admin(request.user):
            return True

        if es_instalador(request.user):
            if obj is None:
                return True
            return obj.orden_baja.tecnico_asignado_id == request.user.id

        return False

    def has_change_permission(self, request, obj=None):
        if es_superuser(request.user) or es_admin(request.user):
            return True

        if es_instalador(request.user):
            return False

        return False

    def has_add_permission(self, request):
        return es_superuser(request.user) or es_admin(request.user)

    def has_delete_permission(self, request, obj=None):
        return es_superuser(request.user) or es_admin(request.user)

    def get_readonly_fields(self, request, obj=None):
        if es_superuser(request.user) or es_admin(request.user):
            return ()

        return ("orden_baja", "activo", "observaciones")


# ==============================
# DETALLE ORDEN TRASPASO
# ==============================
@admin.register(DetalleOrdenTrabajoTraspaso)
class DetalleOrdenTrabajoTraspasoAdmin(AuditoriaAdminMixin, admin.ModelAdmin):
    list_display = ("orden_traspaso", "activo")
    search_fields = ("orden_traspaso__folio", "activo__placa", "activo__numero_serie")
    autocomplete_fields = ("orden_traspaso", "activo")
    campos_auditar = ("orden_traspaso", "activo", "observaciones")

    def get_queryset(self, request):
        qs = super().get_queryset(request)

        if es_superuser(request.user) or es_admin(request.user):
            return qs

        if es_instalador(request.user):
            return qs.filter(orden_traspaso__tecnico_asignado=request.user)

        return qs.none()

    def has_module_permission(self, request):
        return es_superuser(request.user) or es_admin(request.user) or es_instalador(request.user)

    def has_view_permission(self, request, obj=None):
        if es_superuser(request.user) or es_admin(request.user):
            return True

        if es_instalador(request.user):
            if obj is None:
                return True
            return obj.orden_traspaso.tecnico_asignado_id == request.user.id

        return False

    def has_change_permission(self, request, obj=None):
        if es_superuser(request.user) or es_admin(request.user):
            return True

        if es_instalador(request.user):
            return False

        return False

    def has_add_permission(self, request):
        return es_superuser(request.user) or es_admin(request.user)

    def has_delete_permission(self, request, obj=None):
        return es_superuser(request.user) or es_admin(request.user)

    def get_readonly_fields(self, request, obj=None):
        if es_superuser(request.user) or es_admin(request.user):
            return ()

        return ("orden_traspaso", "activo", "observaciones")


# ==============================
# ORDEN DE INSTALACIÓN
# ==============================
@admin.register(OrdenTrabajoInstalacion)
class OrdenTrabajoInstalacionAdmin(AuditoriaAdminMixin, admin.ModelAdmin):
    list_display = (
        "folio",
        "estatus",
        "prioridad",
        "usuario_creador",
        "usuario_instalador",
        "tienda_origen",
        "tienda_destino",
        "fecha_programada_instalacion",
        "fecha_creacion",
    )

    list_filter = (
        "estatus",
        "prioridad",
        "tienda_origen",
        "tienda_destino",
        "fecha_programada_instalacion",
    )

    search_fields = (
        "folio",
        "usuario_creador__username",
        "usuario_instalador__username",
        "tienda_origen__nombre",
        "tienda_origen__codigo_cr",
        "tienda_destino__nombre",
        "tienda_destino__codigo_cr",
    )

    campos_auditar = (
        "estatus",
        "prioridad",
        "usuario_instalador",
        "tienda_origen",
        "tienda_destino",
        "fecha_programada_instalacion",
        "descripcion",
        "comentarios",
    )

    inlines = [DetalleOrdenInline]
    autocomplete_fields = ("tienda_origen", "tienda_destino")

    def get_readonly_fields(self, request, obj=None):
        base = ("folio", "fecha_creacion")

        if obj:
            base = base + ("usuario_creador",)

        if es_superuser(request.user) or es_admin(request.user):
            return base

        if es_instalador(request.user):
            return base + (
                "usuario_instalador",
                "tienda_origen",
                "tienda_destino",
                "prioridad",
            )

        return base

    def get_fieldsets(self, request, obj=None):
        return (
            ("Información general", {
                "fields": (
                    "folio",
                    "estatus",
                    "prioridad",
                    "descripcion",
                )
            }),
            ("Asignación", {
                "fields": (
                    "usuario_instalador",
                ) if obj is None else (
                    "usuario_creador",
                    "usuario_instalador",
                )
            }),
            ("Ubicación", {
                "fields": (
                    "tienda_origen",
                    "tienda_destino",
                )
            }),
            ("Fechas", {
                "fields": (
                    "fecha_programada_instalacion",
                    "fecha_creacion",
                )
            }),
            ("Otros", {
                "fields": (
                    "comentarios",
                )
            }),
        )

    def get_queryset(self, request):
        qs = super().get_queryset(request)

        if es_superuser(request.user) or es_admin(request.user):
            return qs

        if es_instalador(request.user):
            return qs.filter(usuario_instalador=request.user)

        return qs.none()

    def has_module_permission(self, request):
        return es_superuser(request.user) or es_admin(request.user) or es_instalador(request.user)

    def has_view_permission(self, request, obj=None):
        return puede_ver_orden(request.user, obj)

    def has_change_permission(self, request, obj=None):
        return puede_editar_orden(request.user, obj)

    def has_add_permission(self, request):
        return puede_crear_orden(request.user)

    def has_delete_permission(self, request, obj=None):
        return puede_eliminar_orden(request.user)

    def save_model(self, request, obj, form, change):
        if not change and not obj.usuario_creador_id:
            obj.usuario_creador = request.user
        super().save_model(request, obj, form, change)

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if db_field.name == "usuario_instalador":
            if es_instalador(request.user):
                kwargs["queryset"] = User.objects.filter(pk=request.user.pk)
            elif es_admin(request.user) or es_superuser(request.user):
                kwargs["queryset"] = User.objects.filter(perfil__rol="INSTALADOR").distinct()

        return super().formfield_for_foreignkey(db_field, request, **kwargs)


# ==============================
# ORDEN DE MANTENIMIENTO
# ==============================
@admin.register(OrdenTrabajoMantenimiento)
class OrdenTrabajoMantenimientoAdmin(AuditoriaAdminMixin, admin.ModelAdmin):
    list_display = (
        "folio",
        "estatus",
        "tipo_mantenimiento",
        "usuario_creador",
        "activo",
        "tecnico_asignado",
        "fecha_programada",
        "fecha_creacion",
    )

    list_filter = (
        "estatus",
        "tipo_mantenimiento",
        "fecha_programada",
        "fecha_creacion",
    )

    search_fields = (
        "folio",
        "activo__placa",
        "activo__numero_serie",
        "usuario_creador__username",
        "tecnico_asignado__username",
    )

    campos_auditar = (
        "estatus",
        "tipo_mantenimiento",
        "activo",
        "tecnico_asignado",
        "fecha_programada",
        "motivo_falla",
        "diagnostico",
        "trabajo_realizado",
        "resultado",
        "observaciones",
    )

    def get_readonly_fields(self, request, obj=None):
        base = ("folio", "fecha_creacion")

        if obj:
            base = base + ("usuario_creador",)

        if es_superuser(request.user) or es_admin(request.user):
            return base

        if es_instalador(request.user):
            return base + (
                "tecnico_asignado",
                "activo",
                "tipo_mantenimiento",
                "fecha_programada",
            )

        return base

    def get_fieldsets(self, request, obj=None):
        return (
            ("Información general", {
                "fields": (
                    "folio",
                    "estatus",
                    "tipo_mantenimiento",
                )
            }),
            ("Activo", {
                "fields": (
                    "activo",
                )
            }),
            ("Asignación", {
                "fields": (
                    "tecnico_asignado",
                ) if obj is None else (
                    "usuario_creador",
                    "tecnico_asignado",
                )
            }),
            ("Diagnóstico", {
                "fields": (
                    "motivo_falla",
                    "diagnostico",
                    "trabajo_realizado",
                    "resultado",
                )
            }),
            ("Fechas", {
                "fields": (
                    "fecha_programada",
                    "fecha_inicio",
                    "fecha_fin",
                    "fecha_creacion",
                )
            }),
            ("Otros", {
                "fields": (
                    "observaciones",
                )
            }),
        )

    def get_queryset(self, request):
        qs = super().get_queryset(request)

        if es_superuser(request.user) or es_admin(request.user):
            return qs

        if es_instalador(request.user):
            return qs.filter(tecnico_asignado=request.user)

        return qs.none()

    def has_module_permission(self, request):
        return es_superuser(request.user) or es_admin(request.user) or es_instalador(request.user)

    def has_view_permission(self, request, obj=None):
        if es_superuser(request.user) or es_admin(request.user):
            return True

        if es_instalador(request.user):
            if obj is None:
                return True
            return obj.tecnico_asignado_id == request.user.id

        return False

    def has_change_permission(self, request, obj=None):
        if es_superuser(request.user) or es_admin(request.user):
            return True

        if es_instalador(request.user):
            if obj is None:
                return True
            return obj.tecnico_asignado_id == request.user.id

        return False

    def has_add_permission(self, request):
        return es_superuser(request.user) or es_admin(request.user)

    def has_delete_permission(self, request, obj=None):
        return es_superuser(request.user) or es_admin(request.user)

    def save_model(self, request, obj, form, change):
        if not change and not obj.usuario_creador_id:
            obj.usuario_creador = request.user
        super().save_model(request, obj, form, change)

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if db_field.name == "tecnico_asignado":
            if es_instalador(request.user):
                kwargs["queryset"] = User.objects.filter(pk=request.user.pk)
            elif es_admin(request.user) or es_superuser(request.user):
                kwargs["queryset"] = User.objects.filter(perfil__rol="INSTALADOR").distinct()

        return super().formfield_for_foreignkey(db_field, request, **kwargs)


# ==============================
# ORDEN DE BAJA
# ==============================
@admin.register(OrdenTrabajoBaja)
class OrdenTrabajoBajaAdmin(AuditoriaAdminMixin, admin.ModelAdmin):
    list_display = (
        "folio",
        "estatus",
        "motivo_baja",
        "usuario_creador",
        "tecnico_asignado",
        "tienda_central",
        "fecha_programada_recoleccion",
        "fecha_creacion",
    )

    list_filter = (
        "estatus",
        "motivo_baja",
        "tienda_central",
        "fecha_programada_recoleccion",
        "fecha_creacion",
    )

    search_fields = (
        "folio",
        "usuario_creador__username",
        "tecnico_asignado__username",
        "observaciones",
        "motivo_detalle",
        "detalles_baja__activo__placa",
        "detalles_baja__activo__numero_serie",
    )

    campos_auditar = (
        "estatus",
        "motivo_baja",
        "motivo_detalle",
        "tecnico_asignado",
        "tienda_central",
        "fecha_programada_recoleccion",
        "fecha_recogida",
        "fecha_recibida_central",
        "fecha_completada",
        "observaciones",
    )

    inlines = [DetalleOrdenBajaInline]
    autocomplete_fields = ("tienda_central",)

    def get_readonly_fields(self, request, obj=None):
        base = (
            "folio",
            "fecha_creacion",
            "fecha_recogida",
            "fecha_recibida_central",
            "fecha_completada",
        )

        if obj:
            base = base + ("usuario_creador",)

        if es_superuser(request.user) or es_admin(request.user):
            return base

        if es_instalador(request.user):
            return base + (
                "tecnico_asignado",
                "motivo_baja",
                "motivo_detalle",
                "tienda_central",
                "fecha_programada_recoleccion",
            )

        return base

    def get_fieldsets(self, request, obj=None):
        return (
            ("Información general", {
                "fields": (
                    "folio",
                    "estatus",
                    "motivo_baja",
                    "motivo_detalle",
                )
            }),
            ("Asignación", {
                "fields": (
                    "tecnico_asignado",
                ) if obj is None else (
                    "usuario_creador",
                    "tecnico_asignado",
                )
            }),
            ("Ubicación", {
                "fields": (
                    "tienda_central",
                )
            }),
            ("Fechas", {
                "fields": (
                    "fecha_programada_recoleccion",
                    "fecha_recogida",
                    "fecha_recibida_central",
                    "fecha_completada",
                    "fecha_creacion",
                )
            }),
            ("Otros", {
                "fields": (
                    "observaciones",
                )
            }),
        )

    def get_queryset(self, request):
        qs = super().get_queryset(request)

        if es_superuser(request.user) or es_admin(request.user):
            return qs

        if es_instalador(request.user):
            return qs.filter(tecnico_asignado=request.user)

        return qs.none()

    def has_module_permission(self, request):
        return es_superuser(request.user) or es_admin(request.user) or es_instalador(request.user)

    def has_view_permission(self, request, obj=None):
        if es_superuser(request.user) or es_admin(request.user):
            return True

        if es_instalador(request.user):
            if obj is None:
                return True
            return obj.tecnico_asignado_id == request.user.id

        return False

    def has_change_permission(self, request, obj=None):
        if es_superuser(request.user) or es_admin(request.user):
            return True

        if es_instalador(request.user):
            if obj is None:
                return True
            return obj.tecnico_asignado_id == request.user.id

        return False

    def has_add_permission(self, request):
        return es_superuser(request.user) or es_admin(request.user)

    def has_delete_permission(self, request, obj=None):
        return es_superuser(request.user) or es_admin(request.user)

    def get_inline_instances(self, request, obj=None):
        if obj is None and es_instalador(request.user):
            return []
        return super().get_inline_instances(request, obj)

    def save_model(self, request, obj, form, change):
        if not change and not obj.usuario_creador_id:
            obj.usuario_creador = request.user
        super().save_model(request, obj, form, change)

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if db_field.name == "tecnico_asignado":
            if es_instalador(request.user):
                kwargs["queryset"] = User.objects.filter(pk=request.user.pk)
            elif es_admin(request.user) or es_superuser(request.user):
                kwargs["queryset"] = User.objects.filter(perfil__rol="INSTALADOR").distinct()

        return super().formfield_for_foreignkey(db_field, request, **kwargs)


# ==============================
# ORDEN DE TRASPASO
# ==============================
@admin.register(OrdenTrabajoTraspaso)
class OrdenTrabajoTraspasoAdmin(AuditoriaAdminMixin, admin.ModelAdmin):
    list_display = (
        "folio",
        "estatus",
        "usuario_creador",
        "tecnico_asignado",
        "tienda_origen",
        "tienda_destino",
        "fecha_programada_traspaso",
        "fecha_creacion",
    )

    list_filter = (
        "estatus",
        "tienda_origen",
        "tienda_destino",
        "fecha_programada_traspaso",
        "fecha_creacion",
    )

    search_fields = (
        "folio",
        "usuario_creador__username",
        "tecnico_asignado__username",
        "tienda_origen__nombre",
        "tienda_origen__codigo_cr",
        "tienda_destino__nombre",
        "tienda_destino__codigo_cr",
        "observaciones",
    )
    campos_auditar = (
        "estatus",
        "tecnico_asignado",
        "tienda_origen",
        "tienda_destino",
        "fecha_programada_traspaso",
        "fecha_salida",
        "fecha_recepcion",
        "fecha_completada",
        "observaciones",
    )

    inlines = [DetalleOrdenTraspasoInline]
    autocomplete_fields = ("tienda_origen", "tienda_destino")

    def get_readonly_fields(self, request, obj=None):
        base = (
            "folio",
            "fecha_creacion",
            "fecha_salida",
            "fecha_recepcion",
            "fecha_completada",
        )

        if obj:
            base = base + ("usuario_creador",)

        if es_superuser(request.user) or es_admin(request.user):
            return base

        if es_instalador(request.user):
            return base + (
                "tecnico_asignado",
                "tienda_origen",
                "tienda_destino",
                "fecha_programada_traspaso",
            )

        return base

    def get_fieldsets(self, request, obj=None):
        return (
            ("Información general", {
                "fields": (
                    "folio",
                    "estatus",
                )
            }),
            ("Asignación", {
                "fields": (
                    "tecnico_asignado",
                ) if obj is None else (
                    "usuario_creador",
                    "tecnico_asignado",
                )
            }),
            ("Ubicación", {
                "fields": (
                    "tienda_origen",
                    "tienda_destino",
                )
            }),
            ("Fechas", {
                "fields": (
                    "fecha_programada_traspaso",
                    "fecha_salida",
                    "fecha_recepcion",
                    "fecha_completada",
                    "fecha_creacion",
                )
            }),
            ("Otros", {
                "fields": (
                    "observaciones",
                )
            }),
        )

    def get_queryset(self, request):
        qs = super().get_queryset(request)

        if es_superuser(request.user) or es_admin(request.user):
            return qs

        if es_instalador(request.user):
            return qs.filter(tecnico_asignado=request.user)

        return qs.none()

    def has_module_permission(self, request):
        return es_superuser(request.user) or es_admin(request.user) or es_instalador(request.user)

    def has_view_permission(self, request, obj=None):
        if es_superuser(request.user) or es_admin(request.user):
            return True

        if es_instalador(request.user):
            if obj is None:
                return True
            return obj.tecnico_asignado_id == request.user.id

        return False

    def has_change_permission(self, request, obj=None):
        if es_superuser(request.user) or es_admin(request.user):
            return True

        if es_instalador(request.user):
            if obj is None:
                return True
            return obj.tecnico_asignado_id == request.user.id

        return False

    def has_add_permission(self, request):
        return es_superuser(request.user) or es_admin(request.user)

    def has_delete_permission(self, request, obj=None):
        return es_superuser(request.user) or es_admin(request.user)

    def get_inline_instances(self, request, obj=None):
        if obj is None and es_instalador(request.user):
            return []
        return super().get_inline_instances(request, obj)

    def save_model(self, request, obj, form, change):
        if not change and not obj.usuario_creador_id:
            obj.usuario_creador = request.user
        super().save_model(request, obj, form, change)

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if db_field.name == "tecnico_asignado":
            if es_instalador(request.user):
                kwargs["queryset"] = User.objects.filter(pk=request.user.pk)
            elif es_admin(request.user) or es_superuser(request.user):
                kwargs["queryset"] = User.objects.filter(perfil__rol="INSTALADOR").distinct()

        return super().formfield_for_foreignkey(db_field, request, **kwargs)
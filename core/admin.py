from django.contrib import admin
from .models import (
    Tienda,
    Activo,
    PerfilUsuario,
    OrdenTrabajoInstalacion,
    DetalleOrdenInstalacion
)


# ==============================
# TIENDA
# ==============================
@admin.register(Tienda)
class TiendaAdmin(admin.ModelAdmin):
    list_display = ("codigo_cr", "nombre", "plaza", "ciudad", "estado")
    search_fields = ("codigo_cr", "nombre", "plaza", "ciudad", "estado")
    list_filter = ("plaza", "estado")


# ==============================
# ACTIVO
# ==============================
@admin.register(Activo)
class ActivoAdmin(admin.ModelAdmin):
    list_display = ("placa", "numero_serie", "tipo", "marca", "modelo", "estatus", "ubicacion")
    search_fields = ("placa", "numero_serie", "tipo", "marca", "modelo", "ubicacion__nombre", "ubicacion__codigo_cr")
    list_filter = ("estatus", "ubicacion", "tipo", "marca")


# ==============================
# PERFIL USUARIO
# ==============================
@admin.register(PerfilUsuario)
class PerfilUsuarioAdmin(admin.ModelAdmin):
    list_display = ("usuario", "rol")
    list_filter = ("rol",)
    search_fields = ("usuario__username", "usuario__first_name", "usuario__last_name")


# ==============================
# DETALLE INLINE
# ==============================
class DetalleOrdenInline(admin.TabularInline):
    model = DetalleOrdenInstalacion
    extra = 1
    autocomplete_fields = ["activo"]

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if db_field.name == "activo":
            orden_id = request.resolver_match.kwargs.get("object_id")
            queryset = Activo.objects.filter(estatus=Activo.ESTATUS_DISPONIBLE)

            if orden_id:
                queryset = Activo.objects.filter(
                    pk__in=Activo.objects.filter(estatus=Activo.ESTATUS_DISPONIBLE).values_list("pk", flat=True)
                ) | Activo.objects.filter(
                    detalles_orden__orden_instalacion_id=orden_id
                )

                queryset = queryset.distinct()

            kwargs["queryset"] = queryset.order_by("placa")

        return super().formfield_for_foreignkey(db_field, request, **kwargs)


# ==============================
# ORDEN DE INSTALACIÓN
# ==============================
@admin.register(OrdenTrabajoInstalacion)
class OrdenTrabajoInstalacionAdmin(admin.ModelAdmin):
    list_display = (
        "folio",
        "estatus",
        "prioridad",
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

    inlines = [DetalleOrdenInline]

    readonly_fields = ("folio", "fecha_creacion")

    autocomplete_fields = ("usuario_creador", "usuario_instalador", "tienda_origen", "tienda_destino")

    fieldsets = (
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
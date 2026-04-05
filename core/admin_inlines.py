# core/admin_inlines.py

from django.contrib import admin
from .models import Activo, DetalleOrdenInstalacion
from .admin_permissions import es_superuser, es_admin, es_instalador


class DetalleOrdenInline(admin.TabularInline):
    model = DetalleOrdenInstalacion
    extra = 1
    autocomplete_fields = ["activo"]

    fields = ("activo",)

    def get_queryset(self, request):
        qs = super().get_queryset(request)

        if es_superuser(request.user) or es_admin(request.user):
            return qs

        if es_instalador(request.user):
            return qs.filter(orden_instalacion__usuario_instalador=request.user)

        return qs.none()

    def has_view_permission(self, request, obj=None):
        if es_superuser(request.user) or es_admin(request.user):
            return True

        if es_instalador(request.user):
            if obj is None:
                return True
            return obj.usuario_instalador_id == request.user.id

        return False

    def has_add_permission(self, request, obj=None):
        return es_superuser(request.user) or es_admin(request.user)

    def has_delete_permission(self, request, obj=None):
        return es_superuser(request.user) or es_admin(request.user)

    def get_readonly_fields(self, request, obj=None):
        if es_superuser(request.user) or es_admin(request.user):
            return ()

        if es_instalador(request.user):
            return ("activo",)

        return ("activo",)

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if db_field.name == "activo":
            orden_id = request.resolver_match.kwargs.get("object_id")
            queryset = Activo.objects.filter(estatus=Activo.ESTATUS_DISPONIBLE)

            if orden_id:
                queryset = (
                    Activo.objects.filter(estatus=Activo.ESTATUS_DISPONIBLE)
                    | Activo.objects.filter(detalles_orden__orden_instalacion_id=orden_id)
                ).distinct()

            kwargs["queryset"] = queryset.order_by("placa")

        return super().formfield_for_foreignkey(db_field, request, **kwargs)
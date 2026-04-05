# core/admin_forms.py

from django import forms
from .models import OrdenTrabajo, DetalleOrdenTrabajo
from .admin_permissions import es_superuser, es_admin, es_instalador


class OrdenTrabajoAdminForm(forms.ModelForm):
    class Meta:
        model = OrdenTrabajo
        fields = "__all__"

    def __init__(self, *args, **kwargs):
        self.request = kwargs.pop("request", None)
        super().__init__(*args, **kwargs)

        if not self.request:
            return

        user = self.request.user

        if es_instalador(user):
            campos_solo_lectura_visual = [
                "folio",
                "tipo_orden",
                "usuario_creador",
                "tecnico_asignado",
                "tienda_destino",
            ]

            for campo in campos_solo_lectura_visual:
                if campo in self.fields:
                    self.fields[campo].disabled = True


class DetalleOrdenTrabajoAdminForm(forms.ModelForm):
    class Meta:
        model = DetalleOrdenTrabajo
        fields = "__all__"

    def __init__(self, *args, **kwargs):
        self.request = kwargs.pop("request", None)
        super().__init__(*args, **kwargs)

        if not self.request:
            return

        user = self.request.user

        if es_instalador(user):
            if "activo" in self.fields:
                self.fields["activo"].disabled = True
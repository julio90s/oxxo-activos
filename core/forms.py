from django import forms
from django.contrib.auth.models import User
from django.db.models import Q

from .admin_permissions import es_admin, es_instalador
from .models import (
    Activo,
    Tienda,
    PerfilUsuario,
    OrdenTrabajoInstalacion,
    DetalleOrdenInstalacion,
    OrdenTrabajoMantenimiento,
    OrdenTrabajoBaja,
    DetalleOrdenTrabajoBaja,
    OrdenTrabajoTraspaso,
)


class ActivoForm(forms.ModelForm):
    estatus = forms.CharField(widget=forms.HiddenInput(), required=False)

    class Meta:
        model = Activo
        fields = [
            "requisicion",
            "placa",
            "numero_serie",
            "tipo",
            "marca",
            "modelo",
            "ubicacion",
            "observaciones",
            "estatus",
        ]
        widgets = {
            "requisicion": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Requisición (opcional)"
            }),
            "placa": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Ej. ACT-0001"
            }),
            "numero_serie": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Número de serie"
            }),
            "tipo": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Ej. CPU, Monitor, Impresora"
            }),
            "marca": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Marca"
            }),
            "modelo": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Modelo"
            }),
            "ubicacion": forms.Select(attrs={
                "class": "form-control"
            }),
            "observaciones": forms.Textarea(attrs={
                "class": "form-control",
                "placeholder": "Observaciones adicionales",
                "rows": 4
            }),
            "estatus": forms.HiddenInput(),
        }
        labels = {
            "requisicion": "Requisición",
            "placa": "Placa",
            "numero_serie": "Número de serie",
            "tipo": "Tipo",
            "marca": "Marca",
            "modelo": "Modelo",
            "ubicacion": "Ubicación",
            "observaciones": "Observaciones",
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["ubicacion"].queryset = Tienda.objects.all().order_by("nombre")

        if self.instance and self.instance.pk:
            self.fields["estatus"].initial = self.instance.estatus or Activo.ESTATUS_DISPONIBLE
        else:
            self.fields["estatus"].initial = Activo.ESTATUS_DISPONIBLE

    def clean_placa(self):
        placa = (self.cleaned_data.get("placa") or "").strip()
        if not placa:
            raise forms.ValidationError("La placa es obligatoria.")

        qs = Activo.objects.filter(placa__iexact=placa)
        if self.instance.pk:
            qs = qs.exclude(pk=self.instance.pk)

        if qs.exists():
            raise forms.ValidationError("Ya existe un activo con esta placa.")

        return placa

    def clean_numero_serie(self):
        numero_serie = (self.cleaned_data.get("numero_serie") or "").strip()
        if not numero_serie:
            raise forms.ValidationError("El número de serie es obligatorio.")

        qs = Activo.objects.filter(numero_serie__iexact=numero_serie)
        if self.instance.pk:
            qs = qs.exclude(pk=self.instance.pk)

        if qs.exists():
            raise forms.ValidationError("Ya existe un activo con este número de serie.")

        return numero_serie

    def clean_tipo(self):
        valor = (self.cleaned_data.get("tipo") or "").strip()
        if not valor:
            raise forms.ValidationError("El tipo es obligatorio.")
        return valor

    def clean_marca(self):
        valor = (self.cleaned_data.get("marca") or "").strip()
        if not valor:
            raise forms.ValidationError("La marca es obligatoria.")
        return valor

    def clean_modelo(self):
        valor = (self.cleaned_data.get("modelo") or "").strip()
        if not valor:
            raise forms.ValidationError("El modelo es obligatorio.")
        return valor

    def clean_ubicacion(self):
        ubicacion = self.cleaned_data.get("ubicacion")
        if not ubicacion:
            raise forms.ValidationError("La ubicación es obligatoria.")
        return ubicacion

    def clean_estatus(self):
        estatus = self.cleaned_data.get("estatus")

        if estatus:
            return estatus

        if self.instance and self.instance.pk and self.instance.estatus:
            return self.instance.estatus

        return Activo.ESTATUS_DISPONIBLE
    
##########
class TiendaForm(forms.ModelForm):
    class Meta:
        model = Tienda
        fields = [
            "codigo_cr",
            "nombre",
            "plaza",
            "direccion",
            "ciudad",
            "estado",
            "observaciones",
            "estatus",
        ]
        widgets = {
            "codigo_cr": forms.TextInput(attrs={"class": "input"}),
            "nombre": forms.TextInput(attrs={"class": "input"}),
            "plaza": forms.TextInput(attrs={"class": "input"}),
            "direccion": forms.TextInput(attrs={"class": "input"}),
            "ciudad": forms.TextInput(attrs={"class": "input"}),
            "estado": forms.TextInput(attrs={"class": "input"}),
            "observaciones": forms.Textarea(attrs={"class": "textarea", "rows": 3}),
            "estatus": forms.Select(attrs={"class": "select"}),
        }

    def clean_codigo_cr(self):
        cr = (self.cleaned_data.get("codigo_cr") or "").strip()

        if not cr:
            raise forms.ValidationError("El CR es obligatorio.")

        qs = Tienda.objects.filter(codigo_cr__iexact=cr)
        if self.instance.pk:
            qs = qs.exclude(pk=self.instance.pk)

        if qs.exists():
            raise forms.ValidationError("Ya existe una tienda con este CR.")

        return cr
    
#___________________________________________________________
class TiendaForm(forms.ModelForm):
    class Meta:
        model = Tienda
        fields = [
            "codigo_cr",
            "nombre",
            "plaza",
            "direccion",
            "ciudad",
            "estado",
            "observaciones",
            "estatus",
        ]
        widgets = {
            "codigo_cr": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Código CR"
            }),
            "nombre": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Nombre de la tienda"
            }),
            "plaza": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Plaza o región"
            }),
            "direccion": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Dirección"
            }),
            "ciudad": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Ciudad"
            }),
            "estado": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Estado"
            }),
            "observaciones": forms.Textarea(attrs={
                "class": "form-control",
                "placeholder": "Observaciones",
                "rows": 3
            }),
            "estatus": forms.Select(attrs={
                "class": "form-control"
            }),
        }

    def clean_codigo_cr(self):
        codigo_cr = (self.cleaned_data.get("codigo_cr") or "").strip()

        if not codigo_cr:
            raise forms.ValidationError("El código CR es obligatorio.")

        qs = Tienda.objects.filter(codigo_cr__iexact=codigo_cr)
        if self.instance.pk:
            qs = qs.exclude(pk=self.instance.pk)

        if qs.exists():
            raise forms.ValidationError("Ya existe una tienda con este código CR.")

        return codigo_cr
    
class OrdenTrabajoInstalacionForm(forms.ModelForm):
    activos = forms.ModelMultipleChoiceField(
        queryset=Activo.objects.none(),
        required=False,
        widget=forms.SelectMultiple(attrs={
            "class": "form-control",
            "size": 8,
        }),
        label="Activos relacionados",
        help_text="Selecciona uno o varios activos para esta orden."
    )

    class Meta:
        model = OrdenTrabajoInstalacion
        fields = [
            "estatus",
            "prioridad",
            "descripcion",
            "usuario_instalador",
            "tienda_origen",
            "tienda_destino",
            "fecha_programada_instalacion",
            "comentarios",
        ]
        widgets = {
            "estatus": forms.Select(attrs={"class": "form-control"}),
            "prioridad": forms.Select(attrs={"class": "form-control"}),
            "descripcion": forms.Textarea(attrs={
                "class": "form-control",
                "rows": 3,
                "placeholder": "Descripción general de la orden"
            }),
            "usuario_instalador": forms.Select(attrs={"class": "form-control"}),
            "tienda_origen": forms.Select(attrs={"class": "form-control"}),
            "tienda_destino": forms.Select(attrs={"class": "form-control"}),
            "fecha_programada_instalacion": forms.DateInput(attrs={
                "class": "form-control",
                "type": "date",
            }),
            "comentarios": forms.Textarea(attrs={
                "class": "form-control",
                "rows": 4,
                "placeholder": "Comentarios adicionales"
            }),
        }
        labels = {
            "estatus": "Estatus",
            "prioridad": "Prioridad",
            "descripcion": "Descripción",
            "usuario_instalador": "Usuario instalador",
            "tienda_origen": "Tienda origen",
            "tienda_destino": "Tienda destino",
            "fecha_programada_instalacion": "Fecha programada de instalación",
            "comentarios": "Comentarios",
        }

    def __init__(self, *args, **kwargs):
        self.request_user = kwargs.pop("request_user", None)
        super().__init__(*args, **kwargs)

        self.fields["tienda_origen"].queryset = Tienda.objects.all().order_by("nombre")
        self.fields["tienda_destino"].queryset = Tienda.objects.all().order_by("nombre")

        self.fields["usuario_instalador"].queryset = User.objects.filter(
            perfil__rol=PerfilUsuario.ROL_INSTALADOR
        ).order_by("username").distinct()

        activos_qs = Activo.objects.select_related("ubicacion").order_by("placa")

        if self.instance and self.instance.pk:
            activos_actuales_ids = self.instance.detalles.values_list("activo_id", flat=True)
            activos_qs = activos_qs.filter(
                Q(estatus=Activo.ESTATUS_DISPONIBLE) | Q(id__in=activos_actuales_ids)
            ).distinct()
            self.fields["activos"].initial = activos_actuales_ids
        else:
            activos_qs = activos_qs.filter(estatus=Activo.ESTATUS_DISPONIBLE)

        self.fields["activos"].queryset = activos_qs

        if self.request_user and es_instalador(self.request_user):
            self.fields["usuario_instalador"].disabled = True
            self.fields["tienda_origen"].disabled = True
            self.fields["tienda_destino"].disabled = True
            self.fields["prioridad"].disabled = True
            self.fields["activos"].disabled = True

            if self.instance and self.instance.pk:
                self.fields["usuario_instalador"].initial = self.instance.usuario_instalador

    def clean_usuario_instalador(self):
        usuario_instalador = self.cleaned_data.get("usuario_instalador")

        if self.request_user and es_instalador(self.request_user):
            return self.instance.usuario_instalador if self.instance and self.instance.pk else self.request_user

        if not usuario_instalador:
            raise forms.ValidationError("Debes seleccionar un instalador.")

        return usuario_instalador

    def clean_activos(self):
        activos = self.cleaned_data.get("activos")
        return activos
    
class OrdenTrabajoMantenimientoForm(forms.ModelForm):
    class Meta:
        model = OrdenTrabajoMantenimiento
        fields = [
            "estatus",
            "tipo_mantenimiento",
            "activo",
            "tecnico_asignado",
            "motivo_falla",
            "diagnostico",
            "trabajo_realizado",
            "resultado",
            "fecha_programada",
            "fecha_inicio",
            "fecha_fin",
            "observaciones",
        ]
        widgets = {
            "estatus": forms.Select(attrs={"class": "form-control"}),
            "tipo_mantenimiento": forms.Select(attrs={"class": "form-control"}),
            "activo": forms.Select(attrs={"class": "form-control"}),
            "tecnico_asignado": forms.Select(attrs={"class": "form-control"}),
            "motivo_falla": forms.Textarea(attrs={
                "class": "form-control",
                "rows": 3,
                "placeholder": "Describe la falla o el motivo del mantenimiento"
            }),
            "diagnostico": forms.Textarea(attrs={
                "class": "form-control",
                "rows": 3,
                "placeholder": "Diagnóstico técnico"
            }),
            "trabajo_realizado": forms.Textarea(attrs={
                "class": "form-control",
                "rows": 3,
                "placeholder": "Trabajo realizado"
            }),
            "resultado": forms.Select(attrs={"class": "form-control"}),
            "fecha_programada": forms.DateInput(attrs={
                "class": "form-control",
                "type": "date",
            }),
            "fecha_inicio": forms.DateInput(attrs={
                "class": "form-control",
                "type": "date",
            }),
            "fecha_fin": forms.DateInput(attrs={
                "class": "form-control",
                "type": "date",
            }),
            "observaciones": forms.Textarea(attrs={
                "class": "form-control",
                "rows": 4,
                "placeholder": "Observaciones adicionales"
            }),
        }
        labels = {
            "estatus": "Estatus",
            "tipo_mantenimiento": "Tipo de mantenimiento",
            "activo": "Activo",
            "tecnico_asignado": "Técnico asignado",
            "motivo_falla": "Motivo de falla",
            "diagnostico": "Diagnóstico",
            "trabajo_realizado": "Trabajo realizado",
            "resultado": "Resultado",
            "fecha_programada": "Fecha programada",
            "fecha_inicio": "Fecha de inicio",
            "fecha_fin": "Fecha de fin",
            "observaciones": "Observaciones",
        }

    def __init__(self, *args, **kwargs):
        self.request_user = kwargs.pop("request_user", None)
        super().__init__(*args, **kwargs)

        self.fields["activo"].queryset = Activo.objects.select_related("ubicacion").order_by("placa")
        self.fields["tecnico_asignado"].queryset = User.objects.filter(
            perfil__rol=PerfilUsuario.ROL_INSTALADOR
        ).order_by("username").distinct()

        if self.request_user and es_instalador(self.request_user):
            self.fields["activo"].disabled = True
            self.fields["tecnico_asignado"].disabled = True
            self.fields["tipo_mantenimiento"].disabled = True
            self.fields["fecha_programada"].disabled = True

            if self.instance and self.instance.pk:
                self.fields["tecnico_asignado"].initial = self.instance.tecnico_asignado

    def clean_tecnico_asignado(self):
        tecnico_asignado = self.cleaned_data.get("tecnico_asignado")

        if self.request_user and es_instalador(self.request_user):
            return self.instance.tecnico_asignado if self.instance and self.instance.pk else self.request_user

        if not tecnico_asignado:
            raise forms.ValidationError("Debes seleccionar un técnico asignado.")

        return tecnico_asignado

    def clean_activo(self):
        activo = self.cleaned_data.get("activo")
        if not activo:
            raise forms.ValidationError("Debes seleccionar un activo.")
        return activo

class OrdenTrabajoBajaForm(forms.ModelForm):
    activos = forms.ModelMultipleChoiceField(
        queryset=Activo.objects.none(),
        required=False,
        widget=forms.SelectMultiple(attrs={
            "class": "form-control",
            "size": 8,
        }),
        label="Activos relacionados",
        help_text="Selecciona uno o varios activos para esta orden de baja."
    )

    class Meta:
        model = OrdenTrabajoBaja
        fields = [
            "estatus",
            "motivo_baja",
            "motivo_detalle",
            "tecnico_asignado",
            "tienda_central",
            "fecha_programada_recoleccion",
            "observaciones",
        ]
        widgets = {
            "estatus": forms.Select(attrs={"class": "form-control"}),
            "motivo_baja": forms.Select(attrs={"class": "form-control"}),
            "motivo_detalle": forms.Textarea(attrs={
                "class": "form-control",
                "rows": 3,
                "placeholder": "Detalle del motivo de baja"
            }),
            "tecnico_asignado": forms.Select(attrs={"class": "form-control"}),
            "tienda_central": forms.Select(attrs={"class": "form-control"}),
            "fecha_programada_recoleccion": forms.DateInput(attrs={
                "class": "form-control",
                "type": "date",
            }),
            "observaciones": forms.Textarea(attrs={
                "class": "form-control",
                "rows": 4,
                "placeholder": "Observaciones adicionales"
            }),
        }
        labels = {
            "estatus": "Estatus",
            "motivo_baja": "Motivo de baja",
            "motivo_detalle": "Detalle del motivo",
            "tecnico_asignado": "Técnico asignado",
            "tienda_central": "Tienda central",
            "fecha_programada_recoleccion": "Fecha programada de recolección",
            "observaciones": "Observaciones",
        }

    def __init__(self, *args, **kwargs):
        self.request_user = kwargs.pop("request_user", None)
        super().__init__(*args, **kwargs)

        self.fields["tienda_central"].queryset = Tienda.objects.all().order_by("nombre")
        self.fields["tecnico_asignado"].queryset = User.objects.filter(
            perfil__rol=PerfilUsuario.ROL_INSTALADOR
        ).order_by("username").distinct()

        activos_qs = Activo.objects.select_related("ubicacion").order_by("placa")

        if self.instance and self.instance.pk:
            activos_actuales_ids = self.instance.detalles_baja.values_list("activo_id", flat=True)
            activos_qs = activos_qs.exclude(
                estatus=Activo.ESTATUS_BAJA
            ).filter(
                Q(id__in=activos_actuales_ids) | ~Q(id__in=[])
            ).distinct()
            self.fields["activos"].initial = activos_actuales_ids
        else:
            activos_qs = activos_qs.exclude(estatus=Activo.ESTATUS_BAJA)

        # Filtrar activos que ya estén en otras bajas activas, salvo los de esta misma orden
        activos_bloqueados = DetalleOrdenTrabajoBaja.objects.filter(
            orden_baja__estatus__in=[
                OrdenTrabajoBaja.ESTATUS_CREADA,
                OrdenTrabajoBaja.ESTATUS_ASIGNADA,
                OrdenTrabajoBaja.ESTATUS_RECOGIDA,
                OrdenTrabajoBaja.ESTATUS_RECIBIDA_EN_CENTRAL,
            ]
        )

        if self.instance and self.instance.pk:
            activos_bloqueados = activos_bloqueados.exclude(orden_baja=self.instance)

        activos_bloqueados_ids = activos_bloqueados.values_list("activo_id", flat=True)
########
        if self.instance and self.instance.pk:
            activos_actuales_ids = list(
                self.instance.detalles_baja.values_list("activo_id", flat=True)
            )

            activos_qs = Activo.objects.select_related("ubicacion").filter(
                Q(estatus__isnull=False)  # dummy para mantener estructura
            ).exclude(
                estatus=Activo.ESTATUS_BAJA
            ).filter(
                Q(id__in=activos_actuales_ids) | ~Q(id__in=activos_bloqueados_ids)
            ).distinct().order_by("placa")

        else:
            activos_qs = Activo.objects.select_related("ubicacion").exclude(
                estatus=Activo.ESTATUS_BAJA
            ).exclude(
                id__in=activos_bloqueados_ids
            ).order_by("placa")
########
        self.fields["activos"].queryset = activos_qs

        if self.request_user and es_instalador(self.request_user):
            self.fields["tecnico_asignado"].disabled = True
            self.fields["motivo_baja"].disabled = True
            self.fields["motivo_detalle"].disabled = True
            self.fields["tienda_central"].disabled = True
            self.fields["fecha_programada_recoleccion"].disabled = True
            self.fields["activos"].disabled = True

            if self.instance and self.instance.pk:
                self.fields["tecnico_asignado"].initial = self.instance.tecnico_asignado

    def clean_tecnico_asignado(self):
        tecnico = self.cleaned_data.get("tecnico_asignado")

        if self.request_user and es_instalador(self.request_user):
            return self.instance.tecnico_asignado if self.instance and self.instance.pk else self.request_user

        return tecnico

    def clean_motivo_baja(self):
        if self.request_user and es_instalador(self.request_user) and self.instance and self.instance.pk:
            return self.instance.motivo_baja
        return self.cleaned_data.get("motivo_baja")

    def clean_motivo_detalle(self):
        if self.request_user and es_instalador(self.request_user) and self.instance and self.instance.pk:
            return self.instance.motivo_detalle
        return self.cleaned_data.get("motivo_detalle")

    def clean_tienda_central(self):
        if self.request_user and es_instalador(self.request_user) and self.instance and self.instance.pk:
            return self.instance.tienda_central
        return self.cleaned_data.get("tienda_central")

    def clean_fecha_programada_recoleccion(self):
        if self.request_user and es_instalador(self.request_user) and self.instance and self.instance.pk:
            return self.instance.fecha_programada_recoleccion
        return self.cleaned_data.get("fecha_programada_recoleccion")

    def clean_activos(self):
        activos = self.cleaned_data.get("activos")
        if self.request_user and es_instalador(self.request_user) and self.instance and self.instance.pk:
            return Activo.objects.filter(
                id__in=self.instance.detalles_baja.values_list("activo_id", flat=True)
            )
        return activos
class OrdenTrabajoTraspasoForm(forms.ModelForm):
    activos = forms.ModelMultipleChoiceField(
        queryset=Activo.objects.none(),
        required=False,
        widget=forms.SelectMultiple(attrs={
            "class": "form-control",
            "size": 10
        }),
        help_text="Selecciona uno o varios activos para la orden de traspaso.",
        label="Activos",
    )

    class Meta:
        model = OrdenTrabajoTraspaso
        fields = [
            "estatus",
            "tecnico_asignado",
            "tienda_origen",
            "tienda_destino",
            "fecha_programada_traspaso",
            "observaciones",
        ]
        widgets = {
            "estatus": forms.Select(attrs={"class": "form-control"}),
            "tecnico_asignado": forms.Select(attrs={"class": "form-control"}),
            "tienda_origen": forms.Select(attrs={"class": "form-control"}),
            "tienda_destino": forms.Select(attrs={"class": "form-control"}),
            "fecha_programada_traspaso": forms.DateInput(attrs={
                "class": "form-control",
                "type": "date"
            }),
            "observaciones": forms.Textarea(attrs={
                "class": "form-control",
                "rows": 4,
                "placeholder": "Observaciones del traspaso"
            }),
        }
        labels = {
            "estatus": "Estatus",
            "tecnico_asignado": "Técnico asignado",
            "tienda_origen": "Tienda origen",
            "tienda_destino": "Tienda destino",
            "fecha_programada_traspaso": "Fecha programada",
            "observaciones": "Observaciones",
        }

    def __init__(self, *args, request_user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.request_user = request_user

        self.fields["tecnico_asignado"].queryset = User.objects.filter(
            perfil__rol=PerfilUsuario.ROL_INSTALADOR
        ).order_by("username").distinct()

        self.fields["tienda_origen"].queryset = Tienda.objects.order_by("nombre")
        self.fields["tienda_destino"].queryset = Tienda.objects.order_by("nombre")

        tienda_origen_id = None

        if self.is_bound:
            tienda_origen_id = self.data.get("tienda_origen") or None
        elif self.instance and self.instance.pk:
            tienda_origen_id = self.instance.tienda_origen_id

        activos_qs = Activo.objects.select_related("ubicacion").exclude(
            estatus__in=[Activo.ESTATUS_BAJA, Activo.ESTATUS_INACTIVO]
        ).order_by("placa")

        if tienda_origen_id:
            activos_qs = activos_qs.filter(ubicacion_id=tienda_origen_id)

        if self.instance and self.instance.pk:
            activos_actuales_ids = list(
                self.instance.detalles_traspaso.values_list("activo_id", flat=True)
            )

            activos_qs = Activo.objects.select_related("ubicacion").filter(
                Q(pk__in=activos_actuales_ids) |
                (
                    Q(ubicacion_id=tienda_origen_id) &
                    ~Q(estatus__in=[Activo.ESTATUS_BAJA, Activo.ESTATUS_INACTIVO])
                )
            ).distinct().order_by("placa")

            self.fields["activos"].initial = activos_actuales_ids

        self.fields["activos"].queryset = activos_qs

        if request_user and es_instalador(request_user):
            self.fields["tecnico_asignado"].queryset = User.objects.filter(pk=request_user.pk)
            self.fields["tecnico_asignado"].initial = request_user
            self.fields["tecnico_asignado"].disabled = True

            if self.instance and self.instance.pk:
                self.fields["tienda_origen"].disabled = True
                self.fields["tienda_destino"].disabled = True
                self.fields["fecha_programada_traspaso"].disabled = True
                self.fields["activos"].disabled = True

    def clean_tecnico_asignado(self):
        tecnico = self.cleaned_data.get("tecnico_asignado")

        if self.request_user and es_instalador(self.request_user):
            return self.instance.tecnico_asignado if self.instance and self.instance.pk else self.request_user

        return tecnico

    def clean_tienda_origen(self):
        if self.request_user and es_instalador(self.request_user) and self.instance and self.instance.pk:
            return self.instance.tienda_origen
        return self.cleaned_data.get("tienda_origen")

    def clean_tienda_destino(self):
        if self.request_user and es_instalador(self.request_user) and self.instance and self.instance.pk:
            return self.instance.tienda_destino
        return self.cleaned_data.get("tienda_destino")

    def clean_fecha_programada_traspaso(self):
        if self.request_user and es_instalador(self.request_user) and self.instance and self.instance.pk:
            return self.instance.fecha_programada_traspaso
        return self.cleaned_data.get("fecha_programada_traspaso")

    def clean_activos(self):
        activos = self.cleaned_data.get("activos")

        if self.request_user and es_instalador(self.request_user) and self.instance and self.instance.pk:
            return Activo.objects.filter(
                id__in=self.instance.detalles_traspaso.values_list("activo_id", flat=True)
            )

        return activos

    def clean(self):
        cleaned_data = super().clean()
        estatus = cleaned_data.get("estatus")
        tecnico_asignado = cleaned_data.get("tecnico_asignado")
        tienda_origen = cleaned_data.get("tienda_origen")
        tienda_destino = cleaned_data.get("tienda_destino")

        if self.request_user and es_instalador(self.request_user):
            cleaned_data["tecnico_asignado"] = self.request_user
            tecnico_asignado = self.request_user

        if tienda_origen and tienda_destino and tienda_origen == tienda_destino:
            self.add_error("tienda_destino", "La tienda destino no puede ser la misma que la tienda origen.")

        if estatus in [
            OrdenTrabajoTraspaso.ESTATUS_ASIGNADA,
            OrdenTrabajoTraspaso.ESTATUS_EN_TRANSITO,
        ] and not tecnico_asignado:
            self.add_error("tecnico_asignado", "Debes asignar un técnico antes de avanzar la orden.")

        return cleaned_data
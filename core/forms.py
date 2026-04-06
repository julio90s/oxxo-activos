from django import forms
from .models import Activo, Tienda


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
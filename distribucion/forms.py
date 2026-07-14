from django import forms
from distribucion.models import Distribucion, DistribucionDetalle
from centros.models import UnidadTransfusional
from productos.models import TipoHemocomponente, TipoTarifa
from base.models import GrupoSanguineo


class DistribucionForm(forms.ModelForm):
    class Meta:
        model = Distribucion
        fields = [
            "numero_solicitud",
            "fecha_entrega",
            "hora_entrega",
            "unidad_transfusional_fk",
            "tipo_cambio",
        ]
        widgets = {
            "numero_solicitud": forms.NumberInput(attrs={"class": "form-control"}),
            "fecha_entrega": forms.DateInput(
                attrs={"class": "form-control", "type": "date"},
                format="%Y-%m-%d",
            ),
            "hora_entrega": forms.TimeInput(
                attrs={"class": "form-control", "type": "time"}
            ),
            "unidad_transfusional_fk": forms.Select(attrs={"class": "form-control"}),
            "tipo_cambio": forms.TextInput(
                attrs={"class": "form-control", "placeholder": "Ej: 6.96"}
            ),
        }
        labels = {
            "numero_solicitud": "N° de Solicitud",
            "fecha_entrega": "Fecha de Entrega",
            "hora_entrega": "Hora de Entrega",
            "unidad_transfusional_fk": "Unidad Transfusional",
            "tipo_cambio": "Tipo de Cambio (USD → Bs)",
        }


class DistribucionDetalleForm(forms.ModelForm):
    class Meta:
        model = DistribucionDetalle
        fields = [
            "tipo_hemocomponente_fk",
            "grupo_sanguineo_fk",
            "cantidad_solicitada",
        ]
        widgets = {
            "tipo_hemocomponente_fk": forms.Select(attrs={"class": "form-control"}),
            "grupo_sanguineo_fk": forms.Select(attrs={"class": "form-control"}),
            "cantidad_solicitada": forms.NumberInput(
                attrs={"class": "form-control", "min": 1}
            ),
        }
        labels = {
            "tipo_hemocomponente_fk": "Tipo de Hemocomponente",
            "grupo_sanguineo_fk": "Grupo Sanguíneo",
            "cantidad_solicitada": "Cantidad Solicitada",
        }

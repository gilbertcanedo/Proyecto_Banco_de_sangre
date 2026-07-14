from django import forms

from inventario.models import EstadoInventario
from productos.models import TipoHemocomponente
from base.models import GrupoSanguineo


class FiltroStockForm(forms.Form):
    estado = forms.ModelChoiceField(
        queryset=EstadoInventario.objects.all(),
        required=False,
        label="Estado",
        widget=forms.Select(attrs={"class": "form-control"})
    )

    tipo_hemocomponente = forms.ModelChoiceField(
        queryset=TipoHemocomponente.objects.all().order_by("codigo"),
        required=False,
        label="Hemocomponente",
        widget=forms.Select(attrs={"class": "form-control"})
    )

    grupo_sanguineo = forms.ModelChoiceField(
        queryset=GrupoSanguineo.objects.select_related(
            "id_grupo_abo", "id_factor_rh"
        ).all(),
        required=False,
        label="Grupo Sanguíneo",
        widget=forms.Select(attrs={"class": "form-control"})
    )

    vencidas_solo = forms.BooleanField(
        required=False,
        label="Solo vencidas",
        widget=forms.CheckboxInput(attrs={"class": "flat"})
    )

    fecha_desde = forms.DateField(
        required=False,
        label="Desde",
        widget=forms.DateInput(attrs={"class": "form-control", "type": "date"})
    )

    fecha_hasta = forms.DateField(
        required=False,
        label="Hasta",
        widget=forms.DateInput(attrs={"class": "form-control", "type": "date"})
    )


class BusquedaTrazabilidadForm(forms.Form):
    codigo = forms.CharField(
        required=True,
        label="Código de Barras",
        widget=forms.TextInput(attrs={
            "class": "form-control",
            "placeholder": "Escanee o escriba el código de barras...",
            "autofocus": "autofocus",
            "autocomplete": "off",
        })
    )

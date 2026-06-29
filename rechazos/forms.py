from django import forms
from .models import PosibleRechazo, RechazoDonante


class PosibleRechazoForm(forms.ModelForm):
    class Meta:
        model = PosibleRechazo
        fields = [
            "clase_rechazo_fk",
            "descripcion",
            "caracteristica",
            "tiempo_retorno_dias",
            "etapa_fk",
            "nivel_rechazo_fk",
            "activo",
        ]

        widgets = {
            "clase_rechazo_fk": forms.Select(attrs={"class": "form-control select2"}),
            "descripcion": forms.Textarea(attrs={"class": "form-control", "rows": 3}),
            "caracteristica": forms.TextInput(attrs={"class": "form-control"}),
            "tiempo_retorno_dias": forms.NumberInput(attrs={"class": "form-control", "min": "0"}),
            "etapa_fk": forms.Select(attrs={"class": "form-control select2"}),
            "nivel_rechazo_fk": forms.Select(attrs={"class": "form-control select2"}),
            "activo": forms.CheckboxInput(attrs={"class": "flat"}),
        }


class RechazoDonanteForm(forms.ModelForm):
    class Meta:
        model = RechazoDonante
        fields = [
            "fecha_retorno",
            "caracteristica_personalizada",
            "observacion",
        ]

        widgets = {
            "fecha_retorno": forms.DateInput(attrs={
                "class": "form-control",
                "type": "date"
            }),
            "caracteristica_personalizada": forms.TextInput(attrs={
                "class": "form-control"
            }),
            "observacion": forms.Textarea(attrs={
                "class": "form-control",
                "rows": 4
            }),
        }
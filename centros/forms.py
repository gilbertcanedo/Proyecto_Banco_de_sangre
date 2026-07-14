from django import forms
from centros.models import EquipoAlmacenamiento


class EquipoAlmacenamientoForm(forms.ModelForm):
    class Meta:
        model = EquipoAlmacenamiento
        fields = [
            "descripcion",
            "caracteristica",
            "tipo_equipo_fk",
            "temperatura",
            "numero_filas",
            "numero_columnas",
        ]

        widgets = {
            "descripcion": forms.Textarea(attrs={
                "class": "form-control",
                "rows": 3
            }),
            "caracteristica": forms.TextInput(attrs={
                "class": "form-control"
            }),
            "tipo_equipo_fk": forms.Select(attrs={
                "class": "form-control select2"
            }),
            "temperatura": forms.NumberInput(attrs={
                "class": "form-control",
                "step": "0.01"
            }),
            "numero_filas": forms.NumberInput(attrs={
                "class": "form-control",
                "min": "1"
            }),
            "numero_columnas": forms.NumberInput(attrs={
                "class": "form-control",
                "min": "1"
            }),
        }
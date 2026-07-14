from django import forms
from configuracion.models import PlantillaEtiquetaHemocomponente, TipoAnticoagulante


class TipoAnticoagulanteForm(forms.ModelForm):
    class Meta:
        model = TipoAnticoagulante
        fields = ["nombre", "activo"]

        widgets = {
            "nombre": forms.TextInput(attrs={"class": "form-control"}),
            "activo": forms.CheckboxInput(attrs={"class": "form-check-input"}),
        }


class PlantillaEtiquetaHemocomponenteForm(forms.ModelForm):
    class Meta:
        model = PlantillaEtiquetaHemocomponente
        fields = [
            "nombre",
            "activo",
            "titulo",
            "subtitulo",
            "logo",
            "texto_fenotipo_default",
            "texto_anticuerpos_default",
            "texto_serologia_titulo",
            "texto_advertencia",
            "texto_control_calidad",
            "texto_pie",
            "tipo_anticoagulante_fk",
            "temperatura_almacenamiento",
            "ancho_mm",
            "alto_mm",
        ]

        widgets = {
            "nombre": forms.TextInput(attrs={"class": "form-control"}),
            "titulo": forms.TextInput(attrs={"class": "form-control"}),
            "subtitulo": forms.TextInput(attrs={"class": "form-control"}),
            "logo": forms.ClearableFileInput(attrs={"class": "form-control"}),
            "texto_fenotipo_default": forms.TextInput(attrs={"class": "form-control"}),
            "texto_anticuerpos_default": forms.TextInput(attrs={"class": "form-control"}),
            "texto_serologia_titulo": forms.TextInput(attrs={"class": "form-control"}),
            "texto_advertencia": forms.Textarea(attrs={"class": "form-control", "rows": 5}),
            "texto_control_calidad": forms.TextInput(attrs={"class": "form-control"}),
            "texto_pie": forms.TextInput(attrs={"class": "form-control"}),
            "tipo_anticoagulante_fk": forms.Select(attrs={"class": "form-control"}),
            "temperatura_almacenamiento": forms.TextInput(attrs={"class": "form-control"}),
            "ancho_mm": forms.NumberInput(attrs={"class": "form-control", "step": "0.01"}),
            "alto_mm": forms.NumberInput(attrs={"class": "form-control", "step": "0.01"}),
            "activo": forms.CheckboxInput(attrs={"class": "form-check-input"}),
        }


from configuracion.models import BloqueEtiquetaHemocomponente


class BloqueEtiquetaHemocomponenteForm(forms.ModelForm):
    class Meta:
        model = BloqueEtiquetaHemocomponente
        fields = [
            "nombre",
            "activo",
            "orden",
            "tipo_bloque",
            "campo_origen",
            "texto_fijo",
            "x_mm",
            "y_mm",
            "ancho_mm",
            "alto_mm",
            "tamano_fuente",
            "negrita",
            "alineacion",
            "mostrar_borde",
            "barcode_altura_mm",
            "barcode_grosor",
        ]

        widgets = {
            "nombre": forms.TextInput(attrs={"class": "form-control"}),
            "activo": forms.CheckboxInput(attrs={"class": "form-check-input"}),
            "orden": forms.NumberInput(attrs={"class": "form-control"}),

            "tipo_bloque": forms.Select(attrs={"class": "form-control"}),
            "campo_origen": forms.Select(attrs={"class": "form-control"}),
            "texto_fijo": forms.Textarea(attrs={"class": "form-control", "rows": 3}),

            "x_mm": forms.NumberInput(attrs={"class": "form-control", "step": "0.01"}),
            "y_mm": forms.NumberInput(attrs={"class": "form-control", "step": "0.01"}),
            "ancho_mm": forms.NumberInput(attrs={"class": "form-control", "step": "0.01"}),
            "alto_mm": forms.NumberInput(attrs={"class": "form-control", "step": "0.01"}),

            "tamano_fuente": forms.NumberInput(attrs={"class": "form-control"}),
            "negrita": forms.CheckboxInput(attrs={"class": "form-check-input"}),
            "alineacion": forms.Select(attrs={"class": "form-control"}),
            "mostrar_borde": forms.CheckboxInput(attrs={"class": "form-check-input"}),

            "barcode_altura_mm": forms.NumberInput(attrs={"class": "form-control", "step": "0.01"}),
            "barcode_grosor": forms.NumberInput(attrs={"class": "form-control", "step": "0.01"}),
        }

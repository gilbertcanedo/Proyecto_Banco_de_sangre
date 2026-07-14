from django import forms

from despachos_pacientes.models import (
    Hospital,
    TipoPaciente,
    EntregaPaciente,
    EntregaPacienteDetalle,
    ReservaHemocomponente,
)
from personal.models import PersonalResponsable


class HospitalForm(forms.ModelForm):
    class Meta:
        model = Hospital
        fields = ["nombre", "ubicacion", "numero"]
        widgets = {
            "nombre":    forms.TextInput(attrs={"class": "form-control"}),
            "ubicacion": forms.TextInput(attrs={"class": "form-control"}),
            "numero":    forms.TextInput(attrs={"class": "form-control"}),
        }
        labels = {
            "nombre":    "Nombre del Hospital",
            "ubicacion": "Ubicación / Dirección",
            "numero":    "Teléfono / Contacto",
        }


class TipoPacienteForm(forms.ModelForm):
    class Meta:
        model = TipoPaciente
        fields = ["nombre", "caracteristica"]
        widgets = {
            "nombre":         forms.TextInput(attrs={"class": "form-control"}),
            "caracteristica": forms.Textarea(attrs={"class": "form-control", "rows": 3}),
        }
        labels = {
            "nombre":         "Nombre del Tipo de Paciente",
            "caracteristica": "Características / Descripción",
        }


class EntregaPacienteForm(forms.ModelForm):
    tipo_cambio_moneda_oficial = forms.DecimalField(
        max_digits=10,
        decimal_places=4,
        required=True,
        widget=forms.TextInput(attrs={"class": "form-control", "placeholder": "Ej: 6.96"}),
        label="Tipo de Cambio (USD → Bs)",
        help_text="Factor de conversión USD → Bolivianos",
    )

    class Meta:
        model = EntregaPaciente
        fields = [
            "numero_solicitud",
            "fecha_entrega",
            "hora_entrega",
            "nombre_paciente",
            "documento",
            "hospital_fk",
            "tipo_paciente_fk",
            "tipo_cambio_moneda_oficial",
        ]
        widgets = {
            "numero_solicitud": forms.NumberInput(attrs={"class": "form-control"}),
            "fecha_entrega":    forms.DateInput(attrs={"class": "form-control", "type": "date"}),
            "hora_entrega":     forms.TimeInput(attrs={"class": "form-control", "type": "time"}),
            "nombre_paciente":  forms.TextInput(attrs={"class": "form-control"}),
            "documento":        forms.TextInput(attrs={"class": "form-control"}),
            "hospital_fk":      forms.Select(attrs={"class": "form-control"}),
            "tipo_paciente_fk": forms.Select(attrs={"class": "form-control"}),
        }
        labels = {
            "numero_solicitud": "N° de Solicitud",
            "fecha_entrega":    "Fecha de Entrega",
            "hora_entrega":     "Hora de Entrega",
            "nombre_paciente":  "Nombre del Paciente",
            "documento":        "Documento de Identidad",
            "hospital_fk":      "Hospital de Origen",
            "tipo_paciente_fk": "Tipo de Paciente",
        }


class EntregaPacienteDetalleForm(forms.ModelForm):
    class Meta:
        model = EntregaPacienteDetalle
        fields = ["tipo_hemocomponente_fk", "grupo_sanguineo_fk", "cantidad_solicitada"]
        widgets = {
            "tipo_hemocomponente_fk": forms.Select(attrs={"class": "form-control"}),
            "grupo_sanguineo_fk":     forms.Select(attrs={"class": "form-control"}),
            "cantidad_solicitada":    forms.NumberInput(attrs={"class": "form-control", "min": 1}),
        }
        labels = {
            "tipo_hemocomponente_fk": "Tipo de Hemocomponente",
            "grupo_sanguineo_fk":     "Grupo Sanguíneo",
            "cantidad_solicitada":    "Cantidad Solicitada",
        }


class ResponsableSelectForm(forms.Form):
    """Selección de PersonalResponsable para la pantalla de escaneo."""
    responsable = forms.ModelChoiceField(
        queryset=PersonalResponsable.objects.all().order_by("nombre"),
        required=True,
        widget=forms.Select(attrs={"class": "form-control"}),
        label="Responsable de Registro",
        empty_label="— Seleccione responsable —",
    )


class AnulacionEntregaPacienteForm(forms.Form):
    motivo_anulacion = forms.CharField(
        widget=forms.Textarea(attrs={"class": "form-control", "rows": 3,
                                    "placeholder": "Ingrese el motivo de anulación..."}),
        label="Motivo de Anulación",
        required=True,
    )


class ReservaHemocomponenteForm(forms.ModelForm):
    class Meta:
        model = ReservaHemocomponente
        fields = ["nombre_paciente", "documento_paciente", "observacion", "usuario_responsable_fk"]
        widgets = {
            "nombre_paciente":       forms.TextInput(attrs={"class": "form-control"}),
            "documento_paciente":    forms.TextInput(attrs={"class": "form-control"}),
            "observacion":           forms.Textarea(attrs={"class": "form-control", "rows": 2}),
            "usuario_responsable_fk": forms.Select(attrs={"class": "form-control"}),
        }
        labels = {
            "nombre_paciente":       "Nombre del Paciente",
            "documento_paciente":    "Documento",
            "observacion":           "Observaciones",
            "usuario_responsable_fk": "Responsable",
        }

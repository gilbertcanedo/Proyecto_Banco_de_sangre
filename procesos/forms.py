from django import forms
from .models import Donacion
from donantes.models import Donante
from django import forms
from .models import CitacionDonante
from django import forms
from .models import TamizajePreLaboratorio
from .models import TamizajeClinica
from .models import Extraccion



class DonacionForm(forms.ModelForm):
    donante_fk = forms.ModelChoiceField(
        queryset=Donante.objects.select_related(
            'estado_donante_fk'
        ).all(),
        label="Donante",
        widget=forms.Select(attrs={
            'class': 'form-control'
        })
    )

    class Meta:
        model = Donacion
        fields = [
            'donante_fk',
            'tipo_donacion_fk',
            'centro_donacion_fk',
            'citacion',
            'extraccion_previa_serologia',
            'fecha',
        ]

        widgets = {
            'tipo_donacion_fk': forms.Select(attrs={'class': 'form-control'}),
            'centro_donacion_fk': forms.Select(attrs={'class': 'form-control'}),
            'fecha': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date'
            }),
            'citacion': forms.CheckboxInput(attrs={'class': 'flat'}),
            'extraccion_previa_serologia': forms.CheckboxInput(attrs={'class': 'flat'}),
        }


class CitacionDonanteForm(forms.ModelForm):
    class Meta:
        model = CitacionDonante
        fields = [
            'numero_pedido_donacion',
            'fecha_citacion',
            'nombre_paciente',
            'unidad_transfusional_fk',
            'cantidad_hemocomponentes',
            'grupo_sanguineo_fk',
        ]

        widgets = {
            'numero_pedido_donacion': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ingrese número de pedido'
            }),
            'fecha_citacion': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date'
            }),
            'nombre_paciente': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Nombre del paciente'
            }),
            'unidad_transfusional_fk': forms.Select(attrs={
                'class': 'form-control select2'
            }),
            'cantidad_hemocomponentes': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': '1'
            }),
            'grupo_sanguineo_fk': forms.Select(attrs={
                'class': 'form-control select2'
            }),
        }

class TamizajePreLaboratorioForm(forms.ModelForm):
    class Meta:
        model = TamizajePreLaboratorio
        fields = [
            'fecha_registro',
            'hematocrito',
            'hemoglobina',
            'sulfato_cobre',
            'numero_muestras',
            'grupo_sanguineo_fk',
            'resultado_dudoso',
        ]

        widgets = {
            'fecha_registro': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date'
            }),
            'hematocrito': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.01'
            }),
            'hemoglobina': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.01'
            }),
            'sulfato_cobre': forms.CheckboxInput(attrs={
                'class': 'flat'
            }),
            'numero_muestras': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': '1'
            }),
            'grupo_sanguineo_fk': forms.Select(attrs={
                'class': 'form-control select2'
            }),
            'resultado_dudoso': forms.CheckboxInput(attrs={
                'class': 'flat'
            }),
        }



class TamizajeClinicaForm(forms.ModelForm):
    class Meta:
        model = TamizajeClinica
        fields = [
            'fecha_registro',
            'cuestionario_fk',
            'ha_donado_antes',
            'en_el_banco_sangre',
            'fecha_de_esa_donacion',
            'apariencia',
            'inspeccion_brazos',
            'actividad_arriesgada',
            'temperatura_donante',
            'peso',
            'talla',
            'pulso',
            'presion_arterial_sistolica',
            'presion_diastolica',
            'comentario',
        ]

        widgets = {
            'fecha_registro': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date'
            }),
            'cuestionario_fk': forms.Select(attrs={
                'class': 'form-control select2'
            }),
            'ha_donado_antes': forms.CheckboxInput(attrs={
                'class': 'flat'
            }),
            'en_el_banco_sangre': forms.CheckboxInput(attrs={
                'class': 'flat'
            }),
            'fecha_de_esa_donacion': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date'
            }),
            'apariencia': forms.Select(attrs={
                'class': 'form-control'
            }),
            'inspeccion_brazos': forms.Select(attrs={
                'class': 'form-control'
            }),
            'actividad_arriesgada': forms.CheckboxInput(attrs={
                'class': 'flat'
            }),
            'temperatura_donante': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.01'
            }),
            'peso': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.01'
            }),
            'talla': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.01'
            }),
            'pulso': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': '1'
            }),
            'presion_arterial_sistolica': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': '1'
            }),
            'presion_diastolica': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': '1'
            }),
            'comentario': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3
            }),
        }


from .models import Extraccion


class ExtraccionForm(forms.ModelForm):
    class Meta:
        model = Extraccion
        fields = [
            'codigo_unico',
            'fecha_extraccion',
            'hora_extraccion_inicio',
            'hora_extraccion_final',
            'duracion',
            'brazo',
            'reacciones',
            'tipo_reaccion_fk',
            'resultado_fk',
            'bolsa_produccion_fk',
            'numero_tubuladura',
            'lote',
            'observacion',
            'peso_extracto',
            'refrigerio',
            'incentivo',
        ]

        widgets = {
            'codigo_unico': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Código único de extracción'
            }),
            'fecha_extraccion': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date'
            }),
            'hora_extraccion_inicio': forms.TimeInput(attrs={
                'class': 'form-control',
                'type': 'time'
            }),
            'hora_extraccion_final': forms.TimeInput(attrs={
                'class': 'form-control',
                'type': 'time'
            }),
            'duracion': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': '1'
            }),
            'brazo': forms.CheckboxInput(attrs={'class': 'flat'}),
            'reacciones': forms.CheckboxInput(attrs={'class': 'flat'}),
            'tipo_reaccion_fk': forms.Select(attrs={
                'class': 'form-control select2'
            }),
            'resultado_fk': forms.Select(attrs={
                'class': 'form-control select2'
            }),
            'bolsa_produccion_fk': forms.Select(attrs={
                'class': 'form-control select2'
            }),
            'numero_tubuladura': forms.TextInput(attrs={
                'class': 'form-control'
            }),
            'lote': forms.TextInput(attrs={
                'class': 'form-control'
            }),
            'observacion': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3
            }),
            'peso_extracto': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.01'
            }),
            'refrigerio': forms.CheckboxInput(attrs={'class': 'flat'}),
            'incentivo': forms.CheckboxInput(attrs={'class': 'flat'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # Estos campos son BooleanField(default=False) sin blank=True en el
        # modelo, por lo que Django los genera como required=True. Para un
        # checkbox eso invalida todo el formulario si queda sin marcar (su
        # estado normal/por defecto), bloqueando el registro de Extracción
        # con un error genérico aunque el resto de los datos sea correcto.
        for campo in ('brazo', 'reacciones', 'refrigerio', 'incentivo'):
            self.fields[campo].required = False

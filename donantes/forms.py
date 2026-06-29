from django import forms
from .models import Donante


class DonanteForm(forms.ModelForm):
    class Meta:
        model = Donante
        fields = [
            'codigo_donante',
            'nombre',
            'apellido_paterno',
            'apellido_materno',
            'sexo',
            'tipo_documento_fk',
            'numero_documento',
            'estado_civil_fk',
            'lugar_nacimiento_fk',
            'fecha',
            'edad',
            'ocupacion_fk',
            'grado_educacion_fk',
            'club_donacion_fk',
            'direccion_vivienda_fk',
            'direccion_barrio',
            'descripcion_direccion',
            'telefono_domicilio',
            'celular',
            'telefono_trabajo',
            'descripcion_trabajo',
            'estado_donante_fk',
            'usuario_registro_fk',
        ]

        widgets = {
            'codigo_donante': forms.TextInput(attrs={'class': 'form-control'}),
            'nombre': forms.TextInput(attrs={'class': 'form-control'}),
            'apellido_paterno': forms.TextInput(attrs={'class': 'form-control'}),
            'apellido_materno': forms.TextInput(attrs={'class': 'form-control'}),
            'sexo': forms.Select(attrs={'class': 'form-control select2'}),
            'tipo_documento_fk': forms.Select(attrs={'class': 'form-control select2'}),
            'numero_documento': forms.TextInput(attrs={'class': 'form-control'}),
            'estado_civil_fk': forms.Select(attrs={'class': 'form-control select2'}),
            'lugar_nacimiento_fk': forms.Select(attrs={'class': 'form-control select2'}),
            'fecha': forms.DateInput(
                    format='%Y-%m-%d',
                    attrs={
                        'class': 'form-control',
                        'type': 'date'
                    }
                ),
            'edad': forms.NumberInput(attrs={'class': 'form-control'}),
            'ocupacion_fk': forms.Select(attrs={'class': 'form-control select2'}),
            'grado_educacion_fk': forms.Select(attrs={'class': 'form-control select2'}),
            'club_donacion_fk': forms.Select(attrs={'class': 'form-control select2'}),
            'direccion_vivienda_fk': forms.Select(attrs={'class': 'form-control select2'}),
            'direccion_barrio': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
            'descripcion_direccion': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
            'telefono_domicilio': forms.TextInput(attrs={'class': 'form-control'}),
            'celular': forms.TextInput(attrs={'class': 'form-control'}),
            'telefono_trabajo': forms.TextInput(attrs={'class': 'form-control'}),
            'descripcion_trabajo': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
            'estado_donante_fk': forms.Select(attrs={'class': 'form-control select2'}),
            'usuario_registro_fk': forms.Select(attrs={'class': 'form-control select2'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        if 'usuario_registro_fk' in self.fields:
            self.fields['usuario_registro_fk'].widget.attrs.update({
                'readonly': 'readonly',
                'disabled': 'disabled'
            })    
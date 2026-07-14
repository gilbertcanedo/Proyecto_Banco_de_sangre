from django import forms
from .models import TipoHemocomponente, HemocomponenteCosto, StockHemocomponente


class TipoHemocomponenteForm(forms.ModelForm):
    class Meta:
        model = TipoHemocomponente
        fields = ['codigo', 'descripcion', 'caracteristica', 'vence', 'tipo_tiempo_fk', 'temperatura']
        widgets = {
            'codigo': forms.TextInput(attrs={
                'class': 'form-control form-control-sm', 'placeholder': 'Ej: ST',
            }),
            'descripcion': forms.TextInput(attrs={
                'class': 'form-control form-control-sm',
                'placeholder': 'Descripción del hemocomponente',
            }),
            'caracteristica': forms.Textarea(attrs={
                'class': 'form-control form-control-sm', 'rows': 2,
            }),
            'vence': forms.NumberInput(attrs={
                'class': 'form-control form-control-sm', 'min': 0,
            }),
            'tipo_tiempo_fk': forms.Select(attrs={
                'class': 'form-control form-control-sm',
            }),
            'temperatura': forms.NumberInput(attrs={
                'class': 'form-control form-control-sm no-spinner', 'step': 'any',
            }),
        }

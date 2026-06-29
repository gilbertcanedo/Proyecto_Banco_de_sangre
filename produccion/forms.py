from django import forms
from .models import CodigoBarraPadre


class CodigoBarraPadreForm(forms.ModelForm):
    class Meta:
        model = CodigoBarraPadre
        fields = [
            'codigo',
        ]

        widgets = {
            'codigo': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Escanee, escriba o genere el código de barra padre',
                'autocomplete': 'off',
                'autofocus': 'autofocus'
            }),
        }
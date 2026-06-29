from django import forms
from .models import LaboratorioInmunohematologia
from .models import (
    LaboratorioInmunohematologiaDetalle1,
    LaboratorioInmunohematologiaDetalle2
)


class LaboratorioInmunohematologiaForm(forms.ModelForm):
    class Meta:
        model = LaboratorioInmunohematologia
        fields = [
            'fecha_registro',
            'grupo_abo_directo_fk',
            'factor_rh_directo_fk',
            'resultado_dl_directo_fk',
            'grupo_abo_indirecto_fk',
            'factor_rh_indirecto_fk',
            'resultado_dl_indirecto_fk',
            'grupo_sanguineo_fk',
            'verificacion_por_tamizaje',
            'numero_muestra',
        ]

        widgets = {
            'fecha_registro': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date'
            }),
            'grupo_abo_directo_fk': forms.Select(attrs={
                'class': 'form-control select2'
            }),
            'factor_rh_directo_fk': forms.Select(attrs={
                'class': 'form-control select2'
            }),
            'resultado_dl_directo_fk': forms.Select(attrs={
                'class': 'form-control select2'
            }),
            'grupo_abo_indirecto_fk': forms.Select(attrs={
                'class': 'form-control select2'
            }),
            'factor_rh_indirecto_fk': forms.Select(attrs={
                'class': 'form-control select2'
            }),
            'resultado_dl_indirecto_fk': forms.Select(attrs={
                'class': 'form-control select2'
            }),
            'grupo_sanguineo_fk': forms.Select(attrs={
                'class': 'form-control select2'
            }),
            'verificacion_por_tamizaje': forms.CheckboxInput(attrs={
                'class': 'flat'
            }),
            'numero_muestra': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Número de muestra'
            }),
        }



class LaboratorioInmunohematologiaDetalle1Form(forms.ModelForm):
    class Meta:
        model = LaboratorioInmunohematologiaDetalle1
        fields = [
            'pruebas_laboratorio_fk',
            'reactivo_fk',
            'subgrupo_sanguineo_fk',
            'indicaciones',
        ]

        widgets = {
            'pruebas_laboratorio_fk': forms.Select(attrs={
                'class': 'form-control select2'
            }),
            'reactivo_fk': forms.Select(attrs={
                'class': 'form-control select2'
            }),
            'subgrupo_sanguineo_fk': forms.Select(attrs={
                'class': 'form-control select2'
            }),
            'indicaciones': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3
            }),
        }


class LaboratorioInmunohematologiaDetalle2Form(forms.ModelForm):
    class Meta:
        model = LaboratorioInmunohematologiaDetalle2
        fields = [
            'pruebas_laboratorio_fk',
            'reactivo_fk',
            'anticuerpos_irregulares_fk',
            'indicaciones',
        ]

        widgets = {
            'pruebas_laboratorio_fk': forms.Select(attrs={
                'class': 'form-control select2'
            }),
            'reactivo_fk': forms.Select(attrs={
                'class': 'form-control select2'
            }),
            'anticuerpos_irregulares_fk': forms.Select(attrs={
                'class': 'form-control select2'
            }),
            'indicaciones': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3
            }),
        }


class LaboratorioInmunohematologiaEditarForm(forms.ModelForm):
    class Meta:
        model = LaboratorioInmunohematologia
        fields = [
            'fecha_registro',
            'grupo_abo_directo_fk',
            'factor_rh_directo_fk',
            'resultado_dl_directo_fk',
            'grupo_abo_indirecto_fk',
            'factor_rh_indirecto_fk',
            'resultado_dl_indirecto_fk',
            'grupo_sanguineo_fk',
            'verificacion_por_tamizaje',
            'numero_muestra',
        ]

        widgets = {
            'fecha_registro': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date'
            }),
            'grupo_abo_directo_fk': forms.Select(attrs={
                'class': 'form-control select2'
            }),
            'factor_rh_directo_fk': forms.Select(attrs={
                'class': 'form-control select2'
            }),
            'resultado_dl_directo_fk': forms.Select(attrs={
                'class': 'form-control select2'
            }),
            'grupo_abo_indirecto_fk': forms.Select(attrs={
                'class': 'form-control select2'
            }),
            'factor_rh_indirecto_fk': forms.Select(attrs={
                'class': 'form-control select2'
            }),
            'resultado_dl_indirecto_fk': forms.Select(attrs={
                'class': 'form-control select2'
            }),
            'grupo_sanguineo_fk': forms.Select(attrs={
                'class': 'form-control select2'
            }),
            'verificacion_por_tamizaje': forms.CheckboxInput(attrs={
                'class': 'flat'
            }),
            'numero_muestra': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Número de muestra'
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        if self.instance and self.instance.fecha_registro:
            self.initial["fecha_registro"] = self.instance.fecha_registro.strftime("%Y-%m-%d")

    def _post_clean(self):
        """
        Sobrescribimos esto para que en edición NO ejecute full_clean()
        del modelo, porque el modelo valida etapa habilitada.
        """
        pass

    def save(self, commit=True):
        instance = super().save(commit=False)

        if commit:
            instance.__class__.objects.filter(pk=instance.pk).update(
                fecha_registro=instance.fecha_registro,
                grupo_abo_directo_fk=instance.grupo_abo_directo_fk,
                factor_rh_directo_fk=instance.factor_rh_directo_fk,
                resultado_dl_directo_fk=instance.resultado_dl_directo_fk,
                grupo_abo_indirecto_fk=instance.grupo_abo_indirecto_fk,
                factor_rh_indirecto_fk=instance.factor_rh_indirecto_fk,
                resultado_dl_indirecto_fk=instance.resultado_dl_indirecto_fk,
                grupo_sanguineo_fk=instance.grupo_sanguineo_fk,
                verificacion_por_tamizaje=instance.verificacion_por_tamizaje,
                numero_muestra=instance.numero_muestra,
            )

        return instance     
    


class LaboratorioInmunohematologiaDetalle1Form(forms.ModelForm):
    class Meta:
        model = LaboratorioInmunohematologiaDetalle1
        fields = [
            'pruebas_laboratorio_fk',
            'reactivo_fk',
            'subgrupo_sanguineo_fk',
            'indicaciones',
        ]

        widgets = {
            'pruebas_laboratorio_fk': forms.Select(attrs={
                'class': 'form-control select2'
            }),
            'reactivo_fk': forms.Select(attrs={
                'class': 'form-control select2'
            }),
            'subgrupo_sanguineo_fk': forms.Select(attrs={
                'class': 'form-control select2'
            }),
            'indicaciones': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3
            }),
        }


class LaboratorioInmunohematologiaDetalle2Form(forms.ModelForm):
    class Meta:
        model = LaboratorioInmunohematologiaDetalle2
        fields = [
            'pruebas_laboratorio_fk',
            'reactivo_fk',
            'anticuerpos_irregulares_fk',
            'indicaciones',
        ]

        widgets = {
            'pruebas_laboratorio_fk': forms.Select(attrs={
                'class': 'form-control select2'
            }),
            'reactivo_fk': forms.Select(attrs={
                'class': 'form-control select2'
            }),
            'anticuerpos_irregulares_fk': forms.Select(attrs={
                'class': 'form-control select2'
            }),
            'indicaciones': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3
            }),
        }    
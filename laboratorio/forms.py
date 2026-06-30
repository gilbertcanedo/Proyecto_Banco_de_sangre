from django import forms
from django.forms.models import construct_instance
from .models import LaboratorioInmunohematologia
from .models import (
    LaboratorioInmunohematologiaDetalle1,
    LaboratorioInmunohematologiaDetalle2
)
from .models import LaboratorioInmunoserologia
from .models import TamizajeSerologico
from .models import RectificarGrupoSanguineo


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

        # El modelo no marca este campo como blank=True, por lo que Django lo
        # genera como required=True. Para un BooleanField eso invalida el
        # formulario completo cuando el checkbox queda sin marcar, impidiendo
        # guardar también el resto de los campos (fecha_registro, grupo_sanguineo_fk, etc).
        self.fields["verificacion_por_tamizaje"].required = False

    def _post_clean(self):
        """
        Copiamos cleaned_data a self.instance (igual que el _post_clean original)
        pero SIN llamar a instance.full_clean(), porque el modelo valida que la
        etapa esté HABILITADA y en modo edición eso no debe revalidarse.
        """
        self.instance = construct_instance(
            self, self.instance, self._meta.fields, self._meta.exclude
        )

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


class LaboratorioInmunoserologiaForm(forms.ModelForm):
    class Meta:
        model = LaboratorioInmunoserologia
        fields = ['fecha_registro']

        widgets = {
            'fecha_registro': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date'
            }),
        }


class LaboratorioInmunoserologiaEditarForm(forms.ModelForm):
    class Meta:
        model = LaboratorioInmunoserologia
        fields = ['fecha_registro']

        widgets = {
            'fecha_registro': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date'
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        if self.instance and self.instance.fecha_registro:
            self.initial["fecha_registro"] = self.instance.fecha_registro.strftime("%Y-%m-%d")

    def _post_clean(self):
        """
        Igual que LaboratorioInmunohematologiaEditarForm: construimos la instancia
        con cleaned_data pero SIN ejecutar instance.full_clean(), porque el modelo
        valida que la etapa esté HABILITADA y en modo edición eso no debe revalidarse.
        """
        self.instance = construct_instance(
            self, self.instance, self._meta.fields, self._meta.exclude
        )


class TamizajeSerologicoForm(forms.ModelForm):
    class Meta:
        model = TamizajeSerologico
        fields = ['fecha_registro']

        widgets = {
            'fecha_registro': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date'
            }),
        }


class TamizajeSerologicoEditarForm(forms.ModelForm):
    class Meta:
        model = TamizajeSerologico
        fields = ['fecha_registro']

        widgets = {
            'fecha_registro': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date'
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        if self.instance and self.instance.fecha_registro:
            self.initial["fecha_registro"] = self.instance.fecha_registro.strftime("%Y-%m-%d")

    def _post_clean(self):
        """
        En edición no se debe revalidar que la etapa esté HABILITADA (el
        modelo lo hace en full_clean()/clean()), porque al editar la etapa
        ya puede estar COMPLETADA o RECHAZADA.
        """
        self.instance = construct_instance(
            self, self.instance, self._meta.fields, self._meta.exclude
        )


class RectificarGrupoSanguineoEditarForm(forms.ModelForm):
    """
    Edición administrativa de una rectificación ya registrada: solo permite
    corregir quién fue el usuario_responsable_fk. No expone grupo_original_fk,
    grupo_corregido_fk, laboratorio_inmunohematologia_fk, aprobado ni
    fecha_aprobacion, para no alterar la trazabilidad de la rectificación.
    """
    class Meta:
        model = RectificarGrupoSanguineo
        fields = ['usuario_responsable_fk']

        widgets = {
            'usuario_responsable_fk': forms.Select(attrs={
                'class': 'form-control select2'
            }),
        }

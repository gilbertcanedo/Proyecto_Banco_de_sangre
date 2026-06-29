from django.db import models

# Create your models here.
from django.db import models
from procesos.models import Donacion, Extraccion


class LaboratorioInmunohematologia(models.Model):
    donacion_fk = models.ForeignKey(Donacion, on_delete=models.CASCADE, blank=True, null=True)
    fecha_registro = models.DateField(blank=True, null=True)
    grupo_abo_directo_fk = models.ForeignKey('base.GrupoABO', on_delete=models.CASCADE, blank=True, null=True, related_name='directo_abo')
    factor_rh_directo_fk = models.ForeignKey('base.FactorRH', on_delete=models.CASCADE, blank=True, null=True, related_name='directo_rh')
    resultado_dl_directo_fk = models.ForeignKey('base.FactorRH', on_delete=models.CASCADE, blank=True, null=True, related_name='resultado_directo')
    grupo_abo_indirecto_fk = models.ForeignKey('base.GrupoABO', on_delete=models.CASCADE, blank=True, null=True, related_name='indirecto_abo')
    factor_rh_indirecto_fk = models.ForeignKey('base.FactorRH', on_delete=models.CASCADE, blank=True, null=True, related_name='indirecto_rh')
    resultado_dl_indirecto_fk = models.ForeignKey('base.FactorRH', on_delete=models.CASCADE, blank=True, null=True, related_name='resultado_indirecto')
    grupo_sanguineo_fk = models.ForeignKey('base.GrupoSanguineo', on_delete=models.CASCADE, blank=True, null=True)
    verificacion_por_tamizaje = models.BooleanField(default=True)
    numero_muestra = models.CharField(max_length=50, blank=True, null=True)

    class Meta:        
        db_table = 'laboratorio_inmunohematologia'
        verbose_name = 'Laboratorio Inmunohematologia'
        verbose_name_plural = 'Laboratorio Inmunohematologia'

    def __str__(self):  # ← AGREGA ESTO
        return f"Inmunohematologia {self.id} - {self.donacion_fk} - {self.fecha_registro}" 

    def clean(self):
        from procesos.services.flujo_donacion import validar_modelo_por_etapa

        if self.donacion_fk:
            validar_modelo_por_etapa(
                self.donacion_fk,
                "LABORATORIO INMUNOHEMATOLOGIA"
            )

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)   


class LaboratorioInmunohematologiaDetalle1(models.Model):
    laboratorio_inmunohematologia_fk = models.ForeignKey(LaboratorioInmunohematologia, on_delete=models.CASCADE, blank=True, null=True)
    pruebas_laboratorio_fk = models.ForeignKey('base.PruebasLaboratorio', on_delete=models.CASCADE, blank=True, null=True)
    reactivo_fk = models.ForeignKey('base.Reactivo', on_delete=models.CASCADE, blank=True, null=True)
    subgrupo_sanguineo_fk = models.ForeignKey('base.SubgrupoSanguineo', on_delete=models.CASCADE, blank=True, null=True)
    indicaciones = models.TextField(blank=True, null=True)

    class Meta:        
        db_table = 'laboratorio_inmunohematologia_detalle_1'
        verbose_name = 'Detalle Inmunohematologia 1'
        verbose_name_plural = 'Detalles Inmunohematologia 1'


class LaboratorioInmunohematologiaDetalle2(models.Model):
    laboratorio_inmunohematologia_fk = models.ForeignKey(LaboratorioInmunohematologia, on_delete=models.CASCADE, blank=True, null=True)
    pruebas_laboratorio_fk = models.ForeignKey('base.PruebasLaboratorio', on_delete=models.CASCADE, blank=True, null=True)
    reactivo_fk = models.ForeignKey('base.Reactivo', on_delete=models.CASCADE, blank=True, null=True)
    anticuerpos_irregulares_fk = models.ForeignKey('base.AnticuerposIrregulares', on_delete=models.CASCADE, blank=True, null=True)
    indicaciones = models.TextField(blank=True, null=True)

    class Meta:        
        db_table = 'laboratorio_inmunohematologia_detalle_2'
        verbose_name = 'Detalle Inmunohematologia 2'
        verbose_name_plural = 'Detalles Inmunohematologia 2'


class LaboratorioInmunoserologia(models.Model):
    donacion_fk = models.ForeignKey(Donacion, on_delete=models.CASCADE, blank=True, null=True)
    fecha_registro = models.DateField(blank=True, null=True)

    class Meta:        
        db_table = 'laboratorio_inmunoserologia'
        verbose_name = 'Laboratorio Inmunoserologia'
        verbose_name_plural = 'Laboratorio Inmunoserologia'

    def clean(self):
        from procesos.services.flujo_donacion import validar_modelo_por_etapa

        if self.donacion_fk:
            validar_modelo_por_etapa(
                self.donacion_fk,
                "LABORATORIO INMUNOSEROLOGIA"
            )

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)    


class LaboratorioInmunoserologiaDetalle(models.Model):
    laboratorio_inmunoserologia_fk = models.ForeignKey(LaboratorioInmunoserologia, on_delete=models.CASCADE, blank=True, null=True)
    patologia_fk = models.ForeignKey('base.Patologia', on_delete=models.CASCADE, blank=True, null=True)
    cantidad_muestras = models.IntegerField(blank=True, null=True)
    resultado_final = models.BooleanField(default=False)
    enviado_referencia = models.BooleanField(default=False)
    resultado_referencia = models.BooleanField(default=False)

    class Meta:        
        db_table = 'laboratorio_inmunoserologia_detalle'
        verbose_name = 'Detalle Inmunoserologia'
        verbose_name_plural = 'Detalles Inmunoserologia'


class TamizajeSerologico(models.Model):
    donacion_fk = models.ForeignKey(Donacion, on_delete=models.CASCADE, blank=True, null=True)
    extraccion_fk = models.ForeignKey(Extraccion, on_delete=models.CASCADE, blank=True, null=True)
    laboratorio_serologia_fk = models.IntegerField(blank=True, null=True)
    fecha_registro = models.DateField(blank=True, null=True)

    class Meta:        
        db_table = 'tamizaje_serologico'
        verbose_name = 'Tamizaje Serológico'
        verbose_name_plural = 'Tamizajes Serológicos'

    def clean(self):
        from procesos.services.flujo_donacion import validar_modelo_por_etapa

        if self.donacion_fk:
            validar_modelo_por_etapa(
                self.donacion_fk,
                "TAMIZAJE SEROLOGICO"
                )

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)    


class RectificarGrupoSanguineo(models.Model):
    donacion_fk = models.ForeignKey(Donacion, on_delete=models.CASCADE, blank=True, null=True)
    grupo_original_fk = models.ForeignKey('base.GrupoSanguineo', on_delete=models.CASCADE, blank=True, null=True, related_name='original')
    grupo_corregido_fk = models.ForeignKey('base.GrupoSanguineo', on_delete=models.CASCADE, blank=True, null=True, related_name='corregido')
    laboratorio_inmunohematologia_fk = models.ForeignKey(LaboratorioInmunohematologia, on_delete=models.CASCADE, blank=True, null=True)
    fecha_rectificacion = models.DateTimeField(auto_now_add=True)
    usuario_responsable_fk = models.ForeignKey('personal.PersonalResponsable', on_delete=models.CASCADE, blank=True, null=True)
    
    aprobado = models.BooleanField(default=False)
    fecha_aprobacion = models.DateTimeField(blank=True, null=True)


    class Meta:        
        db_table = 'rectificar_grupo_sanguineo'
        verbose_name = 'Rectificación de Grupo Sanguíneo'
        verbose_name_plural = 'Rectificaciones de Grupo Sanguíneo'
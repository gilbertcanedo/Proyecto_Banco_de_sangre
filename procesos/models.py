from django.db import models

# Create your models here.

class Cuestionario(models.Model):
    pregunta_1 = models.BooleanField(default=False)
    pregunta_2 = models.BooleanField(default=False)

    class Meta:        
        db_table = 'cuestionario'
        verbose_name = 'Cuestionario'
        verbose_name_plural = 'Cuestionarios'


class Donacion(models.Model):
    donante_fk = models.ForeignKey('donantes.Donante', on_delete=models.CASCADE, blank=True, null=True)
    tipo_donacion_fk = models.ForeignKey('centros.TipoDonacion', on_delete=models.CASCADE, blank=True, null=True)
    centro_donacion_fk = models.ForeignKey('centros.CentroDonacion', on_delete=models.CASCADE, blank=True, null=True)
    citacion = models.BooleanField(default=False)
    extraccion_previa_serologia = models.BooleanField(default=False)
    fecha = models.DateField(blank=True, null=True)
    etapa_fk = models.ForeignKey('base.Etapa', on_delete=models.CASCADE)
    estado_donacion_fk = models.ForeignKey('base.EstadoDonacion', on_delete=models.CASCADE)

    class Meta:
        db_table = 'donacion'
        verbose_name = 'Donación'
        verbose_name_plural = 'Donaciones'
        indexes = [
            models.Index(fields=['fecha'], name='idx_donacion_fecha'),
        ]

    def __str__(self):
        return f"Donación {self.id} - Donante: {self.donante_fk}"
    
    def clean(self):
        from procesos.services.flujo_donacion import validar_donante_puede_donar

        # Solo validar al crear una nueva donación
        if self.pk is None and self.donante_fk:
            validar_donante_puede_donar(self.donante_fk)

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)        

class DonacionEtapaControl(models.Model):
    ESTADO_CHOICES = [
        ('HABILITADA', 'Habilitada'),
        ('COMPLETADA', 'Completada'),
        ('BLOQUEADA', 'Bloqueada'),
        ('RECHAZADA', 'Rechazada'),
    ]

    donacion_fk = models.ForeignKey(
        'procesos.Donacion',
        on_delete=models.CASCADE,
        related_name='etapas_control'
    )

    etapa_fk = models.ForeignKey(
        'base.Etapa',
        on_delete=models.PROTECT
    )

    estado = models.CharField(
        max_length=20,
        choices=ESTADO_CHOICES,
        default='HABILITADA'
    )

    fecha_habilitacion = models.DateTimeField(auto_now_add=True)
    fecha_completado = models.DateTimeField(blank=True, null=True)

    class Meta:
        db_table = 'donacion_etapa_control'
        constraints = [
            models.UniqueConstraint(
                fields=['donacion_fk', 'etapa_fk'],
                name='unique_donacion_etapa_control'
            )
        ]

    def __str__(self):
        return f"{self.donacion_fk} - {self.etapa_fk} - {self.estado}"        


class CitacionDonante(models.Model):
    donacion_fk = models.ForeignKey(Donacion, on_delete=models.CASCADE, blank=True, null=True)
    numero_pedido_donacion = models.CharField(max_length=30,unique=True,blank=True,null=True)
    fecha_citacion = models.DateField(blank=True, null=True)
    nombre_paciente = models.CharField(max_length=100, blank=True, null=True)
    unidad_transfusional_fk = models.ForeignKey('centros.UnidadTransfusional', on_delete=models.CASCADE, blank=True, null=True)
    cantidad_hemocomponentes = models.IntegerField(blank=True, null=True)
    grupo_sanguineo_fk = models.ForeignKey('base.GrupoSanguineo', on_delete=models.CASCADE, blank=True, null=True)

    class Meta:        
        db_table = 'citacion_donante'
        verbose_name = 'Citación de Donante'
        verbose_name_plural = 'Citaciones de Donantes'


class TamizajePreLaboratorio(models.Model):
    donacion_fk = models.ForeignKey(Donacion, on_delete=models.CASCADE, blank=True, null=True)
    fecha_registro = models.DateField(blank=True, null=True)
    hematocrito = models.DecimalField(max_digits=5, decimal_places=2, blank=True, null=True)
    hemoglobina = models.DecimalField(max_digits=5, decimal_places=2, blank=True, null=True)
    sulfato_cobre = models.BooleanField(default=False)
    numero_muestras = models.IntegerField(blank=True, null=True)
    grupo_sanguineo_fk = models.ForeignKey('base.GrupoSanguineo', on_delete=models.CASCADE, blank=True, null=True)
    resultado_dudoso = models.BooleanField(default=False)

    class Meta:        
        db_table = 'tamizaje_pre_laboratorio'
        verbose_name = 'Tamizaje Pre Laboratorio'
        verbose_name_plural = 'Tamizajes Pre Laboratorio'

    def clean(self):
        from procesos.services.flujo_donacion import validar_modelo_por_etapa

        if self.donacion_fk:
            validar_modelo_por_etapa(
                self.donacion_fk,
                "TAMIZAJE PRE-LABORATORIAL"
            )    

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)        


class TamizajeClinica(models.Model):
    APARIENCIA_CHOICES = [
        ('BUENA', 'Buena'),
        ('REGULAR', 'Regular'),
        ('MALA', 'Mala'),
    ]
    INSPECCION_CHOICES = [
        ('NORMAL', 'Normal'),
        ('ANORMAL', 'Anormal'),
    ]

    donacion_fk = models.ForeignKey(Donacion, on_delete=models.CASCADE, blank=True, null=True)
    fecha_registro = models.DateField(blank=True, null=True)
    cuestionario_fk = models.ForeignKey(Cuestionario, on_delete=models.CASCADE, blank=True, null=True)
    ha_donado_antes = models.BooleanField(default=False)
    en_el_banco_sangre = models.BooleanField(default=False)
    fecha_de_esa_donacion = models.DateField(blank=True, null=True)
    apariencia = models.CharField(max_length=20, choices=APARIENCIA_CHOICES, blank=True, null=True)
    inspeccion_brazos = models.CharField(max_length=20, choices=INSPECCION_CHOICES, blank=True, null=True)
    actividad_arriesgada = models.BooleanField(default=False)
    temperatura_donante = models.DecimalField(max_digits=5, decimal_places=2, blank=True, null=True)
    peso = models.DecimalField(max_digits=5, decimal_places=2, blank=True, null=True)
    talla = models.DecimalField(max_digits=5, decimal_places=2, blank=True, null=True)
    pulso = models.IntegerField(blank=True, null=True)
    presion_arterial_sistolica = models.IntegerField(blank=True, null=True)
    presion_diastolica = models.IntegerField(blank=True, null=True)
    comentario = models.TextField(blank=True, null=True)

    class Meta:        
        db_table = 'tamizaje_clinica'
        verbose_name = 'Tamizaje Clínico'
        verbose_name_plural = 'Tamizajes Clínicos'

    def clean(self):
        from procesos.services.flujo_donacion import validar_modelo_por_etapa

        if self.donacion_fk:
            validar_modelo_por_etapa(
                self.donacion_fk,
                "TAMIZAJE CLINICO"
            )    


    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

class Extraccion(models.Model):
    donacion_fk = models.ForeignKey(Donacion, on_delete=models.CASCADE, blank=True, null=True)
    codigo_unico = models.CharField(max_length=50, unique=True)  # NUEVO CAMPO
    fecha_extraccion = models.DateField(blank=True, null=True)
    hora_extraccion_inicio = models.TimeField(blank=True, null=True)
    hora_extraccion_final = models.TimeField(blank=True, null=True)
    duracion = models.IntegerField(blank=True, null=True)
    brazo = models.BooleanField(default=False)
    reacciones = models.BooleanField(default=False)
    tipo_reaccion_fk = models.ForeignKey('base.TipoReaccion', on_delete=models.CASCADE, blank=True, null=True)
    resultado_fk = models.ForeignKey('base.Resultado', on_delete=models.CASCADE, blank=True, null=True)
    bolsa_produccion_fk = models.ForeignKey('produccion.BolsaProduccion', on_delete=models.CASCADE, blank=True, null=True)
    numero_tubuladura = models.CharField(max_length=50, blank=True, null=True)
    lote = models.CharField(max_length=50, blank=True, null=True)
    observacion = models.TextField(blank=True, null=True)
    peso_extracto = models.DecimalField(max_digits=8, decimal_places=2, blank=True, null=True)
    refrigerio = models.BooleanField(default=False)
    incentivo = models.BooleanField(default=False)

    class Meta:        
        db_table = 'extraccion'
        verbose_name = 'Extracción'
        verbose_name_plural = 'Extracciones'

    def clean(self):
        from procesos.services.flujo_donacion import validar_modelo_por_etapa

        if self.donacion_fk:
            validar_modelo_por_etapa(
                self.donacion_fk,
                "EXTRACCION"
            )      

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)        
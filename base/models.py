from django.db import models


class TipoDocumento(models.Model):
    caracteristica = models.CharField(max_length=100, blank=True, null=True)
    descripcion = models.TextField(blank=True, null=True)

    class Meta:
        db_table = 'tipo_documento'
        verbose_name = 'Tipo de Documento'
        verbose_name_plural = 'Tipos de Documento'

    def __str__(self):
        return self.caracteristica or f"TipoDocumento {self.id}"


class Etapa(models.Model):
    nombre = models.CharField(max_length=100, blank=True, null=True)
    descripcion = models.TextField(blank=True, null=True)

    class Meta:
        db_table = 'etapa'
        verbose_name = 'Etapa'
        verbose_name_plural = 'Etapas'

    def __str__(self):
        return self.nombre or f"Etapa {self.id}"


class GrupoABO(models.Model):
    nombre = models.CharField(max_length=5, unique=True)

    class Meta:
        db_table = 'grupo_abo'
        verbose_name = 'Grupo ABO'
        verbose_name_plural = 'Grupos ABO'

    def __str__(self):
        return self.nombre


class FactorRH(models.Model):
    simbolo = models.CharField(max_length=5, unique=True)
    descripcion = models.CharField(max_length=10, unique=True)

    class Meta:
        db_table = 'factor_rh'
        verbose_name = 'Factor RH'
        verbose_name_plural = 'Factores RH'

    def __str__(self):
        return self.simbolo


class GrupoSanguineo(models.Model):
    id_grupo_abo = models.ForeignKey(GrupoABO, on_delete=models.CASCADE)
    id_factor_rh = models.ForeignKey(FactorRH, on_delete=models.CASCADE)

    class Meta:
        db_table = 'grupo_sanguineo'
        verbose_name = 'Grupo Sanguíneo'
        verbose_name_plural = 'Grupos Sanguíneos'
        unique_together = [['id_grupo_abo', 'id_factor_rh']]

    def __str__(self):
        return f"{self.id_grupo_abo.nombre}{self.id_factor_rh.simbolo}"


class SubgrupoSanguineo(models.Model):
    descripcion = models.TextField(blank=True, null=True)
    caracteristica = models.CharField(max_length=100, blank=True, null=True)

    class Meta:
        db_table = 'subgrupo_sanguineo'
        verbose_name = 'Subgrupo Sanguíneo'
        verbose_name_plural = 'Subgrupos Sanguíneos'

    def __str__(self):
        return self.caracteristica or f"Subgrupo {self.id}"


class AnticuerposIrregulares(models.Model):
    descripcion = models.TextField(blank=True, null=True)
    caracteristica = models.CharField(max_length=100, blank=True, null=True)

    class Meta:
        db_table = 'anticuerpos_irregulares'
        verbose_name = 'Anticuerpo Irregular'
        verbose_name_plural = 'Anticuerpos Irregulares'

    def __str__(self):
        return self.caracteristica or f"Anticuerpo {self.id}"


class Reactivo(models.Model):
    descripcion = models.TextField(blank=True, null=True)
    caracteristica = models.CharField(max_length=100, blank=True, null=True)

    class Meta:
        db_table = 'reactivo'
        verbose_name = 'Reactivo'
        verbose_name_plural = 'Reactivos'

    def __str__(self):
        return self.caracteristica or f"Reactivo {self.id}"


class PruebasLaboratorio(models.Model):
    descripcion = models.TextField(blank=True, null=True)
    caracteristica = models.CharField(max_length=100, blank=True, null=True)
    etapa_fk = models.ForeignKey(Etapa, on_delete=models.CASCADE, blank=True, null=True)

    class Meta:
        db_table = 'pruebas_laboratorio'
        verbose_name = 'Prueba de Laboratorio'
        verbose_name_plural = 'Pruebas de Laboratorio'

    def __str__(self):
        return self.caracteristica or f"Prueba {self.id}"


class Patologia(models.Model):
    descripcion = models.TextField(blank=True, null=True)
    caracteristica = models.CharField(max_length=100, blank=True, null=True)
    sigla = models.CharField(max_length=20, blank=True, null=True)
    tratamiento_cristal_violeta = models.BooleanField(default=False)
    pruebas_laboratorio_fk = models.ForeignKey(PruebasLaboratorio, on_delete=models.CASCADE, blank=True, null=True)
    reactivo_fk = models.ForeignKey(Reactivo, on_delete=models.CASCADE, blank=True, null=True)
    personal_responsable_fk = models.ForeignKey('personal.PersonalResponsable', on_delete=models.CASCADE, blank=True, null=True)

    class Meta:
        db_table = 'patologia'
        verbose_name = 'Patología'
        verbose_name_plural = 'Patologías'

    def __str__(self):
        return self.sigla or self.descripcion or f"Patología {self.id}"


class TipoReaccion(models.Model):
    descripcion = models.TextField(blank=True, null=True)
    caracteristica = models.CharField(max_length=100, blank=True, null=True)

    class Meta:
        db_table = 'tipo_reaccion'
        verbose_name = 'Tipo de Reacción'
        verbose_name_plural = 'Tipos de Reacción'

    def __str__(self):
        return self.caracteristica or f"Reacción {self.id}"


class Resultado(models.Model):
    descripcion = models.TextField(blank=True, null=True)
    caracteristica = models.CharField(max_length=100, blank=True, null=True)

    class Meta:
        db_table = 'resultado'
        verbose_name = 'Resultado'
        verbose_name_plural = 'Resultados'

    def __str__(self):
        return self.caracteristica or f"Resultado {self.id}"


class EstadoDonacion(models.Model):
    nombre = models.CharField(max_length=50, blank=True, null=True)
    descripcion = models.TextField(blank=True, null=True)

    class Meta:
        db_table = 'estado_donacion'
        verbose_name = 'Estado de Donación'
        verbose_name_plural = 'Estados de Donación'

    def __str__(self):
        return self.nombre or f"Estado {self.id}"


class CartasDefinicion(models.Model):
    codigo = models.CharField(max_length=50, blank=True, null=True)
    tipo_carta_fk = models.IntegerField(blank=True, null=True)
    descripcion = models.TextField(blank=True, null=True)
    cuerpo = models.TextField(blank=True, null=True)

    class Meta:
        db_table = 'cartas_definicion'
        verbose_name = 'Carta Definición'
        verbose_name_plural = 'Cartas Definiciones'


class Refrigerio(models.Model):
    descripcion = models.TextField(blank=True, null=True)
    caracteristica = models.CharField(max_length=100, blank=True, null=True)

    class Meta:
        db_table = 'refrigerio'
        verbose_name = 'Refrigerio'
        verbose_name_plural = 'Refrigerios'


class Incentivo(models.Model):
    descripcion = models.TextField(blank=True, null=True)
    caracteristica = models.CharField(max_length=100, blank=True, null=True)

    class Meta:
        db_table = 'incentivo'
        verbose_name = 'Incentivo'
        verbose_name_plural = 'Incentivos'


class RangosReferenciales(models.Model):
    variable = models.CharField(max_length=100, blank=True, null=True)
    rango = models.CharField(max_length=100, blank=True, null=True)

    class Meta:
        db_table = 'rangos_referenciales'
        verbose_name = 'Rango Referencial'
        verbose_name_plural = 'Rangos Referenciales'

class FlujoEtapa(models.Model):

    CONDICION_SIEMPRE = 'SIEMPRE'
    CONDICION_CON_PRE_SEROLOGIA = 'SOLO_CON_PRE_SEROLOGIA'
    CONDICION_SIN_PRE_SEROLOGIA = 'SOLO_SIN_PRE_SEROLOGIA'

    CONDICION_CHOICES = [
        (CONDICION_SIEMPRE,            'Siempre (sin condición)'),
        (CONDICION_CON_PRE_SEROLOGIA,  'Solo cuando Pre-Serología = Sí'),
        (CONDICION_SIN_PRE_SEROLOGIA,  'Solo cuando Pre-Serología = No'),
    ]

    etapa_origen_fk = models.ForeignKey(
        'base.Etapa',
        on_delete=models.PROTECT,
        related_name='flujos_origen'
    )

    etapa_destino_fk = models.ForeignKey(
        'base.Etapa',
        on_delete=models.PROTECT,
        related_name='flujos_destino'
    )

    condicion = models.CharField(
        max_length=30,
        choices=CONDICION_CHOICES,
        default=CONDICION_SIEMPRE,
        verbose_name='Condición de activación',
        help_text='Define cuándo se habilita esta transición según el tipo de donación.',
    )

    activo = models.BooleanField(default=True)

    orden = models.PositiveIntegerField(default=0)

    class Meta:
        db_table = 'flujo_etapa'
        verbose_name = 'Flujo de Etapa'
        verbose_name_plural = 'Flujos de Etapas'
        constraints = [
            models.UniqueConstraint(
                fields=[
                    'etapa_origen_fk',
                    'etapa_destino_fk'
                ],
                condition=models.Q(activo=True),
                name='unique_flujo_origen_destino_activo'
            )
        ]

    def __str__(self):
        return f"{self.etapa_origen_fk} → {self.etapa_destino_fk}"        
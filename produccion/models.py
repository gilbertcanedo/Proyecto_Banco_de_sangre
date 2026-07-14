from django.db import models
from django.db import models, transaction

class CaracteristicaBolsa(models.Model):
    nombre = models.CharField(max_length=100, blank=True, null=True)

    class Meta:
        db_table = 'caracteristica_bolsa'
        verbose_name = 'Característica de Bolsa'
        verbose_name_plural = 'Características de Bolsa'

    def __str__(self):
        return self.nombre or f"Caracteristica {self.id}"


class Nivel(models.Model):
    nombre = models.CharField(max_length=100, blank=True, null=True)

    class Meta:
        db_table = 'nivel'
        verbose_name = 'Nivel'
        verbose_name_plural = 'Niveles'

    def __str__(self):
        return self.nombre or f"Nivel {self.id}"


class TipoBolsa(models.Model):
    caracteristica_bolsa_fk = models.ForeignKey(CaracteristicaBolsa, on_delete=models.CASCADE, blank=True, null=True)
    descripcion = models.TextField(blank=True, null=True)
    caracteristica = models.CharField(max_length=100, blank=True, null=True)
    nivel_fk = models.ForeignKey(Nivel, on_delete=models.CASCADE, blank=True, null=True)

    class Meta:
        db_table = 'tipo_bolsa'
        verbose_name = 'Tipo de Bolsa'
        verbose_name_plural = 'Tipos de Bolsa'

    def __str__(self):
        return self.descripcion or f"TipoBolsa {self.id}"


class BolsaProduccion(models.Model):
    tipo_bolsa_fk = models.ForeignKey(TipoBolsa, on_delete=models.CASCADE, blank=True, null=True)
    descripcion = models.TextField(blank=True, null=True)
    marca = models.CharField(max_length=100, blank=True, null=True)
    rendimiento = models.CharField(max_length=100, blank=True, null=True)

    class Meta:
        db_table = 'bolsa_produccion'
        verbose_name = 'Bolsa de Producción'
        verbose_name_plural = 'Bolsas de Producción'

    def __str__(self):
        return self.descripcion or f"Bolsa {self.id}"


class CodigoBarraPadre(models.Model):
    codigo = models.CharField(max_length=30, unique=True)
    donacion_fk = models.ForeignKey('procesos.Donacion', on_delete=models.CASCADE, unique=True)
    etapa_actual = models.CharField(max_length=100, blank=True, null=True)
    activo = models.BooleanField(default=True)
    fecha_generacion = models.DateField(blank=True, null=True)

    class Meta:
        db_table = 'codigo_barra_padre'
        verbose_name = 'Código de Barra Padre'
        verbose_name_plural = 'Códigos de Barra Padres'

    def __str__(self):
        return self.codigo
    
    def clean(self):
        from procesos.services.flujo_donacion import validar_modelo_por_etapa

        if self.donacion_fk:
            validar_modelo_por_etapa(
                self.donacion_fk,
                "CODIGO BARRA PADRE"
            )

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)


class Produccion(models.Model):
    codigo_barra_padre_fk = models.ForeignKey(CodigoBarraPadre, on_delete=models.CASCADE)

    class Meta:
        db_table = 'produccion'
        verbose_name = 'Producción'
        verbose_name_plural = 'Producciones'

    def __str__(self):
        return f"Producción {self.id} - {self.codigo_barra_padre_fk.codigo}"
    
    def clean(self):
        from procesos.services.flujo_donacion import validar_modelo_por_etapa

        if self.codigo_barra_padre_fk and self.codigo_barra_padre_fk.donacion_fk:
            validar_modelo_por_etapa(
                self.codigo_barra_padre_fk.donacion_fk,
                "FRACCIONAMIENTO"
            )

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)


class BolsaHija(models.Model):
    RESULTADO_CHOICES = [
        ('CONCLUIDO', 'Concluido'),
        ('RECHAZADO', 'Rechazado'),
        ('PENDIENTE', 'Pendiente'),
    ]

    codigo_hijo = models.CharField(max_length=50, unique=True)
    codigo_barra_padre_fk = models.ForeignKey(CodigoBarraPadre, on_delete=models.CASCADE)
    produccion_fk = models.ForeignKey(Produccion, on_delete=models.CASCADE, blank=True, null=True)
    id_grupo_sanguineo = models.ForeignKey('base.GrupoSanguineo', on_delete=models.CASCADE)
    tipo_hemocomponente_fk = models.ForeignKey('productos.TipoHemocomponente', on_delete=models.CASCADE)
    variante_hemocomponente_fk = models.ForeignKey('productos.VarianteHemocomponente', on_delete=models.CASCADE, blank=True, null=True)
    volumen_fk = models.ForeignKey('productos.Volumen', on_delete=models.CASCADE)
    fecha_fraccionamiento = models.DateField()
    hora_fraccionamiento = models.TimeField()
    dias_vencimiento = models.IntegerField()
    fecha_vencimiento = models.DateField()
    hora_vencimiento = models.TimeField(blank=True, null=True)
    resultado = models.CharField(max_length=20, default='CONCLUIDO', choices=RESULTADO_CHOICES)
    descarte = models.BooleanField(default=False)

    class Meta:
        db_table = 'bolsas_sangre_hijas'
        verbose_name = 'Bolsa Hija'
        verbose_name_plural = 'Bolsas Hijas'
        indexes = [
            models.Index(fields=['fecha_vencimiento'], name='idx_bolsa_vencimiento'),
            models.Index(fields=['tipo_hemocomponente_fk'], name='idx_bolsa_hemoc'),
            models.Index(fields=['id_grupo_sanguineo'], name='idx_bolsa_grupo'),
        ]

    def __str__(self):
        return f"{self.codigo_hijo} - {self.tipo_hemocomponente_fk.codigo} - {self.id_grupo_sanguineo}"
    
    def clean(self):
        from django.core.exceptions import ValidationError
        from procesos.models import DonacionEtapaControl

        if self.codigo_barra_padre_fk and self.codigo_barra_padre_fk.donacion_fk:
            control = DonacionEtapaControl.objects.filter(
                donacion_fk=self.codigo_barra_padre_fk.donacion_fk,
                etapa_fk__nombre="FRACCIONAMIENTO"
            ).first()

            if not control:
                raise ValidationError(
                    "La etapa FRACCIONAMIENTO no existe para esta donación."
                )

            # A diferencia de otros modelos de esta etapa, BolsaHija debe
            # poder seguir creándose con la etapa ya COMPLETADA: el registro
            # inicial crea varias bolsas mientras FRACCIONAMIENTO está
            # HABILITADA, pero en modo edición se permite agregar más
            # bolsas a una Producción ya existente (etapa ya COMPLETADA).
            # Cualquier otro estado (BLOQUEADA, RECHAZADA) sigue bloqueado.
            if control.estado not in ("HABILITADA", "COMPLETADA"):
                raise ValidationError(
                    f"La etapa FRACCIONAMIENTO no permite registrar bolsas "
                    f"hija en este momento. Estado actual: {control.estado}."
                )

    def save(self, *args, **kwargs):
        self.full_clean()

        is_new = self.pk is None

        super().save(*args, **kwargs)

        if is_new:
            from inventario.models import InventarioUnidad, EstadoInventario

            estado = EstadoInventario.objects.get(nombre_estado='EN ALMACEN')

            InventarioUnidad.objects.create(
                bolsa_hija_fk=self,
                estado_inventario_fk=estado
            )   


class ConfiguracionCodigoBarraPadre(models.Model):
    numero_inicial = models.PositiveIntegerField(default=100000)
    cantidad_digitos = models.PositiveSmallIntegerField(default=15)
    activo = models.BooleanField(default=True)

    class Meta:
        db_table = 'configuracion_codigo_barra_padre'
        verbose_name = 'Configuración Código Barra Padre'
        verbose_name_plural = 'Configuración Códigos Barra Padre'

    def __str__(self):
        return f"Inicia en {self.numero_inicial} - {self.cantidad_digitos} dígitos"

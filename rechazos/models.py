from django.db import models
from django.core.exceptions import ValidationError
from simple_history.models import HistoricalRecords

class ClaseRechazo(models.Model):
    nombre = models.CharField(max_length=50)
    descripcion = models.TextField(blank=True, null=True)

    class Meta:
        db_table = 'clase_rechazo'
        verbose_name = 'Clase de Rechazo'
        verbose_name_plural = 'Clases de Rechazo'

    def __str__(self):
        return self.nombre


class NivelRechazo(models.Model):
    nombre = models.CharField(max_length=50)
    descripcion = models.TextField(blank=True, null=True)

    class Meta:
        db_table = 'nivel_rechazo'
        verbose_name = 'Nivel de Rechazo'
        verbose_name_plural = 'Niveles de Rechazo'

    def __str__(self):
        return self.nombre


class PosibleRechazo(models.Model):
    clase_rechazo_fk = models.ForeignKey(ClaseRechazo, on_delete=models.CASCADE)
    descripcion = models.TextField()
    caracteristica = models.CharField(max_length=100, blank=True, null=True)
    tiempo_retorno_dias = models.IntegerField(blank=True, null=True)
    etapa_fk = models.ForeignKey('base.Etapa', on_delete=models.CASCADE)
    nivel_rechazo_fk = models.ForeignKey(NivelRechazo, on_delete=models.CASCADE)
    activo = models.BooleanField(default=True)

    class Meta:
        db_table = 'posible_rechazo'
        verbose_name = 'Posible Rechazo'
        verbose_name_plural = 'Posibles Rechazos'

    def __str__(self):
        return self.descripcion[:50]


class RechazoDonante(models.Model):
    donacion_fk = models.ForeignKey('procesos.Donacion', on_delete=models.CASCADE)
    donante_fk = models.ForeignKey('donantes.Donante', on_delete=models.CASCADE)
    posible_rechazo_fk = models.ForeignKey(PosibleRechazo, on_delete=models.CASCADE)
    fecha_rechazo = models.DateField()
    fecha_retorno = models.DateField(blank=True, null=True)
    caracteristica_personalizada = models.CharField(max_length=150, blank=True, null=True)
    observacion = models.TextField(blank=True, null=True)

    anulado = models.BooleanField(default=False)
    fecha_anulacion = models.DateTimeField(blank=True, null=True)
    motivo_anulacion = models.TextField(blank=True, null=True)

    class Meta:
        db_table = 'rechazo_donante'
        verbose_name = 'Rechazo de Donante'
        verbose_name_plural = 'Rechazos de Donantes'

    def __str__(self):
        return f"Rechazo {self.id} - Donación {self.donacion_fk_id}"


class AnulacionRechazoDonante(models.Model):
    fecha_anulacion = models.DateTimeField(auto_now_add=True)

    rechazo_fk = models.ForeignKey(
        RechazoDonante,
        on_delete=models.PROTECT,
        related_name='anulaciones'
    )

    motivo_anulacion = models.TextField()

    usuario_responsable_fk = models.ForeignKey(
        'personal.PersonalResponsable',
        on_delete=models.PROTECT,
        blank=True,
        null=True
    )

    class Meta:
        db_table = 'anulacion_rechazo_donante'
        verbose_name = 'Anulación de Rechazo de Donante'
        verbose_name_plural = 'Anulaciones de Rechazos de Donantes'

    def __str__(self):
        return f"Anulación Rechazo {self.id} - Rechazo {self.rechazo_fk_id}"

    def clean(self):
        if self.rechazo_fk_id and self.rechazo_fk.anulado and not self.pk:
            raise ValidationError(
                "Este rechazo ya fue anulado anteriormente."
            )

    def save(self, *args, **kwargs):
        nuevo = self.pk is None

        self.full_clean()

        super().save(*args, **kwargs)

        if nuevo:
            from django.utils import timezone

            rechazo = self.rechazo_fk
            rechazo.anulado = True
            rechazo.fecha_anulacion = timezone.now()
            rechazo.motivo_anulacion = self.motivo_anulacion
            rechazo.save(
                update_fields=[
                    'anulado',
                    'fecha_anulacion',
                    'motivo_anulacion'
                ]
            )


class MotivoBaja(models.Model):
    nombre = models.CharField(max_length=50)
    descripcion = models.TextField(blank=True, null=True)

    class Meta:
        db_table = 'motivo_baja'
        verbose_name = 'Motivo de Baja'
        verbose_name_plural = 'Motivos de Baja'

    def __str__(self):
        return self.nombre


class BajaHemocomponente(models.Model):
    fecha_baja = models.DateTimeField(auto_now_add=True)

    anulado = models.BooleanField(default=False)
    fecha_anulacion = models.DateTimeField(blank=True, null=True)
    motivo_anulacion = models.TextField(blank=True, null=True)

    motivo_baja_fk = models.ForeignKey(MotivoBaja, on_delete=models.CASCADE)
    observacion = models.TextField(blank=True, null=True)
    usuario_responsable_fk = models.ForeignKey('personal.PersonalResponsable', on_delete=models.CASCADE, blank=True, null=True)

    # 🔄 TUS ALTERACIONES: Se quita el unique=True estricto de base de datos para dar espacio a los otros inventarios
    bolsa_hija_fk = models.ForeignKey('produccion.BolsaHija', on_delete=models.CASCADE, null=True, blank=True)
    inventario_pediatrico_fk = models.ForeignKey('procesamiento.InventarioPediatrico', on_delete=models.CASCADE, null=True, blank=True, db_column='inventario_pediatrico_FK')
    inventario_lavado_fk = models.ForeignKey('procesamiento.InventarioLavado', on_delete=models.CASCADE, null=True, blank=True, db_column='inventario_lavado_FK')
    inventario_str_fk = models.ForeignKey('procesamiento.InventarioStr', on_delete=models.CASCADE, null=True, blank=True, db_column='inventario_str_FK')

    history = HistoricalRecords()

    class Meta:
        db_table = 'baja_hemocomponente'
        verbose_name = 'Baja de Hemocomponente'
        verbose_name_plural = 'Bajas de Hemocomponentes'

        constraints = [
            models.UniqueConstraint(
                fields=['bolsa_hija_fk'],
                condition=models.Q(
                    bolsa_hija_fk__isnull=False,
                    anulado=False
                ),
                name='unique_bolsa_baja_activa'
            ),

            models.UniqueConstraint(
                fields=['inventario_pediatrico_fk'],
                condition=models.Q(
                    inventario_pediatrico_fk__isnull=False,
                    anulado=False
                ),
                name='unique_pediatrico_baja_activa'
            ),

            models.UniqueConstraint(
                fields=['inventario_str_fk'],
                condition=models.Q(
                    inventario_str_fk__isnull=False,
                    anulado=False
                ),
                name='unique_str_baja_activa'
            ),

            models.UniqueConstraint(
                fields=['inventario_lavado_fk'],
                condition=models.Q(
                    inventario_lavado_fk__isnull=False,
                    anulado=False
                ),
                name='unique_lavado_baja_activa'
            ),
        ]

    def __str__(self):

        if self.bolsa_hija_fk:
            return f"Baja {self.id} - {self.bolsa_hija_fk.codigo_hijo}"

        elif self.inventario_pediatrico_fk:
            return f"Baja {self.id} - {self.inventario_pediatrico_fk.codigo_barras_pediatrico}"

        elif self.inventario_str_fk:
            return f"Baja {self.id} - {self.inventario_str_fk.codigo_barras_str}"

        elif self.inventario_lavado_fk:
            return f"Baja {self.id} - {self.inventario_lavado_fk.codigo_barras_lavado}"

        return f"Baja {self.id}"
    
    def clean(self):
        unidades = [
            self.bolsa_hija_fk,
            self.inventario_pediatrico_fk,
            self.inventario_str_fk,
            self.inventario_lavado_fk
        ]

        cantidad = sum(1 for u in unidades if u is not None)

        if cantidad == 0:
            raise ValidationError(
                "Debe seleccionar una unidad."
            )

        if cantidad > 1:
            raise ValidationError(
                "Solo puede existir una unidad por baja."
            )

        if not self.pk:
            from inventario.models import InventarioUnidad

            inventario = None

            if self.bolsa_hija_fk:
                inventario = InventarioUnidad.objects.get(
                    bolsa_hija_fk=self.bolsa_hija_fk
                )

            elif self.inventario_pediatrico_fk:
                inventario = InventarioUnidad.objects.get(
                    inventario_pediatrico_fk=self.inventario_pediatrico_fk
                )

            elif self.inventario_str_fk:
                inventario = InventarioUnidad.objects.get(
                    inventario_str_fk=self.inventario_str_fk
                )

            elif self.inventario_lavado_fk:
                inventario = InventarioUnidad.objects.get(
                    inventario_lavado_fk=self.inventario_lavado_fk
                )

            if inventario:
                estado_nombre = inventario.estado_inventario_fk.nombre_estado
                estados_bloqueantes = {
                    "DISTRIBUIDO", "ENTREGADO A PACIENTE", "DADO DE BAJA", "RECHAZADO"
                }
                if estado_nombre in estados_bloqueantes:
                    raise ValidationError(
                        f"No se puede dar de baja una unidad en estado {estado_nombre}."
                    )

    def save(self, *args, **kwargs):
        self.full_clean()

        nuevo = self.pk is None

        super().save(*args, **kwargs)

        if nuevo:
            from inventario.models import InventarioUnidad, EstadoInventario

            estado = EstadoInventario.objects.get(
                nombre_estado="DADO DE BAJA"
            )

            # Bolsa hija normal
            if self.bolsa_hija_fk:
                InventarioUnidad.objects.filter(
                    bolsa_hija_fk=self.bolsa_hija_fk
                ).update(
                    estado_inventario_fk=estado
                )

            # Pediátrico
            elif self.inventario_pediatrico_fk:
                InventarioUnidad.objects.filter(
                    inventario_pediatrico_fk=self.inventario_pediatrico_fk
                ).update(
                    estado_inventario_fk=estado
                )

            # STR
            elif self.inventario_str_fk:
                InventarioUnidad.objects.filter(
                    inventario_str_fk=self.inventario_str_fk
                ).update(
                    estado_inventario_fk=estado
                )

            # Lavado
            elif self.inventario_lavado_fk:
                InventarioUnidad.objects.filter(
                    inventario_lavado_fk=self.inventario_lavado_fk
                ).update(
                    estado_inventario_fk=estado
                )


class AnulacionBajaHemocomponente(models.Model):
    fecha_anulacion = models.DateTimeField(auto_now_add=True)

    baja_fk = models.ForeignKey(
        'BajaHemocomponente',
        on_delete=models.PROTECT,
        related_name='anulaciones'
    )

    motivo_anulacion = models.TextField()

    usuario_responsable_fk = models.ForeignKey(
        'personal.PersonalResponsable',
        on_delete=models.PROTECT,
        blank=True,
        null=True
    )

    class Meta:
        db_table = 'anulacion_baja_hemocomponente'
        verbose_name = 'Anulación de Baja de Hemocomponente'
        verbose_name_plural = 'Anulaciones de Bajas de Hemocomponentes'

    def __str__(self):
        return f"Anulación Baja {self.id} - Baja {self.baja_fk_id}"
    
    def clean(self):
        from inventario.models import InventarioUnidad

        baja = self.baja_fk
        inventario = None

        if baja.bolsa_hija_fk:
            inventario = InventarioUnidad.objects.get(
                bolsa_hija_fk=baja.bolsa_hija_fk
            )

        elif baja.inventario_pediatrico_fk:
            inventario = InventarioUnidad.objects.get(
                inventario_pediatrico_fk=baja.inventario_pediatrico_fk
            )

        elif baja.inventario_str_fk:
            inventario = InventarioUnidad.objects.get(
                inventario_str_fk=baja.inventario_str_fk
            )

        elif baja.inventario_lavado_fk:
            inventario = InventarioUnidad.objects.get(
                inventario_lavado_fk=baja.inventario_lavado_fk
            )

        if not inventario:
            raise ValidationError(
                "No se encontró la unidad en inventario."
            )

        if inventario.estado_inventario_fk.nombre_estado != "DADO DE BAJA":
            raise ValidationError(
                f"No se puede anular la baja porque la unidad está en estado {inventario.estado_inventario_fk.nombre_estado}."
            )
        

    def save(self, *args, **kwargs):
        nuevo = self.pk is None

        self.full_clean()

        super().save(*args, **kwargs)

        if nuevo:
            from django.utils import timezone
            from inventario.models import InventarioUnidad, EstadoInventario

            baja = self.baja_fk

            # 1. Marcar la baja original como anulada
            baja.anulado = True
            baja.fecha_anulacion = timezone.now()
            baja.motivo_anulacion = self.motivo_anulacion
            baja.save(
                update_fields=[
                    'anulado',
                    'fecha_anulacion',
                    'motivo_anulacion'
                ]
            )

            # 2. Volver InventarioUnidad a EN ALMACEN
            estado = EstadoInventario.objects.get(
                nombre_estado="EN ALMACEN"
            )

            if baja.bolsa_hija_fk:
                InventarioUnidad.objects.filter(
                    bolsa_hija_fk=baja.bolsa_hija_fk
                ).update(
                    estado_inventario_fk=estado
                )

            elif baja.inventario_pediatrico_fk:
                InventarioUnidad.objects.filter(
                    inventario_pediatrico_fk=baja.inventario_pediatrico_fk
                ).update(
                    estado_inventario_fk=estado
                )

            elif baja.inventario_str_fk:
                InventarioUnidad.objects.filter(
                    inventario_str_fk=baja.inventario_str_fk
                ).update(
                    estado_inventario_fk=estado
                )

            elif baja.inventario_lavado_fk:
                InventarioUnidad.objects.filter(
                    inventario_lavado_fk=baja.inventario_lavado_fk
                ).update(
                    estado_inventario_fk=estado
                )    

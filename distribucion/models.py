from django.db import models
from django.core.exceptions import ValidationError
from produccion.models import BolsaHija
from django.apps import apps
from simple_history.models import HistoricalRecords


class Distribucion(models.Model):
    numero_solicitud = models.BigIntegerField(unique=True)
    fecha_entrega = models.DateField()
    hora_entrega = models.TimeField()
    unidad_transfusional_fk = models.ForeignKey('centros.UnidadTransfusional', on_delete=models.CASCADE)
    tipo_cambio = models.CharField(max_length=50, blank=True, null=True)

    history = HistoricalRecords()

    class Meta:
        db_table = 'distribucion'
        verbose_name = 'Distribución'
        verbose_name_plural = 'Distribuciones'
        indexes = [
            models.Index(fields=['fecha_entrega'], name='idx_dist_fecha'),
            models.Index(fields=['numero_solicitud'], name='idx_dist_solicitud'),
        ]

    def __str__(self):
        return f"Distribución {self.id} - Solicitud {self.numero_solicitud}"


class DistribucionDetalle(models.Model):
    distribucion_fk = models.ForeignKey(Distribucion, on_delete=models.CASCADE)
    tipo_hemocomponente_fk = models.ForeignKey('productos.TipoHemocomponente', on_delete=models.CASCADE)  # NUEVO
    grupo_sanguineo_fk = models.ForeignKey('base.GrupoSanguineo', on_delete=models.CASCADE)  # NUEVO
    cantidad_solicitada = models.IntegerField()
    cantidad_entregada = models.IntegerField(default=0)
    precio_total_fila = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)

    history = HistoricalRecords()

    class Meta:
        db_table = 'distribucion_detalle'
        verbose_name = 'Detalle de Distribución'
        verbose_name_plural = 'Detalles de Distribución'

    def clean(self):
        if self.cantidad_entregada > self.cantidad_solicitada:
            raise ValidationError('La cantidad entregada no puede superar la solicitada')
        if self.cantidad_solicitada <= 0:
            raise ValidationError('La cantidad solicitada debe ser mayor a 0')

    # 🔥 LA FUNCIÓN QUE FALTABA: Hace la suma de todas las unidades escaneadas hijas
    def actualizar_precio_total(self):
        # Busca todos los escaneos asociados a este detalle y suma sus precios aplicados
        total = self.distribucionunidadesescaneadas_set.aggregate(
            total_acumulado=models.Sum('precio_unitario_aplicado')
        )['total_acumulado'] or 0.00
        
        self.precio_total_fila = total
        # Guarda únicamente la columna del precio para no disparar otras validaciones
        self.save(update_fields=['precio_total_fila'])

    def __str__(self):
        return f"Detalle {self.id} - {self.tipo_hemocomponente_fk.codigo} - {self.grupo_sanguineo_fk}"


class DistribucionUnidadesEscaneadas(models.Model):
    distribucion_detalle_fk = models.ForeignKey('DistribucionDetalle', on_delete=models.CASCADE)
    tipo_tarifa_fk = models.ForeignKey('productos.TipoTarifa', on_delete=models.CASCADE, verbose_name="Tipo de Tarifa")
    precio_unitario_aplicado = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    escaneado_en = models.DateTimeField(auto_now_add=True)

    anulado = models.BooleanField(default=False)
    fecha_anulacion = models.DateTimeField(blank=True, null=True)
    motivo_anulacion = models.TextField(blank=True, null=True)

    # 🔄 MAPEO POLIMÓRFICO: Columnas del ALTER TABLE (Opcionales a nivel de BD, controladas por software)
    bolsa_hija_fk = models.ForeignKey('produccion.BolsaHija', on_delete=models.CASCADE, null=True, blank=True)
    inventario_pediatrico_fk = models.ForeignKey('procesamiento.InventarioPediatrico', on_delete=models.CASCADE, null=True, blank=True, db_column='inventario_pediatrico_FK')
    inventario_lavado_fk = models.ForeignKey('procesamiento.InventarioLavado', on_delete=models.CASCADE, null=True, blank=True, db_column='inventario_lavado_FK')
    inventario_str_fk = models.ForeignKey('procesamiento.InventarioStr', on_delete=models.CASCADE, null=True, blank=True, db_column='inventario_str_FK')

    history = HistoricalRecords()

    class Meta:
        db_table = 'distribucion_unidades_escaneadas'
        verbose_name = 'Unidad Escaneada en Distribución'
        verbose_name_plural = 'Unidades Escaneadas en Distribución'
        
        # 🔒 BLINDAJE DE UNICIDAD EN BD (Réplica del UNIQUE de tu SQL original):
        # Evita a nivel motor de base de datos que una misma bolsa física se registre dos veces en la tabla.
        constraints = [

            models.UniqueConstraint(
                fields=['bolsa_hija_fk'],
                name='unique_bolsa_hija_distribucion_activa',
                condition=models.Q(
                    bolsa_hija_fk__isnull=False,
                    anulado=False
                )
            ),

            models.UniqueConstraint(
                fields=['inventario_pediatrico_fk'],
                name='unique_pediatrico_distribucion_activa',
                condition=models.Q(
                    inventario_pediatrico_fk__isnull=False,
                    anulado=False
                )
            ),

            models.UniqueConstraint(
                fields=['inventario_str_fk'],
                name='unique_str_distribucion_activa',
                condition=models.Q(
                    inventario_str_fk__isnull=False,
                    anulado=False
                )
            ),

            models.UniqueConstraint(
                fields=['inventario_lavado_fk'],
                name='unique_lavado_distribucion_activa',
                condition=models.Q(
                    inventario_lavado_fk__isnull=False,
                    anulado=False
                )
            ),

            models.CheckConstraint(
                condition=(
                    models.Q(bolsa_hija_fk__isnull=False, inventario_pediatrico_fk__isnull=True,  inventario_str_fk__isnull=True,  inventario_lavado_fk__isnull=True) |
                    models.Q(bolsa_hija_fk__isnull=True,  inventario_pediatrico_fk__isnull=False, inventario_str_fk__isnull=True,  inventario_lavado_fk__isnull=True) |
                    models.Q(bolsa_hija_fk__isnull=True,  inventario_pediatrico_fk__isnull=True,  inventario_str_fk__isnull=False, inventario_lavado_fk__isnull=True) |
                    models.Q(bolsa_hija_fk__isnull=True,  inventario_pediatrico_fk__isnull=True,  inventario_str_fk__isnull=True,  inventario_lavado_fk__isnull=False)
                ),
                name='check_distribucion_escaneada_exactamente_una_unidad',
            ),
        ]

    def __str__(self):
        if self.bolsa_hija_fk:
            return f"Escaneo {self.id} - {self.bolsa_hija_fk.codigo_hijo}"
        elif self.inventario_pediatrico_fk:
            return f"Escaneo {self.id} - {self.inventario_pediatrico_fk.codigo_barras_pediatrico}"
        elif self.inventario_str_fk:
            return f"Escaneo {self.id} - {self.inventario_str_fk.codigo_barras_str}"
        elif self.inventario_lavado_fk:
            return f"Escaneo {self.id} - {self.inventario_lavado_fk.codigo_barras_lavado}"
        return f"Escaneo {self.id}"

    def clean(self):
        super().clean()

        # 1. CONTROL DE OBLIGATORIEDAD
        unidades = [
            self.bolsa_hija_fk,
            self.inventario_pediatrico_fk,
            self.inventario_str_fk,
            self.inventario_lavado_fk
        ]

        unidades_seleccionadas = sum(1 for u in unidades if u is not None)

        if unidades_seleccionadas == 0:
            raise ValidationError(
                "Error Crítico: Debe escanear u obligatoriamente asociar un componente válido."
            )

        if unidades_seleccionadas > 1:
            raise ValidationError(
                "Error de Integridad: No es posible vincular múltiples unidades físicas a una sola fila de distribución."
            )

        # 2. CONTROL DE UNICIDAD EN DISTRIBUCIÓN
        # Solo toma en cuenta distribuciones NO anuladas.
        if not self.pk:

            if self.bolsa_hija_fk and DistribucionUnidadesEscaneadas.objects.filter(
                bolsa_hija_fk=self.bolsa_hija_fk,
                anulado=False
            ).exists():
                raise ValidationError(
                    f"La Bolsa Hija '{self.bolsa_hija_fk.codigo_hijo}' ya fue entregada en otra distribución previa."
                )

            if self.inventario_pediatrico_fk and DistribucionUnidadesEscaneadas.objects.filter(
                inventario_pediatrico_fk=self.inventario_pediatrico_fk,
                anulado=False
            ).exists():
                raise ValidationError(
                    f"La unidad Pediátrica '{self.inventario_pediatrico_fk.codigo_barras_pediatrico}' ya cuenta con un registro de salida."
                )

            if self.inventario_str_fk and DistribucionUnidadesEscaneadas.objects.filter(
                inventario_str_fk=self.inventario_str_fk,
                anulado=False
            ).exists():
                raise ValidationError(
                    f"La unidad STR '{self.inventario_str_fk.codigo_barras_str}' ya fue despachada del banco de sangre."
                )

            if self.inventario_lavado_fk and DistribucionUnidadesEscaneadas.objects.filter(
                inventario_lavado_fk=self.inventario_lavado_fk,
                anulado=False
            ).exists():
                raise ValidationError(
                    f"La bolsa de Producto Lavado '{self.inventario_lavado_fk.codigo_barras_lavado}' ya ha sido distribuida."
                )

        # 3. CONTROL CENTRAL DESDE INVENTARIOUNIDAD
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
                inventario.validar_disponible_para_salida()


    def save(self, *args, **kwargs):
        nuevo = self.pk is None

        # Obliga a ejecutar el método clean() antes de insertar, protegiendo los formularios y la API
        self.full_clean()

        # Validación inicial de tarifa obligatoria
        if not hasattr(self, 'tipo_tarifa_fk') or not self.tipo_tarifa_fk:
            super().save(*args, **kwargs)
            return

        # 💸 CÁLCULO DINÁMICO DE COSTOS EN EL MOMENTO DEL ESCANEO (Solo registros nuevos)
        if nuevo:
            if self.bolsa_hija_fk:
                extraer_hemocomponente = self.bolsa_hija_fk.tipo_hemocomponente_fk
                extraer_volumen = self.bolsa_hija_fk.volumen_fk

            elif self.inventario_pediatrico_fk:
                extraer_hemocomponente = self.inventario_pediatrico_fk.tipo_hemocomponente
                extraer_volumen = self.inventario_pediatrico_fk.volumen

            elif self.inventario_str_fk:
                extraer_hemocomponente = self.inventario_str_fk.tipo_hemocomponente
                extraer_volumen = self.inventario_str_fk.volumen

            elif self.inventario_lavado_fk:
                extraer_hemocomponente = self.inventario_lavado_fk.tipo_hemocomponente
                extraer_volumen = self.inventario_lavado_fk.volumen

            else:
                super().save(*args, **kwargs)
                return

            HemocomponenteCosto = apps.get_model('productos', 'HemocomponenteCosto')

            # Buscar por hemocomponente + volumen + tarifa (coincidencia exacta)
            matriz_costo = HemocomponenteCosto.objects.filter(
                tipo_hemocomponente_fk=extraer_hemocomponente,
                volumen_fk=extraer_volumen,
                tipo_tarifa_fk=self.tipo_tarifa_fk
            ).first()

            if not matriz_costo:
                # Fallback: solo hemocomponente + tarifa (sin volumen exacto)
                matriz_costo = HemocomponenteCosto.objects.filter(
                    tipo_hemocomponente_fk=extraer_hemocomponente,
                    tipo_tarifa_fk=self.tipo_tarifa_fk
                ).first()

            self.precio_unitario_aplicado = matriz_costo.precio if matriz_costo else 0

        # Persistencia en base de datos
        super().save(*args, **kwargs)

        # 🔄 Actualizar estado en InventarioUnidad a DISTRIBUIDO
        if nuevo:
            from inventario.models import InventarioUnidad, EstadoInventario

            estado = EstadoInventario.objects.get(
                nombre_estado="DISTRIBUIDO"
            )

            if self.bolsa_hija_fk:
                InventarioUnidad.objects.filter(
                    bolsa_hija_fk=self.bolsa_hija_fk
                ).update(
                    estado_inventario_fk=estado
                )

            elif self.inventario_pediatrico_fk:
                InventarioUnidad.objects.filter(
                    inventario_pediatrico_fk=self.inventario_pediatrico_fk
                ).update(
                    estado_inventario_fk=estado
                )

            elif self.inventario_str_fk:
                InventarioUnidad.objects.filter(
                    inventario_str_fk=self.inventario_str_fk
                ).update(
                    estado_inventario_fk=estado
                )

            elif self.inventario_lavado_fk:
                InventarioUnidad.objects.filter(
                    inventario_lavado_fk=self.inventario_lavado_fk
                ).update(
                    estado_inventario_fk=estado
                )

        # Actualización en cascada del costo del detalle padre
        if self.distribucion_detalle_fk:
            self.distribucion_detalle_fk.actualizar_precio_total()


class AnulacionDistribucion(models.Model):
    fecha_anulacion = models.DateTimeField(auto_now_add=True)

    distribucion_unidad_fk = models.ForeignKey(
        'DistribucionUnidadesEscaneadas',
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
        db_table = 'anulacion_distribucion'
        verbose_name = 'Anulación de Distribución'
        verbose_name_plural = 'Anulaciones de Distribución'

    def __str__(self):
        return f"Anulación Distribución {self.id} - Unidad {self.distribucion_unidad_fk_id}"
    
    def clean(self):
        from inventario.models import InventarioUnidad

        distribucion_unidad = self.distribucion_unidad_fk
        inventario = None

        if distribucion_unidad.bolsa_hija_fk:
            inventario = InventarioUnidad.objects.get(
                bolsa_hija_fk=distribucion_unidad.bolsa_hija_fk
            )

        elif distribucion_unidad.inventario_pediatrico_fk:
            inventario = InventarioUnidad.objects.get(
                inventario_pediatrico_fk=distribucion_unidad.inventario_pediatrico_fk
            )

        elif distribucion_unidad.inventario_str_fk:
            inventario = InventarioUnidad.objects.get(
                inventario_str_fk=distribucion_unidad.inventario_str_fk
            )

        elif distribucion_unidad.inventario_lavado_fk:
            inventario = InventarioUnidad.objects.get(
                inventario_lavado_fk=distribucion_unidad.inventario_lavado_fk
            )

        if not inventario:
            raise ValidationError(
                "No se encontró la unidad en inventario."
            )

        if inventario.estado_inventario_fk.nombre_estado != "DISTRIBUIDO":
            raise ValidationError(
                f"No se puede anular la distribución porque la unidad está en estado {inventario.estado_inventario_fk.nombre_estado}."
            )
        

    def save(self, *args, **kwargs):
        nuevo = self.pk is None

        self.full_clean()

        super().save(*args, **kwargs)

        if nuevo:
            from django.utils import timezone
            from inventario.models import InventarioUnidad, EstadoInventario

            distribucion_unidad = self.distribucion_unidad_fk

            # 1. Marcar la distribución original como anulada
            distribucion_unidad.anulado = True
            distribucion_unidad.fecha_anulacion = timezone.now()
            distribucion_unidad.motivo_anulacion = self.motivo_anulacion
            distribucion_unidad.save(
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

            if distribucion_unidad.bolsa_hija_fk:
                InventarioUnidad.objects.filter(
                    bolsa_hija_fk=distribucion_unidad.bolsa_hija_fk
                ).update(
                    estado_inventario_fk=estado
                )

            elif distribucion_unidad.inventario_pediatrico_fk:
                InventarioUnidad.objects.filter(
                    inventario_pediatrico_fk=distribucion_unidad.inventario_pediatrico_fk
                ).update(
                    estado_inventario_fk=estado
                )

            elif distribucion_unidad.inventario_str_fk:
                InventarioUnidad.objects.filter(
                    inventario_str_fk=distribucion_unidad.inventario_str_fk
                ).update(
                    estado_inventario_fk=estado
                )

            elif distribucion_unidad.inventario_lavado_fk:
                InventarioUnidad.objects.filter(
                    inventario_lavado_fk=distribucion_unidad.inventario_lavado_fk
                ).update(
                    estado_inventario_fk=estado
                )
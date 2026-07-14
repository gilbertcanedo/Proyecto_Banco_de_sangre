from django.db import models

# Create your models here.

from django.core.exceptions import ValidationError
from django.apps import apps
from django.utils import timezone
from django.db.models.signals import post_save
from django.dispatch import receiver
from simple_history.models import HistoricalRecords



class Hospital(models.Model):
    nombre = models.CharField(max_length=150, unique=True, verbose_name="Nombre del Hospital")
    ubicacion = models.CharField(max_length=255, verbose_name="Ubicación / Dirección")
    numero = models.CharField(max_length=20, verbose_name="Número de Teléfono / Contacto")

    class Meta:
        db_table = 'hospital'
        verbose_name = 'Hospital'
        verbose_name_plural = 'Hospitales'

    def __str__(self):
        return self.nombre


class TipoPaciente(models.Model):
    nombre = models.CharField(max_length=100, unique=True, verbose_name="Nombre del Tipo de Paciente")
    caracteristica = models.TextField(blank=True, null=True, verbose_name="Características / Descripción")

    class Meta:
        db_table = 'tipo_paciente'
        verbose_name = 'Tipo de Paciente'
        verbose_name_plural = 'Tipos de Pacientes'

    def __str__(self):
        return self.nombre

class EntregaPaciente(models.Model):
    numero_solicitud = models.BigIntegerField(unique=True)
    fecha_entrega = models.DateField()
    hora_entrega = models.TimeField()
    tipo_cambio_moneda_oficial = models.DecimalField(max_digits=10, decimal_places=4, blank=True, null=True)
    
    # Datos clínicos obligatorios del Paciente
    nombre_paciente = models.CharField(max_length=255, verbose_name="Nombre del Paciente")
    documento = models.CharField(max_length=50, verbose_name="Documento de Identidad")
    hospital_fk = models.ForeignKey('Hospital', on_delete=models.CASCADE, verbose_name="Hospital de Origen")
    tipo_paciente_fk = models.ForeignKey('TipoPaciente', on_delete=models.CASCADE, verbose_name="Tipo de Paciente")

    history = HistoricalRecords()

    class Meta:
        db_table = 'entrega_paciente'
        verbose_name = 'Entrega a Paciente'
        verbose_name_plural = 'Entregas a Pacientes'
        indexes = [
            models.Index(fields=['fecha_entrega'], name='idx_entrega_fecha'),
            models.Index(fields=['numero_solicitud'], name='idx_entrega_solicitud'),
            models.Index(fields=['documento'], name='idx_entrega_documento'),
        ]

    def __str__(self):
        return f"Entrega {self.id} - Paciente: {self.nombre_paciente}"


class EntregaPacienteDetalle(models.Model):
    entrega_fk = models.ForeignKey(EntregaPaciente, on_delete=models.CASCADE, related_name='detalles')
    tipo_hemocomponente_fk = models.ForeignKey('productos.TipoHemocomponente', on_delete=models.CASCADE)
    grupo_sanguineo_fk = models.ForeignKey('base.GrupoSanguineo', on_delete=models.CASCADE)
    cantidad_solicitada = models.IntegerField()
    cantidad_entregada = models.IntegerField(default=0)
    precio_total_fila = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)

    class Meta:
        db_table = 'entrega_paciente_detalle'

    def clean(self):
        if self.cantidad_entregada > self.cantidad_solicitada:
            raise ValidationError('La cantidad entregada no puede superar la solicitada.')
        if self.cantidad_solicitada <= 0:
            raise ValidationError('La cantidad solicitada debe ser mayor a 0.')

    def actualizar_precio_total(self):
        total = self.unidades_escaneadas.aggregate(
            total_acumulado=models.Sum('precio_unitario_aplicado')
        )['total_acumulado'] or 0.00
        self.precio_total_fila = total
        self.save(update_fields=['precio_total_fila'])

    def __str__(self):
        return f"Detalle {self.id} - {self.tipo_hemocomponente_fk.codigo}"




class EntregaPacienteUnidades(models.Model):
    entrega_detalle_fk = models.ForeignKey(
        'EntregaPacienteDetalle', 
        on_delete=models.CASCADE, 
        related_name='unidades_escaneadas'
    )
    tipo_tarifa_fk = models.ForeignKey(
        'productos.TipoTarifa', 
        on_delete=models.CASCADE,
        verbose_name="Tipo de Tarifa"
    )
    precio_unitario_aplicado = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    escaneado_en = models.DateTimeField(auto_now_add=True)
    usuario_registro_fk = models.ForeignKey(
        'personal.PersonalResponsable',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name="Usuario de Registro"
    )

    anulado = models.BooleanField(default=False)
    fecha_anulacion = models.DateTimeField(blank=True, null=True)
    motivo_anulacion = models.TextField(blank=True, null=True)

    

    # 🔄 MAPEO POLIMÓRFICO CORREGIDO: Removidos los db_column para que use el estándar real de SQLite
    bolsa_hija_fk = models.ForeignKey('produccion.BolsaHija', on_delete=models.CASCADE, null=True, blank=True)
    inventario_pediatrico_fk = models.ForeignKey('procesamiento.InventarioPediatrico', on_delete=models.CASCADE, null=True, blank=True)
    inventario_lavado_fk = models.ForeignKey('procesamiento.InventarioLavado', on_delete=models.CASCADE, null=True, blank=True)
    inventario_str_fk = models.ForeignKey('procesamiento.InventarioStr', on_delete=models.CASCADE, null=True, blank=True)

    history = HistoricalRecords()

    class Meta:
        db_table = 'entrega_paciente_unidades'
        verbose_name = 'Unidad Entregada a Paciente'
        verbose_name_plural = 'Unidades Entregadas a Pacientes'
        # 💡 Sin constraints a nivel de BD para garantizar la compatibilidad con SQLite
        constraints = [
            models.UniqueConstraint(
                fields=['bolsa_hija_fk'],
                condition=models.Q(
                    bolsa_hija_fk__isnull=False,
                    anulado=False
                ),
                name='unique_bolsa_entrega_activa'
            ),

            models.UniqueConstraint(
                fields=['inventario_pediatrico_fk'],
                condition=models.Q(
                    inventario_pediatrico_fk__isnull=False,
                    anulado=False
                ),
                name='unique_pediatrico_entrega_activa'
            ),

            models.UniqueConstraint(
                fields=['inventario_str_fk'],
                condition=models.Q(
                    inventario_str_fk__isnull=False,
                    anulado=False
                ),
                name='unique_str_entrega_activa'
            ),

            models.UniqueConstraint(
                fields=['inventario_lavado_fk'],
                condition=models.Q(
                    inventario_lavado_fk__isnull=False,
                    anulado=False
                ),
                name='unique_lavado_entrega_activa'
            ),

            models.CheckConstraint(
                condition=(
                    models.Q(bolsa_hija_fk__isnull=False, inventario_pediatrico_fk__isnull=True,  inventario_str_fk__isnull=True,  inventario_lavado_fk__isnull=True) |
                    models.Q(bolsa_hija_fk__isnull=True,  inventario_pediatrico_fk__isnull=False, inventario_str_fk__isnull=True,  inventario_lavado_fk__isnull=True) |
                    models.Q(bolsa_hija_fk__isnull=True,  inventario_pediatrico_fk__isnull=True,  inventario_str_fk__isnull=False, inventario_lavado_fk__isnull=True) |
                    models.Q(bolsa_hija_fk__isnull=True,  inventario_pediatrico_fk__isnull=True,  inventario_str_fk__isnull=True,  inventario_lavado_fk__isnull=False)
                ),
                name='check_entrega_paciente_exactamente_una_unidad',
            ),
        ]
    def __str__(self):
        if self.bolsa_hija_fk:
            return f"Entrega {self.id} - {self.bolsa_hija_fk.codigo_hijo}"
        elif self.inventario_pediatrico_fk:
            return f"Entrega {self.id} - {self.inventario_pediatrico_fk.codigo_barras_pediatrico}"
        elif self.inventario_str_fk:
            return f"Entrega {self.id} - {self.inventario_str_fk.codigo_barras_str}"
        elif self.inventario_lavado_fk:
            return f"Entrega {self.id} - {self.inventario_lavado_fk.codigo_barras_lavado}"
        return f"Entrega {self.id}"

    def clean(self):
        super().clean()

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
                "Error de Integridad: No es posible vincular múltiples unidades físicas a una sola fila de entrega."
            )

        Almacenamiento = apps.get_model('inventario', 'Almacenamiento')

        q_filter = models.Q()

        if self.bolsa_hija_fk:
            q_filter = models.Q(bolsa_hija_fk=self.bolsa_hija_fk)

        elif self.inventario_pediatrico_fk:
            q_filter = models.Q(inventario_pediatrico_fk=self.inventario_pediatrico_fk)

        elif self.inventario_str_fk:
            q_filter = models.Q(inventario_str_fk=self.inventario_str_fk)

        elif self.inventario_lavado_fk:
            q_filter = models.Q(inventario_lavado_fk=self.inventario_lavado_fk)

        almacen_ocupado = Almacenamiento.objects.filter(
            q_filter,
            estado='OCUPADO'
        ).exists()

        # if not almacen_ocupado:
        #     raise ValidationError(
        #         "Error de Inventario: El componente escaneado no se encuentra disponible u ocupando una posición válida en almacenamiento."
        #     )

        if not self.pk:
            if self.bolsa_hija_fk and EntregaPacienteUnidades.objects.filter(
                bolsa_hija_fk=self.bolsa_hija_fk,
                anulado=False
            ).exists():
                raise ValidationError(
                    f"La Bolsa Hija '{self.bolsa_hija_fk.codigo_hijo}' ya fue entregada a un paciente previamente."
                )

            if self.inventario_pediatrico_fk and EntregaPacienteUnidades.objects.filter(
                inventario_pediatrico_fk=self.inventario_pediatrico_fk,
                anulado=False
            ).exists():
                raise ValidationError(
                    f"La unidad Pediátrica '{self.inventario_pediatrico_fk.codigo_barras_pediatrico}' ya cuenta con un registro de entrega."
                )

            if self.inventario_str_fk and EntregaPacienteUnidades.objects.filter(
                inventario_str_fk=self.inventario_str_fk,
                anulado=False
            ).exists():
                raise ValidationError(
                    f"La unidad STR '{self.inventario_str_fk.codigo_barras_str}' ya fue despachada a un paciente."
                )

            if self.inventario_lavado_fk and EntregaPacienteUnidades.objects.filter(
                inventario_lavado_fk=self.inventario_lavado_fk,
                anulado=False
            ).exists():
                raise ValidationError(
                    f"La bolsa de Producto Lavado '{self.inventario_lavado_fk.codigo_barras_lavado}' ya ha sido entregada."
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
                inventario.validar_disponible_para_salida()

    def save(self, *args, **kwargs):
        nuevo = self.pk is None

        self.full_clean()

        if not hasattr(self, 'tipo_tarifa_fk') or not self.tipo_tarifa_fk:
            super().save(*args, **kwargs)
            return

        if nuevo:
            try:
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

                matriz_costo = HemocomponenteCosto.objects.get(
                    tipo_hemocomponente_fk=extraer_hemocomponente,
                    volumen_fk=extraer_volumen,
                    tipo_tarifa_fk=self.tipo_tarifa_fk
                )

                self.precio_unitario_aplicado = matriz_costo.precio

            except HemocomponenteCosto.DoesNotExist:
                raise ValidationError(
                    f"Error de Catálogo: No hay costo configurado para {extraer_hemocomponente} ({extraer_volumen}) con la tarifa '{self.tipo_tarifa_fk}'."
                )

        super().save(*args, **kwargs)

        if nuevo:
            from inventario.models import InventarioUnidad, EstadoInventario

            estado = EstadoInventario.objects.get(
                nombre_estado="ENTREGADO A PACIENTE"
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

        if self.entrega_detalle_fk:
            self.entrega_detalle_fk.actualizar_precio_total()

class AnulacionEntregaPaciente(models.Model):
    fecha_anulacion = models.DateTimeField(auto_now_add=True)

    entrega_unidad_fk = models.ForeignKey(
        'EntregaPacienteUnidades',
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
        db_table = 'anulacion_entrega_paciente'
        verbose_name = 'Anulación de Entrega a Paciente'
        verbose_name_plural = 'Anulaciones de Entregas a Pacientes'

    def __str__(self):
        return f"Anulación Entrega {self.id} - Unidad {self.entrega_unidad_fk_id}"
    
    def clean(self):
        from inventario.models import InventarioUnidad

        entrega_unidad = self.entrega_unidad_fk
        inventario = None

        if entrega_unidad.bolsa_hija_fk:
            inventario = InventarioUnidad.objects.get(
                bolsa_hija_fk=entrega_unidad.bolsa_hija_fk
            )

        elif entrega_unidad.inventario_pediatrico_fk:
            inventario = InventarioUnidad.objects.get(
                inventario_pediatrico_fk=entrega_unidad.inventario_pediatrico_fk
            )

        elif entrega_unidad.inventario_str_fk:
            inventario = InventarioUnidad.objects.get(
                inventario_str_fk=entrega_unidad.inventario_str_fk
            )

        elif entrega_unidad.inventario_lavado_fk:
            inventario = InventarioUnidad.objects.get(
                inventario_lavado_fk=entrega_unidad.inventario_lavado_fk
            )

        if not inventario:
            raise ValidationError(
                "No se encontró la unidad en inventario."
            )

        if inventario.estado_inventario_fk.nombre_estado != "ENTREGADO A PACIENTE":
            raise ValidationError(
                f"No se puede anular la entrega porque la unidad está en estado {inventario.estado_inventario_fk.nombre_estado}."
            )
        

    def save(self, *args, **kwargs):
        nuevo = self.pk is None

        self.full_clean()

        super().save(*args, **kwargs)

        if nuevo:
            from django.utils import timezone
            from inventario.models import InventarioUnidad, EstadoInventario

            entrega_unidad = self.entrega_unidad_fk

            # 1. Marcar la entrega original como anulada
            entrega_unidad.anulado = True
            entrega_unidad.fecha_anulacion = timezone.now()
            entrega_unidad.motivo_anulacion = self.motivo_anulacion
            entrega_unidad.save(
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

            if entrega_unidad.bolsa_hija_fk:
                InventarioUnidad.objects.filter(
                    bolsa_hija_fk=entrega_unidad.bolsa_hija_fk
                ).update(
                    estado_inventario_fk=estado
                )

            elif entrega_unidad.inventario_pediatrico_fk:
                InventarioUnidad.objects.filter(
                    inventario_pediatrico_fk=entrega_unidad.inventario_pediatrico_fk
                ).update(
                    estado_inventario_fk=estado
                )

            elif entrega_unidad.inventario_str_fk:
                InventarioUnidad.objects.filter(
                    inventario_str_fk=entrega_unidad.inventario_str_fk
                ).update(
                    estado_inventario_fk=estado
                )

            elif entrega_unidad.inventario_lavado_fk:
                InventarioUnidad.objects.filter(
                    inventario_lavado_fk=entrega_unidad.inventario_lavado_fk
                ).update(
                    estado_inventario_fk=estado
                )    


class ReservaHemocomponente(models.Model):
    fecha_reserva = models.DateTimeField(auto_now_add=True)
    observacion = models.TextField(blank=True, null=True)
    usuario_responsable_fk = models.ForeignKey(
        'personal.PersonalResponsable',
        on_delete=models.CASCADE,
        blank=True,
        null=True
    )

    nombre_paciente = models.CharField(max_length=255)
    documento_paciente = models.CharField(max_length=50, blank=True, null=True)

    bolsa_hija_fk = models.ForeignKey(
        'produccion.BolsaHija',
        on_delete=models.CASCADE,
        null=True,
        blank=True
    )

    inventario_pediatrico_fk = models.ForeignKey(
        'procesamiento.InventarioPediatrico',
        on_delete=models.CASCADE,
        null=True,
        blank=True
    )

    inventario_lavado_fk = models.ForeignKey(
        'procesamiento.InventarioLavado',
        on_delete=models.CASCADE,
        null=True,
        blank=True
    )

    inventario_str_fk = models.ForeignKey(
        'procesamiento.InventarioStr',
        on_delete=models.CASCADE,
        null=True,
        blank=True
    )

    class Meta:
        db_table = 'reserva_hemocomponente'
        verbose_name = 'Reserva de Hemocomponente'
        verbose_name_plural = 'Reservas de Hemocomponentes'

    def __str__(self):
        return f"Reserva {self.id} - {self.nombre_paciente}"
    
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
                "Debe seleccionar una unidad para reservar."
            )

        if cantidad > 1:
            raise ValidationError(
                "Solo puede reservar una unidad por registro."
            )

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

        self.full_clean()

        super().save(*args, **kwargs)

        if nuevo:

            from inventario.models import InventarioUnidad
            from inventario.models import EstadoInventario

            estado = EstadoInventario.objects.get(
                nombre_estado="RESERVADO"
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


class AnulacionReservaHemocomponente(models.Model):
    fecha_anulacion = models.DateTimeField(auto_now_add=True)

    reserva_fk = models.ForeignKey(
        'ReservaHemocomponente',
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
        db_table = 'anulacion_reserva_hemocomponente'
        verbose_name = 'Anulación de Reserva de Hemocomponente'
        verbose_name_plural = 'Anulaciones de Reservas de Hemocomponentes'

    def __str__(self):
        return f"Anulación Reserva {self.id} - Reserva {self.reserva_fk_id}"
    
    def clean(self):
        from inventario.models import InventarioUnidad

        reserva = self.reserva_fk
        inventario = None

        if reserva.bolsa_hija_fk:
            inventario = InventarioUnidad.objects.get(
                bolsa_hija_fk=reserva.bolsa_hija_fk
            )

        elif reserva.inventario_pediatrico_fk:
            inventario = InventarioUnidad.objects.get(
                inventario_pediatrico_fk=reserva.inventario_pediatrico_fk
            )

        elif reserva.inventario_str_fk:
            inventario = InventarioUnidad.objects.get(
                inventario_str_fk=reserva.inventario_str_fk
            )

        elif reserva.inventario_lavado_fk:
            inventario = InventarioUnidad.objects.get(
                inventario_lavado_fk=reserva.inventario_lavado_fk
            )

        if not inventario:
            raise ValidationError(
                "No se encontró la unidad en inventario."
            )

        if inventario.estado_inventario_fk.nombre_estado != "RESERVADO":
            raise ValidationError(
                f"No se puede anular la reserva porque la unidad está en estado {inventario.estado_inventario_fk.nombre_estado}."
            )
        

    def save(self, *args, **kwargs):
        nuevo = self.pk is None

        self.full_clean()

        super().save(*args, **kwargs)

        if nuevo:
            from inventario.models import InventarioUnidad, EstadoInventario

            reserva = self.reserva_fk

            estado = EstadoInventario.objects.get(
                nombre_estado="EN ALMACEN"
            )

            if reserva.bolsa_hija_fk:
                InventarioUnidad.objects.filter(
                    bolsa_hija_fk=reserva.bolsa_hija_fk
                ).update(
                    estado_inventario_fk=estado
                )

            elif reserva.inventario_pediatrico_fk:
                InventarioUnidad.objects.filter(
                    inventario_pediatrico_fk=reserva.inventario_pediatrico_fk
                ).update(
                    estado_inventario_fk=estado
                )

            elif reserva.inventario_str_fk:
                InventarioUnidad.objects.filter(
                    inventario_str_fk=reserva.inventario_str_fk
                ).update(
                    estado_inventario_fk=estado
                )

            elif reserva.inventario_lavado_fk:
                InventarioUnidad.objects.filter(
                    inventario_lavado_fk=reserva.inventario_lavado_fk
                ).update(
                    estado_inventario_fk=estado
                )    

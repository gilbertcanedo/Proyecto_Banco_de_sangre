from django.db import models
from django.core.exceptions import ValidationError
from simple_history.models import HistoricalRecords

class EstadoInventario(models.Model):
    nombre_estado = models.CharField(
        max_length=50,
        unique=True
    )

    class Meta:
        db_table = 'estado_inventario'
        verbose_name = 'Estado de Inventario'
        verbose_name_plural = 'Estados de Inventario'
        ordering = ['id']

    def __str__(self):
        return self.nombre_estado
    
class TipoPosicion(models.Model):
    equipo_almacenamiento_fk = models.ForeignKey('centros.EquipoAlmacenamiento', on_delete=models.CASCADE)
    fila = models.CharField(max_length=5)
    columna = models.CharField(max_length=5)
    ocupada = models.BooleanField(default=False)

    class Meta:
        db_table = 'tipo_posicion'
        verbose_name = 'Tipo de Posición'
        verbose_name_plural = 'Tipos de Posición'
        unique_together = [['equipo_almacenamiento_fk', 'fila', 'columna']]

    def __str__(self):
        return f"{self.equipo_almacenamiento_fk} - Fila:{self.fila} Col:{self.columna}"



class InventarioUnidad(models.Model):

    fecha_estado_actual = models.DateTimeField(auto_now_add=True)

    estado_inventario_fk = models.ForeignKey(
        'inventario.EstadoInventario',
        on_delete=models.PROTECT
    )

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

    inventario_str_fk = models.ForeignKey(
        'procesamiento.InventarioStr',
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

    history = HistoricalRecords()

    class Meta:
        db_table = 'inventario_unidad'
        verbose_name = 'Inventario de Unidad'
        verbose_name_plural = 'Inventario de Unidades'
        ordering = ['-id']
        indexes = [
            models.Index(fields=['estado_inventario_fk'], name='idx_inventario_estado'),
        ]
        constraints = [
            models.CheckConstraint(
                condition=(
                    models.Q(bolsa_hija_fk__isnull=False, inventario_pediatrico_fk__isnull=True,  inventario_str_fk__isnull=True,  inventario_lavado_fk__isnull=True) |
                    models.Q(bolsa_hija_fk__isnull=True,  inventario_pediatrico_fk__isnull=False, inventario_str_fk__isnull=True,  inventario_lavado_fk__isnull=True) |
                    models.Q(bolsa_hija_fk__isnull=True,  inventario_pediatrico_fk__isnull=True,  inventario_str_fk__isnull=False, inventario_lavado_fk__isnull=True) |
                    models.Q(bolsa_hija_fk__isnull=True,  inventario_pediatrico_fk__isnull=True,  inventario_str_fk__isnull=True,  inventario_lavado_fk__isnull=False)
                ),
                name='check_inventariounidad_exactamente_una_unidad',
            ),
        ]

    def __str__(self):

        if self.bolsa_hija_fk:
            return self.bolsa_hija_fk.codigo_hijo

        elif self.inventario_pediatrico_fk:
            return self.inventario_pediatrico_fk.codigo_barras_pediatrico

        elif self.inventario_str_fk:
            return self.inventario_str_fk.codigo_barras_str

        elif self.inventario_lavado_fk:
            return self.inventario_lavado_fk.codigo_barras_lavado

        return f"Inventario {self.id}"
    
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
                "Debe existir exactamente una unidad física asociada."
            )

        if cantidad > 1:
            raise ValidationError(
                "Solo una unidad física puede asociarse por registro."
            )
        
        if not self.validar_no_usada_en_ningun_proceso():
            raise ValidationError(
                "Esta unidad ya fue utilizada en otro proceso (Distribución, Entrega o Baja).")
        

    def esta_disponible(self):
        return (
            self.estado_inventario_fk
            and self.estado_inventario_fk.nombre_estado == "EN ALMACEN"
        )    
    
    def validar_disponible_para_salida(self):

        if self.esta_vencida():
            raise ValidationError(
                "La unidad está vencida y no puede ser utilizada."
            )

        if not self.esta_disponible():
            raise ValidationError(
                f"La unidad no está disponible. Estado actual: {self.estado_inventario_fk.nombre_estado}"
            )
                    
    def puede_usarse(self):
        from django.core.exceptions import ValidationError

        if not self.validar_no_usada_en_ningun_proceso():
            raise ValidationError(
                "La unidad ya fue utilizada en otro proceso y no puede reutilizarse."
            )    
        
    def cambiar_estado(self, nuevo_estado):
        self.estado_inventario_fk = nuevo_estado
        self.fecha_estado_actual = self.fecha_estado_actual or self.fecha_estado_actual
        self.save()
        
    def esta_activa_en_otro_proceso(self):
        from distribucion.models import DistribucionUnidadesEscaneadas
        from despachos_pacientes.models import EntregaPacienteUnidades
        from rechazos.models import BajaHemocomponente

        if self.bolsa_hija_fk:

            if DistribucionUnidadesEscaneadas.objects.filter(bolsa_hija_fk=self.bolsa_hija_fk).exists():
                return True

            if EntregaPacienteUnidades.objects.filter(bolsa_hija_fk=self.bolsa_hija_fk).exists():
                return True

            if BajaHemocomponente.objects.filter(bolsa_hija_fk=self.bolsa_hija_fk).exists():
                return True

        return False    
    
    def obtener_fecha_vencimiento(self):

        if self.bolsa_hija_fk:
            return self.bolsa_hija_fk.fecha_vencimiento

        elif self.inventario_pediatrico_fk:
            return self.inventario_pediatrico_fk.fecha_vencimiento

        elif self.inventario_str_fk:
            return self.inventario_str_fk.fecha_vencimiento

        elif self.inventario_lavado_fk:
            return self.inventario_lavado_fk.fecha_vencimiento

        return None
    
    def obtener_tipo_hemocomponente(self):

        if self.bolsa_hija_fk:
            return self.bolsa_hija_fk.tipo_hemocomponente_fk

        elif self.inventario_pediatrico_fk:
            return self.inventario_pediatrico_fk.tipo_hemocomponente

        elif self.inventario_str_fk:
            return self.inventario_str_fk.tipo_hemocomponente

        elif self.inventario_lavado_fk:
            return self.inventario_lavado_fk.tipo_hemocomponente

        return None
    

    def obtener_grupo_sanguineo(self):

        if self.bolsa_hija_fk:
            return self.bolsa_hija_fk.id_grupo_sanguineo

        elif self.inventario_pediatrico_fk:
            return self.inventario_pediatrico_fk.id_grupo_sanguineo

        elif self.inventario_str_fk:
            return self.inventario_str_fk.id_grupo_sanguineo

        elif self.inventario_lavado_fk:
            return self.inventario_lavado_fk.id_grupo_sanguineo

        return None

    def esta_vencida(self):
        from django.utils import timezone

        fecha_vencimiento = self.obtener_fecha_vencimiento()

        if not fecha_vencimiento:
            return False

        return fecha_vencimiento < timezone.localdate()

    
    def validar_no_usada_en_ningun_proceso(self):
        from distribucion.models import DistribucionUnidadesEscaneadas
        from despachos_pacientes.models import EntregaPacienteUnidades
        from rechazos.models import BajaHemocomponente

        if self.bolsa_hija_fk:

            if DistribucionUnidadesEscaneadas.objects.filter(bolsa_hija_fk=self.bolsa_hija_fk,anulado=False).exists():
                return False

            if EntregaPacienteUnidades.objects.filter(bolsa_hija_fk=self.bolsa_hija_fk,anulado=False).exists():
                return False

            if BajaHemocomponente.objects.filter(bolsa_hija_fk=self.bolsa_hija_fk,anulado=False).exists():
                return False

        if self.inventario_pediatrico_fk:

            if DistribucionUnidadesEscaneadas.objects.filter(inventario_pediatrico_fk=self.inventario_pediatrico_fk,anulado=False).exists():
                return False

            if EntregaPacienteUnidades.objects.filter(inventario_pediatrico_fk=self.inventario_pediatrico_fk,anulado=False).exists():
                return False

            if BajaHemocomponente.objects.filter(inventario_pediatrico_fk=self.inventario_pediatrico_fk,anulado=False).exists():
                return False

        if self.inventario_str_fk:

            if DistribucionUnidadesEscaneadas.objects.filter(inventario_str_fk=self.inventario_str_fk,anulado=False).exists():
                return False

            if EntregaPacienteUnidades.objects.filter(inventario_str_fk=self.inventario_str_fk,anulado=False).exists():
                return False

            if BajaHemocomponente.objects.filter(inventario_str_fk=self.inventario_str_fk,anulado=False).exists():
                return False

        if self.inventario_lavado_fk:

            if DistribucionUnidadesEscaneadas.objects.filter(inventario_lavado_fk=self.inventario_lavado_fk,anulado=False).exists():
                return False

            if EntregaPacienteUnidades.objects.filter(inventario_lavado_fk=self.inventario_lavado_fk,anulado=False).exists():
                return False

            if BajaHemocomponente.objects.filter(inventario_lavado_fk=self.inventario_lavado_fk,anulado=False).exists():
                return False

        return True
    
    def bloquear_si_ya_fue_usada(self):
        if not self.validar_no_usada_en_ningun_proceso():
            raise ValidationError("Esta unidad ya fue utilizada en otro proceso.")
    
    def save(self, *args, **kwargs):

        self.full_clean()

        # Solo para registros nuevos
        if self.pk is None and self.estado_inventario_fk_id is None:
            self.estado_inventario_fk = EstadoInventario.objects.get(
                nombre_estado="EN ALMACEN"
            )

        super().save(*args, **kwargs)


class Almacenamiento(models.Model):
    ESTADO_CHOICES = [
        ('DISPONIBLE', 'Disponible'),
        ('OCUPADO', 'Ocupado'),
        ('VENCIDO', 'Vencido'),
        ('RECHAZADO', 'Rechazado'),
    ]

    fecha_liberacion = models.DateField(blank=True, null=True)
    tipo_posicion_fk = models.ForeignKey(TipoPosicion, on_delete=models.CASCADE)
    estado = models.CharField(max_length=20, default='Disponible', choices=ESTADO_CHOICES)

    bolsa_hija_fk = models.ForeignKey('produccion.BolsaHija', on_delete=models.CASCADE, null=True, blank=True)
    inventario_pediatrico_fk = models.ForeignKey('procesamiento.InventarioPediatrico', on_delete=models.CASCADE, null=True, blank=True, db_column='inventario_pediatrico_FK')
    inventario_lavado_fk = models.ForeignKey('procesamiento.InventarioLavado', on_delete=models.CASCADE, null=True, blank=True, db_column='inventario_lavado_FK')
    inventario_str_fk = models.ForeignKey('procesamiento.InventarioStr', on_delete=models.CASCADE, null=True, blank=True, db_column='inventario_str_FK')

    history = HistoricalRecords()

    class Meta:
        db_table = 'almacenamiento'
        verbose_name = 'Almacenamiento'
        verbose_name_plural = 'Almacenamientos'
        indexes = [
            models.Index(fields=['fecha_liberacion'], name='idx_alm_fecha_liberacion'),
        ]
        constraints = [
            models.CheckConstraint(
                condition=(
                    models.Q(bolsa_hija_fk__isnull=False, inventario_pediatrico_fk__isnull=True,  inventario_str_fk__isnull=True,  inventario_lavado_fk__isnull=True) |
                    models.Q(bolsa_hija_fk__isnull=True,  inventario_pediatrico_fk__isnull=False, inventario_str_fk__isnull=True,  inventario_lavado_fk__isnull=True) |
                    models.Q(bolsa_hija_fk__isnull=True,  inventario_pediatrico_fk__isnull=True,  inventario_str_fk__isnull=False, inventario_lavado_fk__isnull=True) |
                    models.Q(bolsa_hija_fk__isnull=True,  inventario_pediatrico_fk__isnull=True,  inventario_str_fk__isnull=True,  inventario_lavado_fk__isnull=False)
                ),
                name='check_almacenamiento_exactamente_una_unidad',
            ),
        ]

    def __str__(self):
        if self.bolsa_hija_fk:
            return f"{self.bolsa_hija_fk.codigo_hijo} - {self.estado}"
        elif self.inventario_pediatrico_fk:
            return f"{self.inventario_pediatrico_fk.codigo_barras_pediatrico} - {self.estado}"
        elif self.inventario_str_fk:
            return f"{self.inventario_str_fk.codigo_barras_str} - {self.estado}"
        elif self.inventario_lavado_fk:
            return f"{self.inventario_lavado_fk.codigo_barras_lavado} - {self.estado}"
        return f"Almacenamiento {self.id} - {self.estado}"

    def save(self, *args, **kwargs):
        # Usa _fk_id (valor crudo de la FK) para evitar queries innecesarias
        # y usa filter().update() para evitar sobrescribir con objeto stale.
        tiene_unidad = any([
            self.bolsa_hija_fk_id,
            self.inventario_pediatrico_fk_id,
            self.inventario_str_fk_id,
            self.inventario_lavado_fk_id,
        ])

        if tiene_unidad and not self.fecha_liberacion:
            self.estado = 'OCUPADO'
            TipoPosicion.objects.filter(pk=self.tipo_posicion_fk_id).update(ocupada=True)
        else:
            self.estado = 'DISPONIBLE'
            TipoPosicion.objects.filter(pk=self.tipo_posicion_fk_id).update(ocupada=False)

        super().save(*args, **kwargs)


class InventarioResumenDiario(models.Model):
    fecha = models.DateField()

    estado_inventario_fk = models.ForeignKey(
        'inventario.EstadoInventario',
        on_delete=models.PROTECT
    )

    total = models.PositiveIntegerField(default=0)

    class Meta:
        db_table = 'inventario_resumen_diario'
        verbose_name = 'Resumen Diario de Inventario'
        verbose_name_plural = 'Resúmenes Diarios de Inventario'
        constraints = [
            models.UniqueConstraint(
                fields=[
                    'fecha',
                    'estado_inventario_fk',
                ],
                name='unique_resumen_diario_estado'
            )
        ]

    def __str__(self):
        return f"{self.fecha} - {self.estado_inventario_fk} - {self.total}"
    

from django.utils import timezone
from django.db.models import Count


def generar_resumen_diario_inventario(fecha=None):
    if fecha is None:
        fecha = timezone.localdate()

    datos = (
        InventarioUnidad.objects
        .values('estado_inventario_fk')
        .annotate(total=Count('id'))
    )

    for item in datos:
        InventarioResumenDiario.objects.update_or_create(
            fecha=fecha,
            estado_inventario_fk_id=item['estado_inventario_fk'],
            defaults={
                'total': item['total']
            }
        )    

def generar_resumen_diario_inventario_detalle(fecha=None):
    if fecha is None:
        fecha = timezone.localdate()

    resumen = {}

    unidades = InventarioUnidad.objects.select_related(
        'estado_inventario_fk',
        'bolsa_hija_fk__tipo_hemocomponente_fk',
        'bolsa_hija_fk__id_grupo_sanguineo',
        'inventario_pediatrico_fk__tipo_hemocomponente',
        'inventario_pediatrico_fk__id_grupo_sanguineo',
        'inventario_str_fk__tipo_hemocomponente',
        'inventario_str_fk__id_grupo_sanguineo',
        'inventario_lavado_fk__tipo_hemocomponente',
        'inventario_lavado_fk__id_grupo_sanguineo',
    )

    for unidad in unidades:
        tipo = unidad.obtener_tipo_hemocomponente()
        grupo = unidad.obtener_grupo_sanguineo()

        if not tipo or not grupo:
            continue

        clave = (
            unidad.estado_inventario_fk_id,
            tipo.id,
            grupo.id
        )

        resumen[clave] = resumen.get(clave, 0) + 1

    for (estado_id, tipo_id, grupo_id), total in resumen.items():
        InventarioResumenDiarioDetalle.objects.update_or_create(
            fecha=fecha,
            estado_inventario_fk_id=estado_id,
            tipo_hemocomponente_fk_id=tipo_id,
            grupo_sanguineo_fk_id=grupo_id,
            defaults={
                'total': total
            }
        )        


class InventarioResumenDiarioDetalle(models.Model):
    fecha = models.DateField()

    estado_inventario_fk = models.ForeignKey(
        'inventario.EstadoInventario',
        on_delete=models.PROTECT
    )

    tipo_hemocomponente_fk = models.ForeignKey(
        'productos.TipoHemocomponente',
        on_delete=models.PROTECT
    )

    grupo_sanguineo_fk = models.ForeignKey(
        'base.GrupoSanguineo',
        on_delete=models.PROTECT
    )

    total = models.PositiveIntegerField(default=0)

    class Meta:
        db_table = 'inventario_resumen_diario_detalle'
        verbose_name = 'Resumen Diario Detallado de Inventario'
        verbose_name_plural = 'Resúmenes Diarios Detallados de Inventario'
        constraints = [
            models.UniqueConstraint(
                fields=[
                    'fecha',
                    'estado_inventario_fk',
                    'tipo_hemocomponente_fk',
                    'grupo_sanguineo_fk',
                ],
                name='unique_resumen_diario_detalle'
            )
        ]

    def __str__(self):
        return f"{self.fecha} - {self.estado_inventario_fk} - {self.tipo_hemocomponente_fk} - {self.grupo_sanguineo_fk} - {self.total}"        
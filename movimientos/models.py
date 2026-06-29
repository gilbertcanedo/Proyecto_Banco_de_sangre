from django.db import models


class TiposMovimiento(models.Model):
    nombre_movimiento = models.CharField(max_length=50)

    class Meta:
        db_table = 'tipos_movimiento'
        verbose_name = 'Tipo de Movimiento'
        verbose_name_plural = 'Tipos de Movimiento'

    def __str__(self):
        return self.nombre_movimiento


class ConceptosMovimiento(models.Model):
    id_tipo_movimiento_fk = models.ForeignKey(TiposMovimiento, on_delete=models.CASCADE)
    nombre_concepto = models.CharField(max_length=100)

    class Meta:
        db_table = 'conceptos_movimiento'
        verbose_name = 'Concepto de Movimiento'
        verbose_name_plural = 'Conceptos de Movimiento'

    def __str__(self):
        return f"{self.id_tipo_movimiento_fk.nombre_movimiento} - {self.nombre_concepto}"


class MovimientosInventario(models.Model):
    id_bolsa_hija_fk = models.ForeignKey('produccion.BolsaHija', on_delete=models.CASCADE)
    id_concepto_fk = models.ForeignKey(ConceptosMovimiento, on_delete=models.CASCADE)
    fecha_movimiento = models.DateTimeField(auto_now_add=True)
    usuario_registro_fk = models.ForeignKey('personal.PersonalResponsable', on_delete=models.CASCADE)
    observacion_extra = models.CharField(max_length=150, blank=True, null=True)

    class Meta:
        db_table = 'movimientos_inventario'
        verbose_name = 'Movimiento de Inventario'
        verbose_name_plural = 'Movimientos de Inventario'

    def __str__(self):
        return f"Movimiento {self.id} - {self.id_bolsa_hija_fk.codigo_hijo} - {self.id_concepto_fk}"
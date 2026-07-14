from django.db import models


class TipoTiempo(models.Model):
    descripcion = models.TextField(blank=True, null=True)
    caracteristica = models.CharField(max_length=100, blank=True, null=True)

    class Meta:
        db_table = 'tipo_tiempo'
        verbose_name = 'Tipo de Tiempo'
        verbose_name_plural = 'Tipos de Tiempo'

    def __str__(self):
        return self.caracteristica or f"TipoTiempo {self.id}"


class Volumen(models.Model):
    cantidad = models.IntegerField()  # NUEVO: cantidad INT NOT NULL
    unidad = models.CharField(max_length=20, default='ml')  # NUEVO: unidad con default

    class Meta:
        db_table = 'volumen'
        verbose_name = 'Volumen'
        verbose_name_plural = 'Volúmenes'

    def __str__(self):
        return f"{self.cantidad} {self.unidad}"


class TipoTarifa(models.Model):
    nombre = models.CharField(max_length=50)

    class Meta:
        db_table = 'tipo_tarifa'
        verbose_name = 'Tipo de Tarifa'
        verbose_name_plural = 'Tipos de Tarifa'

    def __str__(self):
        return self.nombre


class TipoHemocomponente(models.Model):
    codigo = models.CharField(max_length=20, unique=True)  # NUEVO: UNIQUE
    descripcion = models.TextField(blank=True, null=True)
    caracteristica = models.CharField(max_length=100, blank=True, null=True)
    vence = models.IntegerField(blank=True, null=True)
    tipo_tiempo_fk = models.ForeignKey(TipoTiempo, on_delete=models.CASCADE, blank=True, null=True)
    temperatura = models.DecimalField(max_digits=5, decimal_places=2, blank=True, null=True)

    class Meta:
        db_table = 'tipo_hemocomponente'
        verbose_name = 'Tipo de Hemocomponente'
        verbose_name_plural = 'Tipos de Hemocomponente'

    def __str__(self):
        return f"{self.codigo} - {self.descripcion}"


class VarianteHemocomponente(models.Model):
    tipo_hemocomponente_fk = models.ForeignKey(TipoHemocomponente, on_delete=models.CASCADE)
    sufijo = models.CharField(max_length=3)
    descripcion = models.CharField(max_length=100, blank=True, null=True)

    class Meta:
        db_table = 'variante_hemocomponente'
        verbose_name = 'Variante de Hemocomponente'
        verbose_name_plural = 'Variantes de Hemocomponente'
        unique_together = [['tipo_hemocomponente_fk', 'sufijo']]

    def __str__(self):
        return f"{self.tipo_hemocomponente_fk.codigo}{self.sufijo}"


class HemocomponenteCosto(models.Model):
    # NUEVO: Simplificado - ya no usa HemocomponenteVolumen
    tipo_hemocomponente_fk = models.ForeignKey(TipoHemocomponente, on_delete=models.CASCADE)
    volumen_fk = models.ForeignKey(Volumen, on_delete=models.CASCADE)
    tipo_tarifa_fk = models.ForeignKey(TipoTarifa, on_delete=models.CASCADE)
    precio = models.DecimalField(max_digits=12, decimal_places=2)

    class Meta:
        db_table = 'hemocomponente_costo'
        verbose_name = 'Costo de Hemocomponente'
        verbose_name_plural = 'Costos de Hemocomponentes'
        unique_together = [['tipo_hemocomponente_fk', 'volumen_fk', 'tipo_tarifa_fk']]

    def __str__(self):
        return f"{self.tipo_hemocomponente_fk} - {self.volumen_fk} - {self.tipo_tarifa_fk} (${self.precio})"


class StockHemocomponente(models.Model):
    tipo_hemocomponente_fk = models.ForeignKey(
        TipoHemocomponente, on_delete=models.CASCADE, related_name='stocks'
    )
    grupo_sanguineo_fk = models.ForeignKey(
        'base.GrupoSanguineo', on_delete=models.CASCADE
    )
    codigo_libro = models.CharField(max_length=20, blank=True, null=True)
    minimo = models.IntegerField(default=0)
    maximo = models.IntegerField(default=0)

    class Meta:
        db_table = 'stock_hemocomponente'
        verbose_name = 'Stock por Grupo Sanguíneo'
        verbose_name_plural = 'Stocks por Grupo Sanguíneo'
        unique_together = [['tipo_hemocomponente_fk', 'grupo_sanguineo_fk']]

    def __str__(self):
        return f"{self.tipo_hemocomponente_fk.codigo} — {self.grupo_sanguineo_fk}"
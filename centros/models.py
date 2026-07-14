from django.db import models
from django.contrib.auth.models import User

class TipoCentroDonacion(models.Model):
    descripcion = models.TextField(blank=True, null=True)
    caracteristica = models.CharField(max_length=100, blank=True, null=True)

    class Meta:        
        db_table = 'tipo_centro_donacion'
        verbose_name = 'Tipo de Centro de Donación'
        verbose_name_plural = 'Tipos de Centro de Donación'

    def __str__(self):
        return self.caracteristica or f"Tipo Centro {self.id}"


class CentroDonacion(models.Model):
    descripcion = models.TextField(blank=True, null=True)
    direccion = models.TextField(blank=True, null=True)
    telefono = models.CharField(max_length=20, blank=True, null=True)
    tipo_centro_donacion_fk = models.ForeignKey(TipoCentroDonacion, on_delete=models.CASCADE, blank=True, null=True)
    es_intramural = models.BooleanField(default=False)

    class Meta:
        db_table = 'centro_donacion'
        verbose_name = 'Centro de Donación'
        verbose_name_plural = 'Centros de Donación'

    def __str__(self):
        return self.descripcion or f"Centro {self.id}"


class TipoDonacion(models.Model):
    descripcion = models.TextField(blank=True, null=True)
    caracteristica = models.CharField(max_length=100, blank=True, null=True)

    class Meta:        
        db_table = 'tipo_donacion'
        verbose_name = 'Tipo de Donación'
        verbose_name_plural = 'Tipos de Donación'

    def __str__(self):
        return self.caracteristica or f"Tipo Donación {self.id}"


class TipoUnidadTransfusional(models.Model):
    nombre = models.CharField(max_length=100)
    descripcion = models.TextField(blank=True, null=True)

    class Meta:        
        db_table = 'tipo_unidad_transfusional'
        verbose_name = 'Tipo de Unidad Transfusional'
        verbose_name_plural = 'Tipos de Unidad Transfusional'

    def __str__(self):
        return self.nombre


class NumeroCuentaTransfusional(models.Model):
    numero_cuenta = models.CharField(max_length=50, blank=True, null=True)
    descripcion = models.TextField(blank=True, null=True)

    class Meta:        
        db_table = 'numero_cuenta_transfusional'
        verbose_name = 'Número de Cuenta Transfusional'
        verbose_name_plural = 'Números de Cuenta Transfusional'

    def __str__(self):
        return self.numero_cuenta or f"Cuenta {self.id}"


class UnidadTransfusional(models.Model):
    descripcion = models.TextField(blank=True, null=True)
    responsable = models.CharField(max_length=100, blank=True, null=True)
    direccion = models.TextField(blank=True, null=True)
    telefono = models.CharField(max_length=20, blank=True, null=True)
    tipo_unidad_transfusional_fk = models.ForeignKey(TipoUnidadTransfusional, on_delete=models.CASCADE, blank=True, null=True)
    numero_cuenta_transfusional_fk = models.ForeignKey(NumeroCuentaTransfusional, on_delete=models.CASCADE, blank=True, null=True)
    usuario_fk = models.OneToOneField(
        User, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='unidad_transfusional', verbose_name='Usuario de acceso al portal'
    )

    class Meta:        
        db_table = 'unidad_transfusional'
        verbose_name = 'Unidad Transfusional'
        verbose_name_plural = 'Unidades Transfusionales'

    def __str__(self):
        return self.descripcion or f"Unidad {self.id}"


class TipoEquipo(models.Model):
    descripcion = models.TextField(blank=True, null=True)
    caracteristica = models.CharField(max_length=100, blank=True, null=True)

    class Meta:        
        db_table = 'tipo_equipo'
        verbose_name = 'Tipo de Equipo'
        verbose_name_plural = 'Tipos de Equipo'

    def __str__(self):
        return self.caracteristica or f"Tipo Equipo {self.id}"


class EquipoAlmacenamiento(models.Model):
    descripcion = models.TextField(blank=True, null=True)
    caracteristica = models.CharField(max_length=100, blank=True, null=True)
    tipo_equipo_fk = models.ForeignKey(TipoEquipo, on_delete=models.CASCADE, blank=True, null=True)
    temperatura = models.DecimalField(max_digits=5, decimal_places=2, blank=True, null=True)
    numero_filas = models.IntegerField(blank=True, null=True)
    numero_columnas = models.IntegerField(blank=True, null=True)

    class Meta:        
        db_table = 'equipo_almacenamiento'
        verbose_name = 'Equipo de Almacenamiento'
        verbose_name_plural = 'Equipos de Almacenamiento'

    def __str__(self):
        return self.descripcion or f"Equipo {self.id}"
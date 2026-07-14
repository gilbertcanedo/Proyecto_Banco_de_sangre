from django.db import models


class ConfiguracionPNS(models.Model):
    banco_nombre = models.CharField(max_length=200, blank=True)
    sector_salud = models.CharField(max_length=200, blank=True)
    municipio = models.CharField(max_length=200, blank=True)
    departamento = models.CharField(max_length=200, blank=True)
    director = models.CharField(max_length=200, blank=True)
    responsable_info = models.CharField(max_length=200, blank=True)

    class Meta:
        db_table = 'configuracion_pns'
        verbose_name = 'Configuracion PNS'
        verbose_name_plural = 'Configuracion PNS'

    def __str__(self):
        return self.banco_nombre or 'Configuracion PNS'

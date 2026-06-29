from django.db import models

# Create your models here.

class PersonalResponsable(models.Model):
    nombre = models.CharField(max_length=100, blank=True, null=True)
    direccion = models.TextField(blank=True, null=True)
    iniciales = models.CharField(max_length=6, blank=True, null=True)
    telefono = models.CharField(max_length=20, blank=True, null=True)
    celular = models.CharField(max_length=20, blank=True, null=True)
    tipo_documento_fk = models.ForeignKey('base.TipoDocumento', on_delete=models.CASCADE, blank=True, null=True)
    numero_documento = models.CharField(max_length=20, blank=True, null=True)

    class Meta:        
        db_table = 'personal_responsable'
        verbose_name = 'Personal Responsable'
        verbose_name_plural = 'Personal Responsable'

    def __str__(self):
        return self.nombre or self.iniciales or f"Personal {self.id}"
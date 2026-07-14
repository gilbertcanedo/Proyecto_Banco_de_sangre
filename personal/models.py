from django.db import models
from simple_history.models import HistoricalRecords

# Create your models here.

class PersonalResponsable(models.Model):
    nombre = models.CharField(max_length=100, blank=True, null=True)
    direccion = models.TextField(blank=True, null=True)
    iniciales = models.CharField(max_length=6, blank=True, null=True)
    telefono = models.CharField(max_length=20, blank=True, null=True)
    celular = models.CharField(max_length=20, blank=True, null=True)
    tipo_documento_fk = models.ForeignKey('base.TipoDocumento', on_delete=models.CASCADE, blank=True, null=True)
    numero_documento = models.CharField(max_length=20, blank=True, null=True)

    usuario_fk = models.OneToOneField(
        'auth.User',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='personal_responsable'
    )
    cargo = models.CharField(max_length=100, blank=True, null=True)
    activo = models.BooleanField(default=True)
    foto = models.ImageField(upload_to='personal/fotos/', blank=True, null=True)

    history = HistoricalRecords()

    class Meta:
        db_table = 'personal_responsable'
        verbose_name = 'Personal Responsable'
        verbose_name_plural = 'Personal Responsable'

    def __str__(self):
        return self.nombre or self.iniciales or f"Personal {self.id}"


class PermisoMenu(models.Model):
    """Catálogo de ítems de menú disponibles en el sistema."""
    codigo = models.CharField(max_length=100, unique=True)
    nombre_display = models.CharField(max_length=150)
    seccion = models.CharField(max_length=100)
    icono = models.CharField(max_length=50, blank=True, null=True)
    orden = models.IntegerField(default=0)
    activo = models.BooleanField(default=True)

    class Meta:
        db_table = 'permiso_menu'
        ordering = ['seccion', 'orden']

    def __str__(self):
        return f"{self.seccion} - {self.nombre_display}"


class PermisoUsuario(models.Model):
    """Asignación de permisos de menú a un usuario específico."""
    usuario_fk = models.ForeignKey(
        'auth.User',
        on_delete=models.CASCADE,
        related_name='permisos_menu'
    )
    permiso_fk = models.ForeignKey(
        PermisoMenu,
        on_delete=models.CASCADE,
        related_name='usuarios_con_permiso'
    )

    class Meta:
        db_table = 'permiso_usuario'
        unique_together = [['usuario_fk', 'permiso_fk']]

    def __str__(self):
        return f"{self.usuario_fk.username} → {self.permiso_fk.nombre_display}"
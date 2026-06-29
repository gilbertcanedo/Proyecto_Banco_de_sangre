from django.db import models

# Create your models here.


class EstadoCivil(models.Model):
    descripcion = models.TextField(blank=True, null=True)
    caracteristica = models.CharField(max_length=100, blank=True, null=True)

    class Meta:        
        db_table = 'estado_civil'
        verbose_name = 'Estado Civil'
        verbose_name_plural = 'Estados Civiles'

    def __str__(self):
        return self.caracteristica or f"Estado Civil {self.id}"


class LugarNacimiento(models.Model):
    descripcion = models.TextField(blank=True, null=True)
    caracteristica = models.CharField(max_length=100, blank=True, null=True)

    class Meta:        
        db_table = 'lugar_nacimiento'
        verbose_name = 'Lugar de Nacimiento'
        verbose_name_plural = 'Lugares de Nacimiento'

    def __str__(self):
        return self.caracteristica or f"Lugar {self.id}"


class Ocupacion(models.Model):
    descripcion = models.TextField(blank=True, null=True)
    caracteristica = models.CharField(max_length=100, blank=True, null=True)

    class Meta:        
        db_table = 'ocupacion'
        verbose_name = 'Ocupación'
        verbose_name_plural = 'Ocupaciones'

    def __str__(self):
        return self.caracteristica or f"Ocupación {self.id}"


class GradoEducacion(models.Model):
    descripcion = models.TextField(blank=True, null=True)
    caracteristica = models.CharField(max_length=100, blank=True, null=True)

    class Meta:        
        db_table = 'grado_educacion'
        verbose_name = 'Grado de Educación'
        verbose_name_plural = 'Grados de Educación'

    def __str__(self):
        return self.caracteristica or f"Grado {self.id}"


class ClubDonacion(models.Model):
    descripcion = models.TextField(blank=True, null=True)
    caracteristica = models.CharField(max_length=100, blank=True, null=True)

    class Meta:        
        db_table = 'club_donacion'
        verbose_name = 'Club de Donación'
        verbose_name_plural = 'Clubes de Donación'

    def __str__(self):
        return self.caracteristica or f"Club {self.id}"


class DireccionVivienda(models.Model):
    descripcion = models.TextField(blank=True, null=True)
    caracteristica = models.CharField(max_length=100, blank=True, null=True)

    class Meta:        
        db_table = 'direccion_vivienda'
        verbose_name = 'Dirección de Vivienda'
        verbose_name_plural = 'Direcciones de Vivienda'

    def __str__(self):
        return self.caracteristica or f"Dirección {self.id}"


class EstadoDonante(models.Model):
    nombre = models.CharField(max_length=50)
    descripcion = models.TextField(blank=True, null=True)

    class Meta:        
        db_table = 'estado_donante'
        verbose_name = 'Estado del Donante'
        verbose_name_plural = 'Estados del Donante'

    def __str__(self):
        return self.nombre


class Donante(models.Model):
    SEXO_CHOICES = [
        ('M', 'Masculino'),
        ('F', 'Femenino'),
    ]

    codigo_donante = models.CharField(max_length=20, unique=True, blank=True, null=True)
    nombre = models.CharField(max_length=100, blank=True, null=True)
    apellido_paterno = models.CharField(max_length=100, blank=True, null=True)
    apellido_materno = models.CharField(max_length=100, blank=True, null=True)
    sexo = models.CharField(max_length=1, choices=SEXO_CHOICES, blank=True, null=True)
    tipo_documento_fk = models.ForeignKey('base.TipoDocumento', on_delete=models.CASCADE, blank=True, null=True)
    numero_documento = models.CharField(max_length=20, blank=True, null=True)
    estado_civil_fk = models.ForeignKey(EstadoCivil, on_delete=models.CASCADE, blank=True, null=True)
    lugar_nacimiento_fk = models.ForeignKey(LugarNacimiento, on_delete=models.CASCADE, blank=True, null=True)
    fecha = models.DateField(blank=True, null=True)
    edad = models.IntegerField(blank=True, null=True)
    ocupacion_fk = models.ForeignKey(Ocupacion, on_delete=models.CASCADE, blank=True, null=True)
    grado_educacion_fk = models.ForeignKey(GradoEducacion, on_delete=models.CASCADE, blank=True, null=True)
    club_donacion_fk = models.ForeignKey(ClubDonacion, on_delete=models.CASCADE, blank=True, null=True)
    direccion_vivienda_fk = models.ForeignKey(DireccionVivienda, on_delete=models.CASCADE, blank=True, null=True)
    direccion_barrio = models.TextField(blank=True, null=True)
    descripcion_direccion = models.TextField(blank=True, null=True)
    telefono_domicilio = models.CharField(max_length=20, blank=True, null=True)
    celular = models.CharField(max_length=20, blank=True, null=True)
    telefono_trabajo = models.CharField(max_length=20, blank=True, null=True)
    descripcion_trabajo = models.TextField(blank=True, null=True)
    estado_donante_fk = models.ForeignKey(EstadoDonante, on_delete=models.CASCADE)
    usuario_registro_fk = models.ForeignKey('personal.PersonalResponsable', on_delete=models.CASCADE,blank=True,null=True)
    fecha_registro = models.DateTimeField(auto_now_add=True)

    class Meta:        
        db_table = 'donante'
        verbose_name = 'Donante'
        verbose_name_plural = 'Donantes'
        indexes = [
            models.Index(fields=['codigo_donante']),
            models.Index(fields=['numero_documento']),
            models.Index(fields=['nombre']),
            models.Index(fields=['apellido_paterno']),
            models.Index(fields=['apellido_materno']),
        ]

    def __str__(self):
        return f"{self.nombre} {self.apellido_paterno} ({self.codigo_donante})"
    

class ConfiguracionCodigoDonante(models.Model):
    numero_inicial = models.PositiveIntegerField(default=1)
    cantidad_digitos = models.PositiveSmallIntegerField(default=6)
    activo = models.BooleanField(default=True)

    class Meta:
        db_table = 'configuracion_codigo_donante'
        verbose_name = 'Configuración Código Donante'
        verbose_name_plural = 'Configuración Códigos Donantes'

    def __str__(self):
        return f"Inicia en {self.numero_inicial} - {self.cantidad_digitos} dígitos"

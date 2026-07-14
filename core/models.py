from django.db import models


class ConfiguracionSitio(models.Model):
    """
    Configuración global del sitio (singleton: siempre pk=1). El logo se usa
    como favicon (panel/index_master.html) y como logo de la pantalla de
    login (agregados/login.html) — un solo archivo para ambos usos.
    """
    logo = models.ImageField(
        upload_to="core/logo/",
        blank=True,
        null=True,
        verbose_name="Logo del sistema",
        help_text="Se usa como favicon y como logo de la pantalla de login."
    )

    class Meta:
        db_table = "configuracion_sitio"
        verbose_name = "Configuración del Sitio"
        verbose_name_plural = "Configuración del Sitio"

    def __str__(self):
        return "Configuración del Sitio"

    def save(self, *args, **kwargs):
        self.pk = 1
        super().save(*args, **kwargs)

    @classmethod
    def obtener(cls):
        return cls.objects.first()


class ConfiguracionPortada(models.Model):
    """
    Configuración de la página pública de inicio (singleton: siempre pk=1).
    Almacena la imagen hero y otros textos editables de la portada web.
    """
    imagen_hero = models.ImageField(
        upload_to="portada/hero/",
        blank=True,
        null=True,
        verbose_name="Imagen de portada (Hero)",
        help_text="Foto del edificio o instalaciones. Se muestra como fondo en la página de inicio. Recomendado: 1920×1080 px."
    )
    imagen_mision = models.ImageField(
        upload_to="portada/mision/",
        blank=True,
        null=True,
        verbose_name="Imagen sección Misión",
        help_text="Foto para la sección 'La sangre que salva vive en ti'. Recomendado: 800×600 px."
    )
    titulo_principal = models.CharField(
        max_length=120,
        default="BANCO DE SANGRE",
        verbose_name="Título principal",
    )
    subtitulo = models.CharField(
        max_length=200,
        default="de Referencia Departamental",
        verbose_name="Subtítulo del hero",
    )
    descripcion = models.TextField(
        default="Centro especializado en medicina transfusional, comprometido con la seguridad, la calidad y la salud de todos los pacientes.",
        verbose_name="Descripción del hero",
    )

    class Meta:
        db_table = "configuracion_portada"
        verbose_name = "Configuración de Portada"
        verbose_name_plural = "Configuración de Portada"

    def __str__(self):
        return "Configuración de Portada"

    def save(self, *args, **kwargs):
        self.pk = 1
        super().save(*args, **kwargs)

    @classmethod
    def obtener(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj

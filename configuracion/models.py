from django.db import models
from ckeditor.fields import RichTextField


class TipoAnticoagulante(models.Model):
    nombre = models.CharField(max_length=50, unique=True)
    activo = models.BooleanField(default=True)

    class Meta:
        db_table = "tipo_anticoagulante"

    def __str__(self):
        return self.nombre


class PlantillaEtiquetaHemocomponente(models.Model):
    nombre = models.CharField(max_length=100, unique=True)
    activo = models.BooleanField(default=True)

    titulo = models.CharField(max_length=100, default="HEMOCENTRO LA PAZ")
    subtitulo = models.CharField(max_length=150, blank=True, null=True)

    logo = models.ImageField(upload_to="etiquetas/logos/", blank=True, null=True)

    texto_fenotipo_default = models.CharField(
        max_length=150,
        default="C+ c- E- e+ K-"
    )

    texto_anticuerpos_default = models.CharField(
        max_length=150,
        default="Negativo"
    )

    texto_serologia_titulo = models.CharField(
        max_length=150,
        default="Serología No reactiva para:"
    )

    texto_advertencia = models.TextField(
        default=(
            "REALICE PRUEBAS CRUZADAS Y GRUPO SANGUÍNEO BOLSA/RECEPTOR "
            "OBLIGATORIAMENTE. AGITE LEVEMENTE LA BOLSA ANTES DE LA TRANSFUSIÓN. "
            "VERIFIQUE SI EL EQUIPO DE TRANSFUSIÓN TIENE FILTRO, NO CALIENTE "
            "LA SANGRE O SUS PRODUCTOS NI AÑADA MEDICAMENTOS."
        )
    )

    texto_control_calidad = models.CharField(
        max_length=200,
        default="Ext.: Frac.: FCA-Ser.: Hemi.: Lab.: SQR"
    )

    texto_pie = models.CharField(
        max_length=200,
        default="C. Claudio Sanjinés s/n Complejo Miraflores - 591-2-2114594 - 2245177"
    )

    tipo_anticoagulante_fk = models.ForeignKey(
        TipoAnticoagulante,
        on_delete=models.PROTECT,
        blank=True,
        null=True
    )

    temperatura_almacenamiento = models.CharField(
        max_length=30,
        default="-30 °C"
    )

    ancho_mm = models.DecimalField(max_digits=6, decimal_places=2, default=75)
    alto_mm = models.DecimalField(max_digits=6, decimal_places=2, default=105)

    class Meta:
        db_table = "plantilla_etiqueta_hemocomponente"

    def __str__(self):
        return self.nombre


class BloqueEtiquetaHemocomponente(models.Model):
    TIPO_BLOQUE_CHOICES = [
        ("TEXTO_FIJO", "Texto fijo"),
        ("CAMPO", "Campo dinámico"),
        ("CODIGO_BARRA", "Código de barras"),
        ("CAJA", "Caja / borde"),
        ("LINEA", "Línea"),
        ("LOGO", "Logo"),
    ]

    CAMPO_ORIGEN_CHOICES = [
        ("codigo", "Código de barras"),
        ("codigo_producto", "Código producto"),
        ("sigla", "Sigla hemocomponente"),
        ("hemocomponente", "Nombre hemocomponente"),
        ("fecha_vencimiento", "Fecha vencimiento"),
        ("numero_extraccion", "Número extracción"),
        ("fecha_fraccionamiento", "Fecha fraccionamiento"),
        ("grupo", "Grupo sanguíneo"),
        ("grupo_rh", "Texto Rh (derivado del grupo)"),
        ("volumen", "Volumen"),
        ("fenotipos", "Fenotipos"),
        ("anticuerpos", "Anticuerpos irregulares"),
        ("serologia", "Serología"),
        ("tubuladura", "Tubuladura"),
        ("lote", "Lote"),
        ("anticoagulante", "Tipo anticoagulante"),
        ("temperatura", "Temperatura"),
        ("advertencia", "Advertencia"),
        ("control_calidad", "Control calidad"),
        ("pie", "Pie institucional"),
    ]

    plantilla_fk = models.ForeignKey(
        PlantillaEtiquetaHemocomponente,
        on_delete=models.CASCADE,
        related_name="bloques"
    )

    nombre = models.CharField(max_length=100)
    activo = models.BooleanField(default=True)
    orden = models.IntegerField(default=1)

    tipo_bloque = models.CharField(
        max_length=30,
        choices=TIPO_BLOQUE_CHOICES
    )

    campo_origen = models.CharField(
        max_length=50,
        choices=CAMPO_ORIGEN_CHOICES,
        blank=True,
        null=True
    )

    texto_fijo = models.TextField(blank=True, null=True)

    x_mm = models.DecimalField(max_digits=6, decimal_places=2, default=0)
    y_mm = models.DecimalField(max_digits=6, decimal_places=2, default=0)
    ancho_mm = models.DecimalField(max_digits=6, decimal_places=2, default=20)
    alto_mm = models.DecimalField(max_digits=6, decimal_places=2, default=5)

    tamano_fuente = models.IntegerField(default=7)
    negrita = models.BooleanField(default=False)

    alineacion = models.CharField(
        max_length=20,
        choices=[
            ("IZQUIERDA", "Izquierda"),
            ("CENTRO", "Centro"),
            ("DERECHA", "Derecha"),
        ],
        default="IZQUIERDA"
    )

    mostrar_borde = models.BooleanField(default=False)

    barcode_altura_mm = models.DecimalField(
        max_digits=6,
        decimal_places=2,
        default=10
    )

    barcode_grosor = models.DecimalField(
        max_digits=4,
        decimal_places=2,
        default=0.30
    )

    class Meta:
        db_table = "bloque_etiqueta_hemocomponente"
        ordering = ["orden", "id"]

    def __str__(self):
        return f"{self.plantilla_fk.nombre} - {self.nombre}"
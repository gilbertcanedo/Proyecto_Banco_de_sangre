from django.contrib import admin
from configuracion.models import (
    TipoAnticoagulante,
    PlantillaEtiquetaHemocomponente,
    BloqueEtiquetaHemocomponente,
)


class BloqueEtiquetaInline(admin.TabularInline):
    model = BloqueEtiquetaHemocomponente
    extra = 0


@admin.register(TipoAnticoagulante)
class TipoAnticoagulanteAdmin(admin.ModelAdmin):
    list_display = ("nombre", "activo")
    search_fields = ("nombre",)


@admin.register(PlantillaEtiquetaHemocomponente)
class PlantillaEtiquetaHemocomponenteAdmin(admin.ModelAdmin):
    list_display = ("nombre", "activo", "titulo", "ancho_mm", "alto_mm")
    search_fields = ("nombre", "titulo")
    list_filter = ("activo",)
    inlines = [BloqueEtiquetaInline]


@admin.register(BloqueEtiquetaHemocomponente)
class BloqueEtiquetaHemocomponenteAdmin(admin.ModelAdmin):
    list_display = (
        "plantilla_fk",
        "orden",
        "nombre",
        "tipo_bloque",
        "campo_origen",
        "activo",
        "x_mm",
        "y_mm",
        "ancho_mm",
        "alto_mm",
    )
    list_filter = ("tipo_bloque", "activo", "plantilla_fk")
    search_fields = ("nombre", "texto_fijo")
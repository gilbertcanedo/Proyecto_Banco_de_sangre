from django.contrib import admin
from .models import (
    CaracteristicaBolsa, Nivel, TipoBolsa, BolsaProduccion,
    CodigoBarraPadre, Produccion, BolsaHija
)
from .models import ConfiguracionCodigoBarraPadre

@admin.register(ConfiguracionCodigoBarraPadre)
class ConfiguracionCodigoBarraPadreAdmin(admin.ModelAdmin):
    list_display = (
        'numero_inicial',
        'cantidad_digitos',
        'activo',
    )


@admin.register(CaracteristicaBolsa)
class CaracteristicaBolsaAdmin(admin.ModelAdmin):
    list_display = ['id', 'nombre']
    search_fields = ['nombre']


@admin.register(Nivel)
class NivelAdmin(admin.ModelAdmin):
    list_display = ['id', 'nombre']
    search_fields = ['nombre']


@admin.register(TipoBolsa)
class TipoBolsaAdmin(admin.ModelAdmin):
    list_display = ['id', 'descripcion', 'caracteristica', 'caracteristica_bolsa_fk', 'nivel_fk']
    search_fields = ['descripcion', 'caracteristica']
    autocomplete_fields = ['caracteristica_bolsa_fk', 'nivel_fk']


@admin.register(BolsaProduccion)
class BolsaProduccionAdmin(admin.ModelAdmin):
    list_display = ['id', 'descripcion', 'marca', 'rendimiento', 'tipo_bolsa_fk']
    search_fields = ['descripcion', 'marca']
    autocomplete_fields = ['tipo_bolsa_fk']


@admin.register(CodigoBarraPadre)
class CodigoBarraPadreAdmin(admin.ModelAdmin):
    list_display = ['id', 'codigo', 'donacion_fk', 'etapa_actual', 'activo', 'fecha_generacion']
    search_fields = ['codigo']
    list_filter = ['activo']
    autocomplete_fields = ['donacion_fk']


@admin.register(Produccion)
class ProduccionAdmin(admin.ModelAdmin):
    list_display = ['id', 'codigo_barra_padre_fk']
    search_fields = ['codigo_barra_padre_fk__codigo']
    autocomplete_fields = ['codigo_barra_padre_fk']


class BolsaHijaInline(admin.TabularInline):
    model = BolsaHija
    extra = 1
    fields = ['codigo_hijo', 'id_grupo_sanguineo', 'tipo_hemocomponente_fk', 'volumen_fk', 'fecha_fraccionamiento', 'resultado']
    autocomplete_fields = ['id_grupo_sanguineo', 'tipo_hemocomponente_fk', 'volumen_fk']


@admin.register(BolsaHija)
class BolsaHijaAdmin(admin.ModelAdmin):
    list_display = ['id', 'codigo_hijo', 'codigo_barra_padre_fk', 'produccion_fk', 'id_grupo_sanguineo', 'tipo_hemocomponente_fk', 'volumen_fk', 'fecha_fraccionamiento', 'resultado', 'descarte']
    list_filter = ['resultado', 'descarte']
    search_fields = ['codigo_hijo']
    list_editable = ['resultado', 'descarte']
    autocomplete_fields = ['codigo_barra_padre_fk', 'produccion_fk', 'id_grupo_sanguineo', 'tipo_hemocomponente_fk', 'variante_hemocomponente_fk', 'volumen_fk']
    date_hierarchy = 'fecha_fraccionamiento'
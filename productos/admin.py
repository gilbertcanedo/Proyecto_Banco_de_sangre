from django.contrib import admin
from .models import (
    TipoTiempo, TipoHemocomponente, VarianteHemocomponente,
    Volumen, TipoTarifa, HemocomponenteCosto
)


@admin.register(TipoTiempo)
class TipoTiempoAdmin(admin.ModelAdmin):
    list_display = ['id', 'caracteristica', 'descripcion']
    search_fields = ['caracteristica', 'descripcion']


@admin.register(Volumen)
class VolumenAdmin(admin.ModelAdmin):
    list_display = ['id', 'cantidad', 'unidad']
    search_fields = ['cantidad', 'unidad']
    list_editable = ['unidad']


@admin.register(TipoTarifa)
class TipoTarifaAdmin(admin.ModelAdmin):
    list_display = ['id', 'nombre']
    search_fields = ['nombre']


@admin.register(TipoHemocomponente)
class TipoHemocomponenteAdmin(admin.ModelAdmin):
    list_display = ['id', 'codigo', 'descripcion', 'vence', 'temperatura', 'tipo_tiempo_fk']
    list_filter = ['tipo_tiempo_fk']
    search_fields = ['codigo', 'descripcion']
    list_editable = ['vence', 'temperatura']


@admin.register(VarianteHemocomponente)
class VarianteHemocomponenteAdmin(admin.ModelAdmin):
    list_display = ['id', 'tipo_hemocomponente_fk', 'sufijo', 'descripcion']
    list_filter = ['tipo_hemocomponente_fk']
    search_fields = ['sufijo', 'descripcion']
    autocomplete_fields = ['tipo_hemocomponente_fk']


@admin.register(HemocomponenteCosto)
class HemocomponenteCostoAdmin(admin.ModelAdmin):
    list_display = ['id', 'tipo_hemocomponente_fk', 'volumen_fk', 'tipo_tarifa_fk', 'precio']
    list_filter = ['tipo_tarifa_fk']
    search_fields = ['tipo_hemocomponente_fk__codigo']
    list_editable = ['precio']
    autocomplete_fields = ['tipo_hemocomponente_fk', 'volumen_fk', 'tipo_tarifa_fk']
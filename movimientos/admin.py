from django.contrib import admin
from .models import TiposMovimiento, ConceptosMovimiento, MovimientosInventario


@admin.register(TiposMovimiento)
class TiposMovimientoAdmin(admin.ModelAdmin):
    list_display = ['id', 'nombre_movimiento']
    search_fields = ['nombre_movimiento']


@admin.register(ConceptosMovimiento)
class ConceptosMovimientoAdmin(admin.ModelAdmin):
    list_display = ['id', 'id_tipo_movimiento_fk', 'nombre_concepto']
    list_filter = ['id_tipo_movimiento_fk']
    search_fields = ['nombre_concepto']
    autocomplete_fields = ['id_tipo_movimiento_fk']


@admin.register(MovimientosInventario)
class MovimientosInventarioAdmin(admin.ModelAdmin):
    list_display = ['id', 'id_bolsa_hija_fk', 'id_concepto_fk', 'fecha_movimiento', 'usuario_registro_fk']
    list_filter = ['fecha_movimiento']
    search_fields = ['id_bolsa_hija_fk__codigo_hijo']
    readonly_fields = ['fecha_movimiento']
    autocomplete_fields = ['id_bolsa_hija_fk', 'id_concepto_fk', 'usuario_registro_fk']
    date_hierarchy = 'fecha_movimiento'
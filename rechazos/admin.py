from django.contrib import admin
from .models import (
    ClaseRechazo, NivelRechazo, PosibleRechazo,
    RechazoDonante, MotivoBaja, BajaHemocomponente
)
from .models import AnulacionBajaHemocomponente

@admin.register(AnulacionBajaHemocomponente)
class AnulacionBajaHemocomponenteAdmin(admin.ModelAdmin):

    list_display = (
        'id',
        'fecha_anulacion',
        'baja_fk',
        'usuario_responsable_fk',
    )

    search_fields = (
        'motivo_anulacion',
    )

    list_filter = (
        'fecha_anulacion',
        'usuario_responsable_fk',
    )

@admin.register(ClaseRechazo)
class ClaseRechazoAdmin(admin.ModelAdmin):
    list_display = ['id', 'nombre', 'descripcion']
    search_fields = ['nombre', 'descripcion']  # ← AGREGA ESTA LÍNEA


@admin.register(NivelRechazo)
class NivelRechazoAdmin(admin.ModelAdmin):
    list_display = ['id', 'nombre', 'descripcion']
    search_fields = ['nombre', 'descripcion']  # ← AGREGA ESTA LÍNEA


@admin.register(MotivoBaja)
class MotivoBajaAdmin(admin.ModelAdmin):
    list_display = ['id', 'nombre', 'descripcion']
    search_fields = ['nombre', 'descripcion']  # ← AGREGA ESTA LÍNEA


@admin.register(PosibleRechazo)
class PosibleRechazoAdmin(admin.ModelAdmin):
    list_display = ['id', 'descripcion', 'tiempo_retorno_dias', 'activo']
    list_filter = ['activo', 'etapa_fk', 'nivel_rechazo_fk']
    search_fields = ['descripcion', 'caracteristica']  # ← AGREGA ESTA LÍNEA
    autocomplete_fields = ['clase_rechazo_fk', 'etapa_fk', 'nivel_rechazo_fk']


@admin.register(RechazoDonante)
class RechazoDonanteAdmin(admin.ModelAdmin):
    list_display = ['id', 'donacion_fk', 'donante_fk', 'fecha_rechazo', 'fecha_retorno']
    list_filter = ['fecha_rechazo']
    search_fields = ['donacion_fk__id', 'donante_fk__nombre']  # ← AGREGA ESTA LÍNEA
    autocomplete_fields = ['donacion_fk', 'donante_fk', 'posible_rechazo_fk']


@admin.register(BajaHemocomponente)
class BajaHemocomponenteAdmin(admin.ModelAdmin):
    list_display = ('id', 'get_codigo_barras', 'get_tipo_inventario', 'motivo_baja_fk', 'fecha_baja', 'usuario_responsable_fk')
    list_display_links = ('id', 'get_codigo_barras')
    
    list_filter = ('motivo_baja_fk', 'fecha_baja', 'usuario_responsable_fk')
    
    search_fields = (
        'bolsa_hija_fk__codigo_hijo',
        'inventario_pediatrico_fk__codigo_barras_pediatrico',
        'inventario_str_fk__codigo_barras_str',
        'inventario_lavado_fk__codigo_barras_lavado',
        'observacion'
    )

    fieldsets = (
        ('Detalles de la Baja', {
            'fields': ('motivo_baja_fk', 'usuario_responsable_fk', 'observacion')
        }),
        ('Hemocomponente Descartado (Llenar solo uno)', {
            'fields': ('bolsa_hija_fk', 'inventario_pediatrico_fk', 'inventario_str_fk', 'inventario_lavado_fk')
        }),
    )

    @admin.display(description='Código de Barras')
    def get_codigo_barras(self, obj):
        if obj.bolsa_hija_fk: return obj.bolsa_hija_fk.codigo_hijo
        if obj.inventario_pediatrico_fk: return obj.inventario_pediatrico_fk.codigo_barras_pediatrico
        if obj.inventario_str_fk: return obj.inventario_str_fk.codigo_barras_str
        if obj.inventario_lavado_fk: return obj.inventario_lavado_fk.codigo_barras_lavado
        return "Sin asignar"

    @admin.display(description='Tipo')
    def get_tipo_inventario(self, obj):
        if obj.bolsa_hija_fk: return "Primario"
        if obj.inventario_pediatrico_fk: return "Pediátrico"
        if obj.inventario_str_fk: return "STR"
        if obj.inventario_lavado_fk: return "Lavado"
        return "-"
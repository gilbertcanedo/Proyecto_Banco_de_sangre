from django.contrib import admin

# Register your models here.

from .models import (
    LaboratorioInmunohematologia,
    LaboratorioInmunohematologiaDetalle1,
    LaboratorioInmunohematologiaDetalle2,
    LaboratorioInmunoserologia,
    LaboratorioInmunoserologiaDetalle,
    TamizajeSerologico,
    RectificarGrupoSanguineo
)


# ============================================
# LaboratorioInmunohematologia
# ============================================
@admin.register(LaboratorioInmunohematologia)
class LaboratorioInmunohematologiaAdmin(admin.ModelAdmin):
    list_display = [
        'id', 'donacion_fk', 'fecha_registro', 
        'grupo_abo_directo_fk', 'factor_rh_directo_fk', 'resultado_dl_directo_fk',
        'grupo_abo_indirecto_fk', 'factor_rh_indirecto_fk', 'resultado_dl_indirecto_fk',
        'grupo_sanguineo_fk', 'verificacion_por_tamizaje', 'numero_muestra'
    ]
    list_filter = ['fecha_registro', 'verificacion_por_tamizaje']
    search_fields = ['numero_muestra', 'donacion_fk__id']
    list_per_page = 20
    autocomplete_fields = [
        'donacion_fk', 'grupo_abo_directo_fk', 'factor_rh_directo_fk', 
        'resultado_dl_directo_fk', 'grupo_abo_indirecto_fk', 'factor_rh_indirecto_fk',
        'resultado_dl_indirecto_fk', 'grupo_sanguineo_fk'
    ]
    date_hierarchy = 'fecha_registro'
    fieldsets = (
        ('Donación', {
            'fields': ('donacion_fk', 'fecha_registro', 'numero_muestra')
        }),
        ('Prueba Directa', {
            'fields': ('grupo_abo_directo_fk', 'factor_rh_directo_fk', 'resultado_dl_directo_fk')
        }),
        ('Prueba Indirecta', {
            'fields': ('grupo_abo_indirecto_fk', 'factor_rh_indirecto_fk', 'resultado_dl_indirecto_fk')
        }),
        ('Resultado Final', {
            'fields': ('grupo_sanguineo_fk', 'verificacion_por_tamizaje')
        }),
    )


# ============================================
# LaboratorioInmunohematologiaDetalle1 (Inline dentro de LaboratorioInmunohematologia)
# ============================================
class LaboratorioInmunohematologiaDetalle1Inline(admin.TabularInline):
    model = LaboratorioInmunohematologiaDetalle1
    extra = 1
    fields = ['pruebas_laboratorio_fk', 'reactivo_fk', 'subgrupo_sanguineo_fk', 'indicaciones']
    autocomplete_fields = ['pruebas_laboratorio_fk', 'reactivo_fk', 'subgrupo_sanguineo_fk']


@admin.register(LaboratorioInmunohematologiaDetalle1)
class LaboratorioInmunohematologiaDetalle1Admin(admin.ModelAdmin):
    list_display = ['id', 'laboratorio_inmunohematologia_fk', 'pruebas_laboratorio_fk', 'reactivo_fk', 'subgrupo_sanguineo_fk']
    list_filter = ['pruebas_laboratorio_fk']
    search_fields = ['indicaciones']
    list_per_page = 20
    autocomplete_fields = ['laboratorio_inmunohematologia_fk', 'pruebas_laboratorio_fk', 'reactivo_fk', 'subgrupo_sanguineo_fk']


# ============================================
# LaboratorioInmunohematologiaDetalle2 (Inline dentro de Detalle1)
# ============================================
class LaboratorioInmunohematologiaDetalle2Inline(admin.TabularInline):
    model = LaboratorioInmunohematologiaDetalle2
    extra = 1
    fields = ['pruebas_laboratorio_fk', 'reactivo_fk', 'anticuerpos_irregulares_fk', 'indicaciones']
    autocomplete_fields = ['pruebas_laboratorio_fk', 'reactivo_fk', 'anticuerpos_irregulares_fk']


@admin.register(LaboratorioInmunohematologiaDetalle2)
class LaboratorioInmunohematologiaDetalle2Admin(admin.ModelAdmin):
    list_display = ['id', 'laboratorio_inmunohematologia_fk', 'pruebas_laboratorio_fk', 'reactivo_fk', 'anticuerpos_irregulares_fk']
    list_filter = ['pruebas_laboratorio_fk']
    search_fields = ['indicaciones']
    list_per_page = 20
    autocomplete_fields = [
        'laboratorio_inmunohematologia_fk', 
        'pruebas_laboratorio_fk', 
        'reactivo_fk', 
        'anticuerpos_irregulares_fk'
    ]


# ============================================
# LaboratorioInmunoserologia
# ============================================
@admin.register(LaboratorioInmunoserologia)
class LaboratorioInmunoserologiaAdmin(admin.ModelAdmin):
    list_display = ['id', 'donacion_fk', 'fecha_registro']
    list_filter = ['fecha_registro']
    search_fields = ['donacion_fk__id']
    list_per_page = 20
    autocomplete_fields = ['donacion_fk']
    date_hierarchy = 'fecha_registro'


# ============================================
# LaboratorioInmunoserologiaDetalle (Inline dentro de Inmunoserologia)
# ============================================
class LaboratorioInmunoserologiaDetalleInline(admin.TabularInline):
    model = LaboratorioInmunoserologiaDetalle
    extra = 1
    fields = ['patologia_fk', 'cantidad_muestras', 'resultado_final', 'enviado_referencia', 'resultado_referencia']
    autocomplete_fields = ['patologia_fk']


@admin.register(LaboratorioInmunoserologiaDetalle)
class LaboratorioInmunoserologiaDetalleAdmin(admin.ModelAdmin):
    list_display = ['id', 'laboratorio_inmunoserologia_fk', 'patologia_fk', 'cantidad_muestras', 'resultado_final', 'enviado_referencia', 'resultado_referencia']
    list_filter = ['resultado_final', 'enviado_referencia', 'resultado_referencia']
    list_editable = ['cantidad_muestras', 'resultado_final', 'enviado_referencia', 'resultado_referencia']
    list_per_page = 20
    autocomplete_fields = ['laboratorio_inmunoserologia_fk', 'patologia_fk']


# ============================================
# TamizajeSerologico
# ============================================
@admin.register(TamizajeSerologico)
class TamizajeSerologicoAdmin(admin.ModelAdmin):
    list_display = ['id', 'donacion_fk', 'extraccion_fk', 'laboratorio_serologia_fk', 'fecha_registro']
    list_filter = ['fecha_registro']
    search_fields = ['donacion_fk__id']
    list_per_page = 20
    autocomplete_fields = ['donacion_fk', 'extraccion_fk']
    date_hierarchy = 'fecha_registro'


# ============================================
# RectificarGrupoSanguineo
# ============================================
@admin.register(RectificarGrupoSanguineo)
class RectificarGrupoSanguineoAdmin(admin.ModelAdmin):
    list_display = ['id', 'donacion_fk', 'grupo_original_fk', 'grupo_corregido_fk', 'laboratorio_inmunohematologia_fk', 'fecha_rectificacion', 'usuario_responsable_fk']
    list_filter = ['fecha_rectificacion']
    search_fields = ['donacion_fk__id']
    list_per_page = 20
    autocomplete_fields = ['donacion_fk', 'grupo_original_fk', 'grupo_corregido_fk', 'laboratorio_inmunohematologia_fk', 'usuario_responsable_fk']
    readonly_fields = ['fecha_rectificacion']
    date_hierarchy = 'fecha_rectificacion'
    fieldsets = (
        ('Donación', {
            'fields': ('donacion_fk',)
        }),
        ('Grupo Sanguíneo', {
            'fields': ('grupo_original_fk', 'grupo_corregido_fk')
        }),
        ('Laboratorio', {
            'fields': ('laboratorio_inmunohematologia_fk',)
        }),
        ('Registro', {
            'fields': ('fecha_rectificacion', 'usuario_responsable_fk')
        }),
    )
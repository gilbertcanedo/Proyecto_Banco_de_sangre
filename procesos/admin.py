from django.contrib import admin

# Register your models here.

from .models import (
    Cuestionario, Donacion, CitacionDonante,
    TamizajePreLaboratorio, TamizajeClinica, Extraccion
)

from .models import DonacionEtapaControl

@admin.register(Cuestionario)
class CuestionarioAdmin(admin.ModelAdmin):
    list_display = ['id', 'pregunta_1', 'pregunta_2']

@admin.register(Donacion)
class DonacionAdmin(admin.ModelAdmin):
    list_display = ['id', 'donante_fk', 'fecha', 'etapa_fk', 'estado_donacion_fk']
    list_filter = ['etapa_fk', 'estado_donacion_fk', 'fecha']
    search_fields = ['donante_fk__nombre', 'donante_fk__apellido_paterno']
    raw_id_fields = ['donante_fk']
    date_hierarchy = 'fecha'

@admin.register(CitacionDonante)
class CitacionDonanteAdmin(admin.ModelAdmin):
    list_display = ['id', 'donacion_fk', 'fecha_citacion', 'nombre_paciente']
    search_fields = ['nombre_paciente']

@admin.register(TamizajePreLaboratorio)
class TamizajePreLaboratorioAdmin(admin.ModelAdmin):
    list_display = ['id', 'donacion_fk', 'fecha_registro', 'hematocrito', 'hemoglobina']
    list_filter = ['resultado_dudoso']

@admin.register(TamizajeClinica)
class TamizajeClinicaAdmin(admin.ModelAdmin):
    list_display = ['id', 'donacion_fk', 'fecha_registro', 'peso', 'talla', 'temperatura_donante']
    list_filter = ['ha_donado_antes', 'actividad_arriesgada']

@admin.register(Extraccion)
class ExtraccionAdmin(admin.ModelAdmin):
    list_display = ['id', 'codigo_unico', 'donacion_fk', 'fecha_extraccion', 'peso_extracto']
    list_filter = ['reacciones', 'refrigerio', 'incentivo']
    search_fields = ['codigo_unico', 'numero_tubuladura', 'lote']
    autocomplete_fields = ['donacion_fk']


@admin.register(DonacionEtapaControl)
class DonacionEtapaControlAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'donacion_fk',
        'etapa_fk',
        'estado',
        'fecha_habilitacion',
        'fecha_completado',
    )

    list_filter = (
        'estado',
        'etapa_fk',
    )

    search_fields = (
        'donacion_fk__id',
        'donacion_fk__donante_fk__nombre',
        'donacion_fk__donante_fk__apellido_paterno',
        'etapa_fk__nombre',
    )    
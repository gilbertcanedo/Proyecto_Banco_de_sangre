from django.contrib import admin
from .models import ConfiguracionCodigoDonante

# Register your models here.

from .models import (
    EstadoCivil, LugarNacimiento, Ocupacion, GradoEducacion,
    ClubDonacion, DireccionVivienda, EstadoDonante, Donante
)

@admin.register(EstadoCivil)
class EstadoCivilAdmin(admin.ModelAdmin):
    list_display = ['id', 'caracteristica', 'descripcion']

@admin.register(LugarNacimiento)
class LugarNacimientoAdmin(admin.ModelAdmin):
    list_display = ['id', 'caracteristica', 'descripcion']

@admin.register(Ocupacion)
class OcupacionAdmin(admin.ModelAdmin):
    list_display = ['id', 'caracteristica', 'descripcion']

@admin.register(GradoEducacion)
class GradoEducacionAdmin(admin.ModelAdmin):
    list_display = ['id', 'caracteristica', 'descripcion']

@admin.register(ClubDonacion)
class ClubDonacionAdmin(admin.ModelAdmin):
    list_display = ['id', 'caracteristica', 'descripcion']

@admin.register(DireccionVivienda)
class DireccionViviendaAdmin(admin.ModelAdmin):
    list_display = ['id', 'caracteristica', 'descripcion']

@admin.register(EstadoDonante)
class EstadoDonanteAdmin(admin.ModelAdmin):
    list_display = ['id', 'nombre', 'descripcion']
    search_fields = ['nombre']

@admin.register(Donante)
class DonanteAdmin(admin.ModelAdmin):
    list_display = ['id', 'codigo_donante', 'nombre', 'apellido_paterno', 'apellido_materno', 'sexo', 'numero_documento']
    list_filter = ['sexo', 'estado_donante_fk', 'estado_civil_fk']
    search_fields = ['codigo_donante', 'nombre', 'apellido_paterno', 'numero_documento']
    raw_id_fields = ['usuario_registro_fk']
    date_hierarchy = 'fecha_registro'




@admin.register(ConfiguracionCodigoDonante)
class ConfiguracionCodigoDonanteAdmin(admin.ModelAdmin):
    list_display = (
        'numero_inicial',
        'cantidad_digitos',
        'activo',
    )

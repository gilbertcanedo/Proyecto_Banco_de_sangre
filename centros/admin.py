from django.contrib import admin

# Register your models here.

from .models import (
    TipoCentroDonacion, CentroDonacion, TipoDonacion,
    TipoUnidadTransfusional, NumeroCuentaTransfusional,
    UnidadTransfusional, TipoEquipo, EquipoAlmacenamiento
)

@admin.register(TipoCentroDonacion)
class TipoCentroDonacionAdmin(admin.ModelAdmin):
    list_display = ['id', 'caracteristica', 'descripcion']

@admin.register(CentroDonacion)
class CentroDonacionAdmin(admin.ModelAdmin):
    list_display = ['id', 'descripcion', 'direccion', 'telefono']
    search_fields = ['descripcion']

@admin.register(TipoDonacion)
class TipoDonacionAdmin(admin.ModelAdmin):
    list_display = ['id', 'caracteristica', 'descripcion']

@admin.register(TipoUnidadTransfusional)
class TipoUnidadTransfusionalAdmin(admin.ModelAdmin):
    list_display = ['id', 'nombre', 'descripcion']
    search_fields = ['nombre']

@admin.register(NumeroCuentaTransfusional)
class NumeroCuentaTransfusionalAdmin(admin.ModelAdmin):
    list_display = ['id', 'numero_cuenta', 'descripcion']

@admin.register(UnidadTransfusional)
class UnidadTransfusionalAdmin(admin.ModelAdmin):
    list_display = ['id', 'descripcion', 'responsable', 'telefono']
    search_fields = ['descripcion', 'responsable']

@admin.register(TipoEquipo)
class TipoEquipoAdmin(admin.ModelAdmin):
    list_display = ['id', 'caracteristica', 'descripcion']

@admin.register(EquipoAlmacenamiento)
class EquipoAlmacenamientoAdmin(admin.ModelAdmin):
    list_display = ['id', 'descripcion', 'temperatura', 'numero_filas', 'numero_columnas']
    list_filter = ['tipo_equipo_fk']
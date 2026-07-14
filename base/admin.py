from django.contrib import admin
from .models import (
    TipoDocumento, Etapa, GrupoABO, FactorRH, GrupoSanguineo,
    SubgrupoSanguineo, AnticuerposIrregulares, Reactivo,
    PruebasLaboratorio, Patologia, TipoReaccion, Resultado,
    EstadoDonacion, CartasDefinicion, Refrigerio, Incentivo,
    RangosReferenciales
)

from django.contrib import admin
from .models import FlujoEtapa


@admin.register(TipoDocumento)
class TipoDocumentoAdmin(admin.ModelAdmin):
    list_display = ['id', 'caracteristica', 'descripcion']
    search_fields = ['caracteristica']


@admin.register(Etapa)
class EtapaAdmin(admin.ModelAdmin):
    list_display = ['id', 'nombre', 'descripcion']
    search_fields = ['nombre']


@admin.register(GrupoABO)
class GrupoABOAdmin(admin.ModelAdmin):
    list_display = ['id', 'nombre']
    search_fields = ['nombre']


@admin.register(FactorRH)
class FactorRHAdmin(admin.ModelAdmin):
    list_display = ['id', 'simbolo', 'descripcion']
    search_fields = ['simbolo']


@admin.register(GrupoSanguineo)
class GrupoSanguineoAdmin(admin.ModelAdmin):
    list_display = ['id', 'id_grupo_abo', 'id_factor_rh']
    search_fields = ['id_grupo_abo__nombre', 'id_factor_rh__simbolo']
    autocomplete_fields = ['id_grupo_abo', 'id_factor_rh']


@admin.register(SubgrupoSanguineo)
class SubgrupoSanguineoAdmin(admin.ModelAdmin):
    list_display = ['id', 'caracteristica', 'descripcion']
    search_fields = ['caracteristica']


@admin.register(AnticuerposIrregulares)
class AnticuerposIrregularesAdmin(admin.ModelAdmin):
    list_display = ['id', 'caracteristica', 'descripcion']
    search_fields = ['caracteristica']


@admin.register(Reactivo)
class ReactivoAdmin(admin.ModelAdmin):
    list_display = ['id', 'caracteristica', 'descripcion']
    search_fields = ['caracteristica']


@admin.register(PruebasLaboratorio)
class PruebasLaboratorioAdmin(admin.ModelAdmin):
    list_display = ['id', 'caracteristica', 'descripcion', 'etapa_fk']
    list_filter = ['etapa_fk']
    search_fields = ['caracteristica']


@admin.register(Patologia)
class PatologiaAdmin(admin.ModelAdmin):
    list_display = ['id', 'sigla', 'descripcion', 'caracteristica']
    search_fields = ['sigla']


@admin.register(TipoReaccion)
class TipoReaccionAdmin(admin.ModelAdmin):
    list_display = ['id', 'caracteristica', 'descripcion']
    search_fields = ['caracteristica']


@admin.register(Resultado)
class ResultadoAdmin(admin.ModelAdmin):
    list_display = ['id', 'caracteristica', 'descripcion']
    search_fields = ['caracteristica']


@admin.register(EstadoDonacion)
class EstadoDonacionAdmin(admin.ModelAdmin):
    list_display = ['id', 'nombre', 'descripcion']
    search_fields = ['nombre']


@admin.register(CartasDefinicion)
class CartasDefinicionAdmin(admin.ModelAdmin):
    list_display = ['id', 'codigo', 'descripcion']


@admin.register(Refrigerio)
class RefrigerioAdmin(admin.ModelAdmin):
    list_display = ['id', 'caracteristica', 'descripcion']


@admin.register(Incentivo)
class IncentivoAdmin(admin.ModelAdmin):
    list_display = ['id', 'caracteristica', 'descripcion']


@admin.register(RangosReferenciales)
class RangosReferencialesAdmin(admin.ModelAdmin):
    list_display = ['id', 'variable', 'rango']




@admin.register(FlujoEtapa)
class FlujoEtapaAdmin(admin.ModelAdmin):

    list_display = (
        'orden',
        'etapa_origen_fk',
        'etapa_destino_fk',
        'condicion',
        'activo'
    )

    list_editable = (
        'condicion',
        'activo',
    )

    ordering = (
        'orden',
    )
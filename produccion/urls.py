from django.urls import path
from . import views

app_name = 'produccion'

urlpatterns = [
    path(
        'codigo-barra-padre/<int:donacion_id>/',
        views.codigo_barra_padre_crear,
        name='codigo_barra_padre_crear'
    ),

    path(
        'codigo-barra-padre/generar/ajax/',
        views.generar_codigo_barra_padre_ajax,
        name='generar_codigo_barra_padre_ajax'
    ),

    path(
        'codigo-barra-padre/listar/',
        views.codigo_barra_padre_listar,
        name='codigo_barra_padre_listar'
    ),

    path(
        'codigo-barra-padre/<int:codigo_id>/reimprimir/',
        views.codigo_barra_padre_reimprimir,
        name='codigo_barra_padre_reimprimir'
    ),

    path(
        'codigo-barra-padre/<int:codigo_id>/editar/',
        views.codigo_barra_padre_editar,
        name='codigo_barra_padre_editar'
    ),

    path(
        'codigo-barra-padre/<int:codigo_id>/eliminar/',
        views.codigo_barra_padre_eliminar,
        name='codigo_barra_padre_eliminar'
    ),

    path(
        'fraccionamiento/',
        views.fraccionamiento_panel,
        name='fraccionamiento_panel'
    ),

    path(
        'fraccionamiento/buscar-codigo/',
        views.fraccionamiento_buscar_codigo,
        name='fraccionamiento_buscar_codigo'
    ),

    path(
        'fraccionamiento/<int:codigo_id>/registro/',
        views.fraccionamiento_form,
        name='fraccionamiento_form'
    ),

    path(
        'fraccionamiento/registrados/',
        views.fraccionamiento_listar,
        name='fraccionamiento_listar'
    ),

    path(
        'fraccionamiento/verificar-codigo-hijo/',
        views.fraccionamiento_verificar_codigo_hijo,
        name='fraccionamiento_verificar_codigo_hijo'
    ),

    path(
        'fraccionamiento/<int:codigo_id>/registrar/',
        views.fraccionamiento_registrar,
        name='fraccionamiento_registrar'
    ),

    path(
        'fraccionamiento/produccion/<int:produccion_id>/editar/',
        views.fraccionamiento_editar,
        name='fraccionamiento_editar'
    ),

    path(
        'fraccionamiento/produccion/<int:produccion_id>/detalle/',
        views.fraccionamiento_detalle,
        name='fraccionamiento_detalle'
    ),

    path(
        'fraccionamiento/produccion/<int:produccion_id>/pdf/',
        views.fraccionamiento_pdf,
        name='fraccionamiento_pdf'
    ),

    path(
        'fraccionamiento/produccion/<int:produccion_id>/imprimir-codigos/',
        views.fraccionamiento_imprimir_codigos,
        name='fraccionamiento_imprimir_codigos'
    ),

    path(
        'fraccionamiento/produccion/<int:produccion_id>/bolsa/agregar/ajax/',
        views.bolsa_hija_agregar_ajax,
        name='bolsa_hija_agregar_ajax'
    ),

    path(
        'fraccionamiento/bolsa/<int:bolsa_id>/editar/ajax/',
        views.bolsa_hija_editar_ajax,
        name='bolsa_hija_editar_ajax'
    ),

    path(
        'fraccionamiento/bolsa/<int:bolsa_id>/rechazar/ajax/',
        views.bolsa_hija_rechazar_ajax,
        name='bolsa_hija_rechazar_ajax'
    ),

    path(
        'fraccionamiento/bolsa/<int:bolsa_id>/eliminar/ajax/',
        views.bolsa_hija_eliminar_ajax,
        name='bolsa_hija_eliminar_ajax'
    ),

    path(
        'fraccionamiento/volumen/crear/ajax/',
        views.fraccionamiento_volumen_crear_ajax,
        name='fraccionamiento_volumen_crear_ajax'
    ),

    path(
        'fraccionamiento/produccion/<int:produccion_id>/bolsas/json/',
        views.fraccionamiento_bolsas_json_ajax,
        name='fraccionamiento_bolsas_json_ajax'
    ),

    path(
        'fraccionamiento/bolsa/<int:bolsa_id>/etiqueta-pdf/',
        views.bolsa_hija_etiqueta_pdf,
        name='bolsa_hija_etiqueta_pdf'
    ),

]
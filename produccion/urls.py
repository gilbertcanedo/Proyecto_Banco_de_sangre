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


]
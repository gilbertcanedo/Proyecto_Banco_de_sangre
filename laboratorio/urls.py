from django.urls import path
from . import views

app_name = "laboratorio"

urlpatterns = [
    path(
        "inmunohematologia/",
        views.inmunohematologia_panel,
        name="inmunohematologia_panel"
    ),

    path(
        "inmunohematologia/buscar-codigo/",
        views.inmunohematologia_buscar_codigo,
        name="inmunohematologia_buscar_codigo"
    ),


    path(
        "inmunohematologia/<int:donacion_id>/registro/",
        views.inmunohematologia_crear,
        name="inmunohematologia_crear"
    ),

    path(
        "inmunohematologia/<int:laboratorio_id>/detalles/",
        views.inmunohematologia_editar_detalles,
        name="inmunohematologia_editar_detalles"
    ),


    path(
        "inmunohematologia/<int:laboratorio_id>/detalle1/guardar/",
        views.inmunohematologia_detalle1_guardar_ajax,
        name="inmunohematologia_detalle1_guardar_ajax"
    ),

    path(
        "inmunohematologia/detalle1/<int:detalle_id>/eliminar/",
        views.inmunohematologia_detalle1_eliminar_ajax,
        name="inmunohematologia_detalle1_eliminar_ajax"
    ),

    path(
        "inmunohematologia/<int:laboratorio_id>/detalle2/guardar/",
        views.inmunohematologia_detalle2_guardar_ajax,
        name="inmunohematologia_detalle2_guardar_ajax"
    ),

    path(
        "inmunohematologia/detalle2/<int:detalle_id>/eliminar/",
        views.inmunohematologia_detalle2_eliminar_ajax,
        name="inmunohematologia_detalle2_eliminar_ajax"
    ),

    path(
        "inmunohematologia/<int:laboratorio_id>/finalizar/",
        views.inmunohematologia_finalizar,
        name="inmunohematologia_finalizar"
    ),

    path(
        "inmunohematologia/<int:laboratorio_id>/detalles/",
        views.inmunohematologia_editar_detalles,
        name="inmunohematologia_editar_detalles"
    ),

    path(
        "inmunohematologia/registrados/",
        views.inmunohematologia_listar,
        name="inmunohematologia_listar"
    ),

    path(
        "inmunohematologia/<int:laboratorio_id>/editar/",
        views.inmunohematologia_editar,
        name="inmunohematologia_editar"
    ),
  
    path(
        "inmunohematologia/detalle1/<int:detalle_id>/editar/",
        views.inmunohematologia_detalle1_editar,
        name="inmunohematologia_detalle1_editar"
    ),

    path(
        "inmunohematologia/detalle2/<int:detalle_id>/editar/",
        views.inmunohematologia_detalle2_editar,
        name="inmunohematologia_detalle2_editar"
    ),


    
]
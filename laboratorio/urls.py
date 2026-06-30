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

    # ----- LABORATORIO INMUNOSEROLOGIA -----

    path(
        "inmunoserologia/",
        views.inmunoserologia_panel,
        name="inmunoserologia_panel"
    ),

    path(
        "inmunoserologia/buscar-codigo/",
        views.inmunoserologia_buscar_codigo,
        name="inmunoserologia_buscar_codigo"
    ),

    path(
        "inmunoserologia/<int:donacion_id>/registro/",
        views.inmunoserologia_crear,
        name="inmunoserologia_crear"
    ),

    path(
        "inmunoserologia/<int:laboratorio_id>/editar/",
        views.inmunoserologia_editar,
        name="inmunoserologia_editar"
    ),

    path(
        "inmunoserologia/<int:laboratorio_id>/detalle/",
        views.inmunoserologia_detalle,
        name="inmunoserologia_detalle"
    ),

    path(
        "inmunoserologia/registrados/",
        views.inmunoserologia_listar,
        name="inmunoserologia_listar"
    ),

    path(
        "inmunoserologia/<int:laboratorio_id>/pdf/",
        views.inmunoserologia_pdf,
        name="inmunoserologia_pdf"
    ),

    # ----- TAMIZAJE SEROLOGICO -----

    path(
        "tamizaje-serologico/",
        views.tamizaje_serologico_panel,
        name="tamizaje_serologico_panel"
    ),

    path(
        "tamizaje-serologico/buscar-codigo/",
        views.tamizaje_serologico_buscar_codigo,
        name="tamizaje_serologico_buscar_codigo"
    ),

    path(
        "tamizaje-serologico/<int:donacion_id>/registro/",
        views.tamizaje_serologico_crear,
        name="tamizaje_serologico_crear"
    ),

    path(
        "tamizaje-serologico/<int:tamizaje_id>/editar/",
        views.tamizaje_serologico_editar,
        name="tamizaje_serologico_editar"
    ),

    path(
        "tamizaje-serologico/<int:tamizaje_id>/detalle/",
        views.tamizaje_serologico_detalle,
        name="tamizaje_serologico_detalle"
    ),

    path(
        "tamizaje-serologico/registrados/",
        views.tamizaje_serologico_listar,
        name="tamizaje_serologico_listar"
    ),

    path(
        "tamizaje-serologico/<int:tamizaje_id>/pdf/",
        views.tamizaje_serologico_pdf,
        name="tamizaje_serologico_pdf"
    ),

    # ----- RECTIFICACION DE GRUPO SANGUINEO -----

    path(
        "rectificacion-grupo/",
        views.rectificacion_grupo_panel,
        name="rectificacion_grupo_panel"
    ),

    path(
        "rectificacion-grupo/buscar-codigo/",
        views.rectificacion_grupo_buscar_codigo,
        name="rectificacion_grupo_buscar_codigo"
    ),

    path(
        "rectificacion-grupo/<int:donacion_id>/registro/",
        views.rectificacion_grupo_crear,
        name="rectificacion_grupo_crear"
    ),

    path(
        "rectificacion-grupo/<int:rectificacion_id>/editar/",
        views.rectificacion_grupo_editar,
        name="rectificacion_grupo_editar"
    ),

    path(
        "rectificacion-grupo/registrados/",
        views.rectificacion_grupo_listar,
        name="rectificacion_grupo_listar"
    ),

    path(
        "rectificacion-grupo/pdf/",
        views.rectificacion_grupo_pdf,
        name="rectificacion_grupo_pdf"
    ),

]
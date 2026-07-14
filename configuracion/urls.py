from django.urls import path
from configuracion import views

app_name = "configuracion"

urlpatterns = [
    path(
        "etiquetas/",
        views.etiqueta_config_listar,
        name="etiqueta_config_listar"
    ),
    path(
        "etiquetas/crear/",
        views.etiqueta_config_crear,
        name="etiqueta_config_crear"
    ),
    path(
        "etiquetas/<int:pk>/editar/",
        views.etiqueta_config_editar,
        name="etiqueta_config_editar"
    ),
    path(
        "etiquetas/<int:pk>/activar/",
        views.etiqueta_config_activar,
        name="etiqueta_config_activar"
    ),

    path(
        "anticoagulantes/",
        views.anticoagulante_listar,
        name="anticoagulante_listar"
    ),
    path(
        "anticoagulantes/crear/",
        views.anticoagulante_crear,
        name="anticoagulante_crear"
    ),
    path(
        "anticoagulantes/<int:pk>/editar/",
        views.anticoagulante_editar,
        name="anticoagulante_editar"
    ),

    path(
        "etiquetas/<int:plantilla_id>/bloques/",
        views.etiqueta_bloques_listar,
        name="etiqueta_bloques_listar"
    ),
    path(
        "etiquetas/<int:plantilla_id>/bloques/crear/",
        views.etiqueta_bloque_crear,
        name="etiqueta_bloque_crear"
    ),
    path(
        "etiquetas/bloques/<int:pk>/editar/",
        views.etiqueta_bloque_editar,
        name="etiqueta_bloque_editar"
    ),
    path(
        "etiquetas/bloques/<int:pk>/eliminar/",
        views.etiqueta_bloque_eliminar,
        name="etiqueta_bloque_eliminar"
    ),
    path(
        "etiquetas/<int:plantilla_id>/bloques/base/",
        views.etiqueta_crear_bloques_base,
        name="etiqueta_crear_bloques_base"
    ),

    path(
        "etiquetas/<int:plantilla_id>/editor/",
        views.etiqueta_editor,
        name="etiqueta_editor"
    ),
    path(
        "etiquetas/<int:plantilla_id>/editor/<int:bloque_id>/",
        views.etiqueta_editor,
        name="etiqueta_editor_bloque"
    ),

]
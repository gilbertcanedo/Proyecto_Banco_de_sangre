from django.urls import path
from centros import views

app_name = "centros"

urlpatterns = [
    path(
        "equipos-almacenamiento/",
        views.equipo_almacenamiento_listar,
        name="equipo_almacenamiento_listar"
    ),
    path(
        "equipos-almacenamiento/crear/",
        views.equipo_almacenamiento_crear,
        name="equipo_almacenamiento_crear"
    ),
    path(
        "equipos-almacenamiento/<int:pk>/editar/",
        views.equipo_almacenamiento_editar,
        name="equipo_almacenamiento_editar"
    ),
    path(
        "equipos-almacenamiento/<int:pk>/posiciones/",
        views.equipo_almacenamiento_posiciones,
        name="equipo_almacenamiento_posiciones"
    ),
    path(
        "equipos-almacenamiento/<int:pk>/eliminar/",
        views.equipo_almacenamiento_eliminar,
        name="equipo_almacenamiento_eliminar"
    ),


    path(
        "equipos-almacenamiento/<int:pk>/mapa/",
        views.equipo_almacenamiento_mapa,
        name="equipo_almacenamiento_mapa"
    ),

    path(
        "unidades-transfusionales/crear-ajax/",
        views.unidad_transfusional_crear_ajax,
        name="unidad_transfusional_crear_ajax"
    ),

    # Gestión de usuarios del portal (panel interno)
    path(
        "portal/usuarios/",
        views.portal_usuarios_listar,
        name="portal_usuarios_listar"
    ),
    path(
        "portal/usuarios/<int:pk>/gestionar/",
        views.portal_usuario_gestionar,
        name="portal_usuario_gestionar"
    ),

    # Portal de Medicina Transfusional (veedor, solo lectura)
    path(
        "portal/acceso/",
        views.portal_login,
        name="portal_login"
    ),
    path(
        "portal/",
        views.portal_transfusional,
        name="portal_transfusional"
    ),
    path(
        "portal/excel/",
        views.portal_transfusional_excel,
        name="portal_transfusional_excel"
    ),
]
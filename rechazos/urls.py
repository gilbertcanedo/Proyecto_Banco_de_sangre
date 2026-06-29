from django.urls import path
from . import views

app_name = "rechazos"

urlpatterns = [
    path(
        "donacion/<int:donacion_id>/etapa/<int:etapa_id>/nuevo/",
        views.rechazo_donante_crear,
        name="rechazo_donante_crear"
    ),

    path(
        "listado/",
        views.rechazo_donante_listar,
        name="rechazo_donante_listar"
    ),

    path(
        "rechazo-donante/<int:pk>/editar/",
        views.rechazo_donante_editar,
        name="rechazo_donante_editar"
    ),

    path(
        "posibles/",
        views.posible_rechazo_listar,
        name="posible_rechazo_listar"
    ),

    path(
        "posibles/nuevo/",
        views.posible_rechazo_crear,
        name="posible_rechazo_crear"
    ),

    path(
        "posibles/<int:pk>/editar/",
        views.posible_rechazo_editar,
        name="posible_rechazo_editar"
    ),

    path(
        "posible-rechazo/etapa/<int:etapa_id>/crear/ajax/",
        views.posible_rechazo_crear_ajax,
        name="posible_rechazo_crear_ajax"
    ),
]
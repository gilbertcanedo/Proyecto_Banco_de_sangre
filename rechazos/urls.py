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

    # ── Motivos de Baja ──────────────────────────────────────────────────────
    path("motivos-baja/", views.motivo_baja_listar, name="motivo_baja_listar"),
    path("motivos-baja/nuevo/", views.motivo_baja_crear, name="motivo_baja_crear"),
    path("motivos-baja/<int:pk>/editar/", views.motivo_baja_editar, name="motivo_baja_editar"),

    # ── Baja de Hemocomponentes ──────────────────────────────────────────────
    path("baja/panel/", views.baja_panel, name="baja_panel"),
    path("baja/buscar-codigo/", views.baja_buscar_codigo_ajax, name="baja_buscar_codigo_ajax"),
    path("baja/registrar/", views.baja_registrar, name="baja_registrar"),
    path("baja/listado/", views.baja_listar, name="baja_listar"),
    path("baja/<int:baja_id>/anular/", views.baja_anular, name="baja_anular"),
]
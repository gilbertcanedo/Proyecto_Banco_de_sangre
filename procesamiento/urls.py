from django.urls import path
from procesamiento import views

app_name = "procesamiento"

urlpatterns = [
    path("pediatrico/", views.pediatrico_panel, name="pediatrico_panel"),

    path(
        "pediatrico/buscar-codigo/",
        views.pediatrico_buscar_codigo,
        name="pediatrico_buscar_codigo"
    ),

    path(
        "pediatrico/<int:bolsa_id>/registro/",
        views.pediatrico_registro,
        name="pediatrico_registro"
    ),

    path(
        "pediatrico/posiciones-libres/",
        views.posiciones_libres_pediatrico,
        name="posiciones_libres_pediatrico"
    ),

    path(
        "pediatrico/listado/",
        views.pediatrico_listar,
        name="pediatrico_listar"
    ),

    path(
        "pediatrico/<int:proceso_id>/eliminar/",
        views.pediatrico_eliminar,
        name="pediatrico_eliminar"
    ),

    path(
        "pediatrico/inventario/<int:inventario_id>/editar/",
        views.pediatrico_inventario_editar,
        name="pediatrico_inventario_editar"
    ),

    path(
        "pediatrico/inventario/<int:inventario_id>/eliminar/",
        views.pediatrico_inventario_eliminar,
        name="pediatrico_inventario_eliminar"
    ),

    path(
        "pediatrico/inventario/<int:inventario_id>/etiqueta-pdf/",
        views.pediatrico_etiqueta_pdf,
        name="pediatrico_etiqueta_pdf"
    ),

    path(
        "pediatrico/inventario/<int:inventario_id>/codigo-barra/",
        views.pediatrico_codigo_barra_imprimir,
        name="pediatrico_codigo_barra_imprimir"
    ),

    path(
        "pediatrico/<int:proceso_id>/etiquetas-multiples/",
        views.pediatrico_etiquetas_multiples,
        name="pediatrico_etiquetas_multiples"
    ),

    # ── Lavado ──────────────────────────────────────────────────────
    path("lavado/", views.lavado_panel, name="lavado_panel"),

    path(
        "lavado/buscar-codigo/",
        views.lavado_buscar_codigo,
        name="lavado_buscar_codigo"
    ),

    path(
        "lavado/<int:bolsa_id>/registro/",
        views.lavado_registro,
        name="lavado_registro"
    ),

    path(
        "lavado/listado/",
        views.lavado_listar,
        name="lavado_listar"
    ),

    path(
        "lavado/<int:inventario_id>/editar/",
        views.lavado_editar,
        name="lavado_editar"
    ),

    path(
        "lavado/<int:inventario_id>/eliminar/",
        views.lavado_eliminar,
        name="lavado_eliminar"
    ),

    path(
        "lavado/<int:inventario_id>/etiqueta-pdf/",
        views.lavado_etiqueta_pdf,
        name="lavado_etiqueta_pdf"
    ),

    path(
        "lavado/<int:inventario_id>/codigo-barra/",
        views.lavado_codigo_barra_imprimir,
        name="lavado_codigo_barra_imprimir"
    ),

    # ── STR (Sangre Total Reconstituida) ────────────────────────────
    path("str/", views.str_panel, name="str_panel"),

    path(
        "str/buscar-bolsa/",
        views.str_buscar_bolsa,
        name="str_buscar_bolsa"
    ),

    path(
        "str/listado/",
        views.str_listar,
        name="str_listar"
    ),

    path(
        "str/<int:inventario_id>/editar/",
        views.str_editar,
        name="str_editar"
    ),

    path(
        "str/<int:inventario_id>/eliminar/",
        views.str_eliminar,
        name="str_eliminar"
    ),

    path(
        "str/<int:inventario_id>/etiqueta-pdf/",
        views.str_etiqueta_pdf,
        name="str_etiqueta_pdf"
    ),

    path(
        "str/<int:inventario_id>/codigo-barra/",
        views.str_codigo_barra_imprimir,
        name="str_codigo_barra_imprimir"
    ),

    # ── Almacenamiento de Procesamiento ─────────────────────────────────
    path(
        "almacenamiento/",
        views.almacenamiento_panel,
        name="almacenamiento_panel"
    ),
    path(
        "almacenamiento/listado/",
        views.almacenamiento_listar,
        name="almacenamiento_listar"
    ),
    path(
        "almacenamiento/buscar-barcode/",
        views.almacenamiento_buscar_barcode,
        name="almacenamiento_buscar_barcode"
    ),
    path(
        "almacenamiento/<str:tipo>/<int:objeto_id>/asignar/",
        views.almacenamiento_asignar,
        name="almacenamiento_asignar"
    ),
    path(
        "almacenamiento/<int:alm_id>/editar/",
        views.almacenamiento_editar,
        name="almacenamiento_editar"
    ),
    path(
        "almacenamiento/<int:alm_id>/liberar/",
        views.almacenamiento_liberar,
        name="almacenamiento_liberar"
    ),
]
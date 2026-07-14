from django.urls import path
from inventario import views

app_name = "inventario"

urlpatterns = [
    path(
        "almacenamiento/",
        views.almacenamiento_panel,
        name="almacenamiento_panel"
    ),
    path(
        "almacenamiento/buscar-codigo/",
        views.almacenamiento_buscar_codigo,
        name="almacenamiento_buscar_codigo"
    ),
    path(
        "almacenamiento/registrar/",
        views.almacenamiento_registrar,
        name="almacenamiento_registrar"
    ),
    path(
        "almacenamiento/posiciones-libres/",
        views.posiciones_libres_por_equipo,
        name="posiciones_libres_por_equipo"
    ),
    path(
        "almacenamiento/listado/",
        views.almacenamiento_listar,
        name="almacenamiento_listar"
    ),

    # Dashboard
    path(
        "dashboard/",
        views.inventario_dashboard,
        name="inventario_dashboard"
    ),
    path(
        "resumen-diario/ejecutar/",
        views.inventario_ejecutar_resumen,
        name="inventario_ejecutar_resumen"
    ),

    # Stock
    path(
        "stock/",
        views.inventario_stock_listar,
        name="inventario_stock_listar"
    ),
    path(
        "stock/vencidas/",
        views.inventario_vencidas_listar,
        name="inventario_vencidas_listar"
    ),
    path(
        "stock/marcar-vencidas/",
        views.inventario_marcar_vencidas,
        name="inventario_marcar_vencidas"
    ),

    # Trazabilidad
    path(
        "trazabilidad/",
        views.inventario_buscar_trazabilidad,
        name="inventario_buscar_trazabilidad"
    ),
    path(
        "trazabilidad/<str:codigo>/",
        views.inventario_trazabilidad_unidad,
        name="inventario_trazabilidad_unidad"
    ),

    # Equipos
    path(
        "equipos/",
        views.inventario_equipos_listar,
        name="inventario_equipos_listar"
    ),
    path(
        "equipos/<int:equipo_id>/posiciones/",
        views.inventario_equipo_posiciones,
        name="inventario_equipo_posiciones"
    ),

    # Resumen histórico
    path(
        "resumen-historico/",
        views.inventario_resumen_historico,
        name="inventario_resumen_historico"
    ),
]

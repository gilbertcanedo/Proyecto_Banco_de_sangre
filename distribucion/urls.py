from django.urls import path
from distribucion import views

app_name = "distribucion"

urlpatterns = [
    # Panel principal
    path("", views.distribucion_panel, name="distribucion_panel"),

    # CRUD cabecera
    path("nueva/", views.distribucion_crear, name="distribucion_crear"),
    path("<int:pk>/editar/", views.distribucion_editar, name="distribucion_editar"),
    path("<int:pk>/eliminar/", views.distribucion_eliminar, name="distribucion_eliminar"),

    # Pantalla 1: detalle / grilla de productos
    path("<int:pk>/detalle/", views.distribucion_detalle, name="distribucion_detalle"),
    path("<int:pk>/detalle/agregar/", views.distribucion_agregar_detalle, name="distribucion_agregar_detalle"),
    path("<int:pk>/detalle/<int:detalle_id>/eliminar/", views.distribucion_eliminar_detalle, name="distribucion_eliminar_detalle"),

    # Pantalla 2: escaneo de unidades
    path("<int:pk>/detalle/<int:detalle_id>/escaneo/", views.distribucion_escaneo, name="distribucion_escaneo"),
    path("<int:pk>/detalle/<int:detalle_id>/escanear/", views.distribucion_escanear_unidad, name="distribucion_escanear_unidad"),
    path("<int:pk>/detalle/<int:detalle_id>/anular/<int:escaneo_id>/", views.distribucion_anular_escaneo, name="distribucion_anular_escaneo"),
    path("<int:pk>/detalle/<int:detalle_id>/registrar-todo/", views.distribucion_registrar_todo, name="distribucion_registrar_todo"),

    # AJAX
    path("buscar-codigo/", views.distribucion_buscar_codigo, name="distribucion_buscar_codigo"),

    # Listado y PDF
    path("listado/", views.distribucion_listar, name="distribucion_listar"),
    path("<int:pk>/pdf/", views.distribucion_pdf, name="distribucion_pdf"),
]

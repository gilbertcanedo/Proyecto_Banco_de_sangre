from django.urls import path
from despachos_pacientes import views

app_name = "despachos_pacientes"

urlpatterns = [
    # Panel principal
    path("", views.entrega_paciente_panel, name="entrega_paciente_panel"),

    # CRUD cabecera
    path("nueva/", views.entrega_paciente_crear, name="entrega_paciente_crear"),
    path("<int:pk>/editar/", views.entrega_paciente_editar, name="entrega_paciente_editar"),
    path("<int:pk>/eliminar/", views.entrega_paciente_eliminar, name="entrega_paciente_eliminar"),

    # Pantalla 1: detalle / grilla de productos
    path("<int:pk>/detalle/", views.entrega_paciente_detalle, name="entrega_paciente_detalle"),
    path("<int:pk>/detalle/agregar/", views.entrega_paciente_agregar_detalle, name="entrega_paciente_agregar_detalle"),
    path("<int:pk>/detalle/<int:detalle_id>/eliminar/", views.entrega_paciente_eliminar_detalle, name="entrega_paciente_eliminar_detalle"),

    # Pantalla 2: escaneo de unidades
    path("<int:pk>/detalle/<int:detalle_id>/escaneo/", views.entrega_paciente_escaneo, name="entrega_paciente_escaneo"),
    path("<int:pk>/detalle/<int:detalle_id>/escanear/", views.entrega_paciente_escanear_unidad, name="entrega_paciente_escanear_unidad"),
    path("<int:pk>/detalle/<int:detalle_id>/anular/<int:escaneo_id>/", views.entrega_paciente_anular_escaneo, name="entrega_paciente_anular_escaneo"),

    # AJAX
    path("buscar-codigo/", views.entrega_paciente_buscar_codigo, name="entrega_paciente_buscar_codigo"),

    # Listado y PDF
    path("listado/", views.entrega_paciente_listar, name="entrega_paciente_listar"),
    path("<int:pk>/pdf/", views.entrega_paciente_pdf, name="entrega_paciente_pdf"),

    # Catálogos: Hospital
    path("hospitales/", views.hospital_listar, name="hospital_listar"),
    path("hospitales/crear/", views.hospital_crear, name="hospital_crear"),
    path("hospitales/<int:pk>/editar/", views.hospital_editar, name="hospital_editar"),

    # Catálogos: TipoPaciente
    path("tipos-paciente/", views.tipo_paciente_listar, name="tipo_paciente_listar"),
    path("tipos-paciente/crear/", views.tipo_paciente_crear, name="tipo_paciente_crear"),
    path("tipos-paciente/<int:pk>/editar/", views.tipo_paciente_editar, name="tipo_paciente_editar"),

    # Reservas
    path("reservas/", views.reserva_panel, name="reserva_panel"),
    path("reservas/listado/", views.reserva_listar, name="reserva_listar"),
    path("reservas/<int:reserva_id>/anular/", views.reserva_anular, name="reserva_anular"),
]

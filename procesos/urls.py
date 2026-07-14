from django.urls import path
from . import views

app_name = 'procesos'

urlpatterns = [
    path(
        'donaciones/nueva/',
        views.donacion_crear,
        name='donacion_crear'
    ),

    path(
        'donaciones/<int:donacion_id>/dashboard/',
        views.donacion_dashboard,
        name='donacion_dashboard'
    ),

    path('donaciones/<int:donacion_id>/citacion/', views.citacion_crear,name='citacion_crear'),
    
    path(
        'donaciones/listar/',
        views.donacion_listar,
        name='donacion_listar'
    ),

    path(
        'donaciones/<int:donacion_id>/editar/',
        views.donacion_editar,
        name='donacion_editar'
    ),

    path(
        'donaciones/<int:donacion_id>/eliminar/',
        views.donacion_eliminar,
        name='donacion_eliminar'
    ),

    path(
        'tamizaje-pre/',
        views.tamizaje_pre_panel,
        name='tamizaje_pre_panel'
    ),

    path(
        'tamizaje-pre/buscar-codigo/',
        views.tamizaje_pre_buscar_codigo,
        name='tamizaje_pre_buscar_codigo'
    ),

    path(
        'donaciones/<int:donacion_id>/tamizaje-pre/registro/',
        views.tamizaje_pre_crear,
        name='tamizaje_pre_crear'
    ),

    path(
        'tamizaje-pre/registrados/',
        views.tamizaje_pre_registrados,
        name='tamizaje_pre_registrados'
    ),

    path(
        'tamizaje-pre/<int:tamizaje_id>/editar/',
        views.tamizaje_pre_editar,
        name='tamizaje_pre_editar'
    ),

    path(
        'tamizaje-pre/<int:tamizaje_id>/eliminar/',
        views.tamizaje_pre_eliminar,
        name='tamizaje_pre_eliminar'
    ),

    path(
        'tamizaje-clinico/',
        views.tamizaje_clinico_panel,
        name='tamizaje_clinico_panel'
    ),

    path(
        'tamizaje-clinico/buscar-codigo/',
        views.tamizaje_clinico_buscar_codigo,
        name='tamizaje_clinico_buscar_codigo'
    ),

    path(
        'donaciones/<int:donacion_id>/tamizaje-clinico/registro/',
        views.tamizaje_clinico_crear,
        name='tamizaje_clinico_crear'
    ),

    path(
        'tamizaje-clinico/registrados/',
        views.tamizaje_clinico_registrados,
        name='tamizaje_clinico_registrados'
    ),

    path(
        'tamizaje-clinico/<int:tamizaje_id>/editar/',
        views.tamizaje_clinico_editar,
        name='tamizaje_clinico_editar'
    ),

    path(
        'tamizaje-clinico/<int:tamizaje_id>/eliminar/',
        views.tamizaje_clinico_eliminar,
        name='tamizaje_clinico_eliminar'
    ),

    path(
        'extraccion/',
        views.extraccion_panel,
        name='extraccion_panel'
    ),

    path(
        'extraccion/buscar-codigo/',
        views.extraccion_buscar_codigo,
        name='extraccion_buscar_codigo'
    ),

    path(
        'donaciones/<int:donacion_id>/extraccion/registro/',
        views.extraccion_crear,
        name='extraccion_crear'
    ),

    path(
        'extraccion/registrados/',
        views.extraccion_registrados,
        name='extraccion_registrados'
    ),

    path(
        'extraccion/<int:pk>/editar/',
        views.extraccion_editar,
        name='extraccion_editar'
    ),

    path(
        'extraccion/<int:pk>/eliminar/',
        views.extraccion_eliminar,
        name='extraccion_eliminar'
    ),

    path(
        'citaciones/',
        views.citacion_listar,
        name='citacion_listar'
    ),

    path(
        'citaciones/<int:pk>/editar/',
        views.citacion_editar,
        name='citacion_editar'
    ),

    



]
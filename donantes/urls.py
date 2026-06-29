from django.urls import path
from . import views

app_name = 'donantes'

urlpatterns = [
    path('crear/', views.donante_crear, name='donante_crear'),
    path('listar/', views.donante_listar, name='donante_listar'),
    path('editar/<int:donante_id>/', views.donante_editar, name='donante_editar'),
    path('eliminar/<int:donante_id>/', views.donante_eliminar, name='donante_eliminar'),

    path(
        'buscar/codigo-documento/ajax/',
        views.buscar_donante_codigo_documento_ajax,
        name='buscar_donante_codigo_documento_ajax'
    ),

    path(
        'buscar/nombre/ajax/',
        views.buscar_donante_nombre_ajax,
        name='buscar_donante_nombre_ajax'
    ),

    path('generar-codigo/ajax/',views.generar_codigo_donante_ajax,name='generar_codigo_donante_ajax'),

    path(
    'catalogo/crear/ajax/',
    views.crear_catalogo_donante_ajax,
    name='crear_catalogo_donante_ajax'
),
    
]
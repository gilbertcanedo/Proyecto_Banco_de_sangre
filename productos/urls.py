from django.urls import path
from . import views

app_name = 'productos'

urlpatterns = [
    path('', views.producto_listar, name='producto_listar'),
    path('crear/', views.producto_crear, name='producto_crear'),
    path('<int:pk>/', views.producto_detalle, name='producto_detalle'),
    path('<int:pk>/eliminar/', views.producto_eliminar, name='producto_eliminar'),
    # AJAX – Precios
    path('<int:pk>/precio/agregar/', views.precio_agregar, name='precio_agregar'),
    path('<int:pk>/precio/<int:precio_id>/eliminar/', views.precio_eliminar, name='precio_eliminar'),
    path('<int:pk>/stock/actualizar/', views.stock_actualizar, name='stock_actualizar'),
    # AJAX – Variantes
    path('<int:pk>/variante/agregar/', views.variante_agregar, name='variante_agregar'),
    path('<int:pk>/variante/<int:variante_id>/editar/', views.variante_editar, name='variante_editar'),
    path('<int:pk>/variante/<int:variante_id>/eliminar/', views.variante_eliminar, name='variante_eliminar'),
    # Catálogo global
    path('catalogo/tiempo/', views.tiempo_listar, name='tiempo_listar'),
    path('catalogo/tiempo/agregar/', views.tiempo_agregar, name='tiempo_agregar'),
    path('catalogo/tiempo/<int:item_id>/editar/', views.tiempo_editar, name='tiempo_editar'),
    path('catalogo/tiempo/<int:item_id>/eliminar/', views.tiempo_eliminar, name='tiempo_eliminar'),
    path('catalogo/volumen/', views.volumen_listar, name='volumen_listar'),
    path('catalogo/volumen/agregar/', views.volumen_agregar, name='volumen_agregar'),
    path('catalogo/volumen/<int:item_id>/editar/', views.volumen_editar, name='volumen_editar'),
    path('catalogo/volumen/<int:item_id>/eliminar/', views.volumen_eliminar, name='volumen_eliminar'),
    path('catalogo/tarifa/', views.tarifa_listar, name='tarifa_listar'),
    path('catalogo/tarifa/agregar/', views.tarifa_agregar, name='tarifa_agregar'),
    path('catalogo/tarifa/<int:item_id>/editar/', views.tarifa_editar, name='tarifa_editar'),
    path('catalogo/tarifa/<int:item_id>/eliminar/', views.tarifa_eliminar, name='tarifa_eliminar'),
]

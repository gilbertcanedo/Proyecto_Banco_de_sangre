from django.urls import path
from . import views

app_name = 'estadisticas_pns'

urlpatterns = [
    path('', views.vista_estadisticas, name='vista_estadisticas'),
    path('hoja/', views.hoja_ajax, name='hoja_ajax'),
    path('exportar/', views.exportar_excel, name='exportar_excel'),
    path('configuracion/', views.configuracion_pns, name='configuracion_pns'),
]

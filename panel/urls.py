from django.urls import path
from . import views



urlpatterns = [
    path('registrar-transfusion/', views.registrar_transfusion, name='registrar_transfusion'), 
    path('redireccionar/', views.vista_redireccion, name='vista_redireccion'),
]
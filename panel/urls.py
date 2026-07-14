from django.urls import path
from . import views



urlpatterns = [
    path('Banco_de_Sangre/', views.registrar_transfusion, name='registro'), 
    path('redireccionar/', views.vista_redireccion, name='vista_redireccion'),
]
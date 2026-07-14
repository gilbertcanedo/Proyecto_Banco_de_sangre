
from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name="home"),
    path('about/', views.about, name="about"),
    path('store/', views.store, name="store"),
    path('quiero-donar/', views.quiero_donar, name="quiero_donar"),
   
    
    

    #url de aplicaciones

    
]

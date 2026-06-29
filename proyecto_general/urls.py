"""
URL configuration for proyecto_general project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.contrib.auth import views as auth_views
from core import views as core_views
from django.urls import path, include


urlpatterns = [
    path('admin/', admin.site.urls),
    # El semáforo (Punto de entrada)
    path('dashboard/', core_views.vista_redireccion, name='verificar_rol'),
    #url de aplicaciones
    #url de core
    path('', include('core.urls')),
    path('panel/', include('panel.urls')),
    # url de service
    path('services/', include('services.urls')),
    path('blog/', include('blog.urls')),
    path('page/', include('pages.urls')),
    #path('contact/', include('personal.urls')),
    # path('login/', include('agregados.urls')),
    path('login/', auth_views.LoginView.as_view(template_name='agregados/login.html',extra_context={'title': 'Acceso'}), name='login'),
    path('logout/', auth_views.LogoutView.as_view(template_name='agregados/logged_out.html'), name="logout"),
    path('agregados/', include('agregados.urls')),
    path('transfusiones/', include('panel.urls')),
   
    #para banco de sangre
    path('procesos/', include('procesos.urls')),
    path('donantes/', include('donantes.urls')),
    path('produccion/', include('produccion.urls')),
    path('laboratorio/', include('laboratorio.urls')),
    path('rechazos/', include('rechazos.urls')),
    
    

]+ static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT) 


if settings.DEBUG:
    from django.conf.urls.static import static
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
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
from agregados.views import LoginConBloqueo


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
    path('login/', LoginConBloqueo.as_view(extra_context={'title': 'Acceso'}), name='login'),
    path('logout/', auth_views.LogoutView.as_view(template_name='agregados/logged_out.html'), name="logout"),

    # Nota: se usan las vistas puntuales (no include('django.contrib.auth.urls'))
    # para no re-registrar los nombres 'login'/'logout' sin namespace y pisar
    # los ya definidos arriba.
    path('cambiar-contrasena/', auth_views.PasswordChangeView.as_view(
        template_name='panel/password_change.html'
    ), name='password_change'),
    path('cambiar-contrasena/hecho/', auth_views.PasswordChangeDoneView.as_view(
        template_name='panel/password_change_done.html'
    ), name='password_change_done'),

    path('agregados/', include('agregados.urls')),
    path('BancoSangre/', include('panel.urls')),
   
    #para banco de sangre
    path('procesos/', include('procesos.urls')),
    path('donantes/', include('donantes.urls')),
    path('produccion/', include('produccion.urls')),
    path('laboratorio/', include('laboratorio.urls')),
    path('rechazos/', include('rechazos.urls')),
    path("centros/", include("centros.urls")),
    path("inventario/", include("inventario.urls")),
    path("procesamiento/", include("procesamiento.urls")),
    path("configuracion/", include("configuracion.urls")),
    path("distribucion/", include("distribucion.urls")),
    path("despachos-pacientes/", include("despachos_pacientes.urls")),
    path("personal/", include("personal.urls")),
    path("productos/", include("productos.urls")),
    path("estadisticas-pns/", include("estadisticas_pns.urls")),

]+ static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT) 


if settings.DEBUG:
    from django.conf.urls.static import static
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
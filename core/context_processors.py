from core.models import ConfiguracionSitio, ConfiguracionPortada


def configuracion_sitio(request):
    """
    Expone la configuración global del sitio (logo) y la configuración de
    portada pública a todos los templates.
    """
    user = request.user
    puede_gestionar_personal = (
        user.is_authenticated and (
            user.is_superuser or
            user.groups.filter(name="Banco_de_Sangre").exists()
        )
    )
    return {
        "configuracion_sitio": ConfiguracionSitio.obtener(),
        "configuracion_portada": ConfiguracionPortada.obtener(),
        "user_puede_gestionar_personal": puede_gestionar_personal,
    }

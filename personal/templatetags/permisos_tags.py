from django import template

register = template.Library()


@register.simple_tag
def tiene_permiso(request, codigo):
    """
    Retorna True si el usuario tiene el permiso indicado (o es superusuario).
    Usa la caché de sesión — sin queries adicionales si ya está cargada.

    Uso:
        {% load permisos_tags %}
        {% tiene_permiso request 'distribucion:distribucion_crear' as puede %}
        {% if puede %}<li>...</li>{% endif %}
    """
    if not request or not request.user.is_authenticated:
        return False
    if request.user.is_superuser:
        return True
    from panel.utils.permisos import get_permisos_usuario
    permisos = get_permisos_usuario(request)
    return permisos is not None and codigo in permisos

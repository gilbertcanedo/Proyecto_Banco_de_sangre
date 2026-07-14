from panel.utils.permisos import get_permisos_usuario


def permisos_usuario(request):
    if not request.user.is_authenticated:
        return {"permisos_usuario": set()}
    permisos = get_permisos_usuario(request)
    # None = superusuario (acceso total); set vacío = sin permisos asignados
    return {"permisos_usuario": permisos}

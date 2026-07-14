from functools import wraps

from django.shortcuts import render


# ─────────────────────────────────────────────
# Caché de permisos en sesión
# ─────────────────────────────────────────────

def get_permisos_usuario(request):
    """
    Devuelve el set de códigos de permiso del usuario actual.

    - Superusuario: retorna None (indica acceso total).
    - Otros usuarios: carga de BD la primera vez y cachea en
      request.session['permisos_cache'] para evitar queries en cada request.
    """
    if request.user.is_superuser:
        return None

    if 'permisos_cache' not in request.session:
        from personal.models import PermisoUsuario
        codigos = list(
            PermisoUsuario.objects.filter(
                usuario_fk=request.user,
                permiso_fk__activo=True,
            ).values_list('permiso_fk__codigo', flat=True)
        )
        request.session['permisos_cache'] = codigos

    return set(request.session['permisos_cache'])


def invalidar_cache_permisos_usuario(user_pk):
    """
    Elimina 'permisos_cache' de todas las sesiones activas del usuario.
    Llamar desde la vista de asignación de permisos después de guardar cambios.
    """
    from django.contrib.sessions.models import Session
    from django.contrib.sessions.backends.db import SessionStore
    from django.utils import timezone

    for sesion in Session.objects.filter(expire_date__gte=timezone.now()):
        datos = sesion.get_decoded()
        if datos.get('_auth_user_id') == str(user_pk) and 'permisos_cache' in datos:
            store = SessionStore(session_key=sesion.session_key)
            try:
                del store['permisos_cache']
                store.save()
            except KeyError:
                pass


def usuario_tiene_permiso(user, codigo):
    """
    Verifica directamente en BD si el usuario tiene el permiso dado.
    Para uso fuera de una request (p.ej. management commands o tests).
    Superusuario siempre retorna True.
    """
    if not user.is_authenticated:
        return False
    if user.is_superuser:
        return True
    from personal.models import PermisoUsuario
    return PermisoUsuario.objects.filter(
        usuario_fk=user,
        permiso_fk__codigo=codigo,
        permiso_fk__activo=True,
    ).exists()


# ─────────────────────────────────────────────
# Decoradores
# ─────────────────────────────────────────────

def requiere_permiso(codigo):
    """
    Exige que el usuario tenga el permiso con el código dado (o sea superusuario).
    Usa la caché de sesión para evitar queries en cada request.

        @login_required
        @requiere_permiso('distribucion:distribucion_listar')
        def mi_vista(request):
            ...
    """
    def decorador(vista_func):
        @wraps(vista_func)
        def wrapper(request, *args, **kwargs):
            user = request.user
            if user.is_superuser:
                return vista_func(request, *args, **kwargs)

            permisos = get_permisos_usuario(request)
            if permisos is not None and codigo in permisos:
                return vista_func(request, *args, **kwargs)

            return render(
                request,
                "panel/acceso_denegado.html",
                {"codigo_requerido": codigo, "grupos_requeridos": []},
                status=403,
            )
        return wrapper
    return decorador


def requiere_grupo(*grupos):
    """
    Exige que el usuario pertenezca a alguno de los `grupos` indicados, o sea
    superusuario. Mantenido para compatibilidad durante la transición a
    requiere_permiso.

        @login_required
        @requiere_grupo("Distribuidor", "Supervisor")
        def mi_vista(request):
            ...
    """
    def decorador(vista_func):
        @wraps(vista_func)
        def wrapper(request, *args, **kwargs):
            user = request.user

            if user.is_superuser or user.groups.filter(name__in=grupos).exists():
                return vista_func(request, *args, **kwargs)

            return render(
                request,
                "panel/acceso_denegado.html",
                {"grupos_requeridos": grupos},
                status=403,
            )
        return wrapper
    return decorador


def requiere_superusuario(vista_func):
    """
    Exige que el usuario sea superusuario. A diferencia de requiere_grupo,
    NINGÚN grupo da acceso aquí, solo is_superuser.
    """
    @wraps(vista_func)
    def wrapper(request, *args, **kwargs):
        if request.user.is_superuser:
            return vista_func(request, *args, **kwargs)

        return render(
            request,
            "panel/acceso_denegado.html",
            {"grupos_requeridos": ["(solo superusuario)"]},
            status=403,
        )
    return wrapper

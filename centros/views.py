
# Create your views here.
from datetime import date, timedelta

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.http import JsonResponse, HttpResponse, HttpResponseForbidden
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_POST

from centros.models import EquipoAlmacenamiento, UnidadTransfusional
from centros.forms import EquipoAlmacenamientoForm
from inventario.models import TipoPosicion, Almacenamiento
from inventario.services.posicion_service import generar_posiciones_para_equipo
from panel.utils.permisos import requiere_permiso


@login_required
@require_POST
def unidad_transfusional_crear_ajax(request):
    descripcion = request.POST.get("descripcion", "").strip()
    if not descripcion:
        return JsonResponse({"ok": False, "error": "La descripción es requerida."}, status=400)
    unidad = UnidadTransfusional.objects.create(
        descripcion=descripcion,
        responsable=request.POST.get("responsable", "").strip() or None,
        telefono=request.POST.get("telefono", "").strip() or None,
    )
    return JsonResponse({"ok": True, "id": unidad.pk, "texto": str(unidad)})


@login_required
@requiere_permiso('centros:equipo_almacenamiento_listar')
def equipo_almacenamiento_listar(request):
    equipos = EquipoAlmacenamiento.objects.select_related(
        "tipo_equipo_fk"
    ).order_by("-id")

    return render(
        request,
        "centros/equipo_almacenamiento_list.html",
        {
            "equipos": equipos
        }
    )


@login_required
@requiere_permiso('centros:equipo_almacenamiento_crear')
def equipo_almacenamiento_crear(request):
    if request.method == "POST":
        form = EquipoAlmacenamientoForm(request.POST)

        if form.is_valid():
            equipo = form.save()
            creadas = generar_posiciones_para_equipo(equipo)

            messages.success(
                request,
                f"Equipo registrado correctamente. Se generaron {creadas} posiciones."
            )

            return redirect("centros:equipo_almacenamiento_listar")
        else:
            messages.error(request, "Revise los datos del formulario.")
    else:
        form = EquipoAlmacenamientoForm()

    return render(
        request,
        "centros/equipo_almacenamiento_form.html",
        {
            "form": form,
            "titulo": "Registrar Equipo de Almacenamiento",
            "boton": "Registrar Equipo"
        }
    )


@login_required
@requiere_permiso('centros:equipo_almacenamiento_crear')
def equipo_almacenamiento_editar(request, pk):
    equipo = get_object_or_404(EquipoAlmacenamiento, pk=pk)

    if request.method == "POST":
        form = EquipoAlmacenamientoForm(request.POST, instance=equipo)

        if form.is_valid():
            equipo = form.save()
            creadas = generar_posiciones_para_equipo(equipo)

            messages.success(
                request,
                f"Equipo actualizado correctamente. Posiciones nuevas generadas: {creadas}."
            )

            return redirect("centros:equipo_almacenamiento_listar")
        else:
            messages.error(request, "Revise los datos del formulario.")
    else:
        form = EquipoAlmacenamientoForm(instance=equipo)

    return render(
        request,
        "centros/equipo_almacenamiento_form.html",
        {
            "form": form,
            "titulo": "Editar Equipo de Almacenamiento",
            "boton": "Guardar Cambios"
        }
    )


@login_required
@requiere_permiso('centros:equipo_almacenamiento_listar')
def equipo_almacenamiento_posiciones(request, pk):
    equipo = get_object_or_404(EquipoAlmacenamiento, pk=pk)

    posiciones = TipoPosicion.objects.filter(
        equipo_almacenamiento_fk=equipo
    ).order_by("fila", "columna")

    return render(
        request,
        "centros/equipo_almacenamiento_posiciones.html",
        {
            "equipo": equipo,
            "posiciones": posiciones
        }
    )


@login_required
@requiere_permiso('centros:equipo_almacenamiento_crear')
def equipo_almacenamiento_eliminar(request, pk):
    equipo = get_object_or_404(EquipoAlmacenamiento, pk=pk)

    posiciones_ocupadas = TipoPosicion.objects.filter(
        equipo_almacenamiento_fk=equipo,
        ocupada=True
    ).exists()

    almacenamiento_activo = Almacenamiento.objects.filter(
        tipo_posicion_fk__equipo_almacenamiento_fk=equipo,
        fecha_liberacion__isnull=True
    ).exists()

    if posiciones_ocupadas or almacenamiento_activo:
        messages.error(
            request,
            "No se puede eliminar este equipo porque tiene posiciones ocupadas o almacenamiento activo."
        )
        return redirect("centros:equipo_almacenamiento_listar")

    equipo.delete()
    messages.success(request, "Equipo eliminado correctamente.")
    return redirect("centros:equipo_almacenamiento_listar")


@login_required
@requiere_permiso('centros:equipo_almacenamiento_listar')
def equipo_almacenamiento_mapa(request, pk):
    equipo = get_object_or_404(EquipoAlmacenamiento, pk=pk)

    posiciones = TipoPosicion.objects.filter(
        equipo_almacenamiento_fk=equipo
    ).order_by("fila", "columna")

    mapa = {}

    for posicion in posiciones:
        fila = posicion.fila
        columna = posicion.columna

        if fila not in mapa:
            mapa[fila] = {}

        almacenamiento = Almacenamiento.objects.filter(
            tipo_posicion_fk=posicion,
            fecha_liberacion__isnull=True
        ).first()

        mapa[fila][columna] = {
            "posicion": posicion,
            "almacenamiento": almacenamiento,
        }

    filas = sorted(mapa.keys(), key=lambda x: int(x) if str(x).isdigit() else x)

    columnas = set()
    for fila_data in mapa.values():
        columnas.update(fila_data.keys())

    columnas = sorted(columnas, key=lambda x: int(x) if str(x).isdigit() else x)

    return render(
        request,
        "centros/equipo_almacenamiento_mapa.html",
        {
            "equipo": equipo,
            "mapa": mapa,
            "filas": filas,
            "columnas": columnas,
        }
    )


# ─────────────────────────────────────────────────────────────────────────────
# PORTAL DE UNIDAD DE MEDICINA TRANSFUSIONAL (solo lectura, veedor)
# ─────────────────────────────────────────────────────────────────────────────

def portal_login(request):
    """
    Página de acceso al portal de Medicina Transfusional.
    Solo requiere nombre de usuario (sin contraseña).
    Redirige al portal si ya está autenticado y tiene unidad vinculada.
    """
    from django.contrib.auth import authenticate, login as auth_login

    # Si ya está logueado y tiene unidad, ir directo al portal
    if request.user.is_authenticated:
        try:
            _ = request.user.unidad_transfusional
            return redirect('centros:portal_transfusional')
        except Exception:
            pass

    error = None
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')
        if not username or not password:
            error = 'Ingrese usuario y contraseña.'
        else:
            user = authenticate(request, username=username, password=password)
            if user is not None:
                try:
                    _ = user.unidad_transfusional
                    auth_login(request, user)
                    return redirect('centros:portal_transfusional')
                except Exception:
                    error = 'Este usuario no tiene acceso al portal transfusional.'
            else:
                error = 'Usuario o contraseña incorrectos.'

    return render(request, 'centros/portal/portal_login.html', {'error': error})

def _get_unidad_o_403(request):
    """Devuelve la UnidadTransfusional vinculada al usuario o None si no existe."""
    try:
        return request.user.unidad_transfusional
    except UnidadTransfusional.RelatedObjectDoesNotExist:
        return None


@login_required
def portal_transfusional(request):
    unidad = _get_unidad_o_403(request)
    if unidad is None:
        return HttpResponseForbidden(
            "Su usuario no está vinculado a ninguna Unidad de Medicina Transfusional."
        )

    today = date.today()
    fi_str = request.GET.get('fi', (today - timedelta(days=30)).strftime('%Y-%m-%d'))
    ff_str = request.GET.get('ff', today.strftime('%Y-%m-%d'))
    try:
        fi = date.fromisoformat(fi_str)
        ff = date.fromisoformat(ff_str)
    except ValueError:
        fi = today - timedelta(days=30)
        ff = today

    from centros.services.portal_service import obtener_unidades_distribuidas, calcular_resumen
    unidades = obtener_unidades_distribuidas(unidad, fi, ff)
    resumen = calcular_resumen(unidades)

    return render(request, 'centros/portal/portal_transfusional.html', {
        'unidad': unidad,
        'unidades': unidades,
        'resumen': resumen,
        'fi': fi.strftime('%Y-%m-%d'),
        'ff': ff.strftime('%Y-%m-%d'),
        'fi_display': fi.strftime('%d/%m/%Y'),
        'ff_display': ff.strftime('%d/%m/%Y'),
    })


@login_required
def portal_transfusional_excel(request):
    unidad = _get_unidad_o_403(request)
    if unidad is None:
        return HttpResponseForbidden("Sin acceso.")

    today = date.today()
    fi_str = request.GET.get('fi', (today - timedelta(days=30)).strftime('%Y-%m-%d'))
    ff_str = request.GET.get('ff', today.strftime('%Y-%m-%d'))
    try:
        fi = date.fromisoformat(fi_str)
        ff = date.fromisoformat(ff_str)
    except ValueError:
        fi = today - timedelta(days=30)
        ff = today

    from centros.services.portal_service import obtener_unidades_distribuidas, exportar_excel
    unidades = obtener_unidades_distribuidas(unidad, fi, ff)
    buf = exportar_excel(unidad, fi, ff, unidades)

    nombre = f"Distribucion_{unidad.pk}_{fi.strftime('%Y%m%d')}_{ff.strftime('%Y%m%d')}.xlsx"
    response = HttpResponse(
        buf.getvalue(),
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
    )
    response['Content-Disposition'] = f'attachment; filename="{nombre}"'
    return response


# ─────────────────────────────────────────────────────────────────────────────
# GESTIÓN DE USUARIOS DEL PORTAL (desde el panel interno)
# ─────────────────────────────────────────────────────────────────────────────

@login_required
@requiere_permiso('centros:portal_usuarios_listar')
def portal_usuarios_listar(request):
    unidades = UnidadTransfusional.objects.select_related(
        'usuario_fk', 'tipo_unidad_transfusional_fk'
    ).order_by('descripcion')
    return render(request, 'centros/portal/portal_usuarios_list.html', {
        'unidades': unidades,
    })


@login_required
@requiere_permiso('centros:portal_usuarios_listar')
def portal_usuario_gestionar(request, pk):
    unidad = get_object_or_404(UnidadTransfusional, pk=pk)
    usuario_actual = unidad.usuario_fk

    if request.method == 'POST':
        accion = request.POST.get('accion')

        if accion == 'desvincular':
            unidad.usuario_fk = None
            unidad.save(update_fields=['usuario_fk'])
            messages.success(request, f'Usuario desvinculado de "{unidad}".')
            return redirect('centros:portal_usuarios_listar')

        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')
        password2 = request.POST.get('password2', '')

        if not username:
            messages.error(request, 'El nombre de usuario es obligatorio.')
        elif password and password != password2:
            messages.error(request, 'Las contraseñas no coinciden.')
        else:
            if usuario_actual:
                # Editar usuario existente
                if User.objects.exclude(pk=usuario_actual.pk).filter(username=username).exists():
                    messages.error(request, f'El usuario "{username}" ya existe en el sistema.')
                else:
                    usuario_actual.username = username
                    if password:
                        usuario_actual.set_password(password)
                    usuario_actual.save()
                    messages.success(request, f'Usuario actualizado correctamente.')
                    return redirect('centros:portal_usuarios_listar')
            else:
                # Crear nuevo usuario
                if not password:
                    messages.error(request, 'Debe ingresar una contraseña para el nuevo usuario.')
                elif User.objects.filter(username=username).exists():
                    messages.error(request, f'El usuario "{username}" ya existe en el sistema.')
                else:
                    nuevo_user = User.objects.create_user(
                        username=username, password=password,
                        is_active=True,
                    )
                    unidad.usuario_fk = nuevo_user
                    unidad.save(update_fields=['usuario_fk'])
                    messages.success(request, f'Usuario "{username}" creado y vinculado a "{unidad}".')
                    return redirect('centros:portal_usuarios_listar')

    return render(request, 'centros/portal/portal_usuario_form.html', {
        'unidad': unidad,
        'usuario_actual': usuario_actual,
    })
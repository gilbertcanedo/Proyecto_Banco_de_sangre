from django.contrib import messages
from django.contrib.auth.decorators import login_required
from panel.utils.permisos import requiere_permiso
from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse

from .forms import DonanteForm
from .models import Donante
from django.db.models import Q
from django.http import JsonResponse
from django.shortcuts import render, redirect, get_object_or_404
from donantes.services.donante_service import generar_codigo_donante

from .models import (
    EstadoCivil,
    LugarNacimiento,
    Ocupacion,
    GradoEducacion,
    ClubDonacion,
    DireccionVivienda,
)






@login_required
def generar_codigo_donante_ajax(request):
    try:
        codigo = generar_codigo_donante()

        return JsonResponse({
            "ok": True,
            "codigo": codigo
        })

    except Exception as e:
        return JsonResponse({
            "ok": False,
            "error": str(e)
        }, status=400)


@login_required
@requiere_permiso('donantes:donante_crear')
def donante_crear(request):
    from donantes.models import EstadoDonante
    from personal.models import PersonalResponsable

    personal_actual = PersonalResponsable.objects.filter(
        iniciales__iexact=request.user.username
    ).first()

    if request.method == 'POST':
        form = DonanteForm(request.POST)

        if form.is_valid():
            donante = form.save(commit=False)

            if personal_actual:
                donante.usuario_registro_fk = personal_actual

            donante.save()
            messages.success(request, "Donante registrado correctamente. Complete los datos de la donación.")
            return redirect(f"{reverse('procesos:donacion_crear')}?donante_id={donante.id}")
        else:
            messages.error(request, "Revise los datos del formulario.")

    else:
        inicial = {}

        estado_activo = EstadoDonante.objects.filter(
            nombre__iexact="ACTIVO"
        ).first()

        if estado_activo:
            inicial["estado_donante_fk"] = estado_activo

        if personal_actual:
            inicial["usuario_registro_fk"] = personal_actual

        form = DonanteForm(initial=inicial)

    return render(request, 'donantes/donante_form.html', {
        'form': form,
        'titulo': 'Registrar Donante',
        'boton': 'Registrar Donante'
    })


@login_required
@requiere_permiso('donantes:donante_listar')
def donante_listar(request):
    donantes = Donante.objects.select_related(
        'estado_donante_fk',
        'tipo_documento_fk',
        'usuario_registro_fk'
    ).order_by('-id')

    return render(request, 'donantes/donante_list.html', {
        'donantes': donantes
    })



@login_required
@requiere_permiso('donantes:donante_crear')
def donante_editar(request, donante_id):
    donante = get_object_or_404(Donante, id=donante_id)

    if request.method == 'POST':
        form = DonanteForm(request.POST, instance=donante)

        if form.is_valid():
            donante_editado = form.save(commit=False)

            # No permitimos cambiar el usuario original del registro
            donante_editado.usuario_registro_fk = donante.usuario_registro_fk

            donante_editado.save()

            messages.success(request, "Donante actualizado correctamente.")
            return redirect('donantes:donante_listar')
        else:
            messages.error(request, "Revise los datos del formulario.")

    else:
        form = DonanteForm(instance=donante)

    return render(request, 'donantes/donante_form.html', {
        'form': form,
        'titulo': 'Editar Donante',
        'boton': 'Actualizar Donante'
    })



@login_required
@requiere_permiso('donantes:donante_crear')
def donante_eliminar(request, donante_id):
    donante = get_object_or_404(Donante, id=donante_id)

    if request.method == 'POST':
        try:
            from procesos.models import Donacion

            if Donacion.objects.filter(donante_fk=donante).exists():
                messages.error(
                    request,
                    "No se puede eliminar este donante porque ya tiene donaciones registradas."
                )
                return redirect('donantes:donante_listar')

            donante.delete()
            messages.success(request, "Donante eliminado correctamente.")

        except Exception as e:
            messages.error(request, f"No se pudo eliminar el donante: {e}")

    return redirect('donantes:donante_listar')


@login_required
def buscar_donante_codigo_documento_ajax(request):
    termino = request.GET.get("term", "").strip()
    resultados = []

    if termino:
        donantes = Donante.objects.filter(
            Q(codigo_donante__istartswith=termino) |
            Q(numero_documento__istartswith=termino)
        ).select_related(
            "estado_donante_fk"
        ).order_by("id")[:10]

        for d in donantes:
            resultados.append(_formatear_donante_busqueda(d))

    return JsonResponse(resultados, safe=False)



@login_required
def buscar_donante_nombre_ajax(request):
    termino = request.GET.get("term", "").strip()
    resultados = []

    if termino:
        partes = termino.split()
        consulta = Q()

        for parte in partes:
            consulta &= (
                Q(nombre__istartswith=parte) |
                Q(apellido_paterno__istartswith=parte) |
                Q(apellido_materno__istartswith=parte)
            )

        donantes = Donante.objects.filter(
            consulta
        ).select_related(
            "estado_donante_fk"
        ).order_by("id")[:10]

        for d in donantes:
            resultados.append(_formatear_donante_busqueda(d))

    return JsonResponse(resultados, safe=False)

def _formatear_donante_busqueda(donante):
    from rechazos.models import RechazoDonante

    estado = donante.estado_donante_fk.nombre if donante.estado_donante_fk else ""

    puede_donar = estado == "ACTIVO"
    fecha_retorno = ""
    mensaje_bloqueo = ""

    if estado == "BLOQUEADO PERMANENTE":
        mensaje_bloqueo = "Donante bloqueado permanentemente. No puede realizar una nueva donación."

    elif estado == "INACTIVO TEMPORAL":
        rechazo = RechazoDonante.objects.filter(
            donante_fk=donante
        ).order_by("-id").first()

        if rechazo and rechazo.fecha_retorno:
            fecha_retorno = rechazo.fecha_retorno.strftime("%d/%m/%Y")
            mensaje_bloqueo = f"Donante inactivo temporalmente. Puede volver desde: {fecha_retorno}."
        else:
            mensaje_bloqueo = "Donante inactivo temporalmente. No tiene fecha de retorno registrada."

    return {
        "id": donante.id,
        "codigo": donante.codigo_donante or "",
        "documento": donante.numero_documento or "",
        "nombre": f"{donante.nombre or ''} {donante.apellido_paterno or ''} {donante.apellido_materno or ''}".strip(),
        "estado": estado,
        "puede_donar": puede_donar,
        "fecha_retorno": fecha_retorno,
        "mensaje_bloqueo": mensaje_bloqueo,
    }


@login_required
def crear_catalogo_donante_ajax(request):
    tipo = request.POST.get("tipo")
    caracteristica = request.POST.get("caracteristica", "").strip()
    descripcion = request.POST.get("descripcion", "").strip()

    modelos_permitidos = {
        "estado_civil": EstadoCivil,
        "lugar_nacimiento": LugarNacimiento,
        "ocupacion": Ocupacion,
        "grado_educacion": GradoEducacion,
        "club_donacion": ClubDonacion,
        "direccion_vivienda": DireccionVivienda,
    }

    modelo = modelos_permitidos.get(tipo)

    if not modelo:
        return JsonResponse({
            "ok": False,
            "error": "Catálogo no permitido."
        }, status=400)

    if not caracteristica:
        return JsonResponse({
            "ok": False,
            "error": "Debe ingresar una característica."
        }, status=400)

    objeto = modelo.objects.create(
        caracteristica=caracteristica,
        descripcion=descripcion
    )

    return JsonResponse({
        "ok": True,
        "id": objeto.id,
        "texto": str(objeto)
    })
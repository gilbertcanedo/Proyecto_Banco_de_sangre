# Create your views here
from datetime import timedelta

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone

from base.models import Etapa
from procesos.models import Donacion
from rechazos.models import PosibleRechazo, RechazoDonante, NivelRechazo
from procesos.services.rechazo_service import rechazar_donacion_desde_etapa
from django.http import JsonResponse
from rechazos.models import ClaseRechazo
from .forms import PosibleRechazoForm, RechazoDonanteForm



@login_required
def rechazo_donante_crear(request, donacion_id, etapa_id):
    donacion = get_object_or_404(
        Donacion.objects.select_related(
            "donante_fk",
            "etapa_fk",
            "estado_donacion_fk"
        ),
        id=donacion_id
    )
    clases_rechazo = ClaseRechazo.objects.all().order_by("nombre")
    etapa = get_object_or_404(Etapa, id=etapa_id)

    posibles_rechazos = PosibleRechazo.objects.filter(
        etapa_fk=etapa,
        activo=True
    ).select_related(
        "clase_rechazo_fk",
        "nivel_rechazo_fk",
        "etapa_fk"
    ).order_by("descripcion")

    niveles = NivelRechazo.objects.all().order_by("nombre")

    if request.method == "POST":
        posible_rechazo_id = request.POST.get("posible_rechazo_id")
        observacion = request.POST.get("observacion", "")
        caracteristica_personalizada = request.POST.get(
            "caracteristica_personalizada",
            ""
        )
        fecha_retorno_manual = request.POST.get("fecha_retorno_manual") or None

        if not posible_rechazo_id:
            messages.error(request, "Debe seleccionar un rechazo.")
        else:
            try:
                rechazar_donacion_desde_etapa(
                    donacion=donacion,
                    posible_rechazo_id=posible_rechazo_id,
                    observacion=observacion,
                    caracteristica_personalizada=caracteristica_personalizada,
                    fecha_retorno_manual=fecha_retorno_manual
                )

                messages.success(request, "Rechazo registrado correctamente.")

                return redirect(
                    "procesos:donacion_dashboard",
                    donacion_id=donacion.id
                )

            except Exception as e:
                messages.error(request, str(e))

    return render(
        request,
        "rechazos/rechazo_donante_form.html",
        {
            "donacion": donacion,
            "etapa": etapa,
            "posibles_rechazos": posibles_rechazos,
            "niveles": niveles,
            "clases_rechazo": clases_rechazo,
            "fecha_actual": timezone.now().date(),
        }
    )


@login_required
def rechazo_donante_listar(request):
    fecha_inicio = request.GET.get("fecha_inicio")
    fecha_fin = request.GET.get("fecha_fin")

    rechazos = RechazoDonante.objects.select_related(
        "donacion_fk",
        "donante_fk",
        "posible_rechazo_fk",
        "posible_rechazo_fk__etapa_fk",
        "posible_rechazo_fk__nivel_rechazo_fk",
        "posible_rechazo_fk__clase_rechazo_fk",
    ).order_by("-fecha_rechazo", "-id")

    if fecha_inicio:
        rechazos = rechazos.filter(fecha_rechazo__gte=fecha_inicio)

    if fecha_fin:
        rechazos = rechazos.filter(fecha_rechazo__lte=fecha_fin)

    return render(
        request,
        "rechazos/rechazo_donante_list.html",
        {
            "rechazos": rechazos,
            "fecha_inicio": fecha_inicio,
            "fecha_fin": fecha_fin,
        }
    )

@login_required
def posible_rechazo_crear_ajax(request, etapa_id):
    if request.method != "POST":
        return JsonResponse({
            "ok": False,
            "error": "Método no permitido."
        }, status=405)

    etapa = get_object_or_404(Etapa, id=etapa_id)

    descripcion = request.POST.get("descripcion", "").strip()
    caracteristica = request.POST.get("caracteristica", "").strip()
    tiempo_retorno_dias = request.POST.get("tiempo_retorno_dias") or None
    clase_rechazo_id = request.POST.get("clase_rechazo_id")
    nivel_rechazo_id = request.POST.get("nivel_rechazo_id")

    if not descripcion:
        return JsonResponse({
            "ok": False,
            "error": "Debe ingresar la descripción del rechazo."
        }, status=400)

    if not clase_rechazo_id:
        return JsonResponse({
            "ok": False,
            "error": "Debe seleccionar la clase de rechazo."
        }, status=400)

    if not nivel_rechazo_id:
        return JsonResponse({
            "ok": False,
            "error": "Debe seleccionar el nivel de rechazo."
        }, status=400)

    posible_rechazo = PosibleRechazo.objects.create(
        clase_rechazo_fk_id=clase_rechazo_id,
        descripcion=descripcion,
        caracteristica=caracteristica,
        tiempo_retorno_dias=tiempo_retorno_dias,
        etapa_fk=etapa,
        nivel_rechazo_fk_id=nivel_rechazo_id,
        activo=True
    )

    return JsonResponse({
        "ok": True,
        "id": posible_rechazo.id,
        "descripcion": posible_rechazo.descripcion,
        "caracteristica": posible_rechazo.caracteristica or "",
        "tiempo": posible_rechazo.tiempo_retorno_dias or "",
        "nivel_id": posible_rechazo.nivel_rechazo_fk_id,
        "nivel_nombre": str(posible_rechazo.nivel_rechazo_fk),
        "clase_nombre": str(posible_rechazo.clase_rechazo_fk),
    })


@login_required
def rechazo_donante_editar(request, pk):
    rechazo = get_object_or_404(
        RechazoDonante.objects.select_related(
            "donacion_fk",
            "donante_fk",
            "posible_rechazo_fk",
            "posible_rechazo_fk__etapa_fk",
            "posible_rechazo_fk__nivel_rechazo_fk",
        ),
        pk=pk
    )

    if request.method == "POST":
        form = RechazoDonanteForm(request.POST, instance=rechazo)

        if form.is_valid():
            form.save()
            messages.success(request, "Rechazo actualizado correctamente.")
            return redirect("rechazos:rechazo_donante_listar")
        else:
            messages.error(request, "Revise los datos del formulario.")

    else:
        form = RechazoDonanteForm(instance=rechazo)

    return render(
        request,
        "rechazos/rechazo_donante_edit.html",
        {
            "form": form,
            "rechazo": rechazo,
        }
    )


@login_required
def posible_rechazo_listar(request):
    posibles = PosibleRechazo.objects.select_related(
        "clase_rechazo_fk",
        "nivel_rechazo_fk",
        "etapa_fk"
    ).order_by(
        "etapa_fk__nombre",
        "descripcion"
    )

    return render(
        request,
        "rechazos/posible_rechazo_list.html",
        {
            "posibles": posibles
        }
    )


@login_required
def posible_rechazo_crear(request):
    if request.method == "POST":
        form = PosibleRechazoForm(request.POST)

        if form.is_valid():
            form.save()
            messages.success(request, "Posible rechazo creado correctamente.")
            return redirect("rechazos:posible_rechazo_listar")
        else:
            messages.error(request, "Revise los datos del formulario.")

    else:
        form = PosibleRechazoForm()

    return render(
        request,
        "rechazos/posible_rechazo_form.html",
        {
            "form": form,
            "titulo": "Nuevo Posible Rechazo",
            "boton": "Guardar"
        }
    )


@login_required
def posible_rechazo_editar(request, pk):
    posible = get_object_or_404(PosibleRechazo, pk=pk)

    if request.method == "POST":
        form = PosibleRechazoForm(request.POST, instance=posible)

        if form.is_valid():
            form.save()
            messages.success(request, "Posible rechazo actualizado correctamente.")
            return redirect("rechazos:posible_rechazo_listar")
        else:
            messages.error(request, "Revise los datos del formulario.")

    else:
        form = PosibleRechazoForm(instance=posible)

    return render(
        request,
        "rechazos/posible_rechazo_form.html",
        {
            "form": form,
            "titulo": "Editar Posible Rechazo",
            "boton": "Guardar Cambios"
        }
    )
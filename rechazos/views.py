# Create your views here
from datetime import timedelta

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from panel.utils.permisos import requiere_permiso
from django.core.exceptions import ValidationError
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone

from base.models import Etapa
from procesos.models import Donacion
from rechazos.models import (
    PosibleRechazo, RechazoDonante, NivelRechazo,
    MotivoBaja, BajaHemocomponente,
)
from procesos.services.rechazo_service import rechazar_donacion_desde_etapa
from django.http import JsonResponse
from rechazos.models import ClaseRechazo
from .forms import PosibleRechazoForm, RechazoDonanteForm, MotivoBajaForm, AnulacionBajaForm



@login_required
@requiere_permiso('rechazos:rechazo_donante_listar')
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
@requiere_permiso('rechazos:rechazo_donante_listar')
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
    tiempo_retorno_dias_raw = request.POST.get("tiempo_retorno_dias") or None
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

    try:
        clase_rechazo_id = int(clase_rechazo_id)
        nivel_rechazo_id = int(nivel_rechazo_id)
        tiempo_retorno_dias = int(tiempo_retorno_dias_raw) if tiempo_retorno_dias_raw else None
    except (TypeError, ValueError):
        return JsonResponse({
            "ok": False,
            "error": "Datos inválidos para clase, nivel o días de retorno."
        }, status=400)

    if not ClaseRechazo.objects.filter(id=clase_rechazo_id).exists():
        return JsonResponse({
            "ok": False,
            "error": "La clase de rechazo seleccionada no existe."
        }, status=400)

    if not NivelRechazo.objects.filter(id=nivel_rechazo_id).exists():
        return JsonResponse({
            "ok": False,
            "error": "El nivel de rechazo seleccionado no existe."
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
        "nivel_rechazo_id": posible_rechazo.nivel_rechazo_fk_id,
        "nivel_rechazo_nombre": str(posible_rechazo.nivel_rechazo_fk),
        "caracteristica": posible_rechazo.caracteristica or "",
        "tiempo_retorno_dias": posible_rechazo.tiempo_retorno_dias or "",
        "etapa_id": posible_rechazo.etapa_fk_id,
    })


@login_required
@requiere_permiso('rechazos:rechazo_donante_listar')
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
@requiere_permiso('rechazos:posible_rechazo_listar')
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
@requiere_permiso('rechazos:posible_rechazo_listar')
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
@requiere_permiso('rechazos:posible_rechazo_listar')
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


# ── Motivos de Baja ──────────────────────────────────────────────────────────

@login_required
@requiere_permiso('rechazos:motivo_baja_listar')
def motivo_baja_listar(request):
    motivos = MotivoBaja.objects.all().order_by("nombre")
    return render(request, "rechazos/motivo_baja_list.html", {"motivos": motivos})


@login_required
@requiere_permiso('rechazos:motivo_baja_listar')
def motivo_baja_crear(request):
    if request.method == "POST":
        form = MotivoBajaForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Motivo de baja creado correctamente.")
            return redirect("rechazos:motivo_baja_listar")
        messages.error(request, "Revise los datos del formulario.")
    else:
        form = MotivoBajaForm()
    return render(request, "rechazos/motivo_baja_form.html", {
        "form": form, "titulo": "Nuevo Motivo de Baja", "boton": "Guardar"
    })


@login_required
@requiere_permiso('rechazos:motivo_baja_listar')
def motivo_baja_editar(request, pk):
    motivo = get_object_or_404(MotivoBaja, pk=pk)
    if request.method == "POST":
        form = MotivoBajaForm(request.POST, instance=motivo)
        if form.is_valid():
            form.save()
            messages.success(request, "Motivo de baja actualizado correctamente.")
            return redirect("rechazos:motivo_baja_listar")
        messages.error(request, "Revise los datos del formulario.")
    else:
        form = MotivoBajaForm(instance=motivo)
    return render(request, "rechazos/motivo_baja_form.html", {
        "form": form, "titulo": "Editar Motivo de Baja", "boton": "Guardar Cambios"
    })


# ── Baja de Hemocomponentes ──────────────────────────────────────────────────

@login_required
@requiere_permiso('rechazos:baja_panel')
def baja_panel(request):
    motivos = MotivoBaja.objects.all().order_by("nombre")
    codigo_inicial = request.GET.get("codigo", "")
    return render(request, "rechazos/baja_panel.html", {
        "motivos": motivos,
        "codigo_inicial": codigo_inicial,
    })


@login_required
def baja_buscar_codigo_ajax(request):
    if request.headers.get("X-Requested-With") != "XMLHttpRequest":
        return JsonResponse({"ok": False, "error": "Petición no válida."}, status=400)

    from rechazos.services.baja_hemocomponente_service import buscar_unidad_por_codigo_baja

    codigo = request.GET.get("codigo", "").strip()

    try:
        tipo, objeto, inv = buscar_unidad_por_codigo_baja(codigo)
    except (ValueError, ValidationError) as e:
        return JsonResponse({"ok": False, "error": str(e)})

    if not inv:
        return JsonResponse({"ok": False, "error": "La unidad no tiene registro en inventario."})

    estado_nombre = inv.estado_inventario_fk.nombre_estado
    estados_bloqueantes = {"DISTRIBUIDO", "ENTREGADO A PACIENTE", "DADO DE BAJA", "RECHAZADO"}
    if estado_nombre in estados_bloqueantes:
        return JsonResponse({
            "ok": False,
            "error": f"La unidad ya no está disponible (estado: {estado_nombre})."
        })

    if tipo == "bolsa_hija":
        hemoc = str(objeto.tipo_hemocomponente_fk)
        grupo = str(objeto.id_grupo_sanguineo) if objeto.id_grupo_sanguineo else "-"
        volumen = str(objeto.volumen_fk)
        vencimiento = str(objeto.fecha_vencimiento)
    else:
        hemoc = str(objeto.tipo_hemocomponente)
        grupo = str(objeto.id_grupo_sanguineo) if objeto.id_grupo_sanguineo else "-"
        volumen = str(objeto.volumen)
        vencimiento = str(objeto.fecha_vencimiento)

    return JsonResponse({
        "ok": True,
        "tipo": tipo,
        "codigo": codigo,
        "hemocomponente": hemoc,
        "grupo": grupo,
        "volumen": volumen,
        "vencimiento": vencimiento,
        "estado": estado_nombre,
    })


@login_required
@requiere_permiso('rechazos:baja_panel')
def baja_registrar(request):
    if request.method != "POST":
        return redirect("rechazos:baja_panel")

    from rechazos.services.baja_hemocomponente_service import (
        buscar_unidad_por_codigo_baja, dar_de_baja_unidad
    )

    codigo = request.POST.get("codigo", "").strip()
    motivo_baja_id = request.POST.get("motivo_baja_id")
    observacion = request.POST.get("observacion", "").strip()

    if not codigo or not motivo_baja_id:
        messages.error(request, "Debe escanear una unidad y seleccionar el motivo de baja.")
        return redirect("rechazos:baja_panel")

    try:
        motivo_baja = MotivoBaja.objects.get(pk=motivo_baja_id)
    except MotivoBaja.DoesNotExist:
        messages.error(request, "Motivo de baja no válido.")
        return redirect("rechazos:baja_panel")

    try:
        tipo, objeto, _ = buscar_unidad_por_codigo_baja(codigo)
        dar_de_baja_unidad(
            tipo=tipo,
            objeto=objeto,
            motivo_baja=motivo_baja,
            observacion=observacion or None,
        )
        messages.success(request, f"Unidad {codigo} dada de baja correctamente.")
    except (ValueError, ValidationError) as e:
        messages.error(request, str(e))

    return redirect("rechazos:baja_panel")


@login_required
@requiere_permiso('rechazos:baja_listar')
def baja_listar(request):
    fecha_inicio = request.GET.get("fecha_inicio")
    fecha_fin = request.GET.get("fecha_fin")

    qs = BajaHemocomponente.objects.select_related(
        "motivo_baja_fk",
        "bolsa_hija_fk__tipo_hemocomponente_fk",
        "bolsa_hija_fk__id_grupo_sanguineo",
        "inventario_pediatrico_fk__tipo_hemocomponente",
        "inventario_pediatrico_fk__id_grupo_sanguineo",
        "inventario_lavado_fk__tipo_hemocomponente",
        "inventario_lavado_fk__id_grupo_sanguineo",
        "inventario_str_fk__tipo_hemocomponente",
        "inventario_str_fk__id_grupo_sanguineo",
    ).prefetch_related("anulaciones").order_by("-fecha_baja")

    if fecha_inicio:
        qs = qs.filter(fecha_baja__date__gte=fecha_inicio)
    if fecha_fin:
        qs = qs.filter(fecha_baja__date__lte=fecha_fin)

    return render(request, "rechazos/baja_list.html", {
        "bajas": qs,
        "fecha_inicio": fecha_inicio or "",
        "fecha_fin": fecha_fin or "",
    })


@login_required
@requiere_permiso('rechazos:baja_listar')
def baja_anular(request, baja_id):
    if request.method != "POST":
        return redirect("rechazos:baja_listar")

    from rechazos.services.baja_hemocomponente_service import anular_baja

    baja = get_object_or_404(BajaHemocomponente, pk=baja_id)
    form = AnulacionBajaForm(request.POST)

    if not form.is_valid():
        messages.error(request, "Debe indicar el motivo de anulación.")
        return redirect("rechazos:baja_listar")

    try:
        anular_baja(
            baja=baja,
            motivo_anulacion=form.cleaned_data["motivo_anulacion"],
        )
        messages.success(
            request,
            f"Baja anulada. La unidad fue devuelta a EN ALMACEN. "
            f"Requiere nueva ubicación física."
        )
    except (ValueError, ValidationError) as e:
        messages.error(request, str(e))

    return redirect("rechazos:baja_listar")
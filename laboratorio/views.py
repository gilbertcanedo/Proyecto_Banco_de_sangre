# Create your views here.
from django.contrib.auth.decorators import login_required
from panel.utils.permisos import requiere_permiso
from django.http import JsonResponse
from django.shortcuts import render, redirect
from django.contrib import messages
from django.urls import reverse
from django.db import transaction
from procesos.models import DonacionEtapaControl
from produccion.models import CodigoBarraPadre
from laboratorio.models import LaboratorioInmunohematologia
from django.shortcuts import get_object_or_404
from laboratorio.models import (
    LaboratorioInmunohematologia,
    LaboratorioInmunohematologiaDetalle1,
    LaboratorioInmunohematologiaDetalle2,
    LaboratorioInmunoserologia,
    LaboratorioInmunoserologiaDetalle,
    TamizajeSerologico,
    RectificarGrupoSanguineo,
)
from .forms import LaboratorioInmunohematologiaForm, LaboratorioInmunohematologiaEditarForm,LaboratorioInmunohematologiaDetalle2Form,LaboratorioInmunohematologiaDetalle1Form
from .forms import LaboratorioInmunoserologiaForm, LaboratorioInmunoserologiaEditarForm
from .forms import TamizajeSerologicoForm, TamizajeSerologicoEditarForm
from .forms import RectificarGrupoSanguineoEditarForm

LIMITES_PENDIENTES = (10, 30, 100)


def _obtener_limite_pendientes(request):
    try:
        limite = int(request.GET.get("limite", 30))
    except (TypeError, ValueError):
        limite = 30

    if limite not in LIMITES_PENDIENTES:
        limite = 30

    return limite


@login_required
@requiere_permiso('laboratorio:inmunohematologia_panel')
def inmunohematologia_panel(request):
    nombre_etapa = "LABORATORIO INMUNOHEMATOLOGIA"
    limite = _obtener_limite_pendientes(request)

    pendientes = DonacionEtapaControl.objects.filter(
        etapa_fk__nombre=nombre_etapa,
        estado="HABILITADA"
    ).filter(
        # Excluir donaciones que ya tienen registro de Inmunohematología creado
        # pero cuya etapa aún no avanzó a COMPLETADA (estado intermedio entre
        # inmunohematologia_crear e inmunohematologia_finalizar).
        donacion_fk__laboratorioinmunohematologia__isnull=True
    ).select_related(
        "donacion_fk",
        "donacion_fk__donante_fk",
        "donacion_fk__etapa_fk",
        "donacion_fk__estado_donacion_fk",
        "etapa_fk"
    ).prefetch_related(
        "donacion_fk__codigobarrapadre_set"
    ).order_by("-id")[:limite]

    return render(
        request,
        "laboratorio/inmunohematologia_panel.html",
        {
            "pendientes": pendientes,
            "nombre_etapa": nombre_etapa,
            "limite": limite,
            "limites_pendientes": LIMITES_PENDIENTES,
        }
    )


@login_required
def inmunohematologia_buscar_codigo(request):
    codigo = request.GET.get("codigo", "").strip()
    nombre_etapa = "LABORATORIO INMUNOHEMATOLOGIA"

    if not codigo:
        return JsonResponse({
            "ok": False,
            "error": "Debe ingresar o escanear un código de barra."
        }, status=400)

    codigo_padre = CodigoBarraPadre.objects.filter(
        codigo=codigo
    ).select_related(
        "donacion_fk",
        "donacion_fk__donante_fk",
        "donacion_fk__etapa_fk",
        "donacion_fk__estado_donacion_fk"
    ).first()

    if not codigo_padre:
        return JsonResponse({
            "ok": False,
            "error": "El código de barra no es válido. No pertenece a ninguna donación registrada."
        }, status=404)

    donacion = codigo_padre.donacion_fk

    if LaboratorioInmunohematologia.objects.filter(donacion_fk=donacion).exists():
        return JsonResponse({
            "ok": False,
            "error": "Esta donación ya tiene Laboratorio de Inmunohematología registrado.",
            "donacion_id": donacion.id,
            "etapa_actual": donacion.etapa_fk.nombre if donacion.etapa_fk else ""
        }, status=400)

    control = DonacionEtapaControl.objects.filter(
        donacion_fk=donacion,
        etapa_fk__nombre=nombre_etapa
    ).first()

    if not control or control.estado != "HABILITADA":
        etapa_actual = donacion.etapa_fk.nombre if donacion.etapa_fk else "SIN ETAPA"

        return JsonResponse({
            "ok": False,
            "error": f"Este código no está habilitado para {nombre_etapa}. Actualmente se encuentra en: {etapa_actual}.",
            "donacion_id": donacion.id,
            "etapa_actual": etapa_actual
        }, status=400)

    return JsonResponse({
        "ok": True,
        "redirect_url": f"/laboratorio/inmunohematologia/{donacion.id}/registro/",
        "donacion_id": donacion.id,
        "codigo": codigo_padre.codigo
    })


@login_required
@requiere_permiso('laboratorio:inmunohematologia_panel')
def inmunohematologia_crear(request, donacion_id):
    from procesos.models import Donacion, TamizajePreLaboratorio
    from procesos.models import Extraccion
    from laboratorio.forms import LaboratorioInmunohematologiaForm
    from laboratorio.services.laboratorio_service import (
        rectificar_grupo_sanguineo_si_corresponde
    )

    donacion = get_object_or_404(
        Donacion.objects.select_related(
            "donante_fk",
            "etapa_fk",
            "estado_donacion_fk",
            "centro_donacion_fk"
        ),
        id=donacion_id
    )

    nombre_etapa = "LABORATORIO INMUNOHEMATOLOGIA"

    control = DonacionEtapaControl.objects.filter(
        donacion_fk=donacion,
        etapa_fk__nombre=nombre_etapa
    ).first()

    if not control or control.estado != "HABILITADA":
        messages.error(
            request,
            f"La donación no está habilitada para {nombre_etapa}. Etapa actual: {donacion.etapa_fk}."
        )
        return redirect("laboratorio:inmunohematologia_panel")

    laboratorio_existente = LaboratorioInmunohematologia.objects.filter(
        donacion_fk=donacion
    ).first()

    if laboratorio_existente:
        messages.info(
            request,
            "Esta donación ya tiene Inmunohematología registrada."
        )
        return redirect("laboratorio:inmunohematologia_panel")

    tamizaje_pre = TamizajePreLaboratorio.objects.filter(
        donacion_fk=donacion
    ).select_related("grupo_sanguineo_fk").first()

    extraccion = Extraccion.objects.filter(
        donacion_fk=donacion
    ).first()

    if request.method == "POST":
        form = LaboratorioInmunohematologiaForm(request.POST)

        if form.is_valid():
            try:
                laboratorio = form.save(commit=False)
                laboratorio.donacion_fk = donacion
                laboratorio.save()

                rectificar_grupo_sanguineo_si_corresponde(
                    donacion=donacion,
                    laboratorio_inmunohematologia=laboratorio
                )

                from procesos.services.flujo_donacion import guardar_inmunohematologia
                guardar_inmunohematologia(donacion)

                messages.success(
                    request,
                    "Laboratorio de Inmunohematología registrado correctamente."
                )

                return redirect('procesos:donacion_dashboard', donacion_id=donacion.id)

            except Exception as e:
                messages.error(request, str(e))
        else:
            messages.error(request, "Revise los datos del formulario.")

    else:
        form = LaboratorioInmunohematologiaForm()

    return render(
        request,
        "laboratorio/inmunohematologia_form.html",
        {
            "form": form,
            "donacion": donacion,
            "tamizaje_pre": tamizaje_pre,
            "extraccion": extraccion,
            "nombre_etapa": nombre_etapa,
        }
    )


@login_required
@requiere_permiso('laboratorio:inmunohematologia_panel')
def inmunohematologia_editar_detalles(request, laboratorio_id):
    from laboratorio.forms import (
        LaboratorioInmunohematologiaDetalle1Form,
        LaboratorioInmunohematologiaDetalle2Form
    )

    laboratorio = get_object_or_404(
        LaboratorioInmunohematologia.objects.select_related(
            "donacion_fk",
            "donacion_fk__donante_fk",
            "donacion_fk__etapa_fk",
            "donacion_fk__estado_donacion_fk",
            "donacion_fk__centro_donacion_fk",
            "grupo_sanguineo_fk",
        ),
        id=laboratorio_id
    )

    donacion = laboratorio.donacion_fk

    modo_edicion = request.GET.get("modo") == "editar"

    detalle1_form = LaboratorioInmunohematologiaDetalle1Form()
    detalle2_form = LaboratorioInmunohematologiaDetalle2Form()

    detalles1 = LaboratorioInmunohematologiaDetalle1.objects.filter(
        laboratorio_inmunohematologia_fk=laboratorio
    ).select_related(
        "pruebas_laboratorio_fk",
        "reactivo_fk",
        "subgrupo_sanguineo_fk"
    ).order_by("id")

    detalles2 = LaboratorioInmunohematologiaDetalle2.objects.filter(
        laboratorio_inmunohematologia_fk=laboratorio
    ).select_related(
        "pruebas_laboratorio_fk",
        "reactivo_fk",
        "anticuerpos_irregulares_fk"
    ).order_by("id")

    return render(
        request,
        "laboratorio/inmunohematologia_detalles.html",
        {
            "laboratorio": laboratorio,
            "donacion": donacion,
            "detalle1_form": detalle1_form,
            "detalle2_form": detalle2_form,
            "detalles1": detalles1,
            "detalles2": detalles2,
            "modo_edicion": modo_edicion,
            "mostrar_finalizar": not modo_edicion,
        }
    )

@login_required
@requiere_permiso('laboratorio:inmunohematologia_panel')
def inmunohematologia_detalle1_guardar_ajax(request, laboratorio_id):
    if request.method != "POST":
        return JsonResponse({"ok": False, "error": "Método no permitido."}, status=405)

    from laboratorio.forms import LaboratorioInmunohematologiaDetalle1Form

    laboratorio = get_object_or_404(LaboratorioInmunohematologia, id=laboratorio_id)
    form = LaboratorioInmunohematologiaDetalle1Form(request.POST)

    if form.is_valid():
        detalle = form.save(commit=False)
        detalle.laboratorio_inmunohematologia_fk = laboratorio
        detalle.save()

        return JsonResponse({
            "ok": True,
            "id": detalle.id,
            "prueba": str(detalle.pruebas_laboratorio_fk or ""),
            "reactivo": str(detalle.reactivo_fk or ""),
            "subgrupo": str(detalle.subgrupo_sanguineo_fk or ""),
            "indicaciones": detalle.indicaciones or "",
        })

    return JsonResponse({
        "ok": False,
        "error": "Revise los datos del formulario.",
        "errors": form.errors
    }, status=400)


@login_required
@requiere_permiso('laboratorio:inmunohematologia_panel')
def inmunohematologia_detalle1_eliminar_ajax(request, detalle_id):
    if request.method != "POST":
        return JsonResponse({"ok": False, "error": "Método no permitido."}, status=405)

    detalle = get_object_or_404(LaboratorioInmunohematologiaDetalle1, id=detalle_id)
    detalle.delete()

    return JsonResponse({"ok": True})


@login_required
@requiere_permiso('laboratorio:inmunohematologia_panel')
def inmunohematologia_detalle2_guardar_ajax(request, laboratorio_id):
    if request.method != "POST":
        return JsonResponse({"ok": False, "error": "Método no permitido."}, status=405)

    from laboratorio.forms import LaboratorioInmunohematologiaDetalle2Form

    laboratorio = get_object_or_404(LaboratorioInmunohematologia, id=laboratorio_id)
    form = LaboratorioInmunohematologiaDetalle2Form(request.POST)

    if form.is_valid():
        detalle = form.save(commit=False)
        detalle.laboratorio_inmunohematologia_fk = laboratorio
        detalle.save()

        return JsonResponse({
            "ok": True,
            "id": detalle.id,
            "prueba": str(detalle.pruebas_laboratorio_fk or ""),
            "reactivo": str(detalle.reactivo_fk or ""),
            "anticuerpo": str(detalle.anticuerpos_irregulares_fk or ""),
            "indicaciones": detalle.indicaciones or "",
        })

    return JsonResponse({
        "ok": False,
        "error": "Revise los datos del formulario.",
        "errors": form.errors
    }, status=400)


@login_required
@requiere_permiso('laboratorio:inmunohematologia_panel')
def inmunohematologia_detalle2_eliminar_ajax(request, detalle_id):
    if request.method != "POST":
        return JsonResponse({"ok": False, "error": "Método no permitido."}, status=405)

    detalle = get_object_or_404(LaboratorioInmunohematologiaDetalle2, id=detalle_id)
    detalle.delete()

    return JsonResponse({"ok": True})


@login_required
@requiere_permiso('laboratorio:inmunohematologia_panel')
def inmunohematologia_finalizar(request, laboratorio_id):
    if request.method != "POST":
        return JsonResponse({
            "ok": False,
            "error": "Método no permitido."
        }, status=405)

    laboratorio = get_object_or_404(
        LaboratorioInmunohematologia.objects.select_related(
            "donacion_fk"
        ),
        id=laboratorio_id
    )

    donacion = laboratorio.donacion_fk

    try:
        from procesos.services.flujo_donacion import guardar_inmunohematologia

        guardar_inmunohematologia(donacion)

    except Exception as e:
        from procesos.models import DonacionEtapaControl
        ctrl = DonacionEtapaControl.objects.filter(
            donacion_fk=donacion,
            etapa_fk__nombre="LABORATORIO INMUNOHEMATOLOGIA"
        ).first()
        if ctrl and ctrl.estado == "COMPLETADA":
            return JsonResponse({
                "ok": True,
                "redirect_url": f"/procesos/donaciones/{donacion.id}/dashboard/"
            })
        return JsonResponse({
            "ok": False,
            "error": str(e)
        }, status=400)

    return JsonResponse({
        "ok": True,
        "redirect_url": f"/procesos/donaciones/{donacion.id}/dashboard/"
    })


@login_required
@requiere_permiso('laboratorio:inmunohematologia_listar')
def inmunohematologia_listar(request):
    fecha_inicio = request.GET.get("fecha_inicio")
    fecha_fin = request.GET.get("fecha_fin")

    registros = LaboratorioInmunohematologia.objects.select_related(
        "donacion_fk",
        "donacion_fk__donante_fk",
        "grupo_sanguineo_fk",
    ).prefetch_related(
        "laboratorioinmunohematologiadetalle1_set",
        "laboratorioinmunohematologiadetalle2_set",
    ).order_by("-id")

    if fecha_inicio:
        registros = registros.filter(fecha_registro__gte=fecha_inicio)

    if fecha_fin:
        registros = registros.filter(fecha_registro__lte=fecha_fin)

    return render(
        request,
        "laboratorio/inmunohematologia_list.html",
        {
            "registros": registros,
            "fecha_inicio": fecha_inicio,
            "fecha_fin": fecha_fin,
        }
    )


@login_required
@requiere_permiso('laboratorio:inmunohematologia_panel')
def inmunohematologia_editar(request, laboratorio_id):
    laboratorio = get_object_or_404(
        LaboratorioInmunohematologia.objects.select_related(
            "donacion_fk",
            "donacion_fk__donante_fk",
            "grupo_sanguineo_fk",
        ),
        id=laboratorio_id
    )

    donacion = laboratorio.donacion_fk

    if request.method == "POST":
        form = LaboratorioInmunohematologiaEditarForm(
            request.POST,
            instance=laboratorio
        )

        if form.is_valid():
            cd = form.cleaned_data

            LaboratorioInmunohematologia.objects.filter(
                id=laboratorio.id
            ).update(
                fecha_registro=cd.get("fecha_registro"),
                grupo_abo_directo_fk=cd.get("grupo_abo_directo_fk"),
                factor_rh_directo_fk=cd.get("factor_rh_directo_fk"),
                resultado_dl_directo_fk=cd.get("resultado_dl_directo_fk"),
                grupo_abo_indirecto_fk=cd.get("grupo_abo_indirecto_fk"),
                factor_rh_indirecto_fk=cd.get("factor_rh_indirecto_fk"),
                resultado_dl_indirecto_fk=cd.get("resultado_dl_indirecto_fk"),
                grupo_sanguineo_fk=cd.get("grupo_sanguineo_fk"),
                verificacion_por_tamizaje=cd.get("verificacion_por_tamizaje"),
                numero_muestra=cd.get("numero_muestra"),
            )

            messages.success(
                request,
                "Datos de grupo sanguíneo modificados correctamente."
            )

            url = reverse(
                "laboratorio:inmunohematologia_editar_detalles",
                kwargs={"laboratorio_id": laboratorio.id}
            )

            return redirect(f"{url}?modo=editar")

        else:
            messages.error(request, "Revise los datos del formulario.")

    else:
        form = LaboratorioInmunohematologiaEditarForm(instance=laboratorio)

    return render(
        request,
        "laboratorio/inmunohematologia_form.html",
        {
            "form": form,
            "donacion": donacion,
            "laboratorio": laboratorio,
            "modo_edicion": True,
        }
    )

@login_required
@requiere_permiso('laboratorio:inmunohematologia_panel')
def inmunohematologia_detalle1_editar(request, detalle_id):
    detalle = get_object_or_404(
        LaboratorioInmunohematologiaDetalle1.objects.select_related(
            "laboratorio_inmunohematologia_fk",
            "laboratorio_inmunohematologia_fk__donacion_fk"
        ),
        id=detalle_id
    )

    laboratorio = detalle.laboratorio_inmunohematologia_fk
    

    if request.method == "POST":
        form = LaboratorioInmunohematologiaDetalle1Form(
            request.POST,
            instance=detalle
        )

        if form.is_valid():
            form.save()
            messages.success(request, "Fenotipaje/Subgrupo actualizado correctamente.")
            url = reverse(
                "laboratorio:inmunohematologia_editar_detalles",
                kwargs={"laboratorio_id": laboratorio.id}
            )

            return redirect(f"{url}?modo=editar")
        else:
            messages.error(request, "Revise los datos del formulario.")

    else:
        form = LaboratorioInmunohematologiaDetalle1Form(instance=detalle)

    return render(
        request,
        "laboratorio/inmunohematologia_detalle_edit.html",
        {
            "form": form,
            "laboratorio": laboratorio,
            "laboratorio_id": laboratorio.id,
            "donacion": laboratorio.donacion_fk,
            "titulo": "Editar Fenotipaje / Subgrupo",
            "volver_url": "laboratorio:inmunohematologia_editar_detalles",
        }
    )


@login_required
@requiere_permiso('laboratorio:inmunohematologia_panel')
def inmunohematologia_detalle2_editar(request, detalle_id):
    detalle = get_object_or_404(
        LaboratorioInmunohematologiaDetalle2.objects.select_related(
            "laboratorio_inmunohematologia_fk",
            "laboratorio_inmunohematologia_fk__donacion_fk"
        ),
        id=detalle_id
    )

    laboratorio = detalle.laboratorio_inmunohematologia_fk

    if request.method == "POST":
        form = LaboratorioInmunohematologiaDetalle2Form(
            request.POST,
            instance=detalle
        )

        if form.is_valid():
            form.save()
            messages.success(request, "Anticuerpo irregular actualizado correctamente.")
            url = reverse(
                "laboratorio:inmunohematologia_editar_detalles",
                kwargs={"laboratorio_id": laboratorio.id}
            )

            return redirect(f"{url}?modo=editar")
        else:
            messages.error(request, "Revise los datos del formulario.")

    else:
        form = LaboratorioInmunohematologiaDetalle2Form(instance=detalle)

    return render(
        request,
        "laboratorio/inmunohematologia_detalle_edit.html",
        {
            "form": form,
            "laboratorio": laboratorio,
            "laboratorio_id": laboratorio.id,
            "donacion": laboratorio.donacion_fk,
            "titulo": "Editar Anticuerpo Irregular",
            "volver_url": "laboratorio:inmunohematologia_editar_detalles",
        }
    )


# ---------------------------------------------------------------------------
# LABORATORIO INMUNOSEROLOGIA
# ---------------------------------------------------------------------------

def _parsear_detalles_inmunoserologia(request, patologias):
    """
    Lee del POST los datos de cada fila de patología que el usuario dejó en
    la tabla. Si una fila fue "retirada" en el navegador, sus campos no
    llegan en el POST y por lo tanto se omite (no se crea/actualiza detalle
    para esa patología).
    """
    detalles = []

    for patologia in patologias:
        campo_cantidad = f"cantidad_muestras_{patologia.id}"

        if campo_cantidad not in request.POST:
            continue

        cantidad_raw = request.POST.get(campo_cantidad, "").strip()

        detalles.append({
            "patologia_id": patologia.id,
            "cantidad_muestras": int(cantidad_raw) if cantidad_raw.isdigit() else None,
            # resultado_final/resultado_referencia ahora se eligen con radio
            # buttons "No" (negativo, valor por defecto) / "Sí" (positivo).
            "resultado_final": request.POST.get(f"resultado_final_{patologia.id}") == "positivo",
            "enviado_referencia": request.POST.get(f"enviado_referencia_{patologia.id}") == "on",
            "resultado_referencia": request.POST.get(f"resultado_referencia_{patologia.id}") == "positivo",
        })

    return detalles


@login_required
@requiere_permiso('laboratorio:inmunoserologia_panel')
def inmunoserologia_panel(request):
    nombre_etapa = "LABORATORIO INMUNOSEROLOGIA"
    limite = _obtener_limite_pendientes(request)

    pendientes = DonacionEtapaControl.objects.filter(
        etapa_fk__nombre=nombre_etapa,
        estado="HABILITADA"
    ).filter(
        # El registro de Inmunoserología se hace en un solo paso (no tiene
        # un botón "Finalizar" separado como Inmunohematología), por lo que
        # la etapa se queda en HABILITADA aunque ya exista el registro. Sin
        # este filtro, donaciones ya registradas seguirían apareciendo aquí.
        donacion_fk__laboratorioinmunoserologia__isnull=True
    ).select_related(
        "donacion_fk",
        "donacion_fk__donante_fk",
        "donacion_fk__etapa_fk",
        "donacion_fk__estado_donacion_fk",
        "etapa_fk"
    ).prefetch_related(
        "donacion_fk__codigobarrapadre_set"
    ).order_by("-id")[:limite]

    return render(
        request,
        "laboratorio/inmunoserologia_panel.html",
        {
            "pendientes": pendientes,
            "nombre_etapa": nombre_etapa,
            "limite": limite,
            "limites_pendientes": LIMITES_PENDIENTES,
        }
    )


@login_required
def inmunoserologia_buscar_codigo(request):
    codigo = request.GET.get("codigo", "").strip()
    nombre_etapa = "LABORATORIO INMUNOSEROLOGIA"

    if not codigo:
        return JsonResponse({
            "ok": False,
            "error": "Debe ingresar o escanear un código de barra."
        }, status=400)

    codigo_padre = CodigoBarraPadre.objects.filter(
        codigo=codigo
    ).select_related(
        "donacion_fk",
        "donacion_fk__donante_fk",
        "donacion_fk__etapa_fk",
        "donacion_fk__estado_donacion_fk"
    ).first()

    if not codigo_padre:
        return JsonResponse({
            "ok": False,
            "error": "El código de barra no es válido. No pertenece a ninguna donación registrada."
        }, status=404)

    donacion = codigo_padre.donacion_fk

    if LaboratorioInmunoserologia.objects.filter(donacion_fk=donacion).exists():
        return JsonResponse({
            "ok": False,
            "error": "Esta donación ya tiene Laboratorio de Inmunoserología registrado.",
            "donacion_id": donacion.id,
            "etapa_actual": donacion.etapa_fk.nombre if donacion.etapa_fk else ""
        }, status=400)

    control = DonacionEtapaControl.objects.filter(
        donacion_fk=donacion,
        etapa_fk__nombre=nombre_etapa
    ).first()

    if not control or control.estado != "HABILITADA":
        etapa_actual = donacion.etapa_fk.nombre if donacion.etapa_fk else "SIN ETAPA"

        return JsonResponse({
            "ok": False,
            "error": f"Este código no está habilitado para {nombre_etapa}. Actualmente se encuentra en: {etapa_actual}.",
            "donacion_id": donacion.id,
            "etapa_actual": etapa_actual
        }, status=400)

    return JsonResponse({
        "ok": True,
        "redirect_url": f"/laboratorio/inmunoserologia/{donacion.id}/registro/",
        "donacion_id": donacion.id,
        "codigo": codigo_padre.codigo
    })


@login_required
@requiere_permiso('laboratorio:inmunoserologia_panel')
def inmunoserologia_crear(request, donacion_id):
    from procesos.models import Donacion, TamizajePreLaboratorio, Extraccion
    from base.models import Patologia
    from laboratorio.services.laboratorio_service import crear_inmunoserologia_con_detalles

    donacion = get_object_or_404(
        Donacion.objects.select_related(
            "donante_fk",
            "etapa_fk",
            "estado_donacion_fk",
            "centro_donacion_fk"
        ),
        id=donacion_id
    )

    nombre_etapa = "LABORATORIO INMUNOSEROLOGIA"

    control = DonacionEtapaControl.objects.filter(
        donacion_fk=donacion,
        etapa_fk__nombre=nombre_etapa
    ).first()

    if not control or control.estado != "HABILITADA":
        messages.error(
            request,
            f"La donación no está habilitada para {nombre_etapa}. Etapa actual: {donacion.etapa_fk}."
        )
        return redirect("laboratorio:inmunoserologia_panel")

    if LaboratorioInmunoserologia.objects.filter(donacion_fk=donacion).exists():
        messages.info(
            request,
            "Esta donación ya tiene Inmunoserología registrada."
        )
        return redirect("laboratorio:inmunoserologia_panel")

    tamizaje_pre = TamizajePreLaboratorio.objects.filter(
        donacion_fk=donacion
    ).select_related("grupo_sanguineo_fk").first()

    extraccion = Extraccion.objects.filter(
        donacion_fk=donacion
    ).first()

    patologias = Patologia.objects.all().order_by("sigla", "descripcion")

    filas_patologias = [
        {"patologia": patologia, "detalle": None}
        for patologia in patologias
    ]

    if request.method == "POST":
        form = LaboratorioInmunoserologiaForm(request.POST)

        if form.is_valid():
            try:
                detalles = _parsear_detalles_inmunoserologia(request, patologias)

                crear_inmunoserologia_con_detalles(
                    donacion=donacion,
                    fecha_registro=form.cleaned_data["fecha_registro"],
                    detalles=detalles,
                )

                messages.success(
                    request,
                    "Laboratorio de Inmunoserología registrado correctamente."
                )

                return redirect('procesos:donacion_dashboard', donacion_id=donacion.id)

            except Exception as e:
                messages.error(request, str(e))
        else:
            messages.error(request, "Revise los datos del formulario.")
    else:
        form = LaboratorioInmunoserologiaForm()

    return render(
        request,
        "laboratorio/inmunoserologia_form.html",
        {
            "form": form,
            "donacion": donacion,
            "tamizaje_pre": tamizaje_pre,
            "extraccion": extraccion,
            "nombre_etapa": nombre_etapa,
            "filas_patologias": filas_patologias,
            "modo_edicion": False,
        }
    )


@login_required
@requiere_permiso('laboratorio:inmunoserologia_panel')
def inmunoserologia_editar(request, laboratorio_id):
    from procesos.models import TamizajePreLaboratorio, Extraccion
    from base.models import Patologia
    from laboratorio.services.laboratorio_service import actualizar_inmunoserologia_con_detalles

    laboratorio = get_object_or_404(
        LaboratorioInmunoserologia.objects.select_related(
            "donacion_fk",
            "donacion_fk__donante_fk",
            "donacion_fk__etapa_fk",
            "donacion_fk__estado_donacion_fk",
        ),
        id=laboratorio_id
    )

    donacion = laboratorio.donacion_fk

    tamizaje_pre = TamizajePreLaboratorio.objects.filter(
        donacion_fk=donacion
    ).select_related("grupo_sanguineo_fk").first()

    extraccion = Extraccion.objects.filter(
        donacion_fk=donacion
    ).first()

    patologias = Patologia.objects.all().order_by("sigla", "descripcion")

    detalles_existentes = {
        detalle.patologia_fk_id: detalle
        for detalle in LaboratorioInmunoserologiaDetalle.objects.filter(
            laboratorio_inmunoserologia_fk=laboratorio
        )
    }

    filas_patologias = [
        {"patologia": patologia, "detalle": detalles_existentes.get(patologia.id)}
        for patologia in patologias
    ]

    if request.method == "POST":
        form = LaboratorioInmunoserologiaEditarForm(
            request.POST,
            instance=laboratorio
        )

        if form.is_valid():
            try:
                detalles = _parsear_detalles_inmunoserologia(request, patologias)

                actualizar_inmunoserologia_con_detalles(
                    laboratorio=laboratorio,
                    fecha_registro=form.cleaned_data["fecha_registro"],
                    detalles=detalles,
                )

                messages.success(
                    request,
                    "Inmunoserología modificada correctamente."
                )

                return redirect(
                    "laboratorio:inmunoserologia_editar",
                    laboratorio_id=laboratorio.id
                )

            except Exception as e:
                messages.error(request, str(e))
        else:
            messages.error(request, "Revise los datos del formulario.")
    else:
        form = LaboratorioInmunoserologiaEditarForm(instance=laboratorio)

    return render(
        request,
        "laboratorio/inmunoserologia_form.html",
        {
            "form": form,
            "donacion": donacion,
            "laboratorio": laboratorio,
            "tamizaje_pre": tamizaje_pre,
            "extraccion": extraccion,
            "filas_patologias": filas_patologias,
            "modo_edicion": True,
        }
    )


@login_required
@requiere_permiso('laboratorio:inmunoserologia_listar')
def inmunoserologia_detalle(request, laboratorio_id):
    laboratorio = get_object_or_404(
        LaboratorioInmunoserologia.objects.select_related(
            "donacion_fk",
            "donacion_fk__donante_fk",
        ),
        id=laboratorio_id
    )

    detalles = LaboratorioInmunoserologiaDetalle.objects.filter(
        laboratorio_inmunoserologia_fk=laboratorio
    ).select_related(
        "patologia_fk"
    ).order_by("patologia_fk__sigla")

    return render(
        request,
        "laboratorio/inmunoserologia_detalle.html",
        {
            "laboratorio": laboratorio,
            "donacion": laboratorio.donacion_fk,
            "detalles": detalles,
        }
    )


@login_required
@requiere_permiso('laboratorio:inmunoserologia_listar')
def inmunoserologia_listar(request):
    fecha_inicio = request.GET.get("fecha_inicio")
    fecha_fin = request.GET.get("fecha_fin")

    registros = LaboratorioInmunoserologia.objects.select_related(
        "donacion_fk",
        "donacion_fk__donante_fk",
    ).prefetch_related(
        "laboratorioinmunoserologiadetalle_set",
        "laboratorioinmunoserologiadetalle_set__patologia_fk",
    ).order_by("-id")

    if fecha_inicio:
        registros = registros.filter(fecha_registro__gte=fecha_inicio)

    if fecha_fin:
        registros = registros.filter(fecha_registro__lte=fecha_fin)

    return render(
        request,
        "laboratorio/inmunoserologia_list.html",
        {
            "registros": registros,
            "fecha_inicio": fecha_inicio,
            "fecha_fin": fecha_fin,
        }
    )


@login_required
@requiere_permiso('laboratorio:inmunoserologia_listar')
def inmunoserologia_pdf(request, laboratorio_id):
    from reportlab.lib.pagesizes import letter
    from reportlab.lib import colors
    from reportlab.lib.units import cm
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
    from reportlab.lib.styles import getSampleStyleSheet
    from django.http import HttpResponse

    laboratorio = get_object_or_404(
        LaboratorioInmunoserologia.objects.select_related(
            "donacion_fk",
            "donacion_fk__donante_fk",
        ),
        id=laboratorio_id
    )

    detalles = LaboratorioInmunoserologiaDetalle.objects.filter(
        laboratorio_inmunoserologia_fk=laboratorio
    ).select_related(
        "patologia_fk",
        "patologia_fk__pruebas_laboratorio_fk",
    ).order_by("patologia_fk__sigla")

    if request.user.is_authenticated:
        usuario = request.user.get_full_name() or request.user.get_username()
    else:
        usuario = "-"

    response = HttpResponse(content_type="application/pdf")
    response["Content-Disposition"] = (
        f'inline; filename="inmunoserologia_{laboratorio.id}.pdf"'
    )

    doc = SimpleDocTemplate(response, pagesize=letter)
    styles = getSampleStyleSheet()
    elementos = []

    elementos.append(Paragraph("RESULTADOS DE PRUEBAS REALIZADAS", styles["Title"]))
    elementos.append(Spacer(1, 0.5 * cm))

    fecha = laboratorio.fecha_registro
    anio_trabajo = fecha.year if fecha else "-"

    codigo_donante = "-"
    if laboratorio.donacion_fk and laboratorio.donacion_fk.donante_fk:
        codigo_donante = laboratorio.donacion_fk.donante_fk.codigo_donante or "-"

    info = [
        ["Código Donante:", codigo_donante],
        ["Fecha:", str(fecha) if fecha else "-"],
        ["Año de trabajo:", str(anio_trabajo)],
        ["Usuario:", usuario or "-"],
    ]

    tabla_info = Table(info, colWidths=[5 * cm, 10 * cm])
    tabla_info.setStyle(TableStyle([
        ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))

    elementos.append(tabla_info)
    elementos.append(Spacer(1, 0.7 * cm))

    encabezados = [
        "Patología",
        "Prueba / Descripción",
        "Cant. Muestras",
        "Resultado Final",
        "Enviado Ref.",
        "Resultado Ref.",
    ]

    filas = [encabezados]

    for detalle in detalles:
        patologia = detalle.patologia_fk
        nombre_patologia = str(patologia) if patologia else "-"

        prueba_descripcion = "-"
        if patologia:
            if patologia.pruebas_laboratorio_fk and patologia.pruebas_laboratorio_fk.descripcion:
                prueba_descripcion = patologia.pruebas_laboratorio_fk.descripcion
            elif patologia.descripcion:
                prueba_descripcion = patologia.descripcion

        filas.append([
            nombre_patologia,
            prueba_descripcion,
            str(detalle.cantidad_muestras) if detalle.cantidad_muestras is not None else "-",
            "Reactivo" if detalle.resultado_final else "No Reactivo",
            "Sí" if detalle.enviado_referencia else "No",
            "Reactivo" if detalle.resultado_referencia else "No Reactivo",
        ])

    if len(filas) == 1:
        filas.append(["Sin resultados registrados.", "-", "-", "-", "-", "-"])

    tabla_resultados = Table(filas, repeatRows=1)
    tabla_resultados.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2A3F54")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f2f6fa")]),
        ("ALIGN", (2, 0), (-1, -1), "CENTER"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]))

    elementos.append(tabla_resultados)

    doc.build(elementos)

    return response


# ---------------------------------------------------------------------------
# TAMIZAJE SEROLOGICO
# ---------------------------------------------------------------------------

@login_required
@requiere_permiso('laboratorio:tamizaje_serologico_panel')
def tamizaje_serologico_panel(request):
    nombre_etapa = "TAMIZAJE SEROLOGICO"
    limite = _obtener_limite_pendientes(request)

    pendientes = DonacionEtapaControl.objects.filter(
        etapa_fk__nombre=nombre_etapa,
        estado="HABILITADA"
    ).filter(
        donacion_fk__tamizajeserologico__isnull=True
    ).select_related(
        "donacion_fk",
        "donacion_fk__donante_fk",
        "donacion_fk__etapa_fk",
        "donacion_fk__estado_donacion_fk",
        "etapa_fk"
    ).prefetch_related(
        "donacion_fk__codigobarrapadre_set"
    ).order_by("-id")[:limite]

    return render(
        request,
        "laboratorio/tamizaje_serologico_panel.html",
        {
            "pendientes": pendientes,
            "nombre_etapa": nombre_etapa,
            "limite": limite,
            "limites_pendientes": LIMITES_PENDIENTES,
        }
    )


@login_required
def tamizaje_serologico_buscar_codigo(request):
    codigo = request.GET.get("codigo", "").strip()
    nombre_etapa = "TAMIZAJE SEROLOGICO"

    if not codigo:
        return JsonResponse({
            "ok": False,
            "error": "Debe ingresar o escanear un código de barra."
        }, status=400)

    codigo_padre = CodigoBarraPadre.objects.filter(
        codigo=codigo
    ).select_related(
        "donacion_fk",
        "donacion_fk__donante_fk",
        "donacion_fk__etapa_fk",
        "donacion_fk__estado_donacion_fk"
    ).first()

    if not codigo_padre:
        return JsonResponse({
            "ok": False,
            "error": "El código de barra no es válido. No pertenece a ninguna donación registrada."
        }, status=404)

    donacion = codigo_padre.donacion_fk

    if TamizajeSerologico.objects.filter(donacion_fk=donacion).exists():
        return JsonResponse({
            "ok": False,
            "error": "Esta donación ya tiene Tamizaje Serológico registrado.",
            "donacion_id": donacion.id,
            "etapa_actual": donacion.etapa_fk.nombre if donacion.etapa_fk else ""
        }, status=400)

    control = DonacionEtapaControl.objects.filter(
        donacion_fk=donacion,
        etapa_fk__nombre=nombre_etapa
    ).first()

    if not control or control.estado != "HABILITADA":
        etapa_actual = donacion.etapa_fk.nombre if donacion.etapa_fk else "SIN ETAPA"

        return JsonResponse({
            "ok": False,
            "error": f"Este código no está habilitado para {nombre_etapa}. Actualmente se encuentra en: {etapa_actual}.",
            "donacion_id": donacion.id,
            "etapa_actual": etapa_actual
        }, status=400)

    return JsonResponse({
        "ok": True,
        "redirect_url": f"/laboratorio/tamizaje-serologico/{donacion.id}/registro/",
        "donacion_id": donacion.id,
        "codigo": codigo_padre.codigo
    })


@login_required
@requiere_permiso('laboratorio:tamizaje_serologico_panel')
def tamizaje_serologico_crear(request, donacion_id):
    from base.models import Etapa
    from procesos.models import Donacion, Extraccion, TamizajePreLaboratorio
    from procesos.services.flujo_donacion import evaluar_y_aplicar_resultado_tamizaje_serologico
    from laboratorio.services.laboratorio_service import evaluar_resultados_negativos

    donacion = get_object_or_404(
        Donacion.objects.select_related(
            "donante_fk",
            "etapa_fk",
            "estado_donacion_fk",
            "centro_donacion_fk"
        ),
        id=donacion_id
    )

    nombre_etapa = "TAMIZAJE SEROLOGICO"

    control = DonacionEtapaControl.objects.filter(
        donacion_fk=donacion,
        etapa_fk__nombre=nombre_etapa
    ).first()

    if not control or control.estado != "HABILITADA":
        messages.error(
            request,
            f"La donación no está habilitada para {nombre_etapa}. Etapa actual: {donacion.etapa_fk}."
        )
        return redirect("laboratorio:tamizaje_serologico_panel")

    if TamizajeSerologico.objects.filter(donacion_fk=donacion).exists():
        messages.info(
            request,
            "Esta donación ya tiene Tamizaje Serológico registrado."
        )
        return redirect("laboratorio:tamizaje_serologico_panel")

    laboratorio = LaboratorioInmunoserologia.objects.filter(
        donacion_fk=donacion
    ).order_by("-id").first()

    if not laboratorio:
        messages.error(
            request,
            "No existe un registro de Laboratorio de Inmunoserología para "
            "esta donación. Debe registrarlo antes de continuar con "
            "Tamizaje Serológico."
        )
        return redirect("laboratorio:tamizaje_serologico_panel")

    detalles = LaboratorioInmunoserologiaDetalle.objects.filter(
        laboratorio_inmunoserologia_fk=laboratorio
    ).select_related("patologia_fk").order_by("patologia_fk__sigla")

    todos_negativos = evaluar_resultados_negativos(laboratorio)

    etapa_actual_rechazo = Etapa.objects.filter(nombre=nombre_etapa).first()

    tamizaje_pre = TamizajePreLaboratorio.objects.filter(
        donacion_fk=donacion
    ).select_related("grupo_sanguineo_fk").first()

    extraccion = Extraccion.objects.filter(donacion_fk=donacion).first()

    if request.method == "POST":
        form = TamizajeSerologicoForm(request.POST)

        if form.is_valid():
            try:
                with transaction.atomic():
                    tamizaje = form.save(commit=False)
                    tamizaje.donacion_fk = donacion
                    tamizaje.extraccion_fk = extraccion
                    tamizaje.laboratorio_serologia_fk = laboratorio.id
                    tamizaje.save()

                    resultado = evaluar_y_aplicar_resultado_tamizaje_serologico(donacion)

                if resultado["accion"] == "requiere_rechazo_manual":
                    messages.warning(
                        request,
                        "Tamizaje Serológico registrado. Existen resultados "
                        "positivos en Laboratorio de Inmunoserología: use el "
                        "botón 'Rechazo' para registrar el rechazo de la "
                        "donación."
                    )
                    return redirect(
                        "laboratorio:tamizaje_serologico_editar",
                        tamizaje_id=tamizaje.id
                    )

                messages.success(
                    request,
                    "Tamizaje Serológico registrado correctamente. "
                    "Resultados negativos aceptados."
                )
                return redirect('procesos:donacion_dashboard', donacion_id=donacion.id)

            except Exception as e:
                messages.error(request, str(e))
        else:
            messages.error(request, "Revise los datos del formulario.")
    else:
        form = TamizajeSerologicoForm()

    return render(
        request,
        "laboratorio/tamizaje_serologico_form.html",
        {
            "form": form,
            "donacion": donacion,
            "tamizaje_pre": tamizaje_pre,
            "extraccion": extraccion,
            "laboratorio": laboratorio,
            "detalles": detalles,
            "todos_negativos": todos_negativos,
            "etapa_actual_rechazo": etapa_actual_rechazo,
            "nombre_etapa": nombre_etapa,
            "modo_edicion": False,
        }
    )


@login_required
@requiere_permiso('laboratorio:tamizaje_serologico_panel')
def tamizaje_serologico_editar(request, tamizaje_id):
    from base.models import Etapa
    from procesos.models import TamizajePreLaboratorio
    from procesos.services.flujo_donacion import evaluar_y_aplicar_resultado_tamizaje_serologico
    from laboratorio.services.laboratorio_service import evaluar_resultados_negativos

    tamizaje = get_object_or_404(
        TamizajeSerologico.objects.select_related(
            "donacion_fk",
            "donacion_fk__donante_fk",
            "donacion_fk__etapa_fk",
            "donacion_fk__estado_donacion_fk",
            "extraccion_fk",
        ),
        id=tamizaje_id
    )

    donacion = tamizaje.donacion_fk
    nombre_etapa = "TAMIZAJE SEROLOGICO"

    laboratorio = LaboratorioInmunoserologia.objects.filter(
        donacion_fk=donacion
    ).order_by("-id").first()

    if not laboratorio:
        messages.error(
            request,
            "No existe un registro de Laboratorio de Inmunoserología para esta donación."
        )
        return redirect("laboratorio:tamizaje_serologico_listar")

    detalles = LaboratorioInmunoserologiaDetalle.objects.filter(
        laboratorio_inmunoserologia_fk=laboratorio
    ).select_related("patologia_fk").order_by("patologia_fk__sigla")

    todos_negativos = evaluar_resultados_negativos(laboratorio)

    etapa_actual_rechazo = Etapa.objects.filter(nombre=nombre_etapa).first()

    tamizaje_pre = TamizajePreLaboratorio.objects.filter(
        donacion_fk=donacion
    ).select_related("grupo_sanguineo_fk").first()

    control = DonacionEtapaControl.objects.filter(
        donacion_fk=donacion,
        etapa_fk__nombre=nombre_etapa
    ).first()

    if request.method == "POST":
        form = TamizajeSerologicoEditarForm(request.POST, instance=tamizaje)

        if form.is_valid():
            try:
                with transaction.atomic():
                    cd = form.cleaned_data

                    TamizajeSerologico.objects.filter(
                        pk=tamizaje.pk
                    ).update(
                        fecha_registro=cd.get("fecha_registro")
                    )

                    resultado = evaluar_y_aplicar_resultado_tamizaje_serologico(donacion)

                if resultado["accion"] == "requiere_rechazo_manual":
                    messages.warning(
                        request,
                        "Existen resultados positivos en Laboratorio de "
                        "Inmunoserología. Use el botón 'Rechazo' para "
                        "registrar el rechazo de la donación."
                    )
                elif resultado["accion"] == "revertido_aceptado":
                    messages.success(
                        request,
                        "Los resultados de Inmunoserología ahora son "
                        "negativos. Se revirtió el rechazo y la donación "
                        "puede continuar con el flujo."
                    )
                elif resultado["accion"] == "aceptado":
                    messages.success(
                        request,
                        "Tamizaje Serológico registrado correctamente. "
                        "Resultados negativos aceptados."
                    )
                elif resultado["accion"] == "ya_rechazado":
                    messages.info(
                        request,
                        "La donación ya se encontraba rechazada por un "
                        "resultado positivo vigente. No se duplicó el rechazo."
                    )
                else:
                    messages.success(
                        request,
                        "Tamizaje Serológico actualizado correctamente."
                    )

                return redirect(
                    "laboratorio:tamizaje_serologico_editar",
                    tamizaje_id=tamizaje.id
                )

            except Exception as e:
                messages.error(request, str(e))
        else:
            messages.error(request, "Revise los datos del formulario.")
    else:
        form = TamizajeSerologicoEditarForm(instance=tamizaje)

    return render(
        request,
        "laboratorio/tamizaje_serologico_form.html",
        {
            "form": form,
            "donacion": donacion,
            "tamizaje": tamizaje,
            "tamizaje_pre": tamizaje_pre,
            "extraccion": tamizaje.extraccion_fk,
            "laboratorio": laboratorio,
            "detalles": detalles,
            "todos_negativos": todos_negativos,
            "etapa_actual_rechazo": etapa_actual_rechazo,
            "control": control,
            "nombre_etapa": nombre_etapa,
            "modo_edicion": True,
        }
    )


@login_required
@requiere_permiso('laboratorio:tamizaje_serologico_listar')
def tamizaje_serologico_detalle(request, tamizaje_id):
    from laboratorio.services.laboratorio_service import evaluar_resultados_negativos

    tamizaje = get_object_or_404(
        TamizajeSerologico.objects.select_related(
            "donacion_fk",
            "donacion_fk__donante_fk",
            "extraccion_fk",
        ),
        id=tamizaje_id
    )

    donacion = tamizaje.donacion_fk

    laboratorio = LaboratorioInmunoserologia.objects.filter(
        donacion_fk=donacion
    ).order_by("-id").first()

    detalles = []
    todos_negativos = None

    if laboratorio:
        detalles = LaboratorioInmunoserologiaDetalle.objects.filter(
            laboratorio_inmunoserologia_fk=laboratorio
        ).select_related("patologia_fk").order_by("patologia_fk__sigla")

        todos_negativos = evaluar_resultados_negativos(laboratorio)

    control = DonacionEtapaControl.objects.filter(
        donacion_fk=donacion,
        etapa_fk__nombre="TAMIZAJE SEROLOGICO"
    ).first()

    return render(
        request,
        "laboratorio/tamizaje_serologico_detalle.html",
        {
            "tamizaje": tamizaje,
            "donacion": donacion,
            "laboratorio": laboratorio,
            "detalles": detalles,
            "todos_negativos": todos_negativos,
            "control": control,
        }
    )


@login_required
@requiere_permiso('laboratorio:tamizaje_serologico_listar')
def tamizaje_serologico_listar(request):
    from procesos.models import TamizajePreLaboratorio
    from laboratorio.services.laboratorio_service import evaluar_resultados_negativos

    fecha_inicio = request.GET.get("fecha_inicio")
    fecha_fin = request.GET.get("fecha_fin")

    registros = TamizajeSerologico.objects.select_related(
        "donacion_fk",
        "donacion_fk__donante_fk",
    ).order_by("-id")

    if fecha_inicio:
        registros = registros.filter(fecha_registro__gte=fecha_inicio)

    if fecha_fin:
        registros = registros.filter(fecha_registro__lte=fecha_fin)

    filas = []

    for tamizaje in registros:
        laboratorio = LaboratorioInmunoserologia.objects.filter(
            donacion_fk=tamizaje.donacion_fk
        ).order_by("-id").first()

        tamizaje_pre = TamizajePreLaboratorio.objects.filter(
            donacion_fk=tamizaje.donacion_fk
        ).select_related("grupo_sanguineo_fk").first()

        control = DonacionEtapaControl.objects.filter(
            donacion_fk=tamizaje.donacion_fk,
            etapa_fk__nombre="TAMIZAJE SEROLOGICO"
        ).first()

        filas.append({
            "tamizaje": tamizaje,
            "grupo_sanguineo": tamizaje_pre.grupo_sanguineo_fk if tamizaje_pre else None,
            "resultado_negativo": evaluar_resultados_negativos(laboratorio) if laboratorio else None,
            "estado": control.estado if control else "-",
        })

    return render(
        request,
        "laboratorio/tamizaje_serologico_list.html",
        {
            "filas": filas,
            "fecha_inicio": fecha_inicio,
            "fecha_fin": fecha_fin,
        }
    )


@login_required
@requiere_permiso('laboratorio:tamizaje_serologico_listar')
def tamizaje_serologico_pdf(request, tamizaje_id):
    from reportlab.lib.pagesizes import letter
    from reportlab.lib import colors
    from reportlab.lib.units import cm
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
    from reportlab.lib.styles import getSampleStyleSheet
    from django.http import HttpResponse
    from procesos.models import TamizajePreLaboratorio
    from laboratorio.services.laboratorio_service import evaluar_resultados_negativos

    tamizaje = get_object_or_404(
        TamizajeSerologico.objects.select_related(
            "donacion_fk",
            "donacion_fk__donante_fk",
            "extraccion_fk",
        ),
        id=tamizaje_id
    )

    donacion = tamizaje.donacion_fk

    laboratorio = LaboratorioInmunoserologia.objects.filter(
        donacion_fk=donacion
    ).order_by("-id").first()

    detalles = []
    todos_negativos = None

    if laboratorio:
        detalles = LaboratorioInmunoserologiaDetalle.objects.filter(
            laboratorio_inmunoserologia_fk=laboratorio
        ).select_related(
            "patologia_fk",
            "patologia_fk__pruebas_laboratorio_fk",
        ).order_by("patologia_fk__sigla")

        todos_negativos = evaluar_resultados_negativos(laboratorio)

    tamizaje_pre = TamizajePreLaboratorio.objects.filter(
        donacion_fk=donacion
    ).select_related("grupo_sanguineo_fk").first()

    control = DonacionEtapaControl.objects.filter(
        donacion_fk=donacion,
        etapa_fk__nombre="TAMIZAJE SEROLOGICO"
    ).first()

    codigo_padre = CodigoBarraPadre.objects.filter(donacion_fk=donacion).first()

    response = HttpResponse(content_type="application/pdf")
    response["Content-Disposition"] = (
        f'inline; filename="tamizaje_serologico_{tamizaje.id}.pdf"'
    )

    doc = SimpleDocTemplate(response, pagesize=letter)
    styles = getSampleStyleSheet()
    elementos = []

    elementos.append(Paragraph("LABORATORIO SEROLOGICO / TAMIZAJE SEROLOGICO", styles["Title"]))
    elementos.append(Spacer(1, 0.5 * cm))

    codigo_donante = "-"
    if donacion.donante_fk:
        codigo_donante = donacion.donante_fk.codigo_donante or "-"

    info = [
        ["Código Barra:", codigo_padre.codigo if codigo_padre else "-"],
        ["Código Donante:", codigo_donante],
        ["Nro. Extracción:", tamizaje.extraccion_fk.codigo_unico if tamizaje.extraccion_fk else "-"],
        ["Grupo Sanguíneo:", str(tamizaje_pre.grupo_sanguineo_fk) if tamizaje_pre and tamizaje_pre.grupo_sanguineo_fk else "-"],
        ["Fecha Registro:", str(tamizaje.fecha_registro) if tamizaje.fecha_registro else "-"],
    ]

    tabla_info = Table(info, colWidths=[5 * cm, 10 * cm])
    tabla_info.setStyle(TableStyle([
        ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))

    elementos.append(tabla_info)
    elementos.append(Spacer(1, 0.7 * cm))

    encabezados = [
        "Patología",
        "Prueba / Descripción",
        "Cant. Muestras",
        "Resultado Final",
        "Enviado Ref.",
        "Resultado Ref.",
    ]

    filas = [encabezados]

    for detalle in detalles:
        patologia = detalle.patologia_fk
        nombre_patologia = str(patologia) if patologia else "-"

        prueba_descripcion = "-"
        if patologia:
            if patologia.pruebas_laboratorio_fk and patologia.pruebas_laboratorio_fk.descripcion:
                prueba_descripcion = patologia.pruebas_laboratorio_fk.descripcion
            elif patologia.descripcion:
                prueba_descripcion = patologia.descripcion

        filas.append([
            nombre_patologia,
            prueba_descripcion,
            str(detalle.cantidad_muestras) if detalle.cantidad_muestras is not None else "-",
            "Reactivo" if detalle.resultado_final else "No Reactivo",
            "Sí" if detalle.enviado_referencia else "No",
            "Reactivo" if detalle.resultado_referencia else "No Reactivo",
        ])

    if len(filas) == 1:
        filas.append(["Sin resultados registrados.", "-", "-", "-", "-", "-"])

    tabla_resultados = Table(filas, repeatRows=1)
    tabla_resultados.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2A3F54")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f2f6fa")]),
        ("ALIGN", (2, 0), (-1, -1), "CENTER"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]))

    elementos.append(tabla_resultados)
    elementos.append(Spacer(1, 0.7 * cm))

    if todos_negativos is None:
        resultado_global = "SIN DATOS"
    elif todos_negativos:
        resultado_global = "NEGATIVO"
    else:
        resultado_global = "POSITIVO"

    estado_texto = {
        "COMPLETADA": "ACEPTADO",
        "RECHAZADA": "RECHAZADO",
        "HABILITADA": "PENDIENTE",
    }.get(control.estado if control else None, "-")

    resumen = [
        ["Resultado Global:", resultado_global],
        ["Estado:", estado_texto],
    ]

    tabla_resumen = Table(resumen, colWidths=[5 * cm, 10 * cm])
    tabla_resumen.setStyle(TableStyle([
        ("FONTNAME", (0, 0), (-1, -1), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 11),
    ]))

    elementos.append(tabla_resumen)

    doc.build(elementos)

    return response


# ---------------------------------------------------------------------------
# RECTIFICACION DE GRUPO SANGUINEO
# ---------------------------------------------------------------------------

@login_required
@requiere_permiso('laboratorio:rectificacion_grupo_panel')
def rectificacion_grupo_panel(request):
    from laboratorio.services.laboratorio_service import obtener_rectificaciones_pendientes

    pendientes = obtener_rectificaciones_pendientes()

    return render(
        request,
        "laboratorio/rectificacion_grupo_panel.html",
        {
            "pendientes": pendientes,
        }
    )


@login_required
def rectificacion_grupo_buscar_codigo(request):
    from laboratorio.services.laboratorio_service import detectar_diferencia_grupo_sanguineo

    codigo = request.GET.get("codigo", "").strip()

    if not codigo:
        return JsonResponse({
            "ok": False,
            "error": "Debe ingresar o escanear un código de barra."
        }, status=400)

    codigo_padre = CodigoBarraPadre.objects.filter(
        codigo=codigo
    ).select_related(
        "donacion_fk",
        "donacion_fk__donante_fk",
    ).first()

    if not codigo_padre:
        return JsonResponse({
            "ok": False,
            "error": "El código de barra no es válido. No pertenece a ninguna donación registrada."
        }, status=404)

    donacion = codigo_padre.donacion_fk

    info = detectar_diferencia_grupo_sanguineo(donacion)

    if not info:
        return JsonResponse({
            "ok": False,
            "error": "Esta donación todavía no tiene Tamizaje Pre-Laboratorial y "
                     "Laboratorio de Inmunohematología con grupo sanguíneo "
                     "registrado para poder comparar.",
            "donacion_id": donacion.id
        }, status=400)

    return JsonResponse({
        "ok": True,
        "redirect_url": f"/laboratorio/rectificacion-grupo/{donacion.id}/registro/",
        "donacion_id": donacion.id,
        "codigo": codigo_padre.codigo,
        "difiere": info["difiere"]
    })


@login_required
@requiere_permiso('laboratorio:rectificacion_grupo_panel')
def rectificacion_grupo_crear(request, donacion_id):
    from procesos.models import Donacion
    from personal.models import PersonalResponsable
    from laboratorio.services.laboratorio_service import (
        detectar_diferencia_grupo_sanguineo,
        aplicar_rectificacion_grupo_sanguineo,
    )

    donacion = get_object_or_404(
        Donacion.objects.select_related("donante_fk"),
        id=donacion_id
    )

    if RectificarGrupoSanguineo.objects.filter(donacion_fk=donacion, aprobado=True).exists():
        messages.info(
            request,
            "Esta donación ya tiene una rectificación de grupo sanguíneo aprobada."
        )
        return redirect("laboratorio:rectificacion_grupo_panel")

    info = detectar_diferencia_grupo_sanguineo(donacion)

    if not info or not info["difiere"]:
        messages.info(
            request,
            "Esta donación no tiene una diferencia de grupo sanguíneo pendiente de rectificar."
        )
        return redirect("laboratorio:rectificacion_grupo_panel")

    personal_responsable = PersonalResponsable.objects.all().order_by("nombre")

    if request.method == "POST":
        usuario_responsable_id = request.POST.get("usuario_responsable_id") or None
        usuario_responsable = None

        if usuario_responsable_id:
            usuario_responsable = PersonalResponsable.objects.filter(
                id=usuario_responsable_id
            ).first()

        try:
            aplicar_rectificacion_grupo_sanguineo(
                donacion=donacion,
                usuario_responsable=usuario_responsable,
            )

            messages.success(
                request,
                "Rectificación de grupo sanguíneo realizada correctamente."
            )

            return redirect('procesos:donacion_dashboard', donacion_id=donacion.id)

        except Exception as e:
            messages.error(request, str(e))

    return render(
        request,
        "laboratorio/rectificacion_grupo_form.html",
        {
            "donacion": donacion,
            "info": info,
            "personal_responsable": personal_responsable,
        }
    )


@login_required
@requiere_permiso('laboratorio:rectificacion_grupo_panel')
def rectificacion_grupo_editar(request, rectificacion_id):
    rectificacion = get_object_or_404(
        RectificarGrupoSanguineo.objects.select_related(
            "donacion_fk",
            "donacion_fk__donante_fk",
            "grupo_original_fk",
            "grupo_corregido_fk",
            "laboratorio_inmunohematologia_fk",
            "usuario_responsable_fk",
        ),
        id=rectificacion_id
    )

    if request.method == "POST":
        form = RectificarGrupoSanguineoEditarForm(
            request.POST,
            instance=rectificacion
        )

        if form.is_valid():
            form.save()
            messages.success(
                request,
                "Rectificación actualizada correctamente."
            )
            return redirect(
                "laboratorio:rectificacion_grupo_editar",
                rectificacion_id=rectificacion.id
            )
        else:
            messages.error(request, "Revise los datos del formulario.")
    else:
        form = RectificarGrupoSanguineoEditarForm(instance=rectificacion)

    return render(
        request,
        "laboratorio/rectificacion_grupo_editar.html",
        {
            "form": form,
            "rectificacion": rectificacion,
        }
    )


@login_required
@requiere_permiso('laboratorio:rectificacion_grupo_listar')
def rectificacion_grupo_listar(request):
    fecha_inicio = request.GET.get("fecha_inicio")
    fecha_fin = request.GET.get("fecha_fin")

    registros = RectificarGrupoSanguineo.objects.select_related(
        "donacion_fk",
        "donacion_fk__donante_fk",
        "grupo_original_fk",
        "grupo_corregido_fk",
        "usuario_responsable_fk",
    ).order_by("-fecha_rectificacion")

    if fecha_inicio:
        registros = registros.filter(fecha_rectificacion__date__gte=fecha_inicio)

    if fecha_fin:
        registros = registros.filter(fecha_rectificacion__date__lte=fecha_fin)

    return render(
        request,
        "laboratorio/rectificacion_grupo_list.html",
        {
            "registros": registros,
            "fecha_inicio": fecha_inicio,
            "fecha_fin": fecha_fin,
        }
    )


@login_required
@requiere_permiso('laboratorio:rectificacion_grupo_listar')
def rectificacion_grupo_pdf(request):
    from reportlab.lib.pagesizes import letter
    from reportlab.lib import colors
    from reportlab.lib.units import cm
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
    from reportlab.lib.styles import getSampleStyleSheet
    from django.http import HttpResponse

    fecha_inicio = request.GET.get("fecha_inicio")
    fecha_fin = request.GET.get("fecha_fin")

    registros = RectificarGrupoSanguineo.objects.select_related(
        "donacion_fk",
        "donacion_fk__donante_fk",
        "grupo_original_fk",
        "grupo_corregido_fk",
        "usuario_responsable_fk",
    ).order_by("-fecha_rectificacion")

    if fecha_inicio:
        registros = registros.filter(fecha_rectificacion__date__gte=fecha_inicio)

    if fecha_fin:
        registros = registros.filter(fecha_rectificacion__date__lte=fecha_fin)

    response = HttpResponse(content_type="application/pdf")
    response["Content-Disposition"] = (
        'inline; filename="informe_rectificacion_grupo_sanguineo.pdf"'
    )

    doc = SimpleDocTemplate(response, pagesize=letter)
    styles = getSampleStyleSheet()
    elementos = []

    elementos.append(Paragraph("INFORME DE RECTIFICACIÓN DE GRUPO SANGUÍNEO", styles["Title"]))
    elementos.append(Spacer(1, 0.4 * cm))

    if fecha_inicio or fecha_fin:
        rango = f"Desde: {fecha_inicio or '-'}&nbsp;&nbsp;&nbsp;Hasta: {fecha_fin or '-'}"
        elementos.append(Paragraph(rango, styles["Normal"]))
        elementos.append(Spacer(1, 0.3 * cm))

    elementos.append(Paragraph(f"Total de rectificaciones: {registros.count()}", styles["Normal"]))
    elementos.append(Spacer(1, 0.5 * cm))

    encabezados = [
        "Código Donante",
        "Grupo Original",
        "Grupo Corregido",
        "Fecha Rectificación",
        "Aprobado",
        "Usuario Responsable",
    ]

    filas = [encabezados]

    for r in registros:
        codigo_donante = "-"
        if r.donacion_fk and r.donacion_fk.donante_fk:
            codigo_donante = r.donacion_fk.donante_fk.codigo_donante or "-"

        filas.append([
            codigo_donante,
            str(r.grupo_original_fk) if r.grupo_original_fk else "-",
            str(r.grupo_corregido_fk) if r.grupo_corregido_fk else "-",
            r.fecha_rectificacion.strftime("%Y-%m-%d %H:%M") if r.fecha_rectificacion else "-",
            "Sí" if r.aprobado else "No",
            str(r.usuario_responsable_fk) if r.usuario_responsable_fk else "-",
        ])

    if len(filas) == 1:
        filas.append(["Sin registros.", "-", "-", "-", "-", "-"])

    tabla = Table(filas, repeatRows=1)
    tabla.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2A3F54")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f2f6fa")]),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]))

    elementos.append(tabla)

    doc.build(elementos)

    return response
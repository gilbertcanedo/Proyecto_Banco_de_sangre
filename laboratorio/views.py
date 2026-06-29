# Create your views here.
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import render, redirect
from django.contrib import messages
from django.urls import reverse
from procesos.models import DonacionEtapaControl
from produccion.models import CodigoBarraPadre
from laboratorio.models import LaboratorioInmunohematologia
from django.shortcuts import get_object_or_404
from laboratorio.models import (
    LaboratorioInmunohematologia,
    LaboratorioInmunohematologiaDetalle1,
    LaboratorioInmunohematologiaDetalle2,
)
from .forms import LaboratorioInmunohematologiaForm, LaboratorioInmunohematologiaEditarForm,LaboratorioInmunohematologiaDetalle2Form,LaboratorioInmunohematologiaDetalle1Form

@login_required
def inmunohematologia_panel(request):
    nombre_etapa = "LABORATORIO INMUNOHEMATOLOGIA"

    pendientes = DonacionEtapaControl.objects.filter(
        etapa_fk__nombre=nombre_etapa,
        estado="HABILITADA"
    ).select_related(
        "donacion_fk",
        "donacion_fk__donante_fk",
        "donacion_fk__etapa_fk",
        "donacion_fk__estado_donacion_fk",
        "etapa_fk"
    ).prefetch_related(
        "donacion_fk__codigobarrapadre_set"
    ).order_by("-id")

    return render(
        request,
        "laboratorio/inmunohematologia_panel.html",
        {
            "pendientes": pendientes,
            "nombre_etapa": nombre_etapa,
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

                messages.success(
                    request,
                    "Grupo sanguíneo confirmado correctamente. Puede continuar con Fenotipaje/Subgrupos."
                )

                return redirect(
                    "laboratorio:inmunohematologia_editar_detalles",
                    laboratorio_id=laboratorio.id
                )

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
def inmunohematologia_detalle1_eliminar_ajax(request, detalle_id):
    if request.method != "POST":
        return JsonResponse({"ok": False, "error": "Método no permitido."}, status=405)

    detalle = get_object_or_404(LaboratorioInmunohematologiaDetalle1, id=detalle_id)
    detalle.delete()

    return JsonResponse({"ok": True})


@login_required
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
def inmunohematologia_detalle2_eliminar_ajax(request, detalle_id):
    if request.method != "POST":
        return JsonResponse({"ok": False, "error": "Método no permitido."}, status=405)

    detalle = get_object_or_404(LaboratorioInmunohematologiaDetalle2, id=detalle_id)
    detalle.delete()

    return JsonResponse({"ok": True})


@login_required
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
        return JsonResponse({
            "ok": False,
            "error": str(e)
        }, status=400)

    return JsonResponse({
        "ok": True,
        "redirect_url": f"/procesos/donaciones/{donacion.id}/dashboard/"
    })


@login_required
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
            "donacion": laboratorio.donacion_fk,
            "titulo": "Editar Fenotipaje / Subgrupo",
            "volver_url": "laboratorio:inmunohematologia_editar_detalles",
        }
    )


@login_required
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
            "donacion": laboratorio.donacion_fk,
            "titulo": "Editar Anticuerpo Irregular",
            "volver_url": "laboratorio:inmunohematologia_editar_detalles",
        }
    )
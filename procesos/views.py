
# Create your views here.
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.shortcuts import render, redirect, get_object_or_404

from .forms import DonacionForm
from .models import Donacion, DonacionEtapaControl
from .services.flujo_donacion import crear_donacion, enrutar_donacion_inicial

from .forms import CitacionDonanteForm
from .models import CitacionDonante
from django.db.models import Q
from django.utils import timezone
from django.http import JsonResponse

from produccion.models import CodigoBarraPadre
from procesos.models import Donacion, DonacionEtapaControl, TamizajePreLaboratorio
from .forms import TamizajePreLaboratorioForm, TamizajeClinicaForm
from .models import DonacionEtapaControl, TamizajePreLaboratorio, TamizajeClinica
from .forms import ExtraccionForm
from .models import Extraccion

from django.http import JsonResponse
from rechazos.models import PosibleRechazo
from procesos.services.rechazo_service import rechazar_donacion_desde_etapa
from base.models import Etapa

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
def donacion_crear(request):
    if request.method == 'POST':
        form = DonacionForm(request.POST)

        if form.is_valid():
            try:
                donacion = crear_donacion(
                    donante=form.cleaned_data['donante_fk'],
                    tipo_donacion=form.cleaned_data.get('tipo_donacion_fk'),
                    centro_donacion=form.cleaned_data.get('centro_donacion_fk'),
                    citacion=form.cleaned_data.get('citacion'),
                    extraccion_previa_serologia=form.cleaned_data.get('extraccion_previa_serologia'),
                    fecha=form.cleaned_data.get('fecha'),
                )

                enrutar_donacion_inicial(donacion)

                messages.success(request, "Donación registrada correctamente.")

                if donacion.citacion:
                    return redirect(
                        'procesos:citacion_crear',
                        donacion_id=donacion.id
                    )

                return redirect(
                    'produccion:codigo_barra_padre_crear',
                    donacion_id=donacion.id
                )

            except ValidationError as e:
                messages.error(request, e.messages[0])

            except Exception as e:
                messages.error(request, str(e))
        else:
            messages.error(request, "Revise los datos del formulario.")

    else:
        donante_id = request.GET.get("donante_id")
        initial = {}

        if donante_id:
            initial["donante_fk"] = donante_id

        form = DonacionForm(initial=initial)

    return render(
        request,
        'procesos/donacion_form.html',
        {
            'form': form
        }
    )


@login_required
def donacion_dashboard(request, donacion_id):
    donacion = get_object_or_404(
        Donacion.objects.select_related(
            'donante_fk',
            'etapa_fk',
            'estado_donacion_fk'
        ),
        id=donacion_id
    )

    etapas_control = DonacionEtapaControl.objects.filter(
        donacion_fk=donacion
    ).select_related(
        'etapa_fk'
    ).order_by(
        'id'
    )

    return render(
        request,
        'procesos/donacion_dashboard.html',
        {
            'donacion': donacion,
            'etapas_control': etapas_control
        }
    )


@login_required
def citacion_crear(request, donacion_id):
    donacion = get_object_or_404(Donacion, id=donacion_id)

    citacion_existente = CitacionDonante.objects.filter(
        donacion_fk=donacion
    ).first()

    if citacion_existente:
        messages.info(request, "Esta donación ya tiene citación registrada.")
        return redirect(
            'procesos:donacion_dashboard',
            donacion_id=donacion.id
        )

    if request.method == 'POST':
        form = CitacionDonanteForm(request.POST)

        if form.is_valid():
            citacion = form.save(commit=False)
            citacion.donacion_fk = donacion
            citacion.save()

            try:
                from procesos.services.flujo_donacion import guardar_citacion
                guardar_citacion(donacion)
            except Exception:
                pass

            messages.success(request, "Citación registrada correctamente.")

            return redirect(
                'procesos:donacion_dashboard',
                donacion_id=donacion.id
            )
        else:
            messages.error(request, "Revise los datos del formulario.")

    else:
        form = CitacionDonanteForm()

    return render(
        request,
        'procesos/citacion_form.html',
        {
            'form': form,
            'donacion': donacion
        }
    )

@login_required
def donacion_listar(request):
    donaciones = Donacion.objects.select_related(
        'donante_fk',
        'estado_donacion_fk',
        'etapa_fk',
        'tipo_donacion_fk',
        'centro_donacion_fk',
    ).order_by('-id')

    return render(
        request,
        'procesos/donacion_list.html',
        {
            'donaciones': donaciones
        }
    )



@login_required
def tamizaje_pre_panel(request):
    nombre_etapa = "TAMIZAJE PRE-LABORATORIAL"
    limite = _obtener_limite_pendientes(request)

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
    ).order_by("-id")[:limite]

    return render(
        request,
        "procesos/tamizaje_pre_panel.html",
        {
            "pendientes": pendientes,
            "nombre_etapa": nombre_etapa,
            "limite": limite,
            "limites_pendientes": LIMITES_PENDIENTES,
        }
    )


@login_required
def tamizaje_pre_buscar_codigo(request):
    codigo = request.GET.get("codigo", "").strip()
    nombre_etapa = "TAMIZAJE PRE-LABORATORIAL"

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

    if TamizajePreLaboratorio.objects.filter(donacion_fk=donacion).exists():
        return JsonResponse({
            "ok": False,
            "error": "Esta donación ya tiene Tamizaje Pre-Laboratorial registrado.",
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
        "redirect_url": f"/procesos/donaciones/{donacion.id}/tamizaje-pre/registro/",
        "donacion_id": donacion.id,
        "donante": str(donacion.donante_fk),
        "codigo": codigo_padre.codigo
    })


@login_required
def tamizaje_pre_registrados(request):
    fecha_inicio = request.GET.get("fecha_inicio")
    fecha_fin = request.GET.get("fecha_fin")

    registros = TamizajePreLaboratorio.objects.select_related(
        "donacion_fk",
        "donacion_fk__donante_fk",
        "grupo_sanguineo_fk"
    ).order_by("-id")

    if fecha_inicio:
        registros = registros.filter(fecha_registro__gte=fecha_inicio)

    if fecha_fin:
        registros = registros.filter(fecha_registro__lte=fecha_fin)

    return render(
        request,
        "procesos/tamizaje_pre_list.html",
        {
            "registros": registros,
            "fecha_inicio": fecha_inicio,
            "fecha_fin": fecha_fin,
        }
    )

@login_required
def tamizaje_pre_crear(request, donacion_id):
    donacion = get_object_or_404(
        Donacion.objects.select_related(
            'donante_fk',
            'etapa_fk',
            'estado_donacion_fk'
        ),
        id=donacion_id
    )

    nombre_etapa = "TAMIZAJE PRE-LABORATORIAL"

    control = DonacionEtapaControl.objects.filter(
        donacion_fk=donacion,
        etapa_fk__nombre=nombre_etapa
    ).first()

    if not control or control.estado != "HABILITADA":
        messages.error(
            request,
            f"La donación no está habilitada para {nombre_etapa}. Etapa actual: {donacion.etapa_fk}."
        )
        return redirect('procesos:tamizaje_pre_panel')

    tamizaje_existente = TamizajePreLaboratorio.objects.filter(
        donacion_fk=donacion
    ).first()

    if tamizaje_existente:
        messages.info(
            request,
            "Esta donación ya tiene Tamizaje Pre-Laboratorial registrado."
        )
        return redirect(
            'procesos:donacion_dashboard',
            donacion_id=donacion.id
        )

    if request.method == 'POST':
        form = TamizajePreLaboratorioForm(request.POST)

        if form.is_valid():
            try:
                tamizaje = form.save(commit=False)
                tamizaje.donacion_fk = donacion
                tamizaje.save()

                from procesos.services.flujo_donacion import guardar_tamizaje_pre_laboratorial
                guardar_tamizaje_pre_laboratorial(donacion)

                messages.success(
                    request,
                    "Tamizaje Pre-Laboratorial registrado correctamente."
                )

                return redirect(
                    'procesos:donacion_dashboard',
                    donacion_id=donacion.id
                )

            except ValidationError as e:
                messages.error(request, e.messages[0])

            except Exception as e:
                messages.error(request, str(e))
        else:
            messages.error(request, "Revise los datos del formulario.")

    else:
        form = TamizajePreLaboratorioForm()

    etapa_actual_rechazo = Etapa.objects.filter(
        nombre=nombre_etapa
    ).first()    

    return render(
        request,
        'procesos/tamizaje_pre_form.html',
        {
            'form': form,
            'donacion': donacion,
            'nombre_etapa': nombre_etapa,
            'etapa_actual_rechazo': etapa_actual_rechazo,
            
        }
    )


@login_required
def tamizaje_clinico_panel(request):
    nombre_etapa = "TAMIZAJE CLINICO"
    limite = _obtener_limite_pendientes(request)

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
    ).order_by("-id")[:limite]

    return render(
        request,
        "procesos/tamizaje_clinico_panel.html",
        {
            "pendientes": pendientes,
            "nombre_etapa": nombre_etapa,
            "limite": limite,
            "limites_pendientes": LIMITES_PENDIENTES,
        }
    )


@login_required
def tamizaje_clinico_buscar_codigo(request):
    codigo = request.GET.get("codigo", "").strip()
    nombre_etapa = "TAMIZAJE CLINICO"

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

    if TamizajeClinica.objects.filter(donacion_fk=donacion).exists():
        return JsonResponse({
            "ok": False,
            "error": "Esta donación ya tiene Tamizaje Clínico registrado.",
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
        "redirect_url": f"/procesos/donaciones/{donacion.id}/tamizaje-clinico/registro/",
        "donacion_id": donacion.id,
        "donante": str(donacion.donante_fk),
        "codigo": codigo_padre.codigo
    })


@login_required
def tamizaje_clinico_crear(request, donacion_id):
    donacion = get_object_or_404(
        Donacion.objects.select_related(
            'donante_fk',
            'etapa_fk',
            'estado_donacion_fk'
        ),
        id=donacion_id
    )

    nombre_etapa = "TAMIZAJE CLINICO"

    control = DonacionEtapaControl.objects.filter(
        donacion_fk=donacion,
        etapa_fk__nombre=nombre_etapa
    ).first()

    if not control or control.estado != "HABILITADA":
        messages.error(
            request,
            f"La donación no está habilitada para {nombre_etapa}. Etapa actual: {donacion.etapa_fk}."
        )
        return redirect('procesos:tamizaje_clinico_panel')

    tamizaje_existente = TamizajeClinica.objects.filter(
        donacion_fk=donacion
    ).first()

    if tamizaje_existente:
        messages.info(
            request,
            "Esta donación ya tiene Tamizaje Clínico registrado."
        )
        return redirect(
            'procesos:donacion_dashboard',
            donacion_id=donacion.id
        )

    if request.method == 'POST':
        form = TamizajeClinicaForm(request.POST)

        if form.is_valid():
            try:
                tamizaje = form.save(commit=False)
                tamizaje.donacion_fk = donacion
                tamizaje.save()

                from procesos.services.flujo_donacion import guardar_tamizaje_clinico
                guardar_tamizaje_clinico(donacion)

                messages.success(
                    request,
                    "Tamizaje Clínico registrado correctamente."
                )

                return redirect(
                    'procesos:donacion_dashboard',
                    donacion_id=donacion.id
                )

            except ValidationError as e:
                messages.error(request, e.messages[0])

            except Exception as e:
                messages.error(request, str(e))
        else:
            messages.error(request, "Revise los datos del formulario.")

    else:
        form = TamizajeClinicaForm()


    etapa_actual_rechazo = Etapa.objects.filter(
        nombre=nombre_etapa
    ).first()

    return render(
        request,
        'procesos/tamizaje_clinico_form.html',
        {
            'form': form,
            'donacion': donacion,
            'nombre_etapa': nombre_etapa,
            'etapa_actual_rechazo': etapa_actual_rechazo,
            
            
        }
    )


@login_required
def tamizaje_clinico_registrados(request):
    fecha_inicio = request.GET.get("fecha_inicio")
    fecha_fin = request.GET.get("fecha_fin")

    registros = TamizajeClinica.objects.select_related(
        "donacion_fk",
        "donacion_fk__donante_fk",
    ).order_by("-id")

    if fecha_inicio:
        registros = registros.filter(fecha_registro__gte=fecha_inicio)

    if fecha_fin:
        registros = registros.filter(fecha_registro__lte=fecha_fin)

    return render(
        request,
        "procesos/tamizaje_clinico_list.html",
        {
            "registros": registros,
            "fecha_inicio": fecha_inicio,
            "fecha_fin": fecha_fin,
        }
    )


@login_required
def extraccion_panel(request):
    nombre_etapa = "EXTRACCION"
    limite = _obtener_limite_pendientes(request)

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
    ).order_by("-id")[:limite]

    return render(
        request,
        "procesos/extraccion_panel.html",
        {
            "pendientes": pendientes,
            "nombre_etapa": nombre_etapa,
            "limite": limite,
            "limites_pendientes": LIMITES_PENDIENTES,
        }
    )


@login_required
def extraccion_buscar_codigo(request):
    codigo = request.GET.get("codigo", "").strip()
    nombre_etapa = "EXTRACCION"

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

    if Extraccion.objects.filter(donacion_fk=donacion).exists():
        return JsonResponse({
            "ok": False,
            "error": "Esta donación ya tiene Extracción registrada.",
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

    from procesos.services.flujo_donacion import validar_extraccion_por_serologia_previa

    try:
        nota_serologia = validar_extraccion_por_serologia_previa(donacion)
    except ValidationError as e:
        return JsonResponse({
            "ok": False,
            "error": e.messages[0],
            "donacion_id": donacion.id,
            "etapa_actual": donacion.etapa_fk.nombre if donacion.etapa_fk else ""
        }, status=400)

    return JsonResponse({
        "ok": True,
        "redirect_url": f"/procesos/donaciones/{donacion.id}/extraccion/registro/",
        "donacion_id": donacion.id,
        "donante": str(donacion.donante_fk),
        "codigo": codigo_padre.codigo,
        "info": nota_serologia
    })


@login_required
def extraccion_crear(request, donacion_id):
    donacion = get_object_or_404(
        Donacion.objects.select_related(
            'donante_fk',
            'etapa_fk',
            'estado_donacion_fk',
            'centro_donacion_fk'
        ),
        id=donacion_id
    )

    nombre_etapa = "EXTRACCION"

    control = DonacionEtapaControl.objects.filter(
        donacion_fk=donacion,
        etapa_fk__nombre=nombre_etapa
    ).first()

    if not control or control.estado != "HABILITADA":
        messages.error(
            request,
            f"La donación no está habilitada para {nombre_etapa}. Etapa actual: {donacion.etapa_fk}."
        )
        return redirect('procesos:extraccion_panel')

    extraccion_existente = Extraccion.objects.filter(
        donacion_fk=donacion
    ).first()

    if extraccion_existente:
        messages.info(
            request,
            "Esta donación ya tiene Extracción registrada."
        )
        return redirect(
            'procesos:donacion_dashboard',
            donacion_id=donacion.id
        )

    from procesos.services.flujo_donacion import validar_extraccion_por_serologia_previa

    try:
        nota_serologia = validar_extraccion_por_serologia_previa(donacion)
    except ValidationError as e:
        messages.error(request, e.messages[0])
        return redirect('procesos:extraccion_panel')

    if request.method == 'POST':
        form = ExtraccionForm(request.POST)

        if form.is_valid():
            try:
                extraccion = form.save(commit=False)
                extraccion.donacion_fk = donacion
                extraccion.save()

                from procesos.services.flujo_donacion import guardar_extraccion
                guardar_extraccion(donacion)

                messages.success(
                    request,
                    "Extracción registrada correctamente."
                )

                return redirect(
                    'procesos:donacion_dashboard',
                    donacion_id=donacion.id
                )

            except ValidationError as e:
                messages.error(request, e.messages[0])

            except Exception as e:
                messages.error(request, str(e))
        else:
            messages.error(request, "Revise los datos del formulario.")

    else:
        form = ExtraccionForm()

    if nota_serologia:
        messages.info(request, nota_serologia)

    etapa_actual_rechazo = Etapa.objects.filter(
        nombre=nombre_etapa
    ).first()

    return render(
        request,
        'procesos/extraccion_form.html',
        {
            'form': form,
            'donacion': donacion,
            'nombre_etapa': nombre_etapa,
            'etapa_actual_rechazo': etapa_actual_rechazo,
        }
    )


@login_required
def extraccion_registrados(request):
    fecha_inicio = request.GET.get("fecha_inicio")
    fecha_fin = request.GET.get("fecha_fin")

    registros = Extraccion.objects.select_related(
        "donacion_fk",
        "donacion_fk__donante_fk",
        "resultado_fk",
        "tipo_reaccion_fk",
        "bolsa_produccion_fk",
    ).order_by("-id")

    if fecha_inicio:
        registros = registros.filter(fecha_extraccion__gte=fecha_inicio)

    if fecha_fin:
        registros = registros.filter(fecha_extraccion__lte=fecha_fin)

    return render(
        request,
        "procesos/extraccion_list.html",
        {
            "registros": registros,
            "fecha_inicio": fecha_inicio,
            "fecha_fin": fecha_fin,
        }
    )


@login_required
def rechazar_donacion_ajax(request, donacion_id):
    if request.method != "POST":
        return JsonResponse({
            "ok": False,
            "error": "Método no permitido."
        }, status=405)

    donacion = get_object_or_404(Donacion, id=donacion_id)

    posible_rechazo_id = request.POST.get("posible_rechazo_id")
    observacion = request.POST.get("observacion", "")

    if not posible_rechazo_id:
        return JsonResponse({
            "ok": False,
            "error": "Debe seleccionar un motivo de rechazo."
        }, status=400)

    try:
        resultado = rechazar_donacion_desde_etapa(
            donacion=donacion,
            posible_rechazo_id=posible_rechazo_id,
            observacion=observacion
        )

        mensaje = "Donación rechazada correctamente."

        if resultado["fecha_retorno"]:
            mensaje += f" Fecha de retorno: {resultado['fecha_retorno']}."

        return JsonResponse({
            "ok": True,
            "mensaje": mensaje,
            "redirect_url": f"/procesos/donaciones/{donacion.id}/dashboard/"
        })

    except Exception as e:
        return JsonResponse({
            "ok": False,
            "error": str(e)
        }, status=400)
    

@login_required
def citacion_listar(request):
    fecha_inicio = request.GET.get("fecha_inicio")
    fecha_fin = request.GET.get("fecha_fin")

    citaciones = CitacionDonante.objects.select_related(
        "donacion_fk",
        "donacion_fk__donante_fk",
        "unidad_transfusional_fk",
        "grupo_sanguineo_fk",
    ).order_by("-id")

    if fecha_inicio:
        citaciones = citaciones.filter(fecha_citacion__gte=fecha_inicio)

    if fecha_fin:
        citaciones = citaciones.filter(fecha_citacion__lte=fecha_fin)

    return render(
        request,
        "procesos/citacion_list.html",
        {
            "citaciones": citaciones,
            "fecha_inicio": fecha_inicio,
            "fecha_fin": fecha_fin,
        }
    )


@login_required
def citacion_editar(request, pk):
    citacion = get_object_or_404(
        CitacionDonante.objects.select_related(
            "donacion_fk",
            "donacion_fk__donante_fk",
        ),
        pk=pk
    )

    donacion = citacion.donacion_fk

    if request.method == "POST":
        form = CitacionDonanteForm(request.POST, instance=citacion)

        if form.is_valid():
            form.save()
            messages.success(request, "Citación actualizada correctamente.")
            return redirect("procesos:citacion_listar")
        else:
            messages.error(request, "Revise los datos del formulario.")

    else:
        form = CitacionDonanteForm(instance=citacion)

    return render(
        request,
        "procesos/citacion_form.html",
        {
            "form": form,
            "donacion": donacion,
            "modo_edicion": True,
        }
    )    

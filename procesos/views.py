
# Create your views here.
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from panel.utils.permisos import requiere_permiso
from django.core.exceptions import ValidationError
from django.shortcuts import render, redirect, get_object_or_404

from .forms import DonacionForm
from .models import Donacion, DonacionEtapaControl
from .services.flujo_donacion import crear_donacion, enrutar_donacion_inicial

from .forms import CitacionDonanteForm
from .models import CitacionDonante
from django.db import transaction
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
@requiere_permiso('procesos:donacion_crear')
def donacion_crear(request):
    from donantes.models import Donante as _Donante
    donante_preseleccionado = None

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
            try:
                donante_preseleccionado = _Donante.objects.get(pk=donante_id)
                initial["donante_fk"] = donante_id
            except _Donante.DoesNotExist:
                pass

        form = DonacionForm(initial=initial)

    return render(
        request,
        'procesos/donacion_form.html',
        {
            'form': form,
            'donante_preseleccionado': donante_preseleccionado,
        }
    )


@login_required
@requiere_permiso('procesos:donacion_crear')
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
@requiere_permiso('procesos:citacion_listar')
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
@requiere_permiso('procesos:donacion_listar')
def donacion_listar(request):
    from django.db.models import Q
    donaciones = Donacion.objects.select_related(
        'donante_fk',
        'estado_donacion_fk',
        'etapa_fk',
        'tipo_donacion_fk',
        'centro_donacion_fk',
    ).order_by('-id')

    q = request.GET.get('q', '').strip()
    if q:
        donaciones = donaciones.filter(
            Q(donante_fk__nombre__icontains=q) |
            Q(donante_fk__apellido_paterno__icontains=q) |
            Q(donante_fk__apellido_materno__icontains=q) |
            Q(donante_fk__codigo_donante__icontains=q) |
            Q(codigobarrapadre__codigo__icontains=q) |
            Q(codigobarrapadre__bolsahija__codigo_hijo__icontains=q)
        ).distinct()

    return render(
        request,
        'procesos/donacion_list.html',
        {
            'donaciones': donaciones,
            'q': q,
        }
    )


@login_required
@requiere_permiso('procesos:donacion_crear')
def donacion_editar(request, donacion_id):
    donacion = get_object_or_404(Donacion, id=donacion_id)

    if request.method == 'POST':
        form = DonacionForm(request.POST, instance=donacion)

        if form.is_valid():
            try:
                form.save()
                messages.success(request, "Donación actualizada correctamente.")
                return redirect('procesos:donacion_listar')

            except ValidationError as e:
                messages.error(request, e.messages[0])

            except Exception as e:
                messages.error(request, str(e))
        else:
            messages.error(request, "Revise los datos del formulario.")
    else:
        form = DonacionForm(instance=donacion)

    return render(
        request,
        'procesos/donacion_form.html',
        {
            'form': form,
            'donacion': donacion,
            'modo_edicion': True,
        }
    )


def _donacion_tiene_registros_dependientes(donacion):
    """
    Una donación solo puede eliminarse mientras esté "limpia": sin nada
    registrado todavía en las etapas posteriores. Una vez que existe
    cualquiera de estos registros, borrar la donación se llevaría en
    cascada ese historial (código de barra padre, tamizajes, laboratorio,
    etc.), así que se bloquea en vez de permitir el borrado.
    """
    from produccion.models import CodigoBarraPadre
    from rechazos.models import RechazoDonante
    from laboratorio.models import (
        LaboratorioInmunohematologia,
        LaboratorioInmunoserologia,
        TamizajeSerologico,
        RectificarGrupoSanguineo,
    )

    modelos_dependientes = (
        CitacionDonante,
        TamizajePreLaboratorio,
        TamizajeClinica,
        Extraccion,
        CodigoBarraPadre,
        RechazoDonante,
        LaboratorioInmunohematologia,
        LaboratorioInmunoserologia,
        TamizajeSerologico,
        RectificarGrupoSanguineo,
    )

    return any(
        modelo.objects.filter(donacion_fk=donacion).exists()
        for modelo in modelos_dependientes
    )


@login_required
@requiere_permiso('procesos:donacion_crear')
def donacion_eliminar(request, donacion_id):
    donacion = get_object_or_404(Donacion, id=donacion_id)

    if request.method == 'POST':
        if _donacion_tiene_registros_dependientes(donacion):
            messages.error(
                request,
                "No se puede eliminar: esta donación ya tiene registros asociados "
                "(código de barra padre, citación, tamizajes, extracción o laboratorio)."
            )
        else:
            donacion.delete()
            messages.success(request, "Donación eliminada correctamente.")

    return redirect('procesos:donacion_listar')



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
def tamizaje_pre_editar(request, tamizaje_id):
    """Edita un TamizajePreLaboratorio ya registrado usando filter().update() (Pattern 28)."""
    tamizaje = get_object_or_404(TamizajePreLaboratorio, id=tamizaje_id)
    donacion = get_object_or_404(
        Donacion.objects.select_related('donante_fk', 'etapa_fk', 'estado_donacion_fk'),
        id=tamizaje.donacion_fk_id
    )
    nombre_etapa = "TAMIZAJE PRE-LABORATORIAL"

    if request.method == 'POST':
        form = TamizajePreLaboratorioForm(request.POST, instance=tamizaje)
        if form.is_valid():
            cd = form.cleaned_data
            TamizajePreLaboratorio.objects.filter(pk=tamizaje.pk).update(
                fecha_registro=cd['fecha_registro'],
                hematocrito=cd['hematocrito'],
                hemoglobina=cd['hemoglobina'],
                sulfato_cobre=cd['sulfato_cobre'],
                numero_muestras=cd['numero_muestras'],
                grupo_sanguineo_fk=cd['grupo_sanguineo_fk'],
                resultado_dudoso=cd['resultado_dudoso'],
            )
            messages.success(request, "Tamizaje Pre-Laboratorial actualizado correctamente.")
            return redirect('procesos:tamizaje_pre_registrados')
        else:
            messages.error(request, "Revise los datos del formulario.")
    else:
        form = TamizajePreLaboratorioForm(instance=tamizaje)

    etapa_actual_rechazo = Etapa.objects.filter(nombre=nombre_etapa).first()
    return render(request, 'procesos/tamizaje_pre_form.html', {
        'form': form,
        'donacion': donacion,
        'nombre_etapa': nombre_etapa,
        'etapa_actual_rechazo': etapa_actual_rechazo,
        'es_edicion': True,
    })


@login_required
def tamizaje_pre_eliminar(request, tamizaje_id):
    """POST: elimina el tamizaje y revierte la etapa a HABILITADA."""
    if request.method != 'POST':
        return redirect('procesos:tamizaje_pre_registrados')

    tamizaje = get_object_or_404(TamizajePreLaboratorio, id=tamizaje_id)
    donacion = tamizaje.donacion_fk

    try:
        with transaction.atomic():
            from procesos.services.flujo_donacion import revertir_etapa
            revertir_etapa(donacion, "TAMIZAJE PRE-LABORATORIAL")
            tamizaje.delete()
        messages.warning(
            request,
            f"Tamizaje Pre-Laboratorial eliminado. La donación vuelve a la lista de pendientes."
        )
    except ValidationError as e:
        messages.error(request, e.messages[0] if hasattr(e, 'messages') else str(e))
    except Exception as e:
        messages.error(request, f"Error al eliminar: {str(e)}")

    return redirect('procesos:tamizaje_pre_registrados')


@login_required
def tamizaje_clinico_editar(request, tamizaje_id):
    """Edita un TamizajeClinica ya registrado usando filter().update() (Pattern 28)."""
    tamizaje = get_object_or_404(TamizajeClinica, id=tamizaje_id)
    donacion = get_object_or_404(
        Donacion.objects.select_related('donante_fk', 'etapa_fk', 'estado_donacion_fk'),
        id=tamizaje.donacion_fk_id
    )
    nombre_etapa = "TAMIZAJE CLINICO"

    if request.method == 'POST':
        form = TamizajeClinicaForm(request.POST, instance=tamizaje)
        if form.is_valid():
            cd = form.cleaned_data
            TamizajeClinica.objects.filter(pk=tamizaje.pk).update(
                fecha_registro=cd['fecha_registro'],
                cuestionario_fk=cd['cuestionario_fk'],
                ha_donado_antes=cd['ha_donado_antes'],
                en_el_banco_sangre=cd['en_el_banco_sangre'],
                fecha_de_esa_donacion=cd.get('fecha_de_esa_donacion'),
                apariencia=cd.get('apariencia', ''),
                inspeccion_brazos=cd.get('inspeccion_brazos', ''),
                actividad_arriesgada=cd['actividad_arriesgada'],
                temperatura_donante=cd.get('temperatura_donante'),
                peso=cd.get('peso'),
                talla=cd.get('talla'),
                pulso=cd.get('pulso'),
                presion_arterial_sistolica=cd.get('presion_arterial_sistolica'),
                presion_diastolica=cd.get('presion_diastolica'),
                comentario=cd.get('comentario', ''),
            )
            messages.success(request, "Tamizaje Clínico actualizado correctamente.")
            return redirect('procesos:tamizaje_clinico_registrados')
        else:
            messages.error(request, "Revise los datos del formulario.")
    else:
        form = TamizajeClinicaForm(instance=tamizaje)

    etapa_actual_rechazo = Etapa.objects.filter(nombre=nombre_etapa).first()
    return render(request, 'procesos/tamizaje_clinico_form.html', {
        'form': form,
        'donacion': donacion,
        'nombre_etapa': nombre_etapa,
        'etapa_actual_rechazo': etapa_actual_rechazo,
        'es_edicion': True,
    })


@login_required
def tamizaje_clinico_eliminar(request, tamizaje_id):
    """POST: elimina el tamizaje clínico y revierte la etapa a HABILITADA."""
    if request.method != 'POST':
        return redirect('procesos:tamizaje_clinico_registrados')

    tamizaje = get_object_or_404(TamizajeClinica, id=tamizaje_id)
    donacion = tamizaje.donacion_fk

    try:
        with transaction.atomic():
            from procesos.services.flujo_donacion import revertir_etapa
            revertir_etapa(donacion, "TAMIZAJE CLINICO")
            tamizaje.delete()
        messages.warning(
            request,
            "Tamizaje Clínico eliminado. La donación vuelve a la lista de pendientes."
        )
    except ValidationError as e:
        messages.error(request, e.messages[0] if hasattr(e, 'messages') else str(e))
    except Exception as e:
        messages.error(request, f"Error al eliminar: {str(e)}")

    return redirect('procesos:tamizaje_clinico_registrados')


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


def _extraccion_tiene_registros_dependientes(extraccion):
    """
    Una extracción solo puede eliminarse mientras no tenga nada registrado en
    las etapas posteriores del flujo (laboratorio, tamizaje serológico,
    producción/fraccionamiento) — borrar dejaría ese historial sin la
    extracción que lo origina.
    """
    from laboratorio.models import (
        LaboratorioInmunohematologia,
        LaboratorioInmunoserologia,
        TamizajeSerologico,
        RectificarGrupoSanguineo,
    )
    from produccion.models import Produccion, CodigoBarraPadre

    if TamizajeSerologico.objects.filter(extraccion_fk=extraccion).exists():
        return True

    donacion = extraccion.donacion_fk
    if not donacion:
        return False

    if LaboratorioInmunohematologia.objects.filter(donacion_fk=donacion).exists():
        return True
    if LaboratorioInmunoserologia.objects.filter(donacion_fk=donacion).exists():
        return True
    if RectificarGrupoSanguineo.objects.filter(donacion_fk=donacion).exists():
        return True

    codigo_padre = CodigoBarraPadre.objects.filter(donacion_fk=donacion).first()
    if codigo_padre and Produccion.objects.filter(codigo_barra_padre_fk=codigo_padre).exists():
        return True

    return False


@login_required
def extraccion_editar(request, pk):
    extraccion = get_object_or_404(
        Extraccion.objects.select_related(
            "donacion_fk", "donacion_fk__donante_fk",
            "donacion_fk__etapa_fk", "donacion_fk__estado_donacion_fk",
        ),
        pk=pk
    )
    donacion = extraccion.donacion_fk

    if request.method == "POST":
        form = ExtraccionForm(request.POST, instance=extraccion)

        # Extraccion.clean() exige que la etapa EXTRACCION esté HABILITADA en
        # CADA guardado (a diferencia de Donacion.clean(), que solo valida al
        # crear). Como toda extracción histórica ya dejó esa etapa en
        # COMPLETADA, form.is_valid() fallaría siempre por ese chequeo aunque
        # los datos sean correctos. donacion_fk no es un campo del form, así
        # que anularlo en el instance solo durante la validación evita ese
        # ValidationError espurio sin tocar el modelo; is_valid() solo pasa a
        # depender de los campos que sí se están editando. Se restaura antes
        # de persistir. El guardado real usa filter().update() para no volver
        # a disparar full_clean() del modelo (mismo patrón que ya usa el
        # proyecto para InventarioUnidad).
        donacion_original = extraccion.donacion_fk
        form.instance.donacion_fk = None
        es_valido = form.is_valid()
        form.instance.donacion_fk = donacion_original

        if es_valido:
            Extraccion.objects.filter(pk=extraccion.pk).update(**form.cleaned_data)
            messages.success(request, "Extracción actualizada correctamente.")
            return redirect("procesos:extraccion_registrados")
        else:
            messages.error(request, "Revise los datos del formulario.")
    else:
        form = ExtraccionForm(instance=extraccion)

    return render(
        request,
        "procesos/extraccion_form.html",
        {
            "form": form,
            "donacion": donacion,
            "nombre_etapa": "EXTRACCION",
            "modo_edicion": True,
        }
    )


@login_required
def extraccion_eliminar(request, pk):
    extraccion = get_object_or_404(Extraccion, pk=pk)

    if request.method == "POST":
        if _extraccion_tiene_registros_dependientes(extraccion):
            messages.error(
                request,
                "No se puede eliminar: esta extracción ya tiene registros "
                "posteriores (laboratorio, tamizaje serológico o producción)."
            )
        else:
            extraccion.delete()
            messages.success(request, "Extracción eliminada correctamente.")

    return redirect("procesos:extraccion_registrados")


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
@requiere_permiso('procesos:citacion_listar')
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
@requiere_permiso('procesos:citacion_listar')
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

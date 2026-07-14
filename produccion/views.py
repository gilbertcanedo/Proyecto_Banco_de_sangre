
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from panel.utils.permisos import requiere_permiso
from django.core.exceptions import ValidationError
from django.http import JsonResponse
from django.shortcuts import render, redirect, get_object_or_404

from procesos.models import Donacion
from produccion.forms import CodigoBarraPadreForm
from produccion.models import CodigoBarraPadre
from produccion.services.produccion_service import (generar_codigo_barra_padre,generar_codigo_barra_padre_automatico)
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, get_object_or_404

from produccion.models import CodigoBarraPadre, Produccion, BolsaHija
from procesos.models import DonacionEtapaControl


@login_required
@requiere_permiso('produccion:codigo_barra_padre_listar')
def codigo_barra_padre_crear(request, donacion_id):
    donacion = get_object_or_404(Donacion, id=donacion_id)

    codigo_existente = CodigoBarraPadre.objects.filter(
        donacion_fk=donacion
    ).first()

    if codigo_existente:
        messages.info(
            request,
            "Esta donación ya tiene código de barra padre registrado."
        )
        return redirect(
            'procesos:donacion_dashboard',
            donacion_id=donacion.id
        )

    if request.method == 'POST':
        codigo = request.POST.get("codigo", "").strip()

        if not codigo:
            messages.error(
                request,
                "Debe ingresar o generar un código de barra padre."
            )
        else:
            try:
                generar_codigo_barra_padre(
                    donacion=donacion,
                    codigo=codigo
                )

                messages.success(
                    request,
                    "Código de barra padre registrado correctamente."
                )

                return redirect(
                    'procesos:donacion_dashboard',
                    donacion_id=donacion.id
                )

            except ValidationError as e:
                messages.error(request, e.messages[0])

            except Exception as e:
                messages.error(request, str(e))

    form = CodigoBarraPadreForm()

    return render(
        request,
        'produccion/codigo_barra_padre_form.html',
        {
            'form': form,
            'donacion': donacion
        }
    )


@login_required
def generar_codigo_barra_padre_ajax(request):
    try:
        codigo = generar_codigo_barra_padre_automatico()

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
@requiere_permiso('produccion:codigo_barra_padre_listar')
def codigo_barra_padre_listar(request):
    codigos = CodigoBarraPadre.objects.select_related(
        'donacion_fk',
        'donacion_fk__donante_fk',
        'donacion_fk__tipo_donacion_fk',
        'donacion_fk__centro_donacion_fk',
        'donacion_fk__etapa_fk',
        'donacion_fk__estado_donacion_fk',
    ).order_by('-id')

    return render(
        request,
        'produccion/codigo_barra_padre_list.html',
        {
            'codigos': codigos
        }
    )


@login_required
@requiere_permiso('produccion:codigo_barra_padre_listar')
def codigo_barra_padre_editar(request, codigo_id):
    codigo = get_object_or_404(
        CodigoBarraPadre.objects.select_related(
            "donacion_fk",
            "donacion_fk__donante_fk",
        ),
        id=codigo_id
    )

    if request.method == "POST":
        form = CodigoBarraPadreForm(request.POST, instance=codigo)

        if form.is_valid():
            try:
                form.save()
                messages.success(
                    request,
                    "Código de barra padre actualizado correctamente."
                )
                return redirect("produccion:codigo_barra_padre_listar")

            except ValidationError as e:
                messages.error(request, e.messages[0])

            except Exception as e:
                messages.error(request, str(e))
        else:
            messages.error(request, "Revise los datos del formulario.")
    else:
        form = CodigoBarraPadreForm(instance=codigo)

    return render(
        request,
        "produccion/codigo_barra_padre_editar.html",
        {
            "form": form,
            "codigo": codigo,
            "donacion": codigo.donacion_fk,
        }
    )


@login_required
@requiere_permiso('produccion:codigo_barra_padre_listar')
def codigo_barra_padre_eliminar(request, codigo_id):
    codigo = get_object_or_404(CodigoBarraPadre, id=codigo_id)

    if request.method == "POST":
        if Produccion.objects.filter(codigo_barra_padre_fk=codigo).exists():
            messages.error(
                request,
                "No se puede eliminar: ya existe Producción/Fraccionamiento "
                "registrado para este código."
            )
        else:
            codigo.delete()
            messages.success(
                request,
                "Código de barra padre eliminado correctamente."
            )

    return redirect("produccion:codigo_barra_padre_listar")


@login_required
@requiere_permiso('produccion:codigo_barra_padre_listar')
def codigo_barra_padre_reimprimir(request, codigo_id):
    codigo = get_object_or_404(
        CodigoBarraPadre.objects.select_related(
            'donacion_fk',
            'donacion_fk__donante_fk',
            'donacion_fk__etapa_fk',
            'donacion_fk__estado_donacion_fk',
        ),
        id=codigo_id
    )

    return render(
        request,
        'produccion/codigo_barra_padre_reimprimir.html',
        {
            'codigo': codigo,
            'donacion': codigo.donacion_fk
        }
    )


# ---------------------------------------------------------------------------
# PRODUCCION / FRACCIONAMIENTO - FASE 1
#
# Esta fase solo cubre la pantalla visual: panel de búsqueda, encabezado de
# la donación, lista temporal de hemocomponentes (manejada 100% en el
# navegador) y el formulario de captura. Todavía NO crea registros de
# Produccion ni BolsaHija — eso se conecta en una fase posterior reutilizando
# crear_produccion()/crear_bolsa_hija() de produccion_service.py, que ya
# existen y no fue necesario modificar.
# ---------------------------------------------------------------------------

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
@requiere_permiso('produccion:fraccionamiento_panel')
def fraccionamiento_panel(request):
    nombre_etapa = "FRACCIONAMIENTO"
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
        "produccion/fraccionamiento_panel.html",
        {
            "pendientes": pendientes,
            "nombre_etapa": nombre_etapa,
            "limite": limite,
            "limites_pendientes": LIMITES_PENDIENTES,
        }
    )


@login_required
def fraccionamiento_buscar_codigo(request):
    codigo = request.GET.get("codigo", "").strip()
    nombre_etapa = "FRACCIONAMIENTO"

    if not codigo:
        return JsonResponse({
            "ok": False,
            "error": "Debe ingresar o escanear un código de barra padre."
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
            "error": "El código de barra padre no es válido. No pertenece a ninguna donación registrada."
        }, status=404)

    donacion = codigo_padre.donacion_fk

    if Produccion.objects.filter(codigo_barra_padre_fk=codigo_padre).exists():
        return JsonResponse({
            "ok": False,
            "ya_existe": True,
            "error": "Ya existe Producción registrada para este código de barra padre.",
            "donacion_id": donacion.id,
            "listado_url": "/produccion/fraccionamiento/registrados/"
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
        "redirect_url": f"/produccion/fraccionamiento/{codigo_padre.id}/registro/",
        "donacion_id": donacion.id,
        "codigo": codigo_padre.codigo
    })


@login_required
@requiere_permiso('produccion:fraccionamiento_panel')
def fraccionamiento_form(request, codigo_id):
    from procesos.models import Extraccion, TamizajePreLaboratorio
    from laboratorio.models import LaboratorioInmunohematologia
    from productos.models import TipoHemocomponente, VarianteHemocomponente, Volumen

    codigo_padre = get_object_or_404(
        CodigoBarraPadre.objects.select_related(
            "donacion_fk",
            "donacion_fk__donante_fk",
            "donacion_fk__etapa_fk",
            "donacion_fk__estado_donacion_fk",
        ),
        id=codigo_id
    )

    donacion = codigo_padre.donacion_fk
    nombre_etapa = "FRACCIONAMIENTO"

    control = DonacionEtapaControl.objects.filter(
        donacion_fk=donacion,
        etapa_fk__nombre=nombre_etapa
    ).first()

    if not control or control.estado != "HABILITADA":
        messages.error(
            request,
            f"La donación no está habilitada para {nombre_etapa}. Etapa actual: {donacion.etapa_fk}."
        )
        return redirect("produccion:fraccionamiento_panel")

    if Produccion.objects.filter(codigo_barra_padre_fk=codigo_padre).exists():
        messages.info(
            request,
            "Ya existe Producción registrada para este código de barra padre."
        )
        return redirect("produccion:fraccionamiento_listar")

    extraccion = Extraccion.objects.filter(donacion_fk=donacion).first()

    laboratorio_inmuno = LaboratorioInmunohematologia.objects.filter(
        donacion_fk=donacion
    ).select_related("grupo_sanguineo_fk").order_by("-id").first()

    tamizaje_pre = TamizajePreLaboratorio.objects.filter(
        donacion_fk=donacion
    ).select_related("grupo_sanguineo_fk").first()

    grupo_sanguineo = None
    if laboratorio_inmuno and laboratorio_inmuno.grupo_sanguineo_fk:
        grupo_sanguineo = laboratorio_inmuno.grupo_sanguineo_fk
    elif tamizaje_pre and tamizaje_pre.grupo_sanguineo_fk:
        grupo_sanguineo = tamizaje_pre.grupo_sanguineo_fk

    tipos_hemocomponente = TipoHemocomponente.objects.all().order_by("codigo")
    variantes_hemocomponente = VarianteHemocomponente.objects.select_related(
        "tipo_hemocomponente_fk"
    ).order_by("tipo_hemocomponente_fk__codigo", "sufijo")
    volumenes = Volumen.objects.all().order_by("cantidad")

    variantes_por_tipo = {}
    for variante in variantes_hemocomponente:
        variantes_por_tipo.setdefault(
            str(variante.tipo_hemocomponente_fk_id), []
        ).append({
            "id": variante.id,
            "sufijo": variante.sufijo,
            "descripcion": variante.descripcion or "",
        })

    return render(
        request,
        "produccion/fraccionamiento_form.html",
        {
            "codigo_padre": codigo_padre,
            "donacion": donacion,
            "extraccion": extraccion,
            "grupo_sanguineo": grupo_sanguineo,
            "tipos_hemocomponente": tipos_hemocomponente,
            "volumenes": volumenes,
            "variantes_por_tipo": variantes_por_tipo,
            "nombre_etapa": nombre_etapa,
        }
    )


@login_required
@requiere_permiso('produccion:fraccionamiento_listar')
def fraccionamiento_listar(request):
    from procesos.models import Extraccion, TamizajePreLaboratorio
    from laboratorio.models import LaboratorioInmunohematologia

    if request.GET.get("creada"):
        total_bolsas = request.GET.get("total_bolsas", "0")
        messages.success(
            request,
            f"Producción registrada correctamente con {total_bolsas} bolsa(s) hija(s)."
        )

    fecha_inicio = request.GET.get("fecha_inicio")
    fecha_fin = request.GET.get("fecha_fin")

    producciones = Produccion.objects.select_related(
        "codigo_barra_padre_fk",
        "codigo_barra_padre_fk__donacion_fk",
        "codigo_barra_padre_fk__donacion_fk__donante_fk",
    ).prefetch_related(
        "bolsahija_set"
    ).order_by("-id")

    if fecha_inicio:
        producciones = producciones.filter(
            bolsahija__fecha_fraccionamiento__gte=fecha_inicio
        ).distinct()

    if fecha_fin:
        producciones = producciones.filter(
            bolsahija__fecha_fraccionamiento__lte=fecha_fin
        ).distinct()

    filas = []

    for produccion in producciones:
        donacion = produccion.codigo_barra_padre_fk.donacion_fk

        bolsas = list(produccion.bolsahija_set.all())

        extraccion = Extraccion.objects.filter(donacion_fk=donacion).first()

        tamizaje_pre = TamizajePreLaboratorio.objects.filter(
            donacion_fk=donacion
        ).select_related("grupo_sanguineo_fk").first()

        laboratorio_inmuno = LaboratorioInmunohematologia.objects.filter(
            donacion_fk=donacion
        ).select_related("grupo_sanguineo_fk").order_by("-id").first()

        grupo_sanguineo = None
        if laboratorio_inmuno and laboratorio_inmuno.grupo_sanguineo_fk:
            grupo_sanguineo = laboratorio_inmuno.grupo_sanguineo_fk
        elif tamizaje_pre and tamizaje_pre.grupo_sanguineo_fk:
            grupo_sanguineo = tamizaje_pre.grupo_sanguineo_fk

        fechas_fraccionamiento = [b.fecha_fraccionamiento for b in bolsas if b.fecha_fraccionamiento]
        fecha_fraccionamiento = min(fechas_fraccionamiento) if fechas_fraccionamiento else None

        if not bolsas:
            estado_general = "SIN BOLSAS"
        elif any(b.resultado == "RECHAZADO" for b in bolsas):
            estado_general = "CON RECHAZOS"
        elif any(b.resultado == "PENDIENTE" for b in bolsas):
            estado_general = "CON PENDIENTES"
        else:
            estado_general = "CONCLUIDO"

        filas.append({
            "produccion": produccion,
            "codigo_padre": produccion.codigo_barra_padre_fk,
            "numero_extraccion": extraccion.codigo_unico if extraccion else "-",
            "codigo_donante": donacion.donante_fk.codigo_donante if donacion.donante_fk else "-",
            "grupo_sanguineo": grupo_sanguineo,
            "fecha_fraccionamiento": fecha_fraccionamiento,
            "cantidad_bolsas": len(bolsas),
            "estado_general": estado_general,
        })

    return render(
        request,
        "produccion/fraccionamiento_list.html",
        {
            "filas": filas,
            "fecha_inicio": fecha_inicio,
            "fecha_fin": fecha_fin,
        }
    )


@login_required
def fraccionamiento_verificar_codigo_hijo(request):
    from productos.models import VarianteHemocomponente
    from produccion.services.produccion_service import (
        generar_codigo_hijo,
        codigo_hijo_disponible,
    )

    codigo_padre_id = request.GET.get("codigo_padre_id")
    variante_id = request.GET.get("variante_id")

    if not codigo_padre_id or not variante_id:
        return JsonResponse({
            "ok": False,
            "error": "Debe seleccionar Tipo Hemocomponente y Variante."
        }, status=400)

    codigo_padre = CodigoBarraPadre.objects.filter(id=codigo_padre_id).first()

    if not codigo_padre:
        return JsonResponse({
            "ok": False,
            "error": "Código de barra padre no válido."
        }, status=404)

    variante = VarianteHemocomponente.objects.filter(id=variante_id).first()

    if not variante:
        return JsonResponse({
            "ok": False,
            "error": "Variante de hemocomponente no válida."
        }, status=404)

    codigo_hijo = generar_codigo_hijo(codigo_padre.codigo, variante.sufijo)

    return JsonResponse({
        "ok": True,
        "codigo_hijo": codigo_hijo,
        "disponible": codigo_hijo_disponible(codigo_hijo),
    })


@login_required
@requiere_permiso('produccion:fraccionamiento_panel')
def fraccionamiento_registrar(request, codigo_id):
    import json
    from produccion.services.produccion_service import registrar_fraccionamiento_completo

    if request.method != "POST":
        return JsonResponse({
            "ok": False,
            "error": "Método no permitido."
        }, status=405)

    codigo_padre = get_object_or_404(CodigoBarraPadre, id=codigo_id)

    try:
        bolsas_data = json.loads(request.POST.get("bolsas") or "[]")
    except ValueError:
        return JsonResponse({
            "ok": False,
            "error": "No se pudo interpretar la información de las bolsas enviadas."
        }, status=400)

    try:
        produccion, bolsas_creadas = registrar_fraccionamiento_completo(
            codigo_barra_padre=codigo_padre,
            bolsas_data=bolsas_data,
        )
    except ValidationError as e:
        return JsonResponse({
            "ok": False,
            "error": e.messages[0]
        }, status=400)
    except ValueError as e:
        return JsonResponse({
            "ok": False,
            "error": str(e)
        }, status=400)
    except Exception as e:
        return JsonResponse({
            "ok": False,
            "error": str(e)
        }, status=400)

    return JsonResponse({
        "ok": True,
        "produccion_id": produccion.id,
        "total_bolsas": len(bolsas_creadas),
        "redirect_url": f"/procesos/donaciones/{codigo_padre.donacion_fk_id}/dashboard/"
    })


# ---------------------------------------------------------------------------
# EDICIÓN / ADMINISTRACIÓN DE PRODUCCIÓN Y BOLSAS HIJA
# ---------------------------------------------------------------------------

def _leer_datos_bolsa_desde_post(request):
    import json

    volumen_nuevo_raw = request.POST.get("volumen_nuevo")
    volumen_nuevo = None

    if volumen_nuevo_raw:
        try:
            volumen_nuevo = json.loads(volumen_nuevo_raw)
        except ValueError:
            volumen_nuevo = None

    return {
        "variante_hemocomponente_id": request.POST.get("variante_hemocomponente_id") or None,
        "grupo_sanguineo_id": request.POST.get("grupo_sanguineo_id") or None,
        "volumen_id": request.POST.get("volumen_id") or None,
        "volumen_nuevo": volumen_nuevo,
        "fecha_fraccionamiento": request.POST.get("fecha_fraccionamiento") or None,
        "hora_fraccionamiento": request.POST.get("hora_fraccionamiento") or None,
        "dias_vencimiento": request.POST.get("dias_vencimiento") or None,
        "fecha_vencimiento": request.POST.get("fecha_vencimiento") or None,
        "hora_vencimiento": request.POST.get("hora_vencimiento") or None,
        "resultado": request.POST.get("resultado") or None,
        "descarte": request.POST.get("descarte") == "true",
    }


def _serializar_bolsa(bolsa_hija, estado_inventario=None):
    return {
        "id": bolsa_hija.id,
        "codigo_hijo": bolsa_hija.codigo_hijo,
        "tipo_hemocomponente": str(bolsa_hija.tipo_hemocomponente_fk),
        "tipo_hemocomponente_id": bolsa_hija.tipo_hemocomponente_fk_id,
        "variante": str(bolsa_hija.variante_hemocomponente_fk) if bolsa_hija.variante_hemocomponente_fk else "-",
        "variante_id": bolsa_hija.variante_hemocomponente_fk_id,
        "sufijo": bolsa_hija.variante_hemocomponente_fk.sufijo if bolsa_hija.variante_hemocomponente_fk else "-",
        "grupo_sanguineo_id": bolsa_hija.id_grupo_sanguineo_id,
        "grupo_sanguineo": str(bolsa_hija.id_grupo_sanguineo) if bolsa_hija.id_grupo_sanguineo_id else "-",
        "volumen": str(bolsa_hija.volumen_fk),
        "volumen_id": bolsa_hija.volumen_fk_id,
        "fecha_fraccionamiento": bolsa_hija.fecha_fraccionamiento.isoformat() if bolsa_hija.fecha_fraccionamiento else "",
        "hora_fraccionamiento": bolsa_hija.hora_fraccionamiento.strftime("%H:%M") if bolsa_hija.hora_fraccionamiento else "",
        "dias_vencimiento": bolsa_hija.dias_vencimiento,
        "fecha_vencimiento": bolsa_hija.fecha_vencimiento.isoformat() if bolsa_hija.fecha_vencimiento else "",
        "hora_vencimiento": bolsa_hija.hora_vencimiento.strftime("%H:%M") if bolsa_hija.hora_vencimiento else "",
        "resultado": bolsa_hija.resultado,
        "descarte": bolsa_hija.descarte,
        "estado_inventario": estado_inventario or "-",
    }


@login_required
@requiere_permiso('produccion:fraccionamiento_panel')
def fraccionamiento_editar(request, produccion_id):
    from procesos.models import Extraccion, TamizajePreLaboratorio
    from laboratorio.models import LaboratorioInmunohematologia
    from productos.models import TipoHemocomponente, VarianteHemocomponente, Volumen
    from inventario.models import InventarioUnidad
    from rechazos.models import MotivoBaja

    produccion = get_object_or_404(
        Produccion.objects.select_related(
            "codigo_barra_padre_fk",
            "codigo_barra_padre_fk__donacion_fk",
            "codigo_barra_padre_fk__donacion_fk__donante_fk",
        ),
        id=produccion_id
    )

    codigo_padre = produccion.codigo_barra_padre_fk
    donacion = codigo_padre.donacion_fk

    extraccion = Extraccion.objects.filter(donacion_fk=donacion).first()

    laboratorio_inmuno = LaboratorioInmunohematologia.objects.filter(
        donacion_fk=donacion
    ).select_related("grupo_sanguineo_fk").order_by("-id").first()

    tamizaje_pre = TamizajePreLaboratorio.objects.filter(
        donacion_fk=donacion
    ).select_related("grupo_sanguineo_fk").first()

    grupo_sanguineo = None
    if laboratorio_inmuno and laboratorio_inmuno.grupo_sanguineo_fk:
        grupo_sanguineo = laboratorio_inmuno.grupo_sanguineo_fk
    elif tamizaje_pre and tamizaje_pre.grupo_sanguineo_fk:
        grupo_sanguineo = tamizaje_pre.grupo_sanguineo_fk

    bolsas = BolsaHija.objects.filter(
        produccion_fk=produccion
    ).select_related(
        "tipo_hemocomponente_fk",
        "variante_hemocomponente_fk",
        "volumen_fk",
        "id_grupo_sanguineo",
    ).order_by("id")

    estados_inventario = {
        iu.bolsa_hija_fk_id: iu.estado_inventario_fk.nombre_estado
        for iu in InventarioUnidad.objects.filter(
            bolsa_hija_fk__produccion_fk=produccion
        ).select_related("estado_inventario_fk")
    }

    bolsas_json = [
        _serializar_bolsa(b, estados_inventario.get(b.id))
        for b in bolsas
    ]

    filas_bolsas = [
        {"bolsa": b, "estado_inventario": estados_inventario.get(b.id, "-")}
        for b in bolsas
    ]

    tipos_hemocomponente = TipoHemocomponente.objects.all().order_by("codigo")
    volumenes = Volumen.objects.all().order_by("cantidad")
    motivos_baja = MotivoBaja.objects.all().order_by("nombre")

    variantes_por_tipo = {}
    for variante in VarianteHemocomponente.objects.select_related("tipo_hemocomponente_fk"):
        variantes_por_tipo.setdefault(str(variante.tipo_hemocomponente_fk_id), []).append({
            "id": variante.id,
            "sufijo": variante.sufijo,
            "descripcion": variante.descripcion or "",
        })

    return render(
        request,
        "produccion/fraccionamiento_editar.html",
        {
            "produccion": produccion,
            "codigo_padre": codigo_padre,
            "donacion": donacion,
            "extraccion": extraccion,
            "grupo_sanguineo": grupo_sanguineo,
            "bolsas": bolsas,
            "filas_bolsas": filas_bolsas,
            "bolsas_json": bolsas_json,
            "tipos_hemocomponente": tipos_hemocomponente,
            "volumenes": volumenes,
            "motivos_baja": motivos_baja,
            "variantes_por_tipo": variantes_por_tipo,
        }
    )


@login_required
@requiere_permiso('produccion:fraccionamiento_panel')
def bolsa_hija_agregar_ajax(request, produccion_id):
    from produccion.services.produccion_service import agregar_bolsa_hija_a_produccion
    from inventario.models import InventarioUnidad

    if request.method != "POST":
        return JsonResponse({"ok": False, "error": "Método no permitido."}, status=405)

    produccion = get_object_or_404(Produccion, id=produccion_id)
    datos = _leer_datos_bolsa_desde_post(request)
    datos["grupo_sanguineo_id"] = datos["grupo_sanguineo_id"] or request.POST.get("grupo_sanguineo_id")

    try:
        bolsa_hija = agregar_bolsa_hija_a_produccion(produccion, datos)
    except (ValidationError, ValueError) as e:
        mensaje = e.messages[0] if isinstance(e, ValidationError) else str(e)
        return JsonResponse({"ok": False, "error": mensaje}, status=400)
    except Exception as e:
        return JsonResponse({"ok": False, "error": str(e)}, status=400)

    inventario_unidad = InventarioUnidad.objects.filter(bolsa_hija_fk=bolsa_hija).select_related("estado_inventario_fk").first()

    return JsonResponse({
        "ok": True,
        "bolsa": _serializar_bolsa(
            bolsa_hija,
            inventario_unidad.estado_inventario_fk.nombre_estado if inventario_unidad else None
        )
    })


@login_required
@requiere_permiso('produccion:fraccionamiento_panel')
def bolsa_hija_editar_ajax(request, bolsa_id):
    from produccion.services.produccion_service import actualizar_bolsa_hija
    from inventario.models import InventarioUnidad
    from rechazos.models import MotivoBaja

    if request.method != "POST":
        return JsonResponse({"ok": False, "error": "Método no permitido."}, status=405)

    bolsa_hija = get_object_or_404(BolsaHija, id=bolsa_id)
    datos = _leer_datos_bolsa_desde_post(request)

    motivo_baja_id = request.POST.get("motivo_baja_id")
    if motivo_baja_id:
        datos["motivo_baja"] = MotivoBaja.objects.filter(id=motivo_baja_id).first()
    datos["observacion_rechazo"] = request.POST.get("observacion_rechazo", "")

    try:
        bolsa_hija = actualizar_bolsa_hija(bolsa_hija, datos)
    except (ValidationError, ValueError) as e:
        mensaje = e.messages[0] if isinstance(e, ValidationError) else str(e)
        return JsonResponse({"ok": False, "error": mensaje}, status=400)
    except Exception as e:
        return JsonResponse({"ok": False, "error": str(e)}, status=400)

    inventario_unidad = InventarioUnidad.objects.filter(bolsa_hija_fk=bolsa_hija).select_related("estado_inventario_fk").first()

    return JsonResponse({
        "ok": True,
        "bolsa": _serializar_bolsa(
            bolsa_hija,
            inventario_unidad.estado_inventario_fk.nombre_estado if inventario_unidad else None
        )
    })


@login_required
@requiere_permiso('produccion:fraccionamiento_panel')
def bolsa_hija_rechazar_ajax(request, bolsa_id):
    from produccion.services.produccion_service import rechazar_bolsa_hija
    from inventario.models import InventarioUnidad
    from rechazos.models import MotivoBaja

    if request.method != "POST":
        return JsonResponse({"ok": False, "error": "Método no permitido."}, status=405)

    bolsa_hija = get_object_or_404(BolsaHija, id=bolsa_id)

    motivo_baja_id = request.POST.get("motivo_baja_id")
    motivo_baja = MotivoBaja.objects.filter(id=motivo_baja_id).first() if motivo_baja_id else None
    observacion = request.POST.get("observacion", "")

    try:
        bolsa_hija = rechazar_bolsa_hija(
            bolsa_hija,
            motivo_baja=motivo_baja,
            observacion=observacion,
        )
    except (ValidationError, ValueError) as e:
        mensaje = e.messages[0] if isinstance(e, ValidationError) else str(e)
        return JsonResponse({"ok": False, "error": mensaje}, status=400)
    except Exception as e:
        return JsonResponse({"ok": False, "error": str(e)}, status=400)

    inventario_unidad = InventarioUnidad.objects.filter(bolsa_hija_fk=bolsa_hija).select_related("estado_inventario_fk").first()

    return JsonResponse({
        "ok": True,
        "bolsa": _serializar_bolsa(
            bolsa_hija,
            inventario_unidad.estado_inventario_fk.nombre_estado if inventario_unidad else None
        )
    })


@login_required
@requiere_permiso('produccion:fraccionamiento_panel')
def bolsa_hija_eliminar_ajax(request, bolsa_id):
    from produccion.services.produccion_service import eliminar_bolsa_hija

    if request.method != "POST":
        return JsonResponse({"ok": False, "error": "Método no permitido."}, status=405)

    bolsa_hija = get_object_or_404(BolsaHija, id=bolsa_id)

    try:
        eliminar_bolsa_hija(bolsa_hija)
    except ValueError as e:
        return JsonResponse({"ok": False, "error": str(e)}, status=400)
    except Exception as e:
        return JsonResponse({"ok": False, "error": str(e)}, status=400)

    return JsonResponse({"ok": True})


@login_required
@requiere_permiso('produccion:fraccionamiento_listar')
def fraccionamiento_detalle(request, produccion_id):
    from procesos.models import Extraccion, TamizajePreLaboratorio
    from laboratorio.models import LaboratorioInmunohematologia
    from inventario.models import InventarioUnidad

    produccion = get_object_or_404(
        Produccion.objects.select_related(
            "codigo_barra_padre_fk",
            "codigo_barra_padre_fk__donacion_fk",
            "codigo_barra_padre_fk__donacion_fk__donante_fk",
        ),
        id=produccion_id
    )

    codigo_padre = produccion.codigo_barra_padre_fk
    donacion = codigo_padre.donacion_fk

    extraccion = Extraccion.objects.filter(donacion_fk=donacion).first()

    laboratorio_inmuno = LaboratorioInmunohematologia.objects.filter(
        donacion_fk=donacion
    ).select_related("grupo_sanguineo_fk").order_by("-id").first()

    tamizaje_pre = TamizajePreLaboratorio.objects.filter(
        donacion_fk=donacion
    ).select_related("grupo_sanguineo_fk").first()

    grupo_sanguineo = None
    if laboratorio_inmuno and laboratorio_inmuno.grupo_sanguineo_fk:
        grupo_sanguineo = laboratorio_inmuno.grupo_sanguineo_fk
    elif tamizaje_pre and tamizaje_pre.grupo_sanguineo_fk:
        grupo_sanguineo = tamizaje_pre.grupo_sanguineo_fk

    bolsas = BolsaHija.objects.filter(
        produccion_fk=produccion
    ).select_related(
        "tipo_hemocomponente_fk",
        "variante_hemocomponente_fk",
        "volumen_fk",
        "id_grupo_sanguineo",
    ).order_by("id")

    estados_inventario = {
        iu.bolsa_hija_fk_id: iu.estado_inventario_fk.nombre_estado
        for iu in InventarioUnidad.objects.filter(
            bolsa_hija_fk__produccion_fk=produccion
        ).select_related("estado_inventario_fk")
    }

    filas_bolsas = [
        {"bolsa": b, "estado_inventario": estados_inventario.get(b.id, "-")}
        for b in bolsas
    ]

    return render(
        request,
        "produccion/fraccionamiento_detalle.html",
        {
            "produccion": produccion,
            "codigo_padre": codigo_padre,
            "donacion": donacion,
            "extraccion": extraccion,
            "grupo_sanguineo": grupo_sanguineo,
            "bolsas": bolsas,
            "filas_bolsas": filas_bolsas,
        }
    )



@login_required
@requiere_permiso('produccion:fraccionamiento_listar')
def bolsa_hija_etiqueta_pdf(request, bolsa_id):
    from configuracion.services.etiqueta_service import (
        obtener_datos_desde_bolsa_hija,
        generar_pdf_etiqueta_hemocomponente,
    )
    bolsa = get_object_or_404(
        BolsaHija.objects.select_related(
            "tipo_hemocomponente_fk",
            "volumen_fk",
            "id_grupo_sanguineo",
            "id_grupo_sanguineo__id_factor_rh",
            "variante_hemocomponente_fk",
            "codigo_barra_padre_fk",
            "codigo_barra_padre_fk__donacion_fk",
        ),
        pk=bolsa_id,
    )
    datos = obtener_datos_desde_bolsa_hija(bolsa)
    return generar_pdf_etiqueta_hemocomponente(datos)


@login_required
@requiere_permiso('produccion:fraccionamiento_listar')
def fraccionamiento_pdf(request, produccion_id):
    from reportlab.lib.pagesizes import letter
    from reportlab.lib import colors
    from reportlab.lib.units import cm
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
    from reportlab.lib.styles import getSampleStyleSheet
    from django.http import HttpResponse
    from django.utils import timezone

    from procesos.models import Extraccion, TamizajePreLaboratorio
    from laboratorio.models import LaboratorioInmunohematologia

    produccion = get_object_or_404(
        Produccion.objects.select_related(
            "codigo_barra_padre_fk",
            "codigo_barra_padre_fk__donacion_fk",
            "codigo_barra_padre_fk__donacion_fk__donante_fk",
        ),
        id=produccion_id
    )

    codigo_padre = produccion.codigo_barra_padre_fk
    donacion = codigo_padre.donacion_fk

    extraccion = Extraccion.objects.filter(donacion_fk=donacion).first()

    laboratorio_inmuno = LaboratorioInmunohematologia.objects.filter(
        donacion_fk=donacion
    ).select_related("grupo_sanguineo_fk").order_by("-id").first()

    tamizaje_pre = TamizajePreLaboratorio.objects.filter(
        donacion_fk=donacion
    ).select_related("grupo_sanguineo_fk").first()

    grupo_sanguineo = None
    if laboratorio_inmuno and laboratorio_inmuno.grupo_sanguineo_fk:
        grupo_sanguineo = laboratorio_inmuno.grupo_sanguineo_fk
    elif tamizaje_pre and tamizaje_pre.grupo_sanguineo_fk:
        grupo_sanguineo = tamizaje_pre.grupo_sanguineo_fk

    bolsas = BolsaHija.objects.filter(
        produccion_fk=produccion
    ).select_related(
        "tipo_hemocomponente_fk",
        "variante_hemocomponente_fk",
        "volumen_fk",
    ).order_by("id")

    response = HttpResponse(content_type="application/pdf")
    response["Content-Disposition"] = (
        f'inline; filename="produccion_{produccion.id}.pdf"'
    )

    doc = SimpleDocTemplate(response, pagesize=letter)
    styles = getSampleStyleSheet()
    elementos = []

    elementos.append(Paragraph("INFORME DE PRODUCCIÓN / FRACCIONAMIENTO", styles["Title"]))
    elementos.append(Spacer(1, 0.4 * cm))

    codigo_donante = "-"
    if donacion.donante_fk:
        codigo_donante = donacion.donante_fk.codigo_donante or "-"

    info = [
        ["Código Barra Padre:", codigo_padre.codigo],
        ["Nro. Extracción:", extraccion.codigo_unico if extraccion else "-"],
        ["Código Donante:", codigo_donante],
        ["Grupo Sanguíneo:", str(grupo_sanguineo) if grupo_sanguineo else "-"],
        ["Lote:", extraccion.lote if extraccion and extraccion.lote else "-"],
        ["Tubuladura:", extraccion.numero_tubuladura if extraccion and extraccion.numero_tubuladura else "-"],
        ["Cantidad Total de Bolsas:", str(bolsas.count())],
        ["Fecha de Impresión:", timezone.localtime().strftime("%Y-%m-%d %H:%M")],
    ]

    tabla_info = Table(info, colWidths=[5.5 * cm, 10 * cm])
    tabla_info.setStyle(TableStyle([
        ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))

    elementos.append(tabla_info)
    elementos.append(Spacer(1, 0.6 * cm))

    elementos.append(Paragraph("Detalle de Bolsas Hija", styles["Heading3"]))
    elementos.append(Spacer(1, 0.2 * cm))

    encabezados = [
        "Código Hijo", "Hemocomponente", "Variante", "Volumen",
        "Fec. Fraccionamiento", "Fec. Vencimiento", "Resultado", "Descarte",
    ]

    filas = [encabezados]

    for b in bolsas:
        filas.append([
            b.codigo_hijo,
            str(b.tipo_hemocomponente_fk),
            str(b.variante_hemocomponente_fk) if b.variante_hemocomponente_fk else "-",
            str(b.volumen_fk),
            str(b.fecha_fraccionamiento) if b.fecha_fraccionamiento else "-",
            str(b.fecha_vencimiento) if b.fecha_vencimiento else "-",
            b.resultado,
            "Sí" if b.descarte else "No",
        ])

    if len(filas) == 1:
        filas.append(["Sin bolsas registradas.", "-", "-", "-", "-", "-", "-", "-"])

    tabla_bolsas = Table(filas, repeatRows=1)
    tabla_bolsas.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2A3F54")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 7.5),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f2f6fa")]),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]))

    elementos.append(tabla_bolsas)

    doc.build(elementos)

    return response


@login_required
def fraccionamiento_bolsas_json_ajax(request, produccion_id):
    from inventario.models import InventarioUnidad

    produccion = get_object_or_404(
        Produccion.objects.select_related("codigo_barra_padre_fk"),
        id=produccion_id
    )

    bolsas = BolsaHija.objects.filter(
        produccion_fk=produccion
    ).select_related(
        "tipo_hemocomponente_fk",
        "variante_hemocomponente_fk",
        "volumen_fk",
        "id_grupo_sanguineo",
    ).order_by("id")

    estados = {
        iu.bolsa_hija_fk_id: iu.estado_inventario_fk.nombre_estado
        for iu in InventarioUnidad.objects.filter(
            bolsa_hija_fk__produccion_fk=produccion
        ).select_related("estado_inventario_fk")
    }

    return JsonResponse({
        "ok": True,
        "codigo_padre": produccion.codigo_barra_padre_fk.codigo,
        "bolsas": [_serializar_bolsa(b, estados.get(b.id)) for b in bolsas],
    })


@login_required
@requiere_permiso('produccion:fraccionamiento_panel')
def fraccionamiento_volumen_crear_ajax(request):
    from productos.models import Volumen

    if request.method != "POST":
        return JsonResponse({"ok": False, "error": "Método no permitido."}, status=405)

    cantidad_raw = request.POST.get("cantidad", "").strip()
    unidad = request.POST.get("unidad", "ml").strip() or "ml"

    try:
        cantidad = int(cantidad_raw)
        if cantidad <= 0:
            raise ValueError
    except (ValueError, TypeError):
        return JsonResponse({"ok": False, "error": "La cantidad debe ser un número entero positivo."}, status=400)

    if Volumen.objects.filter(cantidad=cantidad, unidad=unidad).exists():
        vol = Volumen.objects.get(cantidad=cantidad, unidad=unidad)
        return JsonResponse({
            "ok": True,
            "ya_existia": True,
            "id": vol.id,
            "texto": f"{vol.cantidad} {vol.unidad}",
        })

    vol = Volumen.objects.create(cantidad=cantidad, unidad=unidad)
    return JsonResponse({
        "ok": True,
        "ya_existia": False,
        "id": vol.id,
        "texto": f"{vol.cantidad} {vol.unidad}",
    })


@login_required
@requiere_permiso('produccion:fraccionamiento_listar')
def fraccionamiento_imprimir_codigos(request, produccion_id):
    from inventario.models import InventarioUnidad

    produccion = get_object_or_404(
        Produccion.objects.select_related(
            "codigo_barra_padre_fk",
        ),
        id=produccion_id
    )

    bolsas = BolsaHija.objects.filter(
        produccion_fk=produccion
    ).select_related(
        "tipo_hemocomponente_fk",
        "variante_hemocomponente_fk",
        "volumen_fk",
        "id_grupo_sanguineo",
    ).order_by("id")

    estados_inventario = {
        iu.bolsa_hija_fk_id: iu.estado_inventario_fk.nombre_estado
        for iu in InventarioUnidad.objects.filter(
            bolsa_hija_fk__produccion_fk=produccion
        ).select_related("estado_inventario_fk")
    }

    bolsas_json = [
        _serializar_bolsa(b, estados_inventario.get(b.id))
        for b in bolsas
    ]

    return render(
        request,
        "produccion/fraccionamiento_imprimir_codigos.html",
        {
            "produccion": produccion,
            "codigo_padre": produccion.codigo_barra_padre_fk,
            "bolsas": bolsas,
            "bolsas_json": bolsas_json,
        }
    )
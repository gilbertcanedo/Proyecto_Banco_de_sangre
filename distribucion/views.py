import json
from decimal import Decimal

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from panel.utils.permisos import requiere_permiso
from django.core.exceptions import ValidationError
from django.http import JsonResponse, HttpResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse
from django.views.decorators.http import require_POST

from distribucion.forms import DistribucionForm, DistribucionDetalleForm
from distribucion.models import (
    Distribucion,
    DistribucionDetalle,
    DistribucionUnidadesEscaneadas,
    AnulacionDistribucion,
)
from distribucion.services.distribucion_service import (
    buscar_unidad_por_codigo_distribucion,
    obtener_tarifas_disponibles,
    sugerir_unidades_para_detalle,
    escanear_unidad_distribucion,
    registrar_todo_distribucion,
    anular_unidad_distribuida,
    calcular_totales_distribucion,
    validar_unidad_coincide_con_detalle,
)
from centros.models import UnidadTransfusional
from productos.models import TipoTarifa


# ── Panel ────────────────────────────────────────────────────────────────────

@login_required
@requiere_permiso('distribucion:distribucion_crear')
def distribucion_panel(request):
    ultimas = Distribucion.objects.select_related(
        "unidad_transfusional_fk"
    ).order_by("-id")[:10]
    return render(request, "distribucion/distribucion_panel.html", {
        "ultimas": ultimas,
    })


# ── Crear distribución (cabecera) ────────────────────────────────────────────

@login_required
@requiere_permiso('distribucion:distribucion_crear')
def distribucion_crear(request):
    if request.method == "POST":
        form = DistribucionForm(request.POST)
        if form.is_valid():
            dist = form.save()
            messages.success(
                request,
                f"Distribución N° {dist.numero_solicitud} creada. Ahora agregue los productos."
            )
            return redirect("distribucion:distribucion_detalle", pk=dist.pk)
    else:
        form = DistribucionForm()
    return render(request, "distribucion/distribucion_form.html", {
        "form": form,
        "titulo": "Nueva Distribución",
    })


# ── Editar cabecera ──────────────────────────────────────────────────────────

@login_required
@requiere_permiso('distribucion:distribucion_crear')
def distribucion_editar(request, pk):
    dist = get_object_or_404(Distribucion, pk=pk)
    if request.method == "POST":
        form = DistribucionForm(request.POST, instance=dist)
        if form.is_valid():
            form.save()
            messages.success(request, "Cabecera actualizada correctamente.")
            return redirect("distribucion:distribucion_detalle", pk=dist.pk)
    else:
        form = DistribucionForm(instance=dist)
    return render(request, "distribucion/distribucion_form.html", {
        "form": form,
        "titulo": "Editar Distribución",
        "dist": dist,
    })


# ── Eliminar distribución ────────────────────────────────────────────────────

@login_required
@requiere_permiso('distribucion:distribucion_crear')
@require_POST
def distribucion_eliminar(request, pk):
    from django.db import transaction
    from inventario.models import InventarioUnidad, EstadoInventario

    dist = get_object_or_404(Distribucion, pk=pk)

    escaneos_activos = list(
        DistribucionUnidadesEscaneadas.objects.filter(
            distribucion_detalle_fk__distribucion_fk=dist,
            anulado=False,
        ).select_related(
            "bolsa_hija_fk",
            "inventario_pediatrico_fk",
            "inventario_lavado_fk",
            "inventario_str_fk",
        )
    )

    with transaction.atomic():
        if escaneos_activos:
            estado_almacen = EstadoInventario.objects.get(nombre_estado="EN ALMACEN")
            for esc in escaneos_activos:
                if esc.bolsa_hija_fk:
                    InventarioUnidad.objects.filter(
                        bolsa_hija_fk=esc.bolsa_hija_fk
                    ).update(estado_inventario_fk=estado_almacen)
                elif esc.inventario_pediatrico_fk:
                    InventarioUnidad.objects.filter(
                        inventario_pediatrico_fk=esc.inventario_pediatrico_fk
                    ).update(estado_inventario_fk=estado_almacen)
                elif esc.inventario_lavado_fk:
                    InventarioUnidad.objects.filter(
                        inventario_lavado_fk=esc.inventario_lavado_fk
                    ).update(estado_inventario_fk=estado_almacen)
                elif esc.inventario_str_fk:
                    InventarioUnidad.objects.filter(
                        inventario_str_fk=esc.inventario_str_fk
                    ).update(estado_inventario_fk=estado_almacen)

        dist.delete()

    n = len(escaneos_activos)
    if n:
        messages.success(
            request,
            f"Distribución eliminada. {n} unidad(es) devuelta(s) a EN ALMACEN "
            "y disponibles para redistribución. Requieren asignación de posición física."
        )
    else:
        messages.success(request, "Distribución eliminada correctamente.")
    return redirect("distribucion:distribucion_listar")


# ── Pantalla 1: Detalle / grilla de productos ─────────────────────────────────

@login_required
@requiere_permiso('distribucion:distribucion_crear')
def distribucion_detalle(request, pk):
    dist = get_object_or_404(
        Distribucion.objects.select_related("unidad_transfusional_fk"), pk=pk
    )
    detalles = dist.distribuciondetalle_set.select_related(
        "tipo_hemocomponente_fk", "grupo_sanguineo_fk"
    ).all()

    total_usd, total_bs = calcular_totales_distribucion(dist)
    form_detalle = DistribucionDetalleForm()
    form_cabecera = DistribucionForm(instance=dist)

    detalles_list = list(detalles)
    total_unidades = sum(d.cantidad_entregada for d in detalles_list)
    todos_completos = bool(detalles_list) and all(
        d.cantidad_entregada >= d.cantidad_solicitada for d in detalles_list
    )
    tiene_entregas = total_unidades > 0

    return render(request, "distribucion/distribucion_detalle.html", {
        "dist": dist,
        "detalles": detalles_list,
        "total_usd": total_usd,
        "total_bs": total_bs,
        "form_detalle": form_detalle,
        "form_cabecera": form_cabecera,
        "todos_completos": todos_completos,
        "tiene_entregas": tiene_entregas,
        "total_unidades": total_unidades,
    })


# ── Agregar fila de detalle ──────────────────────────────────────────────────

@login_required
@requiere_permiso('distribucion:distribucion_crear')
@require_POST
def distribucion_agregar_detalle(request, pk):
    dist = get_object_or_404(Distribucion, pk=pk)
    is_ajax = request.headers.get("X-Requested-With") == "XMLHttpRequest"

    form = DistribucionDetalleForm(request.POST)
    if form.is_valid():
        detalle = form.save(commit=False)
        detalle.distribucion_fk = dist
        try:
            detalle.full_clean()
            detalle.save()
            if is_ajax:
                return JsonResponse({
                    "ok": True,
                    "hemocomponente": str(detalle.tipo_hemocomponente_fk),
                    "grupo": str(detalle.grupo_sanguineo_fk),
                    "cantidad_solicitada": detalle.cantidad_solicitada,
                    "escaneo_url": reverse(
                        "distribucion:distribucion_escaneo",
                        kwargs={"pk": pk, "detalle_id": detalle.pk},
                    ),
                    "eliminar_url": reverse(
                        "distribucion:distribucion_eliminar_detalle",
                        kwargs={"pk": pk, "detalle_id": detalle.pk},
                    ),
                })
            messages.success(request, f"Producto '{detalle.tipo_hemocomponente_fk}' agregado.")
        except ValidationError as e:
            msg = e.message_dict if hasattr(e, "message_dict") else str(e)
            if is_ajax:
                return JsonResponse({"ok": False, "error": str(msg)}, status=400)
            messages.error(request, str(msg))
    else:
        errores = [
            f"{field}: {err}"
            for field, errs in form.errors.items()
            for err in errs
        ]
        if is_ajax:
            return JsonResponse({"ok": False, "error": " | ".join(errores)}, status=400)
        for e in errores:
            messages.error(request, e)

    return redirect("distribucion:distribucion_detalle", pk=pk)


# ── Eliminar fila de detalle ─────────────────────────────────────────────────

@login_required
@requiere_permiso('distribucion:distribucion_crear')
@require_POST
def distribucion_eliminar_detalle(request, pk, detalle_id):
    dist = get_object_or_404(Distribucion, pk=pk)
    detalle = get_object_or_404(DistribucionDetalle, pk=detalle_id, distribucion_fk=dist)

    tiene_escaneos = detalle.distribucionunidadesescaneadas_set.filter(anulado=False).exists()
    if tiene_escaneos:
        messages.error(
            request,
            "No puede eliminar esta fila porque tiene unidades escaneadas. Anúlelas primero."
        )
    else:
        detalle.delete()
        messages.success(request, "Fila eliminada.")

    return redirect("distribucion:distribucion_detalle", pk=pk)


# ── Pantalla 2: Escaneo de unidades ──────────────────────────────────────────

@login_required
@requiere_permiso('distribucion:distribucion_crear')
def distribucion_escaneo(request, pk, detalle_id):
    dist = get_object_or_404(
        Distribucion.objects.select_related("unidad_transfusional_fk"), pk=pk
    )
    detalle = get_object_or_404(
        DistribucionDetalle.objects.select_related(
            "tipo_hemocomponente_fk", "grupo_sanguineo_fk"
        ),
        pk=detalle_id,
        distribucion_fk=dist,
    )
    escaneadas = detalle.distribucionunidadesescaneadas_set.select_related(
        "tipo_tarifa_fk",
        "bolsa_hija_fk",
        "inventario_pediatrico_fk",
        "inventario_lavado_fk",
        "inventario_str_fk",
    ).order_by("-escaneado_en")

    sugerencias = sugerir_unidades_para_detalle(detalle)
    tarifas = TipoTarifa.objects.all()

    try:
        tc = Decimal(str(dist.tipo_cambio or "1"))
    except Exception:
        tc = Decimal("1")

    return render(request, "distribucion/distribucion_escaneo.html", {
        "dist": dist,
        "detalle": detalle,
        "escaneadas": escaneadas,
        "sugerencias": sugerencias,
        "tarifas": tarifas,
        "tipo_cambio": tc,
    })


# ── AJAX: Buscar unidad por código ───────────────────────────────────────────

@login_required
def distribucion_buscar_codigo(request):
    codigo = request.GET.get("codigo", "").strip()
    detalle_id = request.GET.get("detalle_id")

    if not codigo:
        return JsonResponse({"ok": False, "error": "Ingrese un código de barras."})

    unidad = buscar_unidad_por_codigo_distribucion(codigo)
    if not unidad:
        return JsonResponse({"ok": False, "error": "Código no encontrado en inventario."})

    estado = unidad.get("estado", "-")
    puede_registrar = (estado == "EN ALMACEN")
    error_bloqueo = "" if puede_registrar else f"La unidad no está disponible para distribución (estado actual: {estado})."

    # Verificar vencimiento incluso si está EN ALMACEN
    if puede_registrar:
        inv_unidad = unidad.get("inventario_unidad")
        if inv_unidad and inv_unidad.esta_vencida():
            puede_registrar = False
            fecha_venc = unidad.get("vencimiento")
            error_bloqueo = f"La unidad está VENCIDA (venció el {fecha_venc}) y no puede distribuirse."

    advertencias = []
    if detalle_id:
        try:
            detalle = DistribucionDetalle.objects.select_related(
                "tipo_hemocomponente_fk", "grupo_sanguineo_fk"
            ).get(pk=detalle_id)
            try:
                validar_unidad_coincide_con_detalle(unidad, detalle)
            except ValidationError as e:
                msgs = e.messages if hasattr(e, 'messages') else [str(e)]
                advertencias.extend(msgs)
        except DistribucionDetalle.DoesNotExist:
            return JsonResponse({"ok": False, "error": "Detalle no encontrado."})

    tarifas = obtener_tarifas_disponibles(unidad)

    return JsonResponse({
        "ok": True,
        "tipo": unidad["tipo"],
        "codigo": unidad["codigo"],
        "estado": estado,
        "puede_registrar": puede_registrar,
        "error_bloqueo": error_bloqueo,
        "grupo": str(unidad["grupo"]) if unidad["grupo"] else "-",
        "hemocomponente": str(unidad["hemocomponente"]) if unidad["hemocomponente"] else "-",
        "volumen": str(unidad["volumen"]) if unidad["volumen"] else "-",
        "vencimiento": str(unidad["vencimiento"]) if unidad["vencimiento"] else "-",
        "tarifas": tarifas,
        "advertencias": advertencias,
    })


# ── POST: Registrar escaneo ──────────────────────────────────────────────────

@login_required
@requiere_permiso('distribucion:distribucion_crear')
@require_POST
def distribucion_escanear_unidad(request, pk, detalle_id):
    dist = get_object_or_404(Distribucion, pk=pk)
    detalle = get_object_or_404(DistribucionDetalle, pk=detalle_id, distribucion_fk=dist)

    codigo = request.POST.get("codigo", "").strip()
    tipo_tarifa_id = request.POST.get("tipo_tarifa_id")

    if not codigo:
        messages.error(request, "Debe ingresar un código de barras.")
        return redirect("distribucion:distribucion_escaneo", pk=pk, detalle_id=detalle_id)

    if not tipo_tarifa_id:
        messages.error(request, "Debe seleccionar una tarifa antes de registrar.")
        return redirect("distribucion:distribucion_escaneo", pk=pk, detalle_id=detalle_id)

    try:
        escaneo = escanear_unidad_distribucion(detalle, codigo, tipo_tarifa_id)
        messages.success(request, f"Unidad {escaneo} registrada correctamente.")
    except ValidationError as e:
        msgs = e.messages if hasattr(e, 'messages') else [str(e)]
        messages.error(request, " | ".join(msgs))
    except Exception as e:
        messages.error(request, f"Error inesperado: {e}")

    return redirect("distribucion:distribucion_escaneo", pk=pk, detalle_id=detalle_id)


# ── POST: Registrar múltiples unidades atómicamente ─────────────────────────

@login_required
@requiere_permiso('distribucion:distribucion_crear')
@require_POST
def distribucion_registrar_todo(request, pk, detalle_id):
    dist = get_object_or_404(Distribucion, pk=pk)
    detalle = get_object_or_404(DistribucionDetalle, pk=detalle_id, distribucion_fk=dist)

    try:
        unidades_data = json.loads(request.POST.get("unidades", "[]"))
    except (json.JSONDecodeError, ValueError):
        messages.error(request, "Datos inválidos.")
        return redirect("distribucion:distribucion_escaneo", pk=pk, detalle_id=detalle_id)

    if not unidades_data:
        messages.error(request, "No hay unidades en la lista pendiente para registrar.")
        return redirect("distribucion:distribucion_escaneo", pk=pk, detalle_id=detalle_id)

    try:
        registradas = registrar_todo_distribucion(detalle, unidades_data)
        messages.success(
            request,
            f"{len(registradas)} unidad(es) registrada(s) correctamente en una sola operación."
        )
    except ValidationError as e:
        msgs = e.messages if hasattr(e, "messages") else [str(e)]
        messages.error(
            request,
            "Ninguna unidad fue registrada (se revirtieron todas). Error: " + " | ".join(msgs)
        )
    except Exception as e:
        messages.error(request, f"Error inesperado: {e}")

    return redirect("distribucion:distribucion_escaneo", pk=pk, detalle_id=detalle_id)


# ── POST: Anular escaneo ─────────────────────────────────────────────────────

@login_required
@requiere_permiso('distribucion:distribucion_crear')
@require_POST
def distribucion_anular_escaneo(request, pk, detalle_id, escaneo_id):
    dist = get_object_or_404(Distribucion, pk=pk)
    detalle = get_object_or_404(DistribucionDetalle, pk=detalle_id, distribucion_fk=dist)
    escaneo = get_object_or_404(
        DistribucionUnidadesEscaneadas,
        pk=escaneo_id,
        distribucion_detalle_fk=detalle,
        anulado=False,
    )

    motivo = request.POST.get("motivo_anulacion", "").strip()
    if not motivo:
        messages.error(request, "Debe ingresar el motivo de anulación.")
        return redirect("distribucion:distribucion_escaneo", pk=pk, detalle_id=detalle_id)

    try:
        anular_unidad_distribuida(escaneo, motivo)
        messages.warning(
            request,
            "Unidad anulada y devuelta a EN ALMACEN. "
            "Requiere nueva asignación de posición física."
        )
    except ValidationError as e:
        msgs = e.messages if hasattr(e, 'messages') else [str(e)]
        messages.error(request, " | ".join(msgs))
    except Exception as e:
        messages.error(request, f"Error al anular: {e}")

    return redirect("distribucion:distribucion_escaneo", pk=pk, detalle_id=detalle_id)


# ── Listado de distribuciones ─────────────────────────────────────────────────

@login_required
@requiere_permiso('distribucion:distribucion_listar')
def distribucion_listar(request):
    fecha_inicio   = request.GET.get("fecha_inicio", "")
    fecha_fin      = request.GET.get("fecha_fin", "")
    nro_solicitud  = request.GET.get("nro_solicitud", "").strip()

    qs = Distribucion.objects.select_related("unidad_transfusional_fk").order_by("-id")

    if fecha_inicio:
        qs = qs.filter(fecha_entrega__gte=fecha_inicio)
    if fecha_fin:
        qs = qs.filter(fecha_entrega__lte=fecha_fin)
    if nro_solicitud:
        qs = qs.filter(numero_solicitud__icontains=nro_solicitud)

    return render(request, "distribucion/distribucion_list.html", {
        "distribuciones": qs,
        "fecha_inicio": fecha_inicio,
        "fecha_fin": fecha_fin,
        "nro_solicitud": nro_solicitud,
    })


# ── PDF de distribución ───────────────────────────────────────────────────────

@login_required
@requiere_permiso('distribucion:distribucion_listar')
def distribucion_pdf(request, pk):
    from reportlab.lib.pagesizes import letter
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import cm
    from reportlab.lib import colors
    from reportlab.platypus import (
        SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer,
        HRFlowable, KeepTogether,
    )
    from datetime import datetime

    dist = get_object_or_404(
        Distribucion.objects.select_related("unidad_transfusional_fk"), pk=pk
    )
    detalles = dist.distribuciondetalle_set.select_related(
        "tipo_hemocomponente_fk", "grupo_sanguineo_fk"
    ).prefetch_related(
        "distribucionunidadesescaneadas_set__tipo_tarifa_fk",
        "distribucionunidadesescaneadas_set__bolsa_hija_fk__codigo_barra_padre_fk__donacion_fk__donante_fk",
        "distribucionunidadesescaneadas_set__inventario_pediatrico_fk",
        "distribucionunidadesescaneadas_set__inventario_lavado_fk",
        "distribucionunidadesescaneadas_set__inventario_str_fk",
    ).all()

    total_usd, total_bs = calcular_totales_distribucion(dist)

    try:
        tc = Decimal(str(dist.tipo_cambio or "1"))
    except Exception:
        tc = Decimal("1")

    response = HttpResponse(content_type="application/pdf")
    response["Content-Disposition"] = (
        f'inline; filename="distribucion_{dist.numero_solicitud}.pdf"'
    )

    doc = SimpleDocTemplate(
        response,
        pagesize=letter,
        rightMargin=1.8 * cm,
        leftMargin=1.8 * cm,
        topMargin=1.5 * cm,
        bottomMargin=1.8 * cm,
    )
    styles = getSampleStyleSheet()
    W = 17.4 * cm  # ancho útil (letter 21.59 - 2×1.8 cm márgenes ≈ 17.99; redondeamos)

    def estilo(name, **kw):
        return ParagraphStyle(name, parent=styles["Normal"], **kw)

    bold9  = estilo("b9",  fontName="Helvetica-Bold",   fontSize=9)
    norm9  = estilo("n9",  fontName="Helvetica",         fontSize=9)
    norm8  = estilo("n8",  fontName="Helvetica",         fontSize=8)
    bold8  = estilo("b8",  fontName="Helvetica-Bold",   fontSize=8)
    center10 = estilo("c10", fontName="Helvetica-Bold", fontSize=10, alignment=1)

    story = []

    # ── 1. CABECERA: institución | Nro ────────────────────────────────────────
    inst = Paragraph(
        "<b>BANCO DE SANGRE REGIONAL</b><br/>"
        "<font size='7'>Calle Claudio Sanjinés S/N, Zona Miraflores, La Paz, Bolivia</font>",
        estilo("inst", fontName="Helvetica", fontSize=9, leading=13),
    )
    nro_box = Table(
        [[Paragraph(f"<b>Nro&nbsp;&nbsp;{dist.numero_solicitud}</b>",
                    estilo("nro", fontName="Helvetica-Bold", fontSize=10, alignment=1))]],
        colWidths=[3.5 * cm],
    )
    nro_box.setStyle(TableStyle([
        ("BOX",        (0, 0), (-1, -1), 1, colors.black),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("VALIGN",     (0, 0), (-1, -1), "MIDDLE"),
    ]))
    header_tbl = Table([[inst, nro_box]], colWidths=[W - 3.5 * cm, 3.5 * cm])
    header_tbl.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING",  (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
    ]))
    story.append(header_tbl)
    story.append(Spacer(1, 0.25 * cm))
    story.append(HRFlowable(width=W, thickness=1, color=colors.black))
    story.append(Spacer(1, 0.15 * cm))

    # ── 2. TÍTULO ─────────────────────────────────────────────────────────────
    story.append(Paragraph("ENTREGA DE HEMOCOMPONENTES", center10))
    story.append(Spacer(1, 0.3 * cm))

    # ── 3. DATOS DE LA DISTRIBUCIÓN ──────────────────────────────────────────
    fecha_emision = datetime.now().strftime("%d/%m/%Y %H:%M:%S")
    fecha_entrega = (
        dist.fecha_entrega.strftime("%d/%m/%Y") if dist.fecha_entrega else "—"
    )
    hora_entrega = str(dist.hora_entrega)[:5] if dist.hora_entrega else ""
    fecha_hora = f"{fecha_entrega} {hora_entrega}".strip()

    info_data = [
        [
            Paragraph(f"<b>Nro. de Solicitud:</b> {dist.numero_solicitud}", norm9),
            Paragraph(f"<b>Fecha de Emisión:</b> {fecha_emision}", norm9),
        ],
        [
            Paragraph(f"<b>Unidad Transfusional:</b> {dist.unidad_transfusional_fk}", norm9),
            Paragraph(f"<b>Tipo de Cambio:</b> {dist.tipo_cambio or '—'}", norm9),
        ],
    ]
    info_tbl = Table(info_data, colWidths=[W / 2, W / 2])
    info_tbl.setStyle(TableStyle([
        ("TOPPADDING",    (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ("LEFTPADDING",   (0, 0), (-1, -1), 0),
    ]))
    story.append(info_tbl)
    story.append(HRFlowable(width=W, thickness=0.5, color=colors.black))
    story.append(Spacer(1, 0.3 * cm))

    # ── 4. BLOQUES POR PRODUCTO ───────────────────────────────────────────────
    for det in detalles:
        escaneos = list(det.distribucionunidadesescaneadas_set.filter(anulado=False))
        precio_total_det = det.precio_total_fila or Decimal("0.00")

        # Nombre del hemocomponente: usar caracteristica si existe, sino __str__
        nombre_hemo = (
            det.tipo_hemocomponente_fk.caracteristica
            or str(det.tipo_hemocomponente_fk)
        )

        # Fila 1: Producto + Grupo
        prod_grupo = Table(
            [[
                Paragraph(f"<b>Producto:</b> {nombre_hemo}", norm9),
                Paragraph(f"<b>Grupo:</b> {det.grupo_sanguineo_fk}", bold9),
            ]],
            colWidths=[W * 0.65, W * 0.35],
        )
        prod_grupo.setStyle(TableStyle([
            ("BACKGROUND",    (0, 0), (-1, -1), colors.HexColor("#e8e8e8")),
            ("BOX",           (0, 0), (-1, -1), 0.5, colors.black),
            ("TOPPADDING",    (0, 0), (-1, -1), 3),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
            ("LEFTPADDING",   (0, 0), (-1, -1), 4),
            ("VALIGN",        (0, 0), (-1, -1), "MIDDLE"),
            ("ALIGN",         (1, 0), (1, -1),  "RIGHT"),
            ("RIGHTPADDING",  (1, 0), (1, -1),  6),
        ]))

        # Fila 2: Cantidades + Precio Total
        cant_precio = Table(
            [[
                Paragraph(f"<b>Cantidad Solicitada:</b> {det.cantidad_solicitada}", norm9),
                Paragraph(f"<b>Cantidad Entregada:</b> {det.cantidad_entregada}", norm9),
                Paragraph(f"<b>Precio Total:</b> {precio_total_det:.2f}", bold9),
            ]],
            colWidths=[W * 0.33, W * 0.33, W * 0.34],
        )
        cant_precio.setStyle(TableStyle([
            ("BOX",           (0, 0), (-1, -1), 0.5, colors.black),
            ("LINEAFTER",     (0, 0), (1, -1),  0.3, colors.grey),
            ("TOPPADDING",    (0, 0), (-1, -1), 3),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
            ("LEFTPADDING",   (0, 0), (-1, -1), 4),
            ("VALIGN",        (0, 0), (-1, -1), "MIDDLE"),
            ("ALIGN",         (2, 0), (2, -1),  "RIGHT"),
            ("RIGHTPADDING",  (2, 0), (2, -1),  6),
        ]))

        # Tabla interna de unidades
        esc_data = [[
            Paragraph("<b>Nro. de Hemocomponente</b>", bold8),
            Paragraph("<b>Código de Donante</b>",      bold8),
            Paragraph("<b>Precio Unitario</b>",         bold8),
        ]]
        for esc in escaneos:
            if esc.bolsa_hija_fk:
                cod_hemo = esc.bolsa_hija_fk.codigo_hijo
                try:
                    cod_donante = (
                        esc.bolsa_hija_fk
                        .codigo_barra_padre_fk
                        .donacion_fk
                        .donante_fk
                        .codigo_donante
                        or "—"
                    )
                except AttributeError:
                    cod_donante = "—"
            elif esc.inventario_pediatrico_fk:
                cod_hemo    = esc.inventario_pediatrico_fk.codigo_barras_pediatrico
                cod_donante = "—"
            elif esc.inventario_lavado_fk:
                cod_hemo    = esc.inventario_lavado_fk.codigo_barras_lavado
                cod_donante = "—"
            elif esc.inventario_str_fk:
                cod_hemo    = esc.inventario_str_fk.codigo_barras_str
                cod_donante = "—"
            else:
                cod_hemo    = "—"
                cod_donante = "—"
            precio_u = esc.precio_unitario_aplicado or Decimal("0.00")
            esc_data.append([
                Paragraph(cod_hemo,    norm8),
                Paragraph(cod_donante, norm8),
                Paragraph(f"{precio_u:.2f}", norm8),
            ])

        esc_tbl = Table(
            esc_data,
            colWidths=[W * 0.45, W * 0.35, W * 0.20],
        )
        esc_tbl.setStyle(TableStyle([
            ("FONTSIZE",      (0, 0), (-1, -1), 8),
            ("BACKGROUND",    (0, 0), (-1, 0),  colors.HexColor("#d0d0d0")),
            ("GRID",          (0, 0), (-1, -1), 0.4, colors.black),
            ("TOPPADDING",    (0, 0), (-1, -1), 2),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
            ("LEFTPADDING",   (0, 0), (-1, -1), 4),
            ("VALIGN",        (0, 0), (-1, -1), "MIDDLE"),
            ("ALIGN",         (2, 0), (2, -1),  "RIGHT"),
            ("RIGHTPADDING",  (2, 0), (2, -1),  6),
        ]))

        block = KeepTogether([
            prod_grupo,
            cant_precio,
            esc_tbl,
            Spacer(1, 0.3 * cm),
        ])
        story.append(block)

    # ── 5. TOTALES ────────────────────────────────────────────────────────────
    story.append(Spacer(1, 0.2 * cm))
    story.append(HRFlowable(width=W, thickness=0.5, color=colors.black))
    tot_data = [[
        Paragraph(f"<b>Total General: Bs. {total_bs:.2f}</b>", bold9),
        Paragraph("<b>Total Descuentos: Bs. 0.00</b>",          bold9),
        Paragraph(f"<b>Total a Pagar: Bs. {total_bs:.2f}</b>",  bold9),
    ]]
    tot_tbl = Table(tot_data, colWidths=[W / 3, W / 3, W / 3])
    tot_tbl.setStyle(TableStyle([
        ("BOX",           (0, 0), (-1, -1), 0.5, colors.black),
        ("LINEAFTER",     (0, 0), (1, -1),  0.3, colors.grey),
        ("TOPPADDING",    (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("LEFTPADDING",   (0, 0), (-1, -1), 6),
        ("BACKGROUND",    (0, 0), (-1, -1), colors.HexColor("#f0f0f0")),
    ]))
    story.append(tot_tbl)

    # ── 6. FIRMAS ─────────────────────────────────────────────────────────────
    story.append(Spacer(1, 1.8 * cm))
    firma_data = [[
        Table(
            [
                [Paragraph("<b>Entregado:</b>", bold9)],
                [Spacer(1, 1.2 * cm)],
                [HRFlowable(width=6.5 * cm, thickness=0.5, color=colors.black)],
                [Paragraph("Firma Autorizada", estilo("fa", fontSize=8, alignment=1))],
            ],
            colWidths=[7 * cm],
        ),
        Spacer(1, 1),
        Table(
            [
                [Paragraph("<b>Recibo conforme los elementos arriba descritos:</b>", bold9)],
                [Spacer(1, 1.2 * cm)],
                [HRFlowable(width=6.5 * cm, thickness=0.5, color=colors.black)],
                [Paragraph("Firma Autorizada", estilo("fa2", fontSize=8, alignment=1))],
            ],
            colWidths=[7 * cm],
        ),
    ]]
    firma_tbl = Table(firma_data, colWidths=[7.5 * cm, 1.5 * cm, 8.4 * cm])
    firma_tbl.setStyle(TableStyle([
        ("VALIGN",        (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING",   (0, 0), (-1, -1), 0),
        ("RIGHTPADDING",  (0, 0), (-1, -1), 0),
    ]))
    story.append(firma_tbl)

    doc.build(story)
    return response

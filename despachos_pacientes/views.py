from decimal import Decimal

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from panel.utils.permisos import requiere_permiso
from django.core.exceptions import ValidationError
from django.http import JsonResponse, HttpResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse
from django.views.decorators.http import require_POST

from despachos_pacientes.forms import (
    HospitalForm,
    TipoPacienteForm,
    EntregaPacienteForm,
    EntregaPacienteDetalleForm,
    ReservaHemocomponenteForm,
)
from despachos_pacientes.models import (
    Hospital,
    TipoPaciente,
    EntregaPaciente,
    EntregaPacienteDetalle,
    EntregaPacienteUnidades,
    AnulacionEntregaPaciente,
    ReservaHemocomponente,
)
from despachos_pacientes.services.entrega_paciente_service import (
    buscar_unidad_por_codigo_entrega,
    obtener_tarifas_disponibles,
    sugerir_unidades_para_detalle,
    validar_unidad_coincide_con_detalle,
    escanear_unidad_entrega,
    anular_unidad_entregada,
    calcular_totales_entrega,
    reservar_unidad_por_codigo,
    anular_reserva,
)
from personal.models import PersonalResponsable


# ══════════════════════════════════════════════════════════════════════════════
# CATÁLOGOS: Hospital y TipoPaciente
# ══════════════════════════════════════════════════════════════════════════════

@login_required
@requiere_permiso('despachos_pacientes:hospital_listar')
def hospital_listar(request):
    hospitales = Hospital.objects.all().order_by("nombre")
    return render(request, "despachos_pacientes/hospital_list.html", {"hospitales": hospitales})


@login_required
@requiere_permiso('despachos_pacientes:hospital_listar')
def hospital_crear(request):
    if request.method == "POST":
        form = HospitalForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Hospital creado correctamente.")
            return redirect("despachos_pacientes:hospital_listar")
    else:
        form = HospitalForm()
    return render(request, "despachos_pacientes/hospital_form.html", {
        "form": form, "titulo": "Nuevo Hospital",
    })


@login_required
@requiere_permiso('despachos_pacientes:hospital_listar')
def hospital_editar(request, pk):
    hospital = get_object_or_404(Hospital, pk=pk)
    if request.method == "POST":
        form = HospitalForm(request.POST, instance=hospital)
        if form.is_valid():
            form.save()
            messages.success(request, "Hospital actualizado correctamente.")
            return redirect("despachos_pacientes:hospital_listar")
    else:
        form = HospitalForm(instance=hospital)
    return render(request, "despachos_pacientes/hospital_form.html", {
        "form": form, "titulo": "Editar Hospital", "obj": hospital,
    })


@login_required
@requiere_permiso('despachos_pacientes:tipo_paciente_listar')
def tipo_paciente_listar(request):
    tipos = TipoPaciente.objects.all().order_by("nombre")
    return render(request, "despachos_pacientes/tipo_paciente_list.html", {"tipos": tipos})


@login_required
@requiere_permiso('despachos_pacientes:tipo_paciente_listar')
def tipo_paciente_crear(request):
    if request.method == "POST":
        form = TipoPacienteForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Tipo de paciente creado correctamente.")
            return redirect("despachos_pacientes:tipo_paciente_listar")
    else:
        form = TipoPacienteForm()
    return render(request, "despachos_pacientes/tipo_paciente_form.html", {
        "form": form, "titulo": "Nuevo Tipo de Paciente",
    })


@login_required
@requiere_permiso('despachos_pacientes:tipo_paciente_listar')
def tipo_paciente_editar(request, pk):
    tipo = get_object_or_404(TipoPaciente, pk=pk)
    if request.method == "POST":
        form = TipoPacienteForm(request.POST, instance=tipo)
        if form.is_valid():
            form.save()
            messages.success(request, "Tipo de paciente actualizado correctamente.")
            return redirect("despachos_pacientes:tipo_paciente_listar")
    else:
        form = TipoPacienteForm(instance=tipo)
    return render(request, "despachos_pacientes/tipo_paciente_form.html", {
        "form": form, "titulo": "Editar Tipo de Paciente", "obj": tipo,
    })


# ══════════════════════════════════════════════════════════════════════════════
# PANEL
# ══════════════════════════════════════════════════════════════════════════════

@login_required
@requiere_permiso('despachos_pacientes:entrega_paciente_panel')
def entrega_paciente_panel(request):
    ultimas = EntregaPaciente.objects.select_related(
        "hospital_fk", "tipo_paciente_fk"
    ).order_by("-id")[:10]
    return render(request, "despachos_pacientes/entrega_paciente_panel.html", {
        "ultimas": ultimas,
    })


# ══════════════════════════════════════════════════════════════════════════════
# CRUD CABECERA
# ══════════════════════════════════════════════════════════════════════════════

@login_required
@requiere_permiso('despachos_pacientes:entrega_paciente_panel')
def entrega_paciente_crear(request):
    if request.method == "POST":
        form = EntregaPacienteForm(request.POST)
        if form.is_valid():
            entrega = form.save()
            messages.success(
                request,
                f"Entrega N° {entrega.numero_solicitud} creada. Ahora agregue los productos."
            )
            return redirect("despachos_pacientes:entrega_paciente_detalle", pk=entrega.pk)
    else:
        form = EntregaPacienteForm()
    return render(request, "despachos_pacientes/entrega_paciente_form.html", {
        "form": form, "titulo": "Nueva Entrega a Paciente",
    })


@login_required
@requiere_permiso('despachos_pacientes:entrega_paciente_panel')
def entrega_paciente_editar(request, pk):
    entrega = get_object_or_404(EntregaPaciente, pk=pk)
    if request.method == "POST":
        form = EntregaPacienteForm(request.POST, instance=entrega)
        if form.is_valid():
            form.save()
            messages.success(request, "Cabecera actualizada correctamente.")
            return redirect("despachos_pacientes:entrega_paciente_detalle", pk=entrega.pk)
    else:
        form = EntregaPacienteForm(instance=entrega)
    return render(request, "despachos_pacientes/entrega_paciente_form.html", {
        "form": form, "titulo": "Editar Entrega a Paciente", "entrega": entrega,
    })


@login_required
@requiere_permiso('despachos_pacientes:entrega_paciente_panel')
@require_POST
def entrega_paciente_eliminar(request, pk):
    from django.db import transaction
    from inventario.models import InventarioUnidad, EstadoInventario

    entrega = get_object_or_404(EntregaPaciente, pk=pk)
    escaneos_activos = list(
        EntregaPacienteUnidades.objects.filter(
            entrega_detalle_fk__entrega_fk=entrega,
            anulado=False,
        ).select_related(
            "bolsa_hija_fk", "inventario_pediatrico_fk",
            "inventario_lavado_fk", "inventario_str_fk",
        )
    )
    with transaction.atomic():
        if escaneos_activos:
            estado_almacen = EstadoInventario.objects.get(nombre_estado="EN ALMACEN")
            for esc in escaneos_activos:
                if esc.bolsa_hija_fk:
                    InventarioUnidad.objects.filter(bolsa_hija_fk=esc.bolsa_hija_fk).update(
                        estado_inventario_fk=estado_almacen
                    )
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
        entrega.delete()

    if escaneos_activos:
        messages.success(
            request,
            f"Entrega eliminada. {len(escaneos_activos)} unidad(es) revertida(s) a EN ALMACEN."
        )
    else:
        messages.success(request, "Entrega eliminada.")
    return redirect("despachos_pacientes:entrega_paciente_listar")


# ══════════════════════════════════════════════════════════════════════════════
# PANTALLA 1: Detalle / grilla de productos
# ══════════════════════════════════════════════════════════════════════════════

@login_required
@requiere_permiso('despachos_pacientes:entrega_paciente_panel')
def entrega_paciente_detalle(request, pk):
    entrega = get_object_or_404(
        EntregaPaciente.objects.select_related("hospital_fk", "tipo_paciente_fk"), pk=pk
    )
    detalles = entrega.detalles.select_related(
        "tipo_hemocomponente_fk", "grupo_sanguineo_fk"
    ).all()
    total_usd, total_bs = calcular_totales_entrega(entrega)
    form_detalle = EntregaPacienteDetalleForm()
    form_cabecera = EntregaPacienteForm(instance=entrega)

    tiene_entregas = EntregaPacienteUnidades.objects.filter(
        entrega_detalle_fk__entrega_fk=entrega,
        anulado=False,
    ).exists()
    total_unidades = EntregaPacienteUnidades.objects.filter(
        entrega_detalle_fk__entrega_fk=entrega,
        anulado=False,
    ).count()

    return render(request, "despachos_pacientes/entrega_paciente_detalle.html", {
        "entrega": entrega,
        "detalles": detalles,
        "total_usd": total_usd,
        "total_bs": total_bs,
        "form_detalle": form_detalle,
        "form_cabecera": form_cabecera,
        "tiene_entregas": tiene_entregas,
        "total_unidades": total_unidades,
    })


@login_required
@requiere_permiso('despachos_pacientes:entrega_paciente_panel')
@require_POST
def entrega_paciente_agregar_detalle(request, pk):
    entrega = get_object_or_404(EntregaPaciente, pk=pk)
    is_ajax = request.headers.get("X-Requested-With") == "XMLHttpRequest"

    form = EntregaPacienteDetalleForm(request.POST)
    if form.is_valid():
        detalle = form.save(commit=False)
        detalle.entrega_fk = entrega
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
                        "despachos_pacientes:entrega_paciente_escaneo",
                        kwargs={"pk": pk, "detalle_id": detalle.pk},
                    ),
                    "eliminar_url": reverse(
                        "despachos_pacientes:entrega_paciente_eliminar_detalle",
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

    return redirect("despachos_pacientes:entrega_paciente_detalle", pk=pk)


@login_required
@requiere_permiso('despachos_pacientes:entrega_paciente_panel')
@require_POST
def entrega_paciente_eliminar_detalle(request, pk, detalle_id):
    entrega = get_object_or_404(EntregaPaciente, pk=pk)
    detalle = get_object_or_404(EntregaPacienteDetalle, pk=detalle_id, entrega_fk=entrega)

    tiene_escaneos = detalle.unidades_escaneadas.filter(anulado=False).exists()
    if tiene_escaneos:
        messages.error(
            request,
            "No puede eliminar esta fila porque tiene unidades entregadas. Anúlelas primero."
        )
    else:
        detalle.delete()
        messages.success(request, "Fila eliminada.")

    return redirect("despachos_pacientes:entrega_paciente_detalle", pk=pk)


# ══════════════════════════════════════════════════════════════════════════════
# PANTALLA 2: Escaneo de unidades
# ══════════════════════════════════════════════════════════════════════════════

@login_required
@requiere_permiso('despachos_pacientes:entrega_paciente_panel')
def entrega_paciente_escaneo(request, pk, detalle_id):
    entrega = get_object_or_404(
        EntregaPaciente.objects.select_related("hospital_fk", "tipo_paciente_fk"), pk=pk
    )
    detalle = get_object_or_404(
        EntregaPacienteDetalle.objects.select_related(
            "tipo_hemocomponente_fk", "grupo_sanguineo_fk"
        ),
        pk=detalle_id,
        entrega_fk=entrega,
    )
    escaneadas = detalle.unidades_escaneadas.select_related(
        "tipo_tarifa_fk",
        "usuario_registro_fk",
        "bolsa_hija_fk",
        "inventario_pediatrico_fk",
        "inventario_lavado_fk",
        "inventario_str_fk",
    ).order_by("-escaneado_en")

    sugerencias = sugerir_unidades_para_detalle(detalle)
    try:
        tc = Decimal(str(entrega.tipo_cambio_moneda_oficial or "1"))
    except Exception:
        tc = Decimal("1")

    # Si el usuario logueado tiene un PersonalResponsable asociado, se
    # precarga automáticamente (hidden input) y no se muestra el select.
    responsable_actual = getattr(request.user, "personal_responsable", None)
    responsables = None
    if not responsable_actual:
        responsables = PersonalResponsable.objects.filter(activo=True).order_by("nombre")

    return render(request, "despachos_pacientes/entrega_paciente_escaneo.html", {
        "entrega": entrega,
        "detalle": detalle,
        "escaneadas": escaneadas,
        "sugerencias": sugerencias,
        "tipo_cambio": tc,
        "responsable_actual": responsable_actual,
        "responsables": responsables,
    })


@login_required
@requiere_permiso('despachos_pacientes:entrega_paciente_panel')
@require_POST
def entrega_paciente_escanear_unidad(request, pk, detalle_id):
    entrega = get_object_or_404(EntregaPaciente, pk=pk)
    detalle = get_object_or_404(EntregaPacienteDetalle, pk=detalle_id, entrega_fk=entrega)

    codigo = request.POST.get("codigo", "").strip()
    tipo_tarifa_id = request.POST.get("tipo_tarifa_id")
    responsable_id = request.POST.get("responsable_id")

    if not codigo:
        messages.error(request, "Debe ingresar un código de barras.")
        return redirect("despachos_pacientes:entrega_paciente_escaneo", pk=pk, detalle_id=detalle_id)

    if not tipo_tarifa_id:
        messages.error(request, "Debe seleccionar una tarifa antes de registrar.")
        return redirect("despachos_pacientes:entrega_paciente_escaneo", pk=pk, detalle_id=detalle_id)

    # Si el usuario logueado tiene un PersonalResponsable asociado, se usa
    # ese directamente (no se confía en el responsable_id enviado por POST
    # para no permitir suplantar a otro responsable).
    responsable = getattr(request.user, "personal_responsable", None)
    if not responsable and responsable_id:
        try:
            responsable = PersonalResponsable.objects.get(pk=responsable_id)
        except PersonalResponsable.DoesNotExist:
            pass

    try:
        escaneo = escanear_unidad_entrega(detalle, codigo, tipo_tarifa_id, responsable)
        messages.success(request, f"Unidad {escaneo} registrada correctamente.")
    except ValidationError as e:
        msgs = e.messages if hasattr(e, "messages") else [str(e)]
        messages.error(request, " | ".join(msgs))
    except Exception as e:
        messages.error(request, f"Error inesperado: {e}")

    return redirect("despachos_pacientes:entrega_paciente_escaneo", pk=pk, detalle_id=detalle_id)


@login_required
@requiere_permiso('despachos_pacientes:entrega_paciente_panel')
@require_POST
def entrega_paciente_anular_escaneo(request, pk, detalle_id, escaneo_id):
    entrega = get_object_or_404(EntregaPaciente, pk=pk)
    detalle = get_object_or_404(EntregaPacienteDetalle, pk=detalle_id, entrega_fk=entrega)
    escaneo = get_object_or_404(
        EntregaPacienteUnidades,
        pk=escaneo_id,
        entrega_detalle_fk=detalle,
        anulado=False,
    )

    motivo = request.POST.get("motivo_anulacion", "").strip()
    if not motivo:
        messages.error(request, "Debe ingresar el motivo de anulación.")
        return redirect("despachos_pacientes:entrega_paciente_escaneo", pk=pk, detalle_id=detalle_id)

    try:
        anular_unidad_entregada(escaneo, motivo)
        messages.warning(
            request,
            "Unidad anulada y devuelta a EN ALMACEN. "
            "Requiere nueva asignación de posición física."
        )
    except ValidationError as e:
        msgs = e.messages if hasattr(e, "messages") else [str(e)]
        messages.error(request, " | ".join(msgs))
    except Exception as e:
        messages.error(request, f"Error al anular: {e}")

    return redirect("despachos_pacientes:entrega_paciente_escaneo", pk=pk, detalle_id=detalle_id)


# ══════════════════════════════════════════════════════════════════════════════
# AJAX: Buscar unidad
# ══════════════════════════════════════════════════════════════════════════════

@login_required
def entrega_paciente_buscar_codigo(request):
    codigo = request.GET.get("codigo", "").strip()
    detalle_id = request.GET.get("detalle_id")

    if not codigo:
        return JsonResponse({"ok": False, "error": "Ingrese un código de barras."})

    unidad = buscar_unidad_por_codigo_entrega(codigo)
    if not unidad:
        return JsonResponse({"ok": False, "error": "Código no encontrado en inventario."})

    estado = unidad.get("estado", "-")
    puede_registrar = (estado == "EN ALMACEN")
    error_bloqueo = "" if puede_registrar else (
        f"La unidad no está disponible para entrega (estado actual: {estado})."
    )

    if puede_registrar:
        inv_unidad = unidad.get("inventario_unidad")
        if inv_unidad and inv_unidad.esta_vencida():
            puede_registrar = False
            error_bloqueo = (
                f"La unidad está VENCIDA (venció el {unidad.get('vencimiento')}) "
                "y no puede entregarse."
            )

    advertencias = []
    if detalle_id:
        try:
            detalle = EntregaPacienteDetalle.objects.select_related(
                "tipo_hemocomponente_fk", "grupo_sanguineo_fk"
            ).get(pk=detalle_id)
            try:
                validar_unidad_coincide_con_detalle(unidad, detalle)
            except ValidationError as e:
                msgs = e.messages if hasattr(e, "messages") else [str(e)]
                advertencias.extend(msgs)
        except EntregaPacienteDetalle.DoesNotExist:
            return JsonResponse({"ok": False, "error": "Detalle no encontrado."})

    tarifas = obtener_tarifas_disponibles(unidad)

    alma = unidad.get("almacenamiento")
    ubicacion = "Sin posición asignada"
    if alma and hasattr(alma, "tipo_posicion_fk") and alma.tipo_posicion_fk:
        ubicacion = str(alma.tipo_posicion_fk)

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
        "ubicacion": ubicacion,
        "tarifas": tarifas,
        "advertencias": advertencias,
    })


# ══════════════════════════════════════════════════════════════════════════════
# LISTADO
# ══════════════════════════════════════════════════════════════════════════════

@login_required
@requiere_permiso('despachos_pacientes:entrega_paciente_listar')
def entrega_paciente_listar(request):
    fecha_inicio  = request.GET.get("fecha_inicio", "")
    fecha_fin     = request.GET.get("fecha_fin", "")
    q_paciente    = request.GET.get("q", "")
    nro_solicitud = request.GET.get("nro_solicitud", "").strip()

    from django.db.models import Sum
    qs = EntregaPaciente.objects.select_related(
        "hospital_fk", "tipo_paciente_fk"
    ).annotate(
        precio_total_usd=Sum("detalles__precio_total_fila")
    ).order_by("-id")

    if fecha_inicio:
        qs = qs.filter(fecha_entrega__gte=fecha_inicio)
    if fecha_fin:
        qs = qs.filter(fecha_entrega__lte=fecha_fin)
    if q_paciente:
        from django.db.models import Q
        qs = qs.filter(
            Q(nombre_paciente__icontains=q_paciente) |
            Q(documento__icontains=q_paciente)
        )
    if nro_solicitud:
        qs = qs.filter(numero_solicitud__icontains=nro_solicitud)

    return render(request, "despachos_pacientes/entrega_paciente_list.html", {
        "entregas": qs,
        "fecha_inicio": fecha_inicio,
        "fecha_fin": fecha_fin,
        "q_paciente": q_paciente,
        "nro_solicitud": nro_solicitud,
    })


# ══════════════════════════════════════════════════════════════════════════════
# PDF
# ══════════════════════════════════════════════════════════════════════════════

@login_required
@requiere_permiso('despachos_pacientes:entrega_paciente_listar')
def entrega_paciente_pdf(request, pk):
    from reportlab.lib.pagesizes import letter
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import cm
    from reportlab.lib import colors
    from reportlab.platypus import (
        SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer,
        HRFlowable, KeepTogether,
    )

    entrega = get_object_or_404(
        EntregaPaciente.objects.select_related("hospital_fk", "tipo_paciente_fk"), pk=pk
    )
    detalles = entrega.detalles.select_related(
        "tipo_hemocomponente_fk", "grupo_sanguineo_fk"
    ).prefetch_related(
        "unidades_escaneadas__tipo_tarifa_fk",
        "unidades_escaneadas__bolsa_hija_fk__codigo_barra_padre_fk__donacion_fk__donante_fk",
        "unidades_escaneadas__inventario_pediatrico_fk",
        "unidades_escaneadas__inventario_lavado_fk",
        "unidades_escaneadas__inventario_str_fk",
    ).all()

    total_usd, total_bs = calcular_totales_entrega(entrega)
    try:
        tc = Decimal(str(entrega.tipo_cambio_moneda_oficial or "1"))
    except Exception:
        tc = Decimal("1")

    response = HttpResponse(content_type="application/pdf")
    response["Content-Disposition"] = (
        f'inline; filename="entrega_paciente_{entrega.numero_solicitud}.pdf"'
    )

    doc = SimpleDocTemplate(
        response, pagesize=letter,
        rightMargin=1.8 * cm, leftMargin=1.8 * cm,
        topMargin=1.5 * cm, bottomMargin=1.5 * cm,
    )
    styles = getSampleStyleSheet()

    ROJO       = colors.HexColor("#C0392B")
    GRIS_OSC   = colors.HexColor("#555555")
    GRIS_CLARO = colors.HexColor("#F2F2F2")
    AZUL_HDR   = colors.HexColor("#2C3E50")
    BLANCO     = colors.white

    est_inst  = ParagraphStyle("inst", parent=styles["Normal"],
                               fontSize=9, textColor=GRIS_OSC, leading=12)
    est_tit   = ParagraphStyle("tit", parent=styles["Normal"],
                               fontSize=13, fontName="Helvetica-Bold",
                               textColor=ROJO, alignment=1, spaceBefore=4, spaceAfter=4)
    est_lbl   = ParagraphStyle("lbl", parent=styles["Normal"],
                               fontSize=7.5, fontName="Helvetica-Bold", textColor=GRIS_OSC)
    est_dato  = ParagraphStyle("dat", parent=styles["Normal"], fontSize=8.5)
    est_phdr  = ParagraphStyle("ph", parent=styles["Normal"],
                               fontSize=9, fontName="Helvetica-Bold", textColor=BLANCO)
    est_nota  = ParagraphStyle("nota", parent=styles["Normal"],
                               fontSize=7, textColor=GRIS_OSC, alignment=1)
    story = []

    # ── Encabezado ──────────────────────────────────────────────────────────
    hdr_izq = [
        Paragraph("<b>CAJA NACIONAL DE SALUD</b>", est_inst),
        Paragraph("BANCO DE SANGRE", est_inst),
        Paragraph("Calle Claudio Sanjinés S/N, Zona Miraflores, La Paz, Bolivia", est_inst),
    ]
    hdr_nro = Table(
        [[Paragraph("N° Solicitud", est_inst)],
         [Paragraph(f"<b>{entrega.numero_solicitud}</b>",
                    ParagraphStyle("ns", parent=styles["Normal"], fontSize=14,
                                   fontName="Helvetica-Bold", alignment=1))]],
        colWidths=[3 * cm],
    )
    hdr_nro.setStyle(TableStyle([
        ("BOX", (0, 0), (-1, -1), 1, ROJO),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    ancho = 17.0 * cm
    hdr_t = Table([[hdr_izq, hdr_nro]], colWidths=[ancho - 3.2 * cm, 3.2 * cm])
    hdr_t.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
    ]))
    story.append(hdr_t)
    story.append(Spacer(1, 0.25 * cm))
    story.append(HRFlowable(width="100%", thickness=2, color=ROJO, spaceAfter=6))

    # ── Título ──────────────────────────────────────────────────────────────
    story.append(Paragraph("ENTREGA DE HEMOCOMPONENTES A PACIENTE", est_tit))
    story.append(HRFlowable(width="100%", thickness=0.5, color=GRIS_OSC, spaceAfter=6))

    # ── Bloque informativo ───────────────────────────────────────────────────
    fecha_str = entrega.fecha_entrega.strftime("%d/%m/%Y") if entrega.fecha_entrega else "—"
    hora_str  = entrega.hora_entrega.strftime("%H:%M") if entrega.hora_entrega else "—"

    def celda(label, valor):
        return [Paragraph(label, est_lbl), Paragraph(str(valor) if valor else "—", est_dato)]

    info_data = [
        [celda("N° SOLICITUD", entrega.numero_solicitud), celda("FECHA", fecha_str)],
        [celda("PACIENTE", entrega.nombre_paciente), celda("HORA", hora_str)],
        [celda("DOCUMENTO", entrega.documento or "—"),
         celda("HOSPITAL", str(entrega.hospital_fk) if entrega.hospital_fk else "—")],
        [celda("TIPO PACIENTE", str(entrega.tipo_paciente_fk) if entrega.tipo_paciente_fk else "—"),
         celda("TIPO DE CAMBIO", f"1 USD = {entrega.tipo_cambio_moneda_oficial or '—'} Bs")],
    ]
    col_a = ancho * 0.52
    col_b = ancho - col_a
    info_t = Table(info_data, colWidths=[col_a, col_b])
    info_t.setStyle(TableStyle([
        ("FONTSIZE", (0, 0), (-1, -1), 8.5),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("ROWBACKGROUNDS", (0, 0), (-1, -1), [GRIS_CLARO, BLANCO]),
        ("BOX", (0, 0), (-1, -1), 0.5, colors.grey),
        ("INNERGRID", (0, 0), (-1, -1), 0.3, colors.lightgrey),
    ]))
    story.append(info_t)
    story.append(Spacer(1, 0.35 * cm))

    # ── Bloques por producto ─────────────────────────────────────────────────
    for det in detalles:
        nombre_hemo = (
            det.tipo_hemocomponente_fk.caracteristica or str(det.tipo_hemocomponente_fk)
        ) if det.tipo_hemocomponente_fk else "—"
        grupo_str = str(det.grupo_sanguineo_fk) if det.grupo_sanguineo_fk else "—"

        prod_hdr_data = [[
            Paragraph(f"<b>{nombre_hemo}</b>  |  Grupo: <b>{grupo_str}</b>", est_phdr),
            Paragraph(
                f"Solicitado: <b>{det.cantidad_solicitada}</b>  "
                f"Entregado: <b>{det.cantidad_entregada}</b>",
                ParagraphStyle("ph2", parent=styles["Normal"],
                               fontSize=8.5, textColor=BLANCO, alignment=2),
            ),
        ]]
        prod_hdr_t = Table(prod_hdr_data, colWidths=[ancho * 0.65, ancho * 0.35])
        prod_hdr_t.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), AZUL_HDR),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("TOPPADDING", (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ("LEFTPADDING", (0, 0), (-1, -1), 8),
            ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ]))

        escaneos = [e for e in det.unidades_escaneadas.all() if not e.anulado]

        if escaneos:
            esc_rows = [["Nro. Hemocomponente", "Código de Donante", "Precio Unitario"]]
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
                    cod_hemo = esc.inventario_pediatrico_fk.codigo_barras_pediatrico
                    cod_donante = "—"
                elif esc.inventario_lavado_fk:
                    cod_hemo = esc.inventario_lavado_fk.codigo_barras_lavado
                    cod_donante = "—"
                elif esc.inventario_str_fk:
                    cod_hemo = esc.inventario_str_fk.codigo_barras_str
                    cod_donante = "—"
                else:
                    cod_hemo = "—"
                    cod_donante = "—"
                precio_usd = esc.precio_unitario_aplicado or Decimal("0.00")
                precio_bs  = precio_usd * tc
                esc_rows.append([
                    cod_hemo,
                    cod_donante,
                    f"${precio_usd:.2f}  /  Bs {precio_bs:.2f}",
                ])

            col_hemo   = ancho * 0.40
            col_don    = ancho * 0.30
            col_precio = ancho - col_hemo - col_don
            esc_t = Table(esc_rows, colWidths=[col_hemo, col_don, col_precio])
            esc_t.setStyle(TableStyle([
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#D5D8DC")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [BLANCO, GRIS_CLARO]),
                ("GRID", (0, 0), (-1, -1), 0.3, colors.grey),
                ("ALIGN", (2, 0), (2, -1), "RIGHT"),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, -1), 3),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
                ("LEFTPADDING", (0, 0), (-1, -1), 5),
                ("RIGHTPADDING", (0, 0), (-1, -1), 5),
            ]))
        else:
            esc_t = Paragraph(
                "<i>Sin unidades entregadas para este producto.</i>",
                ParagraphStyle("vacio", parent=styles["Normal"],
                               fontSize=8, textColor=colors.grey, leftIndent=8),
            )

        story.append(KeepTogether([prod_hdr_t, esc_t, Spacer(1, 0.25 * cm)]))

    # ── Fila de totales ──────────────────────────────────────────────────────
    story.append(HRFlowable(width="100%", thickness=1, color=GRIS_OSC, spaceBefore=4, spaceAfter=4))
    tot_data = [[
        Paragraph("<b>Total General</b>",
                  ParagraphStyle("tg", parent=styles["Normal"],
                                 fontSize=9, fontName="Helvetica-Bold", alignment=1)),
        Paragraph("<b>Total Descuentos  Bs 0.00</b>",
                  ParagraphStyle("td", parent=styles["Normal"],
                                 fontSize=8.5, alignment=1, textColor=GRIS_OSC)),
        Paragraph(f"<b>Total a Pagar  ${total_usd:.2f}  /  Bs {total_bs:.2f}</b>",
                  ParagraphStyle("tp", parent=styles["Normal"],
                                 fontSize=9, fontName="Helvetica-Bold",
                                 alignment=2, textColor=ROJO)),
    ]]
    tot_t = Table(tot_data, colWidths=[ancho / 3, ancho / 3, ancho / 3])
    tot_t.setStyle(TableStyle([
        ("BOX", (0, 0), (-1, -1), 0.5, GRIS_OSC),
        ("INNERGRID", (0, 0), (-1, -1), 0.3, colors.lightgrey),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    story.append(tot_t)
    story.append(Spacer(1, 1.2 * cm))

    # ── Firmas ───────────────────────────────────────────────────────────────
    firma_data = [[
        Table([
            [Paragraph("_________________________________", est_nota)],
            [Paragraph("<b>Entregado por</b>", est_nota)],
            [Paragraph("Banco de Sangre", est_nota)],
        ], colWidths=[ancho / 2 - 0.5 * cm]),
        Table([
            [Paragraph("_________________________________", est_nota)],
            [Paragraph("<b>Recibo conforme</b>", est_nota)],
            [Paragraph(f"Paciente: {entrega.nombre_paciente}", est_nota)],
        ], colWidths=[ancho / 2 - 0.5 * cm]),
    ]]
    firma_t = Table(firma_data, colWidths=[ancho / 2, ancho / 2])
    firma_t.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
    ]))
    story.append(firma_t)

    doc.build(story)
    return response


# ══════════════════════════════════════════════════════════════════════════════
# RESERVAS
# ══════════════════════════════════════════════════════════════════════════════

@login_required
@requiere_permiso('despachos_pacientes:reserva_listar')
def reserva_panel(request):
    reservas_activas = ReservaHemocomponente.objects.filter(
        anulaciones__isnull=True
    ).select_related("usuario_responsable_fk").order_by("-fecha_reserva")[:20]
    responsables = PersonalResponsable.objects.all().order_by("nombre")

    if request.method == "POST":
        codigo = request.POST.get("codigo_unidad", "").strip()
        nombre_paciente = request.POST.get("nombre_paciente", "").strip()
        documento = request.POST.get("documento_paciente", "").strip()
        observacion = request.POST.get("motivo", "").strip()
        responsable_id = request.POST.get("usuario_responsable_fk")

        responsable = None
        if responsable_id:
            try:
                responsable = PersonalResponsable.objects.get(pk=responsable_id)
            except PersonalResponsable.DoesNotExist:
                pass

        if not codigo or not nombre_paciente:
            messages.error(request, "Código y nombre del paciente son obligatorios.")
        else:
            try:
                reservar_unidad_por_codigo(codigo, nombre_paciente, documento, observacion, responsable)
                messages.success(request, f"Unidad {codigo} reservada para {nombre_paciente}.")
                return redirect("despachos_pacientes:reserva_panel")
            except ValidationError as e:
                msgs = e.messages if hasattr(e, "messages") else [str(e)]
                messages.error(request, " | ".join(msgs))

    return render(request, "despachos_pacientes/reserva_panel.html", {
        "reservas_activas": reservas_activas,
        "responsables": responsables,
    })


@login_required
@requiere_permiso('despachos_pacientes:reserva_listar')
def reserva_listar(request):
    reservas = ReservaHemocomponente.objects.select_related(
        "usuario_responsable_fk"
    ).prefetch_related("anulaciones").order_by("-fecha_reserva")
    responsables = PersonalResponsable.objects.all().order_by("nombre")
    return render(request, "despachos_pacientes/reserva_list.html", {
        "reservas": reservas,
        "responsables": responsables,
    })


@login_required
@requiere_permiso('despachos_pacientes:reserva_listar')
@require_POST
def reserva_anular(request, reserva_id):
    reserva = get_object_or_404(ReservaHemocomponente, pk=reserva_id)
    motivo = request.POST.get("motivo_anulacion", "").strip()
    if not motivo:
        messages.error(request, "Debe ingresar el motivo de anulación.")
        return redirect("despachos_pacientes:reserva_listar")

    responsable_id = request.POST.get("responsable_id")
    responsable = None
    if responsable_id:
        try:
            responsable = PersonalResponsable.objects.get(pk=responsable_id)
        except PersonalResponsable.DoesNotExist:
            pass

    try:
        anular_reserva(reserva, motivo, responsable)
        messages.success(request, "Reserva anulada. Unidad devuelta a EN ALMACEN.")
    except ValidationError as e:
        msgs = e.messages if hasattr(e, "messages") else [str(e)]
        messages.error(request, " | ".join(msgs))
    except Exception as e:
        messages.error(request, f"Error al anular: {e}")

    return redirect("despachos_pacientes:reserva_listar")

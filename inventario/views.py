import json
from datetime import timedelta

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from panel.utils.permisos import requiere_permiso
from django.db.models import Count
from django.http import JsonResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone

from centros.models import EquipoAlmacenamiento
from inventario.models import (
    Almacenamiento,
    TipoPosicion,
    InventarioUnidad,
    EstadoInventario,
    InventarioResumenDiario,
)
from inventario.forms import FiltroStockForm, BusquedaTrazabilidadForm
from inventario.services.almacenamiento_service import (
    obtener_almacenamiento_activo,
    obtener_posiciones_libres,
    crear_almacenamiento,
)
from inventario.services.inventario_service import (
    resolver_tipo_y_objeto,
    obtener_stock_en_almacen,
    obtener_stock_critico,
    obtener_resumen_por_hemocomponente_y_grupo,
    obtener_trazabilidad_unidad,
    ejecutar_resumen_diario,
    marcar_vencidas_automaticamente,
)
from produccion.models import BolsaHija
from procesamiento.models import InventarioPediatrico, InventarioLavado, InventarioStr
from productos.models import TipoHemocomponente
from base.models import GrupoSanguineo


# ── Colores por estado, reutilizados en dashboard y alertas ──────────────────
ESTADO_COLORES = {
    "EN ALMACEN": "#26B99A",
    "DISTRIBUIDO": "#4a6fa5",
    "ENTREGADO A PACIENTE": "#6f42c1",
    "DADO DE BAJA": "#dc3545",
    "VENCIDO": "#e8a000",
    "RECHAZADO": "#6c757d",
    "CUARENTENA": "#ffc107",
    "RESERVADO": "#17a2b8",
}

_ORDEN_GRUPOS = ["O+", "O-", "A+", "A-", "B+", "B-", "AB+", "AB-"]

_ETIQUETA_TIPO_UNIDAD = {
    "bolsa_hija": ("BOLSA HIJA", "badge-primary"),
    "pediatrico": ("PEDIÁTRICO", "badge-info"),
    "lavado": ("LAVADO", "badge-success"),
    "str": ("STR", "badge-warning"),
}


def _ubicacion_actual(unidad):
    tipo, objeto, _campo = resolver_tipo_y_objeto(unidad)

    if not tipo:
        return "Sin ubicación"

    activo = obtener_almacenamiento_activo(objeto, tipo)

    if not activo:
        return "Sin ubicación"

    posicion = activo.tipo_posicion_fk
    return f"{posicion.equipo_almacenamiento_fk} — F{posicion.fila}C{posicion.columna}"


def _fila_stock(unidad):
    tipo, _objeto, _campo = resolver_tipo_y_objeto(unidad)
    etiqueta, badge = _ETIQUETA_TIPO_UNIDAD.get(tipo, ("—", "badge-secondary"))

    return {
        "unidad": unidad,
        "codigo": str(unidad),
        "tipo_etiqueta": etiqueta,
        "tipo_badge": badge,
        "hemocomponente": unidad.obtener_tipo_hemocomponente(),
        "grupo": unidad.obtener_grupo_sanguineo(),
        "fecha_vencimiento": unidad.obtener_fecha_vencimiento(),
        "vencida": unidad.esta_vencida(),
        "ubicacion": _ubicacion_actual(unidad),
    }


def buscar_unidad_por_codigo(codigo):
    bolsa_hija = BolsaHija.objects.filter(codigo_hijo=codigo).first()
    if bolsa_hija:
        return {
            "tipo": "bolsa_hija",
            "objeto": bolsa_hija,
            "codigo": bolsa_hija.codigo_hijo,
            "grupo": bolsa_hija.id_grupo_sanguineo,
            "hemocomponente": bolsa_hija.tipo_hemocomponente_fk,
            "volumen": bolsa_hija.volumen_fk,
            "vencimiento": bolsa_hija.fecha_vencimiento,
        }

    pediatrico = InventarioPediatrico.objects.filter(codigo_barras_pediatrico=codigo).first()
    if pediatrico:
        return {
            "tipo": "pediatrico",
            "objeto": pediatrico,
            "codigo": pediatrico.codigo_barras_pediatrico,
            "grupo": pediatrico.id_grupo_sanguineo,
            "hemocomponente": pediatrico.tipo_hemocomponente,
            "volumen": pediatrico.volumen,
            "vencimiento": pediatrico.fecha_vencimiento,
        }

    lavado = InventarioLavado.objects.filter(codigo_barras_lavado=codigo).first()
    if lavado:
        return {
            "tipo": "lavado",
            "objeto": lavado,
            "codigo": lavado.codigo_barras_lavado,
            "grupo": lavado.id_grupo_sanguineo,
            "hemocomponente": lavado.tipo_hemocomponente,
            "volumen": lavado.volumen,
            "vencimiento": lavado.fecha_vencimiento,
        }

    str_obj = InventarioStr.objects.filter(codigo_barras_str=codigo).first()
    if str_obj:
        return {
            "tipo": "str",
            "objeto": str_obj,
            "codigo": str_obj.codigo_barras_str,
            "grupo": str_obj.id_grupo_sanguineo,
            "hemocomponente": str_obj.tipo_hemocomponente,
            "volumen": str_obj.volumen,
            "vencimiento": str_obj.fecha_vencimiento,
        }

    return None


@login_required
@requiere_permiso('inventario:almacenamiento_panel')
def almacenamiento_panel(request):
    equipos = EquipoAlmacenamiento.objects.all().order_by("descripcion")

    return render(
        request,
        "inventario/almacenamiento_panel.html",
        {
            "equipos": equipos
        }
    )


@login_required
def almacenamiento_buscar_codigo(request):
    codigo = request.GET.get("codigo", "").strip()

    if not codigo:
        return JsonResponse({
            "ok": False,
            "error": "Debe ingresar un código de barras."
        }, status=400)

    unidad = buscar_unidad_por_codigo(codigo)

    if not unidad:
        return JsonResponse({
            "ok": False,
            "error": "No se encontró ninguna unidad con ese código."
        }, status=404)

    objeto = unidad["objeto"]

    existe_almacenamiento = obtener_almacenamiento_activo(objeto, unidad["tipo"]) is not None

    if existe_almacenamiento:
        return JsonResponse({
            "ok": False,
            "error": "Esta unidad ya se encuentra almacenada en una posición activa."
        }, status=400)

    return JsonResponse({
        "ok": True,
        "tipo": unidad["tipo"],
        "codigo": unidad["codigo"],
        "grupo": str(unidad["grupo"]) if unidad["grupo"] else "-",
        "hemocomponente": str(unidad["hemocomponente"]) if unidad["hemocomponente"] else "-",
        "volumen": str(unidad["volumen"]) if unidad["volumen"] else "-",
        "vencimiento": str(unidad["vencimiento"]) if unidad["vencimiento"] else "-",
    })


@login_required
def posiciones_libres_por_equipo(request):
    equipo_id = request.GET.get("equipo_id")

    # Usa almacenamiento real como fuente de verdad, no el flag ocupada.
    posiciones = obtener_posiciones_libres(equipo_id)

    data = [
        {
            "id": p.id,
            "texto": f"Fila {p.fila} - Columna {p.columna}"
        }
        for p in posiciones
    ]

    return JsonResponse({
        "ok": True,
        "posiciones": data
    })


@login_required
@requiere_permiso('inventario:almacenamiento_panel')
def almacenamiento_registrar(request):
    if request.method != "POST":
        return redirect("inventario:almacenamiento_panel")

    from django.core.exceptions import ValidationError

    codigo = request.POST.get("codigo", "").strip()
    posicion_id = request.POST.get("tipo_posicion_id")

    unidad = buscar_unidad_por_codigo(codigo)

    if not unidad:
        messages.error(request, "No se encontró ninguna unidad con ese código.")
        return redirect("inventario:almacenamiento_panel")

    posicion = get_object_or_404(TipoPosicion, id=posicion_id)

    try:
        crear_almacenamiento(unidad["objeto"], unidad["tipo"], posicion)
        messages.success(
            request,
            "Unidad almacenada correctamente. La posición fue marcada como ocupada."
        )
    except ValidationError as e:
        msgs = e.messages if hasattr(e, 'messages') else [str(e)]
        messages.error(request, " | ".join(msgs))

    return redirect("inventario:almacenamiento_panel")


@login_required
@requiere_permiso('inventario:almacenamiento_listar')
def almacenamiento_listar(request):
    registros = Almacenamiento.objects.select_related(
        "tipo_posicion_fk",
        "tipo_posicion_fk__equipo_almacenamiento_fk",
        "bolsa_hija_fk",
        "inventario_pediatrico_fk",
        "inventario_lavado_fk",
        "inventario_str_fk",
    ).order_by("-id")

    return render(
        request,
        "inventario/almacenamiento_list.html",
        {
            "registros": registros
        }
    )


# ═══════════════════════════════════════════════════════════════════════════
# DASHBOARD, STOCK, TRAZABILIDAD Y GESTIÓN DE EQUIPOS
# ═══════════════════════════════════════════════════════════════════════════

@login_required
@requiere_permiso('inventario:inventario_dashboard')
def inventario_dashboard(request):
    hoy = timezone.localdate()

    # ── Tarjetas por estado: usa InventarioResumenDiario de hoy si existe ────
    resumen_hoy = InventarioResumenDiario.objects.filter(
        fecha=hoy
    ).select_related("estado_inventario_fk")

    totales_por_estado = {
        r.estado_inventario_fk.nombre_estado: r.total for r in resumen_hoy
    }

    if not totales_por_estado:
        conteo = InventarioUnidad.objects.values(
            "estado_inventario_fk__nombre_estado"
        ).annotate(total=Count("id"))
        totales_por_estado = {
            c["estado_inventario_fk__nombre_estado"]: c["total"] for c in conteo
        }

    tarjetas = []
    for estado in EstadoInventario.objects.all():
        total = totales_por_estado.get(estado.nombre_estado, 0)
        if total > 0:
            tarjetas.append({
                "id": estado.id,
                "nombre": estado.nombre_estado,
                "total": total,
                "color": ESTADO_COLORES.get(estado.nombre_estado, "#2A3F54"),
            })

    # ── Tabla cruzada hemocomponente x grupo sanguíneo (solo EN ALMACEN) ─────
    resumen_cruzado = obtener_resumen_por_hemocomponente_y_grupo()
    tipos = list(TipoHemocomponente.objects.all().order_by("codigo"))

    grupos_existentes = {
        str(g): g
        for g in GrupoSanguineo.objects.select_related("id_grupo_abo", "id_factor_rh").all()
    }
    grupos = [grupos_existentes[nombre] for nombre in _ORDEN_GRUPOS if nombre in grupos_existentes]

    filas_tabla = []
    for tipo in tipos:
        celdas = [resumen_cruzado.get((tipo.id, grupo.id), 0) for grupo in grupos]
        filas_tabla.append({
            "tipo": tipo,
            "celdas": celdas,
            "total_fila": sum(celdas),
        })

    totales_columna = [
        sum(resumen_cruzado.get((tipo.id, grupo.id), 0) for tipo in tipos)
        for grupo in grupos
    ]
    total_general = sum(totales_columna)

    # ── Alertas de vencimiento próximo (siguientes 3 días) ───────────────────
    alertas = []
    for unidad in obtener_stock_critico(dias=3)[:20]:
        vencimiento = unidad.obtener_fecha_vencimiento()
        dias_restantes = (vencimiento - hoy).days

        if dias_restantes <= 0:
            color = "#dc3545"
        elif dias_restantes == 1:
            color = "#e8a000"
        else:
            color = "#ffc107"

        alertas.append({
            "codigo": str(unidad),
            "hemocomponente": unidad.obtener_tipo_hemocomponente(),
            "grupo": unidad.obtener_grupo_sanguineo(),
            "fecha_vencimiento": vencimiento,
            "dias_restantes": dias_restantes,
            "color": color,
        })

    return render(
        request,
        "inventario/inventario_dashboard.html",
        {
            "tarjetas": tarjetas,
            "filas_tabla": filas_tabla,
            "grupos": grupos,
            "totales_columna": totales_columna,
            "total_general": total_general,
            "alertas": alertas,
            "hoy": hoy,
        }
    )


@login_required
@requiere_permiso('inventario:inventario_dashboard')
def inventario_ejecutar_resumen(request):
    if request.method != "POST":
        return redirect("inventario:inventario_dashboard")

    if not request.user.is_staff:
        messages.error(request, "No tiene permisos para ejecutar esta acción.")
        return redirect("inventario:inventario_dashboard")

    ok, error = ejecutar_resumen_diario()

    if ok:
        messages.success(request, "Resumen diario de inventario actualizado correctamente.")
    else:
        messages.error(request, f"No se pudo actualizar el resumen diario: {error}")

    return redirect("inventario:inventario_dashboard")


@login_required
@requiere_permiso('inventario:inventario_stock_listar')
def inventario_stock_listar(request):
    form = FiltroStockForm(request.GET or None)

    estado = None
    tipo_filtro = None
    grupo_filtro = None
    vencidas_solo = False
    fecha_desde = None
    fecha_hasta = None

    if form.is_valid():
        estado = form.cleaned_data.get("estado")
        tipo_filtro = form.cleaned_data.get("tipo_hemocomponente")
        grupo_filtro = form.cleaned_data.get("grupo_sanguineo")
        vencidas_solo = form.cleaned_data.get("vencidas_solo")
        fecha_desde = form.cleaned_data.get("fecha_desde")
        fecha_hasta = form.cleaned_data.get("fecha_hasta")

    codigo_busqueda = request.GET.get("codigo", "").strip().lower()

    unidades = InventarioUnidad.objects.select_related(
        "estado_inventario_fk",
        "bolsa_hija_fk__tipo_hemocomponente_fk", "bolsa_hija_fk__id_grupo_sanguineo", "bolsa_hija_fk__volumen_fk",
        "inventario_pediatrico_fk__tipo_hemocomponente", "inventario_pediatrico_fk__id_grupo_sanguineo", "inventario_pediatrico_fk__volumen",
        "inventario_lavado_fk__tipo_hemocomponente", "inventario_lavado_fk__id_grupo_sanguineo", "inventario_lavado_fk__volumen",
        "inventario_str_fk__tipo_hemocomponente", "inventario_str_fk__id_grupo_sanguineo", "inventario_str_fk__volumen",
    ).order_by("-id")

    if estado:
        unidades = unidades.filter(estado_inventario_fk=estado)
    if fecha_desde:
        unidades = unidades.filter(fecha_estado_actual__date__gte=fecha_desde)
    if fecha_hasta:
        unidades = unidades.filter(fecha_estado_actual__date__lte=fecha_hasta)

    filas = []
    for unidad in unidades:
        tipo_hemo = unidad.obtener_tipo_hemocomponente()
        grupo = unidad.obtener_grupo_sanguineo()
        codigo = str(unidad)

        if tipo_filtro and (not tipo_hemo or tipo_hemo.id != tipo_filtro.id):
            continue
        if grupo_filtro and (not grupo or grupo.id != grupo_filtro.id):
            continue
        if vencidas_solo and not unidad.esta_vencida():
            continue
        if codigo_busqueda and codigo_busqueda not in codigo.lower():
            continue

        filas.append(_fila_stock(unidad))

    return render(
        request,
        "inventario/inventario_stock_list.html",
        {
            "form": form,
            "filas": filas,
        }
    )


@login_required
@requiere_permiso('inventario:inventario_vencidas_listar')
def inventario_vencidas_listar(request):
    try:
        dias = int(request.GET.get("dias", 7))
    except (TypeError, ValueError):
        dias = 7

    if dias not in (1, 3, 7, 30):
        dias = 7

    hoy = timezone.localdate()
    limite = hoy + timedelta(days=dias)

    filas = []
    for unidad in obtener_stock_en_almacen():
        vencimiento = unidad.obtener_fecha_vencimiento()

        if not vencimiento or vencimiento > limite:
            continue

        filas.append(_fila_stock(unidad))

    return render(
        request,
        "inventario/inventario_vencidas_list.html",
        {
            "filas": filas,
            "dias": dias,
        }
    )


@login_required
@requiere_permiso('inventario:inventario_vencidas_listar')
def inventario_marcar_vencidas(request):
    if request.method != "POST":
        return redirect("inventario:inventario_vencidas_listar")

    if not request.user.is_staff:
        messages.error(request, "No tiene permisos para ejecutar esta acción.")
        return redirect("inventario:inventario_vencidas_listar")

    cantidad = marcar_vencidas_automaticamente()
    messages.success(request, f"{cantidad} unidad(es) marcada(s) como VENCIDO.")

    return redirect("inventario:inventario_vencidas_listar")


@login_required
def inventario_buscar_trazabilidad(request):
    form = BusquedaTrazabilidadForm(request.GET or None)

    if request.GET.get("codigo") and form.is_valid():
        return redirect(
            "inventario:inventario_trazabilidad_unidad",
            codigo=form.cleaned_data["codigo"].strip()
        )

    return render(
        request,
        "inventario/inventario_buscar_trazabilidad.html",
        {"form": form}
    )


@login_required
@requiere_permiso('inventario:inventario_buscar_trazabilidad')
def inventario_trazabilidad_unidad(request, codigo):
    datos = obtener_trazabilidad_unidad(codigo)

    return render(
        request,
        "inventario/inventario_trazabilidad.html",
        {
            "codigo_buscado": codigo,
            "datos": datos,
        }
    )


@login_required
@requiere_permiso('inventario:inventario_equipos_listar')
def inventario_equipos_listar(request):
    equipos = EquipoAlmacenamiento.objects.all().order_by("descripcion")

    filas = []
    for equipo in equipos:
        total = TipoPosicion.objects.filter(equipo_almacenamiento_fk=equipo).count()
        ocupadas = Almacenamiento.objects.filter(
            tipo_posicion_fk__equipo_almacenamiento_fk=equipo,
            fecha_liberacion__isnull=True,
        ).count()
        libres = total - ocupadas
        porcentaje = round((ocupadas / total) * 100) if total else 0

        filas.append({
            "equipo": equipo,
            "total": total,
            "ocupadas": ocupadas,
            "libres": libres,
            "porcentaje": porcentaje,
        })

    return render(
        request,
        "inventario/inventario_equipos_list.html",
        {"filas": filas}
    )


def _clave_orden_posicion(valor):
    try:
        return (0, int(valor))
    except (TypeError, ValueError):
        return (1, valor)


@login_required
@requiere_permiso('inventario:inventario_equipos_listar')
def inventario_equipo_posiciones(request, equipo_id):
    equipo = get_object_or_404(EquipoAlmacenamiento, id=equipo_id)

    posiciones = list(
        TipoPosicion.objects.filter(equipo_almacenamiento_fk=equipo)
    )
    posiciones.sort(
        key=lambda p: (_clave_orden_posicion(p.fila), _clave_orden_posicion(p.columna))
    )

    activos = Almacenamiento.objects.filter(
        tipo_posicion_fk__equipo_almacenamiento_fk=equipo,
        fecha_liberacion__isnull=True,
    ).select_related(
        "bolsa_hija_fk__tipo_hemocomponente_fk",
        "inventario_pediatrico_fk__tipo_hemocomponente",
        "inventario_lavado_fk__tipo_hemocomponente",
        "inventario_str_fk__tipo_hemocomponente",
    )
    activos_por_posicion = {a.tipo_posicion_fk_id: a for a in activos}

    grilla = []
    for posicion in posiciones:
        activo = activos_por_posicion.get(posicion.id)
        codigo = None
        hemocomponente = None

        if activo:
            if activo.bolsa_hija_fk_id:
                codigo = activo.bolsa_hija_fk.codigo_hijo
                hemocomponente = str(activo.bolsa_hija_fk.tipo_hemocomponente_fk)
            elif activo.inventario_pediatrico_fk_id:
                codigo = activo.inventario_pediatrico_fk.codigo_barras_pediatrico
                hemocomponente = str(activo.inventario_pediatrico_fk.tipo_hemocomponente)
            elif activo.inventario_lavado_fk_id:
                codigo = activo.inventario_lavado_fk.codigo_barras_lavado
                hemocomponente = str(activo.inventario_lavado_fk.tipo_hemocomponente)
            elif activo.inventario_str_fk_id:
                codigo = activo.inventario_str_fk.codigo_barras_str
                hemocomponente = str(activo.inventario_str_fk.tipo_hemocomponente)

        grilla.append({
            "posicion": posicion,
            "ocupada": activo is not None,
            "codigo": codigo,
            "hemocomponente": hemocomponente,
        })

    return render(
        request,
        "inventario/inventario_equipo_posiciones.html",
        {
            "equipo": equipo,
            "grilla": grilla,
            "num_columnas": equipo.numero_columnas or 1,
        }
    )


@login_required
@requiere_permiso('inventario:inventario_resumen_historico')
def inventario_resumen_historico(request):
    try:
        dias = int(request.GET.get("dias", 30))
    except (TypeError, ValueError):
        dias = 30

    if dias not in (7, 30, 90):
        dias = 30

    hoy = timezone.localdate()
    desde = hoy - timedelta(days=dias)

    registros = InventarioResumenDiario.objects.filter(
        fecha__gte=desde, fecha__lte=hoy
    ).select_related("estado_inventario_fk").order_by("fecha")

    fechas = sorted(set(r.fecha for r in registros))
    estados = sorted(set(r.estado_inventario_fk.nombre_estado for r in registros))

    mapa = {
        (r.fecha, r.estado_inventario_fk.nombre_estado): r.total for r in registros
    }

    series = [
        {
            "estado": estado,
            "color": ESTADO_COLORES.get(estado, "#2A3F54"),
            "datos": [mapa.get((fecha, estado), 0) for fecha in fechas],
        }
        for estado in estados
    ]

    datos_js = {
        "fechas": [f.strftime("%d/%m/%Y") for f in fechas],
        "series": series,
    }

    return render(
        request,
        "inventario/inventario_resumen_historico.html",
        {
            "hay_datos": bool(registros),
            "dias": dias,
            "datos_json": json.dumps(datos_js),
        }
    )
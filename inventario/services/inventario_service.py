"""
Servicio centralizado de consultas de stock, trazabilidad y mantenimiento
del inventario (dashboard, listados, alertas de vencimiento).

No duplicar estas consultas en views o services de otras apps — toda
lectura/escritura de stock agregado pasa por aquí. La lógica de posiciones
físicas sigue viviendo exclusivamente en almacenamiento_service.py.
"""
import logging
from datetime import datetime, timedelta

from django.db.models import Count
from django.utils import timezone

from inventario.models import (
    InventarioUnidad,
    EstadoInventario,
    InventarioResumenDiarioDetalle,
    generar_resumen_diario_inventario,
    generar_resumen_diario_inventario_detalle,
)

logger = logging.getLogger(__name__)


# ── Resolución del tipo polimórfico ───────────────────────────────────────────

_CAMPO_FK_POR_TIPO = {
    "bolsa_hija": "bolsa_hija_fk",
    "pediatrico": "inventario_pediatrico_fk",
    "lavado": "inventario_lavado_fk",
    "str": "inventario_str_fk",
}


def resolver_tipo_y_objeto(unidad: InventarioUnidad):
    """
    Dado un InventarioUnidad, devuelve (tipo: str, objeto, campo_fk: str) según
    cuál de las 4 FKs polimórficas está poblada. tipo/campo_fk usan las mismas
    claves que almacenamiento_service ("bolsa_hija", "pediatrico", "lavado", "str").
    Devuelve (None, None, None) si el registro no tiene ninguna unidad asociada
    (no debería ocurrir dado InventarioUnidad.clean(), pero se maneja defensivo).
    """
    if unidad.bolsa_hija_fk_id:
        return "bolsa_hija", unidad.bolsa_hija_fk, "bolsa_hija_fk"
    if unidad.inventario_pediatrico_fk_id:
        return "pediatrico", unidad.inventario_pediatrico_fk, "inventario_pediatrico_fk"
    if unidad.inventario_lavado_fk_id:
        return "lavado", unidad.inventario_lavado_fk, "inventario_lavado_fk"
    if unidad.inventario_str_fk_id:
        return "str", unidad.inventario_str_fk, "inventario_str_fk"
    return None, None, None


# ── select_related común para no repetir la lista en cada consulta ───────────

_SELECT_RELATED_POLIMORFICO = (
    "estado_inventario_fk",
    "bolsa_hija_fk__tipo_hemocomponente_fk",
    "bolsa_hija_fk__id_grupo_sanguineo",
    "bolsa_hija_fk__volumen_fk",
    "inventario_pediatrico_fk__tipo_hemocomponente",
    "inventario_pediatrico_fk__id_grupo_sanguineo",
    "inventario_pediatrico_fk__volumen",
    "inventario_lavado_fk__tipo_hemocomponente",
    "inventario_lavado_fk__id_grupo_sanguineo",
    "inventario_lavado_fk__volumen",
    "inventario_str_fk__tipo_hemocomponente",
    "inventario_str_fk__id_grupo_sanguineo",
    "inventario_str_fk__volumen",
)


# ── Consultas de stock ────────────────────────────────────────────────────────

def obtener_stock_por_estado(estado_nombre):
    """
    Queryset de InventarioUnidad filtrado por nombre_estado, con select_related
    de las 4 FKs polimórficas y sus relaciones (hemocomponente, grupo, volumen).
    Cada unidad expone `.esta_vencida()` (ya implementado en el modelo) para
    saber si está vencida sin necesidad de anotar en SQL (fecha_vencimiento
    vive en los 4 modelos hijos, no en InventarioUnidad).
    """
    return (
        InventarioUnidad.objects
        .filter(estado_inventario_fk__nombre_estado=estado_nombre)
        .select_related(*_SELECT_RELATED_POLIMORFICO)
    )


def obtener_stock_en_almacen():
    return obtener_stock_por_estado("EN ALMACEN")


def obtener_stock_critico(dias=3):
    """
    Unidades EN ALMACEN con fecha_vencimiento entre hoy y hoy+dias (inclusive).
    Ordenadas por fecha de vencimiento ascendente (las más urgentes primero).
    """
    hoy = timezone.localdate()
    limite = hoy + timedelta(days=dias)

    criticas = []
    for unidad in obtener_stock_en_almacen():
        vencimiento = unidad.obtener_fecha_vencimiento()
        if vencimiento and hoy <= vencimiento <= limite:
            criticas.append(unidad)

    criticas.sort(key=lambda u: u.obtener_fecha_vencimiento())
    return criticas


def obtener_resumen_por_hemocomponente_y_grupo():
    """
    Devuelve un dict {(tipo_hemocomponente_id, grupo_sanguineo_id): total} de
    unidades EN ALMACEN. Usa InventarioResumenDiarioDetalle de hoy si ya fue
    generado; si no, lo calcula en vivo recorriendo InventarioUnidad (mismo
    patrón que generar_resumen_diario_inventario_detalle).
    """
    hoy = timezone.localdate()

    detalles_hoy = InventarioResumenDiarioDetalle.objects.filter(
        fecha=hoy,
        estado_inventario_fk__nombre_estado="EN ALMACEN",
    )

    resumen = {}

    if detalles_hoy.exists():
        for detalle in detalles_hoy:
            resumen[(detalle.tipo_hemocomponente_fk_id, detalle.grupo_sanguineo_fk_id)] = detalle.total
        return resumen

    for unidad in obtener_stock_en_almacen():
        tipo = unidad.obtener_tipo_hemocomponente()
        grupo = unidad.obtener_grupo_sanguineo()

        if not tipo or not grupo:
            continue

        clave = (tipo.id, grupo.id)
        resumen[clave] = resumen.get(clave, 0) + 1

    return resumen


# ── Trazabilidad ──────────────────────────────────────────────────────────────

def _buscar_unidad_fisica_por_codigo(codigo):
    """
    Busca el código en los 4 modelos polimórficos. Devuelve (tipo, objeto,
    campo_fk) o (None, None, None) si no existe en ninguno.
    """
    from produccion.models import BolsaHija
    from procesamiento.models import InventarioPediatrico, InventarioLavado, InventarioStr

    bolsa = BolsaHija.objects.select_related(
        "tipo_hemocomponente_fk", "id_grupo_sanguineo", "volumen_fk"
    ).filter(codigo_hijo=codigo).first()
    if bolsa:
        return "bolsa_hija", bolsa, "bolsa_hija_fk"

    pediatrico = InventarioPediatrico.objects.select_related(
        "tipo_hemocomponente", "id_grupo_sanguineo", "volumen"
    ).filter(codigo_barras_pediatrico=codigo).first()
    if pediatrico:
        return "pediatrico", pediatrico, "inventario_pediatrico_fk"

    lavado = InventarioLavado.objects.select_related(
        "tipo_hemocomponente", "id_grupo_sanguineo", "volumen"
    ).filter(codigo_barras_lavado=codigo).first()
    if lavado:
        return "lavado", lavado, "inventario_lavado_fk"

    str_obj = InventarioStr.objects.select_related(
        "tipo_hemocomponente", "id_grupo_sanguineo", "volumen"
    ).filter(codigo_barras_str=codigo).first()
    if str_obj:
        return "str", str_obj, "inventario_str_fk"

    return None, None, None


_ETIQUETA_TIPO = {
    "bolsa_hija": "Bolsa Hija",
    "pediatrico": "Pediátrico",
    "lavado": "Lavado",
    "str": "STR (Sangre Total Reconstituida)",
}


def obtener_trazabilidad_unidad(codigo):
    """
    Devuelve un dict con la línea de vida completa de la unidad identificada
    por `codigo` (de cualquiera de los 4 tipos polimórficos):

        {
            "tipo": "bolsa_hija" | "pediatrico" | "lavado" | "str",
            "tipo_display": "Bolsa Hija" | ...,
            "codigo": str,
            "hemocomponente": TipoHemocomponente,
            "grupo": GrupoSanguineo,
            "volumen": Volumen,
            "fecha_vencimiento": date,
            "estado_actual": str,
            "eventos": [ {icono, color, titulo, fecha, detalle}, ... ],
        }

    Nunca incluye el nombre real del donante ni del paciente — solo códigos,
    hospital/tipo de paciente, y documento de paciente cuando corresponde.
    Devuelve None si el código no existe en el sistema.
    """
    from inventario.models import Almacenamiento
    from distribucion.models import DistribucionUnidadesEscaneadas
    from despachos_pacientes.models import EntregaPacienteUnidades, ReservaHemocomponente
    from rechazos.models import BajaHemocomponente

    tipo, objeto, campo_fk = _buscar_unidad_fisica_por_codigo(codigo)

    if not objeto:
        return None

    if tipo == "bolsa_hija":
        hemocomponente = objeto.tipo_hemocomponente_fk
        grupo = objeto.id_grupo_sanguineo
        volumen = objeto.volumen_fk
        fecha_creacion = datetime.combine(
            objeto.fecha_fraccionamiento, objeto.hora_fraccionamiento
        ) if objeto.fecha_fraccionamiento and objeto.hora_fraccionamiento else objeto.fecha_fraccionamiento
        detalle_creacion = "Fraccionamiento (Producción)"
    else:
        hemocomponente = objeto.tipo_hemocomponente
        grupo = objeto.id_grupo_sanguineo
        volumen = objeto.volumen
        fecha_creacion = (
            getattr(objeto, "fecha_fraccionamiento", None)
            or getattr(objeto, "fecha_reconstitucion", None)
            or getattr(objeto, "fecha_lavado", None)
        )
        detalle_creacion = "Procesamiento (%s)" % _ETIQUETA_TIPO[tipo]

    inventario = InventarioUnidad.objects.filter(
        **{campo_fk: objeto}
    ).select_related("estado_inventario_fk").first()

    estado_actual = inventario.estado_inventario_fk.nombre_estado if inventario else "SIN REGISTRO DE INVENTARIO"

    eventos = [{
        "icono": "fa-industry",
        "color": "#2A3F54",
        "titulo": "Creación de la unidad",
        "fecha": fecha_creacion,
        "detalle": detalle_creacion,
    }]

    # Almacenamientos (activo e histórico). Almacenamiento no registra fecha de
    # inicio, solo fecha_liberacion — se muestra "Sin fecha registrada" para el
    # evento de ingreso (limitación conocida del modelo, no se puede inventar).
    almacenamientos = Almacenamiento.objects.filter(
        **{campo_fk: objeto}
    ).select_related(
        "tipo_posicion_fk", "tipo_posicion_fk__equipo_almacenamiento_fk"
    ).order_by("id")

    for almacenamiento in almacenamientos:
        posicion = almacenamiento.tipo_posicion_fk
        eventos.append({
            "icono": "fa-archive",
            "color": "#26B99A",
            "titulo": "Almacenado",
            "fecha": None,
            "detalle": f"{posicion.equipo_almacenamiento_fk} — Fila {posicion.fila}, Columna {posicion.columna}",
        })

        if almacenamiento.fecha_liberacion:
            eventos.append({
                "icono": "fa-sign-out",
                "color": "#e8a000",
                "titulo": "Liberado de almacén",
                "fecha": almacenamiento.fecha_liberacion,
                "detalle": f"Posición {posicion.equipo_almacenamiento_fk} F{posicion.fila}C{posicion.columna} liberada",
            })

    # Distribución a Unidad Transfusional
    escaneos_distribucion = DistribucionUnidadesEscaneadas.objects.filter(
        **{campo_fk: objeto}
    ).select_related(
        "distribucion_detalle_fk__distribucion_fk__unidad_transfusional_fk"
    ).order_by("escaneado_en")

    for escaneo in escaneos_distribucion:
        distribucion = escaneo.distribucion_detalle_fk.distribucion_fk
        eventos.append({
            "icono": "fa-truck",
            "color": "#4a6fa5",
            "titulo": "Distribuido a Unidad Transfusional",
            "fecha": escaneo.escaneado_en,
            "detalle": f"Solicitud N° {distribucion.numero_solicitud} — {distribucion.unidad_transfusional_fk}",
        })

        for anulacion in escaneo.anulaciones.all():
            eventos.append({
                "icono": "fa-undo",
                "color": "#dc3545",
                "titulo": "Anulación de distribución",
                "fecha": anulacion.fecha_anulacion,
                "detalle": anulacion.motivo_anulacion,
            })

    # Entrega a paciente (sin nombre del paciente, por privacidad)
    escaneos_entrega = EntregaPacienteUnidades.objects.filter(
        **{campo_fk: objeto}
    ).select_related(
        "entrega_detalle_fk__entrega_fk__hospital_fk",
        "entrega_detalle_fk__entrega_fk__tipo_paciente_fk",
    ).order_by("escaneado_en")

    for escaneo in escaneos_entrega:
        entrega = escaneo.entrega_detalle_fk.entrega_fk
        eventos.append({
            "icono": "fa-hospital-o",
            "color": "#6f42c1",
            "titulo": "Entregado a paciente",
            "fecha": escaneo.escaneado_en,
            "detalle": (
                f"Solicitud N° {entrega.numero_solicitud} — {entrega.hospital_fk} "
                f"— Tipo paciente: {entrega.tipo_paciente_fk}"
            ),
        })

        for anulacion in escaneo.anulaciones.all():
            eventos.append({
                "icono": "fa-undo",
                "color": "#dc3545",
                "titulo": "Anulación de entrega",
                "fecha": anulacion.fecha_anulacion,
                "detalle": anulacion.motivo_anulacion,
            })

    # Bajas
    bajas = BajaHemocomponente.objects.filter(
        **{campo_fk: objeto}
    ).select_related("motivo_baja_fk").order_by("fecha_baja")

    for baja in bajas:
        eventos.append({
            "icono": "fa-times-circle",
            "color": "#dc3545",
            "titulo": "Dado de baja",
            "fecha": baja.fecha_baja,
            "detalle": str(baja.motivo_baja_fk),
        })

        for anulacion in baja.anulaciones.all():
            eventos.append({
                "icono": "fa-undo",
                "color": "#26B99A",
                "titulo": "Anulación de baja",
                "fecha": anulacion.fecha_anulacion,
                "detalle": anulacion.motivo_anulacion,
            })

    # Reservas (sin nombre del paciente, solo documento)
    reservas = ReservaHemocomponente.objects.filter(
        **{campo_fk: objeto}
    ).order_by("fecha_reserva")

    for reserva in reservas:
        eventos.append({
            "icono": "fa-bookmark",
            "color": "#17a2b8",
            "titulo": "Reservado",
            "fecha": reserva.fecha_reserva,
            "detalle": f"Documento paciente: {reserva.documento_paciente or '—'}",
        })

        for anulacion in reserva.anulaciones.all():
            eventos.append({
                "icono": "fa-undo",
                "color": "#26B99A",
                "titulo": "Anulación de reserva",
                "fecha": anulacion.fecha_anulacion,
                "detalle": anulacion.motivo_anulacion,
            })

    return {
        "tipo": tipo,
        "tipo_display": _ETIQUETA_TIPO[tipo],
        "codigo": codigo,
        "hemocomponente": hemocomponente,
        "grupo": grupo,
        "volumen": volumen,
        "fecha_vencimiento": objeto.fecha_vencimiento,
        "estado_actual": estado_actual,
        "eventos": eventos,
    }


# ── Mantenimiento ──────────────────────────────────────────────────────────────

def ejecutar_resumen_diario():
    """
    Genera el resumen diario (por estado y por hemocomponente/grupo) para hoy.
    Devuelve (ok: bool, error: str|None).
    """
    try:
        generar_resumen_diario_inventario()
        generar_resumen_diario_inventario_detalle()
        return True, None
    except Exception as exc:
        logger.exception("Error al ejecutar el resumen diario de inventario")
        return False, str(exc)


def marcar_vencidas_automaticamente():
    """
    Cambia a VENCIDO todas las unidades EN ALMACEN cuya fecha_vencimiento ya
    pasó. El cálculo de "cuáles" requiere resolver el tipo polimórfico en
    Python (no hay un campo fecha_vencimiento unificado en InventarioUnidad),
    pero el cambio de estado en sí se hace con filter().update() sobre los
    ids ya resueltos — nunca con save(), por la regla del proyecto.
    Devuelve la cantidad de unidades actualizadas.
    """
    hoy = timezone.localdate()

    ids_vencidos = [
        unidad.id
        for unidad in obtener_stock_en_almacen()
        if unidad.obtener_fecha_vencimiento() and unidad.obtener_fecha_vencimiento() < hoy
    ]

    if not ids_vencidos:
        return 0

    estado_vencido = EstadoInventario.objects.get(nombre_estado="VENCIDO")

    InventarioUnidad.objects.filter(id__in=ids_vencidos).update(
        estado_inventario_fk=estado_vencido
    )

    return len(ids_vencidos)

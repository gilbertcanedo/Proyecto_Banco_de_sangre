from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import transaction

from distribucion.models import (
    Distribucion,
    DistribucionDetalle,
    DistribucionUnidadesEscaneadas,
    AnulacionDistribucion,
)
from inventario.models import InventarioUnidad
from inventario.services.almacenamiento_service import liberar_almacenamiento
from produccion.models import BolsaHija
from procesamiento.models import InventarioPediatrico, InventarioLavado, InventarioStr
from productos.models import HemocomponenteCosto, TipoTarifa


# ── Búsqueda de unidades ────────────────────────────────────────────────────

def buscar_unidad_por_codigo_distribucion(codigo):
    """
    Busca la unidad física por código y devuelve un dict normalizado.
    Incluye el InventarioUnidad y si tiene almacenamiento activo.
    Devuelve None si no se encuentra.
    """
    resultado = None

    bolsa = BolsaHija.objects.select_related(
        "tipo_hemocomponente_fk", "volumen_fk", "id_grupo_sanguineo"
    ).filter(codigo_hijo=codigo).first()
    if bolsa:
        resultado = {
            "tipo": "bolsa_hija",
            "objeto": bolsa,
            "objeto_id": bolsa.id,
            "codigo": bolsa.codigo_hijo,
            "grupo": bolsa.id_grupo_sanguineo,
            "grupo_id": bolsa.id_grupo_sanguineo_id,
            "hemocomponente": bolsa.tipo_hemocomponente_fk,
            "hemocomponente_id": bolsa.tipo_hemocomponente_fk_id,
            "volumen": bolsa.volumen_fk,
            "vencimiento": bolsa.fecha_vencimiento,
        }

    if not resultado:
        ped = InventarioPediatrico.objects.select_related(
            "tipo_hemocomponente", "volumen", "id_grupo_sanguineo"
        ).filter(codigo_barras_pediatrico=codigo).first()
        if ped:
            resultado = {
                "tipo": "pediatrico",
                "objeto": ped,
                "objeto_id": ped.id,
                "codigo": ped.codigo_barras_pediatrico,
                "grupo": ped.id_grupo_sanguineo,
                "grupo_id": ped.id_grupo_sanguineo_id,
                "hemocomponente": ped.tipo_hemocomponente,
                "hemocomponente_id": ped.tipo_hemocomponente_id,
                "volumen": ped.volumen,
                "vencimiento": ped.fecha_vencimiento,
            }

    if not resultado:
        lav = InventarioLavado.objects.select_related(
            "tipo_hemocomponente", "volumen", "id_grupo_sanguineo"
        ).filter(codigo_barras_lavado=codigo).first()
        if lav:
            resultado = {
                "tipo": "lavado",
                "objeto": lav,
                "objeto_id": lav.id,
                "codigo": lav.codigo_barras_lavado,
                "grupo": lav.id_grupo_sanguineo,
                "grupo_id": lav.id_grupo_sanguineo_id,
                "hemocomponente": lav.tipo_hemocomponente,
                "hemocomponente_id": lav.tipo_hemocomponente_id,
                "volumen": lav.volumen,
                "vencimiento": lav.fecha_vencimiento,
            }

    if not resultado:
        str_obj = InventarioStr.objects.select_related(
            "tipo_hemocomponente", "volumen", "id_grupo_sanguineo"
        ).filter(codigo_barras_str=codigo).first()
        if str_obj:
            resultado = {
                "tipo": "str",
                "objeto": str_obj,
                "objeto_id": str_obj.id,
                "codigo": str_obj.codigo_barras_str,
                "grupo": str_obj.id_grupo_sanguineo,
                "grupo_id": str_obj.id_grupo_sanguineo_id,
                "hemocomponente": str_obj.tipo_hemocomponente,
                "hemocomponente_id": str_obj.tipo_hemocomponente_id,
                "volumen": str_obj.volumen,
                "vencimiento": str_obj.fecha_vencimiento,
            }

    if not resultado:
        return None

    # Adjuntar InventarioUnidad usando búsqueda explícita por tipo
    objeto = resultado["objeto"]
    tipo = resultado["tipo"]
    qs = InventarioUnidad.objects.select_related("estado_inventario_fk")

    if tipo == "bolsa_hija":
        unidad_inv = qs.filter(bolsa_hija_fk=objeto).first()
    elif tipo == "pediatrico":
        unidad_inv = qs.filter(inventario_pediatrico_fk=objeto).first()
    elif tipo == "lavado":
        unidad_inv = qs.filter(inventario_lavado_fk=objeto).first()
    elif tipo == "str":
        unidad_inv = qs.filter(inventario_str_fk=objeto).first()
    else:
        unidad_inv = None

    resultado["inventario_unidad"] = unidad_inv
    resultado["estado"] = (
        unidad_inv.estado_inventario_fk.nombre_estado
        if unidad_inv and unidad_inv.estado_inventario_fk_id
        else "SIN INVENTARIO"
    )

    return resultado


def validar_unidad_coincide_con_detalle(unidad_data, detalle):
    """Verifica que tipo hemocomponente y grupo coincidan con el detalle."""
    errores = []

    if (
        unidad_data["hemocomponente_id"]
        and detalle.tipo_hemocomponente_fk_id
        and unidad_data["hemocomponente_id"] != detalle.tipo_hemocomponente_fk_id
    ):
        errores.append(
            f"El hemocomponente de la unidad ({unidad_data['hemocomponente']}) "
            f"no coincide con el detalle ({detalle.tipo_hemocomponente_fk})."
        )

    if (
        unidad_data["grupo_id"]
        and detalle.grupo_sanguineo_fk_id
        and unidad_data["grupo_id"] != detalle.grupo_sanguineo_fk_id
    ):
        errores.append(
            f"El grupo sanguíneo de la unidad ({unidad_data['grupo']}) "
            f"no coincide con el detalle ({detalle.grupo_sanguineo_fk})."
        )

    if errores:
        raise ValidationError(errores)


def obtener_tarifas_disponibles(unidad_data):
    """
    Devuelve lista de TipoTarifa con su precio para esta unidad.
    Intenta coincidencia exacta (hemocomponente + volumen); si no hay,
    busca solo por hemocomponente; si aún no hay, devuelve todas las
    TipoTarifa con precio $0.00 para que el operador pueda continuar.
    """
    costos = HemocomponenteCosto.objects.select_related("tipo_tarifa_fk").filter(
        tipo_hemocomponente_fk=unidad_data["hemocomponente"],
        volumen_fk=unidad_data["volumen"],
    )

    if not costos.exists():
        costos = HemocomponenteCosto.objects.select_related("tipo_tarifa_fk").filter(
            tipo_hemocomponente_fk=unidad_data["hemocomponente"],
        )

    if costos.exists():
        return [
            {
                "tarifa_id": c.tipo_tarifa_fk_id,
                "tarifa_nombre": c.tipo_tarifa_fk.nombre,
                "precio_usd": c.precio,
            }
            for c in costos
        ]

    # Fallback: sin costo configurado, mostrar todas las tarifas con $0
    return [
        {
            "tarifa_id": t.id,
            "tarifa_nombre": t.nombre,
            "precio_usd": "0.00",
        }
        for t in TipoTarifa.objects.all().order_by("nombre")
    ]


def sugerir_unidades_para_detalle(detalle):
    """
    Devuelve hasta 10 unidades vigentes y realmente disponibles por tipo.
    Criterios: EN ALMACEN, no vencidas, y sin escaneo activo en ninguna distribución.
    """
    from django.utils import timezone
    from inventario.models import InventarioUnidad
    hoy = timezone.localdate()

    tipo = detalle.tipo_hemocomponente_fk
    grupo = detalle.grupo_sanguineo_fk

    # IDs excluidos: unidades que ya tienen un escaneo activo en alguna distribución
    escaneadas_activas = DistribucionUnidadesEscaneadas.objects.filter(anulado=False)
    bolsas_excluidas    = escaneadas_activas.exclude(bolsa_hija_fk=None).values_list("bolsa_hija_fk_id", flat=True)
    ped_excluidos       = escaneadas_activas.exclude(inventario_pediatrico_fk=None).values_list("inventario_pediatrico_fk_id", flat=True)
    lav_excluidos       = escaneadas_activas.exclude(inventario_lavado_fk=None).values_list("inventario_lavado_fk_id", flat=True)
    str_excluidos       = escaneadas_activas.exclude(inventario_str_fk=None).values_list("inventario_str_fk_id", flat=True)

    base_inv = {"inventariounidad__estado_inventario_fk__nombre_estado": "EN ALMACEN"}

    bolsas = BolsaHija.objects.select_related(
        "tipo_hemocomponente_fk", "volumen_fk", "id_grupo_sanguineo",
    ).filter(
        tipo_hemocomponente_fk=tipo,
        id_grupo_sanguineo=grupo,
        fecha_vencimiento__gte=hoy,
        **base_inv,
    ).exclude(pk__in=bolsas_excluidas).distinct().order_by("fecha_vencimiento")[:10]

    pediatricos = InventarioPediatrico.objects.select_related(
        "tipo_hemocomponente", "volumen", "id_grupo_sanguineo",
    ).filter(
        tipo_hemocomponente=tipo,
        id_grupo_sanguineo=grupo,
        fecha_vencimiento__gte=hoy,
        **base_inv,
    ).exclude(pk__in=ped_excluidos).distinct().order_by("fecha_vencimiento")[:10]

    lavados = InventarioLavado.objects.select_related(
        "tipo_hemocomponente", "volumen", "id_grupo_sanguineo",
    ).filter(
        tipo_hemocomponente=tipo,
        id_grupo_sanguineo=grupo,
        fecha_vencimiento__gte=hoy,
        **base_inv,
    ).exclude(pk__in=lav_excluidos).distinct().order_by("fecha_vencimiento")[:10]

    strs = InventarioStr.objects.select_related(
        "tipo_hemocomponente", "volumen", "id_grupo_sanguineo",
    ).filter(
        tipo_hemocomponente=tipo,
        id_grupo_sanguineo=grupo,
        fecha_vencimiento__gte=hoy,
        **base_inv,
    ).exclude(pk__in=str_excluidos).distinct().order_by("fecha_vencimiento")[:10]

    return {
        "bolsas": bolsas,
        "pediatricos": pediatricos,
        "lavados": lavados,
        "strs": strs,
    }


# ── Escaneo ─────────────────────────────────────────────────────────────────

@transaction.atomic
def escanear_unidad_distribucion(detalle, codigo, tipo_tarifa_id):
    """
    Registra el escaneo de una unidad en distribución.
    - Busca la unidad por código
    - Valida que coincida con el detalle
    - Valida que esté EN ALMACEN
    - Crea DistribucionUnidadesEscaneadas (su save() calcula precio y cambia estado a DISTRIBUIDO)
    - Libera el almacenamiento físico
    - Actualiza cantidad_entregada del detalle
    """
    unidad_data = buscar_unidad_por_codigo_distribucion(codigo)
    if not unidad_data:
        raise ValidationError("No se encontró ninguna unidad con ese código.")

    estado = unidad_data.get("estado", "")
    if estado != "EN ALMACEN":
        raise ValidationError(
            f"La unidad no está disponible para distribución (estado: {estado})."
        )

    try:
        tarifa = TipoTarifa.objects.get(id=tipo_tarifa_id)
    except TipoTarifa.DoesNotExist:
        raise ValidationError("La tarifa seleccionada no existe.")

    objeto = unidad_data["objeto"]
    tipo = unidad_data["tipo"]

    escaneo = DistribucionUnidadesEscaneadas(
        distribucion_detalle_fk=detalle,
        tipo_tarifa_fk=tarifa,
        bolsa_hija_fk=objeto if tipo == "bolsa_hija" else None,
        inventario_pediatrico_fk=objeto if tipo == "pediatrico" else None,
        inventario_lavado_fk=objeto if tipo == "lavado" else None,
        inventario_str_fk=objeto if tipo == "str" else None,
    )
    # El save() del model calcula precio, cambia InventarioUnidad a DISTRIBUIDO,
    # y llama a detalle.actualizar_precio_total()
    escaneo.save()

    # Liberar almacenamiento físico (el model no lo hace)
    liberar_almacenamiento(objeto, tipo)

    # Actualizar cantidad_entregada
    actualizar_cantidad_entregada(detalle)

    # Avanzar etapa DISTRIBUCION en el flujo de la donación (idempotente)
    try:
        from procesos.services.flujo_donacion import guardar_distribucion
        donacion = None
        try:
            if tipo == 'bolsa_hija':
                donacion = objeto.codigo_barra_padre_fk.donacion_fk
            elif tipo == 'pediatrico':
                donacion = objeto.proceso_pediatrico.bolsa_madre_origen.codigo_barra_padre_fk.donacion_fk
            elif tipo == 'lavado':
                donacion = objeto.bolsa_origen.codigo_barra_padre_fk.donacion_fk
            elif tipo == 'str':
                donacion = objeto.bolsa_globulos.codigo_barra_padre_fk.donacion_fk
        except Exception:
            pass
        if donacion:
            guardar_distribucion(donacion)
    except Exception:
        pass

    return escaneo


# ── Anulación ────────────────────────────────────────────────────────────────

@transaction.atomic
def anular_unidad_distribuida(escaneo, motivo, usuario=None):
    """
    Anula un escaneo de distribución.
    - Crea AnulacionDistribucion (su save() marca anulado=True y revierte InventarioUnidad a EN ALMACEN)
    - Actualiza cantidad_entregada del detalle
    - La unidad queda EN ALMACEN pero SIN posición física (debe reasignarse manualmente)
    """
    anulacion = AnulacionDistribucion(
        distribucion_unidad_fk=escaneo,
        motivo_anulacion=motivo,
        usuario_responsable_fk=usuario,
    )
    # El save() del model ejecuta full_clean() (valida estado DISTRIBUIDO),
    # marca escaneo.anulado=True, y revierte InventarioUnidad a EN ALMACEN
    anulacion.save()

    detalle = escaneo.distribucion_detalle_fk
    actualizar_cantidad_entregada(detalle)

    return anulacion


# ── Registro masivo atómico ──────────────────────────────────────────────────

@transaction.atomic
def registrar_todo_distribucion(detalle, unidades_data):
    """
    Registra una lista de unidades en una única transacción.
    Si cualquiera falla, ninguna se persiste.
    unidades_data: lista de dicts [{codigo, tipo_tarifa_id}]
    """
    registradas = []
    for item in unidades_data:
        escaneo = escanear_unidad_distribucion(detalle, item["codigo"], item["tipo_tarifa_id"])
        registradas.append(escaneo)
    return registradas


# ── Utilidades ───────────────────────────────────────────────────────────────

def actualizar_cantidad_entregada(detalle):
    """Cuenta escaneos activos (no anulados) y actualiza cantidad_entregada."""
    cantidad = detalle.distribucionunidadesescaneadas_set.filter(anulado=False).count()
    detalle.cantidad_entregada = cantidad
    detalle.save(update_fields=["cantidad_entregada"])


def calcular_totales_distribucion(distribucion):
    """
    Devuelve (total_usd, total_bs) como Decimals.
    tipo_cambio se almacena como CharField; si no es numérico retorna 0.
    """
    detalles = distribucion.distribuciondetalle_set.all()
    total_usd = sum(d.precio_total_fila for d in detalles) or Decimal("0.00")

    try:
        tc = Decimal(str(distribucion.tipo_cambio or "1"))
    except Exception:
        tc = Decimal("1")

    total_bs = total_usd * tc
    return total_usd, total_bs


def obtener_numero_solicitud_siguiente():
    """Auto-genera el próximo numero_solicitud."""
    ultimo = Distribucion.objects.order_by("-numero_solicitud").first()
    if ultimo:
        return ultimo.numero_solicitud + 1
    return 1

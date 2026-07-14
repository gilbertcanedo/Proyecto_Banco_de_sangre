from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import transaction

from despachos_pacientes.models import (
    EntregaPaciente,
    EntregaPacienteDetalle,
    EntregaPacienteUnidades,
    AnulacionEntregaPaciente,
    ReservaHemocomponente,
    AnulacionReservaHemocomponente,
)
from inventario.models import InventarioUnidad
from inventario.services.almacenamiento_service import (
    liberar_almacenamiento,
    obtener_almacenamiento_activo,
)
from produccion.models import BolsaHija
from procesamiento.models import InventarioPediatrico, InventarioLavado, InventarioStr
from productos.models import HemocomponenteCosto, TipoTarifa


# ── Búsqueda de unidades ────────────────────────────────────────────────────

def buscar_unidad_por_codigo_entrega(codigo):
    """
    Busca la unidad física por código de barras y devuelve un dict normalizado.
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

    # Adjuntar InventarioUnidad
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

    # Adjuntar almacenamiento activo (posición física)
    resultado["almacenamiento"] = obtener_almacenamiento_activo(objeto, tipo)

    return resultado


def validar_unidad_coincide_con_detalle(unidad_data, detalle):
    """Verifica tipo hemocomponente y grupo vs el detalle. Lanza ValidationError con lista de diferencias."""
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
    Lista de tarifas con precio para esta unidad.
    Intenta exacto (hemocomponente+volumen), luego solo hemocomponente,
    luego todas las tarifas con $0.00.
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
    Criterios: EN ALMACEN, no vencidas, y sin escaneo activo en ninguna entrega.
    """
    from django.utils import timezone
    hoy = timezone.localdate()

    tipo = detalle.tipo_hemocomponente_fk
    grupo = detalle.grupo_sanguineo_fk

    # IDs excluidos: unidades que ya tienen un escaneo activo en alguna entrega
    escaneadas_activas = EntregaPacienteUnidades.objects.filter(anulado=False)
    bolsas_excluidas = escaneadas_activas.exclude(bolsa_hija_fk=None).values_list("bolsa_hija_fk_id", flat=True)
    ped_excluidos    = escaneadas_activas.exclude(inventario_pediatrico_fk=None).values_list("inventario_pediatrico_fk_id", flat=True)
    lav_excluidos    = escaneadas_activas.exclude(inventario_lavado_fk=None).values_list("inventario_lavado_fk_id", flat=True)
    str_excluidos    = escaneadas_activas.exclude(inventario_str_fk=None).values_list("inventario_str_fk_id", flat=True)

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
def escanear_unidad_entrega(detalle, codigo, tipo_tarifa_id, responsable=None):
    """
    Registra el escaneo de una unidad para entrega a paciente.
    - El modelo EntregaPacienteUnidades.save() calcula precio, cambia estado a
      ENTREGADO A PACIENTE y llama actualizar_precio_total().
    - El service libera el almacenamiento físico y actualiza cantidad_entregada.
    """
    unidad_data = buscar_unidad_por_codigo_entrega(codigo)
    if not unidad_data:
        raise ValidationError("No se encontró ninguna unidad con ese código.")

    estado = unidad_data.get("estado", "")
    if estado != "EN ALMACEN":
        raise ValidationError(
            f"La unidad no está disponible para entrega (estado: {estado})."
        )

    inv_unidad = unidad_data.get("inventario_unidad")
    if inv_unidad and inv_unidad.esta_vencida():
        raise ValidationError(
            f"La unidad está VENCIDA (venció el {unidad_data.get('vencimiento')})."
        )

    if detalle.cantidad_entregada >= detalle.cantidad_solicitada:
        raise ValidationError(
            f"Ya se alcanzó la cantidad solicitada ({detalle.cantidad_solicitada}) para este producto."
        )

    try:
        tarifa = TipoTarifa.objects.get(id=tipo_tarifa_id)
    except TipoTarifa.DoesNotExist:
        raise ValidationError("La tarifa seleccionada no existe.")

    objeto = unidad_data["objeto"]
    tipo = unidad_data["tipo"]

    escaneo = EntregaPacienteUnidades(
        entrega_detalle_fk=detalle,
        tipo_tarifa_fk=tarifa,
        usuario_registro_fk=responsable,
        bolsa_hija_fk=objeto if tipo == "bolsa_hija" else None,
        inventario_pediatrico_fk=objeto if tipo == "pediatrico" else None,
        inventario_lavado_fk=objeto if tipo == "lavado" else None,
        inventario_str_fk=objeto if tipo == "str" else None,
    )
    # El save() calcula precio_unitario_aplicado, cambia InventarioUnidad a
    # ENTREGADO A PACIENTE y llama actualizar_precio_total()
    escaneo.save()

    # Liberar almacenamiento físico
    liberar_almacenamiento(objeto, tipo)

    # Actualizar cantidad_entregada
    actualizar_cantidad_entregada(detalle)

    # Avanzar etapa ENTREGA A PACIENTE en el flujo de la donación (idempotente)
    try:
        from procesos.services.flujo_donacion import guardar_entrega_paciente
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
            guardar_entrega_paciente(donacion)
    except Exception:
        pass

    return escaneo


# ── Anulación de escaneo ─────────────────────────────────────────────────────

@transaction.atomic
def anular_unidad_entregada(escaneo, motivo, usuario=None):
    """
    Anula un escaneo de entrega.
    - AnulacionEntregaPaciente.save() marca anulado=True y revierte a EN ALMACEN.
    - La unidad queda EN ALMACEN pero SIN posición física.
    """
    anulacion = AnulacionEntregaPaciente(
        entrega_unidad_fk=escaneo,
        motivo_anulacion=motivo,
        usuario_responsable_fk=usuario,
    )
    anulacion.save()

    detalle = escaneo.entrega_detalle_fk
    actualizar_cantidad_entregada(detalle)
    detalle.actualizar_precio_total()

    return anulacion


# ── Utilidades ───────────────────────────────────────────────────────────────

def actualizar_cantidad_entregada(detalle):
    """Cuenta escaneos activos (related_name='unidades_escaneadas') y guarda."""
    cantidad = detalle.unidades_escaneadas.filter(anulado=False).count()
    detalle.cantidad_entregada = cantidad
    detalle.save(update_fields=["cantidad_entregada"])


def calcular_totales_entrega(entrega):
    """Devuelve (total_usd, total_bs) como Decimals."""
    detalles = entrega.detalles.all()
    total_usd = sum(d.precio_total_fila for d in detalles) or Decimal("0.00")
    try:
        tc = Decimal(str(entrega.tipo_cambio_moneda_oficial or "1"))
    except Exception:
        tc = Decimal("1")
    return total_usd, total_usd * tc


def obtener_numero_solicitud_siguiente():
    """Auto-genera el próximo numero_solicitud."""
    ultimo = EntregaPaciente.objects.order_by("-numero_solicitud").first()
    return (ultimo.numero_solicitud + 1) if ultimo else 1


# ── Reservas ─────────────────────────────────────────────────────────────────

@transaction.atomic
def reservar_unidad_por_codigo(codigo, nombre_paciente, documento, observacion, responsable):
    """
    Crea una ReservaHemocomponente para la unidad indicada.
    ReservaHemocomponente.save() valida disponibilidad y pone estado RESERVADO.
    """
    unidad_data = buscar_unidad_por_codigo_entrega(codigo)
    if not unidad_data:
        raise ValidationError("No se encontró ninguna unidad con ese código.")

    objeto = unidad_data["objeto"]
    tipo = unidad_data["tipo"]

    reserva = ReservaHemocomponente(
        nombre_paciente=nombre_paciente,
        documento_paciente=documento,
        observacion=observacion,
        usuario_responsable_fk=responsable,
        bolsa_hija_fk=objeto if tipo == "bolsa_hija" else None,
        inventario_pediatrico_fk=objeto if tipo == "pediatrico" else None,
        inventario_lavado_fk=objeto if tipo == "lavado" else None,
        inventario_str_fk=objeto if tipo == "str" else None,
    )
    # save() valida disponibilidad y pone RESERVADO
    reserva.save()
    return reserva


@transaction.atomic
def anular_reserva(reserva, motivo, responsable=None):
    """
    Crea AnulacionReservaHemocomponente.
    Su save() revierte InventarioUnidad a EN ALMACEN.
    """
    anulacion = AnulacionReservaHemocomponente(
        reserva_fk=reserva,
        motivo_anulacion=motivo,
        usuario_responsable_fk=responsable,
    )
    anulacion.save()
    return anulacion

from django.db import transaction
from django.core.exceptions import ValidationError

_FK_CAMPO = {
    "bolsa_hija": "bolsa_hija_fk",
    "pediatrico": "inventario_pediatrico_fk",
    "lavado": "inventario_lavado_fk",
    "str": "inventario_str_fk",
}


def buscar_unidad_por_codigo_baja(codigo):
    """
    Busca una unidad por código de barras en los 4 tipos físicos.
    Devuelve (tipo_str, objeto, inventario_unidad) o lanza ValueError.
    """
    from produccion.models import BolsaHija
    from procesamiento.models import InventarioPediatrico, InventarioLavado, InventarioStr
    from inventario.models import InventarioUnidad

    codigo = (codigo or "").strip()

    if not codigo:
        raise ValueError("Debe ingresar un código de barras.")

    bolsa = BolsaHija.objects.filter(codigo_hijo=codigo).select_related(
        "tipo_hemocomponente_fk", "volumen_fk", "id_grupo_sanguineo"
    ).first()
    if bolsa:
        inv = InventarioUnidad.objects.filter(
            bolsa_hija_fk=bolsa
        ).select_related("estado_inventario_fk").first()
        return "bolsa_hija", bolsa, inv

    ped = InventarioPediatrico.objects.filter(
        codigo_barras_pediatrico=codigo
    ).select_related("tipo_hemocomponente", "volumen", "id_grupo_sanguineo").first()
    if ped:
        inv = InventarioUnidad.objects.filter(
            inventario_pediatrico_fk=ped
        ).select_related("estado_inventario_fk").first()
        return "pediatrico", ped, inv

    lav = InventarioLavado.objects.filter(
        codigo_barras_lavado=codigo
    ).select_related("tipo_hemocomponente", "volumen", "id_grupo_sanguineo").first()
    if lav:
        inv = InventarioUnidad.objects.filter(
            inventario_lavado_fk=lav
        ).select_related("estado_inventario_fk").first()
        return "lavado", lav, inv

    str_inv = InventarioStr.objects.filter(
        codigo_barras_str=codigo
    ).select_related("tipo_hemocomponente", "volumen", "id_grupo_sanguineo").first()
    if str_inv:
        inv = InventarioUnidad.objects.filter(
            inventario_str_fk=str_inv
        ).select_related("estado_inventario_fk").first()
        return "str", str_inv, inv

    raise ValueError(f"No se encontró ninguna unidad con el código «{codigo}».")


def _obtener_tipo_hemoc(tipo, objeto):
    if tipo == "bolsa_hija":
        return objeto.tipo_hemocomponente_fk
    return objeto.tipo_hemocomponente


def _obtener_grupo(tipo, objeto):
    return objeto.id_grupo_sanguineo


def _obtener_volumen(tipo, objeto):
    if tipo == "bolsa_hija":
        return objeto.volumen_fk
    return objeto.volumen


def dar_de_baja_unidad(tipo, objeto, motivo_baja, observacion=None, usuario_responsable=None):
    """
    Registra una baja de hemocomponente para cualquiera de los 4 tipos físicos.
    Crea BajaHemocomponente, libera posición de almacenamiento físico y,
    para BolsaHija, marca también resultado=RECHAZADO / descarte=True.
    """
    from rechazos.models import BajaHemocomponente
    from inventario.services.almacenamiento_service import liberar_almacenamiento

    if tipo not in _FK_CAMPO:
        raise ValueError(f"Tipo de unidad no válido: {tipo}.")

    campo_fk = _FK_CAMPO[tipo]

    with transaction.atomic():
        BajaHemocomponente.objects.create(
            motivo_baja_fk=motivo_baja,
            observacion=observacion or "",
            usuario_responsable_fk=usuario_responsable,
            **{campo_fk: objeto},
        )

        liberar_almacenamiento(objeto, tipo)

        if tipo == "bolsa_hija":
            from produccion.models import BolsaHija
            BolsaHija.objects.filter(pk=objeto.pk).update(
                resultado="RECHAZADO",
                descarte=True,
            )


def anular_baja(baja, motivo_anulacion, usuario_responsable=None):
    """
    Anula una baja activa creando un registro AnulacionBajaHemocomponente.
    Su save() revierte la InventarioUnidad a EN ALMACEN.
    """
    from rechazos.models import AnulacionBajaHemocomponente

    if baja.anulado:
        raise ValidationError("Esta baja ya fue anulada anteriormente.")

    AnulacionBajaHemocomponente.objects.create(
        baja_fk=baja,
        motivo_anulacion=motivo_anulacion,
        usuario_responsable_fk=usuario_responsable,
    )

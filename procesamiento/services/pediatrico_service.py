from django.db import transaction
from django.utils import timezone
from django.core.exceptions import ValidationError

from procesamiento.models import ProcesoPediatrico, InventarioPediatrico
from produccion.models import BolsaHija
from productos.models import VarianteHemocomponente, Volumen
from inventario.models import Almacenamiento, TipoPosicion


def generar_codigo_pediatrico(codigo_origen, sufijo):
    base = (codigo_origen or "")[:13]
    return f"{base}{sufijo}"


def obtener_bolsa_por_codigo(codigo):
    return BolsaHija.objects.select_related(
        "codigo_barra_padre_fk",
        "codigo_barra_padre_fk__donacion_fk",
        "id_grupo_sanguineo",
        "tipo_hemocomponente_fk",
        "variante_hemocomponente_fk",
        "volumen_fk",
    ).filter(
        codigo_hijo=codigo
    ).first()


def obtener_volumen_valor(volumen):
    if not volumen:
        return 0

    if hasattr(volumen, "cantidad"):
        return float(volumen.cantidad or 0)

    if hasattr(volumen, "mililitros"):
        return float(volumen.mililitros or 0)

    return 0


def crear_o_obtener_volumen(cantidad):
    cantidad = int(cantidad)

    volumen, _ = Volumen.objects.get_or_create(
        cantidad=cantidad,
        defaults={
            "unidad": "ml"
        }
    )

    return volumen


def validar_suma_volumenes(bolsa_origen, fracciones):
    volumen_origen = obtener_volumen_valor(bolsa_origen.volumen_fk)
    total = sum(float(f.get("cantidad") or 0) for f in fracciones)

    if volumen_origen and total > volumen_origen:
        raise ValidationError(
            f"La suma de fracciones ({total} ml) supera el volumen de la bolsa origen ({volumen_origen} ml)."
        )


@transaction.atomic
def registrar_proceso_pediatrico(
    bolsa_origen,
    fracciones,
    usuario_responsable
):
    if not bolsa_origen:
        raise ValidationError("Debe existir una bolsa origen.")

    if not fracciones:
        raise ValidationError("Debe registrar al menos una fracción pediátrica.")

    validar_suma_volumenes(bolsa_origen, fracciones)

    proceso = ProcesoPediatrico.objects.create(
        bolsa_madre_origen=bolsa_origen,
        usuario_responsable=usuario_responsable
    )

    creados = []

    for index, item in enumerate(fracciones, start=1):
        variante = VarianteHemocomponente.objects.select_related(
            "tipo_hemocomponente_fk"
        ).get(
            id=item["variante_id"]
        )

        codigo_pediatrico = generar_codigo_pediatrico(
            bolsa_origen.codigo_hijo,
            variante.sufijo
        )

        if InventarioPediatrico.objects.filter(codigo_barras_pediatrico=codigo_pediatrico).exists():
            raise ValidationError(
                f"El código pediátrico {codigo_pediatrico} ya existe."
            )

        volumen = crear_o_obtener_volumen(item["cantidad"])

        inventario = InventarioPediatrico.objects.create(
            proceso_pediatrico=proceso,
            codigo_barras_pediatrico=codigo_pediatrico,
            variante_hemocomponente=variante,
            donante="***************************",
            codigo_donante=bolsa_origen.codigo_barra_padre_fk.donacion_fk.donante_fk.codigo_donante,
            lote=getattr(bolsa_origen.codigo_barra_padre_fk.donacion_fk.extraccion_set.first(), "lote", None),
            tubuladura=getattr(bolsa_origen.codigo_barra_padre_fk.donacion_fk.extraccion_set.first(), "numero_tubuladura", None),
            id_grupo_sanguineo=bolsa_origen.id_grupo_sanguineo,
            tipo_hemocomponente=variante.tipo_hemocomponente_fk,
            fecha_fraccionamiento=item["fecha_fraccionamiento"],
            hora_fraccionamiento=item.get("hora_fraccionamiento"),
            volumen=volumen,
            fecha_vencimiento=item["fecha_vencimiento"],
            hora_vencimiento=item.get("hora_vencimiento"),
            estado="DISPONIBLE"
        )

        posicion_id = item.get("posicion_id")
        if posicion_id:
            posicion = TipoPosicion.objects.get(id=posicion_id, ocupada=False)
            Almacenamiento.objects.create(
                tipo_posicion_fk=posicion,
                inventario_pediatrico_fk=inventario
            )

        creados.append(inventario)

    return proceso, creados
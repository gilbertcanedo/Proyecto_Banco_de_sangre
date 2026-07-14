from django.db import transaction
from django.core.exceptions import ValidationError

from procesamiento.models import ProcesoPediatrico, InventarioPediatrico, InventarioLavado, InventarioStr
from productos.models import VarianteHemocomponente, Volumen
from inventario.models import TipoPosicion, InventarioUnidad
from inventario.services.almacenamiento_service import (
    validar_posicion_libre,
    crear_almacenamiento,
    liberar_almacenamiento,
)


def generar_codigo_pediatrico(codigo_original, variante):
    if not codigo_original:
        raise ValidationError("No existe código de origen.")

    if not variante or not variante.sufijo:
        raise ValidationError("La variante no tiene sufijo configurado.")

    return f"{codigo_original[:13]}{variante.sufijo}"


def obtener_valor_volumen(volumen):
    if not volumen:
        return 0

    if hasattr(volumen, "cantidad"):
        return int(volumen.cantidad or 0)

    if hasattr(volumen, "mililitros"):
        return int(volumen.mililitros or 0)

    return 0


def crear_o_obtener_volumen(cantidad):
    cantidad = int(cantidad or 0)

    if cantidad <= 0:
        raise ValidationError("El volumen debe ser mayor a cero.")

    volumen, _ = Volumen.objects.get_or_create(
        cantidad=cantidad,
        defaults={"unidad": "ml"}
    )

    return volumen


def validar_volumen_total(bolsa, fracciones):
    volumen_origen = obtener_valor_volumen(bolsa.volumen_fk)
    suma = sum(int(f.get("cantidad") or 0) for f in fracciones)

    if volumen_origen and suma > volumen_origen:
        raise ValidationError(
            f"La suma de las fracciones ({suma} ml) supera el volumen disponible "
            f"de la bolsa origen ({volumen_origen} ml)."
        )


def obtener_extraccion_desde_bolsa(bolsa):
    donacion = bolsa.codigo_barra_padre_fk.donacion_fk
    return donacion.extraccion_set.first()




def crear_proceso_pediatrico(bolsa, usuario_responsable):
    return ProcesoPediatrico.objects.create(
        bolsa_madre_origen=bolsa,
        usuario_responsable=usuario_responsable
    )


def crear_inventario_pediatrico(
    proceso,
    bolsa,
    variante,
    cantidad,
    fecha_frac,
    hora_frac,
    fecha_venc,
    hora_venc,
    posicion=None,
):
    codigo = generar_codigo_pediatrico(
        bolsa.codigo_hijo,
        variante
    )

    if InventarioPediatrico.objects.filter(codigo_barras_pediatrico=codigo).exists():
        raise ValidationError(f"El código pediátrico {codigo} ya existe.")

    extraccion = obtener_extraccion_desde_bolsa(bolsa)
    donacion = bolsa.codigo_barra_padre_fk.donacion_fk
    donante = donacion.donante_fk
    volumen = crear_o_obtener_volumen(cantidad)

    inventario = InventarioPediatrico.objects.create(
        proceso_pediatrico=proceso,
        codigo_barras_pediatrico=codigo,
        variante_hemocomponente=variante,
        donante="***************************",
        codigo_donante=donante.codigo_donante,
        lote=extraccion.lote if extraccion else None,
        tubuladura=extraccion.numero_tubuladura if extraccion else None,
        id_grupo_sanguineo=bolsa.id_grupo_sanguineo,
        tipo_hemocomponente=variante.tipo_hemocomponente_fk,
        fecha_fraccionamiento=fecha_frac,
        hora_fraccionamiento=hora_frac,
        volumen=volumen,
        fecha_vencimiento=fecha_venc,
        hora_vencimiento=hora_venc,
        estado="DISPONIBLE"
    )

    if posicion is not None:
        crear_almacenamiento(inventario, "pediatrico", posicion)

    return inventario


@transaction.atomic
def registrar_proceso_pediatrico(bolsa, usuario_responsable, fracciones):
    if not bolsa:
        raise ValidationError("Debe existir una bolsa origen.")

    if not fracciones:
        raise ValidationError("Debe registrar al menos una fracción pediátrica.")

    validar_volumen_total(bolsa, fracciones)

    proceso = crear_proceso_pediatrico(
        bolsa,
        usuario_responsable
    )

    inventarios = []
    codigos_usados = set()

    for fila in fracciones:
        variante_id = fila.get("variante_id")
        posicion_id = fila.get("posicion_id")

        if not variante_id:
            raise ValidationError("Debe seleccionar una variante.")

        variante = VarianteHemocomponente.objects.select_related(
            "tipo_hemocomponente_fk"
        ).get(id=variante_id)

        posicion = None
        if posicion_id:
            posicion = TipoPosicion.objects.select_for_update().get(id=posicion_id)
            validar_posicion_libre(posicion)

        codigo = generar_codigo_pediatrico(bolsa.codigo_hijo, variante)

        if codigo in codigos_usados:
            raise ValidationError(
                f"El código pediátrico {codigo} está repetido en la lista. "
                f"Debe usar otra variante/sufijo."
            )

        codigos_usados.add(codigo)

        inventario = crear_inventario_pediatrico(
            proceso=proceso,
            bolsa=bolsa,
            variante=variante,
            posicion=posicion,
            cantidad=fila.get("cantidad"),
            fecha_frac=fila.get("fecha_fraccionamiento"),
            hora_frac=fila.get("hora_fraccionamiento"),
            fecha_venc=fila.get("fecha_vencimiento"),
            hora_venc=fila.get("hora_vencimiento"),
        )

        inventarios.append(inventario)

    return proceso, inventarios


def actualizar_inventario_pediatrico(
    inventario,
    variante_id,
    cantidad,
    fecha_fraccionamiento,
    hora_fraccionamiento,
    fecha_vencimiento,
    hora_vencimiento
):
    variante = VarianteHemocomponente.objects.select_related(
        "tipo_hemocomponente_fk"
    ).get(id=variante_id)

    nuevo_codigo = generar_codigo_pediatrico(
        inventario.proceso_pediatrico.bolsa_madre_origen.codigo_hijo,
        variante
    )

    existe = InventarioPediatrico.objects.filter(
        codigo_barras_pediatrico=nuevo_codigo
    ).exclude(id=inventario.id).exists()

    if existe:
        raise ValidationError(f"El código pediátrico {nuevo_codigo} ya existe.")

    volumen = crear_o_obtener_volumen(cantidad)

    inventario.codigo_barras_pediatrico = nuevo_codigo
    inventario.variante_hemocomponente = variante
    inventario.tipo_hemocomponente = variante.tipo_hemocomponente_fk
    inventario.volumen = volumen
    inventario.fecha_fraccionamiento = fecha_fraccionamiento
    inventario.hora_fraccionamiento = hora_fraccionamiento
    inventario.fecha_vencimiento = fecha_vencimiento
    inventario.hora_vencimiento = hora_vencimiento
    inventario.save()

    return inventario


@transaction.atomic
def eliminar_inventario_pediatrico(inventario):
    inventario_unidad = InventarioUnidad.objects.filter(
        inventario_pediatrico_fk=inventario
    ).first()

    if inventario_unidad and not inventario_unidad.validar_no_usada_en_ningun_proceso():
        raise ValidationError(
            "No se puede eliminar esta fracción pediátrica porque ya fue usada "
            "en distribución, entrega o baja."
        )

    liberar_almacenamiento(inventario, "pediatrico")

    inventario.delete()


# ══════════════════════════════════════════════════════════════════
#  LAVADO
# ══════════════════════════════════════════════════════════════════

def generar_codigo_lavado(codigo_original, variante):
    if not codigo_original:
        raise ValidationError("No existe código de origen.")
    if not variante or not variante.sufijo:
        raise ValidationError("La variante no tiene sufijo configurado.")
    return f"{codigo_original[:13]}{variante.sufijo}"


@transaction.atomic
def registrar_inventario_lavado(
    bolsa, variante, cantidad, lote, tubuladura,
    fecha_lavado, fecha_venc, hora_venc, posicion_id=None
):
    codigo = generar_codigo_lavado(bolsa.codigo_hijo, variante)

    if InventarioLavado.objects.filter(codigo_barras_lavado=codigo).exists():
        raise ValidationError(
            f"Ya existe un lavado con el código {codigo}. "
            "Elija otra variante o revise el registro existente."
        )

    volumen = crear_o_obtener_volumen(cantidad)

    donacion = bolsa.codigo_barra_padre_fk.donacion_fk
    donante  = donacion.donante_fk

    inventario = InventarioLavado.objects.create(
        codigo_barras_lavado=codigo,
        bolsa_origen=bolsa,
        variante_hemocomponente=variante,
        donante="***************************",
        codigo_donante=donante.codigo_donante if donante else None,
        lote=lote or None,
        tubuladura=tubuladura or None,
        id_grupo_sanguineo=bolsa.id_grupo_sanguineo,
        tipo_hemocomponente=variante.tipo_hemocomponente_fk,
        volumen=volumen,
        fecha_lavado=fecha_lavado,
        fecha_vencimiento=fecha_venc,
        hora_vencimiento=hora_venc,
        estado="DISPONIBLE",
    )

    if posicion_id:
        posicion = TipoPosicion.objects.select_for_update().get(id=posicion_id)
        crear_almacenamiento(inventario, "lavado", posicion)

    return inventario


@transaction.atomic
def actualizar_inventario_lavado(
    inventario, variante_id, cantidad, lote, tubuladura,
    fecha_lavado, fecha_venc, hora_venc
):
    variante = VarianteHemocomponente.objects.select_related(
        "tipo_hemocomponente_fk"
    ).get(id=variante_id)

    nuevo_codigo = generar_codigo_lavado(
        inventario.bolsa_origen.codigo_hijo, variante
    )

    if InventarioLavado.objects.filter(
        codigo_barras_lavado=nuevo_codigo
    ).exclude(id=inventario.id).exists():
        raise ValidationError(f"El código de lavado {nuevo_codigo} ya existe.")

    volumen = crear_o_obtener_volumen(cantidad)

    inventario.codigo_barras_lavado  = nuevo_codigo
    inventario.variante_hemocomponente = variante
    inventario.tipo_hemocomponente   = variante.tipo_hemocomponente_fk
    inventario.volumen               = volumen
    inventario.lote                  = lote or None
    inventario.tubuladura            = tubuladura or None
    inventario.fecha_lavado          = fecha_lavado
    inventario.fecha_vencimiento     = fecha_venc
    inventario.hora_vencimiento      = hora_venc
    inventario.save()

    return inventario


@transaction.atomic
def eliminar_inventario_lavado(inventario):
    unidad = InventarioUnidad.objects.filter(
        inventario_lavado_fk=inventario
    ).first()

    if unidad and not unidad.validar_no_usada_en_ningun_proceso():
        raise ValidationError(
            "No se puede eliminar este lavado porque ya fue usado "
            "en distribución, entrega o baja."
        )

    liberar_almacenamiento(inventario, "lavado")
    inventario.delete()


# ══════════════════════════════════════════════════════════════════
#  SANGRE TOTAL RECONSTITUIDA (STR)
# ══════════════════════════════════════════════════════════════════

def generar_codigo_str(codigo_original, variante):
    if not codigo_original:
        raise ValidationError("No existe código de origen.")
    if not variante or not variante.sufijo:
        raise ValidationError("La variante no tiene sufijo configurado.")
    return f"{codigo_original[:13]}{variante.sufijo}"


@transaction.atomic
def registrar_inventario_str(
    bolsa_globulos, bolsa_plasma, variante, cantidad, lote, tubuladura,
    fecha_recon, hora_recon, fecha_venc, hora_venc, posicion_id=None
):
    if bolsa_globulos.id == bolsa_plasma.id:
        raise ValidationError(
            "La bolsa de Glóbulos Rojos y la bolsa de Plasma deben ser diferentes."
        )

    codigo = generar_codigo_str(bolsa_globulos.codigo_hijo, variante)

    if InventarioStr.objects.filter(codigo_barras_str=codigo).exists():
        raise ValidationError(
            f"Ya existe un STR con el código {codigo}. "
            "Elija otra variante o revise el registro existente."
        )

    volumen = crear_o_obtener_volumen(cantidad)

    donacion = bolsa_globulos.codigo_barra_padre_fk.donacion_fk
    donante  = donacion.donante_fk

    inventario = InventarioStr.objects.create(
        codigo_barras_str=codigo,
        bolsa_globulos=bolsa_globulos,
        bolsa_plasma=bolsa_plasma,
        variante_hemocomponente=variante,
        donante="***************************",
        codigo_donante=donante.codigo_donante if donante else None,
        lote=lote or None,
        tubuladura=tubuladura or None,
        id_grupo_sanguineo=bolsa_globulos.id_grupo_sanguineo,
        tipo_hemocomponente=variante.tipo_hemocomponente_fk,
        volumen=volumen,
        fecha_reconstitucion=fecha_recon,
        hora_reconstitucion=hora_recon or None,
        fecha_vencimiento=fecha_venc,
        hora_vencimiento=hora_venc,
        estado="DISPONIBLE",
    )

    if posicion_id:
        posicion = TipoPosicion.objects.select_for_update().get(id=posicion_id)
        crear_almacenamiento(inventario, "str", posicion)

    return inventario


@transaction.atomic
def actualizar_inventario_str(
    inventario, variante_id, cantidad, lote, tubuladura,
    fecha_recon, hora_recon, fecha_venc, hora_venc
):
    variante = VarianteHemocomponente.objects.select_related(
        "tipo_hemocomponente_fk"
    ).get(id=variante_id)

    nuevo_codigo = generar_codigo_str(
        inventario.bolsa_globulos.codigo_hijo, variante
    )

    if InventarioStr.objects.filter(
        codigo_barras_str=nuevo_codigo
    ).exclude(id=inventario.id).exists():
        raise ValidationError(f"El código STR {nuevo_codigo} ya existe.")

    volumen = crear_o_obtener_volumen(cantidad)

    inventario.codigo_barras_str       = nuevo_codigo
    inventario.variante_hemocomponente = variante
    inventario.tipo_hemocomponente     = variante.tipo_hemocomponente_fk
    inventario.volumen                 = volumen
    inventario.lote                    = lote or None
    inventario.tubuladura              = tubuladura or None
    inventario.fecha_reconstitucion    = fecha_recon
    inventario.hora_reconstitucion     = hora_recon or None
    inventario.fecha_vencimiento       = fecha_venc
    inventario.hora_vencimiento        = hora_venc
    inventario.save()

    return inventario


@transaction.atomic
def eliminar_inventario_str(inventario):
    unidad = InventarioUnidad.objects.filter(
        inventario_str_fk=inventario
    ).first()

    if unidad and not unidad.validar_no_usada_en_ningun_proceso():
        raise ValidationError(
            "No se puede eliminar este STR porque ya fue usado "
            "en distribución, entrega o baja."
        )

    liberar_almacenamiento(inventario, "str")
    inventario.delete()
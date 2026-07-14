from django.utils import timezone

from produccion.models import CodigoBarraPadre
from procesos.services.flujo_donacion import (
    validar_modelo_por_etapa,
    completar_etapa_y_habilitar_siguientes
)
from base.models import Etapa
from produccion.models import Produccion

def generar_codigo_barra_padre(
    donacion,
    codigo
):
    validar_modelo_por_etapa(
        donacion,
        "CODIGO BARRA PADRE"
    )

    codigo_padre = CodigoBarraPadre.objects.create(
        codigo=codigo,
        donacion_fk=donacion,
        etapa_actual="CODIGO BARRA PADRE",
        fecha_generacion=timezone.now().date()
    )

    completar_etapa_y_habilitar_siguientes(
        donacion,
        "CODIGO BARRA PADRE"
    )

    etapa = Etapa.objects.get(
        nombre="CODIGO BARRA PADRE"
    )

    donacion.etapa_fk = etapa
    donacion.save(
        update_fields=["etapa_fk"]
    )

    return codigo_padre




def crear_produccion(codigo_barra_padre):
    donacion = codigo_barra_padre.donacion_fk

    validar_modelo_por_etapa(
        donacion,
        "FRACCIONAMIENTO"
    )

    produccion = Produccion.objects.create(
        codigo_barra_padre_fk=codigo_barra_padre
    )

    return produccion

from produccion.models import BolsaHija


def crear_bolsa_hija(
    codigo_hijo,
    codigo_barra_padre,
    produccion,
    grupo_sanguineo,
    tipo_hemocomponente,
    variante_hemocomponente,
    volumen,
    fecha_fraccionamiento,
    hora_fraccionamiento,
    dias_vencimiento,
    fecha_vencimiento,
    hora_vencimiento=None,
    resultado="CONCLUIDO",
    descarte=False
):
    # La validación de etapa ya la hace BolsaHija.clean() (vía full_clean()
    # dentro de su save()), que acepta tanto HABILITADA (registro inicial)
    # como COMPLETADA (agregar más bolsas a una Producción ya existente, en
    # modo edición). Repetirla aquí con validar_modelo_por_etapa() -- que
    # solo acepta HABILITADA -- duplicaría la regla y la dejaría más
    # estricta que la del propio modelo, bloqueando el caso de edición.
    bolsa_hija = BolsaHija.objects.create(
        codigo_hijo=codigo_hijo,
        codigo_barra_padre_fk=codigo_barra_padre,
        produccion_fk=produccion,
        id_grupo_sanguineo=grupo_sanguineo,
        tipo_hemocomponente_fk=tipo_hemocomponente,
        variante_hemocomponente_fk=variante_hemocomponente,
        volumen_fk=volumen,
        fecha_fraccionamiento=fecha_fraccionamiento,
        hora_fraccionamiento=hora_fraccionamiento,
        dias_vencimiento=dias_vencimiento,
        fecha_vencimiento=fecha_vencimiento,
        hora_vencimiento=hora_vencimiento,
        resultado=resultado,
        descarte=descarte
    )

    return bolsa_hija



from produccion.models import CodigoBarraPadre, ConfiguracionCodigoBarraPadre


from django.db import transaction
from django.db.models import Max


def generar_codigo_barra_padre_automatico():
    with transaction.atomic():

        configuracion = ConfiguracionCodigoBarraPadre.objects.filter(
            activo=True
        ).order_by("-id").first()

        if configuracion:
            numero_inicial = configuracion.numero_inicial
        else:
            numero_inicial = 1

        cantidad_digitos = 16

        ultimo_codigo = CodigoBarraPadre.objects.exclude(
            codigo__isnull=True
        ).exclude(
            codigo=""
        ).filter(
            codigo__regex=r"^\d{16}$"
        ).aggregate(
            max_codigo=Max("codigo")
        )["max_codigo"]

        if ultimo_codigo:
            # Reconstruimos el correlativo real:
            # código: 1 00000 0000001 000
            primer_digito = ultimo_codigo[0]
            cuerpo = ultimo_codigo[6:-3]
            ultimo_correlativo = int(primer_digito + cuerpo)

            siguiente_numero = ultimo_correlativo + 1
        else:
            siguiente_numero = numero_inicial

        while True:
            correlativo = str(siguiente_numero)

            if len(correlativo) > 8:
                raise ValueError(
                    "El correlativo supera los 8 dígitos permitidos para un código padre de 16 dígitos."
                )

            primer_digito = correlativo[0]
            resto = correlativo[1:].zfill(7)

            codigo = f"{primer_digito}00000{resto}000"

            if len(codigo) != cantidad_digitos:
                raise ValueError(
                    f"El código generado no tiene {cantidad_digitos} dígitos."
                )

            if not CodigoBarraPadre.objects.filter(codigo=codigo).exists():
                return codigo

            siguiente_numero += 1


def generar_codigo_hijo(codigo_padre, sufijo):
    """
    Genera el código hijo a partir del código padre y el sufijo de la
    VarianteHemocomponente: toma los primeros 13 caracteres del código padre
    y le agrega el sufijo (reemplazando lo que sigue después del carácter 13).

    Ejemplo: codigo_padre="0010000021135000", sufijo="030"
             -> primeros 13 = "0010000021135" -> "0010000021135030"
    """
    base = (codigo_padre or "")[:13]
    return f"{base}{sufijo or ''}"


def codigo_hijo_disponible(codigo_hijo):
    """
    True si todavía no existe ninguna BolsaHija registrada con ese código
    hijo (BolsaHija.codigo_hijo es unique=True en el modelo).
    """
    from produccion.models import BolsaHija

    return not BolsaHija.objects.filter(codigo_hijo=codigo_hijo).exists()


def _resolver_volumen(datos, indice):
    """
    Devuelve el Volumen a usar para una bolsa: si trae volumen_id usa el
    existente; si trae volumen_nuevo ({"cantidad":..., "unidad":...}) lo
    crea (o reutiliza uno idéntico ya existente vía get_or_create, para no
    duplicar Volumen iguales dentro del mismo lote o contra el catálogo).
    """
    from productos.models import Volumen

    volumen_id = datos.get("volumen_id")

    if volumen_id:
        volumen = Volumen.objects.filter(id=volumen_id).first()

        if not volumen:
            raise ValueError(
                f"La bolsa #{indice} tiene un volumen inválido."
            )

        return volumen

    volumen_nuevo = datos.get("volumen_nuevo")

    if volumen_nuevo:
        cantidad = volumen_nuevo.get("cantidad")
        unidad = volumen_nuevo.get("unidad") or "ml"

        if not cantidad:
            raise ValueError(
                f"La bolsa #{indice} indica un volumen nuevo sin cantidad."
            )

        volumen, _creado = Volumen.objects.get_or_create(
            cantidad=cantidad,
            unidad=unidad
        )

        return volumen

    raise ValueError(
        f"La bolsa #{indice} no tiene volumen (ni existente ni nuevo)."
    )


def registrar_fraccionamiento_completo(
    codigo_barra_padre,
    bolsas_data,
    usuario_responsable=None
):
    """
    Orquesta el registro completo de Fraccionamiento para un código de
    barra padre: crea la Producción y todas sus BolsaHija dentro de una
    sola transacción atómica, reutilizando crear_produccion() y
    crear_bolsa_hija() (que ya validan la etapa FRACCIONAMIENTO y, en el
    caso de BolsaHija, ya generan su InventarioUnidad automáticamente).

    Si cualquier bolsa falla (variante/volumen inválido, código hijo
    duplicado, etc.) no se guarda nada: toda la función corre dentro de
    transaction.atomic().

    usuario_responsable se acepta para mantener la firma sugerida y para
    cuando el proyecto agregue un campo de responsable a Produccion/BolsaHija;
    hoy ninguno de los dos modelos tiene ese campo, así que por ahora no se
    persiste en ningún lado (no se modificó models.py para esto).

    bolsas_data: lista de dicts, cada uno con:
        - variante_hemocomponente_id (obligatorio; el tipo_hemocomponente se
          deriva de la variante, no se confía en un tipo_hemocomponente_id
          enviado aparte)
        - grupo_sanguineo_id
        - volumen_id (volumen existente) o
          volumen_nuevo: {"cantidad": ..., "unidad": ...} (volumen nuevo,
          se crea recién aquí)
        - fecha_fraccionamiento, hora_fraccionamiento
        - dias_vencimiento, fecha_vencimiento
        - hora_vencimiento (opcional)
        - resultado ("CONCLUIDO" / "RECHAZADO" / "PENDIENTE")
        - descarte (bool)

    El código hijo de cada bolsa se recalcula en el servidor a partir del
    código padre y el sufijo real de la variante (nunca se confía en un
    código hijo armado por el cliente), validando que no se repita ni
    dentro del mismo lote ni contra BolsaHija ya existentes.

    Si resultado="RECHAZADO" o descarte=True, la InventarioUnidad recién
    creada por BolsaHija.save() se actualiza al EstadoInventario
    "RECHAZADO" (no se crea una InventarioUnidad nueva: solo se ajusta la
    que ya generó BolsaHija.save()).

    Al finalizar con éxito, completa la etapa FRACCIONAMIENTO y habilita la
    siguiente etapa reutilizando guardar_fraccionamiento(), que ya hace
    completar_etapa_y_habilitar_siguientes() y avanza donacion.etapa_fk.

    Devuelve (produccion, lista_de_bolsas_creadas).
    """
    from django.db import transaction
    from base.models import GrupoSanguineo
    from productos.models import VarianteHemocomponente
    from inventario.models import InventarioUnidad, EstadoInventario
    from produccion.models import BolsaHija

    if not bolsas_data:
        raise ValueError(
            "Debe incluir al menos una bolsa hija para registrar la Producción."
        )

    with transaction.atomic():
        if Produccion.objects.filter(
            codigo_barra_padre_fk=codigo_barra_padre
        ).exists():
            raise ValueError(
                f"Ya existe una Producción registrada para el código de "
                f"barra padre {codigo_barra_padre.codigo}."
            )

        produccion = crear_produccion(codigo_barra_padre)

        codigos_vistos = set()
        bolsas_creadas = []

        for indice, datos in enumerate(bolsas_data, start=1):
            variante_id = datos.get("variante_hemocomponente_id")

            if not variante_id:
                raise ValueError(
                    f"La bolsa #{indice} no tiene una variante de hemocomponente seleccionada."
                )

            variante = VarianteHemocomponente.objects.filter(
                id=variante_id
            ).select_related("tipo_hemocomponente_fk").first()

            if not variante:
                raise ValueError(
                    f"La bolsa #{indice} tiene una variante de hemocomponente inválida."
                )

            codigo_hijo = generar_codigo_hijo(codigo_barra_padre.codigo, variante.sufijo)

            if codigo_hijo in codigos_vistos:
                raise ValueError(
                    f"El código hijo {codigo_hijo} está repetido dentro de esta misma Producción."
                )

            if not codigo_hijo_disponible(codigo_hijo):
                raise ValueError(
                    f"El código hijo {codigo_hijo} ya existe en el sistema."
                )

            codigos_vistos.add(codigo_hijo)

            grupo_sanguineo_id = datos.get("grupo_sanguineo_id")

            if not grupo_sanguineo_id:
                raise ValueError(
                    f"La bolsa #{indice} no tiene grupo sanguíneo."
                )

            grupo_sanguineo = GrupoSanguineo.objects.filter(id=grupo_sanguineo_id).first()

            if not grupo_sanguineo:
                raise ValueError(
                    f"La bolsa #{indice} tiene un grupo sanguíneo inválido."
                )

            volumen = _resolver_volumen(datos, indice)

            resultado = datos.get("resultado") or "CONCLUIDO"

            if resultado not in dict(BolsaHija.RESULTADO_CHOICES):
                raise ValueError(
                    f"La bolsa #{indice} tiene un resultado inválido: {resultado}."
                )

            descarte = bool(datos.get("descarte", False))

            bolsa_hija = crear_bolsa_hija(
                codigo_hijo=codigo_hijo,
                codigo_barra_padre=codigo_barra_padre,
                produccion=produccion,
                grupo_sanguineo=grupo_sanguineo,
                tipo_hemocomponente=variante.tipo_hemocomponente_fk,
                variante_hemocomponente=variante,
                volumen=volumen,
                fecha_fraccionamiento=datos.get("fecha_fraccionamiento"),
                hora_fraccionamiento=datos.get("hora_fraccionamiento"),
                dias_vencimiento=datos.get("dias_vencimiento"),
                fecha_vencimiento=datos.get("fecha_vencimiento"),
                hora_vencimiento=datos.get("hora_vencimiento") or None,
                resultado=resultado,
                descarte=descarte,
            )

            # BolsaHija.save() ya creó su InventarioUnidad en EN ALMACEN.
            # No se crea una nueva: si corresponde, se ajusta esa misma a
            # RECHAZADO para que no quede disponible.
            if resultado == "RECHAZADO" or descarte:
                estado_rechazado = EstadoInventario.objects.get(
                    nombre_estado="RECHAZADO"
                )

                InventarioUnidad.objects.filter(
                    bolsa_hija_fk=bolsa_hija
                ).update(
                    estado_inventario_fk=estado_rechazado
                )

            bolsas_creadas.append(bolsa_hija)

        from procesos.services.flujo_donacion import guardar_fraccionamiento

        guardar_fraccionamiento(codigo_barra_padre.donacion_fk)

    return produccion, bolsas_creadas


# ---------------------------------------------------------------------------
# EDICIÓN / ADMINISTRACIÓN DE BolsaHija YA EXISTENTE
#
# Estas funciones son para BolsaHija que YA fueron creadas (por
# registrar_fraccionamiento_completo). Nunca llaman a bolsa_hija.save():
# ese save() vuelve a ejecutar full_clean(), que valida que la etapa
# FRACCIONAMIENTO esté HABILITADA -- y en edición esa etapa normalmente ya
# está COMPLETADA. Se usa .objects.filter(pk=...).update(...) en su lugar,
# igual que el resto del proyecto hace para "modo edición" (Inmunoserología,
# Tamizaje Serológico, RectificarGrupoSanguineo, etc.).
# ---------------------------------------------------------------------------

def agregar_bolsa_hija_a_produccion(produccion, datos):
    """
    Agrega una BolsaHija nueva a una Producción YA EXISTENTE (a diferencia
    de registrar_fraccionamiento_completo, que crea la Producción desde
    cero). Reutiliza crear_bolsa_hija() y la misma generación/validación de
    código hijo que el resto del módulo. No toca DonacionEtapaControl: la
    etapa FRACCIONAMIENTO ya fue completada cuando se creó la Producción.

    datos: mismo formato que un ítem de bolsas_data en
    registrar_fraccionamiento_completo().
    """
    from base.models import GrupoSanguineo
    from productos.models import VarianteHemocomponente
    from produccion.models import BolsaHija

    codigo_barra_padre = produccion.codigo_barra_padre_fk

    variante_id = datos.get("variante_hemocomponente_id")

    if not variante_id:
        raise ValueError("Debe seleccionar una variante de hemocomponente.")

    variante = VarianteHemocomponente.objects.filter(
        id=variante_id
    ).select_related("tipo_hemocomponente_fk").first()

    if not variante:
        raise ValueError("La variante de hemocomponente seleccionada no es válida.")

    codigo_hijo = generar_codigo_hijo(codigo_barra_padre.codigo, variante.sufijo)

    if not codigo_hijo_disponible(codigo_hijo):
        raise ValueError(f"El código hijo {codigo_hijo} ya existe en el sistema.")

    grupo_sanguineo_id = datos.get("grupo_sanguineo_id")

    if not grupo_sanguineo_id:
        raise ValueError("Debe indicar el grupo sanguíneo de la bolsa.")

    grupo_sanguineo = GrupoSanguineo.objects.filter(id=grupo_sanguineo_id).first()

    if not grupo_sanguineo:
        raise ValueError("El grupo sanguíneo indicado no es válido.")

    volumen = _resolver_volumen(datos, 1)

    resultado = datos.get("resultado") or "CONCLUIDO"

    if resultado not in dict(BolsaHija.RESULTADO_CHOICES):
        raise ValueError(f"Resultado inválido: {resultado}.")

    descarte = bool(datos.get("descarte", False))

    from django.db import transaction
    from inventario.models import InventarioUnidad, EstadoInventario

    with transaction.atomic():
        bolsa_hija = crear_bolsa_hija(
            codigo_hijo=codigo_hijo,
            codigo_barra_padre=codigo_barra_padre,
            produccion=produccion,
            grupo_sanguineo=grupo_sanguineo,
            tipo_hemocomponente=variante.tipo_hemocomponente_fk,
            variante_hemocomponente=variante,
            volumen=volumen,
            fecha_fraccionamiento=datos.get("fecha_fraccionamiento"),
            hora_fraccionamiento=datos.get("hora_fraccionamiento"),
            dias_vencimiento=datos.get("dias_vencimiento"),
            fecha_vencimiento=datos.get("fecha_vencimiento"),
            hora_vencimiento=datos.get("hora_vencimiento") or None,
            resultado=resultado,
            descarte=descarte,
        )

        if resultado == "RECHAZADO" or descarte:
            estado_rechazado = EstadoInventario.objects.get(nombre_estado="RECHAZADO")

            InventarioUnidad.objects.filter(
                bolsa_hija_fk=bolsa_hija
            ).update(
                estado_inventario_fk=estado_rechazado
            )

    return bolsa_hija


def actualizar_bolsa_hija(bolsa_hija, datos):
    """
    Actualiza una BolsaHija ya existente. No revalida ni avanza la etapa
    FRACCIONAMIENTO (modo edición): usa .update() directo.

    Si cambia la variante, recalcula el código hijo (primeros 13 dígitos
    del código padre + sufijo de la nueva variante) y valida que no
    pertenezca a otra BolsaHija (la propia bolsa que se está editando queda
    excluida de la validación de duplicado).

    Si datos trae resultado="RECHAZADO" o descarte=True, delega en
    rechazar_bolsa_hija() para no duplicar esa lógica (requiere
    motivo_baja en datos si corresponde dar de baja la unidad).

    datos acepta las mismas llaves que agregar_bolsa_hija_a_produccion(),
    todas opcionales (solo se actualiza lo que venga presente).
    """
    from base.models import GrupoSanguineo
    from productos.models import VarianteHemocomponente
    from produccion.models import BolsaHija
    from django.db import transaction

    campos_actualizar = {}

    variante = None

    if "variante_hemocomponente_id" in datos and datos["variante_hemocomponente_id"]:
        variante = VarianteHemocomponente.objects.filter(
            id=datos["variante_hemocomponente_id"]
        ).select_related("tipo_hemocomponente_fk").first()

        if not variante:
            raise ValueError("La variante de hemocomponente seleccionada no es válida.")

        nuevo_codigo_hijo = generar_codigo_hijo(
            bolsa_hija.codigo_barra_padre_fk.codigo, variante.sufijo
        )

        if nuevo_codigo_hijo != bolsa_hija.codigo_hijo:
            ya_usado = BolsaHija.objects.filter(
                codigo_hijo=nuevo_codigo_hijo
            ).exclude(pk=bolsa_hija.pk).exists()

            if ya_usado:
                raise ValueError(
                    f"El código hijo {nuevo_codigo_hijo} ya pertenece a otra bolsa."
                )

            campos_actualizar["codigo_hijo"] = nuevo_codigo_hijo

        campos_actualizar["variante_hemocomponente_fk"] = variante
        campos_actualizar["tipo_hemocomponente_fk"] = variante.tipo_hemocomponente_fk

    if "grupo_sanguineo_id" in datos and datos["grupo_sanguineo_id"]:
        grupo_sanguineo = GrupoSanguineo.objects.filter(
            id=datos["grupo_sanguineo_id"]
        ).first()

        if not grupo_sanguineo:
            raise ValueError("El grupo sanguíneo indicado no es válido.")

        campos_actualizar["id_grupo_sanguineo"] = grupo_sanguineo

    if datos.get("volumen_id") or datos.get("volumen_nuevo"):
        campos_actualizar["volumen_fk"] = _resolver_volumen(datos, 1)

    # Solo se actualiza lo que vino con un valor real: "campo in datos" no
    # alcanza porque la vista siempre arma el dict con todas las llaves
    # (None para lo que no se envió), y fecha/hora_fraccionamiento,
    # dias_vencimiento y fecha_vencimiento NO admiten NULL en el modelo --
    # sobreescribirlos con None rompería la actualización parcial.
    for campo_datos, campo_modelo in (
        ("fecha_fraccionamiento", "fecha_fraccionamiento"),
        ("hora_fraccionamiento", "hora_fraccionamiento"),
        ("dias_vencimiento", "dias_vencimiento"),
        ("fecha_vencimiento", "fecha_vencimiento"),
        ("hora_vencimiento", "hora_vencimiento"),
    ):
        if datos.get(campo_datos) is not None:
            campos_actualizar[campo_modelo] = datos[campo_datos]

    resultado_nuevo = datos.get("resultado")
    descarte_nuevo = datos.get("descarte")

    debe_rechazar = (
        resultado_nuevo == "RECHAZADO"
        or descarte_nuevo is True
    )

    if resultado_nuevo and resultado_nuevo not in dict(BolsaHija.RESULTADO_CHOICES):
        raise ValueError(f"Resultado inválido: {resultado_nuevo}.")

    with transaction.atomic():
        if campos_actualizar:
            BolsaHija.objects.filter(pk=bolsa_hija.pk).update(**campos_actualizar)

        if debe_rechazar:
            motivo_baja = datos.get("motivo_baja")

            rechazar_bolsa_hija(
                bolsa_hija,
                motivo_baja=motivo_baja,
                observacion=datos.get("observacion_rechazo", ""),
                usuario_responsable=datos.get("usuario_responsable"),
            )
        elif resultado_nuevo and resultado_nuevo != "RECHAZADO":
            # Cambios de resultado que NO son rechazo (p.ej. PENDIENTE ->
            # CONCLUIDO) solo actualizan el campo; no tocan inventario.
            BolsaHija.objects.filter(pk=bolsa_hija.pk).update(
                resultado=resultado_nuevo,
                descarte=bool(descarte_nuevo) if descarte_nuevo is not None else bolsa_hija.descarte,
            )

    bolsa_hija.refresh_from_db()
    return bolsa_hija


def rechazar_bolsa_hija(
    bolsa_hija,
    motivo_baja=None,
    observacion="",
    usuario_responsable=None
):
    """
    Rechaza una BolsaHija ya existente. Es un rechazo de HEMOCOMPONENTE, no
    de donante: no toca Donacion, Donante ni DonacionEtapaControl.

    - Marca resultado=RECHAZADO y descarte=True (.update() directo, sin
      pasar por bolsa_hija.save()).
    - Si la unidad todavía está disponible (EstadoInventario "EN ALMACEN"),
      reutiliza la lógica YA EXISTENTE de baja de hemocomponentes
      (BajaHemocomponente): su propio save() es el que mueve la
      InventarioUnidad a "DADO DE BAJA" y queda con trazabilidad (motivo,
      fecha, responsable). Si la unidad ya no está "EN ALMACEN" (por
      ejemplo porque ya nació rechazada en Producción), no se crea una
      baja duplicada -- BajaHemocomponente no lo permitiría de todas formas
      (exige que la unidad esté disponible).
    - Libera cualquier posición de Almacenamiento físico que tuviera
      asignada (la deja DISPONIBLE para otra unidad; el estado "no
      disponible para distribución" lo sigue marcando InventarioUnidad).

    motivo_baja es obligatorio únicamente cuando la unidad va a pasar por
    BajaHemocomponente (es decir, cuando todavía estaba EN ALMACEN).
    """
    from django.db import transaction
    from rechazos.models import BajaHemocomponente
    from inventario.models import InventarioUnidad
    from inventario.services.almacenamiento_service import liberar_almacenamiento as _liberar
    from produccion.models import BolsaHija

    with transaction.atomic():
        BolsaHija.objects.filter(pk=bolsa_hija.pk).update(
            resultado="RECHAZADO",
            descarte=True,
        )

        inventario_unidad = InventarioUnidad.objects.filter(
            bolsa_hija_fk=bolsa_hija
        ).select_related("estado_inventario_fk").first()

        if inventario_unidad and inventario_unidad.esta_disponible():
            if not motivo_baja:
                raise ValueError(
                    "Debe indicar el motivo de baja para rechazar esta bolsa."
                )

            baja_activa = BajaHemocomponente.objects.filter(
                bolsa_hija_fk=bolsa_hija,
                anulado=False
            ).first()

            if not baja_activa:
                BajaHemocomponente.objects.create(
                    bolsa_hija_fk=bolsa_hija,
                    motivo_baja_fk=motivo_baja,
                    observacion=observacion,
                    usuario_responsable_fk=usuario_responsable,
                )

        _liberar(bolsa_hija, "bolsa_hija")

    bolsa_hija.refresh_from_db()
    return bolsa_hija


def eliminar_bolsa_hija(bolsa_hija):
    """
    Elimina una BolsaHija únicamente si NO fue utilizada todavía en ningún
    proceso posterior. Reutiliza dos mecanismos ya existentes, sin
    duplicarlos:

    1. InventarioUnidad.validar_no_usada_en_ningun_proceso(): cubre
       Distribución, Entrega a Paciente y Baja de Hemocomponente (esos
       vínculos son on_delete=CASCADE, así que no hay protección de base de
       datos -- hay que chequearlo a mano antes de borrar).
    2. Las FK de Procesamiento Pediátrico / STR / Lavado hacia BolsaHija son
       on_delete=PROTECT a nivel de modelo: si la bolsa ya fue usada como
       origen de alguno de esos procesos, Django lanza ProtectedError al
       intentar el delete(), y se traduce en un mensaje claro.
    """
    from django.db.models import ProtectedError
    from inventario.models import InventarioUnidad
    from inventario.services.almacenamiento_service import liberar_almacenamiento

    inventario_unidad = InventarioUnidad.objects.filter(
        bolsa_hija_fk=bolsa_hija
    ).first()

    if inventario_unidad and not inventario_unidad.validar_no_usada_en_ningun_proceso():
        raise ValueError(
            f"No se puede eliminar la bolsa {bolsa_hija.codigo_hijo}: ya fue "
            f"utilizada en Distribución, Entrega a Paciente o Baja de "
            f"Hemocomponente."
        )

    liberar_almacenamiento(bolsa_hija, "bolsa_hija")
    try:
        bolsa_hija.delete()
    except ProtectedError:
        raise ValueError(
            f"No se puede eliminar la bolsa {bolsa_hija.codigo_hijo}: ya fue "
            f"utilizada como origen de un Procesamiento Pediátrico, STR o "
            f"Lavado."
        )
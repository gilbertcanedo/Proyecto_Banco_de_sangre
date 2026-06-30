from django.db import transaction
from django.utils import timezone

from procesos.models import TamizajePreLaboratorio
from laboratorio.models import (
    RectificarGrupoSanguineo,
    LaboratorioInmunohematologia,
    LaboratorioInmunoserologia,
    LaboratorioInmunoserologiaDetalle,
)


def rectificar_grupo_sanguineo_si_corresponde(
    donacion,
    laboratorio_inmunohematologia,
    usuario_responsable=None
):
    tamizaje_pre = TamizajePreLaboratorio.objects.filter(
        donacion_fk=donacion
    ).first()

    if not tamizaje_pre:
        raise ValueError("No existe Tamizaje Pre-Laboratorial para esta donación.")

    grupo_inicial = tamizaje_pre.grupo_sanguineo_fk
    grupo_confirmado = laboratorio_inmunohematologia.grupo_sanguineo_fk

    if not grupo_inicial:
        raise ValueError("El Tamizaje Pre-Laboratorial no tiene grupo sanguíneo registrado.")

    if not grupo_confirmado:
        raise ValueError("El Laboratorio de Inmunohematología no tiene grupo sanguíneo confirmado.")

    if grupo_inicial == grupo_confirmado:
        return None

    rectificacion = RectificarGrupoSanguineo.objects.filter(
        donacion_fk=donacion,
        laboratorio_inmunohematologia_fk=laboratorio_inmunohematologia,
        aprobado=False
    ).order_by("-id").first()

    if rectificacion:
        rectificacion.grupo_original_fk = grupo_inicial
        rectificacion.grupo_corregido_fk = grupo_confirmado
        rectificacion.usuario_responsable_fk = usuario_responsable
        rectificacion.save(
            update_fields=[
                "grupo_original_fk",
                "grupo_corregido_fk",
                "usuario_responsable_fk",
            ]
        )
    else:
        rectificacion = RectificarGrupoSanguineo.objects.create(
            donacion_fk=donacion,
            grupo_original_fk=grupo_inicial,
            grupo_corregido_fk=grupo_confirmado,
            laboratorio_inmunohematologia_fk=laboratorio_inmunohematologia,
            usuario_responsable_fk=usuario_responsable,
        )

    # Etapa lateral (no forma parte de FlujoEtapa): se habilita para que el
    # panel de Rectificación de Grupo Sanguíneo tenga un control explícito
    # mientras la donación sigue avanzando normalmente por su flujo principal.
    from procesos.services.flujo_donacion import habilitar_etapa_control

    habilitar_etapa_control(donacion, "RECTIFICACION SANGUINEA")

    return rectificacion


def aprobar_rectificacion_grupo_sanguineo(
    rectificacion,
    usuario_responsable=None
):
    if rectificacion.aprobado:
        return rectificacion

    TamizajePreLaboratorio.objects.filter(
        donacion_fk=rectificacion.donacion_fk
    ).update(
        grupo_sanguineo_fk=rectificacion.grupo_corregido_fk
    )

    rectificacion.aprobado = True
    rectificacion.fecha_aprobacion = timezone.now()

    if usuario_responsable:
        rectificacion.usuario_responsable_fk = usuario_responsable

    rectificacion.save(
        update_fields=[
            "aprobado",
            "fecha_aprobacion",
            "usuario_responsable_fk",
        ]
    )

    # Si la etapa lateral RECTIFICACION SANGUINEA está HABILITADA para esta
    # donación, se completa. Es defensivo (no revalida ni rompe nada) por si
    # la rectificación se aprueba sin que esa etapa haya sido habilitada.
    from procesos.models import DonacionEtapaControl
    from procesos.services.flujo_donacion import completar_etapa_y_habilitar_siguientes

    control_rectificacion = DonacionEtapaControl.objects.filter(
        donacion_fk=rectificacion.donacion_fk,
        etapa_fk__nombre="RECTIFICACION SANGUINEA"
    ).first()

    if control_rectificacion and control_rectificacion.estado == "HABILITADA":
        completar_etapa_y_habilitar_siguientes(
            rectificacion.donacion_fk,
            "RECTIFICACION SANGUINEA"
        )

    return rectificacion


def crear_inmunoserologia_con_detalles(donacion, fecha_registro, detalles):
    """
    Crea LaboratorioInmunoserologia y sus detalles de patología en una sola
    transacción. El guardado del registro principal corre full_clean(), que
    valida (sin tocar el modelo) que la etapa LABORATORIO INMUNOSEROLOGIA
    esté HABILITADA para la donación.

    detalles: lista de dicts con las llaves
        patologia_id, cantidad_muestras, resultado_final,
        enviado_referencia, resultado_referencia.
    """
    with transaction.atomic():
        laboratorio = LaboratorioInmunoserologia(
            donacion_fk=donacion,
            fecha_registro=fecha_registro,
        )
        laboratorio.save()

        for detalle in detalles:
            LaboratorioInmunoserologiaDetalle.objects.create(
                laboratorio_inmunoserologia_fk=laboratorio,
                patologia_fk_id=detalle["patologia_id"],
                cantidad_muestras=detalle.get("cantidad_muestras"),
                resultado_final=detalle.get("resultado_final", False),
                enviado_referencia=detalle.get("enviado_referencia", False),
                resultado_referencia=detalle.get("resultado_referencia", False),
            )

        from procesos.services.flujo_donacion import (
            guardar_inmunoserologia,
            sincronizar_control_extraccion_por_serologia,
        )

        # Completa la etapa LABORATORIO INMUNOSEROLOGIA y habilita TAMIZAJE
        # SEROLOGICO. Se hace incondicionalmente (no depende de si el
        # resultado es positivo o negativo): la decisión de aceptar o
        # rechazar la donación según esos resultados es responsabilidad de
        # Tamizaje Serológico, no de este registro.
        guardar_inmunoserologia(donacion)

        # Camino paralelo de pre-serología (extraccion_previa_serologia=True):
        # mantiene EXTRACCION habilitada/bloqueada según el resultado vigente.
        sincronizar_control_extraccion_por_serologia(donacion)

    return laboratorio


def actualizar_inmunoserologia_con_detalles(laboratorio, fecha_registro, detalles):
    """
    Actualiza fecha_registro y sincroniza los detalles de patología de un
    registro de Inmunoserología ya existente.

    Usa .update() directo (no instance.save()) para NO revalidar la etapa:
    en modo edición la etapa puede estar COMPLETADA y eso no debe bloquear
    la modificación de datos ya registrados.

    Los detalles cuyo patologia_id no esté incluido en `detalles` se eliminan
    (permite "retirar" patologías ya guardadas). Los incluidos se crean o
    actualizan según corresponda.
    """
    with transaction.atomic():
        LaboratorioInmunoserologia.objects.filter(
            pk=laboratorio.pk
        ).update(
            fecha_registro=fecha_registro
        )

        patologia_ids_incluidos = [
            detalle["patologia_id"] for detalle in detalles
        ]

        LaboratorioInmunoserologiaDetalle.objects.filter(
            laboratorio_inmunoserologia_fk=laboratorio
        ).exclude(
            patologia_fk_id__in=patologia_ids_incluidos
        ).delete()

        for detalle in detalles:
            LaboratorioInmunoserologiaDetalle.objects.update_or_create(
                laboratorio_inmunoserologia_fk=laboratorio,
                patologia_fk_id=detalle["patologia_id"],
                defaults={
                    "cantidad_muestras": detalle.get("cantidad_muestras"),
                    "resultado_final": detalle.get("resultado_final", False),
                    "enviado_referencia": detalle.get("enviado_referencia", False),
                    "resultado_referencia": detalle.get("resultado_referencia", False),
                },
            )

        from procesos.services.flujo_donacion import (
            sincronizar_control_extraccion_por_serologia,
        )

        sincronizar_control_extraccion_por_serologia(laboratorio.donacion_fk)

    laboratorio.refresh_from_db()
    return laboratorio


def evaluar_resultados_negativos(laboratorio):
    """
    Devuelve True si ningún detalle del registro es reactivo/positivo
    (resultado_final=True). Si no hay detalles, también devuelve True
    (no hay ningún resultado reactivo que reportar).
    """
    return not LaboratorioInmunoserologiaDetalle.objects.filter(
        laboratorio_inmunoserologia_fk=laboratorio,
        resultado_final=True,
    ).exists()


def detectar_diferencia_grupo_sanguineo(donacion):
    """
    Compara el grupo sanguíneo VIGENTE de TamizajePreLaboratorio contra el
    confirmado en el LaboratorioInmunohematologia más reciente de la
    donación (lectura en vivo, no depende de que ya exista un registro de
    RectificarGrupoSanguineo).

    Devuelve None si falta alguno de los dos registros, o si alguno no
    tiene grupo sanguíneo asignado (no hay nada que comparar todavía).

    Si ambos existen, devuelve un dict:
        {
            "tamizaje_pre": TamizajePreLaboratorio,
            "laboratorio": LaboratorioInmunohematologia,
            "grupo_original": GrupoSanguineo (de TamizajePreLaboratorio),
            "grupo_corregido": GrupoSanguineo (de LaboratorioInmunohematologia),
            "difiere": bool,
        }
    """
    tamizaje_pre = TamizajePreLaboratorio.objects.filter(
        donacion_fk=donacion
    ).select_related("grupo_sanguineo_fk").order_by("-id").first()

    if not tamizaje_pre or not tamizaje_pre.grupo_sanguineo_fk:
        return None

    laboratorio = LaboratorioInmunohematologia.objects.filter(
        donacion_fk=donacion
    ).select_related("grupo_sanguineo_fk").order_by("-id").first()

    if not laboratorio or not laboratorio.grupo_sanguineo_fk:
        return None

    return {
        "tamizaje_pre": tamizaje_pre,
        "laboratorio": laboratorio,
        "grupo_original": tamizaje_pre.grupo_sanguineo_fk,
        "grupo_corregido": laboratorio.grupo_sanguineo_fk,
        "difiere": tamizaje_pre.grupo_sanguineo_fk_id != laboratorio.grupo_sanguineo_fk_id,
    }


def obtener_rectificaciones_pendientes():
    """
    Devuelve una lista de dicts (uno por donación) para el panel de
    Rectificación de Grupo Sanguíneo: donaciones que tienen Tamizaje
    Pre-Laboratorial y Laboratorio de Inmunohematología con grupo sanguíneo
    registrado, cuyos grupos difieren, y que todavía NO tienen una
    rectificación aprobada (si ya existe una aprobada para la donación, no
    vuelve a aparecer como pendiente).

    Cada dict tiene: donacion, tamizaje_pre, laboratorio, grupo_original,
    grupo_corregido, difiere (siempre True en esta lista).
    """
    from procesos.models import Donacion

    candidatas = Donacion.objects.filter(
        laboratorioinmunohematologia__isnull=False,
        tamizajeprelaboratorio__isnull=False,
    ).exclude(
        rectificargruposanguineo__aprobado=True
    ).distinct().select_related("donante_fk")

    pendientes = []

    for donacion in candidatas:
        info = detectar_diferencia_grupo_sanguineo(donacion)

        if info and info["difiere"]:
            pendientes.append({
                "donacion": donacion,
                **info,
            })

    return pendientes


def aplicar_rectificacion_grupo_sanguineo(donacion, usuario_responsable=None):
    """
    Crea (si no existe) y aprueba la rectificación de grupo sanguíneo de una
    donación: actualiza TamizajePreLaboratorio.grupo_sanguineo_fk con el
    grupo confirmado en Laboratorio de Inmunohematología, marca aprobado=True
    y fecha_aprobacion, y completa la etapa lateral RECTIFICACION SANGUINEA
    si estaba habilitada.

    Evita duplicados: si la donación ya tiene una rectificación aprobada,
    no crea ni modifica nada y simplemente la devuelve.

    Lanza ValueError si no hay datos suficientes para comparar, o si los
    grupos ya coinciden (no corresponde rectificar).
    """
    rectificacion_existente = RectificarGrupoSanguineo.objects.filter(
        donacion_fk=donacion,
        aprobado=True
    ).first()

    if rectificacion_existente:
        return rectificacion_existente

    info = detectar_diferencia_grupo_sanguineo(donacion)

    if not info:
        raise ValueError(
            "No es posible determinar la diferencia de grupo sanguíneo: "
            "falta Tamizaje Pre-Laboratorial o Laboratorio de "
            "Inmunohematología con grupo sanguíneo registrado."
        )

    if not info["difiere"]:
        raise ValueError(
            "El grupo sanguíneo de Tamizaje Pre-Laboratorial ya coincide "
            "con el confirmado en Laboratorio de Inmunohematología. No "
            "corresponde rectificar."
        )

    with transaction.atomic():
        rectificacion = rectificar_grupo_sanguineo_si_corresponde(
            donacion=donacion,
            laboratorio_inmunohematologia=info["laboratorio"],
            usuario_responsable=usuario_responsable,
        )

        if rectificacion is None:
            raise ValueError(
                "No se generó una rectificación pendiente para esta donación."
            )

        rectificacion = aprobar_rectificacion_grupo_sanguineo(
            rectificacion,
            usuario_responsable=usuario_responsable,
        )

    return rectificacion
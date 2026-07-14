from base.models import Etapa,EstadoDonacion
from donantes.models import EstadoDonante
from django.utils import timezone
from datetime import timedelta
from rechazos.models import RechazoDonante
from base.models import FlujoEtapa



def avanzar_etapa(donacion, nombre_etapa):
    """
    Actualiza la etapa actual de la donación.
    """

    etapa = Etapa.objects.get(
        nombre=nombre_etapa
    )

    donacion.etapa_fk = etapa

    donacion.save(
        update_fields=['etapa_fk']
    )

    return donacion



def cambiar_estado_donacion(donacion, nombre_estado):
    estado = EstadoDonacion.objects.get(
        nombre=nombre_estado
    )

    donacion.estado_donacion_fk = estado

    donacion.save(
        update_fields=['estado_donacion_fk']
    )

    return donacion

def cambiar_estado_donante(donante, nombre_estado):
    estado = EstadoDonante.objects.get(
        nombre=nombre_estado
    )

    donante.estado_donante_fk = estado

    donante.save(
        update_fields=['estado_donante_fk']
    )

    return donante

def rechazar_donacion(
    donacion,
    posible_rechazo,
    observacion=None,
    caracteristica_personalizada=None,
    fecha_retorno_manual=None
):
    hoy = timezone.localdate()

    nivel = posible_rechazo.nivel_rechazo_fk.nombre.upper().strip()

    fecha_retorno = fecha_retorno_manual

    if nivel == "TEMPORAL":
        if not fecha_retorno:
            dias = posible_rechazo.tiempo_retorno_dias or 0
            fecha_retorno = hoy + timedelta(days=dias)

        nombre_estado_donacion = "RECHAZADA TEMPORAL"
        nombre_estado_donante = "INACTIVO TEMPORAL"

    elif nivel == "PERMANENTE":
        fecha_retorno = None

        nombre_estado_donacion = "RECHAZADA PERMANENTE"
        nombre_estado_donante = "BLOQUEADO PERMANENTE"

    else:
        raise ValueError(
            "El nivel de rechazo debe ser TEMPORAL o PERMANENTE."
        )

    rechazo = RechazoDonante.objects.create(
        donacion_fk=donacion,
        donante_fk=donacion.donante_fk,
        posible_rechazo_fk=posible_rechazo,
        fecha_rechazo=hoy,
        fecha_retorno=fecha_retorno,
        caracteristica_personalizada=caracteristica_personalizada,
        observacion=observacion
    )

    donacion.etapa_fk = posible_rechazo.etapa_fk
    donacion.estado_donacion_fk = EstadoDonacion.objects.get(
        nombre=nombre_estado_donacion
    )
    donacion.save(
        update_fields=[
            'etapa_fk',
            'estado_donacion_fk'
        ]
    )

    cambiar_estado_donante(
        donacion.donante_fk,
        nombre_estado_donante
    )

    return rechazo


def validar_donante_puede_donar(donante):
    from django.core.exceptions import ValidationError
    from rechazos.models import RechazoDonante

    estado_actual = donante.estado_donante_fk.nombre.upper().strip()

    if estado_actual == "BLOQUEADO PERMANENTE":
        raise ValidationError(
            "El donante está bloqueado permanentemente y no puede realizar una nueva donación."
        )

    if estado_actual == "INACTIVO TEMPORAL":
        ultimo_rechazo = (
            RechazoDonante.objects
            .filter(
                donante_fk=donante,
                fecha_retorno__isnull=False
            )
            .order_by('-fecha_rechazo')
            .first()
        )

        if not ultimo_rechazo:
            raise ValidationError(
                "El donante está inactivo temporalmente, pero no tiene fecha de retorno registrada."
            )

        hoy = timezone.localdate()

        if ultimo_rechazo.fecha_retorno > hoy:
            raise ValidationError(
                f"El donante está inactivo temporalmente. Puede retornar desde {ultimo_rechazo.fecha_retorno}."
            )

        cambiar_estado_donante(
            donante,
            "ACTIVO"
        )

    return True

def crear_donacion(
    donante,
    tipo_donacion=None,
    centro_donacion=None,
    citacion=False,
    extraccion_previa_serologia=False,
    fecha=None
):
    if fecha is None:
        fecha = timezone.localdate()

    validar_donante_puede_donar(donante)

    etapa = Etapa.objects.get(
        nombre="REGISTRO DONACION"
    )

    estado = EstadoDonacion.objects.get(
        nombre="EN PROCESO"
    )

    from procesos.models import Donacion

    donacion = Donacion.objects.create(
        donante_fk=donante,
        tipo_donacion_fk=tipo_donacion,
        centro_donacion_fk=centro_donacion,
        citacion=citacion,
        extraccion_previa_serologia=extraccion_previa_serologia,
        fecha=fecha,
        etapa_fk=etapa,
        estado_donacion_fk=estado
    )

    return donacion

def enrutar_donacion_inicial(donacion):
    """
    Decide si la donación pasa a CITACION o a CODIGO BARRA PADRE.
    También crea la etapa habilitada en DonacionEtapaControl.
    """

    if donacion.citacion:
        habilitar_etapa_control(
            donacion,
            "CITACION"
        )

        avanzar_etapa(
            donacion,
            "CITACION"
        )

    else:
        habilitar_etapa_control(
            donacion,
            "CODIGO BARRA PADRE"
        )

        avanzar_etapa(
            donacion,
            "CODIGO BARRA PADRE"
        )

    return donacion

def validar_etapa_actual(donacion, nombre_etapa_esperada):
    if not donacion.etapa_fk:
        raise ValueError(
            "La donación no tiene etapa asignada."
        )

    etapa_actual = donacion.etapa_fk.nombre

    if etapa_actual != nombre_etapa_esperada:
        raise ValueError(
            f"La donación no está en la etapa esperada. "
            f"Etapa actual: {etapa_actual}. "
            f"Etapa esperada: {nombre_etapa_esperada}."
        )

    return True

def avanzar_a_siguiente_etapa(
    donacion,
    etapa_actual,
    etapa_siguiente
):
    validar_etapa_actual(
        donacion,
        etapa_actual
    )

    avanzar_etapa(
        donacion,
        etapa_siguiente
    )

    return donacion

MAPA_FLUJO_DONACION = {
    "CODIGO BARRA PADRE": "TAMIZAJE PRE-LABORATORIAL",
    "TAMIZAJE PRE-LABORATORIAL": "TAMIZAJE CLINICO",
    "TAMIZAJE CLINICO": "EXTRACCION",
    "EXTRACCION": "LABORATORIO INMUNOHEMATOLOGIA",
    "LABORATORIO INMUNOHEMATOLOGIA": "LABORATORIO INMUNOSEROLOGIA",
    "LABORATORIO INMUNOSEROLOGIA": "TAMIZAJE SEROLOGICO",
    "TAMIZAJE SEROLOGICO": "FRACCIONAMIENTO",
    "FRACCIONAMIENTO": "ALMACENAMIENTO",
}

def avanzar_flujo_normal(donacion):
    etapa_actual = donacion.etapa_fk

    etapa_siguiente = obtener_siguiente_etapa(
        donacion
    )

    avanzar_a_siguiente_etapa(
        donacion,
        etapa_actual.nombre,
        etapa_siguiente.nombre
    )

    return donacion

def obtener_siguiente_etapa(donacion):
    flujo = FlujoEtapa.objects.filter(
        etapa_origen_fk=donacion.etapa_fk,
        activo=True
    ).first()

    if not flujo:
        raise ValueError(
            f"No existe flujo configurado para la etapa {donacion.etapa_fk.nombre}"
        )

    return flujo.etapa_destino_fk

def obtener_etapas_habilitadas(donacion):
    flujos = FlujoEtapa.objects.filter(
        etapa_origen_fk=donacion.etapa_fk,
        activo=True
    ).select_related(
        'etapa_destino_fk'
    ).order_by(
        'orden'
    )

    return [
        flujo.etapa_destino_fk
        for flujo in flujos
    ]

def habilitar_etapa_control(donacion, nombre_etapa):
    from procesos.models import DonacionEtapaControl

    etapa = Etapa.objects.get(nombre=nombre_etapa)

    control, creado = DonacionEtapaControl.objects.get_or_create(
        donacion_fk=donacion,
        etapa_fk=etapa,
        defaults={
            'estado': 'HABILITADA'
        }
    )

    if not creado and control.estado != 'COMPLETADA':
        control.estado = 'HABILITADA'
        control.save(update_fields=['estado'])

    return control

def completar_etapa_control(donacion, nombre_etapa):
    from procesos.models import DonacionEtapaControl

    control = DonacionEtapaControl.objects.get(
        donacion_fk=donacion,
        etapa_fk__nombre=nombre_etapa
    )

    control.estado = 'COMPLETADA'
    control.fecha_completado = timezone.now()
    control.save(update_fields=['estado', 'fecha_completado'])

    return control

def habilitar_etapas_siguientes(donacion, nombre_etapa_origen):
    flujos = FlujoEtapa.objects.filter(
        etapa_origen_fk__nombre=nombre_etapa_origen,
        activo=True
    ).select_related(
        'etapa_destino_fk'
    ).order_by(
        'orden'
    )

    etapas_habilitadas = []

    pre_serologia = getattr(donacion, 'extraccion_previa_serologia', False)

    for flujo in flujos:
        # Evaluar condición del flujo según el tipo de donación
        if flujo.condicion == 'SOLO_CON_PRE_SEROLOGIA' and not pre_serologia:
            continue
        if flujo.condicion == 'SOLO_SIN_PRE_SEROLOGIA' and pre_serologia:
            continue

        control = habilitar_etapa_control(
            donacion,
            flujo.etapa_destino_fk.nombre
        )

        etapas_habilitadas.append(control)

    return etapas_habilitadas

def completar_etapa_y_habilitar_siguientes(
    donacion,
    nombre_etapa
):
    validar_etapa_habilitada(
        donacion,
        nombre_etapa
    )

    completar_etapa_control(
        donacion,
        nombre_etapa
    )

    etapas = habilitar_etapas_siguientes(
        donacion,
        nombre_etapa
    )

    return etapas

def validar_etapa_habilitada(donacion, nombre_etapa):
    from django.core.exceptions import ValidationError
    from procesos.models import DonacionEtapaControl

    control = DonacionEtapaControl.objects.filter(
        donacion_fk=donacion,
        etapa_fk__nombre=nombre_etapa
    ).first()

    if not control:
        raise ValidationError(
            f"La etapa {nombre_etapa} no está habilitada para esta donación."
        )

    if control.estado != "HABILITADA":
        raise ValidationError(
            f"La etapa {nombre_etapa} no puede completarse porque está en estado {control.estado}."
        )

    return control

def procesar_resultado_inmunoserologia(
    donacion,
    resultado_final,
    posible_rechazo=None,
    observacion=None
):
    """
    resultado_final=False significa negativo.
    resultado_final=True significa positivo/reactivo.
    """

    if resultado_final is False:
        completar_etapa_control(
            donacion,
            "LABORATORIO INMUNOSEROLOGIA"
        )

        habilitar_etapa_control(
            donacion,
            "EXTRACCION"
        )

        return "EXTRACCION HABILITADA"

    if resultado_final is True:
        if posible_rechazo is None:
            raise ValueError(
                "Debe enviar un posible_rechazo para rechazar por serología positiva."
            )

        rechazo = rechazar_donacion(
            donacion=donacion,
            posible_rechazo=posible_rechazo,
            observacion=observacion
        )

        return rechazo
    
def revertir_etapa(donacion, nombre_etapa):
    """
    Revierte una etapa COMPLETADA a HABILITADA y elimina sus etapas descendientes.
    Lanza ValidationError si alguna etapa posterior ya está COMPLETADA (no se puede deshacer).
    Devuelve el DonacionEtapaControl revertido.
    """
    from django.core.exceptions import ValidationError
    from procesos.models import DonacionEtapaControl

    control = DonacionEtapaControl.objects.filter(
        donacion_fk=donacion,
        etapa_fk__nombre=nombre_etapa
    ).first()

    if not control or control.estado != "COMPLETADA":
        raise ValidationError(
            f"La etapa '{nombre_etapa}' no está en estado COMPLETADA y no puede revertirse."
        )

    # Etapas que se habilitaron AL COMPLETAR esta etapa (sus descendientes directos)
    etapas_destino = list(
        FlujoEtapa.objects.filter(etapa_origen_fk__nombre=nombre_etapa, activo=True)
        .values_list('etapa_destino_fk__nombre', flat=True)
    )

    # No permitir revertir si alguna etapa descendiente ya está COMPLETADA
    completadas = DonacionEtapaControl.objects.filter(
        donacion_fk=donacion,
        etapa_fk__nombre__in=etapas_destino,
        estado="COMPLETADA"
    )
    if completadas.exists():
        nombres = ", ".join(c.etapa_fk.nombre for c in completadas.select_related('etapa_fk'))
        raise ValidationError(
            f"No se puede revertir '{nombre_etapa}' porque las siguientes etapas ya están "
            f"completadas: {nombres}. Revierta esas etapas primero."
        )

    # Eliminar los DonacionEtapaControl descendientes (estaban HABILITADA/BLOQUEADA)
    DonacionEtapaControl.objects.filter(
        donacion_fk=donacion,
        etapa_fk__nombre__in=etapas_destino
    ).delete()

    # Revertir la etapa actual a HABILITADA
    control.estado = "HABILITADA"
    control.fecha_completado = None
    control.save(update_fields=["estado", "fecha_completado"])

    # Regresar donacion.etapa_fk a la etapa predecesora (origen en FlujoEtapa con SIEMPRE)
    flujo_origen = (
        FlujoEtapa.objects
        .filter(etapa_destino_fk__nombre=nombre_etapa, condicion='SIEMPRE', activo=True)
        .select_related('etapa_origen_fk')
        .first()
    )
    if flujo_origen:
        donacion.etapa_fk = flujo_origen.etapa_origen_fk
        donacion.save(update_fields=['etapa_fk'])

    return control


def guardar_tamizaje_pre_laboratorial(donacion):

    habilitar_etapa_control(
        donacion,
        "TAMIZAJE PRE-LABORATORIAL"
    )

    etapas = completar_etapa_y_habilitar_siguientes(
        donacion,
        "TAMIZAJE PRE-LABORATORIAL"
    )

    etapa = Etapa.objects.get(
        nombre="TAMIZAJE PRE-LABORATORIAL"
    )

    donacion.etapa_fk = etapa
    donacion.save(
        update_fields=['etapa_fk']
    )

    return etapas


def guardar_tamizaje_clinico(donacion):
    etapas = completar_etapa_y_habilitar_siguientes(
        donacion,
        "TAMIZAJE CLINICO"
    )

    etapa = Etapa.objects.get(
        nombre="TAMIZAJE CLINICO"
    )

    donacion.etapa_fk = etapa
    donacion.save(
        update_fields=['etapa_fk']
    )

    # Si la donación requiere serología previa, EXTRACCION acaba de
    # habilitarse de forma genérica (vía FlujoEtapa TAMIZAJE CLINICO ->
    # EXTRACCION) pero todavía no debe quedar disponible hasta que
    # Laboratorio de Inmunoserología tenga un resultado negativo.
    sincronizar_control_extraccion_por_serologia(donacion)

    return etapas

def guardar_extraccion(donacion):
    etapas = completar_etapa_y_habilitar_siguientes(
        donacion,
        "EXTRACCION"
    )

    etapa = Etapa.objects.get(
        nombre="EXTRACCION"
    )

    donacion.etapa_fk = etapa
    donacion.save(
        update_fields=['etapa_fk']
    )

    return etapas

def guardar_inmunohematologia(donacion):
    etapas = completar_etapa_y_habilitar_siguientes(
        donacion,
        "LABORATORIO INMUNOHEMATOLOGIA"
    )

    etapa = Etapa.objects.get(
        nombre="LABORATORIO INMUNOHEMATOLOGIA"
    )

    donacion.etapa_fk = etapa
    donacion.save(
        update_fields=['etapa_fk']
    )

    return etapas

def guardar_inmunoserologia(donacion):
    etapas = completar_etapa_y_habilitar_siguientes(
        donacion,
        "LABORATORIO INMUNOSEROLOGIA"
    )

    etapa = Etapa.objects.get(
        nombre="LABORATORIO INMUNOSEROLOGIA"
    )

    donacion.etapa_fk = etapa
    donacion.save(
        update_fields=['etapa_fk']
    )

    return etapas

def guardar_tamizaje_serologico(donacion):
    etapas = completar_etapa_y_habilitar_siguientes(
        donacion,
        "TAMIZAJE SEROLOGICO"
    )

    etapa = Etapa.objects.get(
        nombre="TAMIZAJE SEROLOGICO"
    )

    donacion.etapa_fk = etapa
    donacion.save(
        update_fields=['etapa_fk']
    )

    return etapas

def guardar_fraccionamiento(donacion):
    etapas = completar_etapa_y_habilitar_siguientes(
        donacion,
        "FRACCIONAMIENTO"
    )

    etapa = Etapa.objects.get(
        nombre="FRACCIONAMIENTO"
    )

    donacion.etapa_fk = etapa
    donacion.save(
        update_fields=['etapa_fk']
    )

    return etapas

def _avanzar_etapa_si_habilitada(donacion, nombre_etapa):
    from procesos.models import DonacionEtapaControl
    ctrl = DonacionEtapaControl.objects.filter(
        donacion_fk=donacion, etapa_fk__nombre=nombre_etapa
    ).first()
    if not ctrl or ctrl.estado != "HABILITADA":
        return
    completar_etapa_y_habilitar_siguientes(donacion, nombre_etapa)
    etapa = Etapa.objects.filter(nombre=nombre_etapa).first()
    if etapa:
        donacion.etapa_fk = etapa
        donacion.save(update_fields=['etapa_fk'])


def guardar_almacenamiento(donacion):
    _avanzar_etapa_si_habilitada(donacion, "ALMACENAMIENTO")


def guardar_fraccionamiento_pediatrico(donacion):
    _avanzar_etapa_si_habilitada(donacion, "FRACCIONAMIENTO PEDIATRICO")


def guardar_fraccionamiento_lavado(donacion):
    _avanzar_etapa_si_habilitada(donacion, "FRACCIONAMIENTO LAVADO")


def guardar_fraccionamiento_str(donacion):
    _avanzar_etapa_si_habilitada(donacion, "FRACCIONAMIENTO STR")


def guardar_distribucion(donacion):
    _avanzar_etapa_si_habilitada(donacion, "DISTRIBUCION")


def guardar_entrega_paciente(donacion):
    _avanzar_etapa_si_habilitada(donacion, "ENTREGA A PACIENTE")


def guardar_finalizado(donacion):
    completar_etapa_y_habilitar_siguientes(
        donacion,
        "FINALIZADO"
    )

    etapa = Etapa.objects.get(
        nombre="FINALIZADO"
    )

    estado = EstadoDonacion.objects.get(
        nombre="FINALIZADA"
    )

    donacion.etapa_fk = etapa
    donacion.estado_donacion_fk = estado

    donacion.save(
        update_fields=[
            'etapa_fk',
            'estado_donacion_fk'
        ]
    )

    return donacion

def validar_puede_registrar_etapa(
    donacion,
    nombre_etapa
):
    from django.core.exceptions import ValidationError
    from procesos.models import DonacionEtapaControl

    control = DonacionEtapaControl.objects.filter(
        donacion_fk=donacion,
        etapa_fk__nombre=nombre_etapa
    ).first()

    if not control:
        raise ValidationError(
            f"La etapa {nombre_etapa} no existe para esta donación."
        )

    if control.estado != "HABILITADA":
        raise ValidationError(
            f"La etapa {nombre_etapa} no está habilitada. Estado actual: {control.estado}."
        )

    return True

def validar_modelo_por_etapa(
    donacion,
    nombre_etapa
):
    validar_puede_registrar_etapa(
        donacion,
        nombre_etapa
    )


def validar_extraccion_por_serologia_previa(donacion):
    """
    Regla de negocio para donaciones con extraccion_previa_serologia=True:
    Extracción no puede registrarse hasta que exista un resultado de
    Laboratorio de Inmunoserología, y solo si ese resultado es negativo
    (ninguna patología con resultado_final=True).

    No aplica ninguna restricción cuando extraccion_previa_serologia=False;
    en ese caso devuelve None y el flujo normal sigue intacto.

    Si la extracción está permitida y corresponde a una donación con
    pre-serología, devuelve un mensaje informativo para mostrar al usuario.
    Si está bloqueada, lanza ValidationError con el mensaje correspondiente.
    """
    from django.core.exceptions import ValidationError

    if not donacion.extraccion_previa_serologia:
        return None

    from laboratorio.models import LaboratorioInmunoserologia
    from laboratorio.services.laboratorio_service import evaluar_resultados_negativos

    laboratorio = LaboratorioInmunoserologia.objects.filter(
        donacion_fk=donacion
    ).order_by("-id").first()

    if not laboratorio:
        raise ValidationError(
            "La donación tiene pre-serología activada. Debe esperar "
            "resultados de Laboratorio de Inmunoserología antes de "
            "registrar Extracción."
        )

    if not evaluar_resultados_negativos(laboratorio):
        raise ValidationError(
            "No se puede registrar Extracción. La donación fue rechazada "
            "por resultado positivo en Laboratorio de Inmunoserología."
        )

    return "Resultado negativo de Inmunoserología. Donación aceptada para Extracción."


def sincronizar_control_extraccion_por_serologia(donacion):
    """
    Mantiene coherente el DonacionEtapaControl de EXTRACCION para donaciones
    con extraccion_previa_serologia=True, según el resultado vigente de
    Laboratorio de Inmunoserología:
        - Sin registro de Inmunoserología, o con alguna patología positiva:
          EXTRACCION queda BLOQUEADA.
        - Con registro de Inmunoserología y todos los resultados negativos:
          EXTRACCION queda HABILITADA.

    Se debe llamar tanto al completar TAMIZAJE CLINICO (que habilita
    EXTRACCION de forma genérica vía FlujoEtapa) como al crear/editar
    Laboratorio de Inmunoserología (porque el resultado puede cambiar).

    No hace nada si extraccion_previa_serologia=False (flujo normal intacto),
    si EXTRACCION todavía no fue habilitada (Tamizaje Clínico no registrado),
    ni si EXTRACCION ya quedó COMPLETADA o RECHAZADA.
    """
    from procesos.models import DonacionEtapaControl

    if not donacion.extraccion_previa_serologia:
        return None

    control = DonacionEtapaControl.objects.filter(
        donacion_fk=donacion,
        etapa_fk__nombre="EXTRACCION"
    ).first()

    if not control or control.estado in ("COMPLETADA", "RECHAZADA"):
        return control

    from laboratorio.models import LaboratorioInmunoserologia
    from laboratorio.services.laboratorio_service import evaluar_resultados_negativos

    laboratorio = LaboratorioInmunoserologia.objects.filter(
        donacion_fk=donacion
    ).order_by("-id").first()

    if not laboratorio or not evaluar_resultados_negativos(laboratorio):
        nuevo_estado = "BLOQUEADA"
    else:
        nuevo_estado = "HABILITADA"

    if control.estado != nuevo_estado:
        control.estado = nuevo_estado
        control.save(update_fields=["estado"])

    return control


def revertir_rechazo_y_aceptar_etapa(donacion, nombre_etapa, motivo_anulacion):
    """
    Revierte el rechazo activo (si existe) que dejó `nombre_etapa` en estado
    RECHAZADA, y deja esa etapa como aceptada (COMPLETADA), habilitando las
    etapas siguientes según FlujoEtapa.

    No borra el RechazoDonante original: lo marca anulado (vía
    AnulacionRechazoDonante) para conservar el histórico. Solo reactiva al
    donante (vuelve a ACTIVO) si no queda ningún otro RechazoDonante activo
    que justifique mantenerlo bloqueado/inactivo, y solo regresa la donación
    a EN PROCESO si su estado actual es RECHAZADA TEMPORAL/PERMANENTE y la
    causa era este mismo rechazo.

    Es un primitivo reutilizable de "deshacer rechazo" pensado para casos
    donde un resultado de laboratorio se corrige de positivo a negativo
    después de haber rechazado la donación por ese motivo (p. ej. Tamizaje
    Serológico revisando Laboratorio de Inmunoserología).
    """
    from procesos.models import DonacionEtapaControl
    from rechazos.models import RechazoDonante, AnulacionRechazoDonante

    control = DonacionEtapaControl.objects.filter(
        donacion_fk=donacion,
        etapa_fk__nombre=nombre_etapa
    ).first()

    if not control:
        raise ValueError(
            f"La etapa {nombre_etapa} no existe para esta donación."
        )

    rechazo_activo = RechazoDonante.objects.filter(
        donacion_fk=donacion,
        posible_rechazo_fk__etapa_fk__nombre=nombre_etapa,
        anulado=False
    ).order_by("-id").first()

    if rechazo_activo:
        AnulacionRechazoDonante.objects.create(
            rechazo_fk=rechazo_activo,
            motivo_anulacion=motivo_anulacion
        )

        donante = rechazo_activo.donante_fk

        otros_rechazos_activos = RechazoDonante.objects.filter(
            donante_fk=donante,
            anulado=False
        ).exclude(pk=rechazo_activo.pk).exists()

        if not otros_rechazos_activos:
            cambiar_estado_donante(donante, "ACTIVO")

        if (
            donacion.estado_donacion_fk
            and donacion.estado_donacion_fk.nombre in (
                "RECHAZADA TEMPORAL", "RECHAZADA PERMANENTE"
            )
        ):
            estado_en_proceso = EstadoDonacion.objects.get(nombre="EN PROCESO")
            donacion.estado_donacion_fk = estado_en_proceso
            donacion.save(update_fields=["estado_donacion_fk"])

    if control.estado == "RECHAZADA":
        completar_etapa_control(donacion, nombre_etapa)

    etapas = habilitar_etapas_siguientes(donacion, nombre_etapa)

    return etapas


def evaluar_y_aplicar_resultado_tamizaje_serologico(donacion):
    """
    Punto central de decisión para Tamizaje Serológico: lee los resultados
    VIGENTES de LaboratorioInmunoserologiaDetalle para la donación (sin
    copiarlos ni duplicarlos) y aplica la consecuencia correspondiente sobre
    DonacionEtapaControl, Donacion y Donante. Es reversible: puede llamarse
    tanto al crear como al editar Tamizaje Serológico, y reacciona según el
    estado actual de la etapa y de los resultados:

      - Primera vez, resultados negativos -> acepta (guardar_tamizaje_serologico).
      - Primera vez, algún resultado positivo -> NO rechaza automáticamente;
        devuelve "requiere_rechazo_manual" para que la vista muestre el botón
        "Rechazo" (igual que en las demás etapas), que envía al flujo
        genérico de rechazos (rechazos:rechazo_donante_crear). Ese flujo ya
        crea el RechazoDonante y deja la etapa en RECHAZADA.
      - Ya estaba RECHAZADA (por ese flujo genérico) y ahora todo es negativo
        -> revierte el rechazo y acepta (revertir_rechazo_y_aceptar_etapa).
      - Ya estaba aceptada/rechazada y el resultado no cambió -> no hace nada.

    Devuelve un dict con "accion" (string) describiendo lo que se hizo, para
    que la vista pueda mostrar el mensaje adecuado. "accion" puede ser:
    "aceptado", "revertido_aceptado", "ya_rechazado", "sin_cambios",
    "requiere_rechazo_manual".
    """
    from procesos.models import DonacionEtapaControl
    from laboratorio.models import LaboratorioInmunoserologia
    from laboratorio.services.laboratorio_service import evaluar_resultados_negativos
    from rechazos.models import RechazoDonante

    nombre_etapa = "TAMIZAJE SEROLOGICO"

    laboratorio = LaboratorioInmunoserologia.objects.filter(
        donacion_fk=donacion
    ).order_by("-id").first()

    if not laboratorio:
        raise ValueError(
            "No existe un registro de Laboratorio de Inmunoserología para "
            "esta donación. Debe registrarlo antes de continuar con "
            "Tamizaje Serológico."
        )

    todos_negativos = evaluar_resultados_negativos(laboratorio)

    control = DonacionEtapaControl.objects.filter(
        donacion_fk=donacion,
        etapa_fk__nombre=nombre_etapa
    ).first()

    if not control:
        raise ValueError(
            f"La etapa {nombre_etapa} no está habilitada para esta donación."
        )

    rechazo_activo = RechazoDonante.objects.filter(
        donacion_fk=donacion,
        posible_rechazo_fk__etapa_fk__nombre=nombre_etapa,
        anulado=False
    ).order_by("-id").first()

    resultado = {
        "laboratorio": laboratorio,
        "todos_negativos": todos_negativos,
        "accion": None,
    }

    if todos_negativos:
        if control.estado == "RECHAZADA" or rechazo_activo:
            revertir_rechazo_y_aceptar_etapa(
                donacion,
                nombre_etapa,
                motivo_anulacion=(
                    "Resultados de Laboratorio de Inmunoserología "
                    "corregidos a negativo en Tamizaje Serológico."
                )
            )
            resultado["accion"] = "revertido_aceptado"

        elif control.estado == "HABILITADA":
            guardar_tamizaje_serologico(donacion)
            resultado["accion"] = "aceptado"

        else:
            resultado["accion"] = "sin_cambios"

    else:
        if rechazo_activo:
            resultado["accion"] = "ya_rechazado"
            resultado["rechazo"] = rechazo_activo
        else:
            resultado["accion"] = "requiere_rechazo_manual"

    return resultado


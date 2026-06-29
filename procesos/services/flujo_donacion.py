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

    for flujo in flujos:
        nombre_destino = flujo.etapa_destino_fk.nombre

        # Regla especial:
        # Si requiere serología previa, después de Tamizaje Pre-Laboratorial
        # solo se habilita Laboratorio Inmunoserología.
        if (
            donacion.extraccion_previa_serologia
            and nombre_etapa_origen == "TAMIZAJE PRE-LABORATORIAL"
            and nombre_destino != "LABORATORIO INMUNOSEROLOGIA"
        ):
            continue

        control = habilitar_etapa_control(
            donacion,
            nombre_destino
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

def guardar_almacenamiento(donacion):
    etapas = completar_etapa_y_habilitar_siguientes(
        donacion,
        "ALMACENAMIENTO"
    )

    etapa = Etapa.objects.get(
        nombre="ALMACENAMIENTO"
    )

    donacion.etapa_fk = etapa
    donacion.save(
        update_fields=['etapa_fk']
    )

    return etapas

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


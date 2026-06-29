from datetime import timedelta

from django.db import transaction
from django.utils import timezone

from rechazos.models import PosibleRechazo, RechazoDonante
from procesos.models import DonacionEtapaControl

from rechazos.models import PosibleRechazo
from procesos.models import DonacionEtapaControl
from procesos.services.flujo_donacion import rechazar_donacion


def buscar_estado_por_nombre(campo_fk, nombres):
    modelo = campo_fk.remote_field.model

    for nombre in nombres:
        obj = modelo.objects.filter(nombre__iexact=nombre).first()
        if obj:
            return obj

    return None

@transaction.atomic
def rechazar_donacion_desde_etapa(
    donacion,
    posible_rechazo_id,
    observacion="",
    caracteristica_personalizada="",
    fecha_retorno_manual=None
):
    posible_rechazo = PosibleRechazo.objects.select_related(
        "etapa_fk",
        "nivel_rechazo_fk",
        "clase_rechazo_fk"
    ).get(id=posible_rechazo_id)

    rechazo = rechazar_donacion(
        donacion=donacion,
        posible_rechazo=posible_rechazo,
        observacion=observacion,
        caracteristica_personalizada=caracteristica_personalizada,
        fecha_retorno_manual=fecha_retorno_manual
    )

    DonacionEtapaControl.objects.filter(
        donacion_fk=donacion,
        etapa_fk=posible_rechazo.etapa_fk
    ).update(
        estado="RECHAZADA",
        fecha_completado=timezone.now()
    )

    DonacionEtapaControl.objects.filter(
        donacion_fk=donacion,
        estado="HABILITADA"
    ).exclude(
        etapa_fk=posible_rechazo.etapa_fk
    ).update(
        estado="BLOQUEADA"
    )

    return {
        "donacion": donacion,
        "donante": donacion.donante_fk,
        "posible_rechazo": posible_rechazo,
        "fecha_retorno": rechazo.fecha_retorno,
        "rechazo": rechazo
    }
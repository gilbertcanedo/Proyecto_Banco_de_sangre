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
    donacion = codigo_barra_padre.donacion_fk

    validar_modelo_por_etapa(
        donacion,
        "FRACCIONAMIENTO"
    )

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

from django.db.models import Max
from django.db import transaction

from produccion.models import CodigoBarraPadre, ConfiguracionCodigoBarraPadre


def generar_codigo_barra_padre_automatico():
    with transaction.atomic():

        configuracion = ConfiguracionCodigoBarraPadre.objects.filter(
            activo=True
        ).order_by("-id").first()

        if configuracion:
            numero_inicial = configuracion.numero_inicial
            cantidad_digitos = configuracion.cantidad_digitos
        else:
            numero_inicial = 1
            cantidad_digitos = 15

        ultimo_codigo = CodigoBarraPadre.objects.exclude(
            codigo__isnull=True
        ).exclude(
            codigo=""
        ).filter(
            codigo__regex=rf"^\d{{{cantidad_digitos}}}$"
        ).aggregate(
            max_codigo=Max("codigo")
        )["max_codigo"]

        if ultimo_codigo:
            siguiente_numero = int(ultimo_codigo) + 1
        else:
            siguiente_numero = numero_inicial

        while True:
            codigo = str(siguiente_numero).zfill(cantidad_digitos)

            if len(codigo) > cantidad_digitos:
                raise ValueError(
                    f"El código generado supera los {cantidad_digitos} dígitos configurados."
                )

            if not CodigoBarraPadre.objects.filter(codigo=codigo).exists():
                return codigo

            siguiente_numero += 1
from django.db import transaction
from django.db.models import Max

from donantes.models import Donante, ConfiguracionCodigoDonante


def generar_codigo_donante():
    """
    Genera código numérico único.
    El inicio y cantidad de dígitos se configuran desde Admin.
    Ejemplo:
    numero_inicial=300000, cantidad_digitos=6 -> 300000
    numero_inicial=2000000, cantidad_digitos=7 -> 2000000
    """

    with transaction.atomic():

        configuracion = ConfiguracionCodigoDonante.objects.filter(
            activo=True
        ).order_by(
            "-id"
        ).first()

        if configuracion:
            numero_inicial = configuracion.numero_inicial
            cantidad_digitos = configuracion.cantidad_digitos
        else:
            numero_inicial = 1
            cantidad_digitos = 6

        codigos_validos = Donante.objects.exclude(
            codigo_donante__isnull=True
        ).exclude(
            codigo_donante=""
        ).filter(
            codigo_donante__regex=rf"^\d{{{cantidad_digitos}}}$"
        )

        ultimo_codigo = codigos_validos.aggregate(
            max_codigo=Max("codigo_donante")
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

            if not Donante.objects.filter(codigo_donante=codigo).exists():
                return codigo

            siguiente_numero += 1
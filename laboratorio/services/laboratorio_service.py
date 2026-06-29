from django.utils import timezone

from procesos.models import TamizajePreLaboratorio
from laboratorio.models import RectificarGrupoSanguineo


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

    return rectificacion
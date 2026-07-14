"""
Servicio centralizado de lógica de almacenamiento físico.

Reglas oficiales:
  - Una posición está LIBRE cuando NO existe almacenamiento activo
    (fecha_liberacion IS NULL). El flag TipoPosicion.ocupada es DERIVADO
    y debe siempre reflejar esa realidad — nunca usarlo como única fuente.
  - Una posición está OCUPADA cuando existe almacenamiento activo.
  - Es imposible que dos unidades ocupen simultáneamente la misma posición.
  - Es imposible que ocupada=True sin almacenamiento activo (ni viceversa).

Toda la lógica de Almacenamiento, TipoPosicion y sincronización debe
pasar por este módulo. No duplicar en services de otras apps.
"""
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Exists, OuterRef
from django.utils import timezone

from inventario.models import TipoPosicion, Almacenamiento


# ── Mapa de campos FK ─────────────────────────────────────────────────────────

_CAMPO_FK = {
    "bolsa_hija":  "bolsa_hija_fk",
    "pediatrico":  "inventario_pediatrico_fk",
    "lavado":      "inventario_lavado_fk",
    "str":         "inventario_str_fk",
}


def _campo_fk(tipo: str) -> str:
    campo = _CAMPO_FK.get(tipo)
    if not campo:
        raise ValueError(f"Tipo de hemocomponente desconocido: '{tipo}'. "
                         f"Valores válidos: {list(_CAMPO_FK)}")
    return campo


# ── Consulta ──────────────────────────────────────────────────────────────────

def obtener_almacenamiento_activo(objeto, tipo: str):
    """
    Devuelve el Almacenamiento activo (fecha_liberacion IS NULL) de la unidad,
    o None si no existe ninguno.
    Fuente de verdad: la tabla Almacenamiento, no el flag TipoPosicion.ocupada.
    """
    campo = _campo_fk(tipo)
    return (
        Almacenamiento.objects
        .filter(**{campo: objeto, "fecha_liberacion__isnull": True})
        .select_related(
            "tipo_posicion_fk",
            "tipo_posicion_fk__equipo_almacenamiento_fk",
        )
        .first()
    )


# ── Validaciones ──────────────────────────────────────────────────────────────

def validar_posicion_libre(posicion):
    """
    Verifica que la posición no tenga almacenamiento activo.

    FUENTE DE VERDAD: la tabla Almacenamiento (fecha_liberacion IS NULL).
    NO usa el flag TipoPosicion.ocupada porque puede estar desincronizado.
    Si la posición tiene almacenamiento activo, lanza ValidationError.
    """
    activo = Almacenamiento.objects.filter(
        tipo_posicion_fk=posicion,
        fecha_liberacion__isnull=True,
    ).exists()

    if activo:
        raise ValidationError(
            f"La posición {posicion} ya está ocupada (tiene almacenamiento activo)."
        )


def validar_unidad_sin_almacenamiento_activo(objeto, tipo: str, codigo_display: str = ""):
    """
    Verifica que la unidad no tenga ya un almacenamiento activo.
    Lanza ValidationError si ya está almacenada en alguna posición.
    """
    campo = _campo_fk(tipo)
    activo = Almacenamiento.objects.filter(
        **{campo: objeto, "fecha_liberacion__isnull": True}
    ).exists()

    if activo:
        label = codigo_display or str(objeto)
        raise ValidationError(
            f"La unidad '{label}' ya tiene almacenamiento activo. "
            "Libérela primero antes de asignar una nueva posición."
        )


# ── Crear almacenamiento ──────────────────────────────────────────────────────

@transaction.atomic
def crear_almacenamiento(objeto, tipo: str, posicion):
    """
    Crea un Almacenamiento activo para la unidad en la posición dada.

    Valida:
      1. La posición no tiene otro almacenamiento activo.
      2. La unidad no tiene ya un almacenamiento activo.

    Usa select_for_update() para evitar race conditions.
    Retorna el Almacenamiento creado.
    """
    posicion_locked = TipoPosicion.objects.select_for_update().get(pk=posicion.pk)

    validar_posicion_libre(posicion_locked)
    validar_unidad_sin_almacenamiento_activo(objeto, tipo)

    campo = _campo_fk(tipo)
    almacenamiento = Almacenamiento.objects.create(
        tipo_posicion_fk=posicion_locked,
        **{campo: objeto},
    )

    # Verificar que Almacenamiento.save() actualizó el flag correctamente.
    # Si no (estado inconsistente previo), forzar sincronización.
    posicion_locked.refresh_from_db()
    if not posicion_locked.ocupada:
        TipoPosicion.objects.filter(pk=posicion_locked.pk).update(ocupada=True)

    return almacenamiento


# ── Liberar almacenamiento ────────────────────────────────────────────────────

def liberar_almacenamiento(objeto, tipo: str):
    """
    Libera el almacenamiento activo de la unidad.

    - Establece fecha_liberacion = hoy.
    - Almacenamiento.save() marca TipoPosicion.ocupada = False.
    - Devuelve el Almacenamiento liberado, o None si no existía.
    """
    campo = _campo_fk(tipo)
    almacenamiento = Almacenamiento.objects.filter(
        **{campo: objeto, "fecha_liberacion__isnull": True}
    ).first()

    if almacenamiento:
        almacenamiento.fecha_liberacion = timezone.localdate()
        almacenamiento.save()

    return almacenamiento


# ── Sincronización (reparación de inconsistencias) ────────────────────────────

def sincronizar_posicion(posicion):
    """
    Corrige el flag TipoPosicion.ocupada para que refleje la realidad.
    Devuelve (estado_anterior: bool, estado_nuevo: bool).
    """
    estado_anterior = posicion.ocupada

    tiene_activo = Almacenamiento.objects.filter(
        tipo_posicion_fk=posicion,
        fecha_liberacion__isnull=True,
    ).exists()

    if estado_anterior != tiene_activo:
        TipoPosicion.objects.filter(pk=posicion.pk).update(ocupada=tiene_activo)

    return estado_anterior, tiene_activo


def sincronizar_todas_posiciones():
    """
    Sincroniza el flag ocupada de TODAS las posiciones según el almacenamiento real.
    Debe ejecutarse cuando se sospeche inconsistencia en datos históricos.
    Devuelve (corregidas_a_libre, corregidas_a_ocupado).
    """
    # Posiciones que dicen OCUPADO pero no tienen almacenamiento activo
    liberadas = TipoPosicion.objects.filter(ocupada=True).exclude(
        Exists(
            Almacenamiento.objects.filter(
                tipo_posicion_fk=OuterRef("pk"),
                fecha_liberacion__isnull=True,
            )
        )
    ).update(ocupada=False)

    # Posiciones que dicen LIBRE pero tienen almacenamiento activo
    ocupadas = TipoPosicion.objects.filter(ocupada=False).filter(
        Exists(
            Almacenamiento.objects.filter(
                tipo_posicion_fk=OuterRef("pk"),
                fecha_liberacion__isnull=True,
            )
        )
    ).update(ocupada=True)

    return liberadas, ocupadas


def obtener_posiciones_libres(equipo_id):
    """
    Devuelve QuerySet de TipoPosicion libres para un equipo,
    evaluando el almacenamiento real (no solo el flag ocupada).
    """
    return (
        TipoPosicion.objects
        .filter(equipo_almacenamiento_fk_id=equipo_id)
        .exclude(
            Exists(
                Almacenamiento.objects.filter(
                    tipo_posicion_fk=OuterRef("pk"),
                    fecha_liberacion__isnull=True,
                )
            )
        )
        .order_by("fila", "columna")
    )

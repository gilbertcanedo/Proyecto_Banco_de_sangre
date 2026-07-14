"""
Servicio PNS: Tamizaje Clinico Intramural / Extramural.

Cuenta donaciones (= personas que asistieron al banco) por tipo_donacion,
grupo_edad y sexo. La distincion intramural/extramural se determina
automaticamente por el nombre del centro:
  - Contiene 'BANCO' → Intramural (Banco de Sangre sede fija)
  - Resto           → Extramural (Unidad Movil, colectas externas, etc.)
Si el centro ya tiene es_intramural marcado en BD, ese valor tiene prioridad.
"""
from collections import defaultdict

from .calculo_base import (
    meses_en_rango, mes_key, build_meses_meta,
    calcular_edad_en_donacion, grupo_edad,
    GRUPOS_EDAD, TIPOS_DONACION_PNS,
)
from .mapeo_pns import mapear_tipo_donacion


def _es_intramural(descripcion, flag):
    """
    Determina si el centro es intramural.
    Solo flag=True es override explícito; si es False (valor por defecto de la BD)
    o None, se detecta automáticamente por nombre ('banco' en descripcion).
    """
    if flag is True:
        return True
    return 'banco' in (descripcion or '').lower()


def calcular(fecha_inicio, fecha_fin, intramural=True):
    advertencias = []
    meses = meses_en_rango(fecha_inicio, fecha_fin)
    if not meses:
        return _vacio(intramural, advertencias)

    mes_keys_set = {mes_key(a, m) for a, m, _ in meses}
    meses_meta = build_meses_meta(meses)
    titulo = 'Tamizaje Clinico Intramural' if intramural else 'Tamizaje Clinico Extramural'

    from procesos.models import Donacion, DonacionEtapaControl

    qs = (
        Donacion.objects
        .filter(fecha__gte=fecha_inicio, fecha__lte=fecha_fin)
        .values(
            'fecha',
            'donante_fk__fecha',
            'donante_fk__sexo',
            'tipo_donacion_fk__caracteristica',
            'centro_donacion_fk__descripcion',
            'centro_donacion_fk__es_intramural',
            'id',
        )
    )

    diferidos_ids = set(
        DonacionEtapaControl.objects
        .filter(
            donacion_fk__fecha__gte=fecha_inicio,
            donacion_fk__fecha__lte=fecha_fin,
            etapa_fk__nombre='TAMIZAJE CLINICO',
            estado='RECHAZADA',
        )
        .values_list('donacion_fk_id', flat=True)
    )

    data = defaultdict(
        lambda: defaultdict(
            lambda: defaultdict(
                lambda: defaultdict(
                    lambda: defaultdict(int)
                )
            )
        )
    )

    for row in qs:
        fecha_don = row['fecha']
        if fecha_don is None:
            continue
        mk = mes_key(fecha_don.year, fecha_don.month)
        if mk not in mes_keys_set:
            continue

        # Clasificar intramural/extramural
        desc = row['centro_donacion_fk__descripcion']
        flag = row['centro_donacion_fk__es_intramural']
        if _es_intramural(desc, flag) != intramural:
            continue

        fecha_nac = row['donante_fk__fecha']
        sexo = row['donante_fk__sexo'] or 'M'
        tipo_carac = row['tipo_donacion_fk__caracteristica']
        donacion_id = row['id']

        edad = calcular_edad_en_donacion(fecha_don, fecha_nac)
        gedad = grupo_edad(edad)
        tipo_pns = mapear_tipo_donacion(tipo_carac, advertencias)

        data[mk][tipo_pns][gedad][sexo]['asistentes'] += 1
        if donacion_id in diferidos_ids:
            data[mk][tipo_pns][gedad][sexo]['diferidos'] += 1

    filas = []
    for tipo in TIPOS_DONACION_PNS:
        for gedad in GRUPOS_EDAD:
            valores = {}
            for mk in mes_keys_set:
                td = data[mk][tipo][gedad]
                valores[mk] = {
                    'asist_M':     td['M']['asistentes'],
                    'asist_F':     td['F']['asistentes'],
                    'asist_total': td['M']['asistentes'] + td['F']['asistentes'],
                    'difer_M':     td['M']['diferidos'],
                    'difer_F':     td['F']['diferidos'],
                    'difer_total': td['M']['diferidos'] + td['F']['diferidos'],
                }
            filas.append({
                'etiqueta':     f"{tipo} | {gedad}",
                'tipo_donacion': tipo,
                'grupo_edad':   gedad,
                'valores':      valores,
            })

    return {
        'titulo':         titulo,
        'tipo':           'tamizaje_clinico',
        'intramural':     intramural,
        'meses':          meses_meta,
        'tipos_donacion': TIPOS_DONACION_PNS,
        'grupos_edad':    GRUPOS_EDAD,
        'filas':          filas,
        'advertencias':   advertencias,
    }


def _vacio(intramural, advertencias):
    titulo = 'Tamizaje Clinico Intramural' if intramural else 'Tamizaje Clinico Extramural'
    return {
        'titulo': titulo, 'tipo': 'tamizaje_clinico', 'intramural': intramural,
        'meses': [], 'tipos_donacion': TIPOS_DONACION_PNS, 'grupos_edad': GRUPOS_EDAD,
        'filas': [], 'advertencias': advertencias,
    }

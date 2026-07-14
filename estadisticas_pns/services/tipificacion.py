"""
Servicio PNS: Tipificacion de donantes por grupo sanguineo, edad, sexo.
Fuente: LaboratorioInmunohematologia (grupo confirmado en lab).
"""
from collections import defaultdict

from .calculo_base import (
    meses_en_rango, mes_key, build_meses_meta,
    calcular_edad_en_donacion, grupo_edad,
    GRUPOS_EDAD, GRUPOS_SANGUINEOS_PNS,
)
from .mapeo_pns import mapear_grupo_sanguineo


def calcular(fecha_inicio, fecha_fin):
    advertencias = []
    meses = meses_en_rango(fecha_inicio, fecha_fin)
    if not meses:
        return _vacio(advertencias)

    mes_keys_set = {mes_key(a, m) for a, m, _ in meses}
    meses_meta = build_meses_meta(meses)

    from laboratorio.models import LaboratorioInmunohematologia

    qs = (
        LaboratorioInmunohematologia.objects
        .filter(
            donacion_fk__fecha__gte=fecha_inicio,
            donacion_fk__fecha__lte=fecha_fin,
            grupo_sanguineo_fk__isnull=False,
        )
        .values(
            'donacion_fk__fecha',
            'donacion_fk__donante_fk__fecha',
            'donacion_fk__donante_fk__sexo',
            'grupo_sanguineo_fk__id_grupo_abo__nombre',
            'grupo_sanguineo_fk__id_factor_rh__simbolo',
        )
    )

    # data[mk][grupo_edad][gs][sexo] = count
    data = defaultdict(lambda: defaultdict(lambda: defaultdict(lambda: defaultdict(int))))

    for row in qs:
        fecha_don = row['donacion_fk__fecha']
        fecha_nac = row['donacion_fk__donante_fk__fecha']
        sexo = row['donacion_fk__donante_fk__sexo'] or 'M'

        if fecha_don is None:
            continue
        mk = mes_key(fecha_don.year, fecha_don.month)
        if mk not in mes_keys_set:
            continue

        edad = calcular_edad_en_donacion(fecha_don, fecha_nac)
        gedad = grupo_edad(edad)

        gs = mapear_grupo_sanguineo(
            row['grupo_sanguineo_fk__id_grupo_abo__nombre'],
            row['grupo_sanguineo_fk__id_factor_rh__simbolo'],
        )
        if gs is None:
            advertencias.append(
                f"Grupo sanguineo no mapeado: "
                f"{row['grupo_sanguineo_fk__id_grupo_abo__nombre']}"
                f"{row['grupo_sanguineo_fk__id_factor_rh__simbolo']}"
            )
            gs = 'Otro'

        data[mk][gedad][gs][sexo] += 1

    # Build filas: one per grupo_edad
    filas = []
    for gedad in GRUPOS_EDAD:
        valores = {}
        for mk in mes_keys_set:
            gs_data = data[mk][gedad]
            gs_vals = {}
            for gs in GRUPOS_SANGUINEOS_PNS:
                gs_vals[gs] = {
                    'M': gs_data[gs].get('M', 0),
                    'F': gs_data[gs].get('F', 0),
                    'total': gs_data[gs].get('M', 0) + gs_data[gs].get('F', 0),
                }
            total_M = sum(gs_vals[gs]['M'] for gs in GRUPOS_SANGUINEOS_PNS)
            total_F = sum(gs_vals[gs]['F'] for gs in GRUPOS_SANGUINEOS_PNS)
            gs_vals['TOTAL'] = {'M': total_M, 'F': total_F, 'total': total_M + total_F}
            valores[mk] = gs_vals
        filas.append({'etiqueta': gedad, 'valores': valores})

    return {
        'titulo': 'Tipificacion de Donantes',
        'tipo': 'tipificacion',
        'meses': meses_meta,
        'grupos_sanguineos': GRUPOS_SANGUINEOS_PNS + ['TOTAL'],
        'grupos_edad': GRUPOS_EDAD,
        'filas': filas,
        'advertencias': advertencias,
    }


def _vacio(advertencias):
    return {
        'titulo': 'Tipificacion de Donantes',
        'tipo': 'tipificacion',
        'meses': [],
        'grupos_sanguineos': GRUPOS_SANGUINEOS_PNS + ['TOTAL'],
        'grupos_edad': GRUPOS_EDAD,
        'filas': [],
        'advertencias': advertencias,
    }

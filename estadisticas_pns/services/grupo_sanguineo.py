"""
Servicio PNS: Grupo Sanguineo por hemocomponente.
"""
from django.db.models import Count

from .calculo_base import (
    meses_en_rango, mes_key, build_meses_meta,
    HEMO_CODIGOS, HEMO_PED_CODIGOS, GRUPOS_SANGUINEOS_PNS,
)
from .mapeo_pns import mapear_grupo_sanguineo

HEMO_ALL = HEMO_CODIGOS + HEMO_PED_CODIGOS + ['TOTAL']


def calcular(fecha_inicio, fecha_fin):
    advertencias = []
    meses = meses_en_rango(fecha_inicio, fecha_fin)
    if not meses:
        return _vacio(advertencias)

    mes_keys_set = {mes_key(a, m) for a, m, _ in meses}
    meses_meta = build_meses_meta(meses)

    # data[mes_key][hemo][grupo] = count
    data = {}

    def _asegurar(mk, hemo, grupo):
        data.setdefault(mk, {}).setdefault(hemo, {}).setdefault(grupo, 0)

    # BolsaHija
    from produccion.models import BolsaHija
    qs = (
        BolsaHija.objects
        .filter(
            fecha_fraccionamiento__gte=fecha_inicio,
            fecha_fraccionamiento__lte=fecha_fin,
        )
        .values(
            'tipo_hemocomponente_fk__codigo',
            'id_grupo_sanguineo__id_grupo_abo__nombre',
            'id_grupo_sanguineo__id_factor_rh__simbolo',
            'fecha_fraccionamiento__year',
            'fecha_fraccionamiento__month',
        )
        .annotate(total=Count('id'))
    )
    for row in qs:
        mk = mes_key(row['fecha_fraccionamiento__year'], row['fecha_fraccionamiento__month'])
        if mk not in mes_keys_set:
            continue
        hemo = (row['tipo_hemocomponente_fk__codigo'] or 'N/A').upper()
        gs = mapear_grupo_sanguineo(
            row['id_grupo_sanguineo__id_grupo_abo__nombre'],
            row['id_grupo_sanguineo__id_factor_rh__simbolo'],
        )
        if gs is None:
            advertencias.append(
                f"Grupo sanguineo no mapeado: "
                f"{row['id_grupo_sanguineo__id_grupo_abo__nombre']}"
                f"{row['id_grupo_sanguineo__id_factor_rh__simbolo']}"
            )
            gs = 'Otro'
        _asegurar(mk, hemo, gs)
        data[mk][hemo][gs] += row['total']
        _asegurar(mk, 'TOTAL', gs)
        data[mk]['TOTAL'][gs] += row['total']

    # Procesamiento types (PED suffix)
    from django.apps import apps
    for app_model, fecha_campo in [
        ('procesamiento.InventarioPediatrico', 'fecha_fraccionamiento'),
        ('procesamiento.InventarioLavado', 'fecha_lavado'),
        ('procesamiento.InventarioStr', 'fecha_reconstitucion'),
    ]:
        Model = apps.get_model(app_model)
        qs_p = (
            Model.objects
            .filter(**{
                f'{fecha_campo}__gte': fecha_inicio,
                f'{fecha_campo}__lte': fecha_fin,
            })
            .values(
                'tipo_hemocomponente__codigo',
                'id_grupo_sanguineo__id_grupo_abo__nombre',
                'id_grupo_sanguineo__id_factor_rh__simbolo',
                f'{fecha_campo}__year',
                f'{fecha_campo}__month',
            )
            .annotate(total=Count('id'))
        )
        for row in qs_p:
            mk = mes_key(row[f'{fecha_campo}__year'], row[f'{fecha_campo}__month'])
            if mk not in mes_keys_set:
                continue
            hemo = ((row['tipo_hemocomponente__codigo'] or 'N/A').upper()) + ' PED'
            gs = mapear_grupo_sanguineo(
                row['id_grupo_sanguineo__id_grupo_abo__nombre'],
                row['id_grupo_sanguineo__id_factor_rh__simbolo'],
            )
            if gs is None:
                gs = 'Otro'
            _asegurar(mk, hemo, gs)
            data[mk][hemo][gs] += row['total']
            _asegurar(mk, 'TOTAL', gs)
            data[mk]['TOTAL'][gs] += row['total']

    # Build filas
    filas = []
    for hemo in HEMO_ALL:
        valores = {}
        for mk in mes_keys_set:
            gs_data = data.get(mk, {}).get(hemo, {})
            gs_vals = {gs: gs_data.get(gs, 0) for gs in GRUPOS_SANGUINEOS_PNS}
            gs_vals['TOTAL'] = sum(gs_vals.values())
            valores[mk] = gs_vals
        filas.append({'etiqueta': hemo, 'valores': valores})

    return {
        'titulo': 'Grupo Sanguineo',
        'tipo': 'grupo_sanguineo',
        'meses': meses_meta,
        'grupos': GRUPOS_SANGUINEOS_PNS + ['TOTAL'],
        'filas': filas,
        'advertencias': advertencias,
    }


def _vacio(advertencias):
    return {
        'titulo': 'Grupo Sanguineo',
        'tipo': 'grupo_sanguineo',
        'meses': [],
        'grupos': GRUPOS_SANGUINEOS_PNS + ['TOTAL'],
        'filas': [],
        'advertencias': advertencias,
    }

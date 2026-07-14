"""
Servicio PNS: Descarte de hemocomponentes por causa.
"""
from django.db.models import Count

from .calculo_base import (
    meses_en_rango, mes_key, build_meses_meta,
    HEMO_CODIGOS, HEMO_PED_CODIGOS,
)
from .mapeo_pns import mapear_motivo_baja, CATEGORIAS_DESCARTE

HEMO_ALL = HEMO_CODIGOS + HEMO_PED_CODIGOS + ['TOTAL']


def calcular(fecha_inicio, fecha_fin):
    advertencias = []
    meses = meses_en_rango(fecha_inicio, fecha_fin)
    if not meses:
        return _vacio(advertencias)

    mes_keys_set = {mes_key(a, m) for a, m, _ in meses}
    meses_meta = build_meses_meta(meses)

    # data[mk][hemo][categoria] = count
    data = {}

    def _add(mk, hemo, cat, qty):
        if mk not in mes_keys_set:
            return
        data.setdefault(mk, {}).setdefault(hemo, {}).setdefault(cat, 0)
        data[mk][hemo][cat] += qty
        data.setdefault(mk, {}).setdefault('TOTAL', {}).setdefault(cat, 0)
        data[mk]['TOTAL'][cat] += qty

    from rechazos.models import BajaHemocomponente

    # Via bolsa_hija (normal hemos)
    qs_bh = (
        BajaHemocomponente.objects
        .filter(
            anulado=False,
            bolsa_hija_fk__isnull=False,
            fecha_baja__date__gte=fecha_inicio,
            fecha_baja__date__lte=fecha_fin,
        )
        .values(
            'bolsa_hija_fk__tipo_hemocomponente_fk__codigo',
            'motivo_baja_fk__nombre',
            'fecha_baja__year',
            'fecha_baja__month',
        )
        .annotate(total=Count('id'))
    )
    for row in qs_bh:
        mk = mes_key(row['fecha_baja__year'], row['fecha_baja__month'])
        hemo = (row['bolsa_hija_fk__tipo_hemocomponente_fk__codigo'] or 'N/A').upper()
        cat = mapear_motivo_baja(row['motivo_baja_fk__nombre'], advertencias)
        _add(mk, hemo, cat, row['total'])

    # Via procesamiento types
    for fk_field, tipo_campo in [
        ('inventario_pediatrico_fk', 'inventario_pediatrico_fk__tipo_hemocomponente__codigo'),
        ('inventario_lavado_fk', 'inventario_lavado_fk__tipo_hemocomponente__codigo'),
        ('inventario_str_fk', 'inventario_str_fk__tipo_hemocomponente__codigo'),
    ]:
        qs = (
            BajaHemocomponente.objects
            .filter(**{
                'anulado': False,
                f'{fk_field}__isnull': False,
                'fecha_baja__date__gte': fecha_inicio,
                'fecha_baja__date__lte': fecha_fin,
            })
            .values(tipo_campo, 'motivo_baja_fk__nombre', 'fecha_baja__year', 'fecha_baja__month')
            .annotate(total=Count('id'))
        )
        for row in qs:
            mk = mes_key(row['fecha_baja__year'], row['fecha_baja__month'])
            hemo = (row[tipo_campo] or 'N/A').upper() + ' PED'
            cat = mapear_motivo_baja(row['motivo_baja_fk__nombre'], advertencias)
            _add(mk, hemo, cat, row['total'])

    # Build filas
    filas = []
    for hemo in HEMO_ALL:
        valores = {}
        for mk in mes_keys_set:
            cat_data = data.get(mk, {}).get(hemo, {})
            cats = {c: cat_data.get(c, 0) for c in CATEGORIAS_DESCARTE}
            cats['TOTAL'] = sum(cats.values())
            valores[mk] = cats
        filas.append({'etiqueta': hemo, 'valores': valores})

    return {
        'titulo': 'Descarte',
        'tipo': 'descarte',
        'meses': meses_meta,
        'categorias': CATEGORIAS_DESCARTE + ['TOTAL'],
        'filas': filas,
        'advertencias': advertencias,
    }


def _vacio(advertencias):
    return {
        'titulo': 'Descarte',
        'tipo': 'descarte',
        'meses': [],
        'categorias': CATEGORIAS_DESCARTE + ['TOTAL'],
        'filas': [],
        'advertencias': advertencias,
    }

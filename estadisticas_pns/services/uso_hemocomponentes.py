"""
Servicio PNS: Uso de hemocomponentes por hospital.

Nota: El modelo EntregaPaciente no tiene campo sexo_paciente.
Los valores M/F se muestran como total (sin desglose por sexo).
"""
from django.db.models import Count

from .calculo_base import (
    meses_en_rango, mes_key, build_meses_meta,
    HEMO_CODIGOS, HEMO_PED_CODIGOS,
)

HEMO_ALL = HEMO_CODIGOS + HEMO_PED_CODIGOS


def calcular(fecha_inicio, fecha_fin):
    advertencias = []
    advertencias.append(
        'El desglose M/F no esta disponible: el modelo EntregaPaciente no registra sexo del paciente.'
    )
    meses = meses_en_rango(fecha_inicio, fecha_fin)
    if not meses:
        return _vacio(advertencias)

    mes_keys_set = {mes_key(a, m) for a, m, _ in meses}
    meses_meta = build_meses_meta(meses)

    # data[hospital_nombre][mk][hemo] = count
    data = {}

    from despachos_pacientes.models import EntregaPacienteUnidades

    # Via bolsa_hija (normal hemos)
    qs_bh = (
        EntregaPacienteUnidades.objects
        .filter(
            anulado=False,
            bolsa_hija_fk__isnull=False,
            entrega_detalle_fk__entrega_fk__fecha_entrega__gte=fecha_inicio,
            entrega_detalle_fk__entrega_fk__fecha_entrega__lte=fecha_fin,
        )
        .values(
            'entrega_detalle_fk__tipo_hemocomponente_fk__codigo',
            'entrega_detalle_fk__entrega_fk__hospital_fk__nombre',
            'entrega_detalle_fk__entrega_fk__fecha_entrega__year',
            'entrega_detalle_fk__entrega_fk__fecha_entrega__month',
        )
        .annotate(total=Count('id'))
    )
    for row in qs_bh:
        hospital = row['entrega_detalle_fk__entrega_fk__hospital_fk__nombre'] or 'Sin hospital'
        mk = mes_key(
            row['entrega_detalle_fk__entrega_fk__fecha_entrega__year'],
            row['entrega_detalle_fk__entrega_fk__fecha_entrega__month'],
        )
        if mk not in mes_keys_set:
            continue
        hemo = (row['entrega_detalle_fk__tipo_hemocomponente_fk__codigo'] or 'N/A').upper()
        data.setdefault(hospital, {}).setdefault(mk, {}).setdefault(hemo, 0)
        data[hospital][mk][hemo] += row['total']

    # Via procesamiento
    for fk_field, tipo_campo in [
        ('inventario_pediatrico_fk', 'entrega_detalle_fk__tipo_hemocomponente_fk__codigo'),
        ('inventario_lavado_fk', 'entrega_detalle_fk__tipo_hemocomponente_fk__codigo'),
        ('inventario_str_fk', 'entrega_detalle_fk__tipo_hemocomponente_fk__codigo'),
    ]:
        qs = (
            EntregaPacienteUnidades.objects
            .filter(**{
                'anulado': False,
                f'{fk_field}__isnull': False,
                'entrega_detalle_fk__entrega_fk__fecha_entrega__gte': fecha_inicio,
                'entrega_detalle_fk__entrega_fk__fecha_entrega__lte': fecha_fin,
            })
            .values(
                tipo_campo,
                'entrega_detalle_fk__entrega_fk__hospital_fk__nombre',
                'entrega_detalle_fk__entrega_fk__fecha_entrega__year',
                'entrega_detalle_fk__entrega_fk__fecha_entrega__month',
            )
            .annotate(total=Count('id'))
        )
        for row in qs:
            hospital = row['entrega_detalle_fk__entrega_fk__hospital_fk__nombre'] or 'Sin hospital'
            mk = mes_key(
                row['entrega_detalle_fk__entrega_fk__fecha_entrega__year'],
                row['entrega_detalle_fk__entrega_fk__fecha_entrega__month'],
            )
            if mk not in mes_keys_set:
                continue
            hemo = (row[tipo_campo] or 'N/A').upper() + ' PED'
            data.setdefault(hospital, {}).setdefault(mk, {}).setdefault(hemo, 0)
            data[hospital][mk][hemo] += row['total']

    # Build filas (one fila per hospital)
    totales = {mk: {hemo: 0 for hemo in HEMO_ALL} for mk in mes_keys_set}
    filas = []
    for hospital in sorted(data.keys()):
        valores = {}
        for mk in mes_keys_set:
            hemo_data = data.get(hospital, {}).get(mk, {})
            row_vals = {}
            for hemo in HEMO_ALL:
                v = hemo_data.get(hemo, 0)
                row_vals[hemo] = v
                totales[mk][hemo] += v
            row_vals['TOTAL'] = sum(row_vals.values())
            valores[mk] = row_vals
        filas.append({'etiqueta': hospital, 'valores': valores})

    # TOTAL row
    total_fila = {'etiqueta': 'TOTAL', 'valores': {}}
    for mk in mes_keys_set:
        t = totales[mk]
        t['TOTAL'] = sum(t.values())
        total_fila['valores'][mk] = t
    if filas:
        filas.append(total_fila)

    return {
        'titulo': 'Uso de Hemocomponentes',
        'tipo': 'uso_hemocomponentes',
        'meses': meses_meta,
        'hemos': HEMO_ALL + ['TOTAL'],
        'filas': filas,
        'advertencias': advertencias,
    }


def _vacio(advertencias):
    return {
        'titulo': 'Uso de Hemocomponentes',
        'tipo': 'uso_hemocomponentes',
        'meses': [],
        'hemos': HEMO_ALL + ['TOTAL'],
        'filas': [],
        'advertencias': advertencias,
    }

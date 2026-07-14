"""
Servicio PNS: Tamizaje serologico - reactivos por patologia, edad, tipo donacion, sexo.
Usa Python hybrid: queryset con valores, agrupacion en Python.
"""
from collections import defaultdict

from .calculo_base import (
    meses_en_rango, mes_key, build_meses_meta,
    calcular_edad_en_donacion, grupo_edad,
    GRUPOS_EDAD, TIPOS_DONACION_PNS, PATOLOGIAS_PNS,
)
from .mapeo_pns import mapear_tipo_donacion, mapear_patologia


def calcular(fecha_inicio, fecha_fin):
    advertencias = []
    meses = meses_en_rango(fecha_inicio, fecha_fin)
    if not meses:
        return _vacio(advertencias)

    mes_keys_set = {mes_key(a, m) for a, m, _ in meses}
    meses_meta = build_meses_meta(meses)

    from laboratorio.models import LaboratorioInmunoserologiaDetalle

    # Reactivos: resultado_final=True
    qs = (
        LaboratorioInmunoserologiaDetalle.objects
        .filter(
            resultado_final=True,
            laboratorio_inmunoserologia_fk__donacion_fk__fecha__gte=fecha_inicio,
            laboratorio_inmunoserologia_fk__donacion_fk__fecha__lte=fecha_fin,
        )
        .values(
            'laboratorio_inmunoserologia_fk__donacion_fk__fecha',
            'laboratorio_inmunoserologia_fk__donacion_fk__donante_fk__fecha',
            'laboratorio_inmunoserologia_fk__donacion_fk__donante_fk__sexo',
            'laboratorio_inmunoserologia_fk__donacion_fk__tipo_donacion_fk__caracteristica',
            'patologia_fk__sigla',
        )
    )

    # Accumulate: data[mk][tipo_donacion][edad_grupo][patologia_pns][sexo] = count
    data = defaultdict(lambda: defaultdict(lambda: defaultdict(lambda: defaultdict(lambda: defaultdict(int)))))

    for row in qs:
        fecha_don = row['laboratorio_inmunoserologia_fk__donacion_fk__fecha']
        fecha_nac = row['laboratorio_inmunoserologia_fk__donacion_fk__donante_fk__fecha']
        sexo = row['laboratorio_inmunoserologia_fk__donacion_fk__donante_fk__sexo'] or 'M'
        tipo_carac = row['laboratorio_inmunoserologia_fk__donacion_fk__tipo_donacion_fk__caracteristica']
        sigla = row['patologia_fk__sigla']

        if fecha_don is None:
            continue
        mk = mes_key(fecha_don.year, fecha_don.month)
        if mk not in mes_keys_set:
            continue

        edad = calcular_edad_en_donacion(fecha_don, fecha_nac)
        gedad = grupo_edad(edad)
        tipo_pns = mapear_tipo_donacion(tipo_carac, advertencias)
        pat_pns = mapear_patologia(sigla, advertencias)
        if pat_pns is None:
            continue

        data[mk][tipo_pns][gedad][pat_pns][sexo] += 1

    # Build filas: for each (tipo_donacion, grupo_edad) combination
    filas = []
    for tipo in TIPOS_DONACION_PNS:
        for gedad in GRUPOS_EDAD:
            valores = {}
            for mk in mes_keys_set:
                pat_vals = {}
                for pat in PATOLOGIAS_PNS:
                    pat_vals[pat] = {
                        'M': data[mk][tipo][gedad][pat].get('M', 0),
                        'F': data[mk][tipo][gedad][pat].get('F', 0),
                        'total': (
                            data[mk][tipo][gedad][pat].get('M', 0) +
                            data[mk][tipo][gedad][pat].get('F', 0)
                        ),
                    }
                valores[mk] = pat_vals
            filas.append({
                'etiqueta': f"{tipo} | {gedad}",
                'tipo_donacion': tipo,
                'grupo_edad': gedad,
                'valores': valores,
            })

    return {
        'titulo': 'Tamizaje Serologico',
        'tipo': 'tamizaje_serologico',
        'meses': meses_meta,
        'patologias': PATOLOGIAS_PNS,
        'tipos_donacion': TIPOS_DONACION_PNS,
        'grupos_edad': GRUPOS_EDAD,
        'filas': filas,
        'advertencias': advertencias,
    }


def _vacio(advertencias):
    return {
        'titulo': 'Tamizaje Serologico',
        'tipo': 'tamizaje_serologico',
        'meses': [],
        'patologias': PATOLOGIAS_PNS,
        'tipos_donacion': TIPOS_DONACION_PNS,
        'grupos_edad': GRUPOS_EDAD,
        'filas': [],
        'advertencias': advertencias,
    }

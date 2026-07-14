"""
Servicio PNS: Total de Extraccion por mes, tipo donacion, edad, sexo.
"""
from collections import defaultdict

from .calculo_base import (
    meses_en_rango, mes_key, build_meses_meta,
    calcular_edad_en_donacion, grupo_edad,
    GRUPOS_EDAD, TIPOS_DONACION_PNS,
)
from .mapeo_pns import mapear_tipo_donacion


def calcular(fecha_inicio, fecha_fin):
    advertencias = []
    meses = meses_en_rango(fecha_inicio, fecha_fin)
    if not meses:
        return _vacio(advertencias)

    mes_keys_set = {mes_key(a, m) for a, m, _ in meses}
    meses_meta = build_meses_meta(meses)

    from procesos.models import Extraccion

    qs = (
        Extraccion.objects
        .filter(
            donacion_fk__fecha__gte=fecha_inicio,
            donacion_fk__fecha__lte=fecha_fin,
        )
        .values(
            'donacion_fk__fecha',
            'donacion_fk__donante_fk__fecha',
            'donacion_fk__donante_fk__sexo',
            'donacion_fk__tipo_donacion_fk__caracteristica',
            'donacion_fk__centro_donacion_fk__descripcion',
            'donacion_fk__centro_donacion_fk__es_intramural',
        )
    )

    # data[mk][tipo_donacion][gedad][centro_tipo][sexo] = count
    data = defaultdict(lambda: defaultdict(lambda: defaultdict(lambda: defaultdict(lambda: defaultdict(int)))))

    for row in qs:
        fecha_don = row['donacion_fk__fecha']
        fecha_nac = row['donacion_fk__donante_fk__fecha']
        sexo = row['donacion_fk__donante_fk__sexo'] or 'M'
        tipo_carac = row['donacion_fk__tipo_donacion_fk__caracteristica']
        desc = row['donacion_fk__centro_donacion_fk__descripcion']
        flag = row['donacion_fk__centro_donacion_fk__es_intramural']

        if fecha_don is None:
            continue
        mk = mes_key(fecha_don.year, fecha_don.month)
        if mk not in mes_keys_set:
            continue

        edad = calcular_edad_en_donacion(fecha_don, fecha_nac)
        gedad = grupo_edad(edad)
        tipo_pns = mapear_tipo_donacion(tipo_carac, advertencias)
        # flag=True es override explícito; False es valor por defecto → usar keyword
        if flag is True:
            es_intra = True
        else:
            es_intra = 'banco' in (desc or '').lower()
        centro_tipo = 'Intramural' if es_intra else 'Extramural'

        data[mk][tipo_pns][gedad][centro_tipo][sexo] += 1

    # Build filas
    filas = []
    for tipo in TIPOS_DONACION_PNS:
        for gedad in GRUPOS_EDAD:
            for centro_tipo in ['Intramural', 'Extramural']:
                valores = {}
                for mk in mes_keys_set:
                    d = data[mk][tipo][gedad][centro_tipo]
                    valores[mk] = {
                        'M': d.get('M', 0),
                        'F': d.get('F', 0),
                        'total': d.get('M', 0) + d.get('F', 0),
                    }
                filas.append({
                    'etiqueta': f"{tipo} | {gedad} | {centro_tipo}",
                    'tipo_donacion': tipo,
                    'grupo_edad': gedad,
                    'centro_tipo': centro_tipo,
                    'valores': valores,
                })

    return {
        'titulo': 'Total de Extraccion',
        'tipo': 'total_extraccion',
        'meses': meses_meta,
        'tipos_donacion': TIPOS_DONACION_PNS,
        'grupos_edad': GRUPOS_EDAD,
        'filas': filas,
        'advertencias': advertencias,
    }


def _vacio(advertencias):
    return {
        'titulo': 'Total de Extraccion',
        'tipo': 'total_extraccion',
        'meses': [],
        'tipos_donacion': TIPOS_DONACION_PNS,
        'grupos_edad': GRUPOS_EDAD,
        'filas': [],
        'advertencias': advertencias,
    }

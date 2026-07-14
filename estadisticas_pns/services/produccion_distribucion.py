"""
Servicio PNS: Produccion y Distribucion mensual de hemocomponentes.
"""
from django.db.models import Count

from .calculo_base import (
    meses_en_rango, mes_key, build_meses_meta,
    HEMO_CODIGOS, HEMO_PED_CODIGOS,
)
from .mapeo_pns import mapear_tipo_unidad, TIPO_UNIDAD_CATEGORIAS


HEMO_LABELS = HEMO_CODIGOS + HEMO_PED_CODIGOS

# Campos de fecha para cada modelo de procesamiento
_PROC_MODELS = [
    ('procesamiento.InventarioPediatrico', 'fecha_fraccionamiento', 'PED'),
    ('procesamiento.InventarioLavado', 'fecha_lavado', 'PED'),
    ('procesamiento.InventarioStr', 'fecha_reconstitucion', 'PED'),
]


def _clave_hemo(codigo_base, sufijo=''):
    """Normalize hemo key: 'ST' or 'ST PED'."""
    codigo = (codigo_base or '').upper().strip()
    if sufijo:
        return f"{codigo} {sufijo}"
    return codigo


def calcular(fecha_inicio, fecha_fin):
    advertencias = []
    meses = meses_en_rango(fecha_inicio, fecha_fin)
    if not meses:
        return _vacio(advertencias)

    mes_keys_set = {mes_key(a, m) for a, m, _ in meses}
    meses_meta = build_meses_meta(meses)

    # ---- produccion ----
    producidos = {h: {mk: 0 for mk in mes_keys_set} for h in HEMO_LABELS}

    # BolsaHija
    from produccion.models import BolsaHija
    qs_bolsa = (
        BolsaHija.objects
        .filter(
            fecha_fraccionamiento__gte=fecha_inicio,
            fecha_fraccionamiento__lte=fecha_fin,
        )
        .values(
            'tipo_hemocomponente_fk__codigo',
            'fecha_fraccionamiento__year',
            'fecha_fraccionamiento__month',
        )
        .annotate(total=Count('id'))
    )
    for row in qs_bolsa:
        codigo = _clave_hemo(row['tipo_hemocomponente_fk__codigo'])
        mk = mes_key(row['fecha_fraccionamiento__year'], row['fecha_fraccionamiento__month'])
        if mk in mes_keys_set and codigo in producidos:
            producidos[codigo][mk] += row['total']

    # Procesamiento (pediatrico / lavado / str) -> etiqueta "XX PED"
    from django.apps import apps
    for app_model, fecha_campo, sufijo in _PROC_MODELS:
        Model = apps.get_model(app_model)
        qs = (
            Model.objects
            .filter(**{
                f'{fecha_campo}__gte': fecha_inicio,
                f'{fecha_campo}__lte': fecha_fin,
            })
            .values(
                'tipo_hemocomponente__codigo',
                f'{fecha_campo}__year',
                f'{fecha_campo}__month',
            )
            .annotate(total=Count('id'))
        )
        for row in qs:
            codigo = _clave_hemo(row['tipo_hemocomponente__codigo'], sufijo)
            mk = mes_key(row[f'{fecha_campo}__year'], row[f'{fecha_campo}__month'])
            if mk in mes_keys_set and codigo in producidos:
                producidos[codigo][mk] += row['total']

    # ---- distribucion ----
    distribuidos = {
        h: {cat: {mk: 0 for mk in mes_keys_set} for cat in TIPO_UNIDAD_CATEGORIAS}
        for h in HEMO_LABELS
    }

    # BolsaHija distribuida -> via DistribucionUnidadesEscaneadas
    from distribucion.models import DistribucionUnidadesEscaneadas
    qs_dist = (
        DistribucionUnidadesEscaneadas.objects
        .filter(
            anulado=False,
            bolsa_hija_fk__isnull=False,
            distribucion_detalle_fk__distribucion_fk__fecha_entrega__gte=fecha_inicio,
            distribucion_detalle_fk__distribucion_fk__fecha_entrega__lte=fecha_fin,
        )
        .values(
            'distribucion_detalle_fk__tipo_hemocomponente_fk__codigo',
            'distribucion_detalle_fk__distribucion_fk__fecha_entrega__year',
            'distribucion_detalle_fk__distribucion_fk__fecha_entrega__month',
            'distribucion_detalle_fk__distribucion_fk__unidad_transfusional_fk__tipo_unidad_transfusional_fk__nombre',
        )
        .annotate(total=Count('id'))
    )
    for row in qs_dist:
        codigo = _clave_hemo(row['distribucion_detalle_fk__tipo_hemocomponente_fk__codigo'])
        mk = mes_key(
            row['distribucion_detalle_fk__distribucion_fk__fecha_entrega__year'],
            row['distribucion_detalle_fk__distribucion_fk__fecha_entrega__month'],
        )
        tipo_nombre = row.get(
            'distribucion_detalle_fk__distribucion_fk__unidad_transfusional_fk__tipo_unidad_transfusional_fk__nombre'
        ) or ''
        cat = mapear_tipo_unidad(tipo_nombre, advertencias)
        if mk in mes_keys_set and codigo in distribuidos:
            distribuidos[codigo][cat][mk] += row['total']

    # ---- descartes (BajaHemocomponente no anulada) ----
    descartados = {h: {mk: 0 for mk in mes_keys_set} for h in HEMO_LABELS}

    from rechazos.models import BajaHemocomponente

    # Via bolsa_hija
    qs_baja_bh = (
        BajaHemocomponente.objects
        .filter(
            anulado=False,
            bolsa_hija_fk__isnull=False,
            fecha_baja__date__gte=fecha_inicio,
            fecha_baja__date__lte=fecha_fin,
        )
        .values(
            'bolsa_hija_fk__tipo_hemocomponente_fk__codigo',
            'fecha_baja__year',
            'fecha_baja__month',
        )
        .annotate(total=Count('id'))
    )
    for row in qs_baja_bh:
        codigo = _clave_hemo(row['bolsa_hija_fk__tipo_hemocomponente_fk__codigo'])
        mk = mes_key(row['fecha_baja__year'], row['fecha_baja__month'])
        if mk in mes_keys_set and codigo in descartados:
            descartados[codigo][mk] += row['total']

    # Via procesamiento
    for fk_field, tipo_campo in [
        ('inventario_pediatrico_fk', 'inventario_pediatrico_fk__tipo_hemocomponente__codigo'),
        ('inventario_lavado_fk', 'inventario_lavado_fk__tipo_hemocomponente__codigo'),
        ('inventario_str_fk', 'inventario_str_fk__tipo_hemocomponente__codigo'),
    ]:
        qs_baja = (
            BajaHemocomponente.objects
            .filter(**{
                'anulado': False,
                f'{fk_field}__isnull': False,
                'fecha_baja__date__gte': fecha_inicio,
                'fecha_baja__date__lte': fecha_fin,
            })
            .values(tipo_campo, 'fecha_baja__year', 'fecha_baja__month')
            .annotate(total=Count('id'))
        )
        for row in qs_baja:
            codigo = _clave_hemo(row[tipo_campo], 'PED')
            mk = mes_key(row['fecha_baja__year'], row['fecha_baja__month'])
            if mk in mes_keys_set and codigo in descartados:
                descartados[codigo][mk] += row['total']

    # ---- Build filas ----
    filas = []
    for hemo in HEMO_LABELS:
        por_mes = {}
        for mk in mes_keys_set:
            prod = producidos[hemo][mk]
            dist_pub = distribuidos[hemo]['Publicos'][mk]
            dist_seg = distribuidos[hemo]['Seguridad Social'][mk]
            dist_priv = distribuidos[hemo]['Privados'][mk]
            dist_total = dist_pub + dist_seg + dist_priv
            desc = descartados[hemo][mk]
            saldo = max(0, prod - dist_total - desc)
            por_mes[mk] = {
                'producidos': prod,
                'dist_publicos': dist_pub,
                'dist_seguro': dist_seg,
                'dist_privados': dist_priv,
                'dist_total': dist_total,
                'descartados': desc,
                'saldo': saldo,
            }
        filas.append({'etiqueta': hemo, 'por_mes': por_mes})

    return {
        'titulo': 'Produccion y Distribucion',
        'tipo': 'produccion_distribucion',
        'meses': meses_meta,
        'filas': filas,
        'columnas_por_mes': [
            'Producidos', 'Dist. Publicos', 'Dist. Seg. Social',
            'Dist. Privados', 'Total Dist.', 'Descartados', 'Saldo',
        ],
        'advertencias': advertencias,
    }


def _vacio(advertencias):
    return {
        'titulo': 'Produccion y Distribucion',
        'tipo': 'produccion_distribucion',
        'meses': [],
        'filas': [],
        'columnas_por_mes': [],
        'advertencias': advertencias,
    }

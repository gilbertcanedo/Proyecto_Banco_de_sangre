from datetime import date
from dateutil.relativedelta import relativedelta

MESES = [
    'Enero', 'Febrero', 'Marzo', 'Abril', 'Mayo', 'Junio',
    'Julio', 'Agosto', 'Septiembre', 'Octubre', 'Noviembre', 'Diciembre',
]

GRUPOS_EDAD = ['18-25', '26-30', '31-40', '41-50', '51-60', '61-65', 'Sin dato']

HEMO_CODIGOS = ['ST', 'PG', 'PFC', 'PC', 'CRIO', 'CP', 'CPAF', 'GRL']
HEMO_PED_CODIGOS = ['ST PED', 'PG PED', 'PFC PED', 'PC PED', 'CPAF PED', 'GRL PED']

HEMO_ALL = HEMO_CODIGOS + HEMO_PED_CODIGOS

GRUPOS_SANGUINEOS_PNS = ['O+', 'B+', 'AB+', 'O-', 'B-', 'AB-', 'A+', 'A-']

TIPOS_DONACION_PNS = [
    'VOLUNTARIA ALTRUISTA',
    'REPOSICION SOLIDARIA',
    'REPOSICION EXIGIDA',
    'AUTOLOGA',
]

PATOLOGIAS_PNS = ['VIH', 'VHB', 'VHC', 'SIFILIS', 'CHAGAS']


def calcular_edad_en_donacion(fecha_donacion, fecha_nacimiento):
    """Returns age in years at the time of donation. Returns None if either is None."""
    if not fecha_donacion or not fecha_nacimiento:
        return None
    try:
        return relativedelta(fecha_donacion, fecha_nacimiento).years
    except Exception:
        return None


def grupo_edad(edad):
    """Returns age group string for PNS reporting."""
    if edad is None:
        return 'Sin dato'
    if 18 <= edad <= 25:
        return '18-25'
    if 26 <= edad <= 30:
        return '26-30'
    if 31 <= edad <= 40:
        return '31-40'
    if 41 <= edad <= 50:
        return '41-50'
    if 51 <= edad <= 60:
        return '51-60'
    if 61 <= edad <= 65:
        return '61-65'
    return 'Sin dato'


def meses_en_rango(fecha_inicio, fecha_fin):
    """Returns list of (year, month, month_name) tuples in the date range."""
    result = []
    current = date(fecha_inicio.year, fecha_inicio.month, 1)
    end = date(fecha_fin.year, fecha_fin.month, 1)
    while current <= end:
        result.append((current.year, current.month, MESES[current.month - 1]))
        if current.month == 12:
            current = date(current.year + 1, 1, 1)
        else:
            current = date(current.year, current.month + 1, 1)
    return result


def mes_key(anio, mes):
    """Returns 'YYYY-MM' string for dict keying."""
    return f"{anio}-{mes:02d}"


def mes_nombre_corto(anio, mes):
    """Returns short month label like 'Ene 2026'."""
    return f"{MESES[mes - 1][:3]} {anio}"


def mes_nombre_largo(anio, mes):
    """Returns full month label like 'Enero 2026'."""
    return f"{MESES[mes - 1]} {anio}"


def init_contador_meses(meses_lista, hemos=None):
    """Returns a dict {hemo: {mes_key: 0}} for all hemos and meses."""
    if hemos is None:
        hemos = HEMO_ALL
    return {h: {mes_key(a, m): 0 for a, m, _ in meses_lista} for h in hemos}


def build_meses_meta(meses_lista):
    """Build the JSON-serializable list of month metadata dicts."""
    return [
        {
            'key': mes_key(a, m),
            'nombre': mes_nombre_largo(a, m),
            'nombre_corto': mes_nombre_corto(a, m),
            'anio': a,
            'mes': m,
        }
        for a, m, _ in meses_lista
    ]

"""
Mapeo entre valores de la base de datos y categorias PNS estandar.
"""

# Maps MotivoBaja.nombre keywords to PNS discard categories
MOTIVO_BAJA_MAP = [
    ('serolog', 'Serologia reactiva'),
    ('caduc', 'Caducidad'),
    ('hemol', 'Hemolisis'),
    ('lipem', 'Lipemia'),
    ('ruptur', 'Ruptura de bolsa'),
    ('insuficien', 'Extraccion insuficiente'),
]

CATEGORIAS_DESCARTE = [
    'Serologia reactiva',
    'Caducidad',
    'Hemolisis',
    'Lipemia',
    'Ruptura de bolsa',
    'Extraccion insuficiente',
    'Otras causas',
]


def mapear_motivo_baja(nombre, advertencias=None):
    """Maps MotivoBaja.nombre to PNS discard category."""
    nombre_lower = (nombre or '').lower()
    for clave, categoria in MOTIVO_BAJA_MAP:
        if clave in nombre_lower:
            return categoria
    if advertencias is not None:
        advertencias.append(f'MotivoBaja no mapeado: "{nombre}" -> Otras causas')
    return 'Otras causas'


# Maps tipo_donacion.caracteristica keywords to PNS types
# Orden importante: primero los más específicos para evitar colisiones.
# 'repoc' captura la variante con typo 'REPOCISION' (sin S) usada en esta BD.
TIPO_DONACION_MAP = [
    ('voluntar', 'VOLUNTARIA ALTRUISTA'),
    ('repoc',   'REPOSICION SOLIDARIA'),  # 'REPOCISION' (typo en BD)
    ('repos',   'REPOSICION SOLIDARIA'),  # 'REPOSICION' estándar
    ('solidar', 'REPOSICION SOLIDARIA'),
    ('exigid',  'REPOSICION EXIGIDA'),
    ('autolog', 'AUTOLOGA'),
    ('aut',     'AUTOLOGA'),
]

TIPOS_DONACION_DISPLAY = [
    'VOLUNTARIA ALTRUISTA',
    'REPOSICION SOLIDARIA',
    'REPOSICION EXIGIDA',
    'AUTOLOGA',
]


def mapear_tipo_donacion(caracteristica, advertencias=None):
    """Maps TipoDonacion.caracteristica to PNS donation type."""
    c = (caracteristica or '').lower()
    for clave, categoria in TIPO_DONACION_MAP:
        if clave in c:
            return categoria
    if advertencias is not None:
        advertencias.append(
            f'TipoDonacion no mapeado: "{caracteristica}" -> VOLUNTARIA ALTRUISTA'
        )
    return 'VOLUNTARIA ALTRUISTA'


# Maps grupo_sanguineo to PNS notation
_GS_MAP = {
    'O+': 'O+', 'O(+)': 'O+', 'O+': 'O+',
    'O-': 'O-', 'O(-)': 'O-',
    'A+': 'A+', 'A(+)': 'A+',
    'A-': 'A-', 'A(-)': 'A-',
    'B+': 'B+', 'B(+)': 'B+',
    'B-': 'B-', 'B(-)': 'B-',
    'AB+': 'AB+', 'AB(+)': 'AB+',
    'AB-': 'AB-', 'AB(-)': 'AB-',
}


def mapear_grupo_sanguineo(grupo_abo, factor_rh):
    """
    Maps GrupoABO.nombre + FactorRH.simbolo to PNS notation like 'O+'.
    grupo_abo: str like 'O', 'A', 'B', 'AB'
    factor_rh: str like '+', '-', 'Rh+', 'Rh-'
    """
    abo = (grupo_abo or '').strip().upper()
    rh_str = (factor_rh or '').strip()
    # Normalize RH
    if '+' in rh_str or 'POS' in rh_str.upper():
        rh = '+'
    elif '-' in rh_str or 'NEG' in rh_str.upper():
        rh = '-'
    else:
        return None
    candidate = f"{abo}{rh}"
    return _GS_MAP.get(candidate)


# Maps TipoUnidadTransfusional.nombre to PNS distribution category
TIPO_UNIDAD_MAP = [
    ('public', 'Publicos'),
    ('seguro', 'Seguridad Social'),
    ('social', 'Seguridad Social'),
    ('segur', 'Seguridad Social'),
    ('privad', 'Privados'),
]

TIPO_UNIDAD_CATEGORIAS = ['Publicos', 'Seguridad Social', 'Privados']


def mapear_tipo_unidad(nombre, advertencias=None):
    """Maps TipoUnidadTransfusional.nombre to PNS distribution category."""
    n = (nombre or '').lower()
    for clave, cat in TIPO_UNIDAD_MAP:
        if clave in n:
            return cat
    if advertencias is not None:
        advertencias.append(f'TipoUnidad no mapeado: "{nombre}" -> Publicos')
    return 'Publicos'


# Maps Patologia.sigla to PNS pathology key
PATOLOGIA_SIGLA_MAP = {
    'VIH': 'VIH',
    'HIV': 'VIH',
    'VHB': 'VHB',
    'HBV': 'VHB',
    'VHC': 'VHC',
    'HCV': 'VHC',
    'SIF': 'SIFILIS',
    'SYPH': 'SIFILIS',
    'TREPO': 'SIFILIS',
    'CHAG': 'CHAGAS',
    'TRI': 'CHAGAS',
}


def mapear_patologia(sigla, advertencias=None):
    """Maps Patologia.sigla to PNS pathology key."""
    s = (sigla or '').upper().strip()
    for clave, cat in PATOLOGIA_SIGLA_MAP.items():
        if s.startswith(clave):
            return cat
    if advertencias is not None:
        advertencias.append(f'Patologia no mapeada: "{sigla}"')
    return None

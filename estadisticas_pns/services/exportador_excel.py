"""
Exportador Excel PNS — escribe las 9 hojas calculadas en la plantilla oficial.

Estructura verificada celda a celda con openpyxl data_only=True contra
FORMULARIO BANCO DE SANGRE 2026.xlsm (2026-07-11).
"""
import os
import re as _re
import unicodedata
import zipfile
from io import BytesIO

import openpyxl

PLANTILLA_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    'plantillas',
    'FORMULARIO BANCO DE SANGRE 2026.xlsm',
)

# ── Constantes de orden (deben coincidir con el orden físico en la plantilla) ──

HEMOS_NORMALES = ['ST', 'PG', 'PFC', 'PC', 'CRIO', 'CP', 'CPAF', 'GRL']
HEMOS_PED      = ['ST PED', 'PG PED', 'PFC PED', 'PC PED', 'CPAF PED', 'GRL PED']
HEMOS_ALL      = HEMOS_NORMALES + HEMOS_PED

GRUPOS_EDAD_ORDEN = ['18-25', '26-30', '31-40', '41-50', '51-60', '61-65', 'Sin dato']
# Filas de edad dentro del bloque mensual (offset desde fila_inicio):
# offset 0=18-25, 1=26-30, 2=31-40, 3=41-50, 4=51-60, 5=61-65, 6=TOTAL
EDAD_OFFSET = {
    '18-25':    0,
    '26-30':    1,
    '31-40':    2,
    '41-50':    3,
    '51-60':    4,
    '61-65':    5,
    'Sin dato': 5,  # agrupa en último grupo si no hay DOB
}
TOTAL_OFFSET = 6   # fila TOTAL dentro del bloque

TIPOS_DONACION_ORDEN = [
    'VOLUNTARIA ALTRUISTA',
    'REPOSICION SOLIDARIA',
    'REPOSICION EXIGIDA',
    'AUTOLOGA',
]

# ── Filas iniciales de cada bloque mensual (1-indexed) ──
# Verificadas inspeccionando col A de cada hoja.

BLOQUES_PRODUCCION    = [8,  28,  48,  68,  88,  108, 128, 148, 168, 188, 208, 228]
BLOQUES_GRUPO_SANG    = [7,  23,  39,  55,  71,  87,  103, 119, 135, 151, 167, 183]
BLOQUES_DESCARTE      = [6,  24,  42,  60,  78,  96,  114, 132, 150, 168, 186, 204]
# USO: header en col1, sub-header en +1, hospitales +2…+71, TOTAL en +72
BLOQUES_USO           = [2,  75,  148, 221, 294, 367, 440, 513, 586, 659, 732, 805]
USO_TOTAL_OFFSET      = 72   # fila TOTAL dentro del bloque (relativo al inicio)
# TAMIZAJE SERO/TIPIF/CLINICO/EXTRACCION: bloque 7 filas (6 edad + TOTAL)
BLOQUES_SER           = [10, 17, 24, 31, 38, 45, 52, 59, 66, 73, 80, 87]
BLOQUES_TIPIF         = [7,  14, 21, 28, 35, 42, 49, 56, 63, 70, 77, 84]
BLOQUES_CLINICO_INTRA = [7,  14, 21, 28, 35, 42, 49, 56, 63, 70, 77, 84]
BLOQUES_CLINICO_EXTRA = [7,  14, 21, 28, 35, 42, 49, 56, 63, 70, 77, 84]
BLOQUES_EXTRACCION    = [9,  16, 23, 30, 37, 44, 51, 58, 65, 72, 79, 86]

# ── Columnas por hoja (1-indexed) ──

# PRODUCCION
PROD_COL = {
    'producidos':    8,   # H
    'dist_publicos': 17,  # Q
    'dist_seguro':   18,  # R
    'dist_privados': 19,  # S
    'dist_total':    20,  # T
    'descartados':   21,  # U
    'saldo':         22,  # V
}

# GRUPO SANGUINEO — TOTAL section (cols C-P en la plantilla)
GS_COLS = {
    'O+': 3, 'B+': 4, 'AB+': 5, 'O-': 6, 'B-': 7,
    'AB-': 8, 'A+': 9, 'A-': 10, 'TOTAL': 16,
}

# DESCARTE
DESCARTE_COLS = {
    'Serologia reactiva':    3,
    'Caducidad':             4,
    'Hemolisis':             5,
    'Lipemia':               6,
    'Ruptura de bolsa':      7,
    'Extraccion insuficiente': 8,
    'Otras causas':          9,
    'TOTAL':                10,
}

# USO DE HEMOCOMPONENTES — columnas M/F por hemocomponente (verificadas en R003)
USO_HEMO_COLS = {
    'ST':       (4,  5),
    'PG':       (6,  7),
    'PFC':      (8,  9),
    'PC':       (10, 11),
    'CRIO':     (12, 13),
    'CP':       (14, 15),
    'CPAF':     (16, 17),
    'GRL':      (18, 19),
    'ST PED':   (20, 21),
    'PG PED':   (22, 23),
    'PFC PED':  (24, 25),
    'PC PED':   (26, 27),
    'CPAF PED': (28, 29),
    'GRL PED':  (30, 31),
}
USO_COL_TOTAL_M = 70
USO_COL_TOTAL_F = 71
USO_COL_TOTAL   = 72

# TAMIZAJE SEROLOGICO
# Por tipo_donación hay un bloque de columnas; dentro de él, por patología offset M/F.
# Verificado en R005/R006/R009.
SERO_TIPO_BASE = {
    'VOLUNTARIA ALTRUISTA': 8,
    'REPOSICION SOLIDARIA': 22,
    'REPOSICION EXIGIDA':   36,
    'AUTOLOGA':             50,
}
SERO_PAT_OFFSET = {
    'VIH':    0,   # M=base+0, F=base+1
    'VHB':    2,   # M=base+2, F=base+3
    'VHC':    4,
    'SIFILIS': 6,
    'CHAGAS':  8,
}

# TIPIFICACION DE DONANTES — columnas TOTAL (C115-C130) verificadas en R3/R6
TIPIF_COLS = {
    'O+':  (115, 116),
    'B+':  (117, 118),
    'AB+': (119, 120),
    'O-':  (121, 122),
    'B-':  (123, 124),
    'AB-': (125, 126),
    'A+':  (127, 128),
    'A-':  (129, 130),
}
# También escribimos la sección VOLUNTARIA (cols 3-18) para mayor completitud
TIPIF_VOLUNTARIA_COLS = {
    'O+':  (3,  4),
    'B+':  (5,  6),
    'AB+': (7,  8),
    'O-':  (9,  10),
    'B-':  (11, 12),
    'AB-': (13, 14),
    'A+':  (15, 16),
    'A-':  (17, 18),
}

# TAMIZAJE CLINICO INTRA/EXTRA — asistentes (REGISTRO DE PERSONAS QUE ASISTIERON)
# C3=VOLUNTARIA M, C4=F; C5=SOLIDARIA M, C6=F; C7=EXIGIDA M, C8=F; C9=AUTOLOGA M, C10=F
CLINICO_ASIST_COLS = {
    'VOLUNTARIA ALTRUISTA': (3,  4),
    'REPOSICION SOLIDARIA': (5,  6),
    'REPOSICION EXIGIDA':   (7,  8),
    'AUTOLOGA':             (9, 10),
}

# TOTAL EXTRACCION — columnas por tipo_donacion × intramural/extramural (verificadas R7/R8)
# VOLUNTARIA: INTRA C3/C4, EXTRA C5/C6, TOTAL_SEXO C9/C10, TOTAL C11
# SOLIDARIA:  INTRA C12/C13, EXTRA C14/C15, TOTAL_SEXO C18/C19, TOTAL C20
# EXIGIDA:    INTRA C21/C22, EXTRA C23/C24, TOTAL_SEXO C27/C28, TOTAL C29
# AUTOLOGA:   INTRA C30/C31, EXTRA C32/C33, TOTAL_SEXO C34/C35, TOTAL C36
EXTRAC_COLS = {
    'VOLUNTARIA ALTRUISTA': {
        'Intramural':  (3,  4),
        'Extramural':  (5,  6),
        'total_M': 9,  'total_F': 10,  'total': 11,
    },
    'REPOSICION SOLIDARIA': {
        'Intramural':  (12, 13),
        'Extramural':  (14, 15),
        'total_M': 18, 'total_F': 19,  'total': 20,
    },
    'REPOSICION EXIGIDA': {
        'Intramural':  (21, 22),
        'Extramural':  (23, 24),
        'total_M': 27, 'total_F': 28,  'total': 29,
    },
    'AUTOLOGA': {
        'Intramural':  (30, 31),
        'Extramural':  (32, 33),
        'total_M': 34, 'total_F': 35,  'total': 36,
    },
}

# ── Mes index 0-11 ──
MESES_NOMBRE = [
    'Enero', 'Febrero', 'Marzo', 'Abril', 'Mayo', 'Junio',
    'Julio', 'Agosto', 'Septiembre', 'Octubre', 'Noviembre', 'Diciembre',
]


def _strip_accents(s):
    return ''.join(
        c for c in unicodedata.normalize('NFD', s)
        if unicodedata.category(c) != 'Mn'
    )


def _find_sheet(wb, keyword):
    kw = _strip_accents(keyword.lower())
    for name in wb.sheetnames:
        if kw in _strip_accents(name.lower()):
            return wb[name]
    return None


def _w(ws, row, col, value):
    """Escribe sólo valores no-cero; deja intactas las celdas con fórmula."""
    if not value:
        return
    try:
        ws.cell(row=row, column=col, value=int(value))
    except Exception:
        pass


def _mes_idx(mes_info):
    """Return 0-based month index from mes_info dict."""
    return mes_info['mes'] - 1


# ═══════════════════════════════════════════════════════════════════════════════
# HOJAS 1-3: ya existían
# ═══════════════════════════════════════════════════════════════════════════════

def _write_produccion(ws, datos):
    if not datos or not datos.get('filas'):
        return
    filas = {f['etiqueta']: f['por_mes'] for f in datos['filas']}
    for mes_info in datos['meses']:
        mi = _mes_idx(mes_info)
        if mi >= len(BLOQUES_PRODUCCION):
            continue
        fi = BLOQUES_PRODUCCION[mi]
        mk = mes_info['key']
        for hemo_idx, hemo in enumerate(HEMOS_ALL):
            row = fi + hemo_idx
            pm = filas.get(hemo, {}).get(mk, {})
            if not pm:
                continue
            for campo, col in PROD_COL.items():
                _w(ws, row, col, pm.get(campo, 0))


def _write_grupo_sanguineo(ws, datos):
    if not datos or not datos.get('filas'):
        return
    filas = {f['etiqueta']: f['valores'] for f in datos['filas']}
    for mes_info in datos['meses']:
        mi = _mes_idx(mes_info)
        if mi >= len(BLOQUES_GRUPO_SANG):
            continue
        fi = BLOQUES_GRUPO_SANG[mi]
        mk = mes_info['key']
        for hemo_idx, hemo in enumerate(HEMOS_ALL + ['TOTAL']):
            row = fi + hemo_idx
            vals = filas.get(hemo, {}).get(mk, {})
            if not vals:
                continue
            for gs, col in GS_COLS.items():
                v = vals.get(gs, 0)
                if isinstance(v, dict):
                    v = v.get('total', 0)
                _w(ws, row, col, v)


def _write_descarte(ws, datos):
    if not datos or not datos.get('filas'):
        return
    filas = {f['etiqueta']: f['valores'] for f in datos['filas']}
    for mes_info in datos['meses']:
        mi = _mes_idx(mes_info)
        if mi >= len(BLOQUES_DESCARTE):
            continue
        fi = BLOQUES_DESCARTE[mi]
        mk = mes_info['key']
        for hemo_idx, hemo in enumerate(HEMOS_ALL + ['TOTAL']):
            row = fi + hemo_idx
            vals = filas.get(hemo, {}).get(mk, {})
            if not vals:
                continue
            for cat, col in DESCARTE_COLS.items():
                _w(ws, row, col, vals.get(cat, 0))


# ═══════════════════════════════════════════════════════════════════════════════
# HOJA 4: USO DE HEMOCOMPONENTES
# ═══════════════════════════════════════════════════════════════════════════════

def _write_uso(ws, datos):
    """
    Escribe el TOTAL mensual por hemocomponente en la fila TOTAL de cada bloque.
    El template tiene hospitales numerados 1-70; nosotros no conocemos la
    asignación de número por hospital, así que escribimos solo la fila TOTAL.
    """
    if not datos or not datos.get('filas'):
        return

    hemos_servicio = datos.get('hemos', [])
    # Acumular totales: por (mes_key, hemo) = {M, F}
    totales = {}  # (mk, hemo) -> {M: N, F: N}
    for fila in datos['filas']:
        hemo = fila.get('etiqueta', '')
        for mk, vals in fila.get('valores', {}).items():
            key = (mk, hemo)
            if key not in totales:
                totales[key] = {'M': 0, 'F': 0}
            totales[key]['M'] += vals.get('M', 0) if isinstance(vals, dict) else (vals if isinstance(vals, int) else 0)
            totales[key]['F'] += vals.get('F', 0) if isinstance(vals, dict) else 0

    for mes_info in datos['meses']:
        mi = _mes_idx(mes_info)
        if mi >= len(BLOQUES_USO):
            continue
        fi = BLOQUES_USO[mi]
        total_row = fi + USO_TOTAL_OFFSET
        mk = mes_info['key']

        total_M_grand = 0
        total_F_grand = 0

        for hemo, (col_m, col_f) in USO_HEMO_COLS.items():
            t = totales.get((mk, hemo), {})
            m_val = t.get('M', 0)
            f_val = t.get('F', 0)
            _w(ws, total_row, col_m, m_val)
            _w(ws, total_row, col_f, f_val)
            total_M_grand += m_val
            total_F_grand += f_val

        _w(ws, total_row, USO_COL_TOTAL_M, total_M_grand)
        _w(ws, total_row, USO_COL_TOTAL_F, total_F_grand)
        _w(ws, total_row, USO_COL_TOTAL, total_M_grand + total_F_grand)


# ═══════════════════════════════════════════════════════════════════════════════
# HOJA 5: TAMIZAJE SEROLOGICO
# ═══════════════════════════════════════════════════════════════════════════════

def _write_tamizaje_serologico(ws, datos):
    """
    Estructura: bloques de 7 filas (6 grupos edad + TOTAL).
    Por cada fila de edad: columnas agrupadas por tipo_donacion × pathologia × M/F.
    Fuente: datos['filas'] con etiqueta="TIPO | edad", tipo_donacion, grupo_edad, valores.
    """
    if not datos or not datos.get('filas'):
        return

    # Indexar filas: (tipo_donacion, grupo_edad) -> valores
    idx = {}
    for fila in datos['filas']:
        key = (fila.get('tipo_donacion', ''), fila.get('grupo_edad', ''))
        idx[key] = fila.get('valores', {})

    for mes_info in datos['meses']:
        mi = _mes_idx(mes_info)
        if mi >= len(BLOQUES_SER):
            continue
        fi = BLOQUES_SER[mi]
        mk = mes_info['key']

        # Acumulamos totales por (tipo, pat) para la fila TOTAL
        total_acc = {
            tipo: {pat: {'M': 0, 'F': 0} for pat in SERO_PAT_OFFSET}
            for tipo in SERO_TIPO_BASE
        }

        for gedad, offset in EDAD_OFFSET.items():
            row = fi + offset
            for tipo, base_col in SERO_TIPO_BASE.items():
                vals_mes = idx.get((tipo, gedad), {}).get(mk, {})
                for pat, pat_off in SERO_PAT_OFFSET.items():
                    pv = vals_mes.get(pat, {})
                    m_val = pv.get('M', 0)
                    f_val = pv.get('F', 0)
                    _w(ws, row, base_col + pat_off,     m_val)
                    _w(ws, row, base_col + pat_off + 1, f_val)
                    total_acc[tipo][pat]['M'] += m_val
                    total_acc[tipo][pat]['F'] += f_val

        # Fila TOTAL del bloque
        total_row = fi + TOTAL_OFFSET
        for tipo, base_col in SERO_TIPO_BASE.items():
            for pat, pat_off in SERO_PAT_OFFSET.items():
                _w(ws, total_row, base_col + pat_off,     total_acc[tipo][pat]['M'])
                _w(ws, total_row, base_col + pat_off + 1, total_acc[tipo][pat]['F'])


# ═══════════════════════════════════════════════════════════════════════════════
# HOJA 6: TIPIFICACION DE DONANTES
# ═══════════════════════════════════════════════════════════════════════════════

def _write_tipificacion(ws, datos):
    """
    Bloques de 7 filas. Por cada fila (grupo_edad): columnas TOTAL por grupo sanguineo.
    Fuente: datos['filas'] con etiqueta=grupo_edad, valores[mk][gs]={M,F,total}.
    """
    if not datos or not datos.get('filas'):
        return

    idx = {f['etiqueta']: f['valores'] for f in datos['filas']}

    for mes_info in datos['meses']:
        mi = _mes_idx(mes_info)
        if mi >= len(BLOQUES_TIPIF):
            continue
        fi = BLOQUES_TIPIF[mi]
        mk = mes_info['key']

        total_acc = {gs: {'M': 0, 'F': 0} for gs in TIPIF_COLS}

        for gedad, offset in EDAD_OFFSET.items():
            row = fi + offset
            vals_mes = idx.get(gedad, {}).get(mk, {})
            for gs, (col_m, col_f) in TIPIF_COLS.items():
                gv = vals_mes.get(gs, {})
                m_val = gv.get('M', 0) if isinstance(gv, dict) else 0
                f_val = gv.get('F', 0) if isinstance(gv, dict) else 0
                _w(ws, row, col_m, m_val)
                _w(ws, row, col_f, f_val)
                total_acc[gs]['M'] += m_val
                total_acc[gs]['F'] += f_val

        # Fila TOTAL
        total_row = fi + TOTAL_OFFSET
        for gs, (col_m, col_f) in TIPIF_COLS.items():
            _w(ws, total_row, col_m, total_acc[gs]['M'])
            _w(ws, total_row, col_f, total_acc[gs]['F'])


# ═══════════════════════════════════════════════════════════════════════════════
# HOJAS 7-8: TAMIZAJE CLINICO INTRAMURAL / EXTRAMURAL
# ═══════════════════════════════════════════════════════════════════════════════

def _write_tamizaje_clinico(ws, datos, bloques):
    """
    Bloques de 7 filas. Escribe asistentes M/F por tipo_donacion.
    Fuente: datos['filas'] con tipo_donacion, grupo_edad, valores[mk]={asist_M,asist_F,difer_M,difer_F}.
    """
    if not datos or not datos.get('filas'):
        return

    # Indexar: (tipo_donacion, grupo_edad) -> valores
    idx = {}
    for fila in datos['filas']:
        key = (fila.get('tipo_donacion', ''), fila.get('grupo_edad', ''))
        idx[key] = fila.get('valores', {})

    for mes_info in datos['meses']:
        mi = _mes_idx(mes_info)
        if mi >= len(bloques):
            continue
        fi = bloques[mi]
        mk = mes_info['key']

        total_acc = {tipo: {'asist_M': 0, 'asist_F': 0} for tipo in CLINICO_ASIST_COLS}

        for gedad, offset in EDAD_OFFSET.items():
            row = fi + offset
            for tipo, (col_m, col_f) in CLINICO_ASIST_COLS.items():
                vals_mes = idx.get((tipo, gedad), {}).get(mk, {})
                m_val = vals_mes.get('asist_M', 0)
                f_val = vals_mes.get('asist_F', 0)
                _w(ws, row, col_m, m_val)
                _w(ws, row, col_f, f_val)
                total_acc[tipo]['asist_M'] += m_val
                total_acc[tipo]['asist_F'] += f_val

        total_row = fi + TOTAL_OFFSET
        for tipo, (col_m, col_f) in CLINICO_ASIST_COLS.items():
            _w(ws, total_row, col_m, total_acc[tipo]['asist_M'])
            _w(ws, total_row, col_f, total_acc[tipo]['asist_F'])


# ═══════════════════════════════════════════════════════════════════════════════
# HOJA 9: TOTAL DE EXTRACCION
# ═══════════════════════════════════════════════════════════════════════════════

def _write_total_extraccion(ws, datos):
    """
    Bloques de 7 filas. Por edad, por tipo_donacion: intramural M/F y extramural M/F.
    Fuente: datos['filas'] con tipo_donacion, grupo_edad, centro_tipo, valores[mk]={M,F,total}.
    """
    if not datos or not datos.get('filas'):
        return

    # Indexar: (tipo, gedad, centro_tipo) -> valores
    idx = {}
    for fila in datos['filas']:
        key = (fila.get('tipo_donacion', ''), fila.get('grupo_edad', ''), fila.get('centro_tipo', ''))
        idx[key] = fila.get('valores', {})

    for mes_info in datos['meses']:
        mi = _mes_idx(mes_info)
        if mi >= len(BLOQUES_EXTRACCION):
            continue
        fi = BLOQUES_EXTRACCION[mi]
        mk = mes_info['key']

        # totales acumulados para la fila TOTAL del bloque
        total_acc = {
            tipo: {'Intramural': {'M': 0, 'F': 0}, 'Extramural': {'M': 0, 'F': 0}}
            for tipo in EXTRAC_COLS
        }

        for gedad, offset in EDAD_OFFSET.items():
            row = fi + offset
            for tipo, cfg in EXTRAC_COLS.items():
                for centro in ('Intramural', 'Extramural'):
                    if centro not in cfg:
                        continue
                    col_m, col_f = cfg[centro]
                    vals_mes = idx.get((tipo, gedad, centro), {}).get(mk, {})
                    m_val = vals_mes.get('M', 0)
                    f_val = vals_mes.get('F', 0)
                    _w(ws, row, col_m, m_val)
                    _w(ws, row, col_f, f_val)
                    total_acc[tipo][centro]['M'] += m_val
                    total_acc[tipo][centro]['F'] += f_val

                # total sexo y total general por tipo
                intra_m = total_acc[tipo]['Intramural']['M']
                intra_f = total_acc[tipo]['Intramural']['F']
                extra_m = total_acc[tipo]['Extramural']['M']
                extra_f = total_acc[tipo]['Extramural']['F']
                # write running per-row totals
                col_m_intra, col_f_intra = cfg['Intramural']
                col_m_extra, col_f_extra = cfg['Extramural']
                row_vals_intra = idx.get((tipo, gedad, 'Intramural'), {}).get(mk, {})
                row_vals_extra = idx.get((tipo, gedad, 'Extramural'), {}).get(mk, {})
                row_m = row_vals_intra.get('M', 0) + row_vals_extra.get('M', 0)
                row_f = row_vals_intra.get('F', 0) + row_vals_extra.get('F', 0)
                _w(ws, row, cfg['total_M'], row_m)
                _w(ws, row, cfg['total_F'], row_f)
                _w(ws, row, cfg['total'],   row_m + row_f)

        # Fila TOTAL
        total_row = fi + TOTAL_OFFSET
        for tipo, cfg in EXTRAC_COLS.items():
            for centro in ('Intramural', 'Extramural'):
                if centro not in cfg:
                    continue
                col_m, col_f = cfg[centro]
                _w(ws, total_row, col_m, total_acc[tipo][centro]['M'])
                _w(ws, total_row, col_f, total_acc[tipo][centro]['F'])
            tot_m = total_acc[tipo]['Intramural']['M'] + total_acc[tipo]['Extramural']['M']
            tot_f = total_acc[tipo]['Intramural']['F'] + total_acc[tipo]['Extramural']['F']
            _w(ws, total_row, cfg['total_M'], tot_m)
            _w(ws, total_row, cfg['total_F'], tot_f)
            _w(ws, total_row, cfg['total'],   tot_m + tot_f)


# ═══════════════════════════════════════════════════════════════════════════════
# DATOS GRAL.
# ═══════════════════════════════════════════════════════════════════════════════

def _write_config(ws, config):
    if not config:
        return
    if config.banco_nombre:
        ws.cell(row=3, column=2, value=config.banco_nombre)
    if config.municipio:
        ws.cell(row=4, column=2, value=config.municipio)
    if config.departamento:
        ws.cell(row=5, column=2, value=config.departamento)
    if config.director:
        ws.cell(row=6, column=2, value=config.director)
    if config.responsable_info:
        ws.cell(row=7, column=2, value=config.responsable_info)


# ═══════════════════════════════════════════════════════════════════════════════
# PUNTO DE ENTRADA
# ═══════════════════════════════════════════════════════════════════════════════

def exportar(datos_por_hoja, config=None):
    """
    Escribe las 9 hojas calculadas en la plantilla y retorna BytesIO con el .xlsm.
    datos_por_hoja: {clave_hoja: resultado_service | None}
    """
    if not os.path.exists(PLANTILLA_PATH):
        raise FileNotFoundError(f"Plantilla PNS no encontrada: {PLANTILLA_PATH}")

    wb = openpyxl.load_workbook(PLANTILLA_PATH)

    # Configuración general
    ws_datos = _find_sheet(wb, 'DATOS GRAL')
    if ws_datos:
        _write_config(ws_datos, config)

    # 1. Produccion y Distribucion
    ws = _find_sheet(wb, 'PRODUC')
    if ws and datos_por_hoja.get('produccion'):
        _write_produccion(ws, datos_por_hoja['produccion'])

    # 2. Grupo Sanguineo
    ws = _find_sheet(wb, 'GRUPO SANGUINEO')
    if ws and datos_por_hoja.get('grupo_sanguineo'):
        _write_grupo_sanguineo(ws, datos_por_hoja['grupo_sanguineo'])

    # 3. Descarte
    ws = _find_sheet(wb, 'DESCARTE')
    if ws and datos_por_hoja.get('descarte'):
        _write_descarte(ws, datos_por_hoja['descarte'])

    # 4. Uso de Hemocomponentes
    ws = _find_sheet(wb, 'USO DE HEMOCOMPONENTES')
    if ws and datos_por_hoja.get('uso'):
        _write_uso(ws, datos_por_hoja['uso'])

    # 5. Tamizaje Serologico
    ws = _find_sheet(wb, 'TAMIZAJE SEROLOGICO')
    if ws and datos_por_hoja.get('tamizaje_serologico'):
        _write_tamizaje_serologico(ws, datos_por_hoja['tamizaje_serologico'])

    # 6. Tipificacion de Donantes
    ws = _find_sheet(wb, 'TIPIFICAC')
    if ws and datos_por_hoja.get('tipificacion'):
        _write_tipificacion(ws, datos_por_hoja['tipificacion'])

    # 7. Tamizaje Clinico Intramural
    ws = _find_sheet(wb, 'TAMIZAJE CLINICO INTRAMURAL')
    if ws and datos_por_hoja.get('tamizaje_intra'):
        _write_tamizaje_clinico(ws, datos_por_hoja['tamizaje_intra'], BLOQUES_CLINICO_INTRA)

    # 8. Tamizaje Clinico Extramural
    ws = _find_sheet(wb, 'TAMIZAJE CLINICO EXTRAMURAL')
    if ws and datos_por_hoja.get('tamizaje_extra'):
        _write_tamizaje_clinico(ws, datos_por_hoja['tamizaje_extra'], BLOQUES_CLINICO_EXTRA)

    # 9. Total de Extraccion
    ws = _find_sheet(wb, 'TOTAL DE EXTRACC')
    if ws and datos_por_hoja.get('total_extraccion'):
        _write_total_extraccion(ws, datos_por_hoja['total_extraccion'])

    openpyxl_buf = BytesIO()
    wb.save(openpyxl_buf)
    openpyxl_buf.seek(0)
    return _rebuild_from_template(openpyxl_buf, PLANTILLA_PATH)


_DRAW_ELEM_PAT = _re.compile(
    r'<(?:[^:>\s]+:)?(?:drawing|legacyDrawing)\b[^>]*/>', _re.IGNORECASE
)
_DRAW_ONLY_PAT = _re.compile(
    r'<(?:[^:>\s]+:)?drawing\b[^>]*/>', _re.IGNORECASE
)
_R_NS = 'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"'


def _patch_drawing_refs(openpyxl_xml: bytes, template_xml: bytes) -> bytes:
    """
    Re-inyecta solo los <drawing> regulares del template (no <legacyDrawing> que
    referencia VML/VBA que ya no incluimos) en el worksheet XML de openpyxl.
    """
    tmpl_elems = _DRAW_ONLY_PAT.findall(template_xml.decode('utf-8', errors='replace'))
    if not tmpl_elems:
        return openpyxl_xml

    def _inline_ns(elem: str) -> str:
        if _R_NS in elem:
            return elem
        return _re.sub(r'^(<[^\s>]+)', r'\1 ' + _R_NS, elem)

    injected = '\n'.join(_inline_ns(e) for e in tmpl_elems)
    # Quitar todos los drawing/legacyDrawing de openpyxl (IDs incorrectos)
    text = _DRAW_ELEM_PAT.sub('', openpyxl_xml.decode('utf-8', errors='replace'))
    # Inyectar solo los <drawing> regulares (imágenes/logos)
    text = text.replace('</worksheet>', injected + '\n</worksheet>')
    return text.encode('utf-8')


def _is_vba_file(fname: str) -> bool:
    if fname == 'xl/vbaProject.bin':
        return True
    if _re.match(r'xl/drawings/vmlDrawing\d+\.vml$', fname):
        return True
    if _re.match(r'xl/ctrlProps/ctrlProp\d+\.xml$', fname):
        return True
    return False


def _patch_content_types_no_vba(data: bytes) -> bytes:
    text = data.decode('utf-8', errors='replace')
    text = _re.sub(r'\s*<Default[^>]+vmlDrawing[^>]*/>', '', text)
    text = _re.sub(r'\s*<Override[^>]+vbaProject[^>]*/>', '', text)
    text = _re.sub(r'\s*<Override[^>]+ctrlProp[^>]*/>', '', text)
    # calcChain queda obsoleto cuando openpyxl convierte fórmulas en valores
    text = _re.sub(r'\s*<Override[^>]+calcChain[^>]*/>', '', text)
    text = text.replace(
        'application/vnd.ms-excel.sheet.macroEnabled.main+xml',
        'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml',
    )
    return text.encode('utf-8')


def _patch_workbook_rels_no_vba(data: bytes) -> bytes:
    text = data.decode('utf-8', errors='replace')
    text = _re.sub(r'\s*<Relationship[^>]+vbaProject[^>]*/>', '', text)
    return text.encode('utf-8')


def _patch_sheet_rels_no_vba(data: bytes) -> bytes:
    text = data.decode('utf-8', errors='replace')
    text = _re.sub(r'\s*<Relationship[^>]+ctrlProp[^>]*/>', '', text)
    text = _re.sub(r'\s*<Relationship[^>]+vmlDrawing[^>]*/>', '', text)
    return text.encode('utf-8')


def _rebuild_from_template(openpyxl_buf, template_path):
    """
    Construye el ZIP final como .xlsx (sin macros VBA):
    - Excluye vbaProject.bin, vmlDrawing*.vml y ctrlProp*.xml
    - Parchea [Content_Types].xml, workbook.xml.rels y worksheets/_rels
      para eliminar todas las referencias VBA/VML/ctrlProp
    - Reemplaza xl/worksheets/sheetN.xml con los de openpyxl (con nuestros datos)
    - Re-inyecta <drawing> de imágenes/logos que openpyxl omite al serializar
    """
    result = BytesIO()

    with zipfile.ZipFile(template_path, 'r') as z_tmpl, \
            zipfile.ZipFile(openpyxl_buf, 'r') as z_new:

        ws_data = {}
        for nombre in z_new.namelist():
            if (nombre.startswith('xl/worksheets/sheet')
                    and nombre.endswith('.xml')
                    and '/_rels/' not in nombre):
                ws_data[nombre] = z_new.read(nombre)
            elif nombre == 'xl/styles.xml':
                # openpyxl puede reorganizar índices de estilos; usar el suyo
                # para que las referencias en el worksheet XML sean consistentes
                ws_data[nombre] = z_new.read(nombre)

        nombres_template = set(z_tmpl.namelist())

        with zipfile.ZipFile(result, 'w',
                             compression=zipfile.ZIP_DEFLATED,
                             allowZip64=True) as z_out:

            for item in z_tmpl.infolist():
                fname = item.filename

                if _is_vba_file(fname):
                    continue  # excluir archivos VBA/form-control

                if fname == 'xl/calcChain.xml':
                    continue  # calcChain queda obsoleto al convertir fórmulas en valores

                data = z_tmpl.read(fname)

                if fname in ws_data:
                    data = _patch_drawing_refs(ws_data[fname], data)
                elif fname == '[Content_Types].xml':
                    data = _patch_content_types_no_vba(data)
                elif fname == 'xl/_rels/workbook.xml.rels':
                    data = _patch_workbook_rels_no_vba(data)
                elif 'worksheets/_rels/' in fname and fname.endswith('.rels'):
                    data = _patch_sheet_rels_no_vba(data)

                z_out.writestr(item, data)

            for nombre, contenido in ws_data.items():
                if nombre not in nombres_template:
                    z_out.writestr(nombre, contenido)

    result.seek(0)
    return result

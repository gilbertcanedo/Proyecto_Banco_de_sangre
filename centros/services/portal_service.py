"""
Servicio de datos para el portal de Unidades de Medicina Transfusional.
Toda la lógica pesada vive aquí para mantener las vistas limpias.
"""
from collections import defaultdict
from datetime import date, timedelta

from django.db.models import Prefetch

from distribucion.models import DistribucionUnidadesEscaneadas
from procesos.models import Extraccion


def _resolver_unidad(escaneo):
    """Devuelve un dict con los campos de la unidad física para una fila de escaneo."""
    if escaneo.bolsa_hija_fk:
        bolsa = escaneo.bolsa_hija_fk
        tipo_hemo = bolsa.tipo_hemocomponente_fk
        grupo = bolsa.id_grupo_sanguineo
        codigo = bolsa.codigo_hijo
        # lote/tubuladura vienen de Extraccion, prefetcheada en _extracciones
        ext = getattr(bolsa, '_extraccion_cache', None)
        lote = ext.lote if ext else '-'
        tubuladura = ext.numero_tubuladura if ext else '-'

    elif escaneo.inventario_pediatrico_fk:
        inv = escaneo.inventario_pediatrico_fk
        tipo_hemo = inv.tipo_hemocomponente
        grupo = inv.id_grupo_sanguineo
        codigo = inv.codigo_barras_pediatrico
        lote = inv.lote or '-'
        tubuladura = inv.tubuladura or '-'

    elif escaneo.inventario_lavado_fk:
        inv = escaneo.inventario_lavado_fk
        tipo_hemo = inv.tipo_hemocomponente
        grupo = inv.id_grupo_sanguineo
        codigo = inv.codigo_barras_lavado
        lote = inv.lote or '-'
        tubuladura = inv.tubuladura or '-'

    elif escaneo.inventario_str_fk:
        inv = escaneo.inventario_str_fk
        tipo_hemo = inv.tipo_hemocomponente
        grupo = inv.id_grupo_sanguineo
        codigo = inv.codigo_barras_str
        lote = inv.lote or '-'
        tubuladura = inv.tubuladura or '-'

    else:
        tipo_hemo = grupo = None
        codigo = lote = tubuladura = '-'

    distribucion = escaneo.distribucion_detalle_fk.distribucion_fk

    return {
        'fecha': distribucion.fecha_entrega,
        'hora': distribucion.hora_entrega,
        'numero_solicitud': distribucion.numero_solicitud,
        'tipo_hemocomponente': tipo_hemo.codigo if tipo_hemo else '-',
        'nombre_hemocomponente': tipo_hemo.caracteristica if tipo_hemo else '-',
        'grupo_sanguineo': str(grupo) if grupo else '-',
        'codigo_barras': codigo,
        'numero_lote': lote,
        'numero_tubuladura': tubuladura,
    }


def _attach_extraccion_cache(escaneos):
    """
    Para cada escaneo con bolsa_hija, busca su Extraccion y la adjunta
    como _extraccion_cache para evitar N+1 queries.
    """
    donacion_ids = set()
    for e in escaneos:
        if e.bolsa_hija_fk_id:
            try:
                donacion_id = e.bolsa_hija_fk.codigo_barra_padre_fk.donacion_fk_id
                donacion_ids.add(donacion_id)
            except Exception:
                pass

    if not donacion_ids:
        return

    extracciones = {
        ext.donacion_fk_id: ext
        for ext in Extraccion.objects.filter(
            donacion_fk_id__in=donacion_ids
        ).only('donacion_fk_id', 'lote', 'numero_tubuladura')
    }

    for e in escaneos:
        if e.bolsa_hija_fk_id:
            try:
                don_id = e.bolsa_hija_fk.codigo_barra_padre_fk.donacion_fk_id
                e.bolsa_hija_fk._extraccion_cache = extracciones.get(don_id)
            except Exception:
                e.bolsa_hija_fk._extraccion_cache = None


def obtener_unidades_distribuidas(unidad, fecha_inicio: date, fecha_fin: date):
    """
    Retorna la lista de dicts con todas las unidades distribuidas a `unidad`
    dentro del rango de fechas, sin anuladas.
    """
    escaneos = list(
        DistribucionUnidadesEscaneadas.objects.filter(
            distribucion_detalle_fk__distribucion_fk__unidad_transfusional_fk=unidad,
            distribucion_detalle_fk__distribucion_fk__fecha_entrega__gte=fecha_inicio,
            distribucion_detalle_fk__distribucion_fk__fecha_entrega__lte=fecha_fin,
            anulado=False,
        ).select_related(
            'distribucion_detalle_fk__distribucion_fk',
            'bolsa_hija_fk__tipo_hemocomponente_fk',
            'bolsa_hija_fk__id_grupo_sanguineo',
            'bolsa_hija_fk__codigo_barra_padre_fk__donacion_fk',
            'inventario_pediatrico_fk__tipo_hemocomponente',
            'inventario_pediatrico_fk__id_grupo_sanguineo',
            'inventario_lavado_fk__tipo_hemocomponente',
            'inventario_lavado_fk__id_grupo_sanguineo',
            'inventario_str_fk__tipo_hemocomponente',
            'inventario_str_fk__id_grupo_sanguineo',
        ).order_by(
            '-distribucion_detalle_fk__distribucion_fk__fecha_entrega',
            '-distribucion_detalle_fk__distribucion_fk__hora_entrega',
        )
    )

    _attach_extraccion_cache(escaneos)
    return [_resolver_unidad(e) for e in escaneos]


def calcular_resumen(unidades: list) -> dict:
    """
    A partir de la lista de dicts de unidades, calcula:
    - total general
    - subtotales por tipo de hemocomponente
    - subtotales por grupo sanguíneo
    """
    por_tipo = defaultdict(int)
    por_grupo = defaultdict(int)

    for u in unidades:
        por_tipo[u['tipo_hemocomponente']] += 1
        por_grupo[u['grupo_sanguineo']] += 1

    return {
        'total': len(unidades),
        'por_tipo': dict(sorted(por_tipo.items())),
        'por_grupo': dict(sorted(por_grupo.items())),
    }


def exportar_excel(unidad, fecha_inicio: date, fecha_fin: date, unidades: list):
    """
    Genera un BytesIO con el Excel de las unidades distribuidas.
    """
    from io import BytesIO
    import openpyxl
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    from openpyxl.utils import get_column_letter

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Unidades Distribuidas"

    RED = "C0392B"
    GREY = "F2F2F2"
    thin = Side(style='thin', color="CCCCCC")
    border = Border(left=thin, right=thin, top=thin, bottom=thin)

    # Título
    ws.merge_cells('A1:I1')
    title_cell = ws['A1']
    title_cell.value = f"Unidad de Medicina Transfusional: {unidad.descripcion or unidad.id}"
    title_cell.font = Font(bold=True, size=13, color="FFFFFF")
    title_cell.fill = PatternFill("solid", fgColor=RED)
    title_cell.alignment = Alignment(horizontal='center', vertical='center')
    ws.row_dimensions[1].height = 22

    ws.merge_cells('A2:I2')
    subtitle = ws['A2']
    subtitle.value = f"Período: {fecha_inicio.strftime('%d/%m/%Y')} al {fecha_fin.strftime('%d/%m/%Y')}"
    subtitle.font = Font(italic=True, size=10)
    subtitle.alignment = Alignment(horizontal='center')

    # Encabezados
    headers = [
        'Fecha', 'Hora', 'N° Solicitud',
        'Tipo Hemocomponente', 'Nombre', 'Grupo Sanguíneo',
        'Código de Barra', 'N° Lote', 'N° Tubuladura',
    ]
    keys = [
        'fecha', 'hora', 'numero_solicitud',
        'tipo_hemocomponente', 'nombre_hemocomponente', 'grupo_sanguineo',
        'codigo_barras', 'numero_lote', 'numero_tubuladura',
    ]

    for col, h in enumerate(headers, 1):
        cell = ws.cell(row=4, column=col, value=h)
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="2C3E50")
        cell.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)
        cell.border = border
    ws.row_dimensions[4].height = 18

    # Datos
    for row_idx, u in enumerate(unidades, 5):
        fill = PatternFill("solid", fgColor=GREY) if row_idx % 2 == 0 else None
        for col_idx, key in enumerate(keys, 1):
            val = u.get(key, '')
            if hasattr(val, 'strftime'):
                val = val.strftime('%d/%m/%Y') if key == 'fecha' else str(val)
            cell = ws.cell(row=row_idx, column=col_idx, value=str(val) if val else '-')
            cell.border = border
            cell.alignment = Alignment(horizontal='center', vertical='center')
            if fill:
                cell.fill = fill

    # Totales
    total_row = len(unidades) + 5
    ws.cell(row=total_row, column=1, value="TOTAL").font = Font(bold=True)
    ws.cell(row=total_row, column=7, value=len(unidades)).font = Font(bold=True)

    # Anchos de columna
    col_widths = [12, 10, 14, 20, 28, 16, 20, 14, 14]
    for i, w in enumerate(col_widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = w

    # Hoja de resumen
    ws2 = wb.create_sheet("Resumen")
    resumen = calcular_resumen(unidades)

    ws2['A1'] = "Resumen"
    ws2['A1'].font = Font(bold=True, size=12, color="FFFFFF")
    ws2['A1'].fill = PatternFill("solid", fgColor=RED)
    ws2.merge_cells('A1:B1')
    ws2['A1'].alignment = Alignment(horizontal='center')

    ws2['A3'] = "Total de unidades entregadas"
    ws2['B3'] = resumen['total']
    ws2['B3'].font = Font(bold=True)

    ws2['A5'] = "Por Tipo de Hemocomponente"
    ws2['A5'].font = Font(bold=True, color="FFFFFF")
    ws2['A5'].fill = PatternFill("solid", fgColor="2C3E50")
    ws2['B5'].fill = PatternFill("solid", fgColor="2C3E50")
    r = 6
    for tipo, cnt in resumen['por_tipo'].items():
        ws2.cell(row=r, column=1, value=tipo)
        ws2.cell(row=r, column=2, value=cnt)
        r += 1

    r += 1
    ws2.cell(row=r, column=1, value="Por Grupo Sanguíneo").font = Font(bold=True, color="FFFFFF")
    ws2.cell(row=r, column=1).fill = PatternFill("solid", fgColor="2C3E50")
    ws2.cell(row=r, column=2).fill = PatternFill("solid", fgColor="2C3E50")
    r += 1
    for grupo, cnt in resumen['por_grupo'].items():
        ws2.cell(row=r, column=1, value=grupo)
        ws2.cell(row=r, column=2, value=cnt)
        r += 1

    ws2.column_dimensions['A'].width = 30
    ws2.column_dimensions['B'].width = 12

    buf = BytesIO()
    wb.save(buf)
    buf.seek(0)
    return buf

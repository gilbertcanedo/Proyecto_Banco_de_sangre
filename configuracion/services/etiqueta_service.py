from io import BytesIO

from django.apps import apps
from django.http import HttpResponse

from reportlab.lib.units import mm
from reportlab.pdfgen import canvas
from reportlab.graphics.barcode import code128

from configuracion.models import PlantillaEtiquetaHemocomponente


def obtener_modelo(nombre_modelo):
    for model in apps.get_models():
        if model.__name__ == nombre_modelo:
            return model
    return None


def obtener_plantilla_activa():
    return PlantillaEtiquetaHemocomponente.objects.filter(
        activo=True
    ).order_by("-id").first()


def obtener_extraccion(donacion):
    Extraccion = obtener_modelo("Extraccion")

    if not Extraccion:
        return None

    return Extraccion.objects.filter(
        donacion_fk=donacion
    ).order_by("-id").first()


def obtener_tamizaje_prelaboratorio(donacion):
    TamizajePreLaboratorio = obtener_modelo("TamizajePreLaboratorio")

    if not TamizajePreLaboratorio:
        return None

    return TamizajePreLaboratorio.objects.filter(
        donacion_fk=donacion
    ).order_by("-id").first()


def obtener_laboratorio_inmunohematologia(donacion):
    LaboratorioInmunohematologia = obtener_modelo("LaboratorioInmunohematologia")

    if not LaboratorioInmunohematologia:
        return None

    return LaboratorioInmunohematologia.objects.filter(
        donacion_fk=donacion
    ).order_by("-id").first()


def obtener_fenotipos(donacion):
    Detalle1 = obtener_modelo("LaboratorioInmunohematologiaDetalle1")
    lab = obtener_laboratorio_inmunohematologia(donacion)

    if not Detalle1 or not lab:
        return ""

    textos = []

    detalles = Detalle1.objects.filter(
        laboratorio_inmunohematologia_fk=lab
    ).select_related(
        "subgrupo_sanguineo_fk"
    )

    for d in detalles:
        if d.subgrupo_sanguineo_fk:
            textos.append(str(d.subgrupo_sanguineo_fk))

    return " ".join(textos)


def obtener_anticuerpos_irregulares(donacion):
    Detalle2 = obtener_modelo("LaboratorioInmunohematologiaDetalle2")
    lab = obtener_laboratorio_inmunohematologia(donacion)

    if not Detalle2 or not lab:
        return ""

    textos = []

    detalles = Detalle2.objects.filter(
        laboratorio_inmunohematologia_fk=lab
    ).select_related(
        "anticuerpos_irregulares_fk"
    )

    for d in detalles:
        if d.anticuerpos_irregulares_fk:
            textos.append(str(d.anticuerpos_irregulares_fk))

    return " ".join(textos)


def obtener_serologia(donacion):
    LaboratorioInmunoserologia = obtener_modelo("LaboratorioInmunoserologia")
    DetalleSerologia = obtener_modelo("LaboratorioInmunoserologiaDetalle")

    if not LaboratorioInmunoserologia or not DetalleSerologia:
        return ""

    lab = LaboratorioInmunoserologia.objects.filter(
        donacion_fk=donacion
    ).order_by("-id").first()

    if not lab:
        return ""

    siglas = []

    detalles = DetalleSerologia.objects.filter(
        laboratorio_inmunoserologia_fk=lab,
        resultado_final=False          # solo las no reactivas
    ).select_related("patologia_fk")

    for d in detalles:
        if d.patologia_fk and d.patologia_fk.sigla:
            siglas.append(d.patologia_fk.sigla)

    return " - ".join(siglas)


def texto_fecha(fecha):
    if not fecha:
        return "-"

    return fecha.strftime("%d/%m/%Y")


def texto_fecha_hora(fecha, hora=None):
    if not fecha:
        return "-"

    texto = fecha.strftime("%d/%m/%Y")

    if hora:
        texto += f" {hora.strftime('%H:%M')}"

    return texto


def obtener_datos_desde_inventario_pediatrico(inventario):
    bolsa = inventario.proceso_pediatrico.bolsa_madre_origen
    codigo_padre = bolsa.codigo_barra_padre_fk
    donacion = codigo_padre.donacion_fk

    extraccion    = obtener_extraccion(donacion)
    tamizaje_pre  = obtener_tamizaje_prelaboratorio(donacion)
    lab_inmuno    = obtener_laboratorio_inmunohematologia(donacion)

    # Grupo: laboratorio inmunohematología > tamizaje > campo en inventario
    grupo = None
    if lab_inmuno and getattr(lab_inmuno, "grupo_sanguineo_fk", None):
        grupo = lab_inmuno.grupo_sanguineo_fk
    elif tamizaje_pre and getattr(tamizaje_pre, "grupo_sanguineo_fk", None):
        grupo = tamizaje_pre.grupo_sanguineo_fk
    else:
        grupo = inventario.id_grupo_sanguineo

    tipo = inventario.tipo_hemocomponente

    codigo_tipo    = getattr(tipo, "codigo", "")
    descripcion_tipo = getattr(tipo, "caracteristica", None) or str(tipo)

    # Temperatura desde TipoHemocomponente (DecimalField); None si no está definida
    temp_raw = getattr(tipo, "temperatura", None)
    temperatura_str = f"{temp_raw:.0f} °C" if temp_raw is not None else None

    return {
        "codigo":           inventario.codigo_barras_pediatrico,
        "codigo_producto":  inventario.codigo_barras_pediatrico,

        "sigla":            codigo_tipo,
        "hemocomponente":   descripcion_tipo.upper(),

        "fecha_vencimiento":    inventario.fecha_vencimiento,
        "hora_vencimiento":     inventario.hora_vencimiento,

        "numero_extraccion":    extraccion.codigo_unico if extraccion else "-",

        "fecha_fraccionamiento": inventario.fecha_fraccionamiento,
        "hora_fraccionamiento":  inventario.hora_fraccionamiento,

        "grupo": str(grupo) if grupo else "-",

        # grupo_rh directo desde FactorRH.descripcion, sin string-matching
        "grupo_rh": (
            f"Rh (D) {grupo.id_factor_rh.descripcion.upper()}"
            if grupo and getattr(grupo, "id_factor_rh", None)
            else "-"
        ),

        "volumen": str(inventario.volumen),

        "fenotipos":   obtener_fenotipos(donacion),
        "anticuerpos": obtener_anticuerpos_irregulares(donacion),
        "serologia":   obtener_serologia(donacion),

        "tubuladura": extraccion.numero_tubuladura if extraccion else "-",
        "lote":       extraccion.lote if extraccion else "-",

        "temperatura": temperatura_str,
    }


def obtener_datos_desde_inventario_lavado(inventario):
    """Construye el dict 'datos' para generar la etiqueta PDF de un InventarioLavado."""
    bolsa    = inventario.bolsa_origen
    donacion = bolsa.codigo_barra_padre_fk.donacion_fk

    extraccion   = obtener_extraccion(donacion)
    lab_inmuno   = obtener_laboratorio_inmunohematologia(donacion)
    tamizaje_pre = obtener_tamizaje_prelaboratorio(donacion)

    grupo = None
    if lab_inmuno and getattr(lab_inmuno, "grupo_sanguineo_fk", None):
        grupo = lab_inmuno.grupo_sanguineo_fk
    elif tamizaje_pre and getattr(tamizaje_pre, "grupo_sanguineo_fk", None):
        grupo = tamizaje_pre.grupo_sanguineo_fk
    else:
        grupo = inventario.id_grupo_sanguineo

    tipo             = inventario.tipo_hemocomponente
    codigo_tipo      = getattr(tipo, "codigo", "")
    descripcion_tipo = getattr(tipo, "caracteristica", None) or str(tipo)

    temp_raw      = getattr(tipo, "temperatura", None)
    temperatura_str = f"{temp_raw:.0f} °C" if temp_raw is not None else None

    return {
        "codigo":          inventario.codigo_barras_lavado,
        "codigo_producto": inventario.codigo_barras_lavado,

        "sigla":        codigo_tipo,
        "hemocomponente": descripcion_tipo.upper(),

        "fecha_vencimiento": inventario.fecha_vencimiento,
        "hora_vencimiento":  inventario.hora_vencimiento,

        "numero_extraccion":     extraccion.codigo_unico if extraccion else "-",
        "fecha_fraccionamiento": inventario.fecha_lavado,
        "hora_fraccionamiento":  None,

        "grupo": str(grupo) if grupo else "-",
        "grupo_rh": (
            f"Rh (D) {grupo.id_factor_rh.descripcion.upper()}"
            if grupo and getattr(grupo, "id_factor_rh", None)
            else "-"
        ),

        "volumen": str(inventario.volumen),

        "fenotipos":   obtener_fenotipos(donacion),
        "anticuerpos": obtener_anticuerpos_irregulares(donacion),
        "serologia":   obtener_serologia(donacion),

        # lote y tubuladura vienen del inventario (editables por el usuario)
        "tubuladura": inventario.tubuladura or "-",
        "lote":       inventario.lote or "-",

        "temperatura": temperatura_str,
    }


def obtener_datos_desde_bolsa_hija(bolsa):
    """Construye el dict 'datos' para generar la etiqueta PDF de una BolsaHija."""
    donacion = bolsa.codigo_barra_padre_fk.donacion_fk

    extraccion   = obtener_extraccion(donacion)
    lab_inmuno   = obtener_laboratorio_inmunohematologia(donacion)
    tamizaje_pre = obtener_tamizaje_prelaboratorio(donacion)

    grupo = None
    if lab_inmuno and getattr(lab_inmuno, "grupo_sanguineo_fk", None):
        grupo = lab_inmuno.grupo_sanguineo_fk
    elif tamizaje_pre and getattr(tamizaje_pre, "grupo_sanguineo_fk", None):
        grupo = tamizaje_pre.grupo_sanguineo_fk
    else:
        grupo = bolsa.id_grupo_sanguineo

    tipo             = bolsa.tipo_hemocomponente_fk
    codigo_tipo      = getattr(tipo, "codigo", "")
    descripcion_tipo = getattr(tipo, "caracteristica", None) or str(tipo)

    temp_raw        = getattr(tipo, "temperatura", None)
    temperatura_str = f"{temp_raw:.0f} °C" if temp_raw is not None else None

    return {
        "codigo":          bolsa.codigo_hijo,
        "codigo_producto": bolsa.codigo_hijo,

        "sigla":        codigo_tipo,
        "hemocomponente": descripcion_tipo.upper(),

        "fecha_vencimiento": bolsa.fecha_vencimiento,
        "hora_vencimiento":  bolsa.hora_vencimiento,

        "numero_extraccion":     extraccion.codigo_unico if extraccion else "-",
        "fecha_fraccionamiento": bolsa.fecha_fraccionamiento,
        "hora_fraccionamiento":  bolsa.hora_fraccionamiento,

        "grupo": str(grupo) if grupo else "-",
        "grupo_rh": (
            f"Rh (D) {grupo.id_factor_rh.descripcion.upper()}"
            if grupo and getattr(grupo, "id_factor_rh", None)
            else "-"
        ),

        "volumen": str(bolsa.volumen_fk),

        "fenotipos":   obtener_fenotipos(donacion),
        "anticuerpos": obtener_anticuerpos_irregulares(donacion),
        "serologia":   obtener_serologia(donacion),

        "tubuladura": extraccion.numero_tubuladura if extraccion else "-",
        "lote":       extraccion.lote if extraccion else "-",

        "temperatura": temperatura_str,
    }


def obtener_datos_desde_inventario_str(inventario):
    """Construye el dict 'datos' para generar la etiqueta PDF de un InventarioStr.
    Los datos del donante (grupo, serología, fenotipos) provienen de bolsa_globulos."""
    bolsa    = inventario.bolsa_globulos
    donacion = bolsa.codigo_barra_padre_fk.donacion_fk

    extraccion   = obtener_extraccion(donacion)
    lab_inmuno   = obtener_laboratorio_inmunohematologia(donacion)
    tamizaje_pre = obtener_tamizaje_prelaboratorio(donacion)

    grupo = None
    if lab_inmuno and getattr(lab_inmuno, "grupo_sanguineo_fk", None):
        grupo = lab_inmuno.grupo_sanguineo_fk
    elif tamizaje_pre and getattr(tamizaje_pre, "grupo_sanguineo_fk", None):
        grupo = tamizaje_pre.grupo_sanguineo_fk
    else:
        grupo = inventario.id_grupo_sanguineo

    tipo             = inventario.tipo_hemocomponente
    codigo_tipo      = getattr(tipo, "codigo", "")
    descripcion_tipo = getattr(tipo, "caracteristica", None) or str(tipo)

    temp_raw        = getattr(tipo, "temperatura", None)
    temperatura_str = f"{temp_raw:.0f} °C" if temp_raw is not None else None

    return {
        "codigo":          inventario.codigo_barras_str,
        "codigo_producto": inventario.codigo_barras_str,

        "sigla":        codigo_tipo,
        "hemocomponente": descripcion_tipo.upper(),

        "fecha_vencimiento": inventario.fecha_vencimiento,
        "hora_vencimiento":  inventario.hora_vencimiento,

        "numero_extraccion":     extraccion.codigo_unico if extraccion else "-",
        "fecha_fraccionamiento": inventario.fecha_reconstitucion,
        "hora_fraccionamiento":  inventario.hora_reconstitucion,

        "grupo": str(grupo) if grupo else "-",
        "grupo_rh": (
            f"Rh (D) {grupo.id_factor_rh.descripcion.upper()}"
            if grupo and getattr(grupo, "id_factor_rh", None)
            else "-"
        ),

        "volumen": str(inventario.volumen),

        "fenotipos":   obtener_fenotipos(donacion),
        "anticuerpos": obtener_anticuerpos_irregulares(donacion),
        "serologia":   obtener_serologia(donacion),

        # lote y tubuladura los ingresa el usuario al registrar el STR
        "tubuladura": inventario.tubuladura or "-",
        "lote":       inventario.lote or "-",

        "temperatura": temperatura_str,
    }


def obtener_valor_campo(datos, plantilla, campo):
    if campo == "anticoagulante":
        return plantilla.tipo_anticoagulante_fk.nombre if plantilla.tipo_anticoagulante_fk else "-"

    if campo == "temperatura":
        # Prefiere el valor por producto (TipoHemocomponente.temperatura);
        # si no viene en datos, usa el texto genérico de la plantilla
        return datos.get("temperatura") or plantilla.temperatura_almacenamiento

    if campo == "advertencia":
        return plantilla.texto_advertencia

    if campo == "control_calidad":
        return plantilla.texto_control_calidad

    if campo == "pie":
        return plantilla.texto_pie

    if campo == "grupo_rh":
        # Preferir el valor pre-calculado desde FactorRH.descripcion
        valor_rh = datos.get("grupo_rh")
        if valor_rh and valor_rh != "-":
            return valor_rh
        # Fallback: inferir desde el string del grupo (ej. "O+", "A-")
        gs = str(datos.get("grupo", "") or "")
        if "+" in gs:
            return "Rh (D) POSITIVO"
        if "-" in gs and gs != "-":
            return "Rh (D) NEGATIVO"
        return "-"

    valor = datos.get(campo, "-")

    if hasattr(valor, "strftime"):
        return texto_fecha(valor)

    return str(valor or "-")


def dibujar_texto_bloque(pdf, texto, x, y, ancho, alto, bloque):
    font = "Helvetica-Bold" if bloque.negrita else "Helvetica"
    size = bloque.tamano_fuente

    pdf.setFont(font, size)

    max_width = ancho - 2 * mm
    line_height = size * 1.15  # interlineado en puntos

    palabras = str(texto).split()
    lineas = []
    linea = ""

    for palabra in palabras:
        prueba = f"{linea} {palabra}".strip()

        if pdf.stringWidth(prueba, font, size) <= max_width:
            linea = prueba
        else:
            if linea:
                lineas.append(linea)
            linea = palabra

    if linea:
        lineas.append(linea)

    if not lineas:
        return

    max_lineas = max(1, int(alto / line_height))
    lineas = lineas[:max_lineas]

    y_texto = y + alto - size

    for linea in lineas:
        if bloque.alineacion == "CENTRO":
            pdf.drawCentredString(x + ancho / 2, y_texto, linea)
        elif bloque.alineacion == "DERECHA":
            pdf.drawRightString(x + ancho - 1 * mm, y_texto, linea)
        else:
            pdf.drawString(x + 1 * mm, y_texto, linea)

        y_texto -= line_height


def dibujar_codigo_barras_centrado(pdf, codigo, x, y, w, bloque):
    bar_height = float(bloque.barcode_altura_mm) * mm
    bar_width = float(bloque.barcode_grosor) * mm

    barcode = code128.Code128(
        str(codigo),
        barHeight=bar_height,
        barWidth=bar_width
    )

    if barcode.width > w:
        factor = (w / barcode.width) * 0.97
        barcode = code128.Code128(
            str(codigo),
            barHeight=bar_height,
            barWidth=bar_width * factor
        )

    x_centrado = x + (w - barcode.width) / 2
    if x_centrado < x:
        x_centrado = x

    barcode.drawOn(pdf, x_centrado, y + 0.5 * mm)


def generar_pdf_etiqueta_hemocomponente(datos):
    plantilla = obtener_plantilla_activa()

    if not plantilla:
        raise ValueError("No existe una PlantillaEtiquetaHemocomponente activa.")

    buffer = BytesIO()

    ancho = float(plantilla.ancho_mm) * mm
    alto = float(plantilla.alto_mm) * mm

    pdf = canvas.Canvas(buffer, pagesize=(ancho, alto))

    bloques = plantilla.bloques.filter(
        activo=True
    ).order_by("orden", "id")

    if not bloques.exists():
        raise ValueError(
            "La plantilla activa no tiene bloques configurados. "
            "Cree bloques base desde Configuración de Etiquetas."
        )

    for bloque in bloques:
        x = float(bloque.x_mm) * mm
        y = alto - (float(bloque.y_mm) * mm) - (float(bloque.alto_mm) * mm)
        w = float(bloque.ancho_mm) * mm
        h = float(bloque.alto_mm) * mm

        if bloque.mostrar_borde or bloque.tipo_bloque == "CAJA":
            pdf.rect(x, y, w, h)

        if bloque.tipo_bloque == "CAJA":
            continue

        if bloque.tipo_bloque == "LINEA":
            pdf.line(x, y, x + w, y)
            continue

        if bloque.tipo_bloque == "LOGO":
            if plantilla.logo:
                try:
                    pdf.drawImage(
                        plantilla.logo.path,
                        x, y,
                        width=w, height=h,
                        preserveAspectRatio=True,
                        mask="auto"
                    )
                except Exception:
                    pass
            continue

        if bloque.tipo_bloque == "TEXTO_FIJO":
            dibujar_texto_bloque(pdf, bloque.texto_fijo or "", x, y, w, h, bloque)
            continue

        if bloque.tipo_bloque == "CAMPO":
            texto = obtener_valor_campo(datos, plantilla, bloque.campo_origen)
            if bloque.texto_fijo:
                texto = f"{bloque.texto_fijo} {texto}".strip()
            dibujar_texto_bloque(pdf, texto, x, y, w, h, bloque)
            continue

        if bloque.tipo_bloque == "CODIGO_BARRA":
            codigo = obtener_valor_campo(datos, plantilla, bloque.campo_origen)
            dibujar_codigo_barras_centrado(pdf, codigo, x, y, w, bloque)
            continue

    pdf.showPage()
    pdf.save()

    buffer.seek(0)

    response = HttpResponse(buffer, content_type="application/pdf")
    response["Content-Disposition"] = f'inline; filename="etiqueta_{datos["codigo"]}.pdf"'
    return response
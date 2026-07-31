import io
from datetime import datetime
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT, TA_JUSTIFY
from reportlab.lib.units import mm, inch
from reportlab.platypus import (
    SimpleDocTemplate,
    Table,
    TableStyle,
    Paragraph,
    Spacer,
    HRFlowable,
    Image as RLImage,
)
from reportlab.pdfgen import canvas as pdfcanvas
from reportlab.graphics.shapes import Drawing
from reportlab.graphics.charts.barcharts import VerticalBarChart
from reportlab.graphics.charts.piecharts import Pie

from .config import REPORTES_DIR
from .db import ejecutar_consulta

ANCHO_PAGINA, ALTO_PAGINA = letter
MARGEN = 50
ANCHO = ANCHO_PAGINA - (MARGEN * 2)

AZUL_OSCURO = colors.HexColor("#1B2A4A")
AZUL_MEDIO = colors.HexColor("#2C3E6B")
AZUL_ACENTO = colors.HexColor("#3B82F6")
GRIS_CLARO = colors.HexColor("#F0F2F5")
GRIS_BORDE = colors.HexColor("#D0D5DD")
GRIS_TEXTO = colors.HexColor("#4A5568")
NEGRO = colors.HexColor("#1A202C")
VERDE = colors.HexColor("#10B981")
ROJO = colors.HexColor("#EF4444")


def _estilos():
    base = getSampleStyleSheet()
    return {
        "empresa": ParagraphStyle("Empresa", parent=base["Normal"],
            fontSize=20, leading=24, textColor=AZUL_OSCURO, fontName="Helvetica-Bold"),
        "sub_empresa": ParagraphStyle("SubEmpresa", parent=base["Normal"],
            fontSize=7, leading=9, textColor=GRIS_TEXTO, fontName="Helvetica"),
        "doc_tipo": ParagraphStyle("DocTipo", parent=base["Normal"],
            fontSize=14, leading=17, textColor=AZUL_MEDIO, fontName="Helvetica-Bold", alignment=TA_RIGHT),
        "meta_bar": ParagraphStyle("MetaBar", parent=base["Normal"],
            fontSize=7, leading=9, textColor=colors.white, fontName="Helvetica"),
        "seccion": ParagraphStyle("Seccion", parent=base["Normal"],
            fontSize=12, leading=15, textColor=AZUL_OSCURO, fontName="Helvetica-Bold", spaceBefore=18, spaceAfter=4),
        "cuerpo": ParagraphStyle("Cuerpo", parent=base["Normal"],
            fontSize=10, leading=15, textColor=NEGRO, spaceAfter=4, alignment=TA_JUSTIFY),
        "celda": ParagraphStyle("Celda", parent=base["Normal"],
            fontSize=8, leading=10, textColor=NEGRO),
        "celda_head": ParagraphStyle("CeldaHead", parent=base["Normal"],
            fontSize=8, leading=10, textColor=colors.white, fontName="Helvetica-Bold"),
        "nota": ParagraphStyle("Nota", parent=base["Normal"],
            fontSize=8, leading=10, textColor=GRIS_TEXTO),
        "subtitulo": ParagraphStyle("SubTitulo", parent=base["Normal"],
            fontSize=9, leading=12, textColor=AZUL_MEDIO, fontName="Helvetica-Bold", spaceBefore=10, spaceAfter=2),
    }


def _encabezado(estilos, titulo_tipo, numero=""):
    barra = Table([[""]], colWidths=[ANCHO], rowHeights=[4])
    barra.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), AZUL_ACENTO),
        ("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ("TOPPADDING", (0, 0), (-1, -1), 0), ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
    ]))
    elems = [barra, Spacer(1, 8)]

    data_header = [[
        Paragraph("TESERACTO ENGINE", estilos["empresa"]),
        Paragraph(titulo_tipo, estilos["doc_tipo"]),
    ]]
    tbl = Table(data_header, colWidths=[ANCHO * 0.55, ANCHO * 0.45])
    tbl.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0),
    ]))
    elems.append(tbl)
    elems.append(Spacer(1, 2))

    now = datetime.now().strftime("%d/%m/%Y %H:%M")
    meta_text = f"Fecha: {now}"
    if numero:
        meta_text += f"   |   Reporte: {numero}"
    meta = Table([[Paragraph(meta_text, estilos["meta_bar"])]],
                 colWidths=[ANCHO], rowHeights=[14])
    meta.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), AZUL_MEDIO),
        ("LEFTPADDING", (0, 0), (-1, -1), 10), ("RIGHTPADDING", (0, 0), (-1, -1), 10),
        ("TOPPADDING", (0, 0), (-1, -1), 2), ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]))
    elems.append(meta)
    elems.append(Spacer(1, 10))
    return elems


def _pie(canvas_obj, doc_obj):
    canvas_obj.saveState()

    # Marca de agua CONFIDENCIAL (diagonal)
    canvas_obj.translate(ANCHO_PAGINA / 2, ALTO_PAGINA / 2)
    canvas_obj.rotate(45)
    canvas_obj.setFont("Helvetica-Bold", 60)
    canvas_obj.setFillColor(colors.HexColor("#1B2A4A"))
    canvas_obj.setFillAlpha(0.04)
    canvas_obj.drawCentredString(0, 0, "CONFIDENCIAL")

    canvas_obj.restoreState()

    # Linea separadora + texto pie (nuevo estado)
    canvas_obj.saveState()
    canvas_obj.setStrokeColor(GRIS_BORDE)
    canvas_obj.setLineWidth(0.5)
    canvas_obj.line(MARGEN, 35, ANCHO_PAGINA - MARGEN, 35)
    canvas_obj.setFont("Helvetica", 7)
    canvas_obj.setFillColor(GRIS_TEXTO)
    canvas_obj.drawString(MARGEN, 24,
        "Teseracto Engine  |  Reporte generado automaticamente  |  Confidencial")
    canvas_obj.drawRightString(ANCHO_PAGINA - MARGEN, 24, f"Pagina {doc_obj.page}")
    canvas_obj.restoreState()


def _tabla_simple(columnas, filas, max_filas=200):
    if not columnas or not filas:
        return None
    enc = [Paragraph(f"<b>{c}</b>", estilos["celda_head"]) for c in columnas]
    datos_tbl = [enc]
    for fila in filas[:max_filas]:
        datos_tbl.append([
            Paragraph(str(v) if v is not None else "", estilos["celda"]) for v in fila
        ])

    ancho_col = ANCHO / max(len(columnas), 1)
    tbl = Table(datos_tbl, colWidths=[ancho_col] * len(columnas), repeatRows=1)
    tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), AZUL_OSCURO),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, 0), 8),
        ("GRID", (0, 0), (-1, -1), 0.5, GRIS_BORDE),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, GRIS_CLARO]),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("LEFTPADDING", (0, 0), (-1, -1), 6), ("RIGHTPADDING", (0, 0), (-1, -1), 6),
    ]))
    return tbl


def _detalle_venta(venta_id):
    if not venta_id:
        return None
    r = ejecutar_consulta(
        f"SELECT vd.nombre_producto, vd.cantidad, vd.precio_unitario, vd.subtotal"
        f" FROM venta_detalle vd WHERE vd.venta_id = {int(venta_id)} ORDER BY vd.id",
        use_cache=True,
    )
    if "error" in r or not r.get("datos"):
        return None
    cols = r["columnas"]
    filas = r["datos"]
    total = sum(fila[3] for fila in filas if len(fila) > 3)
    tbl = _tabla_simple(cols, filas)
    return tbl, total


def _generar_grafico(columnas, filas):
    if not filas or len(filas) < 2:
        return None
    if len(filas) > 15:
        filas = filas[:15]

    # Determinar columna numerica y columna de nombre
    col_num = None
    col_nom = None
    for i, col in enumerate(columnas):
        col_lower = col.lower()
        if any(k in col_lower for k in ["total", "cantidad", "precio", "ingreso", "venta", "ganancia", "stock", "gasto"]):
            col_num = i
        elif any(k in col_lower for k in ["nombre", "producto", "cliente", "categoria", "dia", "mes", "proveedor"]):
            col_nom = i

    if col_num is None:
        for i, col in enumerate(columnas):
            try:
                float(filas[0][i])
                col_num = i
                break
            except (ValueError, TypeError, IndexError):
                continue

    if col_num is None:
        return None

    values = []
    labels = []
    for fila in filas:
        try:
            v = float(fila[col_num]) if fila[col_num] is not None else 0
            values.append(v)
            if col_nom is not None and col_nom < len(fila):
                labels.append(str(fila[col_nom])[:20])
            else:
                labels.append("")
        except (ValueError, TypeError, IndexError):
            continue

    if not values:
        return None

    # Escoger tipo de grafico
    is_time_data = any(k in (columnas[col_nom].lower() if col_nom is not None else "")
                       for k in ["mes", "dia", "fecha", "hora", "semana"])

    d = Drawing(ANCHO, 160)
    if is_time_data and len(values) > 1:
        # Bar chart para datos temporales
        bc = VerticalBarChart()
        bc.x = 60
        bc.y = 30
        bc.width = ANCHO - 90
        bc.height = 110
        bc.data = [values]
        bc.categoryAxis.categoryNames = labels if labels else [str(i) for i in range(len(values))]
        bc.categoryAxis.labels.fontSize = 7
        bc.categoryAxis.labels.angle = 0
        bc.valueAxis.valueMin = 0
        bc.valueAxis.valueMax = max(values) * 1.2 if max(values) > 0 else 1
        bc.valueAxis.labels.fontSize = 7
        bc.bars[0].fillColor = AZUL_ACENTO
        d.add(bc)
    elif len(values) <= 6 and len(set(values)) > 1:
        # Pie chart para pocos valores
        pie = Pie()
        pie.x = ANCHO / 2 - 60
        pie.y = 10
        pie.width = 120
        pie.height = 120
        pie.data = values
        pie.labels = [f"{l[:15]}" for l in labels] if labels else None
        pie.slices.strokeWidth = 0.5
        for i in range(len(values)):
            pie.slices[i].fillColor = [AZUL_ACENTO, VERDE, ROJO, AZUL_MEDIO, colors.orange, colors.purple][i % 6]
        d.add(pie)
    else:
        # Bar chart por defecto
        bc = VerticalBarChart()
        bc.x = 60
        bc.y = 30
        bc.width = ANCHO - 90
        bc.height = 110
        bc.data = [values]
        bc.categoryAxis.categoryNames = labels if labels else [str(i) for i in range(len(values))]
        bc.categoryAxis.labels.fontSize = 7
        bc.valueAxis.valueMin = 0
        bc.valueAxis.valueMax = max(values) * 1.2 if max(values) > 0 else 1
        bc.valueAxis.labels.fontSize = 7
        bc.bars[0].fillColor = AZUL_ACENTO
        d.add(bc)

    return d


def generar_pdf(analisis, resultado=None, titulo="Reporte", pregunta=""):
    if not analisis and not (resultado and resultado.get("datos")):
        return None

    global estilos
    estilos = _estilos()
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer, pagesize=letter,
        topMargin=55, bottomMargin=50,
        leftMargin=MARGEN, rightMargin=MARGEN,
    )

    elementos = []
    elementos.extend(_encabezado(estilos, "REPORTE DEL SISTEMA", ""))

    if pregunta:
        elementos.append(Paragraph("CONSULTA", estilos["seccion"]))
        elementos.append(Paragraph(f'<i>"{pregunta}"</i>', estilos["cuerpo"]))
        elementos.append(Spacer(1, 6))

    # Analisis de texto
    if analisis and not analisis.startswith("Error"):
        elementos.append(Paragraph("ANALISIS", estilos["seccion"]))
        for parrafo in analisis.split("\n"):
            parrafo = parrafo.strip()
            if parrafo:
                safe = (parrafo.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))
                elementos.append(Paragraph(safe, estilos["cuerpo"]))
        elementos.append(Spacer(1, 6))
    elif analisis:
        elementos.append(Paragraph(analisis, estilos["cuerpo"]))
        elementos.append(Spacer(1, 8))

    # Tabla de datos principal
    if resultado and "datos" in resultado and resultado["datos"]:
        elementos.append(Paragraph("DATOS", estilos["seccion"]))
        tbl = _tabla_simple(resultado["columnas"], resultado["datos"])
        if tbl:
            elementos.append(tbl)

        if len(resultado["datos"]) > 200:
            elementos.append(Spacer(1, 4))
            elementos.append(Paragraph(f"<i>Mostrando 200 de {len(resultado['datos'])} registros.</i>", estilos["nota"]))

    # Grafico si hay datos suficientes
    if resultado and "datos" in resultado and resultado["datos"] and len(resultado["datos"]) >= 2:
        grafico = _generar_grafico(resultado["columnas"], resultado["datos"])
        if grafico:
            elementos.append(Spacer(1, 6))
            elementos.append(Paragraph("VISUALIZACION", estilos["seccion"]))
            elementos.append(grafico)

    # Detalle de venta si la query incluye venta_id
    if resultado and "datos" in resultado and resultado["datos"]:
        cols_lower = [c.lower() for c in resultado["columnas"]]
        id_idx = None
        for i, c in enumerate(cols_lower):
            if c in ("id", "venta_id") or c.endswith("venta"):
                id_idx = i
                break
        if id_idx is not None:
            for fila in resultado["datos"][:5]:
                vid = fila[id_idx]
                if vid:
                    det = _detalle_venta(vid)
                    if det:
                        subtbl, total = det
                        elementos.append(Spacer(1, 4))
                        elementos.append(Paragraph(f"<b>Detalle de venta #{vid}</b>", estilos["subtitulo"]))
                        elementos.append(subtbl)
                        if total:
                            elementos.append(Paragraph(f"<b>Total: ${float(total):.2f}</b>", estilos["nota"]))
                        elementos.append(Spacer(1, 6))
                        break  # Solo mostrar detalle de la primera venta

    # Nota final
    elementos.append(Spacer(1, 16))
    elementos.append(HRFlowable(width="100%", thickness=0.5, color=GRIS_BORDE, spaceAfter=6))
    elementos.append(
        Paragraph("<i>Este reporte fue generado automaticamente por Teseracto Engine. "
                  "Los datos presentados reflejan el estado actual del sistema.</i>", estilos["nota"])
    )

    doc.build(elementos, onFirstPage=_pie, onLaterPages=_pie)
    buffer.seek(0)

    nombre = f"reporte_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
    ruta = REPORTES_DIR / nombre
    with open(ruta, "wb") as f:
        f.write(buffer.getvalue())

    return str(ruta)


def generar_pdf_estrategico(pregunta, contexto, comentario=""):
    """Reporte multi-seccion con tabla y grafico por cada area del contexto."""
    if not contexto:
        return None

    global estilos
    estilos = _estilos()
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer, pagesize=letter,
        topMargin=55, bottomMargin=50,
        leftMargin=MARGEN, rightMargin=MARGEN,
    )

    elementos = []
    elementos.extend(_encabezado(estilos, "REPORTE ESTRATEGICO", ""))

    if pregunta:
        elementos.append(Paragraph("CONSULTA", estilos["seccion"]))
        elementos.append(Paragraph(f'<i>"{pregunta}"</i>', estilos["cuerpo"]))
        elementos.append(Spacer(1, 6))

    if comentario:
        elementos.append(Paragraph("COMENTARIO", estilos["seccion"]))
        for parrafo in comentario.split("\n"):
            parrafo = parrafo.strip()
            if parrafo:
                safe = parrafo.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
                elementos.append(Paragraph(safe, estilos["cuerpo"]))
        elementos.append(Spacer(1, 6))

    secciones = [
        ("VENTAS DEL MES", "ventas_mes"),
        ("TENDENCIA MENSUAL", "ventas_mensuales"),
        ("INVENTARIO", "inventario"),
        ("CLIENTES", "clientes"),
    ]

    for titulo_seccion, clave in secciones:
        seccion = contexto.get(clave)
        if not seccion or not seccion.get("datos"):
            continue
        columnas = seccion.get("columnas", [])
        filas = seccion.get("datos", [])
        if not columnas or not filas:
            continue

        elementos.append(Paragraph(titulo_seccion, estilos["seccion"]))

        tbl = _tabla_simple(columnas, filas)
        if tbl:
            elementos.append(tbl)

        if len(filas) >= 2:
            grafico = _generar_grafico(columnas, filas)
            if grafico:
                elementos.append(Spacer(1, 4))
                elementos.append(Paragraph("GRAFICO", estilos["subtitulo"]))
                elementos.append(grafico)

        elementos.append(Spacer(1, 8))

    elementos.append(Spacer(1, 16))
    elementos.append(HRFlowable(width="100%", thickness=0.5, color=GRIS_BORDE, spaceAfter=6))
    elementos.append(
        Paragraph("<i>Este reporte fue generado automaticamente por Teseracto Engine. "
                  "Los datos presentados reflejan el estado actual del sistema.</i>", estilos["nota"])
    )

    doc.build(elementos, onFirstPage=_pie, onLaterPages=_pie)
    buffer.seek(0)

    nombre = f"reporte_estrategico_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
    ruta = REPORTES_DIR / nombre
    with open(ruta, "wb") as f:
        f.write(buffer.getvalue())

    return str(ruta)

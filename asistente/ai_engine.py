import re
import json
import urllib.request
import traceback
from datetime import datetime, timedelta
from .config import OLLAMA_BASE_URL, OLLAMA_MODEL
from .db import obtener_esquema_completo, esquema_a_texto, ejecutar_consulta


def _completar_ollama(messages, max_tokens=200, temperature=0.15):
    body = json.dumps({
        "model": OLLAMA_MODEL,
        "messages": messages,
        "stream": False,
        "options": {
            "num_predict": max_tokens,
            "temperature": temperature,
        },
    }).encode("utf-8")
    req = urllib.request.Request(
        f"{OLLAMA_BASE_URL}/api/chat",
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            contenido = data.get("message", {}).get("content", "")
            if contenido.strip():
                return contenido
    except Exception as e:
        pass

    # Retry con esquema de BD como contexto adicional
    try:
        ultimo = messages[-1]["content"] if messages else ""
        mensajes_retry = messages[:-1] + [
            {"role": "system", "content": f"Contexto de la base de datos:\n{ESQUEMA_TEXTO}\n\nResponde en espanol."},
            {"role": "user", "content": ultimo},
        ]
        body2 = json.dumps({
            "model": OLLAMA_MODEL,
            "messages": mensajes_retry,
            "stream": False,
            "options": {"num_predict": max_tokens, "temperature": temperature},
        }).encode("utf-8")
        req2 = urllib.request.Request(
            f"{OLLAMA_BASE_URL}/api/chat",
            data=body2,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req2, timeout=120) as resp2:
            data2 = json.loads(resp2.read().decode("utf-8"))
            return data2.get("message", {}).get("content", "")
    except Exception:
        return None

ESQUEMA = obtener_esquema_completo()
ESQUEMA_TEXTO = esquema_a_texto(ESQUEMA)


def hoy():
    return datetime.now().strftime("%Y-%m-%d")


def mes_actual():
    m = datetime.now().month
    y = datetime.now().year
    return m, y


# ========== MOTOR DE SQL BASADO EN TEMPLATES ==========

def detectar_intencion(pregunta):
    p = pregunta.lower().strip()

    intenciones = [
        # Inventario / Productos
        (r"cuantos\sproductos|total\s(productos|inventario)|inventario\s*total", "conteo_productos"),
        (r"poco\sstock|stock\sbajo|stock\sminimo|agotando|reabastecer|productos.*critico", "stock_bajo"),
        (r"producto.*vendido|mas\svendido|top\sventas", "mas_vendidos"),
        (r"menos\svendido|bajo\sventas|producto.*no\svende", "menos_vendidos"),
        (r"no\s.*vendido\seste\smes|sin\sventas\seste\smes", "no_vendidos_mes"),
        (r"agotado|stock\s0|stock\scero|sin\sstock", "agotados"),
        (r"mayor\svalor\s.*inventario|mas\scaros?\s.*inventario|precio.*alto", "mayor_valor"),
        (r"precio.*bajo|mas\sbarato", "menor_precio"),
        (r"categoria.*producto|categoria.*mas\s", "categoria_mas_productos"),
        (r"categoria.*venta|categoria.*ingreso", "categoria_mas_ventas"),
        (r"margen\sganancia|utilidad.*producto|rentabilidad", "margen_ganancia"),
        (r"nuevo\sproducto|producto.*nuev", "productos_nuevos"),
        (r"producto.*descuento|promocion", "productos_descuento"),

        # Ventas
        (r"ventas?\s+de\s+\w+\s+\w+\s+este\s+mes", "ventas_mes"),
        (r"ventas?\s+de\s+\w+\s+\w+\s+hoy", "ventas_hoy"),
        (r"ventas?\s+de\s+\w+\s+\w+\s+esta\s+semana", "ventas_semana"),
        (r"cuanto\svendio.*hoy|cuanto\svendio\s+\w+\s+\w+\s+hoy", "ventas_hoy"),
        (r"cuanto\svendio.*este\s+mes|cuanto\svendio\s+\w+\s+\w+\s+este\s+mes", "ventas_mes"),
        (r"cuanto\svendi\shoy|ventas?\s*(?:de\s)?hoy|ventas?\shoy|que\svendi\shoy", "ventas_hoy"),
        (r"cuanto\svendi\sesta\ssemana|ventas?\s*(?:de\s)?esta\ssemana|que\svendi\sesta\ssemana", "ventas_semana"),
        (r"cuanto\svendi\seste\smes|ventas?\s*(?:de\s)?este\smes|que\svendi\seste\smes", "ventas_mes"),
        (r"cuanto\svendi\seste\sano|ventas?\sde\seste\sano|ventas?\sano", "ventas_ano"),
        (r"mejor\sdia|mayor\sventa.*dia|dia.*mas\svendio", "mejor_dia"),
        (r"peor\sdia|menor\sventa.*dia|dia.*menos\svendio", "peor_dia"),
        (r"venta.*alta|mayor\sventa|venta\smaxima", "venta_mas_alta"),
        (r"venta.*baja|menor\sventa|venta\sminima", "venta_mas_baja"),
        (r"cuantas\sventas\shoy|numero\sventas\shoy", "conteo_ventas_hoy"),
        (r"promedio\sdiario|venta\sdiaria\spromedio", "promedio_diario"),
        (r"promedio\smensual|venta\smensual\spromedio", "promedio_mensual"),
        (r"ganancia\shoy|utilidad\shoy", "ganancia_hoy"),
        (r"utilidad\s*(?:del\s)?mes|ganancia\s*(?:del\s)?mes|cual\ses\sla\sutilidad", "ganancia_mes"),
        (r"ventas?\s+facturadas|ventas?\s+marcadas", "ventas_mes"),
        (r"venta.*anulada|anulada", "ventas_anuladas"),
        (r"ultima\sventa|venta.*reciente", "ultima_venta"),
        (r"producto.*mas\singreso|producto.*mayor\singreso", "productos_mas_ingresos"),
        (r"dia\svendo\smas|dia.*mas\sventas|mejor\sdia\ssemana", "dia_mas_ventas"),
        (r"hora.*mas\sventas|hora.*mas\svende", "hora_mas_ventas"),
        (r"(?:valor|total|suma|monto).*ventas|ventas?\s.*registradas|ventas?\s.*marcadas", "ventas_mes"),
        (r"ventas?\s.*pro forma|ventas?\s.*proforma|ventas?\s.*cotizaci", "ventas_mes"),

        # Comparaciones
        (r"compara.*mes\santerior|mes\spasado|comparado\smes", "comparar_meses"),
        (r"vendi\smas\sque|vendio\smas\sque", "comparar_meses"),
        (r"producto.*aumento.*venta|crecimiento.*producto|producto.*crecio", "productos_crecieron"),
        (r"producto.*disminuyo|producto.*cayo|producto.*bajo", "productos_cayeron"),
        (r"mejor\strimestre|trimestre.*mayor|mejor\smese?s?", "mejor_trimestre"),

        # Clientes
        (r"mejor.*cliente|cliente.*mas\scompra|top\sclientes", "mejores_clientes"),
        (r"cliente.*nuevo|nuevos\sclientes", "clientes_nuevos"),
        (r"cliente.*frecuente|cliente.*recurrente", "clientes_frecuentes"),
        (r"cliente.*no\s.*comprado?\sreciente|cliente.*inactivo", "clientes_inactivos"),
        (r"cliente.*mas\singreso|cliente.*mas\singresa", "cliente_mas_ingresos"),
        (r"ultima\scompra|quien\shizo\sultima", "ultima_compra_cliente"),

        # Compras / Proveedores
        (r"proveedor.*mas\scompro|a\squien\scompro\smas|proveedor.*vende\smas|proveedor.*entrega\smas", "proveedor_mas_compras"),
        (r"proveedor.*mas\sproducto", "proveedor_mas_productos"),
        (r"cuando\sfue\sultima\scompra|ultima\scompra.*proveedor", "ultima_compra"),
        (r"cuanto\sgaste\scompras|total\scompras|gasto\scompras", "gasto_compras"),
        (r"proveedor.*mejor\sprecio|mejor\sprecio.*proveedor", "mejores_precios"),

        # Reportes / Resumen
        (r"reporte\s*(?:de\s)?\w+\s+\w+\s+ventas|reporte\s*(?:de\s)?ventas.*de\s+\w+|informe.*ventas.*de\s+\w+", "reporte_ventas"),
        (r"reporte\s*(?:de\s)?ventas|informe\s*(?:de\s)?ventas|reporte\sventas", "reporte_ventas"),
        (r"reporte\s*(?:de\s)?.*inventario|informe.*inventario", "reporte_inventario"),
        (r"resumen\smes|resumen.*del\smes", "resumen_mes"),
        (r"resumen\ssemana|resumen.*semanal", "resumen_semana"),
        (r"informe\sejecutivo|resumen\sejecutivo", "resumen_ejecutivo"),
        (r"analisis\s*(?:de\s)?ventas|analiza\s*(?:las\s)?ventas", "analisis_ventas"),
        (r"reporte\s*(?:de\s)?financiero|informe\s*(?:de\s)?financiero", "reporte_financiero"),
        (r"reporte\s*(?:de\s)?clientes|informe\s*(?:de\s)?clientes", "reporte_clientes"),

        # Predicciones / Estrategia / Planes (son preguntas estrategicas)
        (r"deberia\scomprar|que\sproductos\scomprar|recomiendas\svender", "estrategica"),
        (r"plan.*aumentar.*ventas|como\smejorar|que\sacciones|como\sreducir|como\sdisminuir", "estrategica"),
        (r"como\saumentar|como\soptimizar|como\sincrementar|que\sdecisiones", "estrategica"),
        (r"como\sesta.*negocio|que\spasa.*ventas|hay\salgo.*preocupe|estado\sactual.*negocio", "estrategica"),
        (r"que\sproblemas|que\soportunidades|cual\ssituacion|que\sesta\spasando", "estrategica"),
        (r"que\sdeberia\srevisar|indicadores\simportantes|recomiendas", "estrategica"),

        # Producto especifico
        (r"informacion\sdel\sproducto|muestrame.*producto|informacion.*producto", "producto_especifico"),
        (r"producto.*precio\smayor|producto.*mayor\s*\$|producto.*cuestan\smas", "productos_precio_alto"),
        (r"producto.*precio\smenor|producto.*menor\s*\$|producto.*mas\sbarato|producto.*cuestan\smenos", "menor_precio"),
        (r"ventas?\s.*ultimos?\s\d+\s*dias|ventas?\s.*ultimas?\s\d+\s*semana|ventas?\sreciente", "ventas_recientes"),
        (r"^(?:las\s+)?ventas?\s*$", "ventas_mes"),
    ]

    for patron, intencion in intenciones:
        if re.search(patron, p):
            return intencion

    return None


def generar_sql_template(intencion, pregunta):
    if intencion == "conteo_productos":
        return "SELECT COUNT(*) AS total_productos FROM producto WHERE estado = True;"

    elif intencion == "stock_bajo":
        return "SELECT nombre, stock, stock_minimo FROM producto WHERE stock <= COALESCE(stock_minimo, 5) AND estado = True ORDER BY stock ASC;"

    elif intencion == "mas_vendidos":
        return """
SELECT vd.nombre_producto, SUM(vd.cantidad) AS total_vendido, SUM(vd.subtotal) AS total_ingresos
FROM venta_detalle vd
JOIN venta v ON v.id = vd.venta_id
WHERE v.estado IN ('REGISTRADA', 'FACTURADA', 'PROFORMA')
GROUP BY vd.nombre_producto
ORDER BY total_vendido DESC
LIMIT 10;"""

    elif intencion == "menos_vendidos":
        return """
SELECT vd.nombre_producto, COALESCE(SUM(vd.cantidad), 0) AS total_vendido, COALESCE(SUM(vd.subtotal), 0) AS total_ingresos
FROM venta_detalle vd
JOIN venta v ON v.id = vd.venta_id
WHERE v.estado IN ('REGISTRADA', 'FACTURADA', 'PROFORMA')
GROUP BY vd.nombre_producto
ORDER BY total_vendido ASC
LIMIT 10;"""

    elif intencion == "no_vendidos_mes":
        m, y = mes_actual()
        return f"""
SELECT p.nombre, p.stock
FROM producto p
WHERE p.estado = True AND p.id NOT IN (
    SELECT DISTINCT vd.producto_id FROM venta_detalle vd
    JOIN venta v ON v.id = vd.venta_id
    WHERE v.estado IN ('REGISTRADA', 'FACTURADA', 'PROFORMA') AND EXTRACT(MONTH FROM v.fecha) = {m} AND EXTRACT(YEAR FROM v.fecha) = {y}
    AND vd.producto_id IS NOT NULL
)
ORDER BY p.nombre;"""

    elif intencion == "agotados":
        return "SELECT nombre, stock, stock_minimo FROM producto WHERE stock = 0 AND estado = True ORDER BY nombre;"

    elif intencion == "mayor_valor":
        return "SELECT nombre, precio_venta_cliente, stock, (precio_venta_cliente * stock) AS valor_total FROM producto WHERE estado = True ORDER BY valor_total DESC LIMIT 10;"

    elif intencion == "menor_precio":
        return "SELECT nombre, precio_venta_cliente FROM producto WHERE estado = True ORDER BY precio_venta_cliente ASC LIMIT 10;"

    elif intencion == "categoria_mas_productos":
        return """
SELECT c.nombre AS categoria, COUNT(p.id) AS total_productos
FROM producto p
JOIN categoria c ON c.id = p.categoria_id
WHERE p.estado = True
GROUP BY c.nombre
ORDER BY total_productos DESC;"""

    elif intencion == "margen_ganancia":
        return """
SELECT nombre, precio_compra, precio_venta_cliente,
(precio_venta_cliente - precio_compra) AS ganancia_unitaria,
CASE WHEN precio_compra > 0 THEN ((precio_venta_cliente - precio_compra) / precio_compra * 100) ELSE 0 END AS margen_porcentaje
FROM producto WHERE estado = True ORDER BY margen_porcentaje DESC LIMIT 10;"""

    elif intencion == "productos_nuevos":
        return "SELECT nombre, fecha_crea FROM producto WHERE estado = True ORDER BY fecha_crea DESC LIMIT 10;"

    elif intencion == "productos_descuento":
        return "SELECT nombre, precio_venta_cliente, precio_venta_promocion, porcentaje_promocion FROM producto WHERE estado = True AND precio_venta_promocion > 0 LIMIT 10;"

    elif intencion == "ventas_hoy":
        return f"SELECT COUNT(*) AS cantidad, COALESCE(SUM(total), 0) AS total FROM venta WHERE fecha::date = '{hoy()}' AND estado IN ('REGISTRADA', 'FACTURADA', 'PROFORMA');"

    elif intencion == "ventas_semana":
        return f"SELECT COUNT(*) AS cantidad, COALESCE(SUM(total), 0) AS total FROM venta WHERE fecha >= date_trunc('week', '{hoy()}'::date) AND estado IN ('REGISTRADA', 'FACTURADA', 'PROFORMA');"

    elif intencion == "ventas_mes":
        return f"SELECT COUNT(*) AS cantidad, COALESCE(SUM(total), 0) AS total FROM venta WHERE EXTRACT(MONTH FROM fecha) = EXTRACT(MONTH FROM NOW()) AND EXTRACT(YEAR FROM fecha) = EXTRACT(YEAR FROM NOW()) AND estado IN ('REGISTRADA', 'FACTURADA', 'PROFORMA');"

    elif intencion == "ventas_ano":
        return f"SELECT COUNT(*) AS cantidad, COALESCE(SUM(total), 0) AS total FROM venta WHERE EXTRACT(YEAR FROM fecha) = EXTRACT(YEAR FROM NOW()) AND estado IN ('REGISTRADA', 'FACTURADA', 'PROFORMA');"

    elif intencion == "mejor_dia":
        return "SELECT fecha::date AS dia, SUM(total) AS total FROM venta WHERE estado IN ('REGISTRADA', 'FACTURADA', 'PROFORMA') GROUP BY dia ORDER BY total DESC LIMIT 5;"

    elif intencion == "peor_dia":
        return "SELECT fecha::date AS dia, SUM(total) AS total FROM venta WHERE estado IN ('REGISTRADA', 'FACTURADA', 'PROFORMA') GROUP BY dia ORDER BY total ASC LIMIT 5;"

    elif intencion == "venta_mas_alta":
        return "SELECT id, total, fecha FROM venta WHERE estado IN ('REGISTRADA', 'FACTURADA', 'PROFORMA') ORDER BY total DESC LIMIT 1;"

    elif intencion == "venta_mas_baja":
        return "SELECT id, total, fecha FROM venta WHERE estado IN ('REGISTRADA', 'FACTURADA', 'PROFORMA') AND total > 0 ORDER BY total ASC LIMIT 1;"

    elif intencion == "conteo_ventas_hoy":
        return f"SELECT COUNT(*) AS cantidad FROM venta WHERE fecha::date = '{hoy()}' AND estado IN ('REGISTRADA', 'FACTURADA', 'PROFORMA');"

    elif intencion == "promedio_diario":
        return """
SELECT AVG(diario.total) AS promedio_diario FROM (
    SELECT fecha::date AS dia, SUM(total) AS total
    FROM venta WHERE estado IN ('REGISTRADA', 'FACTURADA', 'PROFORMA')
    GROUP BY dia
) diario;"""

    elif intencion == "promedio_mensual":
        return """
SELECT AVG(mensual.total) AS promedio_mensual FROM (
    SELECT DATE_TRUNC('month', fecha) AS mes, SUM(total) AS total
    FROM venta WHERE estado IN ('REGISTRADA', 'FACTURADA', 'PROFORMA')
    GROUP BY mes
) mensual;"""

    elif intencion == "ganancia_hoy":
        return f"""
SELECT COALESCE(SUM(vd.cantidad * (vd.precio_unitario - vd.precio_compra)), 0) AS ganancia_estimada
FROM venta_detalle vd
JOIN venta v ON v.id = vd.venta_id
WHERE v.fecha::date = '{hoy()}' AND v.estado IN ('REGISTRADA', 'FACTURADA', 'PROFORMA');"""

    elif intencion == "ganancia_mes":
        return f"""
SELECT COALESCE(SUM(vd.cantidad * (vd.precio_unitario - vd.precio_compra)), 0) AS ganancia_estimada
FROM venta_detalle vd
JOIN venta v ON v.id = vd.venta_id
WHERE EXTRACT(MONTH FROM v.fecha) = EXTRACT(MONTH FROM NOW()) AND EXTRACT(YEAR FROM v.fecha) = EXTRACT(YEAR FROM NOW()) AND v.estado IN ('REGISTRADA', 'FACTURADA', 'PROFORMA');"""

    elif intencion == "ventas_anuladas":
        return f"""
SELECT COUNT(*) AS cantidad, COALESCE(SUM(total), 0) AS total_anulado
FROM venta WHERE estado = 'ANULADA' AND EXTRACT(MONTH FROM fecha) = EXTRACT(MONTH FROM NOW()) AND EXTRACT(YEAR FROM fecha) = EXTRACT(YEAR FROM NOW());"""

    elif intencion == "ultima_venta":
        return "SELECT id, total, fecha, estado FROM venta WHERE estado IN ('REGISTRADA', 'FACTURADA', 'PROFORMA') ORDER BY fecha DESC LIMIT 1;"

    elif intencion == "productos_mas_ingresos":
        return """
SELECT vd.nombre_producto, SUM(vd.subtotal) AS total_ingresos,
SUM(vd.cantidad * (vd.precio_unitario - vd.precio_compra)) AS ganancia_estimada
FROM venta_detalle vd
JOIN venta v ON v.id = vd.venta_id
WHERE v.estado IN ('REGISTRADA', 'FACTURADA', 'PROFORMA')
GROUP BY vd.nombre_producto
ORDER BY total_ingresos DESC
LIMIT 10;"""

    elif intencion == "dia_mas_ventas":
        return """
SELECT EXTRACT(DOW FROM fecha) AS dia_semana,
CASE EXTRACT(DOW FROM fecha)
    WHEN 0 THEN 'Domingo' WHEN 1 THEN 'Lunes' WHEN 2 THEN 'Martes' WHEN 3 THEN 'Miercoles'
    WHEN 4 THEN 'Jueves' WHEN 5 THEN 'Viernes' WHEN 6 THEN 'Sabado'
END AS nombre_dia,
COUNT(*) AS cantidad, SUM(total) AS total
FROM venta WHERE estado IN ('REGISTRADA', 'FACTURADA', 'PROFORMA')
GROUP BY dia_semana ORDER BY total DESC;"""

    elif intencion == "hora_mas_ventas":
        return """
SELECT EXTRACT(HOUR FROM fecha) AS hora, COUNT(*) AS cantidad, SUM(total) AS total
FROM venta WHERE estado IN ('REGISTRADA', 'FACTURADA', 'PROFORMA')
GROUP BY hora ORDER BY total DESC LIMIT 5;"""

    elif intencion == "comparar_meses":
        return """
SELECT DATE_TRUNC('month', fecha)::date AS mes, COUNT(*) AS cantidad, SUM(total) AS total
FROM venta WHERE estado IN ('REGISTRADA', 'FACTURADA', 'PROFORMA') AND fecha >= NOW() - INTERVAL '3 months'
GROUP BY mes ORDER BY mes DESC;"""

    elif intencion == "productos_crecieron":
        return "SELECT vd.nombre_producto, SUM(vd.cantidad) AS total_vendido FROM venta_detalle vd JOIN venta v ON v.id = vd.venta_id WHERE v.estado IN ('REGISTRADA', 'FACTURADA', 'PROFORMA') AND v.fecha >= NOW() - INTERVAL '30 days' GROUP BY vd.nombre_producto ORDER BY total_vendido DESC LIMIT 10;"

    elif intencion == "productos_cayeron":
        return "SELECT vd.nombre_producto, SUM(vd.cantidad) AS total_vendido FROM venta_detalle vd JOIN venta v ON v.id = vd.venta_id WHERE v.estado IN ('REGISTRADA', 'FACTURADA', 'PROFORMA') AND v.fecha >= NOW() - INTERVAL '30 days' GROUP BY vd.nombre_producto ORDER BY total_vendido ASC LIMIT 10;"

    elif intencion == "mejores_clientes":
        return """
SELECT CONCAT(p.first_name, ' ', p.last_name) AS cliente, COUNT(v.id) AS compras, SUM(v.total) AS total_gastado
FROM venta v
JOIN persona p ON p.id = v.cliente_id
WHERE v.estado IN ('REGISTRADA', 'FACTURADA', 'PROFORMA')
GROUP BY p.first_name, p.last_name
ORDER BY total_gastado DESC
LIMIT 10;"""

    elif intencion == "clientes_nuevos":
        return """
SELECT CONCAT(p.first_name, ' ', p.last_name) AS cliente, MIN(v.fecha) AS primera_compra
FROM venta v
JOIN persona p ON p.id = v.cliente_id
WHERE v.estado IN ('REGISTRADA', 'FACTURADA', 'PROFORMA')
GROUP BY p.first_name, p.last_name
HAVING MIN(v.fecha) >= NOW() - INTERVAL '30 days'
ORDER BY primera_compra DESC;"""

    elif intencion == "clientes_frecuentes":
        return """
SELECT CONCAT(p.first_name, ' ', p.last_name) AS cliente, COUNT(v.id) AS compras, SUM(v.total) AS total_gastado
FROM venta v
JOIN persona p ON p.id = v.cliente_id
WHERE v.estado IN ('REGISTRADA', 'FACTURADA', 'PROFORMA')
GROUP BY p.first_name, p.last_name
ORDER BY compras DESC
LIMIT 10;"""

    elif intencion == "clientes_inactivos":
        return """
SELECT CONCAT(p.first_name, ' ', p.last_name) AS cliente, MAX(v.fecha) AS ultima_compra
FROM venta v
JOIN persona p ON p.id = v.cliente_id
WHERE v.estado IN ('REGISTRADA', 'FACTURADA', 'PROFORMA')
GROUP BY p.first_name, p.last_name
HAVING MAX(v.fecha) < NOW() - INTERVAL '90 days'
ORDER BY ultima_compra ASC;"""

    elif intencion == "ultima_compra_cliente":
        return """
SELECT CONCAT(p.first_name, ' ', p.last_name) AS cliente, v.total, v.fecha
FROM venta v
JOIN persona p ON p.id = v.cliente_id
WHERE v.estado IN ('REGISTRADA', 'FACTURADA', 'PROFORMA')
ORDER BY v.fecha DESC
LIMIT 1;"""

    elif intencion == "proveedor_mas_compras":
        return """
SELECT pr.ruc AS proveedor_ruc, COUNT(c.id) AS compras, COALESCE(SUM(c.total), 0) AS total_gastado
FROM compra c
JOIN proveedor pr ON pr.persona_ptr_id = c.proveedor_id
GROUP BY pr.ruc
ORDER BY compras DESC
LIMIT 10;"""

    elif intencion == "proveedor_mas_productos":
        return """
SELECT pr.ruc AS proveedor_ruc, COUNT(pp.id) AS productos
FROM proveedor_producto pp
JOIN proveedor pr ON pr.persona_ptr_id = pp.proveedor_id
GROUP BY pr.ruc
ORDER BY productos DESC
LIMIT 10;"""

    elif intencion == "ultima_compra":
        return "SELECT id, total, fecha_contable FROM compra WHERE estado = True ORDER BY fecha_contable DESC LIMIT 1;"

    elif intencion == "gasto_compras":
        return f"""
SELECT COUNT(*) AS cantidad, COALESCE(SUM(total), 0) AS total_gastado
FROM compra WHERE estado = True AND EXTRACT(MONTH FROM fecha_contable) = EXTRACT(MONTH FROM NOW()) AND EXTRACT(YEAR FROM fecha_contable) = EXTRACT(YEAR FROM NOW());"""

    elif intencion == "reporte_ventas":
        return f"""
SELECT COUNT(*) AS total_ventas, COALESCE(SUM(total), 0) AS total_ingresos,
COALESCE(AVG(total), 0) AS promedio_venta,
COALESCE(MIN(total), 0) AS venta_minima, COALESCE(MAX(total), 0) AS venta_maxima
FROM venta WHERE estado IN ('REGISTRADA', 'FACTURADA', 'PROFORMA') AND EXTRACT(MONTH FROM fecha) = EXTRACT(MONTH FROM NOW()) AND EXTRACT(YEAR FROM fecha) = EXTRACT(YEAR FROM NOW());"""

    elif intencion == "reporte_inventario":
        return """
SELECT COUNT(*) AS total_productos,
COALESCE(SUM(stock), 0) AS unidades_totales,
COALESCE(SUM(precio_compra * stock), 0) AS valor_inventario_compra,
COALESCE(SUM(precio_venta_cliente * stock), 0) AS valor_inventario_venta
FROM producto WHERE estado = True;"""

    elif intencion == "resumen_mes":
        return f"""
SELECT
    (SELECT COUNT(*) FROM venta WHERE estado IN ('REGISTRADA', 'FACTURADA', 'PROFORMA') AND EXTRACT(MONTH FROM fecha) = EXTRACT(MONTH FROM NOW()) AND EXTRACT(YEAR FROM fecha) = EXTRACT(YEAR FROM NOW())) AS ventas_mes,
    (SELECT COALESCE(SUM(total), 0) FROM venta WHERE estado IN ('REGISTRADA', 'FACTURADA', 'PROFORMA') AND EXTRACT(MONTH FROM fecha) = EXTRACT(MONTH FROM NOW()) AND EXTRACT(YEAR FROM fecha) = EXTRACT(YEAR FROM NOW())) AS ingresos_mes,
    (SELECT COUNT(*) FROM producto WHERE estado = True) AS total_productos,
    (SELECT COUNT(*) FROM producto WHERE estado = True AND stock = 0) AS agotados,
    (SELECT COUNT(*) FROM cliente) AS total_clientes;"""

    elif intencion == "resumen_semana":
        return f"""
SELECT
    (SELECT COUNT(*) FROM venta WHERE estado IN ('REGISTRADA', 'FACTURADA', 'PROFORMA') AND fecha >= date_trunc('week', NOW())) AS ventas_semana,
    (SELECT COALESCE(SUM(total), 0) FROM venta WHERE estado IN ('REGISTRADA', 'FACTURADA', 'PROFORMA') AND fecha >= date_trunc('week', NOW())) AS ingresos_semana,
    (SELECT COUNT(*) FROM venta WHERE fecha::date = '{hoy()}' AND estado IN ('REGISTRADA', 'FACTURADA', 'PROFORMA')) AS ventas_hoy,
    (SELECT COALESCE(SUM(total), 0) FROM venta WHERE fecha::date = '{hoy()}' AND estado IN ('REGISTRADA', 'FACTURADA', 'PROFORMA')) AS ingresos_hoy;"""

    elif intencion == "resumen_ejecutivo":
        return f"""
SELECT
    (SELECT COUNT(*) FROM venta WHERE estado IN ('REGISTRADA', 'FACTURADA', 'PROFORMA') AND EXTRACT(MONTH FROM fecha) = EXTRACT(MONTH FROM NOW()) AND EXTRACT(YEAR FROM fecha) = EXTRACT(YEAR FROM NOW())) AS ventas_mes,
    (SELECT COALESCE(SUM(total), 0) FROM venta WHERE estado IN ('REGISTRADA', 'FACTURADA', 'PROFORMA') AND EXTRACT(MONTH FROM fecha) = EXTRACT(MONTH FROM NOW()) AND EXTRACT(YEAR FROM fecha) = EXTRACT(YEAR FROM NOW())) AS ingresos_mes,
    (SELECT COUNT(*) FROM producto WHERE estado = True) AS total_productos,
    (SELECT COUNT(*) FROM producto WHERE estado = True AND stock <= COALESCE(stock_minimo, 5)) AS productos_criticos,
    (SELECT COUNT(*) FROM cliente) AS total_clientes,
    (SELECT COALESCE(SUM(total), 0) FROM compra WHERE estado = True AND EXTRACT(MONTH FROM fecha_contable) = EXTRACT(MONTH FROM NOW()) AND EXTRACT(YEAR FROM fecha_contable) = EXTRACT(YEAR FROM NOW())) AS compras_mes;"""

    elif intencion == "producto_especifico":
        nombre = extraer_nombre_producto(pregunta)
        if nombre:
            return f"SELECT * FROM producto WHERE LOWER(nombre) LIKE '%{nombre.lower()}%' AND estado = True LIMIT 1;"
        return None

    elif intencion == "productos_precio_alto":
        m = re.search(r"(\d+(?:\.\d+)?)", pregunta)
        precio = m.group(1) if m else "5"
        return f"SELECT nombre, precio_venta_cliente, stock FROM producto WHERE precio_venta_cliente > {precio} AND estado = True ORDER BY precio_venta_cliente DESC LIMIT 20;"

    elif intencion == "ventas_recientes":
        m = re.search(r"(\d+)", pregunta)
        dias = m.group(1) if m else "30"
        return f"SELECT id, total, fecha FROM venta WHERE estado IN ('REGISTRADA', 'FACTURADA', 'PROFORMA') AND fecha >= NOW() - INTERVAL '{dias} days' ORDER BY fecha DESC LIMIT 20;"

    return None


def extraer_nombre_producto(pregunta):
    p = pregunta.lower()
    for palabra in ["de ", "del ", "el ", "la ", "informacion del producto ", "informacion de "]:
        p = p.replace(palabra, " ")
    p = p.strip()
    for patron in [
        r"muestrame\s(?:informacion\s)?(?:del\s)?(?:\w+\s)?producto\s(.+?)(?:\?|$)",
        r"informacion\sdel\sproducto\s(.+?)(?:\?|$)",
        r"(?:cuanto|cual)\s(?:es\s)?(?:el\s)?precio\s(?:del?\s)?(.+?)(?:\?|$)",
        r"(?:cuanto|cuantas)\sunidades\svendi\s(?:de\s)?(.+?)(?:\?|$)",
        r"(?:cuanto|cuanta)\sstock\s(?:queda|hay)\s(?:de\s)?(.+?)(?:\?|$)",
        r"(?:quien|que)\scompra\smas\s(.+?)(?:\?|$)",
        r"(?:cual\ses\sla\s)?utilidad\s(?:del\s)?(.+?)(?:\?|$)",
    ]:
        m = re.search(patron, pregunta.lower())
        if m:
            return m.group(1).strip().title()
    return None


_EMPLEADOS_CACHE = None


def _cargar_empleados():
    """Retorna dict {nombre_completo_lower: id} de todos los empleados activos."""
    global _EMPLEADOS_CACHE
    if _EMPLEADOS_CACHE is not None:
        return _EMPLEADOS_CACHE
    from .db import ejecutar_consulta
    r = ejecutar_consulta(
        "SELECT p.id, p.first_name, p.last_name FROM persona p "
        "JOIN empleado e ON e.persona_ptr_id = p.id WHERE p.estado = True",
        use_cache=True
    )
    _EMPLEADOS_CACHE = {}
    if "error" not in r and r.get("datos"):
        for fila in r["datos"]:
            nombre = f"{fila[1]} {fila[2]}".strip().lower()
            _EMPLEADOS_CACHE[nombre] = fila[0]
    return _EMPLEADOS_CACHE


def _buscar_empleado_en_pregunta(pregunta):
    """Busca si la pregunta menciona un empleado conocido. Retorna (id, nombre) o None."""
    p_lower = pregunta.lower()
    empleados = _cargar_empleados()
    for nombre, eid in empleados.items():
        partes = nombre.split()
        # Coincidencia por apellido
        if len(partes) == 2 and partes[1] in p_lower:
            return eid, nombre.title()
        # Coincidencia por nombre completo
        if nombre in p_lower:
            return eid, nombre.title()
    # Segunda pasada: solo primer nombre
    for nombre, eid in empleados.items():
        partes = nombre.split()
        if len(partes) >= 1 and partes[0] in p_lower.split():
            return eid, nombre.title()
    return None


def obtener_contexto_estrategico():
    consultas = [
        ("inventario", "SELECT COUNT(*) AS total_productos, COALESCE(SUM(stock), 0) AS unidades, "
         "COALESCE(SUM(CASE WHEN stock <= COALESCE(stock_minimo, 5) THEN 1 ELSE 0 END), 0) AS criticos "
         "FROM producto WHERE estado = True;"),
        ("ventas_mensuales", "SELECT EXTRACT(MONTH FROM fecha) AS mes, SUM(total) AS total "
         "FROM venta WHERE estado IN ('REGISTRADA', 'FACTURADA', 'PROFORMA') AND fecha >= NOW() - INTERVAL '3 months' "
         "GROUP BY mes ORDER BY mes;"),
        ("ventas_mes", f"SELECT COUNT(*) AS ventas_mes, COALESCE(SUM(total), 0) AS ingresos_mes "
         f"FROM venta WHERE estado IN ('REGISTRADA', 'FACTURADA', 'PROFORMA') AND EXTRACT(MONTH FROM fecha) = EXTRACT(MONTH FROM NOW()) "
         f"AND EXTRACT(YEAR FROM fecha) = EXTRACT(YEAR FROM NOW());"),
        ("clientes", "SELECT COUNT(*) AS total_clientes FROM cliente;"),
    ]
    resultado = {}
    for nombre, sql in consultas:
        r = ejecutar_consulta(sql, use_cache=True)
        if "error" not in r and r.get("datos"):
            resultado[nombre] = {"columnas": r["columnas"], "datos": r["datos"]}
    return resultado


# ========== FUNCION PRINCIPAL ==========

def _generar_sql_llm_con_validacion(pregunta, max_intentos=2):
    """LLM SQL generation with validation + correction (like HF system)."""
    esquema = _preparar_esquema_para_llm()
    prompt = f"""{esquema}

INSTRUCCIONES:
- Genera SOLO la consulta SQL para PostgreSQL
- Usa EXACTAMENTE los nombres de columna del esquema de arriba
- Si la pregunta menciona un empleado, usa persona.first_name ILIKE o persona.last_name ILIKE
- Por defecto filtra venta.estado IN ('REGISTRADA', 'FACTURADA', 'PROFORMA') (todas las ventas activas). Si preguntan por un estado especifico, filtrar solo ese.
- Incluye COALESCE en SUM() para evitar NULL
- Devuelve SOLO el SQL, sin explicaciones, terminando con ;

Pregunta: "{pregunta}"
SQL:"""

    for intento in range(max_intentos):
        try:
            resp = _completar_ollama(
                messages=[{"role": "user", "content": prompt}],
                max_tokens=300, temperature=0.0,
            )
            sql = _limpiar_sql_llm(resp)
            if not sql:
                continue

            error = _validar_columnas_sql(sql)
            if not error:
                return sql  # SQL valido

            # Correction with error feedback
            prompt = f"""{esquema}
SQL invalido: {sql}
Error: {error}
Pregunta original: "{pregunta}"
Corrige la consulta usando SOLO los nombres del esquema. SQL:"""
        except Exception:
            continue
    return None


def generar_sql(pregunta):
    """SQL generation: LLM first (like HF system), template fallback."""
    sql = _generar_sql_llm_con_validacion(pregunta)
    if sql:
        return sql
    intencion = detectar_intencion(pregunta)
    if intencion:
        return generar_sql_template(intencion, pregunta)
    return None


# ========== ESQUEMA DINAMICO PARA LLM ==========

_ESQUEMA_LLM = None


def _preparar_esquema_para_llm():
    """Schema with relationships formatted for LLM prompts."""
    global _ESQUEMA_LLM
    if _ESQUEMA_LLM:
        return _ESQUEMA_LLM

    texto = """BASE DE DATOS POSTGRESQL - Tablas y columnas exactas:
"""
    for tabla, columnas in sorted(ESQUEMA.items()):
        texto += f"  {tabla}: {', '.join(columnas)}\n"

    texto += """
RELACIONES CLAVE (foreign keys):
  venta.usuario_id → persona.id (empleado que registro la venta)
  venta.cliente_id → cliente.persona_ptr_id (cliente que compro)
  venta.estado → valores: REGISTRADA, FACTURADA, ANULADA, PROFORMA
  venta_detalle.venta_id → venta.id
  venta_detalle.producto_id → producto.id
  empleado.persona_ptr_id → persona.id
  cliente.persona_ptr_id → persona.id
  persona.first_name + persona.last_name = nombre completo del empleado/cliente

NOTAS IMPORTANTES:
- Usa EXACTAMENTE los nombres de columna del esquema, sin alias inventados
- Para ventas usa la columna venta.total, NO venta.subtotal
- Por defecto incluye estado IN ('REGISTRADA', 'FACTURADA', 'PROFORMA') (ventas activas + cotizaciones). Si preguntan por un estado especifico, filtrar solo ese.
- PostgreSQL: usa CURRENT_DATE, EXTRACT, DATE_TRUNC, NOW(), ILIKE para busquedas
- Para sumar ventas: COALESCE(SUM(venta.total), 0)
"""
    _ESQUEMA_LLM = texto
    return _ESQUEMA_LLM


def _validar_columnas_sql(sql):
    """Valida que las columnas referenciadas existan en el esquema."""
    refs = re.findall(r'(\w+)\.(\w+)', sql)
    for tabla_orig, col in refs:
        t = tabla_orig.lower()
        if t in ('now', 'current_date', 'current_timestamp', 'date_trunc', 'extract', 'coalesce', 'sum', 'count', 'avg', 'min', 'max', 'cast', 'round', 'nullif'):
            continue
        # Find matching table
        match = None
        for tbl in ESQUEMA:
            if tbl.lower() == t:
                match = tbl
                break
        if not match:
            for tbl in ESQUEMA:
                if t in tbl.lower():
                    match = tbl
                    break
        if match:
            col_lower = col.lower()
            cols_validas = [c.lower() for c in ESQUEMA[match]]
            if col_lower not in cols_validas:
                return f"Columna '{col}' no existe en tabla '{match}'. Columnas: {', '.join(ESQUEMA[match][:8])}"
    return None


def _limpiar_sql_llm(respuesta):
    """Extrae SQL de la respuesta del LLM."""
    if not respuesta:
        return None
    texto = respuesta.strip()
    texto = re.sub(r'```sql\s*', '', texto, flags=re.IGNORECASE)
    texto = re.sub(r'```', '', texto)
    texto = texto.replace('\n', ' ').strip()
    m = re.search(r'(SELECT\s.+?;)', texto, re.IGNORECASE | re.DOTALL)
    if m:
        return re.sub(r'\s+', ' ', m.group(1)).strip()
    if texto.upper().startswith('SELECT'):
        idx = texto.find(';')
        return (texto[:idx+1] if idx >= 0 else texto).strip()
    return None


def generar_sql_llm(pregunta, intento=1):
    """Genera SQL via LLM usando el esquema real."""
    esquema = _preparar_esquema_para_llm()
    prompt = f"""{esquema}

INSTRUCCIONES:
- Genera SOLO la consulta SQL para PostgreSQL
- Usa EXACTAMENTE los nombres de columna del esquema de arriba
- Si la pregunta menciona un empleado, usa persona.first_name ILIKE o persona.last_name ILIKE
- Por defecto filtra venta.estado IN ('REGISTRADA', 'FACTURADA', 'PROFORMA') (todas las ventas activas). Si preguntan por un estado especifico, filtrar solo ese.
- Incluye COALESCE en SUM() para evitar NULL
- Devuelve SOLO el SQL, sin explicaciones, terminando con ;

Pregunta: "{pregunta}"
SQL:"""
    try:
        resp = _completar_ollama(
            messages=[{"role": "user", "content": prompt}],
            max_tokens=300,
            temperature=0.0,
        )
        sql = _limpiar_sql_llm(resp)
        if not sql:
            return None

        # Validate columns
        error = _validar_columnas_sql(sql)
        if error and intento < 3:
            # Retry with error feedback
            prompt2 = f"""{esquema}

El SQL generado tiene un error de columna: {error}
Corrige la consulta usando SOLO los nombres del esquema.

SQL erroneo: {sql}

Pregunta original: "{pregunta}"
SQL corregido:"""
            resp2 = _completar_ollama(
                messages=[{"role": "user", "content": prompt2}],
                max_tokens=300,
                temperature=0.0,
            )
            sql2 = _limpiar_sql_llm(resp2)
            if sql2 and not _validar_columnas_sql(sql2):
                return sql2
            return generar_sql_llm(pregunta, intento + 1)

        if not error:
            return sql
        return None
    except Exception:
        return None


def _es_dato_vacio(datos):
    """Retorna True si los datos no tienen filas o todos los valores numericos son 0."""
    if not datos or not isinstance(datos, dict) or "columnas" not in datos:
        return True
    filas = datos.get("datos", [])
    if not filas:
        return True
    for fila in filas:
        for v in fila:
            try:
                if float(v) != 0:
                    return False
            except (ValueError, TypeError):
                if str(v).strip():
                    return False
    return True


def generar_respuesta_natural(pregunta, datos, sql_usado, empleado_nombre=None):
    if not datos or not isinstance(datos, dict) or "columnas" not in datos:
        return "No se obtuvieron datos para tu consulta."

    filas = datos["datos"]
    if not filas or _es_dato_vacio(datos):
        return "No se encontraron datos que coincidan con tu consulta."

    columnas = datos["columnas"]
    emp_context = f" del empleado {empleado_nombre}" if empleado_nombre else ""

    texto_datos = f"Total filas: {len(filas)}\n"
    texto_datos += f"Columnas: {', '.join(columnas)}\n"
    for i, fila in enumerate(filas[:8], 1):
        items = []
        for j, col in enumerate(columnas):
            if j < len(fila):
                val = fila[j]
                if isinstance(val, float) or (isinstance(val, int) and col.lower() in ("total", "precio", "subtotal", "monto", "ingreso", "ganancia", "costo")):
                    val = f"${float(val):.2f}"
                items.append(f"{col}={val}")
        texto_datos += f"  {i}. {' | '.join(items)}\n"
    if len(filas) > 8:
        texto_datos += f"  ... y {len(filas) - 8} mas\n"

    prompt = f"""{_preparar_esquema_para_llm()}

Datos obtenidos:
{texto_datos}

Pregunta del usuario: "{pregunta}{emp_context}"

Interpreta los datos de forma clara y profesional. Menciona:
- Cifras concretas de los resultados (totales, cantidades, promedios)
- Si hay tendencias o patrones relevantes
- Comparaciones si aplica (vs mes anterior, vs hoy, etc.)
- Cualquier hallazgo importante

Maximo 3 parrafos. No inventes datos que no esten en los resultados."""

    try:
        resp = _completar_ollama(
            messages=[
                {"role": "system", "content": "Eres un analista de negocios profesional. Responde en español con cifras concretas de los datos obtenidos."},
                {"role": "user", "content": prompt},
            ],
            max_tokens=250,
            temperature=0.15,
        )
        if resp and len(resp) > 10:
            return resp.strip()
    except Exception:
        pass

    return _formatear_respuesta_simple(pregunta, datos, empleado_nombre)


def _formatear_respuesta_simple(pregunta, datos, empleado_nombre=None):
    if not datos or not datos.get("datos"):
        return "No dispongo de esa informacion."

    filas = datos["datos"]
    columnas = datos["columnas"]
    emp = f" de {empleado_nombre}" if empleado_nombre else ""

    respuesta = f"Resultados{emp}:\n"
    for fila in filas[:15]:
        partes = []
        for i, col in enumerate(columnas):
            if i < len(fila):
                val = f"${float(fila[i]):.2f}" if isinstance(fila[i], (int, float)) and col.lower() in ("total", "subtotal", "precio", "monto", "ingreso", "ganancia") else str(fila[i])
                partes.append(f"{col}: {val}")
        respuesta += " | ".join(partes) + "\n"
    if len(filas) > 15:
        respuesta += f"... y {len(filas) - 15} registros mas."
    return respuesta.strip()


def _contexto_tiene_datos(contexto):
    """Retorna True si el contexto tiene al menos un valor numerico > 0."""
    if not contexto:
        return False
    for nombre, datos in contexto.items():
        filas = datos.get("datos", [])
        if not filas:
            continue
        for fila in filas:
            for v in fila:
                try:
                    if float(v) > 0:
                        return True
                except (ValueError, TypeError):
                    if str(v).strip():
                        return True
    return False


def generar_respuesta_estrategica(pregunta):
    contexto = obtener_contexto_estrategico()

    if not _contexto_tiene_datos(contexto):
        return "No dispongo de suficiente informacion para responder esa pregunta con los datos actuales."

    # Respuesta base: numeros concretos (siempre disponible)
    base = _formatear_respuesta_estrategica_simple(pregunta, contexto)

    # Intentar enriquecer con LLM (si falla, devolver base)
    contexto_texto = _dict_contexto_a_texto(contexto)
    prompt = (
        f"Resume estos datos en UNA linea con el cambio mas relevante:\n"
        f"Datos: {contexto_texto}\n"
        f"Ejemplo: 'Ventas: $500 (subio 20% vs mes anterior) | Productos: 10 | Clientes: 8'\n"
        f"Respuesta (solo una linea, solo hechos):"
    )

    try:
        resp = _completar_ollama(
            messages=[
                {"role": "system", "content": "Resumes datos. Respondes SOLO con numeros y una tendencia. NUNCA consejos."},
                {"role": "user", "content": prompt},
            ],
            max_tokens=80,
            temperature=0.01,
        )
        if resp and len(resp) > 15 and "$" in resp:
            return resp.strip()
        return base
    except Exception:
        return base


def _dict_contexto_a_texto(contexto):
    if not contexto:
        return ""
    partes = []
    for nombre, datos in contexto.items():
        if not datos.get("datos"):
            continue
        cols = datos["columnas"]
        for fila in datos["datos"]:
            d = dict(zip(cols, fila))
            partes.append(" | ".join(f"{k}={v}" for k, v in d.items()))
    return "\n".join(partes) if partes else ""


def _formatear_respuesta_estrategica_simple(pregunta, contexto):
    if not contexto:
        return "No dispongo de suficiente informacion para esa pregunta. Contacte con el administrador."

    partes = []
    vm = contexto.get("ventas_mes", {})
    if vm.get("datos"):
        f = vm["datos"][0]
        cols = vm["columnas"]
        d = dict(zip(cols, f))
        ventas = d.get('ventas_mes', '?')
        ingresos = f"${float(d.get('ingresos_mes', 0)):.2f}"
        partes.append(f"Ventas del mes: {ventas} | Ingresos: {ingresos}")

    vm_mensuales = contexto.get("ventas_mensuales", {})
    if vm_mensuales.get("datos") and len(vm_mensuales["datos"]) > 1:
        meses = []
        for fila in vm_mensuales["datos"]:
            cols = vm_mensuales["columnas"]
            d = dict(zip(cols, fila))
            meses.append((int(d.get('mes', 0)), float(d.get('total', 0))))
        if len(meses) >= 2:
            ult = meses[-1][1]
            ant = meses[-2][1]
            if ant > 0:
                cambio = ((ult - ant) / ant) * 100
                direccion = "subio" if cambio > 0 else "bajo"
                partes.append(f"Tendencia: {direccion} {abs(cambio):.0f}% vs mes anterior")

    inv = contexto.get("inventario", {})
    if inv.get("datos"):
        f = inv["datos"][0]
        cols = inv["columnas"]
        d = dict(zip(cols, f))
        partes.append(f"Productos: {d.get('total_productos', '?')} | Stock critico: {d.get('criticos', '?')}")

    cl = contexto.get("clientes", {})
    if cl.get("datos"):
        f = cl["datos"][0]
        cols = cl["columnas"]
        d = dict(zip(cols, f))
        partes.append(f"Clientes: {d.get('total_clientes', '?')}")

    return "\n".join(partes) if partes else "Datos disponibles."

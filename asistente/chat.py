import re
import os
import pandas as pd
from datetime import datetime

from asistente.ai_engine import (
    generar_sql,
    generar_respuesta_natural,
    generar_respuesta_estrategica,
    _formatear_respuesta_estrategica_simple,
    obtener_contexto_estrategico,
    _buscar_empleado_en_pregunta,
    _preparar_esquema_para_llm,
    _completar_ollama,
    _limpiar_sql_llm,
    ESQUEMA_TEXTO,
)
from asistente.db import ejecutar_consulta
from asistente.pdf_report import generar_pdf, generar_pdf_estrategico


_PALABRAS_VENTA = ["venta", "vendio", "vendiste", "vendido", "vendi", "ingreso", "factura",
                   "compro", "compraste", "comprado", "cliente", "comprobante", "total"]


def _es_consulta_venta(sql):
    """Detecta si un SQL involucra la tabla venta."""
    return "venta" in sql.lower() and ("venta_detalle" not in sql.lower())


def _aplicar_filtro_empleado(sql, pregunta):
    """Si la pregunta menciona un empleado y SQL es de ventas, agrega filtro."""
    empleado = _buscar_empleado_en_pregunta(pregunta)
    if not empleado:
        return sql, None
    eid, nombre = empleado
    sql_lower = sql.lower()
    if not any(p in sql_lower for p in _PALABRAS_VENTA):
        return sql, None
    if "venta" not in sql_lower:
        return sql, None
    if sql_lower.count("select") > 1:
        return sql, nombre
    prefijo = "v." if "v.estado" in sql_lower or "v.fecha" in sql_lower else "venta."
    cond = f"{prefijo}usuario_id = {eid}"
    sql_clean = sql.rstrip(";\n\r ")
    if "where" in sql_lower:
        patron = re.compile(r"(\bWHERE\b.*?)(\bORDER\s+BY\b|\bLIMIT\b|\bGROUP\s+BY\b|\s*;?\s*$)", re.IGNORECASE | re.DOTALL)
        m = patron.search(sql_clean)
        if m:
            sql_mod = sql_clean[:m.end(1)] + f" AND {cond} " + sql_clean[m.start(2):]
        else:
            sql_mod = sql_clean + f" AND {cond}"
    else:
        # No WHERE - insertar antes de ORDER BY/LIMIT/GROUP BY
        patron = re.compile(r"(\bORDER\s+BY\b|\bLIMIT\b|\bGROUP\s+BY\b|\s*;?\s*$)", re.IGNORECASE | re.DOTALL)
        m = patron.search(sql_clean)
        if m:
            sql_mod = sql_clean[:m.start(1)] + f" WHERE {cond} " + sql_clean[m.start(1):]
        else:
            sql_mod = sql_clean + f" WHERE {cond}"
    return sql_mod.strip(), nombre


def _detectar_estado_en_pregunta(pregunta):
    """Retorna lista de estado(s) mencionados, o None."""
    p = pregunta.lower()
    if "facturada" in p or "facturado" in p or "marcada" in p or "cobrada" in p:
        return ["FACTURADA"]
    if "registrada" in p or "registrado" in p:
        return ["REGISTRADA"]
    if "anulada" in p or "anulado" in p or "cancelada" in p or "cancelado" in p:
        return ["ANULADA"]
    if "proforma" in p or "cotizacion" in p or "cotización" in p:
        return ["PROFORMA"]
    return None


def _aplicar_filtro_estado(sql, pregunta):
    """Si la pregunta menciona un estado, reemplaza el filtro en el SQL."""
    estados = _detectar_estado_en_pregunta(pregunta)
    if not estados:
        return sql
    estados_sql = ", ".join(f"'{e}'" for e in estados)
    nuevo = f"estado IN ({estados_sql})"

    # Reemplazar cualquier filtro de estado existente
    sql_mod = re.sub(
        r"estado\s+(?:IN\s*\([^)]+\)|=\s*'[^']+')",
        nuevo,
        sql,
        flags=re.IGNORECASE,
        count=1,
    )
    return sql_mod


def limpiar_entrada(texto):
    if not texto:
        return ""
    texto = texto.strip()
    texto = re.sub(r"[#@$%^&*<>{}[\]\\|~`]", "", texto)
    texto = re.sub(r"\b[A-Z0-9]{6,}\b", "", texto)
    texto = re.sub(r"\s+", " ", texto).strip()
    return texto


WELCOME = """Bienvenido al **Asistente Inteligente** de **Teseracto Engine**.

Escribe tu pregunta sobre inventario, ventas, clientes, compras o el negocio en general.
El asistente analizara tus datos y te dara una respuesta clara.

**Ejemplos:**
- Cuantos productos tengo en inventario?
- Cuanto vendi este mes?
- Que productos debo reabastecer?
- Genera un reporte de ventas
- Como puedo mejorar las ganancias?

Escribe **"esquema"** para ver las tablas disponibles."""


def chat_responder(mensaje, history):
    if not mensaje or not mensaje.strip():
        return history, None

    msg = limpiar_entrada(mensaje)
    if not msg:
        return history, None

    if msg.lower() in ["ayuda", "help", "comandos"]:
        history.append({"role": "user", "content": mensaje})
        history.append({"role": "assistant", "content": "Escribe tu pregunta en lenguaje natural sobre inventario, ventas, clientes, compras. El asistente analiza los datos y responde. Escribe **esquema** para ver las tablas disponibles."})
        return history, None

    if msg.lower() in ["esquema", "schema", "tablas"]:
        history.append({"role": "user", "content": mensaje})
        history.append({"role": "assistant", "content": f"**Tablas disponibles:**\n\n```\n{ESQUEMA_TEXTO}\n```"})
        return history, None

    history.append({"role": "user", "content": mensaje})

    sql = generar_sql(msg)
    pdf_file = None

    # Detectar si el usuario pide reporte/PDF
    pide_reporte = bool(re.search(r"reporte|informe|pdf|genera", msg.lower()))

    if not sql:
        contexto = obtener_contexto_estrategico()
        resp = generar_respuesta_estrategica(msg)
        base = _formatear_respuesta_estrategica_simple(msg, contexto)
        texto_respuesta = f"{base}\n\n{resp}" if resp and resp != base else base
        history.append({"role": "assistant", "content": texto_respuesta})
        pdf_path = generar_pdf_estrategico(msg, contexto, comentario=resp)
        pdf_file = pdf_path if pdf_path and os.path.exists(pdf_path) else None
        return history, pdf_file

    # Aplicar filtro por empleado si corresponde
    sql, empleado_nombre = _aplicar_filtro_empleado(sql, msg)

    # Aplicar filtro por estado si la pregunta lo especifica (facturada/registrada/anulada)
    sql = _aplicar_filtro_estado(sql, msg)

    # Execution with error correction loop (like HF system)
    resultado = None
    for intento in range(3):
        resultado = ejecutar_consulta(sql)
        if "error" not in resultado:
            break
        if intento >= 2:
            break
        error_msg = resultado["error"]
        esquema = _preparar_esquema_para_llm()
        prompt = f"""{esquema}
SQL con error: {sql}
Error: {error_msg[:200]}
Corrige la consulta. SQL:"""
        resp = _completar_ollama(
            messages=[{"role": "user", "content": prompt}],
            max_tokens=300, temperature=0.0,
        )
        sql_corregido = _limpiar_sql_llm(resp)
        if sql_corregido:
            sql = sql_corregido

    if "error" in resultado:
        history.append({"role": "assistant", "content": f"No se pudo obtener la informacion. Contacte con el administrador.\n\nDetalle: {resultado['error']}"})
        return history, None

    if "mensaje" in resultado:
        history.append({"role": "assistant", "content": resultado["mensaje"]})
        return history, None

    if not resultado.get("datos"):
        emp = f" de {empleado_nombre}" if empleado_nombre else ""
        resp = f"No se encontraron datos{emp} que coincidan con tu consulta."
        history.append({"role": "assistant", "content": resp})
        if pide_reporte:
            pdf_path = generar_pdf(resp, titulo=msg, pregunta=msg)
            pdf_file = pdf_path if pdf_path and os.path.exists(pdf_path) else None
        return history, pdf_file

    columnas = resultado["columnas"]
    filas = resultado["datos"]

    texto_datos = ""
    for fila in filas:
        for i, col in enumerate(columnas):
            if i < len(fila):
                texto_datos += f"- **{col}:** {fila[i]}\n"
        texto_datos += "\n"
        break

    if len(filas) > 1:
        texto_datos += f"*... y {len(filas) - 1} registro(s) mas.*\n"

    df = pd.DataFrame(filas, columns=columnas)
    tabla_md = f"\n{df.to_markdown(index=False)}"

    analisis = generar_respuesta_natural(msg, resultado, sql, empleado_nombre)

    resp = f"{analisis}\n\n**Datos:**{tabla_md}"

    pdf_path = generar_pdf(analisis, resultado, titulo=msg, pregunta=msg)
    pdf_file = pdf_path if pdf_path and os.path.exists(pdf_path) else None

    history.append({"role": "assistant", "content": resp})
    return history, pdf_file

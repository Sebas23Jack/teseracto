import psycopg2
import psycopg2.extras
from .config import DB_CONFIG


def get_connection():
    return psycopg2.connect(**DB_CONFIG)


def obtener_esquema_completo():
    conn = None
    try:
        conn = get_connection()
        with conn.cursor() as cur:
            cur.execute("""
                SELECT table_name FROM information_schema.tables
                WHERE table_schema = 'public'
                ORDER BY table_name
            """)
            tablas = [row[0] for row in cur.fetchall()]

            esquema = {}
            for tabla in tablas:
                cur.execute("""
                    SELECT column_name FROM information_schema.columns
                    WHERE table_schema = 'public' AND table_name = %s
                    ORDER BY ordinal_position
                """, (tabla,))
                columnas = [row[0] for row in cur.fetchall()]
                esquema[tabla] = columnas
            return esquema
    except Exception as e:
        print(f"Error obteniendo esquema: {e}")
        return {}
    finally:
        if conn:
            conn.close()


def esquema_a_texto(esquema):
    texto = "ESQUEMA DE LA BASE DE DATOS (usa SOLO estos nombres):\n"
    for tabla, columnas in esquema.items():
        texto += f"- Tabla '{tabla}': columnas = {', '.join(columnas)}\n"
    return texto


def ejecutar_consulta(sql, use_cache=True):
    _cache = getattr(ejecutar_consulta, "_cache", {})
    if use_cache and sql in _cache:
        return _cache[sql]

    conn = None
    try:
        conn = get_connection()
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute(sql)
            if sql.strip().upper().startswith("SELECT"):
                datos = cur.fetchall()
                columnas = [desc[0] for desc in cur.description]
                filas = [list(row.values()) for row in datos]
                resultado = {"columnas": columnas, "datos": filas}
            else:
                conn.commit()
                resultado = {"mensaje": f"Filas afectadas: {cur.rowcount}"}
            if use_cache:
                _cache[sql] = resultado
                ejecutar_consulta._cache = _cache
            return resultado
    except Exception as e:
        return {"error": str(e)}
    finally:
        if conn:
            conn.close()

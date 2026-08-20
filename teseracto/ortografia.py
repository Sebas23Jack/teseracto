"""Validación ortográfica en español para los formularios.

Usa LanguageTool (language_tool_python) cuando está instalado; si no,
aplica una heurística básica (triples de vocales/consonantes) como respaldo.
"""

import re

_HERRAMIENTA = None


def _get_herramienta():
    """Instancia (una sola vez) el motor de LanguageTool o False si no hay."""
    global _HERRAMIENTA
    if _HERRAMIENTA is not None:
        return _HERRAMIENTA
    try:
        import language_tool_python
        _HERRAMIENTA = language_tool_python.LanguageTool('es')
    except Exception:
        _HERRAMIENTA = False
    return _HERRAMIENTA


def _heuristica(texto):
    """Respaldo sin librería: triples de vocales/consonantes consecutivas."""
    errores = []
    for palabra in re.findall(r'[A-ZÁÉÍÓÚÑ0-9]+', texto.upper()):
        if len(palabra) < 3:
            continue
        for v in 'AEIOU':
            if v * 3 in palabra:
                errores.append('Triple vocal "' + v.lower() * 3 + '" en "' + palabra.lower() + '"')
        for c in 'BCDFGHJKLMNPQRSTVWXYZ':
            if c * 3 in palabra:
                errores.append('Triple consonante "' + c.lower() * 3 + '" en "' + palabra.lower() + '"')
    return errores


def validar_ortografia(texto, contexto=''):
    """Devuelve mensajes de errores ortográficos/gramaticales (vacío = texto válido).

    Solo aplica a texto en mayúsculas, por lo que las siglas técnicas no se
    marcan (p.ej. "HDMI", "UTP CAT6").
    """
    if not texto or not texto.strip():
        return []
    herramienta = _get_herramienta()
    if not herramienta:
        return _heuristica(texto)
    errores = []
    for m in herramienta.check(texto):
        if m.rule_id in ('UPPERCASE_SENTENCE_START', 'WHITESPACE_RULE'):
            continue
        token = texto[m.offset:m.offset + m.error_length]
        if token and not any(c.islower() for c in token):
            continue
        sugerencia = ', '.join(m.replacements[:3]) if m.replacements else ''
        msj = m.message
        if contexto:
            msj = '{} ({})'.format(msj, contexto)
        if sugerencia:
            msj += ' Sugerencia: ' + sugerencia
        errores.append(msj)
    return errores
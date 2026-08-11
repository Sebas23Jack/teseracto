"""Registro opcional del uso del asistente en Weights & Biases.

Best effort: ningun error de W&B debe romper el asistente.
"""

from __future__ import annotations

import logging
import os
import threading
from datetime import datetime, timezone

logger = logging.getLogger(__name__)

_INIT_LOCK = threading.Lock()
_INITIALIZED = False


def _obtener_token() -> str | None:
    return os.getenv("WANDB_TOKEN") or os.getenv("WANDB_API_KEY")


def _garantizar_run():
    """Inicializa wandb una sola vez por proceso (protegido por lock)."""
    global _INITIALIZED
    if _INITIALIZED:
        return
    with _INIT_LOCK:
        if _INITIALIZED:
            return
        import wandb

        token = _obtener_token()
        if not token:
            _INITIALIZED = True
            return
        wandb.login(key=token)
        wandb.init(
            project=os.getenv("WANDB_PROJECT", "teseracto_assistant"),
            entity=os.getenv("WANDB_ENTITY", "jhonnatanporras23-teseracto-engine"),
            name=f"asistente-{datetime.now(timezone.utc):%Y%m%d-%H%M%S}",
            config={"modelo": os.getenv("OPENAI_MODEL", "desconocido")},
        )
        _INITIALIZED = True


def log_uso_asistente(*, duracion_s: float, reporte: bool = False, error: bool = False) -> None:
    """Registra una consulta procesada del asistente (texto o voz enviada)."""
    try:
        _garantizar_run()
        import wandb

        if wandb.run is None:
            return
        wandb.log(
            {
                "consultas": 1,
                "duracion_seg": round(duracion_s, 3),
                "reporte_generado": int(reporte),
                "con_error": int(error),
            }
        )
    except Exception as exc:  # nunca propagar errores de W&B
        logger.debug("W&B no disponible: %s", exc)

import os
import socket
import sys

from django.apps import AppConfig


def _port_is_open(host: str, port: int) -> bool:
    try:
        with socket.create_connection((host, port), timeout=1):
            return True
    except OSError:
        return False


class AsistenteConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "asistente"
    verbose_name = "Asistente Inteligente"

    def ready(self):
        if "runserver" not in sys.argv and "startall" not in sys.argv:
            return

        main_process = os.environ.get("RUN_MAIN") == "true" or "--noreload" in sys.argv or "startall" in sys.argv
        if not main_process:
            return

        try:
            from asistente.app import start_server

            start_server(block=False)
            print("[asistente] Servidor Gradio iniciado en segundo plano (puerto 7860).")
        except Exception as exc:
            print(f"[asistente] No se pudo iniciar el servidor Gradio: {exc}")

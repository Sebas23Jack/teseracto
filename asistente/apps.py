import sys
import os
import subprocess
import threading
import time
import urllib.request
from pathlib import Path
from django.apps import AppConfig


class AsistenteConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "asistente"
    verbose_name = "Asistente Inteligente"

    def ready(self):
        if os.environ.get("RUN_MAIN") != "true":
            return
        if "runserver" not in sys.argv:
            return
        t = threading.Thread(target=_iniciar_gradio, daemon=True)
        t.start()


def _iniciar_gradio():
    time.sleep(5)
    app_path = str(Path(__file__).resolve().parent / "app.py")
    subprocess.Popen(
        [sys.executable, app_path],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    for _ in range(20):
        time.sleep(1)
        try:
            urllib.request.urlopen("http://127.0.0.1:7860", timeout=2)
            print("  [ASISTENTE] Gradio listo en http://localhost:7860")
            return
        except Exception:
            pass
    print("  [ASISTENTE] Gradio lanzado en http://localhost:7860 (verificando...)")

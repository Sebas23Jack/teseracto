"""
TESERACTO ENGINE - Asistente Inteligente (Gradio)
Ejecutar con: python asistente/run.py
"""
import sys
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "teseracto.settings")


def main():
    app_path = Path(__file__).resolve().parent / "app.py"
    print("=" * 50)
    print("  TESERACTO ENGINE - Asistente Inteligente")
    print("=" * 50)
    print(f"  URL: http://localhost:7860")
    print("=" * 50)
    print("  Iniciando Gradio...")
    print("  Presiona Ctrl+C para detener")
    print()
    os.execv(sys.executable, [sys.executable, str(app_path)])


if __name__ == "__main__":
    main()

"""Arranca Django y el asistente inteligente (Gradio) juntos.

Uso:
    python run.py
"""

import signal
import subprocess
import sys
import time
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
PYTHON = sys.executable

PROCESSES = []


def stop_processes():
    for process in PROCESSES:
        if process.poll() is None:
            process.terminate()
    for process in PROCESSES:
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()


def main():
    print("=" * 60)
    print("  TESERACTO - Django + Asistente Inteligente")
    print("  Django:   http://localhost:8000")
    print("  Asistente:http://localhost:7860")
    print("=" * 60)

    try:
        signal.signal(signal.SIGINT, lambda *_: stop_processes())
        signal.signal(signal.SIGTERM, lambda *_: stop_processes())
    except (AttributeError, ValueError):
        pass

    commands = [
        [PYTHON, "manage.py", "runserver", "--noreload"],
        [PYTHON, "manage.py", "runasistente"],
    ]

    for command in commands:
        process = subprocess.Popen(command, cwd=str(BASE_DIR))
        PROCESSES.append(process)

    try:
        while True:
            for process in PROCESSES:
                if process.poll() is not None:
                    print("[run.py] Uno de los procesos termino. Deteniendo todo...")
                    stop_processes()
                    sys.exit(1)
            time.sleep(1)
    except KeyboardInterrupt:
        stop_processes()
        sys.exit(0)


if __name__ == "__main__":
    main()

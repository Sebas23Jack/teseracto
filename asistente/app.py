"""Servidor Gradio del asistente. Lanzado por Django (auto) o por el comando runasistente."""

import os
import socket
import threading

from asistente.engine import build_demo, env_int, APP_STYLE


def _port_is_open(host: str, port: int) -> bool:
    try:
        with socket.create_connection((host, port), timeout=1):
            return True
    except OSError:
        return False


def _launch_gradio() -> None:
    server_port = env_int("GRADIO_SERVER_PORT", 7860, 1, 65535)
    server_name = os.getenv("GRADIO_SERVER_NAME", "127.0.0.1").strip() or "127.0.0.1"

    if _port_is_open(server_name, server_port):
        print(f"[asistente] Gradio ya esta corriendo en http://{server_name}:{server_port}")
        return

    print("=" * 50)
    print("  ASISTENTE INTELIGENTE (Gradio)")
    print(f"  URL: http://{server_name}:{server_port}")
    print("=" * 50)
    demo = build_demo()
    demo.queue(default_concurrency_limit=2).launch(
        server_name=server_name,
        server_port=server_port,
        show_error=True,
        inbrowser=False,
        prevent_thread_lock=True,
        theme=demo.theme,
        css=demo.css,
    )


def start_server(block: bool = True) -> None:
    if block:
        _launch_gradio()
    else:
        threading.Thread(target=_launch_gradio, daemon=True, name="gradio-asistente").start()


if __name__ == "__main__":
    start_server(block=True)

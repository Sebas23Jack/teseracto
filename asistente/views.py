import os
import re
import socket
from datetime import datetime
from pathlib import Path

from django.contrib.admin.views.decorators import staff_member_required
from django.http import FileResponse, Http404, JsonResponse
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST
from django.contrib.auth.decorators import login_required

REPORTS_DIR = Path(__file__).resolve().parent / "reportes_generados"

_SAFE_NAME_RE = re.compile(r"^[A-Za-z0-9_.-]+$")


def _gradio_es_https() -> bool:
    certfile = os.getenv("GRADIO_SSL_CERTFILE", "").strip()
    keyfile = os.getenv("GRADIO_SSL_KEYFILE", "").strip()
    return bool(certfile and keyfile and os.path.exists(certfile) and os.path.exists(keyfile))


def _puerto_local() -> int:
    raw = os.getenv("GRADIO_SERVER_PORT", "7860").strip() or "7860"
    try:
        return int(raw)
    except ValueError:
        return 7860


def _puerto_publico() -> int:
    raw = os.getenv("GRADIO_PUBLIC_PORT", "").strip()
    if not raw:
        return _puerto_local()
    try:
        return int(raw)
    except ValueError:
        return _puerto_local()


@login_required
def asistente_view(request):
    port = _puerto_publico()
    scheme = "https" if (_gradio_es_https() or request.is_secure()) else "http"
    asistente_url = f"{scheme}://{request.get_host().split(':')[0]}:{port}"
    return render(request, "asistente/asistente.html", {"asistente_url": asistente_url})


@login_required
def estado_view(request):
    port = _puerto_local()
    activo = False
    for host in ("127.0.0.1", "0.0.0.0"):
        try:
            with socket.create_connection((host, port), timeout=2):
                activo = True
                break
        except OSError:
            continue
    scheme = "https" if (_gradio_es_https() or request.is_secure()) else "http"
    return JsonResponse(
        {
            "activo": activo,
            "puerto": port,
            "url": f"{scheme}://{request.get_host().split(':')[0]}:{_puerto_publico()}",
        }
    )


@login_required
def reportes_view(request):
    reportes = []
    if REPORTS_DIR.exists():
        for archivo in sorted(REPORTS_DIR.glob("*.pdf"), key=lambda p: p.stat().st_mtime, reverse=True):
            stat = archivo.stat()
            reportes.append(
                {
                    "nombre": archivo.name,
                    "tamano_kb": round(stat.st_size / 1024, 1),
                    "fecha": datetime.fromtimestamp(stat.st_mtime),
                }
            )
    return render(
        request,
        "asistente/reportes.html",
        {"reportes": reportes},
    )


@login_required
def descargar_reporte_view(request, nombre):
    if not _SAFE_NAME_RE.fullmatch(nombre) or not nombre.endswith(".pdf"):
        raise Http404("Reporte no valido.")
    archivo = REPORTS_DIR / nombre
    if not archivo.is_file():
        raise Http404("El reporte no existe.")

    inline = request.GET.get("inline") == "1"
    return FileResponse(
        open(archivo, "rb"),
        as_attachment=not inline,
        filename=nombre,
        content_type="application/pdf",
    )


@login_required
@require_POST
def eliminar_reporte_view(request, nombre):
    if not _SAFE_NAME_RE.fullmatch(nombre) or not nombre.endswith(".pdf"):
        raise Http404("Reporte no valido.")
    archivo = REPORTS_DIR / nombre
    if not archivo.is_file():
        raise Http404("El reporte no existe.")
    archivo.unlink()
    return redirect("asistente_reportes")
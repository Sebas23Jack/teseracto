import os
import re
from datetime import datetime
from pathlib import Path

from django.contrib.admin.views.decorators import staff_member_required
from django.http import FileResponse, Http404
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST
from django.contrib.auth.decorators import login_required

REPORTS_DIR = Path(__file__).resolve().parent / "reportes_generados"

_SAFE_NAME_RE = re.compile(r"^[A-Za-z0-9_.-]+$")


@login_required
def asistente_view(request):
    external_url = os.getenv("GRADIO_EXTERNAL_URL", "").strip()
    if external_url:
        asistente_url = external_url
    else:
        port = os.getenv("GRADIO_SERVER_PORT", "7860").strip() or "7860"
        scheme = "https" if request.is_secure() else "http"
        server_host = request.get_host().split(":")[0]
        asistente_url = f"{scheme}://{server_host}:{port}"
    return render(request, "asistente/asistente.html", {"asistente_url": asistente_url})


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

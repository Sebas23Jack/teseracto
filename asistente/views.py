import os

from django.contrib.admin.views.decorators import staff_member_required
from django.shortcuts import render


@staff_member_required
def asistente_view(request):
    port = os.getenv("GRADIO_SERVER_PORT", "7860").strip() or "7860"
    host = os.getenv("GRADIO_SERVER_NAME", "127.0.0.1").strip() or "127.0.0.1"
    asistente_url = f"http://{host}:{port}"
    return render(request, "asistente/asistente.html", {"asistente_url": asistente_url})

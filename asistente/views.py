from django.shortcuts import render
from django.contrib.auth.decorators import login_required, permission_required


@login_required
@permission_required("ventas.view_venta", raise_exception=True)
def asistente_view(request):
    return render(request, "asistente/asistente.html")

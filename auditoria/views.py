from django.contrib.auth.decorators import login_required, permission_required
from django.shortcuts import render

from .models import Auditoria


@login_required
@permission_required('auditoria.view_auditoria', raise_exception=True)
def auditoria_list(request):
    qs = Auditoria.objects.select_related().all().order_by('-fecha_crea')[:200]

    registros = list(qs)
    for reg in registros:
        if reg.usuario_crea:
            try:
                from usuario.models import Persona
                persona = Persona.objects.filter(id=reg.usuario_crea).first()
                reg.usuario_nombre = persona.get_full_name() or persona.username if persona else str(reg.usuario_crea)
            except Exception:
                reg.usuario_nombre = str(reg.usuario_crea)
        else:
            reg.usuario_nombre = 'Sistema'

    tablas = list(
        Auditoria.objects.order_by('tabla_afectada').values_list('tabla_afectada', flat=True).distinct()
    )
    operaciones = list(
        Auditoria.objects.order_by('operacion').values_list('operacion', flat=True).distinct()
    )

    return render(request, 'auditoria_list.html', {
        'title': 'Registro de cambios (Auditoría)',
        'registros': registros,
        'tablas': tablas,
        'operaciones': operaciones,
    })

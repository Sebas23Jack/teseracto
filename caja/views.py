# views.py
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required, permission_required
from django.db import DatabaseError
from django.contrib import messages
from django.http import JsonResponse
from .models import Caja
from auditoria.models import Auditoria
from caja.forms import CajaForm

# ====================== VISTAS PARA CAJA ======================

@login_required
@permission_required('caja.view_caja', raise_exception=True)  # Cambia 'caja' por tu app name
def caja_list(request):
    try:
        cajas = Caja.objects.select_related('empleado').all()
        return render(request, 'caja_list.html', {'cajas': cajas})
    except DatabaseError:
        messages.error(request, 'Error al cargar las cajas.')
        return render(request, 'caja_list.html', {'cajas': []})

@login_required
@permission_required('caja.add_caja', raise_exception=True)
def caja_create(request):
    if request.method == 'POST':
        form = CajaForm(request.POST)
        if form.is_valid():
            caja = form.save(commit=False)
            caja.usuario_crea = request.user.id
            caja.usuario_actualiza = request.user.id
            caja.save()

            # Auditoría
            datos_nuevos = {
                'nombre': caja.nombre,
                'empleado_id': caja.empleado_id,
                'monto_actual': str(caja.monto_actual),
                'estado': caja.estado,
            }
            Auditoria.objects.create(
                tabla_afectada='caja',
                operacion='CREATE',
                registro_id=caja.id,
                datos_anteriores=None,
                datos_nuevos=datos_nuevos,
                usuario_crea=request.user.id,
                descripcion=f'Creación de caja "{caja.nombre}" por {request.user.username}'
            )
            messages.success(request, f'✅ Caja "{caja.nombre}" creada exitosamente.')
            return redirect('caja_list')
    else:
        form = CajaForm()

    return render(request, 'caja_form.html', {'form': form, 'title': 'Crear Caja'})

@login_required
@permission_required('caja.change_caja', raise_exception=True)
def caja_edit(request, pk):
    caja = get_object_or_404(Caja, pk=pk)
    old_data = {
        'nombre': caja.nombre,
        'empleado_id': caja.empleado_id,
        'monto_actual': str(caja.monto_actual),
        'estado': caja.estado,
    }

    if request.method == 'POST':
        form = CajaForm(request.POST, instance=caja)
        if form.is_valid():
            caja = form.save(commit=False)
            caja.usuario_actualiza = request.user.id
            caja.save()

            new_data = {
                'nombre': caja.nombre,
                'empleado_id': caja.empleado_id,
                'monto_actual': str(caja.monto_actual),
                'estado': caja.estado,
            }

            Auditoria.objects.create(
                tabla_afectada='caja',
                operacion='UPDATE',
                registro_id=caja.id,
                datos_anteriores=old_data,
                datos_nuevos=new_data,
                usuario_actualiza=request.user.id,
                descripcion=f'Edición de caja "{caja.nombre}" por {request.user.username}'
            )
            messages.success(request, f'✅ Caja "{caja.nombre}" actualizada correctamente.')
            return redirect('caja_list')
    else:
        form = CajaForm(instance=caja)

    return render(request, 'caja_form.html', {'form': form, 'title': 'Editar Caja'})

@login_required
@permission_required('caja.change_caja', raise_exception=True)
def caja_toggle_estado(request, pk):
    caja = get_object_or_404(Caja, pk=pk)
    old_estado = caja.estado
    nuevo_estado = not old_estado
    caja.estado = nuevo_estado
    caja.usuario_actualiza = request.user.id
    caja.save()

    datos_anteriores = {'estado': old_estado}
    datos_nuevos = {'estado': nuevo_estado}
    descripcion = f'Cambio de estado de caja "{caja.nombre}" de {"activo" if old_estado else "inactivo"} a {"activo" if nuevo_estado else "inactivo"} por {request.user.username}'

    Auditoria.objects.create(
        tabla_afectada='caja',
        operacion='UPDATE',
        registro_id=caja.id,
        datos_anteriores=datos_anteriores,
        datos_nuevos=datos_nuevos,
        usuario_actualiza=request.user.id,
        descripcion=descripcion
    )

    if request.headers.get('X-Requested-With') == 'XMLHttpRequest' or request.method == 'POST':
        return JsonResponse({'success': True, 'estado': nuevo_estado})

    return redirect('caja_list')
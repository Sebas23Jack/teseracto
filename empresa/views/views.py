import json
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, permission_required
from django.http import JsonResponse
from django.core.paginator import Paginator
from django.db import DatabaseError
from django.contrib import messages
from empresa.models import Empresa, Sucursal
from empresa.forms import EmpresaForm, SucursalForm
from auditoria.models import Auditoria

@login_required
@permission_required('empresa.change_empresa', raise_exception=True)
def empresa_edit(request):
    empresa = Empresa.objects.first()
    if not empresa:
        empresa = Empresa.objects.create(nombre='Mi Empresa')
    old_data = None
    if empresa.pk:
        old_data = {
            'nombre': empresa.nombre,
            'ruc': empresa.ruc,
            'direccion': empresa.direccion,
            'telefono': empresa.telefono,
            'email': empresa.email,
            'logo': empresa.logo.name if empresa.logo else None,
            'estado': empresa.estado,
        }

    if request.method == 'POST':
        form = EmpresaForm(request.POST, request.FILES, instance=empresa)
        if form.is_valid():
            if not empresa.pk:
                form.instance.usuario_crea = request.user.id
            form.instance.usuario_actualiza = request.user.id
            
            nueva_empresa = form.save()
            
            new_data = {
                'nombre': nueva_empresa.nombre,
                'ruc': nueva_empresa.ruc,
                'direccion': nueva_empresa.direccion,
                'telefono': nueva_empresa.telefono,
                'email': nueva_empresa.email,
                'logo': nueva_empresa.logo.name if nueva_empresa.logo else None,
                'estado': nueva_empresa.estado,
            }
            
            operacion = 'CREATE' if not old_data else 'UPDATE'
            datos_anteriores = old_data if operacion == 'UPDATE' else None
            
            Auditoria.objects.create(
                tabla_afectada='empresa',
                operacion=operacion,
                registro_id=nueva_empresa.id,
                datos_anteriores=datos_anteriores,
                datos_nuevos=new_data,
                usuario_crea=request.user.id,
                descripcion=f'{operacion} de empresa por {request.user.username}'
            )
            
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({'success': True, 'message': 'Empresa actualizada correctamente.'})
            return redirect('empresa_edit')
        else:
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({'success': False, 'errors': form.errors}, status=400)
    else:
        form = EmpresaForm(instance=empresa)
    
    return render(request, 'empresa_form.html', {'form': form})

@login_required
@permission_required('empresa.view_sucursal', raise_exception=True)
def sucursal_list(request):
    try:
        sucursales = Sucursal.objects.select_related('empresa').all()
        return render(request, 'sucursal_list.html', {'sucursales': sucursales})
    except DatabaseError:
        messages.error(request, 'Error al cargar las sucursales.')
        return render(request, 'sucursal_list.html', {'sucursales': []})

@login_required
@permission_required('empresa.add_sucursal', raise_exception=True)
def sucursal_create(request):
    empresa_unica = Empresa.objects.first()
    if not empresa_unica:
        empresa_unica = Empresa.objects.create(nombre='Empresa Principal')

    if request.method == 'POST':
        form = SucursalForm(request.POST)
        if form.is_valid():
            sucursal = form.save(commit=False)
            sucursal.empresa = empresa_unica   # Asignar la empresa única
            sucursal.usuario_crea = request.user.id
            sucursal.usuario_actualiza = request.user.id
            sucursal.save()

            # Auditoría (igual)
            datos_nuevos = {
                'nombre': sucursal.nombre,
                'ciudad': sucursal.ciudad,
                'direccion': sucursal.direccion,
                'telefono': sucursal.telefono,
                'empresa_id': sucursal.empresa_id,
                'estado': sucursal.estado,
            }
            Auditoria.objects.create(
                tabla_afectada='sucursal',
                operacion='CREATE',
                registro_id=sucursal.id,
                datos_anteriores=None,
                datos_nuevos=datos_nuevos,
                usuario_crea=request.user.id,
                descripcion=f'Creación de sucursal "{sucursal.nombre}" por {request.user.username}'
            )
            messages.success(request, 'Sucursal creada exitosamente.')
            return redirect('sucursal_list')
    else:
        form = SucursalForm()

    return render(request, 'sucursal_form.html', {'form': form, 'title': 'Crear Sucursal'})


@login_required
@permission_required('empresa.change_sucursal', raise_exception=True)
def sucursal_edit(request, pk):
    sucursal = get_object_or_404(Sucursal, pk=pk)
    old_data = {
        'nombre': sucursal.nombre,
        'ciudad': sucursal.ciudad,
        'direccion': sucursal.direccion,
        'telefono': sucursal.telefono,
        'empresa_id': sucursal.empresa_id,
        'estado': sucursal.estado,
    }

    if request.method == 'POST':
        form = SucursalForm(request.POST, instance=sucursal)
        if form.is_valid():
            sucursal = form.save(commit=False)
            sucursal.usuario_actualiza = request.user.id
            sucursal.save()

            new_data = {
                'nombre': sucursal.nombre,
                'ciudad': sucursal.ciudad,
                'direccion': sucursal.direccion,
                'telefono': sucursal.telefono,
                'empresa_id': sucursal.empresa_id,
                'estado': sucursal.estado,
            }

            Auditoria.objects.create(
                tabla_afectada='sucursal',
                operacion='UPDATE',
                registro_id=sucursal.id,
                datos_anteriores=old_data,
                datos_nuevos=new_data,
                usuario_actualiza=request.user.id,
                descripcion=f'Edición de sucursal "{sucursal.nombre}" por {request.user.username}'
            )
            messages.success(request, 'Sucursal actualizada correctamente.')
            return redirect('sucursal_list')
    else:
        form = SucursalForm(instance=sucursal)

    return render(request, 'sucursal_form.html', {'form': form, 'title': 'Editar Sucursal'})

@login_required
@permission_required('empresa.change_sucursal', raise_exception=True)
def sucursal_toggle_estado(request, pk):
    sucursal = get_object_or_404(Sucursal, pk=pk)
    old_estado = sucursal.estado
    nuevo_estado = not old_estado
    sucursal.estado = nuevo_estado
    sucursal.usuario_actualiza = request.user.id
    sucursal.save()

    datos_anteriores = {'estado': old_estado}
    datos_nuevos = {'estado': nuevo_estado}
    descripcion = f'Cambio de estado de sucursal "{sucursal.nombre}" de {"activo" if old_estado else "inactivo"} a {"activo" if nuevo_estado else "inactivo"} por {request.user.username}'

    Auditoria.objects.create(
        tabla_afectada='sucursal',
        operacion='UPDATE',
        registro_id=sucursal.id,
        datos_anteriores=datos_anteriores,
        datos_nuevos=datos_nuevos,
        usuario_actualiza=request.user.id,
        descripcion=descripcion
    )

    if request.headers.get('X-Requested-With') == 'XMLHttpRequest' or request.method == 'POST':
        return JsonResponse({'success': True, 'estado': nuevo_estado})
    
    return redirect('sucursal_list')
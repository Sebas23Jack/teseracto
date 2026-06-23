import json
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, permission_required
from django.http import JsonResponse
from django.db import DatabaseError
from django.contrib import messages
from empresa.models import Empresa, Sucursal
from empresa.forms import EmpresaForm, SucursalForm
from auditoria.models import Auditoria

@login_required
@permission_required('empresa.view_empresa', raise_exception=True)
def empresa_list(request):
    empresas = Empresa.objects.all().order_by('nombre')
    return render(request, 'empresa_list.html', {'empresas': empresas})

@login_required
@permission_required('empresa.add_empresa', raise_exception=True)
def empresa_create(request):
    if request.method == 'POST':
        form = EmpresaForm(request.POST, request.FILES)
        if form.is_valid():
            empresa = form.save(commit=False)
            empresa.usuario_crea = request.user.id
            empresa.usuario_actualiza = request.user.id
            empresa.save()
            Auditoria.objects.create(
                tabla_afectada='empresa',
                operacion='CREATE',
                registro_id=empresa.id,
                datos_nuevos={
                    'nombre': empresa.nombre,
                    'ruc': empresa.ruc,
                    'telefono': empresa.telefono,
                    'email': empresa.email,
                    'direccion': empresa.direccion,
                    'localidad_id': empresa.localidad_id,
                    'logo': empresa.logo.name if empresa.logo else None,
                },
                usuario_crea=request.user.id,
                descripcion=f'Creación de empresa "{empresa.nombre}" por {request.user.username}'
            )
            messages.success(request, 'Empresa creada exitosamente.')
            return redirect('empresa_list')
    else:
        form = EmpresaForm()
    return render(request, 'empresa_form.html', {'form': form, 'title': 'Crear Empresa', 'editing': False})

@login_required
@permission_required('empresa.change_empresa', raise_exception=True)
def empresa_edit(request, pk):
    empresa = get_object_or_404(Empresa, pk=pk)
    old_data = {
        'nombre': empresa.nombre,
        'ruc': empresa.ruc,
        'telefono': empresa.telefono,
        'email': empresa.email,
        'direccion': empresa.direccion,
        'localidad_id': empresa.localidad_id,
        'logo': empresa.logo.name if empresa.logo else None,
    }
    if request.method == 'POST':
        form = EmpresaForm(request.POST, request.FILES, instance=empresa)
        if form.is_valid():
            empresa = form.save(commit=False)
            empresa.usuario_actualiza = request.user.id
            empresa.save()
            new_data = {
                'nombre': empresa.nombre,
                'ruc': empresa.ruc,
                'telefono': empresa.telefono,
                'email': empresa.email,
                'direccion': empresa.direccion,
                'localidad_id': empresa.localidad_id,
                'logo': empresa.logo.name if empresa.logo else None,
            }
            Auditoria.objects.create(
                tabla_afectada='empresa',
                operacion='UPDATE',
                registro_id=empresa.id,
                datos_anteriores=old_data,
                datos_nuevos=new_data,
                usuario_actualiza=request.user.id,
                descripcion=f'Edición de empresa "{empresa.nombre}" por {request.user.username}'
            )
            messages.success(request, 'Empresa actualizada correctamente.')
            return redirect('empresa_list')
    else:
        form = EmpresaForm(instance=empresa)
    return render(request, 'empresa_form.html', {'form': form, 'title': 'Editar Empresa', 'editing': True})

@login_required
@permission_required('empresa.change_empresa', raise_exception=True)
def empresa_toggle_estado(request, pk):
    empresa = get_object_or_404(Empresa, pk=pk)
    old_estado = empresa.estado
    empresa.estado = not empresa.estado
    empresa.usuario_actualiza = request.user.id
    empresa.save()
    Auditoria.objects.create(
        tabla_afectada='empresa',
        operacion='UPDATE',
        registro_id=empresa.id,
        datos_anteriores={'estado': old_estado},
        datos_nuevos={'estado': empresa.estado},
        usuario_actualiza=request.user.id,
        descripcion=f'Cambio de estado de empresa "{empresa.nombre}" a {"Activo" if empresa.estado else "Inactivo"} por {request.user.username}'
    )
    messages.success(request, f'Estado de empresa "{empresa.nombre}" actualizado.')
    return redirect('empresa_list')

@login_required
@permission_required('empresa.view_sucursal', raise_exception=True)
def sucursal_list(request, empresa_pk):
    empresa = get_object_or_404(Empresa, pk=empresa_pk)
    sucursales = Sucursal.objects.filter(empresa=empresa).order_by('nombre')
    return render(request, 'sucursal_list.html', {
        'empresa': empresa,
        'sucursales': sucursales,
        'title': f'Sucursales de {empresa.nombre}'
    })


@login_required
@permission_required('empresa.add_sucursal', raise_exception=True)
def sucursal_create(request, empresa_pk):
    empresa = get_object_or_404(Empresa, pk=empresa_pk)

    if request.method == 'POST':
        form = SucursalForm(request.POST)
        if form.is_valid():
            sucursal = form.save(commit=False)
            sucursal.empresa = empresa
            sucursal.usuario_crea = request.user.id
            sucursal.usuario_actualiza = request.user.id
            sucursal.save()

            datos_nuevos = {
                'nombre': sucursal.nombre,
                'localidad_id': sucursal.localidad_id,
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
                descripcion=f'Creación de sucursal "{sucursal.nombre}" para empresa "{empresa.nombre}" por {request.user.username}'
            )
            messages.success(request, 'Sucursal creada exitosamente.')
            return redirect('sucursal_list', empresa_pk=empresa_pk)
    else:
        form = SucursalForm()

    return render(request, 'sucursal_form.html', {
        'form': form,
        'empresa': empresa,
        'title': f'Crear Sucursal para {empresa.nombre}'
    })


@login_required
@permission_required('empresa.change_sucursal', raise_exception=True)
def sucursal_edit(request, empresa_pk, pk):
    empresa = get_object_or_404(Empresa, pk=empresa_pk)
    sucursal = get_object_or_404(Sucursal, pk=pk, empresa=empresa)

    old_data = {
        'nombre': sucursal.nombre,
        'localidad_id': sucursal.localidad_id,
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
                'localidad_id': sucursal.localidad_id,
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
                descripcion=f'Edición de sucursal "{sucursal.nombre}" de empresa "{empresa.nombre}" por {request.user.username}'
            )
            messages.success(request, 'Sucursal actualizada correctamente.')
            return redirect('sucursal_list', empresa_pk=empresa_pk)
    else:
        form = SucursalForm(instance=sucursal)

    return render(request, 'sucursal_form.html', {
        'form': form,
        'empresa': empresa,
        'title': f'Editar Sucursal: {sucursal.nombre}'
    })


@login_required
@permission_required('empresa.change_sucursal', raise_exception=True)
def sucursal_toggle_estado(request, empresa_pk, pk):
    sucursal = get_object_or_404(Sucursal, pk=pk, empresa__pk=empresa_pk)
    old_estado = sucursal.estado
    nuevo_estado = not old_estado
    sucursal.estado = nuevo_estado
    sucursal.usuario_actualiza = request.user.id
    sucursal.save()

    Auditoria.objects.create(
        tabla_afectada='sucursal',
        operacion='UPDATE',
        registro_id=sucursal.id,
        datos_anteriores={'estado': old_estado},
        datos_nuevos={'estado': nuevo_estado},
        usuario_actualiza=request.user.id,
        descripcion=f'Cambio de estado de sucursal "{sucursal.nombre}" de {"activo" if old_estado else "inactivo"} a {"activo" if nuevo_estado else "inactivo"} por {request.user.username}'
    )

    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({'success': True, 'estado': nuevo_estado})

    return redirect('sucursal_list', empresa_pk=empresa_pk)
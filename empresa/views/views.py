import json
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, permission_required
from django.http import JsonResponse
from django.db import DatabaseError
from django.contrib import messages
from empresa.models import Empresa, Sucursal, Configuracion, ConfiguracionEmpresa
from empresa.forms import EmpresaForm, SucursalForm, ConfiguracionForm , AsignacionConfiguracionForm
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
            empresa.nombre = empresa.nombre.strip().upper() # CREADA X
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
    return render(request, 'empresa_form.html', {'form': form, 'title': 'Crear Empresa', 'editing': False, 'empresa': None})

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
            empresa.nombre = empresa.nombre.strip().upper() # CREADA X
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
    return render(request, 'empresa_form.html', {'form': form, 'title': 'Editar Empresa', 'editing': True, 'empresa': empresa})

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
            sucursal.nombre = sucursal.nombre.strip().upper() # CREADA X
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
            sucursal.nombre = sucursal.nombre.strip().upper() # CREADA X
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

@login_required
@permission_required('empresa.view_configuracion', raise_exception=True)
def configuracion_list(request):
    configs = Configuracion.objects.all().order_by('nombre')
    return render(request, 'configuracion_list.html', {'configuraciones': configs})

@login_required
@permission_required('empresa.add_configuracion', raise_exception=True)
def configuracion_create(request):
    if request.method == 'POST':
        form = ConfiguracionForm(request.POST)
        if form.is_valid():
            config = form.save(commit=False)
            config.nombre = config.nombre.strip().upper() # CREADA X
            config.usuario_crea = request.user.id
            config.usuario_actualiza = request.user.id
            config.save()
            Auditoria.objects.create(
                tabla_afectada='configuracion',
                operacion='CREATE',
                registro_id=config.id,
                datos_nuevos={'nombre': config.nombre, 'descripcion': config.descripcion},
                usuario_crea=request.user.id,
                descripcion=f'Creación de configuración "{config.nombre}" por {request.user.username}'
            )
            messages.success(request, 'Configuración creada exitosamente.')
            return redirect('configuracion_list')
    else:
        form = ConfiguracionForm()
    return render(request, 'configuracion_form.html', {'form': form, 'title': 'Crear Configuración'})

@login_required
@permission_required('empresa.change_configuracion', raise_exception=True)
def configuracion_edit(request, pk):
    config = get_object_or_404(Configuracion, pk=pk)
    old_data = {'nombre': config.nombre, 'descripcion': config.descripcion, 'estado': config.estado}
    if request.method == 'POST':
        form = ConfiguracionForm(request.POST, instance=config)
        if form.is_valid():
            config = form.save(commit=False)
            config.nombre = config.nombre.strip().upper() # CREADA X
            config.usuario_actualiza = request.user.id
            config.save()
            new_data = {'nombre': config.nombre, 'descripcion': config.descripcion, 'estado': config.estado}
            Auditoria.objects.create(
                tabla_afectada='configuracion',
                operacion='UPDATE',
                registro_id=config.id,
                datos_anteriores=old_data,
                datos_nuevos=new_data,
                usuario_actualiza=request.user.id,
                descripcion=f'Edición de configuración "{config.nombre}" por {request.user.username}'
            )
            messages.success(request, 'Configuración actualizada correctamente.')
            return redirect('configuracion_list')
    else:
        form = ConfiguracionForm(instance=config)
    return render(request, 'configuracion_form.html', {'form': form, 'title': 'Editar Configuración'})

@login_required
@permission_required('empresa.change_configuracion', raise_exception=True)
def configuracion_toggle_estado(request, pk):
    config = get_object_or_404(Configuracion, pk=pk)
    config.estado = not config.estado
    config.usuario_actualiza = request.user.id
    config.save()
    Auditoria.objects.create(
        tabla_afectada='configuracion',
        operacion='UPDATE',
        registro_id=config.id,
        datos_anteriores={'estado': not config.estado},
        datos_nuevos={'estado': config.estado},
        usuario_actualiza=request.user.id,
        descripcion=f'Cambio de estado de configuración "{config.nombre}" por {request.user.username}'
    )
    messages.success(request, f'Configuración {"activada" if config.estado else "desactivada"} correctamente.')
    return redirect('configuracion_list')

@login_required
@permission_required('empresa.view_configuracion', raise_exception=True)
def asignar_configuraciones(request, empresa_pk):
    empresa = get_object_or_404(Empresa, pk=empresa_pk)
    asignaciones = ConfiguracionEmpresa.objects.filter(empresa=empresa).select_related('configuracion')
    
    return render(request, 'configuracion_empresa_list.html', {
        'empresa': empresa,
        'asignaciones': asignaciones,
        'title': f'Configuraciones asignadas a {empresa.nombre}'
    })
@login_required
@permission_required('empresa.change_configuracion', raise_exception=True)
def asignacion_crear(request, empresa_pk):
    empresa = get_object_or_404(Empresa, pk=empresa_pk)
    
    if request.method == 'POST':
        form = AsignacionConfiguracionForm(request.POST, empresa_id=empresa.pk)
        if form.is_valid():
            configuracion = form.cleaned_data['configuracion']
            valor = form.cleaned_data['valor']
            
            if ConfiguracionEmpresa.objects.filter(empresa=empresa, configuracion=configuracion).exists():
                messages.warning(request, f'La configuración "{configuracion.nombre}" ya está asignada a esta empresa.')
            else:
                asignacion = ConfiguracionEmpresa.objects.create(
                    empresa=empresa,
                    configuracion=configuracion,
                    valor=valor,
                    usuario_crea=request.user.id,
                    usuario_actualiza=request.user.id
                )
                Auditoria.objects.create(
                    tabla_afectada='configuracion_empresa',
                    operacion='CREATE',
                    registro_id=asignacion.id,
                    datos_nuevos={
                        'empresa_id': empresa.id,
                        'configuracion_id': configuracion.id,
                        'valor': valor
                    },
                    usuario_crea=request.user.id,
                    descripcion=f'Asignación de "{configuracion.nombre}" a empresa "{empresa.nombre}" por {request.user.username}'
                )
                messages.success(request, f'Configuración "{configuracion.nombre}" asignada correctamente.')
            return redirect('asignar_configuraciones', empresa_pk=empresa.pk)
    else:
        form = AsignacionConfiguracionForm(empresa_id=empresa.pk)
    
    asignaciones = ConfiguracionEmpresa.objects.filter(empresa=empresa).select_related('configuracion')
    return render(request, 'asignar_configuraciones.html', {
        'form': form,
        'empresa': empresa,
        'asignaciones': asignaciones,
        'editar': None,
        'title': 'Asignar configuración'
    })

@login_required
@permission_required('empresa.change_configuracion', raise_exception=True)
def asignacion_editar(request, empresa_pk, pk):
    empresa = get_object_or_404(Empresa, pk=empresa_pk)
    asignacion = get_object_or_404(ConfiguracionEmpresa, pk=pk, empresa=empresa)

    if request.method == 'POST':
        form = AsignacionConfiguracionForm(
            request.POST,
            empresa_id=empresa.pk,
            current_config_id=asignacion.configuracion.id
        )
        if form.is_valid():
            nueva_config = form.cleaned_data['configuracion']
            nuevo_valor = form.cleaned_data['valor']

            duplicado = ConfiguracionEmpresa.objects.filter(
                empresa=empresa,
                configuracion=nueva_config
            ).exclude(pk=asignacion.pk).exists()

            if duplicado:
                messages.warning(request, f'La configuración "{nueva_config.nombre}" ya está asignada a esta empresa.')
            else:
                old_data = {
                    'configuracion_id': asignacion.configuracion.id,
                    'valor': asignacion.valor
                }
                asignacion.configuracion = nueva_config
                asignacion.valor = nuevo_valor
                asignacion.usuario_actualiza = request.user.id
                asignacion.save()

                Auditoria.objects.create(
                    tabla_afectada='configuracion_empresa',
                    operacion='UPDATE',
                    registro_id=asignacion.id,
                    datos_anteriores=old_data,
                    datos_nuevos={
                        'configuracion_id': nueva_config.id,
                        'valor': nuevo_valor
                    },
                    usuario_actualiza=request.user.id,
                    descripcion=f'Edición de asignación de "{nueva_config.nombre}" a empresa "{empresa.nombre}" por {request.user.username}'
                )
                messages.success(request, 'Asignación actualizada correctamente.')
            return redirect('asignar_configuraciones', empresa_pk=empresa.pk)
    else:
        initial = {
            'configuracion': asignacion.configuracion,
            'valor': asignacion.valor
        }
        form = AsignacionConfiguracionForm(
            initial=initial,
            empresa_id=empresa.pk,
            current_config_id=asignacion.configuracion.id
        )

    asignaciones = ConfiguracionEmpresa.objects.filter(empresa=empresa).select_related('configuracion')
    return render(request, 'asignar_configuraciones.html', {
        'form': form,
        'empresa': empresa,
        'asignaciones': asignaciones,
        'editar': asignacion,
        'title': 'Editar asignación'
    })

@login_required
@permission_required('empresa.change_configuracion', raise_exception=True)
def asignacion_toggle_estado(request, empresa_pk, pk):
    asignacion = get_object_or_404(ConfiguracionEmpresa, pk=pk, empresa__pk=empresa_pk)
    old_estado = asignacion.estado
    nuevo_estado = not old_estado
    asignacion.estado = nuevo_estado
    asignacion.usuario_actualiza = request.user.id
    asignacion.save()

    Auditoria.objects.create(
        tabla_afectada='configuracion_empresa',
        operacion='UPDATE',
        registro_id=asignacion.id,
        datos_anteriores={'estado': old_estado},
        datos_nuevos={'estado': nuevo_estado},
        usuario_actualiza=request.user.id,
        descripcion=f'Cambio de estado de asignación de "{asignacion.configuracion.nombre}" para empresa "{asignacion.empresa.nombre}" de {"activo" if old_estado else "inactivo"} a {"activo" if nuevo_estado else "inactivo"} por {request.user.username}'
    )

    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({'success': True, 'estado': nuevo_estado})

    return redirect('asignar_configuraciones', empresa_pk=empresa_pk)


from caja.models import Caja
from empresa.forms import AsignarCajaSucursalForm

@login_required
@permission_required('caja.view_caja', raise_exception=True)
def caja_list_sucursal(request, sucursal_codigo):
    sucursal = get_object_or_404(Sucursal, id=sucursal_codigo, estado=True)
    cajas = Caja.objects.filter(sucursal_codigo=sucursal_codigo, estado=True).order_by('nombre')
    return render(request, 'caja_list_sucursal.html', {
        'sucursal': sucursal,
        'cajas': cajas,
        'title': f'Cajas de {sucursal.nombre}'
    })

@login_required
@permission_required('caja.change_caja', raise_exception=True)
def caja_asignar_sucursal(request, sucursal_codigo):
    sucursal = get_object_or_404(Sucursal, id=sucursal_codigo, estado=True)
    
    if request.method == 'POST':
        form = AsignarCajaSucursalForm(request.POST, sucursal_codigo=sucursal_codigo)
        if form.is_valid():
            caja = form.cleaned_data['caja']
            caja.sucursal_codigo = sucursal.id
            caja.usuario_actualiza = request.user.id
            caja.save()

            Auditoria.objects.create(
                tabla_afectada='caja',
                operacion='UPDATE',
                registro_id=caja.id,
                datos_nuevos={'sucursal_codigo': sucursal.id},
                usuario_actualiza=request.user.id,
                descripcion=f'Asignación de caja "{caja.nombre}" a sucursal "{sucursal.nombre}" por {request.user.username}'
            )
            messages.success(request, f' Caja "{caja.nombre}" asignada correctamente a "{sucursal.nombre}".')
            return redirect('caja_list_sucursal', sucursal_codigo=sucursal.id)
    else:
        form = AsignarCajaSucursalForm(sucursal_codigo=sucursal_codigo)
    
    return render(request, 'caja_asignar_sucursal.html', {
        'form': form,
        'sucursal': sucursal,
        'title': f'Asignar caja a {sucursal.nombre}'
    })

@login_required
@permission_required('caja.change_caja', raise_exception=True)
def caja_quitar_sucursal(request, sucursal_codigo, caja_id):
    caja = get_object_or_404(Caja, id=caja_id, sucursal_codigo=sucursal_codigo, estado=True)
    sucursal = get_object_or_404(Sucursal, id=sucursal_codigo)

    caja_nombre = caja.nombre
    sucursal_nombre = sucursal.nombre

    caja.sucursal_codigo = None
    caja.usuario_actualiza = request.user.id
    caja.save()

    Auditoria.objects.create(
        tabla_afectada='caja',
        operacion='UPDATE',
        registro_id=caja.id,
        datos_nuevos={'sucursal_codigo': None},
        usuario_actualiza=request.user.id,
        descripcion=f'Caja "{caja_nombre}" removida de sucursal "{sucursal_nombre}" por {request.user.username}'
    )

    messages.success(request, f' Caja "{caja_nombre}" removida de "{sucursal_nombre}".')
    return redirect('caja_list_sucursal', sucursal_codigo=sucursal.id)
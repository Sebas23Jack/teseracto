# views.py
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required, permission_required
from django.db import DatabaseError
from django.contrib import messages
from django.http import JsonResponse
from .models import Bodega, UnidadMedida, CategoriaProducto, SubcategoriaProducto
from .forms import BodegaForm, UnidadMedidaForm, CategoriaProductoForm, SubcategoriaProductoForm
from auditoria.models import Auditoria
from empresa.models import Sucursal
from django.urls import reverse


@login_required
@permission_required('inventario.view_bodega', raise_exception=True)
def bodega_list(request):
    sucursal_id = request.GET.get('sucursal')
    empresa_pk = request.GET.get('empresa')
    sucursal_nombre = None
    empresa = None
    bodegas = Bodega.objects.select_related('sucursal', 'sucursal__empresa')

    if sucursal_id:
        try:
            sucursal = Sucursal.objects.get(id=sucursal_id, estado=True)
            sucursal_nombre = sucursal.nombre
            empresa = sucursal.empresa
            empresa_pk = empresa.id if empresa else None
            bodegas = bodegas.filter(sucursal_id=sucursal_id)
        except Sucursal.DoesNotExist:
            messages.warning(request, 'La sucursal seleccionada no existe o está inactiva.')
            return redirect('bodega_list')
    else:
        empresa_pk = None

    try:
        bodegas = bodegas.all()
        return render(request, 'bodega_list.html', {
            'bodegas': bodegas,
            'sucursal_id': sucursal_id,
            'sucursal_nombre': sucursal_nombre,
            'empresa': empresa,
            'empresa_pk': empresa_pk,
        })
    except DatabaseError:
        messages.error(request, 'Error al cargar las bodegas.')
        return render(request, 'bodega_list.html', {
            'bodegas': [],
            'sucursal_id': sucursal_id,
            'sucursal_nombre': sucursal_nombre,
            'empresa': empresa,
            'empresa_pk': empresa_pk,
        })

@login_required
@permission_required('inventario.add_bodega', raise_exception=True)
def bodega_create(request):
    sucursal_id = request.GET.get('sucursal')
    if not sucursal_id:
        messages.warning(request, 'Debe seleccionar una sucursal para crear una bodega.')
        return redirect('bodega_list')

    try:
        sucursal = Sucursal.objects.get(id=sucursal_id, estado=True)
    except Sucursal.DoesNotExist:
        messages.warning(request, 'La sucursal seleccionada no existe o está inactiva.')
        return redirect('bodega_list')

    if request.method == 'POST':
        form = BodegaForm(request.POST)
        if form.is_valid():
            bodega = form.save(commit=False)
            bodega.sucursal_id = sucursal_id
            bodega.usuario_crea = request.user.id
            bodega.usuario_actualiza = request.user.id
            bodega.save()

            # Auditoría
            datos_nuevos = {
                'nombre': bodega.nombre,
                'sucursal_id': bodega.sucursal_id,
                'tipo': bodega.tipo,
                'estado': bodega.estado,
            }
            Auditoria.objects.create(
                tabla_afectada='bodega',
                operacion='CREATE',
                registro_id=bodega.id,
                datos_anteriores=None,
                datos_nuevos=datos_nuevos,
                usuario_crea=request.user.id,
                descripcion=f'Creación de bodega "{bodega.nombre}" por {request.user.username}'
            )
            messages.success(request, f'✅ Bodega "{bodega.nombre}" creada exitosamente.')
            return redirect(reverse('bodega_list') + f'?sucursal={sucursal_id}')
    else:
        form = BodegaForm()

    return render(request, 'bodega_form.html', {
        'form': form,
        'title': 'Crear Bodega',
        'sucursal_id': sucursal_id,
        'sucursal_nombre': sucursal.nombre
    })

@login_required
@permission_required('inventario.change_bodega', raise_exception=True)
def bodega_edit(request, pk):
    bodega = get_object_or_404(Bodega, pk=pk)
    sucursal_id = request.GET.get('sucursal') or bodega.sucursal_id

    old_data = {
        'nombre': bodega.nombre,
        'sucursal_id': bodega.sucursal_id,
        'tipo': bodega.tipo,
        'estado': bodega.estado,
    }

    if request.method == 'POST':
        form = BodegaForm(request.POST, instance=bodega)
        if form.is_valid():
            bodega = form.save(commit=False)
            bodega.sucursal_id = bodega.sucursal_id or sucursal_id
            bodega.usuario_actualiza = request.user.id
            bodega.save()

            new_data = {
                'nombre': bodega.nombre,
                'sucursal_id': bodega.sucursal_id,
                'tipo': bodega.tipo,
                'estado': bodega.estado,
            }

            Auditoria.objects.create(
                tabla_afectada='bodega',
                operacion='UPDATE',
                registro_id=bodega.id,
                datos_anteriores=old_data,
                datos_nuevos=new_data,
                usuario_actualiza=request.user.id,
                descripcion=f'Edición de bodega "{bodega.nombre}" por {request.user.username}'
            )
            messages.success(request, f'✅ Bodega "{bodega.nombre}" actualizada correctamente.')
            return redirect(reverse('bodega_list') + f'?sucursal={sucursal_id}')
    else:
        form = BodegaForm(instance=bodega)

    return render(request, 'bodega_form.html', {
        'form': form,
        'title': 'Editar Bodega',
        'sucursal_id': sucursal_id,
        'sucursal_nombre': bodega.sucursal.nombre if bodega.sucursal else None
    })

@login_required
@permission_required('inventario.change_bodega', raise_exception=True)
def bodega_toggle_estado(request, pk):
    bodega = get_object_or_404(Bodega, pk=pk)
    old_estado = bodega.estado
    nuevo_estado = not old_estado
    bodega.estado = nuevo_estado
    bodega.usuario_actualiza = request.user.id
    bodega.save()

    Auditoria.objects.create(
        tabla_afectada='bodega',
        operacion='UPDATE',
        registro_id=bodega.id,
        datos_anteriores={'estado': old_estado},
        datos_nuevos={'estado': nuevo_estado},
        usuario_actualiza=request.user.id,
        descripcion=f'Cambio de estado de bodega "{bodega.nombre}" de {"activo" if old_estado else "inactivo"} a {"activo" if nuevo_estado else "inactivo"} por {request.user.username}'
    )

    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({'success': True, 'estado': nuevo_estado})

    sucursal_id = request.GET.get('sucursal') or bodega.sucursal_id
    return redirect(reverse('bodega_list') + f'?sucursal={sucursal_id}')

# ====================== UNIDAD DE MEDIDA ======================
@login_required
@permission_required('inventario.view_unidadmedida', raise_exception=True)
def unidadmedida_list(request):
    try:
        objetos = UnidadMedida.objects.all()
        return render(request, 'unidadmedida_list.html', {'objetos': objetos})
    except DatabaseError:
        messages.error(request, 'Error al cargar las unidades de medida.')
        return render(request, 'unidadmedida_list.html', {'objetos': []})

@login_required
@permission_required('inventario.add_unidadmedida', raise_exception=True)
def unidadmedida_create(request):
    if request.method == 'POST':
        form = UnidadMedidaForm(request.POST)
        if form.is_valid():
            obj = form.save(commit=False)
            obj.usuario_crea = request.user.id
            obj.usuario_actualiza = request.user.id
            obj.save()

            datos_nuevos = {
                'nombre': obj.nombre,
                'abreviatura': obj.abreviatura,
                'estado': obj.estado,
            }
            Auditoria.objects.create(
                tabla_afectada='unidad_medida',
                operacion='CREATE',
                registro_id=obj.id,
                datos_anteriores=None,
                datos_nuevos=datos_nuevos,
                usuario_crea=request.user.id,
                descripcion=f'Creación de unidad "{obj.nombre}" por {request.user.username}'
            )
            messages.success(request, f'✅ Unidad "{obj.nombre}" creada exitosamente.')
            return redirect('unidadmedida_list')
    else:
        form = UnidadMedidaForm()
    return render(request, 'unidadmedida_form.html', {'form': form, 'title': 'Crear Unidad de Medida'})

@login_required
@permission_required('inventario.change_unidadmedida', raise_exception=True)
def unidadmedida_edit(request, pk):
    obj = get_object_or_404(UnidadMedida, pk=pk)
    old_data = {
        'nombre': obj.nombre,
        'abreviatura': obj.abreviatura,
        'estado': obj.estado,
    }

    if request.method == 'POST':
        form = UnidadMedidaForm(request.POST, instance=obj)
        if form.is_valid():
            obj = form.save(commit=False)
            obj.usuario_actualiza = request.user.id
            obj.save()

            new_data = {
                'nombre': obj.nombre,
                'abreviatura': obj.abreviatura,
                'estado': obj.estado,
            }
            Auditoria.objects.create(
                tabla_afectada='unidad_medida',
                operacion='UPDATE',
                registro_id=obj.id,
                datos_anteriores=old_data,
                datos_nuevos=new_data,
                usuario_actualiza=request.user.id,
                descripcion=f'Edición de unidad "{obj.nombre}" por {request.user.username}'
            )
            messages.success(request, f'✅ Unidad "{obj.nombre}" actualizada correctamente.')
            return redirect('unidadmedida_list')
    else:
        form = UnidadMedidaForm(instance=obj)
    return render(request, 'unidadmedida_form.html', {'form': form, 'title': 'Editar Unidad de Medida'})

@login_required
@permission_required('inventario.change_unidadmedida', raise_exception=True)
def unidadmedida_toggle_estado(request, pk):
    obj = get_object_or_404(UnidadMedida, pk=pk)
    old_estado = obj.estado
    nuevo_estado = not old_estado
    obj.estado = nuevo_estado
    obj.usuario_actualiza = request.user.id
    obj.save()

    Auditoria.objects.create(
        tabla_afectada='unidad_medida',
        operacion='UPDATE',
        registro_id=obj.id,
        datos_anteriores={'estado': old_estado},
        datos_nuevos={'estado': nuevo_estado},
        usuario_actualiza=request.user.id,
        descripcion=f'Cambio de estado de unidad "{obj.nombre}" de {"activo" if old_estado else "inactivo"} a {"activo" if nuevo_estado else "inactivo"} por {request.user.username}'
    )

    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({'success': True, 'estado': nuevo_estado})
    return redirect('unidadmedida_list')

# ====================== CATEGORÍA ======================
@login_required
@permission_required('inventario.view_categoriaproducto', raise_exception=True)
def categoria_list(request):
    try:
        objetos = CategoriaProducto.objects.all()
        return render(request, 'categoria_list.html', {'objetos': objetos})
    except DatabaseError:
        messages.error(request, 'Error al cargar las categorías.')
        return render(request, 'categoria_list.html', {'objetos': []})

@login_required
@permission_required('inventario.add_categoriaproducto', raise_exception=True)
def categoria_create(request):
    if request.method == 'POST':
        form = CategoriaProductoForm(request.POST)
        if form.is_valid():
            obj = form.save(commit=False)
            obj.usuario_crea = request.user.id
            obj.usuario_actualiza = request.user.id
            obj.save()

            datos_nuevos = {
                'nombre': obj.nombre,
                'descripcion': obj.descripcion,
                'estado': obj.estado,
            }
            Auditoria.objects.create(
                tabla_afectada='categoria_producto',
                operacion='CREATE',
                registro_id=obj.id,
                datos_anteriores=None,
                datos_nuevos=datos_nuevos,
                usuario_crea=request.user.id,
                descripcion=f'Creación de categoría "{obj.nombre}" por {request.user.username}'
            )
            messages.success(request, f'✅ Categoría "{obj.nombre}" creada exitosamente.')
            return redirect('categoria_list')
    else:
        form = CategoriaProductoForm()
    return render(request, 'categoria_form.html', {'form': form, 'title': 'Crear Categoría'})

@login_required
@permission_required('inventario.change_categoriaproducto', raise_exception=True)
def categoria_edit(request, pk):
    obj = get_object_or_404(CategoriaProducto, pk=pk)
    old_data = {
        'nombre': obj.nombre,
        'descripcion': obj.descripcion,
        'estado': obj.estado,
    }

    if request.method == 'POST':
        form = CategoriaProductoForm(request.POST, instance=obj)
        if form.is_valid():
            obj = form.save(commit=False)
            obj.usuario_actualiza = request.user.id
            obj.save()

            new_data = {
                'nombre': obj.nombre,
                'descripcion': obj.descripcion,
                'estado': obj.estado,
            }
            Auditoria.objects.create(
                tabla_afectada='categoria_producto',
                operacion='UPDATE',
                registro_id=obj.id,
                datos_anteriores=old_data,
                datos_nuevos=new_data,
                usuario_actualiza=request.user.id,
                descripcion=f'Edición de categoría "{obj.nombre}" por {request.user.username}'
            )
            messages.success(request, f'✅ Categoría "{obj.nombre}" actualizada correctamente.')
            return redirect('categoria_list')
    else:
        form = CategoriaProductoForm(instance=obj)
    return render(request, 'categoria_form.html', {'form': form, 'title': 'Editar Categoría'})

@login_required
@permission_required('inventario.change_categoriaproducto', raise_exception=True)
def categoria_toggle_estado(request, pk):
    obj = get_object_or_404(CategoriaProducto, pk=pk)
    old_estado = obj.estado
    nuevo_estado = not old_estado
    obj.estado = nuevo_estado
    obj.usuario_actualiza = request.user.id
    obj.save()

    Auditoria.objects.create(
        tabla_afectada='categoria_producto',
        operacion='UPDATE',
        registro_id=obj.id,
        datos_anteriores={'estado': old_estado},
        datos_nuevos={'estado': nuevo_estado},
        usuario_actualiza=request.user.id,
        descripcion=f'Cambio de estado de categoría "{obj.nombre}" de {"activo" if old_estado else "inactivo"} a {"activo" if nuevo_estado else "inactivo"} por {request.user.username}'
    )

    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({'success': True, 'estado': nuevo_estado})
    return redirect('categoria_list')

# ====================== SUBCATEGORÍA ======================
@login_required
@permission_required('inventario.view_subcategoriaproducto', raise_exception=True)
def subcategoria_list(request):
    try:
        objetos = SubcategoriaProducto.objects.select_related('categoria').all()
        return render(request, 'subcategoria_list.html', {'objetos': objetos})
    except DatabaseError:
        messages.error(request, 'Error al cargar las subcategorías.')
        return render(request, 'subcategoria_list.html', {'objetos': []})

@login_required
@permission_required('inventario.add_subcategoriaproducto', raise_exception=True)
def subcategoria_create(request):
    if request.method == 'POST':
        form = SubcategoriaProductoForm(request.POST)
        if form.is_valid():
            obj = form.save(commit=False)
            obj.usuario_crea = request.user.id
            obj.usuario_actualiza = request.user.id
            obj.save()

            datos_nuevos = {
                'categoria_id': obj.categoria_id,
                'nombre': obj.nombre,
                'descripcion': obj.descripcion,
                'estado': obj.estado,
            }
            Auditoria.objects.create(
                tabla_afectada='subcategoria_producto',
                operacion='CREATE',
                registro_id=obj.id,
                datos_anteriores=None,
                datos_nuevos=datos_nuevos,
                usuario_crea=request.user.id,
                descripcion=f'Creación de subcategoría "{obj.nombre}" por {request.user.username}'
            )
            messages.success(request, f'✅ Subcategoría "{obj.nombre}" creada exitosamente.')
            return redirect('subcategoria_list')
    else:
        form = SubcategoriaProductoForm()
    return render(request, 'subcategoria_form.html', {'form': form, 'title': 'Crear Subcategoría'})

@login_required
@permission_required('inventario.change_subcategoriaproducto', raise_exception=True)
def subcategoria_edit(request, pk):
    obj = get_object_or_404(SubcategoriaProducto, pk=pk)
    old_data = {
        'categoria_id': obj.categoria_id,
        'nombre': obj.nombre,
        'descripcion': obj.descripcion,
        'estado': obj.estado,
    }

    if request.method == 'POST':
        form = SubcategoriaProductoForm(request.POST, instance=obj)
        if form.is_valid():
            obj = form.save(commit=False)
            obj.usuario_actualiza = request.user.id
            obj.save()

            new_data = {
                'categoria_id': obj.categoria_id,
                'nombre': obj.nombre,
                'descripcion': obj.descripcion,
                'estado': obj.estado,
            }
            Auditoria.objects.create(
                tabla_afectada='subcategoria_producto',
                operacion='UPDATE',
                registro_id=obj.id,
                datos_anteriores=old_data,
                datos_nuevos=new_data,
                usuario_actualiza=request.user.id,
                descripcion=f'Edición de subcategoría "{obj.nombre}" por {request.user.username}'
            )
            messages.success(request, f'✅ Subcategoría "{obj.nombre}" actualizada correctamente.')
            return redirect('subcategoria_list')
    else:
        form = SubcategoriaProductoForm(instance=obj)
    return render(request, 'subcategoria_form.html', {'form': form, 'title': 'Editar Subcategoría'})

@login_required
@permission_required('inventario.change_subcategoriaproducto', raise_exception=True)
def subcategoria_toggle_estado(request, pk):
    obj = get_object_or_404(SubcategoriaProducto, pk=pk)
    old_estado = obj.estado
    nuevo_estado = not old_estado
    obj.estado = nuevo_estado
    obj.usuario_actualiza = request.user.id
    obj.save()

    Auditoria.objects.create(
        tabla_afectada='subcategoria_producto',
        operacion='UPDATE',
        registro_id=obj.id,
        datos_anteriores={'estado': old_estado},
        datos_nuevos={'estado': nuevo_estado},
        usuario_actualiza=request.user.id,
        descripcion=f'Cambio de estado de subcategoría "{obj.nombre}" de {"activo" if old_estado else "inactivo"} a {"activo" if nuevo_estado else "inactivo"} por {request.user.username}'
    )

    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({'success': True, 'estado': nuevo_estado})
    return redirect('subcategoria_list')
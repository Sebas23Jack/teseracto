# views.py
import django
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required, permission_required
from django.db import DatabaseError
from django.contrib import messages
from django.http import JsonResponse
from .models import Bodega
from inventario.forms import BodegaForm
from auditoria.models import Auditoria
from empresa.models import ConfiguracionEmpresa, Sucursal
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
            messages.success(request, f' Bodega "{bodega.nombre}" creada exitosamente.')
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
            messages.success(request, f' Bodega "{bodega.nombre}" actualizada correctamente.')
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

from .models import Categoria
from .forms import CategoriaForm, SubCategoriaForm

@login_required
@permission_required('inventario.view_categoria', raise_exception=True)
def categoria_list(request):
    categorias = Categoria.objects.all().order_by('nombre')
    return render(request, 'categoria_list.html', {'categorias': categorias})

@login_required
@permission_required('inventario.add_categoria', raise_exception=True)
def categoria_create(request):
    if request.method == 'POST':
        form = CategoriaForm(request.POST)
        if form.is_valid():
            categoria = form.save(commit=False)
            categoria.usuario_crea = request.user.id
            categoria.usuario_actualiza = request.user.id
            categoria.save()
            Auditoria.objects.create(
                tabla_afectada='categoria',
                operacion='CREATE',
                registro_id=categoria.id,
                datos_nuevos={'nombre': categoria.nombre, 'categoria_padre': categoria.categoria_padre_id},
                usuario_crea=request.user.id,
                descripcion=f'Creación de categoría "{categoria.nombre}" por {request.user.username}'
            )
            messages.success(request, f' Categoría "{categoria.nombre}" creada correctamente.')
            return redirect('categoria_list')
    else:
        form = CategoriaForm()
    return render(request, 'categoria_form.html', {'form': form, 'title': 'Crear Categoría'})

@login_required
@permission_required('inventario.change_categoria', raise_exception=True)
def categoria_edit(request, pk):
    categoria = get_object_or_404(Categoria, pk=pk)
    
    old_data = {
        'nombre': categoria.nombre,
        'descripcion': categoria.descripcion,
        'estado': categoria.estado,
    }
    
    if request.method == 'POST':
        form = CategoriaForm(request.POST, instance=categoria)
        if form.is_valid():
            categoria = form.save(commit=False)
            categoria.usuario_actualiza = request.user.id
            categoria.save()
            
            new_data = {
                'nombre': categoria.nombre,
                'descripcion': categoria.descripcion,
                'estado': categoria.estado,
            }
            
            Auditoria.objects.create(
                tabla_afectada='categoria',
                operacion='UPDATE',
                registro_id=categoria.id,
                datos_anteriores=old_data,
                datos_nuevos=new_data,
                usuario_actualiza=request.user.id,
                descripcion=f'Edición de categoría "{categoria.nombre}" por {request.user.username}'
            )
            
            messages.success(request, f' Categoría "{categoria.nombre}" actualizada correctamente.')
            return redirect('categoria_list')
    else:
        form = CategoriaForm(instance=categoria)
    
    return render(request, 'categoria_form.html', {
        'form': form,
        'title': 'Editar Categoría'
    })

@login_required
@permission_required('inventario.change_categoria', raise_exception=True)
def categoria_toggle_estado(request, pk):
    categoria = get_object_or_404(Categoria, pk=pk)
    old_estado = categoria.estado
    nuevo_estado = not old_estado
    categoria.estado = nuevo_estado
    categoria.usuario_actualiza = request.user.id
    categoria.save()

    Auditoria.objects.create(
        tabla_afectada='categoria',
        operacion='UPDATE',
        registro_id=categoria.id,
        datos_anteriores={'estado': old_estado},
        datos_nuevos={'estado': nuevo_estado},
        usuario_actualiza=request.user.id,
        descripcion=f'Cambio de estado de categoría "{categoria.nombre}" de {"activo" if old_estado else "inactivo"} a {"activo" if nuevo_estado else "inactivo"} por {request.user.username}'
    )

    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({'success': True, 'estado': nuevo_estado})

    return redirect('categoria_list')

@login_required
@permission_required('inventario.add_categoria', raise_exception=True)
def subcategoria_create(request):
    if request.method == 'POST':
        form = SubCategoriaForm(request.POST)
        if form.is_valid():
            categoria = form.save(commit=False)
            categoria.usuario_crea = request.user.id
            categoria.usuario_actualiza = request.user.id
            categoria.save()
            Auditoria.objects.create(
                tabla_afectada='categoria',
                operacion='CREATE',
                registro_id=categoria.id,
                datos_nuevos={'nombre': categoria.nombre, 'categoria_padre': categoria.categoria_padre_id},
                usuario_crea=request.user.id,
                descripcion=f'Creación de subcategoría "{categoria.nombre}" por {request.user.username}'
            )
            messages.success(request, f' Subcategoría "{categoria.nombre}" creada correctamente.')
            return redirect('categoria_list')
    else:
        form = SubCategoriaForm()
    return render(request, 'categoria_form.html', {'form': form, 'title': 'Crear Subcategoría'})

@login_required
@permission_required('inventario.change_categoria', raise_exception=True)
def subcategoria_edit(request, pk):
    categoria = get_object_or_404(Categoria, pk=pk)
    
    old_data = {
        'nombre': categoria.nombre,
        'categoria_padre_id': categoria.categoria_padre_id,
        'descripcion': categoria.descripcion,
        'estado': categoria.estado,
    }
    
    if request.method == 'POST':
        form = SubCategoriaForm(request.POST, instance=categoria)
        if form.is_valid():
            categoria = form.save(commit=False)
            categoria.usuario_actualiza = request.user.id
            categoria.save()
            
            new_data = {
                'nombre': categoria.nombre,
                'categoria_padre_id': categoria.categoria_padre_id,
                'descripcion': categoria.descripcion,
                'estado': categoria.estado,
            }
            
            Auditoria.objects.create(
                tabla_afectada='categoria',
                operacion='UPDATE',
                registro_id=categoria.id,
                datos_anteriores=old_data,
                datos_nuevos=new_data,
                usuario_actualiza=request.user.id,
                descripcion=f'Edición de subcategoría "{categoria.nombre}" por {request.user.username}'
            )
            
            messages.success(request, f' Subcategoría "{categoria.nombre}" actualizada correctamente.')
            return redirect('categoria_list')
    else:
        form = SubCategoriaForm(instance=categoria)
    
    return render(request, 'categoria_form.html', {
        'form': form,
        'title': 'Editar Subcategoría'
    })

from .models import Marca, UnidadMedida
from .forms import MarcaForm, UnidadMedidaForm

@login_required
@permission_required('inventario.view_marca', raise_exception=True)
def marca_list(request):
    marcas = Marca.objects.all().order_by('nombre')
    return render(request, 'marca_list.html', {'marcas': marcas})

@login_required
@permission_required('inventario.add_marca', raise_exception=True)
def marca_create(request):
    if request.method == 'POST':
        form = MarcaForm(request.POST)
        if form.is_valid():
            marca = form.save(commit=False)
            marca.usuario_crea = request.user.id
            marca.usuario_actualiza = request.user.id
            marca.save()

            Auditoria.objects.create(
                tabla_afectada='marca',
                operacion='CREATE',
                registro_id=marca.id,
                datos_nuevos={'nombre': marca.nombre},
                usuario_crea=request.user.id,
                descripcion=f'Creación de marca "{marca.nombre}" por {request.user.username}'
            )

            messages.success(request, f' Marca "{marca.nombre}" creada correctamente.')
            return redirect('marca_list')
    else:
        form = MarcaForm()
    return render(request, 'marca_form.html', {'form': form, 'title': 'Crear Marca'})

@login_required
@permission_required('inventario.change_marca', raise_exception=True)
def marca_edit(request, pk):
    marca = get_object_or_404(Marca, pk=pk)
    old_data = {'nombre': marca.nombre} 

    if request.method == 'POST':
        form = MarcaForm(request.POST, instance=marca)
        if form.is_valid():
            marca = form.save(commit=False)
            marca.usuario_actualiza = request.user.id
            marca.save()

            new_data = {'nombre': marca.nombre}
            Auditoria.objects.create(
                tabla_afectada='marca',
                operacion='UPDATE',
                registro_id=marca.id,
                datos_anteriores=old_data,
                datos_nuevos=new_data,
                usuario_actualiza=request.user.id,
                descripcion=f'Edición de marca "{marca.nombre}" por {request.user.username}'
            )

            messages.success(request, f' Marca "{marca.nombre}" actualizada correctamente.')
            return redirect('marca_list')
    else:
        form = MarcaForm(instance=marca)
    return render(request, 'marca_form.html', {'form': form, 'title': 'Editar Marca'})

@login_required
@permission_required('inventario.change_marca', raise_exception=True)
def marca_toggle_estado(request, pk):
    marca = get_object_or_404(Marca, pk=pk)
    old_estado = marca.estado
    nuevo_estado = not old_estado
    marca.estado = nuevo_estado
    marca.usuario_actualiza = request.user.id
    marca.save()

    Auditoria.objects.create(
        tabla_afectada='marca',
        operacion='UPDATE',
        registro_id=marca.id,
        datos_anteriores={'estado': old_estado},
        datos_nuevos={'estado': nuevo_estado},
        usuario_actualiza=request.user.id,
        descripcion=f'Cambio de estado de marca "{marca.nombre}" de {"activo" if old_estado else "inactivo"} a {"activo" if nuevo_estado else "inactivo"} por {request.user.username}'
    )

    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({'success': True, 'estado': nuevo_estado})

    return redirect('marca_list')


@login_required
@permission_required('inventario.view_unidadmedida', raise_exception=True)
def unidadmedida_list(request):
    unidades = UnidadMedida.objects.all().order_by('nombre')  # Mostrar todas
    return render(request, 'unidades_list.html', {'unidades': unidades})

@login_required
@permission_required('inventario.add_unidadmedida', raise_exception=True)
def unidadmedida_create(request):
    if request.method == 'POST':
        form = UnidadMedidaForm(request.POST)
        if form.is_valid():
            unidad = form.save(commit=False)
            unidad.usuario_crea = request.user.id
            unidad.usuario_actualiza = request.user.id
            unidad.save()

            Auditoria.objects.create(
                tabla_afectada='unidad_medida',
                operacion='CREATE',
                registro_id=unidad.id,
                datos_nuevos={'nombre': unidad.nombre, 'abreviatura': unidad.abreviatura},
                usuario_crea=request.user.id,
                descripcion=f'Creación de unidad "{unidad.nombre}" por {request.user.username}'
            )

            messages.success(request, f' Unidad "{unidad.nombre}" creada correctamente.')
            return redirect('unidadmedida_list')
    else:
        form = UnidadMedidaForm()
    return render(request, 'unidadmedida_form.html', {'form': form, 'title': 'Crear Unidad de Medida'})

@login_required
@permission_required('inventario.change_unidadmedida', raise_exception=True)
def unidadmedida_edit(request, pk):
    unidad = get_object_or_404(UnidadMedida, pk=pk)
    old_data = {'nombre': unidad.nombre, 'abreviatura': unidad.abreviatura}

    if request.method == 'POST':
        form = UnidadMedidaForm(request.POST, instance=unidad)
        if form.is_valid():
            unidad = form.save(commit=False)
            unidad.usuario_actualiza = request.user.id
            unidad.save()

            new_data = {'nombre': unidad.nombre, 'abreviatura': unidad.abreviatura}
            Auditoria.objects.create(
                tabla_afectada='unidad_medida',
                operacion='UPDATE',
                registro_id=unidad.id,
                datos_anteriores=old_data,
                datos_nuevos=new_data,
                usuario_actualiza=request.user.id,
                descripcion=f'Edición de unidad "{unidad.nombre}" por {request.user.username}'
            )

            messages.success(request, f' Unidad "{unidad.nombre}" actualizada correctamente.')
            return redirect('unidadmedida_list')
    else:
        form = UnidadMedidaForm(instance=unidad)
    return render(request, 'unidadmedida_form.html', {'form': form, 'title': 'Editar Unidad de Medida'})

@login_required
@permission_required('inventario.change_unidadmedida', raise_exception=True)
def unidadmedida_toggle_estado(request, pk):
    unidad = get_object_or_404(UnidadMedida, pk=pk)
    old_estado = unidad.estado
    nuevo_estado = not old_estado
    unidad.estado = nuevo_estado
    unidad.usuario_actualiza = request.user.id
    unidad.save()

    Auditoria.objects.create(
        tabla_afectada='unidad_medida',
        operacion='UPDATE',
        registro_id=unidad.id,
        datos_anteriores={'estado': old_estado},
        datos_nuevos={'estado': nuevo_estado},
        usuario_actualiza=request.user.id,
        descripcion=f'Cambio de estado de unidad "{unidad.nombre}" de {"activo" if old_estado else "inactivo"} a {"activo" if nuevo_estado else "inactivo"} por {request.user.username}'
    )

    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({'success': True, 'estado': nuevo_estado})

    return redirect('unidadmedida_list')

from .models import Producto, BodegaProducto
from .forms import ProductoForm, ProductoPreciosForm, BodegaProductoForm

@login_required
@permission_required('inventario.view_producto', raise_exception=True)
def producto_list(request):
    productos = Producto.objects.select_related('categoria', 'marca', 'unidad_medida').all().order_by('nombre')
    return render(request, 'producto_list.html', {'productos': productos})


@login_required
@permission_required('inventario.add_producto', raise_exception=True)
def producto_create(request):
    if request.method == 'POST':
        form = ProductoForm(request.POST)
        if form.is_valid():
            producto = form.save(commit=False)
            producto.codigo = producto.generar_codigo()
            producto.usuario_crea = request.user.id
            producto.usuario_actualiza = request.user.id
            producto.save()

            datos_nuevos = {
                'codigo': producto.codigo,
                'nombre': producto.nombre,
                'categoria_id': producto.categoria_id,
                'marca_id': producto.marca_id,
                'unidad_medida_id': producto.unidad_medida_id,
                'empresa_id': producto.empresa_id,
                'stock_minimo': float(producto.stock_minimo),
                'stock_maximo': float(producto.stock_maximo),
                'tipo': producto.tipo,
                'estado': producto.estado,
            }
            Auditoria.objects.create(
                tabla_afectada='producto',
                operacion='CREATE',
                registro_id=producto.id,
                datos_anteriores=None,
                datos_nuevos=datos_nuevos,
                usuario_crea=request.user.id,
                descripcion=f'Creación de producto "{producto.nombre}" (código {producto.codigo}) por {request.user.username}'
            )

            messages.success(request, f' Producto "{producto.nombre}" creado con código {producto.codigo}.')
            return redirect('producto_list')
    else:
        form = ProductoForm()
    return render(request, 'producto_form.html', {'form': form, 'title': 'Crear Producto'})


@login_required
@permission_required('inventario.change_producto', raise_exception=True)
def producto_edit(request, pk):
    producto = get_object_or_404(Producto, pk=pk)

    old_data = {
        'codigo': producto.codigo,
        'nombre': producto.nombre,
        'categoria_id': producto.categoria_id,
        'marca_id': producto.marca_id,
        'unidad_medida_id': producto.unidad_medida_id,
        'empresa_id': producto.empresa_id,
        'stock_minimo': float(producto.stock_minimo),
        'stock_maximo': float(producto.stock_maximo),
        'tipo': producto.tipo,
        'estado': producto.estado,
    }

    if request.method == 'POST':
        form = ProductoForm(request.POST, instance=producto)
        if form.is_valid():
            producto = form.save(commit=False)
            producto.usuario_actualiza = request.user.id
            producto.save()

            new_data = {
                'codigo': producto.codigo,
                'nombre': producto.nombre,
                'categoria_id': producto.categoria_id,
                'marca_id': producto.marca_id,
                'unidad_medida_id': producto.unidad_medida_id,
                'empresa_id': producto.empresa_id,
                'stock_minimo': float(producto.stock_minimo),
                'stock_maximo': float(producto.stock_maximo),
                'tipo': producto.tipo,
                'estado': producto.estado,
            }

            Auditoria.objects.create(
                tabla_afectada='producto',
                operacion='UPDATE',
                registro_id=producto.id,
                datos_anteriores=old_data,
                datos_nuevos=new_data,
                usuario_actualiza=request.user.id,
                descripcion=f'Edición de producto "{producto.nombre}" (código {producto.codigo}) por {request.user.username}'
            )

            messages.success(request, f' Producto "{producto.nombre}" actualizado correctamente.')
            return redirect('producto_list')
    else:
        form = ProductoForm(instance=producto)
    return render(request, 'producto_form.html', {'form': form, 'title': 'Editar Producto'})


@login_required
@permission_required('inventario.change_producto', raise_exception=True)
def producto_precios(request, pk):
    producto = get_object_or_404(Producto, pk=pk)

    old_data = {
        'precio_compra': float(producto.precio_compra),
        'porcentaje_cliente': float(producto.porcentaje_cliente),
        'precio_venta_cliente': float(producto.precio_venta_cliente),
        'porcentaje_distribuidor': float(producto.porcentaje_distribuidor),
        'precio_venta_distribuidor': float(producto.precio_venta_distribuidor),
        'porcentaje_promocion': float(producto.porcentaje_promocion),
        'precio_venta_promocion': float(producto.precio_venta_promocion),
    }

    if request.method == 'POST':
        form = ProductoPreciosForm(request.POST, instance=producto)
        if form.is_valid():
            producto = form.save(commit=False)
            producto.usuario_actualiza = request.user.id
            producto.save()

            new_data = {
                'precio_compra': float(producto.precio_compra),
                'porcentaje_cliente': float(producto.porcentaje_cliente),
                'precio_venta_cliente': float(producto.precio_venta_cliente),
                'porcentaje_distribuidor': float(producto.porcentaje_distribuidor),
                'precio_venta_distribuidor': float(producto.precio_venta_distribuidor),
                'porcentaje_promocion': float(producto.porcentaje_promocion),
                'precio_venta_promocion': float(producto.precio_venta_promocion),
            }

            Auditoria.objects.create(
                tabla_afectada='producto',
                operacion='UPDATE',
                registro_id=producto.id,
                datos_anteriores=old_data,
                datos_nuevos=new_data,
                usuario_actualiza=request.user.id,
                descripcion=f'Actualización de precios de producto "{producto.nombre}" (código {producto.codigo}) por {request.user.username}'
            )

            messages.success(request, f' Precios de "{producto.nombre}" actualizados correctamente.')
            return redirect('producto_list')
    else:
        form = ProductoPreciosForm(instance=producto)
    return render(request, 'producto_precios_form.html', {
        'form': form,
        'producto': producto,
        'title': f'Precios de {producto.nombre}'
    })


@login_required
@permission_required('inventario.change_producto', raise_exception=True)
def producto_toggle_estado(request, pk):
    producto = get_object_or_404(Producto, pk=pk)
    old_estado = producto.estado
    nuevo_estado = not old_estado
    producto.estado = nuevo_estado
    producto.usuario_actualiza = request.user.id
    producto.save()

    Auditoria.objects.create(
        tabla_afectada='producto',
        operacion='UPDATE',
        registro_id=producto.id,
        datos_anteriores={'estado': old_estado},
        datos_nuevos={'estado': nuevo_estado},
        usuario_actualiza=request.user.id,
        descripcion=f'Cambio de estado de producto "{producto.nombre}" (código {producto.codigo}) de {"activo" if old_estado else "inactivo"} a {"activo" if nuevo_estado else "inactivo"} por {request.user.username}'
    )

    estado_texto = 'activado' if nuevo_estado else 'desactivado'
    messages.success(request, f' Producto "{producto.nombre}" {estado_texto} correctamente.')
    return redirect('producto_list')

from empresa.models import Configuracion, ConfiguracionEmpresa
from django.db import transaction
@login_required
@permission_required('inventario.view_bodegaproducto', raise_exception=True)
def bodega_productos_asignados(request, bodega_id):
    bodega = get_object_or_404(Bodega, pk=bodega_id, estado=True)
    asignaciones = BodegaProducto.objects.filter(
        bodega_id=bodega_id,
        estado=True
    ).select_related('producto')

    context = {
        'bodega': bodega,
        'asignaciones': asignaciones,
        'title': f'Productos asignados a {bodega.nombre}',
    }
    return render(request, 'bodega_productos_asignados.html', context)

def obtener_configuraciones_precio(empresa):
    costo_produccion = 0
    porcentaje_ganancia = 0
    try:
        config_costo = Configuracion.objects.get(nombre__iexact='Costo Produccion')
        ce_costo = ConfiguracionEmpresa.objects.get(empresa=empresa, configuracion=config_costo)
        costo_produccion = float(ce_costo.valor or 0)
    except:
        pass

    try:
        config_ganancia = Configuracion.objects.get(nombre__iexact='Porcentaje Ganacia')
        ce_ganancia = ConfiguracionEmpresa.objects.get(empresa=empresa, configuracion=config_ganancia)
        porcentaje_ganancia = float(ce_ganancia.valor or 0)
    except:
        pass

    return costo_produccion, porcentaje_ganancia

@login_required
@permission_required('inventario.add_bodegaproducto', raise_exception=True)
def bodega_asignar_producto(request, bodega_id):
    bodega = get_object_or_404(Bodega, pk=bodega_id, estado=True)
    empresa = (
        Bodega.objects
        .filter(id=bodega_id)
        .values_list("sucursal__empresa_id", flat=True)
        .first()
    )

    costo_produccion, porcentaje_ganancia = obtener_configuraciones_precio(empresa)

    if request.method == 'POST':
        form = BodegaProductoForm(request.POST, bodega=bodega)
        if form.is_valid():
            with transaction.atomic():
                producto = form.cleaned_data['producto']
                aplicar_incremento = form.cleaned_data.get('aplicar_incremento', False)

                bp = form.save(
                    commit=False,
                    producto=producto,
                    empresa=empresa,
                    costo_produccion=costo_produccion,
                    porcentaje_ganancia=porcentaje_ganancia,
                    aplicar_incremento=aplicar_incremento
                )
                bp.usuario_crea = request.user.id
                bp.usuario_actualiza = request.user.id
                bp.save()

                datos_nuevos = {
                    'bodega_id': bp.bodega_id,
                    'producto_id': bp.producto_id,
                    'stock': float(bp.stock),
                    'precio_compra': float(bp.precio_compra),
                    'porcentaje_cliente': float(bp.porcentaje_cliente),
                    'precio_venta_cliente': float(bp.precio_venta_cliente),
                    'porcentaje_distribuidor': float(bp.porcentaje_distribuidor),
                    'precio_venta_distribuidor': float(bp.precio_venta_distribuidor),
                    'porcentaje_promocion': float(bp.porcentaje_promocion),
                    'precio_venta_promocion': float(bp.precio_venta_promocion),
                    'estado': bp.estado,
                    'costo_produccion_aplicado': float(costo_produccion),
                    'porcentaje_ganancia_aplicado': float(porcentaje_ganancia),
                    'aplicar_incremento': aplicar_incremento,
                }

                descripcion = (
                    f"Asignación del producto '{producto.nombre}' (ID: {producto.id}) "
                    f"a la bodega '{bodega.nombre}' (ID: {bodega.id}) "
                    f"con stock {bp.stock} por {request.user.username}. "
                    f"Costo producción: {costo_produccion}, "
                    f"Incremento ganancia: {'Sí' if aplicar_incremento else 'No'}"
                )

                Auditoria.objects.create(
                    tabla_afectada='bodega_producto',
                    operacion='CREATE',
                    registro_id=bp.id,
                    datos_anteriores=None,
                    datos_nuevos=datos_nuevos,
                    usuario_crea=request.user.id,
                    descripcion=descripcion
                )

            messages.success(request, f'Producto "{producto.nombre}" asignado a bodega "{bodega.nombre}" correctamente.')
            return redirect('bodega_list')
    else:
        producto_id = request.GET.get('producto')
        producto = None
        if producto_id:
            producto = get_object_or_404(Producto, pk=producto_id, estado=True)
        form = BodegaProductoForm(bodega=bodega, producto=producto)

    return render(request, 'bodega_asignar_producto.html', {
        'form': form,
        'bodega': bodega,
        'costo_produccion': costo_produccion,
        'porcentaje_ganancia': porcentaje_ganancia,
        'title': f'Asignar Producto a Bodega {bodega.nombre}'
    })
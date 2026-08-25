import django
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required, permission_required
from django.db import DatabaseError
from django.db.models import Q
from django.contrib import messages
from django.http import JsonResponse
from django.core.exceptions import PermissionDenied
from .models import Bodega
from inventario.forms import BodegaForm
from auditoria.models import Auditoria
from empresa.models import ConfiguracionEmpresa, Sucursal
from django.urls import reverse
from teseracto.scope import scope_empresa_q, scope_proveedor_empresa


def _es_empleado_o_superuser(request):
    if request.user.is_superuser:
        return True
    try:
        return request.user.empleado is not None
    except Exception:
        return False


@login_required
@permission_required('inventario.view_bodega', raise_exception=True)
def bodega_list(request):
    sucursal_id = request.GET.get('sucursal')
    empresa_pk = request.GET.get('empresa')
    sucursal_nombre = None
    empresa = None
    bodegas = Bodega.objects.select_related('sucursal', 'sucursal__empresa')

    if not sucursal_id and not request.user.is_superuser:
        try:
            empleado = request.user.empleado
            if empleado and empleado.sucursal:
                sucursal_id = str(empleado.sucursal_id)
        except Exception:
            pass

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
            bodega.nombre = bodega.nombre.strip().upper() # CREADA X
            bodega.sucursal_id = sucursal_id
            bodega.usuario_crea = request.user.id
            bodega.usuario_actualiza = request.user.id
            bodega.save()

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
    bodega = get_object_or_404(
        Bodega.objects.filter(scope_empresa_q(request.user, 'sucursal__empresa_id')), pk=pk
    )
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
            bodega.nombre = bodega.nombre.strip().upper() # CREADA X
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
    bodega = get_object_or_404(
        Bodega.objects.filter(scope_empresa_q(request.user, 'sucursal__empresa_id')), pk=pk
    )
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


def _empresa_actual_usuario(request):
    """Empresa del empleado logueado (None si no tiene)."""
    try:
        empleado = getattr(request.user, 'empleado', None)
        if empleado and empleado.sucursal:
            return empleado.sucursal.empresa_id
    except Exception:
        pass
    return None


def _empresa_del_form(form, request):
    """Empresa elegida en el form; si viene vacía usa la del empleado logueado
    o la primera empresa si el usuario es superusuario."""
    empresa_id = form.cleaned_data.get('empresa_id') or None
    if not empresa_id:
        empresa_id = _empresa_actual_usuario(request)
    if not empresa_id and getattr(request.user, 'is_superuser', False):
        primera = Empresa.objects.filter(estado=True).order_by('id').first()
        empresa_id = primera.id if primera else None
    return empresa_id

@login_required
@permission_required('inventario.view_categoria', raise_exception=True)
@login_required
def categoria_list(request):
    categorias = Categoria.objects.all().order_by('nombre')
    return render(request, 'categoria_list.html', {'categorias': categorias})

@login_required
@permission_required('inventario.add_categoria', raise_exception=True)
def categoria_create(request):
    if request.method == 'POST':
        form = CategoriaForm(request.POST, user=request.user)
        if form.is_valid():
            categoria = form.save(commit=False)
            categoria.nombre = categoria.nombre.strip().upper() # CREADA X
            categoria.empresa_id = _empresa_del_form(form, request)
            categoria.usuario_crea = request.user.id
            categoria.usuario_actualiza = request.user.id
            categoria.save()
            Auditoria.objects.create(
                tabla_afectada='categoria',
                operacion='CREATE',
                registro_id=categoria.id,
                datos_nuevos={'nombre': categoria.nombre, 'categoria_padre': categoria.categoria_padre_id, 'empresa_id': categoria.empresa_id},
                usuario_crea=request.user.id,
                descripcion=f'Creación de categoría "{categoria.nombre}" por {request.user.username}'
            )
            messages.success(request, f' Categoría "{categoria.nombre}" creada correctamente.')
            return redirect('categoria_list')
    else:
        form = CategoriaForm(user=request.user)
    return render(request, 'categoria_form.html', {'form': form, 'title': 'Crear Categoría'})

@login_required
@permission_required('inventario.change_categoria', raise_exception=True)
def categoria_edit(request, pk):
    categoria = get_object_or_404(Categoria, pk=pk)
    
    old_data = {
        'nombre': categoria.nombre,
        'empresa_id': categoria.empresa_id,
        'estado': categoria.estado,
    }
    
    if request.method == 'POST':
        form = CategoriaForm(request.POST, instance=categoria, user=request.user)
        if form.is_valid():
            categoria = form.save(commit=False)
            categoria.nombre = categoria.nombre.strip().upper() # CREADA X
            categoria.empresa_id = _empresa_del_form(form, request)
            categoria.usuario_actualiza = request.user.id
            categoria.save()
            
            new_data = {
                'nombre': categoria.nombre,
                'empresa_id': categoria.empresa_id,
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
        form = CategoriaForm(instance=categoria, user=request.user)
    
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
        form = SubCategoriaForm(request.POST, user=request.user)
        if form.is_valid():
            categoria = form.save(commit=False)
            categoria.nombre = categoria.nombre.strip().upper() # CREADA X
            categoria.empresa_id = _empresa_del_form(form, request)
            categoria.usuario_crea = request.user.id
            categoria.usuario_actualiza = request.user.id
            categoria.save()
            Auditoria.objects.create(
                tabla_afectada='categoria',
                operacion='CREATE',
                registro_id=categoria.id,
                datos_nuevos={'nombre': categoria.nombre, 'categoria_padre': categoria.categoria_padre_id, 'empresa_id': categoria.empresa_id},
                usuario_crea=request.user.id,
                descripcion=f'Creación de subcategoría "{categoria.nombre}" por {request.user.username}'
            )
            messages.success(request, f' Subcategoría "{categoria.nombre}" creada correctamente.')
            return redirect('categoria_list')
    else:
        form = SubCategoriaForm(user=request.user)
    return render(request, 'categoria_form.html', {'form': form, 'title': 'Crear Subcategoría'})

@login_required
@permission_required('inventario.change_categoria', raise_exception=True)
def subcategoria_edit(request, pk):
    categoria = get_object_or_404(Categoria, pk=pk)
    
    old_data = {
        'nombre': categoria.nombre,
        'categoria_padre_id': categoria.categoria_padre_id,
        'empresa_id': categoria.empresa_id,
        'estado': categoria.estado,
    }
    
    if request.method == 'POST':
        form = SubCategoriaForm(request.POST, instance=categoria, user=request.user)
        if form.is_valid():
            categoria = form.save(commit=False)
            categoria.nombre = categoria.nombre.strip().upper() # CREADA X
            categoria.empresa_id = _empresa_del_form(form, request)
            categoria.usuario_actualiza = request.user.id
            categoria.save()
            
            new_data = {
                'nombre': categoria.nombre,
                'categoria_padre_id': categoria.categoria_padre_id,
                'empresa_id': categoria.empresa_id,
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
        form = SubCategoriaForm(instance=categoria, user=request.user)
    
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
        form = MarcaForm(request.POST, user=request.user)
        if form.is_valid():
            marca = form.save(commit=False)
            marca.nombre = marca.nombre.strip().upper() # CREADA X
            marca.empresa_id = _empresa_del_form(form, request)
            marca.usuario_crea = request.user.id
            marca.usuario_actualiza = request.user.id
            marca.save()

            Auditoria.objects.create(
                tabla_afectada='marca',
                operacion='CREATE',
                registro_id=marca.id,
                datos_nuevos={'nombre': marca.nombre, 'empresa_id': marca.empresa_id},
                usuario_crea=request.user.id,
                descripcion=f'Creación de marca "{marca.nombre}" por {request.user.username}'
            )

            messages.success(request, f' Marca "{marca.nombre}" creada correctamente.')
            return redirect('marca_list')
    else:
        form = MarcaForm(user=request.user)
    return render(request, 'marca_form.html', {'form': form, 'title': 'Crear Marca'})

@login_required
@permission_required('inventario.change_marca', raise_exception=True)
def marca_edit(request, pk):
    marca = get_object_or_404(Marca, pk=pk)
    old_data = {'nombre': marca.nombre, 'empresa_id': marca.empresa_id} 

    if request.method == 'POST':
        form = MarcaForm(request.POST, instance=marca, user=request.user)
        if form.is_valid():
            marca = form.save(commit=False)
            marca.nombre = marca.nombre.strip().upper() # CREADA X
            marca.empresa_id = _empresa_del_form(form, request)
            marca.usuario_actualiza = request.user.id
            marca.save()

            new_data = {'nombre': marca.nombre, 'empresa_id': marca.empresa_id}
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
        form = MarcaForm(instance=marca, user=request.user)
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
    unidades = UnidadMedida.objects.all().order_by('nombre')
    return render(request, 'unidades_list.html', {'unidades': unidades})

@login_required
@permission_required('inventario.add_unidadmedida', raise_exception=True)
def unidadmedida_create(request):
    if request.method == 'POST':
        form = UnidadMedidaForm(request.POST, user=request.user)
        if form.is_valid():
            unidad = form.save(commit=False)
            unidad.nombre = unidad.nombre.strip().upper() # CREADA X
            unidad.empresa_id = _empresa_del_form(form, request)
            unidad.usuario_crea = request.user.id
            unidad.usuario_actualiza = request.user.id
            unidad.save()

            Auditoria.objects.create(
                tabla_afectada='unidad_medida',
                operacion='CREATE',
                registro_id=unidad.id,
                datos_nuevos={'nombre': unidad.nombre, 'abreviatura': unidad.abreviatura, 'empresa_id': unidad.empresa_id},
                usuario_crea=request.user.id,
                descripcion=f'Creación de unidad "{unidad.nombre}" por {request.user.username}'
            )

            messages.success(request, f' Unidad "{unidad.nombre}" creada correctamente.')
            return redirect('unidadmedida_list')
    else:
        form = UnidadMedidaForm(user=request.user)
    return render(request, 'unidadmedida_form.html', {'form': form, 'title': 'Crear Unidad de Medida'})

@login_required
@permission_required('inventario.change_unidadmedida', raise_exception=True)
def unidadmedida_edit(request, pk):
    unidad = get_object_or_404(UnidadMedida, pk=pk)
    old_data = {'nombre': unidad.nombre, 'abreviatura': unidad.abreviatura, 'empresa_id': unidad.empresa_id}

    if request.method == 'POST':
        form = UnidadMedidaForm(request.POST, instance=unidad, user=request.user)
        if form.is_valid():
            unidad = form.save(commit=False)
            unidad.nombre = unidad.nombre.strip().upper() # CREADA X
            unidad.empresa_id = _empresa_del_form(form, request)
            unidad.usuario_actualiza = request.user.id
            unidad.save()

            new_data = {'nombre': unidad.nombre, 'abreviatura': unidad.abreviatura, 'empresa_id': unidad.empresa_id}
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
        form = UnidadMedidaForm(instance=unidad, user=request.user)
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
    from inventario.models import Producto, BodegaProducto, Bodega

    # Obtener TODOS los productos de la tabla Producto
    productos = list(
        Producto.objects
        .select_related('categoria', 'marca', 'unidad_medida')
        .all()
        .order_by('nombre')
    )

    # Obtener bodegas y stock de los productos
    bp_qs = BodegaProducto.objects.filter(
        producto_id__in=[p.id for p in productos],
        estado=True
    )

    bodega_map = {}

    for bp in bp_qs:
        bodega = Bodega.objects.filter(id=bp.bodega_id).first()
        nombre = bodega.nombre if bodega else 'Sin bodega'

        bodega_map.setdefault(bp.producto_id, []).append({
            'nombre': nombre,
            'stock': bp.stock
        })

    # Agregar información de bodegas a cada producto
    for p in productos:
        p.bodegas_info = bodega_map.get(p.id, [])

    return render(
        request,
        'producto_list.html',
        {'productos': productos}
    )


@login_required
@permission_required('inventario.add_producto', raise_exception=True)
def producto_create(request):
    if request.method == 'POST':
        form = ProductoForm(request.POST, user=request.user)
        if form.is_valid():
            producto = form.save(commit=False)
            producto.nombre = producto.nombre.strip().upper() # CREADA X
            producto.modelo = producto.modelo.strip().upper() # CREADA X
            producto.empresa_id = _empresa_del_form(form, request)
            producto.usuario_crea = request.user.id
            producto.usuario_actualiza = request.user.id
            try:
                empleado = request.user.empleado
                if empleado is not None:
                    producto.porcentaje_cliente = empleado.porcentaje_cliente
                    producto.porcentaje_distribuidor = empleado.porcentaje_distribuidor
                    producto.porcentaje_promocion = empleado.porcentaje_oferta
            except Exception:
                pass
            producto.save()
            empresa_id = None
            try:
                empleado = request.user.empleado
                if empleado and empleado.sucursal:
                    empresa_id = empleado.sucursal.empresa_id
            except Exception:
                pass
            datos_nuevos = {
                'codigo': producto.codigo,
                'nombre': producto.nombre,
                'categoria_id': producto.categoria_id,
                'marca_id': producto.marca_id,
                'unidad_medida_id': producto.unidad_medida_id,
                'empresa_id': empresa_id,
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
        form = ProductoForm(user=request.user)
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
        form = ProductoForm(request.POST, instance=producto, user=request.user)
        if form.is_valid():
            producto = form.save(commit=False)
            producto.nombre = producto.nombre.strip().upper() # CREADA X
            producto.empresa_id = _empresa_del_form(form, request)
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
        form = ProductoForm(instance=producto, user=request.user)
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
            return redirect('bodega_productos_asignados', bodega_id=bodega.id)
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

from decimal import Decimal
import json
from .models import Compra, CompraDetalle, DetallePagoCompra, Kardex
from .forms import CompraCreateForm, AutorizarCompraForm, PagarCompraForm
from usuario.models import Proveedor
from empresa.models import ConfiguracionEmpresa, Empresa
from auditoria.models import Auditoria
from inventario.models import Producto, Bodega, BodegaProducto, Kardex
from django.utils import timezone
from django.utils.dateparse import parse_date

@login_required
@permission_required('inventario.view_kardex', raise_exception=True)
def kardex_list(request):
    desde = request.GET.get('desde', '')
    hasta = request.GET.get('hasta', '')
    tipo = request.GET.get('tipo', '')
    bodega_id = request.GET.get('bodega', '')

    error = None
    validado = False
    if request.GET:
        f_desde = parse_date(desde)
        f_hasta = parse_date(hasta)
        if f_desde is None or f_hasta is None:
            error = 'Debe seleccionar la fecha desde y la fecha hasta (obligatorias).'
        elif f_desde > f_hasta:
            error = 'La fecha desde no puede ser mayor que la fecha hasta.'
        else:
            validado = True

    registros = Kardex.objects.none()
    if validado:
        registros = Kardex.objects.filter(
            fecha_crea__date__gte=f_desde,
            fecha_crea__date__lte=f_hasta,
        ).order_by('-fecha_crea')

        if tipo in ('E', 'S'):
            registros = registros.filter(tipo_movimiento=tipo)
        if bodega_id.isdigit():
            registros = registros.filter(bodega_codigo=bodega_id)

    nombres_producto = {p.id: f"{p.codigo} - {p.nombre}" for p in Producto.objects.all()}
    nombres_bodega = {b.id: b.nombre for b in Bodega.objects.all()}

    filas = []
    for k in registros:
        filas.append({
            'id': k.id,
            'fecha_crea': k.fecha_crea,
            'producto': nombres_producto.get(k.producto_codigo, f"Código {k.producto_codigo}"),
            'bodega': nombres_bodega.get(k.bodega_codigo, '—'),
            'tipo_movimiento': k.tipo_movimiento,
            'detalle': k.detalle,
            'cantidad_entrada': k.cantidad_entrada,
            'costo_unitario_entrada': k.costo_unitario_entrada,
            'costo_total_entrada': k.costo_total_entrada,
            'cantidad_salida': k.cantidad_salida,
            'costo_unitario_salida': k.costo_unitario_salida,
            'costo_total_salida': k.costo_total_salida,
            'estado': k.estado,
        })

    return render(request, 'kardex_list.html', {
        'kardex': filas,
        'tipo': tipo,
        'bodega_id': bodega_id,
        'bodegas': Bodega.objects.all().order_by('nombre'),
        'desde': desde,
        'hasta': hasta,
        'filtrado': validado,
        'error': error,
    })

def _obtener_impuestos_por_empresa(empresa_id):
    configs = {
        'IVA': Decimal(0),
        'IMPUESTO_1': Decimal(0),
        'IMPUESTO_2': Decimal(0),
        'IMPUESTO_3': Decimal(0),
    }
    for key in configs.keys():
        ce = ConfiguracionEmpresa.objects.filter(
            empresa_id=empresa_id,
            configuracion__descripcion=key,
            estado=True
        ).first()
        if ce and ce.valor:
            try:
                configs[key] = Decimal(ce.valor.replace(',', '.'))
            except:
                pass
    return {
        'base_imponible': configs['IVA'],
        'impuesto_1': configs['IMPUESTO_1'],
        'impuesto_2': configs['IMPUESTO_2'],
        'impuesto_3': configs['IMPUESTO_3'],
    }

def obtener_presupuesto_inventario(empresa_id):
    ce = ConfiguracionEmpresa.objects.filter(
        empresa_id=empresa_id,
        configuracion__descripcion='PRESUPUESTO INVENTARIO',
        estado=True
    ).first()
    if ce and ce.valor:
        try:
            return Decimal(ce.valor.replace(',', '.'))
        except:
            pass
    return Decimal(0)


@login_required
@permission_required('inventario.view_compra', raise_exception=True)
def compra_list(request):
    try:
        from teseracto.scope import get_empresa_id, scope_proveedor_empresa
        from django.db.models import Case, IntegerField, Value, When
        qs = Compra.objects.filter(estado=True)
        eid = get_empresa_id(request.user)
        if eid is not None:
            qs = qs.filter(scope_proveedor_empresa(request.user))
        compras = qs.order_by(
            Case(
                When(estado_compra='PENDIENTE', then=Value(0)),
                default=Value(1),
                output_field=IntegerField(),
            ),
            '-fecha_crea',
        ).all()
        for compra in compras:
            proveedor = Proveedor.objects.filter(id=compra.proveedor_id).first()
            compra.proveedor_nombre = proveedor.get_full_name() if proveedor else 'Desconocido'
        return render(request, 'compra_list.html', {'compras': compras})
    except DatabaseError:
        messages.error(request, 'Error al cargar las compras.')
        return render(request, 'compra_list.html', {'compras': []})

@login_required
@permission_required('inventario.add_compra', raise_exception=True)
def compra_create(request):
    empresa_id = None
    try:
        empleado = request.user.empleado
        if empleado and empleado.sucursal:
            empresa_id = empleado.sucursal.empresa_id
    except Exception:
        pass
    empresas = Empresa.objects.filter(estado=True)
    if empresa_id:
        proveedores = Proveedor.objects.filter(estado=True, empresa_id=empresa_id)
    else:
        proveedores = Proveedor.objects.filter(estado=True)
    impuestos = _obtener_impuestos_por_empresa(empresa_id) if empresa_id else {}
    base_imponible = impuestos.get('base_imponible', Decimal(0))
    impuesto_1 = impuestos.get('impuesto_1', Decimal(0))
    impuesto_2 = impuestos.get('impuesto_2', Decimal(0))
    impuesto_3 = impuestos.get('impuesto_3', Decimal(0))

    if request.method == 'POST':
        form = CompraCreateForm(request.POST, request.FILES, user=request.user)
        if form.is_valid():
            proveedor = form.cleaned_data['proveedor_id']
            tipo = form.cleaned_data['tipo']
            fecha_documento = form.cleaned_data['fecha_documento']
            proforma = form.cleaned_data.get('proforma')

            productos_data = request.POST.get('productos_data', '[]')
            try:
                productos_json = json.loads(productos_data)
            except:
                productos_json = []

            if not productos_json:
                messages.error(request, 'Debe agregar al menos un producto.')
                impuestos = _obtener_impuestos_por_empresa(proveedor.empresa_id)
                return render(request, 'compra_form.html', {
                    'form': form,
                    'proveedores': proveedores,
                    'base_imponible': impuestos['base_imponible'],
                    'impuesto_1': impuestos['impuesto_1'],
                    'impuesto_2': impuestos['impuesto_2'],
                    'impuesto_3': impuestos['impuesto_3'],
                })

            empresa_id = proveedor.empresa_id
            impuestos = _obtener_impuestos_por_empresa(empresa_id)
            base_imponible = impuestos['base_imponible']
            impuesto_1 = impuestos['impuesto_1']
            impuesto_2 = impuestos['impuesto_2']
            impuesto_3 = impuestos['impuesto_3']

            with transaction.atomic():
                compra = Compra(
                    proveedor_id=proveedor.id,
                    usuario_codigo=request.user.id,
                    estado_compra='PENDIENTE',
                    base_imponible=base_imponible,
                    impuesto_1=impuesto_1,
                    impuesto_2=impuesto_2,
                    impuesto_3=impuesto_3,
                    tipo=tipo,
                    fecha_contable=fecha_documento,
                    fecha_documento=fecha_documento,
                    proforma=proforma,
                    estado=True,
                )
                compra.codigo_compra = generar_codigo_compra()
                compra.save()

                sub_total = Decimal(0)
                for item in productos_json:
                    prod = get_object_or_404(Producto, id=item['producto_id'], estado=True)
                    cant = Decimal(str(item['cantidad']))
                    prec = Decimal(str(item['precio']))
                    total_det = cant * prec
                    sub_total += total_det

                    CompraDetalle.objects.create(
                        compra=compra,
                        producto_id=prod.id,
                        nombre_producto=prod.nombre,
                        cantidad=cant,
                        precio=prec,
                        total=total_det,
                        detalles=''
                    )

                iva_amount = sub_total * (base_imponible / Decimal(100))
                imp1_amount = sub_total * (impuesto_1 / Decimal(100))
                imp2_amount = sub_total * (impuesto_2 / Decimal(100))
                imp3_amount = sub_total * (impuesto_3 / Decimal(100))
                total = sub_total + iva_amount + imp1_amount + imp2_amount + imp3_amount

                compra.sub_total = sub_total
                compra.total = total
                compra.save()

                Auditoria.objects.create(
                    tabla_afectada='compra',
                    operacion='CREATE',
                    registro_id=compra.id,
                    datos_nuevos={
                        'codigo_compra': compra.codigo_compra,
                        'proveedor_id': compra.proveedor_id,
                        'tipo': compra.tipo,
                        'estado_compra': compra.estado_compra,
                        'total': str(compra.total),
                    },
                    usuario_crea=request.user.id,
                    descripcion=f'Creación de compra {compra.codigo_compra}'
                )

            messages.success(request, f'Compra {compra.codigo_compra} creada exitosamente.')
            return redirect('compra_list')
        else:
            pass
    else:
        form = CompraCreateForm(user=request.user)

    return render(request, 'compra_form.html', {
        'form': form,
        'proveedores': proveedores,
        'base_imponible': base_imponible,
        'impuesto_1': impuesto_1,
        'impuesto_2': impuesto_2,
        'impuesto_3': impuesto_3,
    })

def generar_codigo_compra():
    ultima = Compra.objects.all().order_by('-id').first()
    if ultima:
        try:
            num = int(ultima.codigo_compra.split('-')[1]) + 1
        except:
            num = 1
    else:
        num = 1
    return f"COMP-{str(num).zfill(5)}"

@login_required
def productos_por_proveedor_json(request):
    if not _es_empleado_o_superuser(request):
        return JsonResponse({'error': 'No autorizado'}, status=403)
    from teseracto.scope import get_sucursal_id
    sucursal_id = get_sucursal_id(request.user)
    bodegas = Bodega.objects.filter(estado=True)
    if sucursal_id is not None:
        bodegas = bodegas.filter(sucursal_id=sucursal_id)
    bodega_ids = list(bodegas.values_list('id', flat=True))
    stock_map = {}
    if bodega_ids:
        for bp in BodegaProducto.objects.filter(bodega_id__in=bodega_ids, estado=True):
            stock_map[bp.producto_id] = stock_map.get(bp.producto_id, 0) + bp.stock
    productos = Producto.objects.filter(estado=True).order_by('nombre')
    data = [{
        'producto_id': p.id,
        'producto_nombre': p.nombre,
        'precio_compra': float(p.precio_compra),
        'stock': int(stock_map.get(p.id, 0)),
    } for p in productos]
    return JsonResponse(data, safe=False)

@login_required
def api_buscar_producto_compra(request):
    if not _es_empleado_o_superuser(request):
        return JsonResponse({'error': 'No autorizado'}, status=403)
    q = request.GET.get('q', '')
    from teseracto.scope import get_sucursal_id
    sucursal_id = get_sucursal_id(request.user)
    bodegas = Bodega.objects.filter(estado=True)
    if sucursal_id is not None:
        bodegas = bodegas.filter(sucursal_id=sucursal_id)
    bodega_ids = list(bodegas.values_list('id', flat=True))
    stock_map = {}
    if bodega_ids:
        for bp in BodegaProducto.objects.filter(bodega_id__in=bodega_ids, estado=True):
            stock_map[bp.producto_id] = stock_map.get(bp.producto_id, 0) + bp.stock
    productos = Producto.objects.filter(
        Q(nombre__icontains=q) | Q(codigo__icontains=q)
    ).filter(estado=True).distinct()[:50]
    data = []
    for p in productos:
        stock = stock_map.get(p.id, 0)
        data.append({
            'id': p.id,
            'text': f'{p.nombre} ({p.codigo})',
            'nombre': p.nombre,
            'codigo': p.codigo,
            'precio_compra': float(p.precio_compra),
            'stock': int(stock),
        })
    return JsonResponse(data, safe=False)

@login_required
def impuestos_por_proveedor_json(request):
    if not _es_empleado_o_superuser(request):
        return JsonResponse({'error': 'No autorizado'}, status=403)
    proveedor_id = request.GET.get('proveedor_id')
    if not proveedor_id:
        return JsonResponse({}, status=400)
    proveedor = get_object_or_404(Proveedor, id=proveedor_id, estado=True)
    imp = _obtener_impuestos_por_empresa(proveedor.empresa_id)
    return JsonResponse({
        'iva': float(imp['base_imponible']),
        'impuesto_1': float(imp['impuesto_1']),
        'impuesto_2': float(imp['impuesto_2']),
        'impuesto_3': float(imp['impuesto_3']),
    })

@login_required
@permission_required('inventario.view_compra', raise_exception=True)
def compra_detail(request, pk):
    compra = get_object_or_404(
        Compra.objects.filter(scope_proveedor_empresa(request.user)), pk=pk, estado=True
    )
    es_admin = request.user.is_superuser or request.user.groups.filter(name='Admin').exists()
    return render(request, 'compra_detail.html', {'compra': compra, 'es_admin': es_admin})

@login_required
@permission_required('inventario.change_compra', raise_exception=True)
@login_required
@permission_required('inventario.delete_compra', raise_exception=True)
def autorizar_compra(request, pk):
    es_admin = request.user.is_superuser or request.user.groups.filter(name='Admin').exists()
    if not es_admin:
        raise PermissionDenied('Solo el administrador puede autorizar compras.')

    compra = get_object_or_404(
        Compra.objects.filter(scope_proveedor_empresa(request.user)), pk=pk, estado=True
    )
    if compra.estado_compra != 'PENDIENTE':
        messages.error(request, 'Solo se pueden autorizar compras en estado PENDIENTE.')
        return redirect('compra_detail', pk=pk)

    if request.method == 'POST':
        form = AutorizarCompraForm(request.POST)
        if form.is_valid():
            numero_autorizacion = (form.cleaned_data.get('numero_autorizacion') or '').strip() or None
            compra.estado_compra = 'AUTORIZADA'
            compra.numero_autorizacion = numero_autorizacion
            compra.save()
            Auditoria.objects.create(
                tabla_afectada='compra',
                operacion='UPDATE',
                registro_id=compra.id,
                datos_anteriores={'estado_compra': 'PENDIENTE', 'numero_autorizacion': compra.numero_autorizacion or None},
                datos_nuevos={'estado_compra': 'AUTORIZADA', 'numero_autorizacion': numero_autorizacion},
                usuario_crea=request.user.id,
                descripcion=f'Compra {compra.codigo_compra} autorizada por {request.user.username} (N° {numero_autorizacion})'
            )
            messages.success(request, f'Compra {compra.codigo_compra} autorizada' + (f' con N° {numero_autorizacion}.' if numero_autorizacion else '.'))
            return redirect('compra_detail', pk=pk)
    else:
        form = AutorizarCompraForm()
    return render(request, 'compra_autorizar.html', {'compra': compra, 'form': form})

from usuario.models import Empleado 

def actualizar_presupuesto_inventario(empresa_id, monto_a_restar, usuario=None):
    
    ce = ConfiguracionEmpresa.objects.filter(
        empresa_id=empresa_id,
        configuracion__descripcion='PRESUPUESTO INVENTARIO',
        estado=True
    ).first()
    
    if not ce:
        return None

    try:
        actual = Decimal(ce.valor.replace(',', '.')) if ce.valor else Decimal(0)
        nuevo = actual - monto_a_restar
        ce.valor = str(nuevo)
        ce.usuario_actualiza = usuario.id if usuario else None
        ce.save()
        
        Auditoria.objects.create(
            tabla_afectada='configuracion_empresa',
            operacion='UPDATE',
            registro_id=ce.id,
            datos_anteriores={'valor': str(actual)},
            datos_nuevos={'valor': str(nuevo)},
            usuario_actualiza=usuario.id if usuario else None,
            descripcion=f'Actualización de presupuesto de inventario: se restó ${monto_a_restar}. Nuevo valor: ${nuevo}'
        )
        
        return nuevo
    except Exception:
        return None
    
@login_required
@permission_required('inventario.add_detallepagocompra', raise_exception=True)
def pagar_compra(request, pk):
    compra = get_object_or_404(
        Compra.objects.filter(scope_proveedor_empresa(request.user)), pk=pk, estado=True
    )
    if compra.estado_compra != 'RECIBIDA':
        messages.error(request, 'Solo se pueden pagar compras recibidas.')
        return redirect('compra_detail', pk=pk)

    try:
        empleado = request.user.empleado
        empresa_id = empleado.sucursal.empresa_id
    except (AttributeError, Empleado.DoesNotExist):
        empresa = Empresa.objects.filter(estado=True).first()
        if empresa:
            empresa_id = empresa.id
        else:
            messages.error(request, 'No se pudo determinar la empresa del usuario.')
            return redirect('compra_detail', pk=compra.pk)

    presupuesto = obtener_presupuesto_inventario(empresa_id)
    total_pagado = sum(p.monto for p in compra.pagos.filter(estado=True))
    pendiente = compra.total - total_pagado

    if request.method == 'POST':
        form = PagarCompraForm(request.POST)
        if form.is_valid():
            monto = form.cleaned_data['monto']
            if monto > pendiente:
                form.add_error('monto', f'El monto excede el saldo pendiente (${pendiente:.2f}).')
            elif monto > presupuesto:
                form.add_error('monto', f'Presupuesto insuficiente. Disponible: ${presupuesto:.2f}')
            else:
                with transaction.atomic():
                    pago = DetallePagoCompra.objects.create(
                        compra_id=compra,
                        forma_pago=form.cleaned_data['forma_pago'],
                        monto=monto,
                        descripcion=form.cleaned_data.get('descripcion', ''),
                        estado=True,
                        usuario_crea=request.user.id,
                        usuario_actualiza=request.user.id,
                        fecha_actualiza=timezone.now()
                    )

                    presupuesto_actualizado = actualizar_presupuesto_inventario(
                        empresa_id=empresa_id,
                        monto_a_restar=monto,
                        usuario=request.user
                    )
                    if presupuesto_actualizado is None:
                        messages.error(request, 'Error al actualizar el presupuesto de inventario.')
                        raise Exception('Error al actualizar presupuesto')

                    Auditoria.objects.create(
                        tabla_afectada='detalle_pago_compra',
                        operacion='CREATE',
                        registro_id=pago.id,
                        datos_nuevos={
                            'compra_id': compra.id,
                            'monto': str(monto),
                            'forma_pago': pago.forma_pago,
                        },
                        usuario_crea=request.user.id,
                        descripcion=f'Pago de ${monto} para compra {compra.codigo_compra}'
                    )

                    nuevo_total_pagado = total_pagado + monto
                    if nuevo_total_pagado >= compra.total:
                        if compra.estado_compra == 'RECIBIDA':
                            compra.estado_compra = 'COMPLETA'
                        else:
                            compra.estado_compra = 'PAGADA'
                        compra.save()
                        Auditoria.objects.create(
                            tabla_afectada='compra',
                            operacion='UPDATE',
                            registro_id=compra.id,
                            datos_anteriores={'estado_compra': 'AUTORIZADA'},
                            datos_nuevos={'estado_compra': compra.estado_compra},
                            usuario_crea=request.user.id,
                            descripcion=f'Compra {compra.codigo_compra} marcada como {compra.estado_compra}'
                        )
                    else:
                        messages.warning(request, f'Pago parcial registrado. Pendiente: ${compra.total - nuevo_total_pagado:.2f}')

                messages.success(request, f'Pago de ${monto:.2f} registrado correctamente.')
                return redirect('compra_detail', pk=compra.pk)
    else:
        form = PagarCompraForm()

    return render(request, 'compra_pagar.html', {
        'compra': compra,
        'form': form,
        'pendiente': pendiente,
        'presupuesto': presupuesto,
        'total_pagado': total_pagado,
    })
@login_required
@permission_required('inventario.add_bodegaproducto', raise_exception=True)
def recibir_compra(request, pk):
    compra = get_object_or_404(
        Compra.objects.filter(scope_proveedor_empresa(request.user)), pk=pk, estado=True
    )

    if compra.estado_compra not in ['AUTORIZADA', 'PAGADA']:
        messages.error(request, 'La compra debe estar autorizada para recibirse.')
        return redirect('compra_detail', pk=pk)

    empresa_id = None
    try:
        empleado = request.user.empleado
        if empleado and empleado.sucursal:
            empresa_id = empleado.sucursal.empresa_id
    except Exception:
        pass
    if not empresa_id:
        messages.error(request, 'No se pudo determinar la empresa del usuario. Contacte al administrador.')
        return redirect('compra_detail', pk=pk)
    bodegas = Bodega.objects.filter(
        sucursal__empresa_id=empresa_id,
        estado=True
    )

    if request.method == 'POST':
        errores = []
        distribucion = {}
        for detalle in compra.detalles.all():
            cantidad_comprada = Decimal(str(detalle.cantidad))
            precio_key = f'precio_{detalle.id}'
            precio_raw = request.POST.get(precio_key, '').strip()
            try:
                precio_final = Decimal(precio_raw)
            except Exception:
                precio_final = detalle.precio
            if precio_final <= 0:
                precio_final = detalle.precio
            asignado = Decimal(0)
            filas = {}
            idx = 0
            while True:
                bodega_key = f'bodega_{detalle.id}_{idx}'
                cantidad_key = f'cantidad_{detalle.id}_{idx}'
                if bodega_key not in request.POST:
                    break
                bodega_id = request.POST.get(bodega_key, '')
                cantidad_raw = request.POST.get(cantidad_key, '').strip()
                try:
                    cantidad = Decimal(cantidad_raw)
                except Exception:
                    cantidad = Decimal(0)
                if bodega_id and cantidad > 0:
                    filas[bodega_id] = filas.get(bodega_id, Decimal(0)) + cantidad
                    asignado += cantidad
                idx += 1
            if not filas:
                errores.append(
                    f'Debe asignar "{detalle.nombre_producto}" a al menos una bodega con cantidad mayor a 0.'
                )
            elif asignado != cantidad_comprada:
                errores.append(
                    f'"{detalle.nombre_producto}": la cantidad distribuida ({asignado}) '
                    f'no coincide con la comprada ({cantidad_comprada}).'
                )
            else:
                distribucion[detalle.id] = {'filas': filas, 'precio': precio_final}

        if errores:
            for e in errores:
                messages.error(request, e)
            return render(request, 'compra_recibir.html', {
                'compra': compra,
                'bodegas': bodegas,
            })

        with transaction.atomic():
            for detalle in compra.detalles.all():
                producto = get_object_or_404(Producto, id=detalle.producto_id)
                precio = distribucion[detalle.id]['precio']

                for bodega_id, cant in distribucion[detalle.id]['filas'].items():
                    bodega = get_object_or_404(Bodega, id=bodega_id, estado=True)

                    kardex = Kardex.objects.create(
                        bodega_codigo=bodega.id,
                        compra_codigo=compra.id,
                        producto_codigo=producto.id,
                        tipo_movimiento='E',
                        detalle=f'Compra {compra.codigo_compra}',
                        cantidad_entrada=cant,
                        costo_unitario_entrada=precio,
                        costo_total_entrada=cant * precio,
                        estado='REGISTRADA',
                        usuario_crea=request.user.id,
                        usuario_actualiza=request.user.id,
                    )

                    Auditoria.objects.create(
                        tabla_afectada='kardex',
                        operacion='CREATE',
                        registro_id=kardex.id,
                        datos_nuevos={
                            'bodega_codigo': bodega.id,
                            'compra_codigo': compra.id,
                            'producto_codigo': producto.id,
                            'tipo_movimiento': 'E',
                            'cantidad_entrada': str(cant),
                            'costo_unitario_entrada': str(precio),
                            'costo_total_entrada': str(cant * precio),
                        },
                        usuario_crea=request.user.id,
                        descripcion=f'Kardex entrada compra {compra.codigo_compra} - producto {detalle.nombre_producto}'
                    )

                    bp = BodegaProducto.objects.filter(bodega_id=bodega.id, producto=producto).first()
                    if bp:
                        viejo_stock = bp.stock
                        viejo_costo = bp.precio_compra
                        nuevo_stock = viejo_stock + cant
                        nuevo_costo = ((viejo_stock * viejo_costo) + (cant * precio)) / nuevo_stock

                        bp.stock = nuevo_stock
                        bp.precio_compra = nuevo_costo
                        bp.precio_venta_cliente = nuevo_costo * (1 + bp.porcentaje_cliente / 100)
                        bp.precio_venta_distribuidor = nuevo_costo * (1 + bp.porcentaje_distribuidor / 100)
                        bp.precio_venta_promocion = nuevo_costo * (1 + bp.porcentaje_promocion / 100)
                        bp.usuario_actualiza = request.user.id
                        bp.save()
                    else:
                        bp = BodegaProducto.objects.create(
                            bodega_id=bodega.id,
                            producto=producto,
                            stock=cant,
                            precio_compra=precio,
                            porcentaje_cliente=producto.porcentaje_cliente,
                            precio_venta_cliente=precio * (1 + producto.porcentaje_cliente / 100),
                            porcentaje_distribuidor=producto.porcentaje_distribuidor,
                            precio_venta_distribuidor=precio * (1 + producto.porcentaje_distribuidor / 100),
                            porcentaje_promocion=producto.porcentaje_promocion,
                            precio_venta_promocion=precio * (1 + producto.porcentaje_promocion / 100),
                            usuario_crea=request.user.id,
                            usuario_actualiza=request.user.id,
                        )

                cant_detalle = Decimal(str(detalle.cantidad))
                viejo_stock_prod = producto.stock
                viejo_costo_prod = producto.precio_compra
                nuevo_stock_prod = viejo_stock_prod + cant_detalle
                nuevo_costo_prod = ((viejo_stock_prod * viejo_costo_prod) + (cant_detalle * precio)) / nuevo_stock_prod

                producto.stock = nuevo_stock_prod
                producto.precio_compra = nuevo_costo_prod
                producto.precio_venta_cliente = nuevo_costo_prod * (1 + producto.porcentaje_cliente / 100)
                producto.precio_venta_distribuidor = nuevo_costo_prod * (1 + producto.porcentaje_distribuidor / 100)
                producto.precio_venta_promocion = nuevo_costo_prod * (1 + producto.porcentaje_promocion / 100)
                producto.usuario_actualiza = request.user.id
                producto.save()

                if detalle.precio != precio:
                    detalle.precio = precio
                    detalle.total = cant_detalle * precio
                    detalle.save()

            sub_total = Decimal(0)
            for d in compra.detalles.all():
                sub_total += d.total
            iva_amount = sub_total * (compra.base_imponible / Decimal(100))
            imp1_amount = sub_total * (compra.impuesto_1 / Decimal(100))
            imp2_amount = sub_total * (compra.impuesto_2 / Decimal(100))
            imp3_amount = sub_total * (compra.impuesto_3 / Decimal(100))
            compra.sub_total = sub_total
            compra.total = sub_total + iva_amount + imp1_amount + imp2_amount + imp3_amount

            estado_anterior = compra.estado_compra
            if compra.estado_compra == 'PAGADA':
                compra.estado_compra = 'COMPLETA'
            else:
                compra.estado_compra = 'RECIBIDA'
            compra.save()

            Auditoria.objects.create(
                tabla_afectada='compra',
                operacion='UPDATE',
                registro_id=compra.id,
                datos_anteriores={'estado_compra': estado_anterior},
                datos_nuevos={'estado_compra': compra.estado_compra, 'total': str(compra.total)},
                usuario_crea=request.user.id,
                descripcion=f'Compra {compra.codigo_compra} recibida'
            )

        messages.success(request, f'Compra {compra.codigo_compra} recibida correctamente.')
        return redirect('compra_detail', pk=compra.pk)

    return render(request, 'compra_recibir.html', {
        'compra': compra,
        'bodegas': bodegas,
    })
@login_required
def proveedores_por_empresa_json(request):
    if not _es_empleado_o_superuser(request):
        return JsonResponse({'error': 'No autorizado'}, status=403)
    empresa_id = request.GET.get('empresa_id')
    if not empresa_id:
        return JsonResponse({'error': 'ID de empresa no proporcionado'}, status=400)
    try:
        empresa_id = int(empresa_id)
    except ValueError:
        return JsonResponse({'error': 'ID inválido'}, status=400)

    proveedores = Proveedor.objects.filter(empresa_id=empresa_id, estado=True).order_by('username')
    data = [{'id': p.id, 'nombre': p.get_full_name() or p.username} for p in proveedores]
    return JsonResponse(data, safe=False)


@login_required
@permission_required('inventario.change_producto', raise_exception=True)
def bodega_asignacion_actualizar_porcentajes(request, pk):
    asignacion = get_object_or_404(BodegaProducto, pk=pk, estado=True)
    producto = asignacion.producto

    if not request.user.is_superuser:
        from teseracto.scope import get_empresa_id
        eid = get_empresa_id(request.user)
        if eid is None or producto.empresa_id != eid:
            raise PermissionDenied('No tienes acceso a esta asignacion.')
    
    porcentaje_cliente = producto.porcentaje_cliente
    porcentaje_distribuidor = producto.porcentaje_distribuidor
    porcentaje_promocion = producto.porcentaje_promocion

    precio_compra = asignacion.precio_compra
    asignacion.porcentaje_cliente = porcentaje_cliente
    asignacion.porcentaje_distribuidor = porcentaje_distribuidor
    asignacion.porcentaje_promocion = porcentaje_promocion
    asignacion.precio_venta_cliente = precio_compra * (1 + porcentaje_cliente / 100)
    asignacion.precio_venta_distribuidor = precio_compra * (1 + porcentaje_distribuidor / 100)
    asignacion.precio_venta_promocion = precio_compra * (1 + porcentaje_promocion / 100)
    asignacion.save(update_fields=[
        'porcentaje_cliente', 'porcentaje_distribuidor', 'porcentaje_promocion',
        'precio_venta_cliente', 'precio_venta_distribuidor', 'precio_venta_promocion'
    ])

    return JsonResponse({
        'success': True,
        'porcentaje_cliente': float(asignacion.porcentaje_cliente),
        'precio_venta_cliente': float(asignacion.precio_venta_cliente),
        'porcentaje_distribuidor': float(asignacion.porcentaje_distribuidor),
        'precio_venta_distribuidor': float(asignacion.precio_venta_distribuidor),
        'porcentaje_promocion': float(asignacion.porcentaje_promocion),
        'precio_venta_promocion': float(asignacion.precio_venta_promocion),
    })
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required, permission_required
from django.contrib.auth import login, logout
from django.contrib import messages
from .forms import LoginForm,EmpleadoForm
from django.db import DatabaseError
from django.http import JsonResponse
from .models import Empleado, Persona
from auditoria.models import Auditoria
from django.contrib.auth.hashers import make_password
import random
import string
import re


def login_view(request):
    
    if request.method == 'POST':
        form = LoginForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            
            if not form.cleaned_data.get('remember_me'):
                request.session.set_expiry(0)
            else:
                request.session.set_expiry(1209600)  # 2 semanas
            
            nombre = user.get_full_name() or user.username
            
            if hasattr(user, 'empleado'):
                messages.success(request, f'¡Bienvenido empleado {nombre}!')
                return redirect('dashboard')
            elif hasattr(user, 'cliente'):
                messages.success(request, f'¡Bienvenido cliente {nombre}!')
                return redirect('cliente_home')
            else:
                messages.success(request, f'¡Bienvenido {nombre}!')
                return redirect('dashboard')
        else:
            messages.error(request, 'Usuario/email o contraseña incorrectos.')
    else:
        form = LoginForm()
    
    return render(request, 'login.html', {'form': form})


def logout_view(request):
    logout(request)
    messages.info(request, 'Sesión cerrada correctamente.')
    return redirect('login')


def generar_username(nombre, apellido):
    base = f"{nombre.lower()}.{apellido.lower()}"
    base = re.sub(r'[^a-z0-9.]', '', base)
    username = base
    contador = 1
    while Persona.objects.filter(username=username).exists():
        username = f"{base}{contador}"
        contador += 1
    return username

def generar_password(longitud=10):
    caracteres = string.ascii_letters + string.digits
    return ''.join(random.choice(caracteres) for _ in range(longitud))

@login_required
@permission_required('usuario.view_empleado', raise_exception=True)
def empleado_list(request):
    try:
        empleados = Empleado.objects.select_related('sucursal').exclude(id=request.user.id).all()
        return render(request, 'empleado_list.html', {'empleados': empleados})
    except DatabaseError:
        messages.error(request, 'Error al cargar los empleados.')
        return render(request, 'empleado_list.html', {'empleados': []})

@login_required
@permission_required('usuario.add_empleado', raise_exception=True)
def empleado_create(request):
    if request.method == 'POST':
        form = EmpleadoForm(request.POST)
        if form.is_valid():
            empleado = form.save(commit=False)
            
            nombre = form.cleaned_data['first_name']
            apellido = form.cleaned_data['last_name']
            empleado.username = generar_username(nombre, apellido)
            
            raw_password = generar_password()
            print(raw_password)
            empleado.password = make_password(raw_password)
            
            empleado.is_active = True
            empleado.usuario_crea = request.user.id
            empleado.save()
            
            datos_nuevos = {
                'first_name': empleado.first_name,
                'last_name': empleado.last_name,
                'username': empleado.username,
                'telefono': empleado.telefono,
                'email': empleado.email,
                'direccion': empleado.direccion,
                'sucursal_id': empleado.sucursal_id,
                'cargo': empleado.cargo,
                'fecha_ingreso': str(empleado.fecha_ingreso) if empleado.fecha_ingreso else None,
                'estado': empleado.estado,
            }
            Auditoria.objects.create(
                tabla_afectada='empleado',
                operacion='CREATE',
                registro_id=empleado.id,
                datos_anteriores=None,
                datos_nuevos=datos_nuevos,
                usuario_crea=request.user.id,
                descripcion=f'Creación de empleado "{empleado.get_full_name()}" por {request.user.username}'
            )
            return redirect('empleado_list')
    else:
        form = EmpleadoForm()
    
    return render(request, 'empleado_form.html', {'form': form, 'title': 'Crear Empleado'})

@login_required
@permission_required('usuario.change_empleado', raise_exception=True)
def empleado_edit(request, pk):
    empleado = get_object_or_404(Empleado, pk=pk)
    old_data = {
        'first_name': empleado.first_name,
        'last_name': empleado.last_name,
        'telefono': empleado.telefono,
        'email': empleado.email,
        'direccion': empleado.direccion,
        'sucursal_id': empleado.sucursal_id,
        'cargo': empleado.cargo,
        'fecha_ingreso': str(empleado.fecha_ingreso) if empleado.fecha_ingreso else None,
        'estado': empleado.estado,
    }

    if request.method == 'POST':
        form = EmpleadoForm(request.POST, instance=empleado)
        if form.is_valid():
            empleado = form.save(commit=False)
            empleado.usuario_actualiza = request.user.id
            empleado.save()

            new_data = {
                'first_name': empleado.first_name,
                'last_name': empleado.last_name,
                'telefono': empleado.telefono,
                'email': empleado.email,
                'direccion': empleado.direccion,
                'sucursal_id': empleado.sucursal_id,
                'cargo': empleado.cargo,
                'fecha_ingreso': str(empleado.fecha_ingreso) if empleado.fecha_ingreso else None,
                'estado': empleado.estado,
            }

            Auditoria.objects.create(
                tabla_afectada='empleado',
                operacion='UPDATE',
                registro_id=empleado.id,
                datos_anteriores=old_data,
                datos_nuevos=new_data,
                usuario_actualiza=request.user.id,
                descripcion=f'Edición de empleado "{empleado.get_full_name()}" por {request.user.username}'
            )
            messages.success(request, 'Empleado actualizado correctamente.')
            return redirect('empleado_list')
    else:
        form = EmpleadoForm(instance=empleado)

    return render(request, 'empleado_form.html', {'form': form, 'title': 'Editar Empleado'})

@login_required
@permission_required('usuario.change_empleado', raise_exception=True)
def empleado_toggle_estado(request, pk):
    empleado = get_object_or_404(Empleado, pk=pk)
    old_estado = empleado.estado
    nuevo_estado = not old_estado
    empleado.estado = nuevo_estado
    empleado.usuario_actualiza = request.user.id
    empleado.save()

    datos_anteriores = {'estado': old_estado}
    datos_nuevos = {'estado': nuevo_estado}
    descripcion = f'Cambio de estado de empleado "{empleado.get_full_name()}" de {"activo" if old_estado else "inactivo"} a {"activo" if nuevo_estado else "inactivo"} por {request.user.username}'

    Auditoria.objects.create(
        tabla_afectada='empleado',
        operacion='UPDATE',
        registro_id=empleado.id,
        datos_anteriores=datos_anteriores,
        datos_nuevos=datos_nuevos,
        usuario_actualiza=request.user.id,
        descripcion=descripcion
    )

    if request.headers.get('X-Requested-With') == 'XMLHttpRequest' or request.method == 'POST':
        return JsonResponse({'success': True, 'estado': nuevo_estado})

    return redirect('empleado_list')
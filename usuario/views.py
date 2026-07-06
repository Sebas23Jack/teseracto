from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required, permission_required
from django.contrib.auth import login, logout
from django.contrib import messages
from .forms import LoginForm,EmpleadoForm
from django.db import DatabaseError
from django.http import JsonResponse
from .models import Empleado
from auditoria.models import Auditoria
from .forms import EmpleadoForm, generar_password
from .utils import enviar_credenciales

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

@login_required
@permission_required('usuario.view_empleado', raise_exception=True)
def empleado_list(request):
    try:
        empleados = Empleado.objects.select_related('sucursal', 'localidad').all()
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
            username = f"{empleado.first_name.lower()}.{empleado.last_name.lower()}"
            empleado.username = username
            
            raw_password = generar_password()
            empleado.set_password(raw_password)
            
            empleado.usuario_crea = request.user.id
            empleado.usuario_actualiza = request.user.id
            empleado.save()
            
            email_enviado, mensaje = enviar_credenciales(
                email=empleado.email,
                nombre_completo=empleado.get_full_name(),
                username=empleado.username,
                password=raw_password
            )
            
            datos_nuevos = {
                'first_name': empleado.first_name,
                'last_name': empleado.last_name,
                'cedula': empleado.cedula,
                'email': empleado.email,
                'telefono': empleado.telefono,
                'sucursal_id': empleado.sucursal_id,
                'localidad_id': empleado.localidad_id,
                'fecha_ingreso': str(empleado.fecha_ingreso) if empleado.fecha_ingreso else None,
                'estado': empleado.estado,
                'username': empleado.username,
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
            
            messages.success(request, f'Empleado "{empleado.get_full_name()}" creado exitosamente.')
            
            if email_enviado:
                messages.success(request, f'Credenciales enviadas al correo: {empleado.email}')
            else:
                messages.warning(request, f' No se pudo enviar el correo: {mensaje}')
                messages.info(request, f' Usuario: {empleado.username} | Contraseña: {raw_password}')
            
            messages.warning(request, 'Recomendamos cambiar la contraseña en el primer inicio de sesión.')
            
            return redirect('empleado_list')
    else:
        form = EmpleadoForm()
    
    return render(request, 'empleado_form.html', {
        'form': form,
        'title': 'Crear Empleado',
        'editing': False
    })

@login_required
@permission_required('usuario.change_empleado', raise_exception=True)
def empleado_edit(request, pk):
    empleado = get_object_or_404(Empleado, pk=pk)
    
    old_data = {
        'first_name': empleado.first_name,
        'last_name': empleado.last_name,
        'cedula': empleado.cedula,
        'email': empleado.email,
        'telefono': empleado.telefono,
        'sucursal_id': empleado.sucursal_id,
        'localidad_id': empleado.localidad_id,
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
                'cedula': empleado.cedula,
                'email': empleado.email,
                'telefono': empleado.telefono,
                'sucursal_id': empleado.sucursal_id,
                'localidad_id': empleado.localidad_id,
                'fecha_ingreso': str(empleado.fecha_ingreso) if empleado.fecha_ingreso else None,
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
            messages.success(request, f'Empleado "{empleado.get_full_name()}" actualizado correctamente.')
            return redirect('empleado_list')
    else:
        form = EmpleadoForm(instance=empleado)
    
    return render(request, 'empleado_form.html', {
        'form': form,
        'title': 'Editar Empleado',
        'editing': True
    })

@login_required
@permission_required('usuario.change_empleado', raise_exception=True)
def empleado_toggle_estado(request, pk):
    empleado = get_object_or_404(Empleado, pk=pk)
    old_estado = empleado.estado
    nuevo_estado = not old_estado
    empleado.estado = nuevo_estado
    empleado.usuario_actualiza = request.user.id
    empleado.save()
    
    Auditoria.objects.create(
        tabla_afectada='empleado',
        operacion='UPDATE',
        registro_id=empleado.id,
        datos_anteriores={'estado': old_estado},
        datos_nuevos={'estado': nuevo_estado},
        usuario_actualiza=request.user.id,
        descripcion=f'Cambio de estado de empleado "{empleado.get_full_name()}" de {"activo" if old_estado else "inactivo"} a {"activo" if nuevo_estado else "inactivo"} por {request.user.username}'
    )
    
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({'success': True, 'estado': nuevo_estado})
    
    messages.success(request, f' Empleado {"activado" if nuevo_estado else "desactivado"} correctamente.')
    return redirect('empleado_list')

@login_required
@permission_required('usuario.change_empleado', raise_exception=True)
def empleado_reenviar_credenciales(request, pk):
    empleado = get_object_or_404(Empleado, pk=pk)
    
    if not empleado.email:
        messages.error(request, 'El empleado no tiene un correo electrónico registrado.')
        return redirect('empleado_list')
    
    new_password = generar_password()
    empleado.set_password(new_password)
    empleado.usuario_actualiza = request.user.id
    empleado.save()
    
    email_enviado, mensaje = enviar_credenciales(
        email=empleado.email,
        nombre_completo=empleado.get_full_name(),
        username=empleado.username,
        password=new_password
    )
    
    if email_enviado:
        messages.success(request, f'Nuevas credenciales enviadas al correo: {empleado.email}')
    else:
        messages.error(request, f' Error al enviar correo: {mensaje}')
        messages.info(request, f' Usuario: {empleado.username} |  Nueva contraseña: {new_password}')
    
    return redirect('empleado_list')

from django.contrib.auth.models import Group, Permission
from .forms import GrupoForm
from auditoria.models import Auditoria

@login_required
@permission_required('auth.view_group', raise_exception=True)
def grupo_list(request):
    try:
        grupos = Group.objects.all().order_by('name')
        return render(request, 'grupo_list.html', {'grupos': grupos})
    except DatabaseError:
        messages.error(request, 'Error al cargar los grupos.')
        return render(request, 'grupo_list.html', {'grupos': []})

@login_required
@permission_required('auth.add_group', raise_exception=True)
def grupo_create(request):
    if request.method == 'POST':
        form = GrupoForm(request.POST)
        if form.is_valid():
            grupo = form.save()  # El método save ya asigna los permisos
            
            # Auditoría
            Auditoria.objects.create(
                tabla_afectada='auth_group',
                operacion='CREATE',
                registro_id=grupo.id,
                datos_nuevos={
                    'name': grupo.name,
                    'permissions': list(grupo.permissions.values_list('codename', flat=True))
                },
                usuario_crea=request.user.id,
                descripcion=f'Creación de grupo "{grupo.name}" por {request.user.username}'
            )
            
            messages.success(request, f' Grupo "{grupo.name}" creado exitosamente.')
            return redirect('grupo_list')
    else:
        form = GrupoForm()
    
    all_permissions = list(Permission.objects.all().values('id', 'name', 'codename'))
    current_permission_ids = []  # Para creación, no hay permisos asignados
    
    return render(request, 'grupo_form.html', {
        'form': form,
        'title': 'Crear Grupo',
        'editing': False,
        'all_permissions': all_permissions,
        'current_permission_ids': current_permission_ids,
    })

@login_required
@permission_required('auth.change_group', raise_exception=True)
def grupo_edit(request, pk):
    grupo = get_object_or_404(Group, pk=pk)
    
    old_data = {
        'name': grupo.name,
        'permissions': list(grupo.permissions.values_list('codename', flat=True))
    }
    
    if request.method == 'POST':
        form = GrupoForm(request.POST, instance=grupo)
        if form.is_valid():
            grupo = form.save()
            
            new_data = {
                'name': grupo.name,
                'permissions': list(grupo.permissions.values_list('codename', flat=True))
            }
            Auditoria.objects.create(
                tabla_afectada='auth_group',
                operacion='UPDATE',
                registro_id=grupo.id,
                datos_anteriores=old_data,
                datos_nuevos=new_data,
                usuario_actualiza=request.user.id,
                descripcion=f'Edición de grupo "{grupo.name}" por {request.user.username}'
            )
            
            messages.success(request, f'✅ Grupo "{grupo.name}" actualizado correctamente.')
            return redirect('grupo_list')
    else:
        form = GrupoForm(instance=grupo)

    all_permissions = list(Permission.objects.all().values('id', 'name', 'codename'))
    current_permission_ids = list(grupo.permissions.values_list('id', flat=True))
    return render(request, 'grupo_form.html', {
        'form': form,
        'title': 'Editar Grupo',
        'editing': True,
        'all_permissions': all_permissions,
        'current_permission_ids': current_permission_ids,
    })

# API para obtener permisos (opcional, pero la incluimos)
@login_required
@permission_required('auth.view_group', raise_exception=True)
def get_all_permissions(request):
    permissions = Permission.objects.select_related('content_type').order_by(
        'content_type__app_label', 'content_type__model', 'codename'
    )
    data = []
    for perm in permissions:
        data.append({
            'id': perm.id,
            'name': perm.name,
            'codename': perm.codename,
            'app_label': perm.content_type.app_label,
            'model': perm.content_type.model,
        })
    return JsonResponse({'success': True, 'permissions': data})

from .forms import AsignarRolesForm

@login_required
@permission_required('usuario.change_empleado', raise_exception=True)
def empleado_asignar_roles(request, pk):
    empleado = get_object_or_404(Empleado, pk=pk)
    
    current_groups = empleado.groups.all()
    current_group_ids = list(current_groups.values_list('id', flat=True))
    
    if request.method == 'POST':
        form = AsignarRolesForm(request.POST)
        if form.is_valid():
            group_ids = form.cleaned_data.get('groups_selected', '')
            if group_ids:
                ids = [int(x) for x in group_ids.split(',') if x.isdigit()]
                groups = Group.objects.filter(id__in=ids)
                empleado.groups.set(groups)
            else:
                empleado.groups.clear()
            
            Auditoria.objects.create(
                tabla_afectada='empleado_groups',
                operacion='UPDATE',
                registro_id=empleado.id,
                datos_anteriores={'groups': current_group_ids},
                datos_nuevos={'groups': list(empleado.groups.values_list('id', flat=True))},
                usuario_actualiza=request.user.id,
                descripcion=f'Asignación de roles a empleado "{empleado.get_full_name()}" por {request.user.username}'
            )
            
            messages.success(request, f' Roles asignados correctamente a "{empleado.get_full_name()}".')
            return redirect('empleado_list')
    else:
        form = AsignarRolesForm(initial={'groups_selected': ','.join(map(str, current_group_ids))})
    
    all_groups = list(Group.objects.all().order_by('name').values('id', 'name'))
    
    return render(request, 'empleado_asignar_roles.html', {
        'form': form,
        'empleado': empleado,
        'all_groups': all_groups,
        'current_group_ids': current_group_ids,
        'title': f'Asignar roles a {empleado.get_full_name()}'
    })

from .forms import AsignarCajaForm

@login_required
@permission_required('usuario.change_empleado', raise_exception=True)
def empleado_asignar_caja(request, pk):
    empleado = get_object_or_404(Empleado, pk=pk)
    
    if not empleado.sucursal:
        messages.error(request, ' El empleado no tiene una sucursal asignada. No se le puede asignar caja.')
        return redirect('empleado_list')
    
    if not empleado.groups.filter(name='Vendedor').exists():
        messages.error(request, ' Este empleado no pertenece al rol "Vendedor". No se le puede asignar caja.')
        return redirect('empleado_list')
    
    if request.method == 'POST':
        form = AsignarCajaForm(request.POST, empleado=empleado)
        if form.is_valid():
            caja = form.cleaned_data['caja']
            
            caja_anterior = empleado.caja_set.first()
            if caja_anterior and caja_anterior != caja:
                caja_anterior.empleado = None
                caja_anterior.save()

            caja.empleado = empleado
            caja.save()
            
            Auditoria.objects.create(
                tabla_afectada='empleado_caja',
                operacion='UPDATE',
                registro_id=empleado.id,
                datos_nuevos={'caja_id': caja.id, 'empleado_id': empleado.id},
                usuario_actualiza=request.user.id,
                descripcion=f'Asignación de caja "{caja.nombre}" a empleado "{empleado.get_full_name()}" por {request.user.username}'
            )
            
            messages.success(request, f' Caja "{caja.nombre}" asignada correctamente a "{empleado.get_full_name()}".')
            return redirect('empleado_list')
    else:
        form = AsignarCajaForm(empleado=empleado)
    
    caja_actual = empleado.caja_set.first()
    
    return render(request, 'empleado_asignar_caja.html', {
        'form': form,
        'empleado': empleado,
        'caja_actual': caja_actual,
        'title': f'Asignar caja a {empleado.get_full_name()}'
    })
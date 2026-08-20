from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required, permission_required
from django.contrib.auth import login, logout
from django.contrib import messages
from .forms import LoginForm, EmpleadoForm, ClienteForm, ProveedorForm, generar_password
from django.db import DatabaseError
from .utils import enviar_credenciales, enviar_nueva_contrasena
from django.http import JsonResponse
from decimal import Decimal

def login_view(request):
    if request.method == 'POST':
        form = LoginForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)

            from teseracto.jwt_auth import crear_token, JWT_SESSION_KEY
            request.session[JWT_SESSION_KEY] = crear_token(user.id)
            
            if not form.cleaned_data.get('remember_me'):
                request.session.set_expiry(0)
            else:
                request.session.set_expiry(1209600)
            
            nombre = user.get_full_name() or user.username
            
            if user.password_changed is None:
                messages.warning(request, 'Es la primera vez que inicia sesión. Por favor, cambia tu contraseña.')
                return redirect('cambiar_clave')
            
            from datetime import timedelta
            from django.utils import timezone
            dias_desde_cambio = (timezone.now() - user.password_changed).days
            if dias_desde_cambio >= 60:
                messages.warning(request, 'Han pasado más de 2 meses desde tu último cambio de contraseña. Por favor, actualízala.')
                return redirect('cambiar_clave')
            
            try:
                es_empleado = user.empleado is not None
            except Exception:
                es_empleado = False
            if es_empleado:
                if user.groups.filter(name='Admin').exists() or user.is_superuser:
                    messages.success(request, f'Bienvenido administrador {nombre}!')
                    return redirect('dashboard_admin')
                elif user.groups.filter(name__icontains='compra').exists():
                    messages.success(request, f'Bienvenido {nombre}!')
                    return redirect('compras_dashboard')
                else:
                    messages.success(request, f'Bienvenido {nombre}!')
                    return redirect('employee_dashboard')
            elif hasattr(user, 'cliente'):
                messages.success(request, f'Bienvenido cliente {nombre}!')
                return redirect('cliente_home')
            else:
                messages.success(request, f'Bienvenido {nombre}!')
                return redirect('dashboard_admin')
        else:
            messages.error(request, 'Usuario/email o contraseña incorrectos.')
    else:
        form = LoginForm()
    
    return render(request, 'login.html', {'form': form})


def logout_view(request):
    logout(request)
    messages.info(request, 'Sesión cerrada correctamente.')
    return redirect('login')
from .models import Empleado, Persona


def recuperar_contrasena_view(request):
    if request.method == 'POST':
        from django.utils import timezone
        valor = request.POST.get('email', '').strip()
        persona = None
        if valor:
            persona = (
                Persona.objects.filter(email__iexact=valor).first()
                or Persona.objects.filter(username__iexact=valor).first()
            )
        if persona is not None:
            nueva_password = generar_password()
            persona.set_password(nueva_password)
            persona.password_changed = timezone.now()
            persona.save()
            enviado, _mensaje = enviar_nueva_contrasena(
                email=persona.email or valor,
                nombre_completo=persona.get_full_name() or persona.username,
                username=persona.username,
                password=nueva_password,
            )
            if enviado:
                messages.success(request, 'Se ha enviado una nueva contraseña a tu correo electrónico.')
            else:
                messages.error(request, 'No se pudo enviar el correo. Inténtalo de nuevo más tarde.')
        else:
            messages.info(request, 'Si el correo está registrado, recibirás una nueva contraseña.')
        return redirect('login')
    return render(request, 'recuperar_contrasena.html')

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
            empleado.first_name = empleado.first_name.strip().upper() # CREADA X
            empleado.last_name = empleado.last_name.strip().upper() # CREADA X
            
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
            empleado.first_name = empleado.first_name.strip().upper() # CREADA X
            empleado.last_name = empleado.last_name.strip().upper() # CREADA X
            username = f"{empleado.first_name.lower()}.{empleado.last_name.lower()}" # CREADA X
            empleado.username = username # CREADA X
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
            grupo.name = grupo.name.strip().upper() # CREADA X
            grupo = form.save()          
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
    current_permission_ids = []
    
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
            grupo.name = grupo.name.strip().upper() # CREADA X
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

            if caja.sucursal_codigo is None and empleado.sucursal_id:
                caja.sucursal_codigo = empleado.sucursal_id

            caja.empleado = empleado
            caja.save()
            
            Auditoria.objects.create(
                tabla_afectada='empleado_caja',
                operacion='UPDATE',
                registro_id=empleado.id,
                datos_nuevos={'caja_id': caja.id, 'empleado_id': empleado.id, 'sucursal_codigo': caja.sucursal_codigo},
                usuario_actualiza=request.user.id,
                descripcion=f'Asignación de caja "{caja.nombre}" a empleado "{empleado.get_full_name()}" por {request.user.username}'
            )
            
            messages.success(request, f' Caja "{caja.nombre}" asignada correctamente a "{empleado.get_full_name()}".')
            return redirect('empleado_list')
    else:
        form = AsignarCajaForm(empleado=empleado)
    
    caja_actual = empleado.caja_set.first()
    hay_cajas = form.fields['caja'].queryset.exists()
    
    return render(request, 'empleado_asignar_caja.html', {
        'form': form,
        'empleado': empleado,
        'caja_actual': caja_actual,
        'hay_cajas': hay_cajas,
        'title': f'Asignar caja a {empleado.get_full_name()}'
    })

from empresa.models import Sucursal
@login_required
@permission_required('empresa.view_sucursal', raise_exception=True)
def sucursales_por_empresa(request):
    empresa_id = request.GET.get('empresa_id')
    if empresa_id:
        sucursales = Sucursal.objects.filter(empresa_id=empresa_id, estado=True).values('id', 'nombre')
        return JsonResponse(list(sucursales), safe=False)
    return JsonResponse([], safe=False)


from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.forms import PasswordChangeForm

@login_required
def cambiar_clave(request):
    if request.method == 'POST':
        form = PasswordChangeForm(request.user, request.POST)
        if form.is_valid():
            user = form.save()
            from django.utils import timezone
            user.password_changed = timezone.now()
            user.save(update_fields=['password_changed'])
            update_session_auth_hash(request, user)
            messages.success(request, 'Contraseña actualizada correctamente.')
            return redirect('dashboard')
        else:
            messages.error(request, 'Por favor, corrige los errores indicados.')
    else:
        form = PasswordChangeForm(request.user)
    return render(request, 'cambiar_clave.html', {'form': form})


@login_required
def editar_perfil(request):
    persona = request.user
    empleado = None
    try:
        empleado = persona.empleado
    except Exception:
        pass
    if request.method == 'POST':
        first_name = request.POST.get('first_name', '').strip().upper()
        last_name = request.POST.get('last_name', '').strip().upper()
        email = request.POST.get('email', '').strip()
        telefono = request.POST.get('telefono', '').strip()
        direccion = request.POST.get('direccion', '').strip()

        old_first_name = persona.first_name
        old_last_name = persona.last_name

        if not first_name:
            messages.error(request, 'El nombre es obligatorio.')
        elif not last_name:
            messages.error(request, 'El apellido es obligatorio.')
        else:
            persona.first_name = first_name
            persona.last_name = last_name
            persona.email = email
            persona.telefono = telefono
            persona.direccion = direccion
            persona.usuario_actualiza = persona.id
            persona.save()
            Auditoria.objects.create(
                tabla_afectada='persona',
                operacion='UPDATE',
                registro_id=persona.id,
                datos_anteriores={'first_name': old_first_name, 'last_name': old_last_name},
                datos_nuevos={'first_name': first_name, 'last_name': last_name},
                usuario_actualiza=persona.id,
                descripcion=f'Perfil actualizado por {persona.username}'
            )

            if empleado:
                try:
                    empleado.porcentaje_cliente = Decimal(request.POST.get('porcentaje_cliente', '0'))
                    empleado.porcentaje_distribuidor = Decimal(request.POST.get('porcentaje_distribuidor', '0'))
                    empleado.porcentaje_oferta = Decimal(request.POST.get('porcentaje_oferta', '0'))
                except Exception:
                    messages.error(request, 'Los porcentajes deben ser números válidos.')
                else:
                    if min(empleado.porcentaje_cliente, empleado.porcentaje_distribuidor, empleado.porcentaje_oferta) < 0:
                        messages.error(request, 'Los porcentajes no pueden ser negativos.')
                    else:
                        empleado.save(
                            update_fields=['porcentaje_cliente', 'porcentaje_distribuidor', 'porcentaje_oferta']
                        )

            messages.success(request, 'Perfil actualizado correctamente.')
            return redirect('editar_perfil')
    return render(request, 'editar_perfil.html', {'persona': persona, 'empleado': empleado})

from .models import Cliente, Proveedor

# ---------- Cliente CRUD ----------

@login_required
@permission_required('usuario.view_cliente', raise_exception=True)
def cliente_list(request):
    try:
        clientes = Cliente.objects.select_related('localidad').all().order_by('first_name')
    except Exception:
        clientes = []
        messages.error(request, 'Error al cargar los clientes.')
    return render(request, 'cliente_list.html', {'clientes': clientes})

@login_required
@permission_required('usuario.add_cliente', raise_exception=True)
def cliente_create(request):
    if request.method == 'POST':
        form = ClienteForm(request.POST)
        if form.is_valid():
            cliente = form.save(commit=False)
            cliente.first_name = cliente.first_name.strip().upper() # CREADA X
            cliente.last_name = cliente.last_name.strip().upper() # CREADA X
            raw_username = form.cleaned_data.get('cedula') or form.cleaned_data.get('email', '')
            if not raw_username or Cliente.objects.filter(username=raw_username).exclude(pk=cliente.pk).exists():
                raw_username = f'cli_{generar_password()[:12]}'
            cliente.username = raw_username
            raw_password = generar_password()
            cliente.set_password(raw_password)
            cliente.usuario_crea = request.user.id
            cliente.save()
            Auditoria.objects.create(
                tabla_afectada='cliente',
                operacion='CREATE',
                registro_id=cliente.id,
                datos_nuevos={'first_name': cliente.first_name, 'last_name': cliente.last_name, 'cedula': cliente.cedula},
                usuario_crea=request.user.id,
                descripcion=f'Creación de cliente "{cliente.get_full_name()}" por {request.user.username}'
            )
            messages.success(request, f'Cliente "{cliente.get_full_name()}" creado exitosamente.')
            return redirect('cliente_list')
    else:
        form = ClienteForm()
    return render(request, 'cliente_form.html', {'form': form, 'title': 'Crear Cliente', 'editing': False})

@login_required
@permission_required('usuario.change_cliente', raise_exception=True)
def cliente_edit(request, pk):
    cliente = get_object_or_404(Cliente, pk=pk)
    if request.method == 'POST':
        form = ClienteForm(request.POST, instance=cliente)
        if form.is_valid():
            cliente = form.save(commit=False)
            cliente.first_name = cliente.first_name.strip().upper() # CREADA X
            cliente.last_name = cliente.last_name.strip().upper() # CREADA X
            cliente.usuario_actualiza = request.user.id
            cliente.save()
            Auditoria.objects.create(
                tabla_afectada='cliente',
                operacion='UPDATE',
                registro_id=cliente.id,
                datos_anteriores=None,
                datos_nuevos={'first_name': cliente.first_name, 'last_name': cliente.last_name, 'cedula': cliente.cedula},
                usuario_actualiza=request.user.id,
                descripcion=f'Edición de cliente "{cliente.get_full_name()}" por {request.user.username}'
            )
            messages.success(request, f'Cliente "{cliente.get_full_name()}" actualizado correctamente.')
            return redirect('cliente_list')
    else:
        form = ClienteForm(instance=cliente)
    return render(request, 'cliente_form.html', {'form': form, 'title': 'Editar Cliente', 'editing': True})

@login_required
@permission_required('usuario.change_cliente', raise_exception=True)
def cliente_toggle_estado(request, pk):
    cliente = get_object_or_404(Cliente, pk=pk)
    cliente.estado = not cliente.estado
    cliente.usuario_actualiza = request.user.id
    cliente.save()
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({'success': True, 'estado': cliente.estado})
    messages.success(request, f'Cliente {"activado" if cliente.estado else "desactivado"} correctamente.')
    return redirect('cliente_list')


# ---------- Proveedor CRUD ----------

@login_required
@permission_required('usuario.view_proveedor', raise_exception=True)
def proveedor_list(request):
    try:
        proveedores = Proveedor.objects.select_related('localidad', 'empresa').all().order_by('first_name')
    except Exception:
        proveedores = []
        messages.error(request, 'Error al cargar los proveedores.')
    return render(request, 'proveedor_list.html', {'proveedores': proveedores})

@login_required
@permission_required('usuario.add_proveedor', raise_exception=True)
def proveedor_create(request):
    empresa_id = None
    try:
        if hasattr(request.user, 'empleado') and request.user.empleado and request.user.empleado.sucursal:
            empresa_id = request.user.empleado.sucursal.empresa_id
    except Exception:
        pass

    if request.method == 'POST':
        form = ProveedorForm(request.POST)
        if form.is_valid():
            proveedor = form.save(commit=False)
            proveedor.first_name = proveedor.first_name.strip().upper() # CREADA X
            proveedor.username = form.cleaned_data.get('cedula') or f'prov_{generar_password()[:8]}'
            raw_password = generar_password()
            proveedor.set_password(raw_password)
            if empresa_id:
                proveedor.empresa_id = empresa_id
            else:
                from empresa.models import Empresa
                primera = Empresa.objects.first()
                if primera:
                    proveedor.empresa_id = primera.id
            proveedor.usuario_crea = request.user.id
            proveedor.save()
            Auditoria.objects.create(
                tabla_afectada='proveedor',
                operacion='CREATE',
                registro_id=proveedor.id,
                datos_nuevos={'first_name': proveedor.first_name, 'last_name': proveedor.last_name, 'cedula': proveedor.cedula},
                usuario_crea=request.user.id,
                descripcion=f'Creación de proveedor "{proveedor.get_full_name()}" por {request.user.username}'
            )
            messages.success(request, f'Proveedor "{proveedor.get_full_name()}" creado exitosamente.')
            return redirect('proveedor_list')
    else:
        form = ProveedorForm()
    return render(request, 'proveedor_form.html', {'form': form, 'title': 'Crear Proveedor', 'editing': False})

@login_required
@permission_required('usuario.change_proveedor', raise_exception=True)
def proveedor_edit(request, pk):
    proveedor = get_object_or_404(Proveedor, pk=pk)
    if request.method == 'POST':
        form = ProveedorForm(request.POST, instance=proveedor)
        if form.is_valid():
            proveedor = form.save(commit=False)
            proveedor.first_name = proveedor.first_name.strip().upper() # CREADA X
            proveedor.usuario_actualiza = request.user.id
            proveedor.save()
            Auditoria.objects.create(
                tabla_afectada='proveedor',
                operacion='UPDATE',
                registro_id=proveedor.id,
                datos_anteriores=None,
                datos_nuevos={'first_name': proveedor.first_name, 'last_name': proveedor.last_name, 'cedula': proveedor.cedula},
                usuario_actualiza=request.user.id,
                descripcion=f'Edición de proveedor "{proveedor.get_full_name()}" por {request.user.username}'
            )
            messages.success(request, f'Proveedor "{proveedor.get_full_name()}" actualizado correctamente.')
            return redirect('proveedor_list')
    else:
        form = ProveedorForm(instance=proveedor)
    return render(request, 'proveedor_form.html', {'form': form, 'title': 'Editar Proveedor', 'editing': True})

@login_required
@permission_required('usuario.change_proveedor', raise_exception=True)
def proveedor_toggle_estado(request, pk):
    proveedor = get_object_or_404(Proveedor, pk=pk)
    proveedor.estado = not proveedor.estado
    proveedor.usuario_actualiza = request.user.id
    proveedor.save()
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({'success': True, 'estado': proveedor.estado})
    messages.success(request, f'Proveedor {"activado" if proveedor.estado else "desactivado"} correctamente.')
    return redirect('proveedor_list')

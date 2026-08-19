from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, permission_required
from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.db import transaction
from .models import Caja, CajaMovimiento
from .forms import (
    CajaCreateForm, CajaEditForm, MovimientoForm,
    ArqueoForm, CierreForm
)
from auditoria.models import Auditoria


def _get_caja_scoped(request, pk):
    """Obtiene una caja verificando que el usuario (no superusuario) sea su cajero."""
    caja = get_object_or_404(Caja, pk=pk)
    if es_admin(request.user):
        return caja
    try:
        empleado = request.user.empleado
        if empleado is not None and caja.empleado_id == empleado.id:
            return caja
    except Exception:
        pass
    raise PermissionDenied('No tienes acceso a esta caja.')


def es_admin(user):
    return user.is_superuser or user.groups.filter(name='Admin').exists()

@login_required
@permission_required('caja.view_caja', raise_exception=True)
def caja_list(request):
    qs = Caja.objects.select_related('empleado')
    es_admin_ = es_admin(request.user)
    if not es_admin_:
        try:
            empleado = request.user.empleado
            if empleado is None:
                raise Empleado.DoesNotExist
        except Empleado.DoesNotExist:
            messages.warning(request, 'Tu usuario no está vinculado a un empleado.')
            return render(request, 'caja_list.html', {'cajas': []})
        qs = qs.filter(empleado=empleado)
    cajas = qs.all().order_by('nombre')
    return render(request, 'caja_list.html', {'cajas': cajas, 'es_vendedor': not es_admin_, 'es_admin': es_admin_})

@login_required
@permission_required('caja.add_caja', raise_exception=True)
def caja_create(request):
    if request.method == 'POST':
        form = CajaCreateForm(request.POST)
        if form.is_valid():
            caja = form.save(commit=False)
            caja.nombre = caja.nombre.strip().upper() #Creada X
            caja.efectivo = 0
            caja.transferencia = 0
            caja.cheque = 0
            caja.monto_total = 0
            caja.estado_caja = False
            caja.estado = True
            caja.usuario_crea = request.user.id
            caja.usuario_actualiza = request.user.id
            caja.save()

            Auditoria.objects.create(
                tabla_afectada='caja',
                operacion='CREATE',
                registro_id=caja.id,
                datos_nuevos={'nombre': caja.nombre},
                usuario_crea=request.user.id,
                descripcion=f'Creación de caja "{caja.nombre}" por {request.user.username}'
            )
            messages.success(request, f'Caja "{caja.nombre}" creada correctamente.')
            return redirect('caja_list')
    else:
        form = CajaCreateForm()
    return render(request, 'caja_form.html', {'form': form, 'title': 'Nueva Caja'})

@login_required
def caja_edit(request, pk):
    if not es_admin(request.user):
        raise PermissionDenied('Solo el administrador puede editar las cajas.')
    caja = _get_caja_scoped(request, pk)
    datos_anteriores = {
        'nombre': caja.nombre,
        'efectivo': float(caja.efectivo),
        'transferencia': float(caja.transferencia),
        'cheque': float(caja.cheque),
        'monto_total': float(caja.monto_total),
        'estado': caja.estado,
        'estado_caja': caja.estado_caja,
    }

    if request.method == 'POST':
        form = CajaEditForm(request.POST, instance=caja)
        if form.is_valid():
            with transaction.atomic():
                caja = form.save(commit=False)
                caja.nombre = caja.nombre.strip().upper() #Creada X
                caja.usuario_actualiza = request.user.id
                caja.save()

                datos_nuevos = {
                    'nombre': caja.nombre,
                    'efectivo': float(caja.efectivo),
                    'transferencia': float(caja.transferencia),
                    'cheque': float(caja.cheque),
                    'monto_total': float(caja.monto_total),
                    'estado': caja.estado,
                    'estado_caja': caja.estado_caja,
                }

                Auditoria.objects.create(
                    tabla_afectada='caja',
                    operacion='UPDATE',
                    registro_id=caja.id,
                    datos_anteriores=datos_anteriores,
                    datos_nuevos=datos_nuevos,
                    usuario_crea=request.user.id,
                    descripcion=f"Edición de caja '{caja.nombre}' (ID: {caja.id}) por {request.user.username}."
                )

            messages.success(request, f'Caja "{caja.nombre}" actualizada correctamente.')
            return redirect('caja_list')
    else:
        form = CajaEditForm(instance=caja)

    return render(request, 'caja_form.html', {'form': form, 'title': 'Editar Caja', 'caja': caja})


@login_required
def caja_desactivar(request, pk):
    if not es_admin(request.user):
        raise PermissionDenied('Solo el administrador puede desactivar una caja.')
    caja = _get_caja_scoped(request, pk)
    if caja.estado_caja:
        messages.error(request, ' No se puede desactivar una caja abierta. Ciérrela primero.')
        return redirect('caja_list')

    caja.estado = not caja.estado
    caja.usuario_actualiza = request.user.id
    caja.save()

    estado_texto = 'activada' if caja.estado else 'desactivada'
    Auditoria.objects.create(
        tabla_afectada='caja',
        operacion='UPDATE',
        registro_id=caja.id,
        datos_nuevos={'estado': caja.estado},
        usuario_actualiza=request.user.id,
        descripcion=f'Caja "{caja.nombre}" {estado_texto} por {request.user.username}'
    )

    messages.success(request, f' Caja "{caja.nombre}" {estado_texto} correctamente.')
    return redirect('caja_list')
    
from usuario.models import Persona, Empleado

@login_required
@permission_required('caja.view_cajamovimiento', raise_exception=True)
def caja_historial(request, pk):
    caja = _get_caja_scoped(request, pk)
    movimientos = caja.movimientos.all().order_by('-fecha_crea')
    
    user_ids = set(movimientos.values_list('usuario_crea', flat=True))
    usuarios = {u.id: u.get_full_name() or u.username for u in Persona.objects.filter(id__in=user_ids)}
    
    for mov in movimientos:
        mov.usuario_nombre = usuarios.get(mov.usuario_crea, f"Usuario {mov.usuario_crea}")
    
    return render(request, 'caja_historial.html', {
        'caja': caja,
        'movimientos': movimientos,
        'title': f'Historial de {caja.nombre}'
    })

@login_required
@permission_required('caja.change_caja', raise_exception=True)
def caja_abrir(request, pk):
    caja = _get_caja_scoped(request, pk)
    if caja.estado_caja:
        messages.warning(request, ' La caja ya está abierta.')
        return redirect('caja_list')

    if request.method == 'POST':
        caja.estado_caja = True
        caja.arqueo_realizado = False
        caja.usuario_actualiza = request.user.id
        caja.save()

        CajaMovimiento.objects.create(
            caja=caja,
            motivo='APERTURA',
            detalle='Apertura de caja',
            monto=0,
            tipo='APERTURA',
            forma_pago='EFECTIVO',
            saldo_anterior_efectivo=0,
            saldo_anterior_transferencia=0,
            saldo_anterior_cheque=0,
            usuario_crea=request.user.id,
            usuario_actualiza=request.user.id
        )

        Auditoria.objects.create(
            tabla_afectada='caja',
            operacion='UPDATE',
            registro_id=caja.id,
            datos_nuevos={'estado_caja': True},
            usuario_actualiza=request.user.id,
            descripcion=f'Apertura de caja "{caja.nombre}" por {request.user.username}'
        )
        messages.success(request, f' Caja "{caja.nombre}" abierta exitosamente.')
        return redirect('caja_list')
    
    return render(request, 'caja_abrir.html', {
        'caja': caja,
        'title': f'Abrir Caja - {caja.nombre}'
    })


@login_required
@permission_required('caja.change_caja', raise_exception=True)
def caja_arqueo(request, pk):
    caja = _get_caja_scoped(request, pk)
    if not caja.estado_caja:
        messages.error(request, ' La caja debe estar abierta para realizar un arqueo.')
        return redirect('caja_list')

    es_vendedor = request.user.groups.filter(name='Vendedor').exists()

    if request.method == 'POST':
        form = ArqueoForm(request.POST)
        if form.is_valid():
            monto_fisico = form.cleaned_data['monto_fisico']
            monto_cheque = form.cleaned_data['monto_fisico_cheque']
            monto_transferencia = form.cleaned_data['monto_fisico_transferencia']
            caja.monto_fisico_arqueo = monto_fisico
            caja.monto_fisico_cheque_arqueo = monto_cheque
            caja.monto_fisico_transferencia_arqueo = monto_transferencia
            caja.arqueo_realizado = True
            caja.usuario_actualiza = request.user.id
            caja.save()

            total_fisico = monto_fisico + monto_cheque + monto_transferencia
            CajaMovimiento.objects.create(
                caja=caja,
                motivo='ARQUEO',
                detalle=(
                    f'Arqueo - Efectivo: {monto_fisico}, Cheque: {monto_cheque}, '
                    f'Transferencia: {monto_transferencia}'
                ),
                monto=total_fisico,
                tipo='ARQUEO',
                forma_pago='EFECTIVO',
                saldo_anterior_efectivo=caja.efectivo,
                saldo_anterior_transferencia=caja.transferencia,
                saldo_anterior_cheque=caja.cheque,
                usuario_crea=request.user.id,
                usuario_actualiza=request.user.id
            )

            messages.success(
                request,
                f'Arqueo registrado: ${monto_fisico} efectivo, ${monto_cheque} cheque, '
                f'${monto_transferencia} transferencia. Puede proceder al cierre.'
            )
            return redirect('caja_list')
    else:
        if es_vendedor:
            form = ArqueoForm()
        else:
            form = ArqueoForm(initial={
                'monto_fisico': caja.efectivo,
                'monto_fisico_cheque': caja.cheque,
                'monto_fisico_transferencia': caja.transferencia,
            })

    return render(request, 'caja_arqueo.html', {
        'form': form,
        'caja': caja,
        'es_vendedor': es_vendedor,
        'title': f'Arqueo de {caja.nombre}'
    })

@login_required
def caja_cerrar(request, pk):
    if not es_admin(request.user):
        raise PermissionDenied('Solo el administrador puede cerrar la caja.')
    caja = _get_caja_scoped(request, pk)
    if not caja.estado_caja:
        messages.error(request, ' La caja ya está cerrada.')
        return redirect('caja_list')

    monto_fisico = (
        caja.monto_fisico_arqueo
        + caja.monto_fisico_cheque_arqueo
        + caja.monto_fisico_transferencia_arqueo
    )
    if not caja.arqueo_realizado:
        messages.warning(request, ' Debe realizar un arqueo antes de cerrar la caja.')
        return redirect('caja_arqueo', pk=caja.pk)

    saldo_sistema = caja.monto_total
    diferencia = monto_fisico - saldo_sistema
    faltante = abs(diferencia) if diferencia < 0 else 0
    sobrante = diferencia if diferencia > 0 else 0

    movimientos = caja.movimientos.filter(tipo__in=['RETIRO', 'DEPOSITO', 'COMPRA', 'OTRO'])
    total_ingresos = sum(m.monto for m in movimientos if m.tipo == 'DEPOSITO')
    total_egresos = sum(m.monto for m in movimientos if m.tipo in ['RETIRO', 'COMPRA'])

    if request.method == 'POST':
        with transaction.atomic():
            CajaMovimiento.objects.create(
                caja=caja,
                motivo='CIERRE',
                detalle=f'Cierre de caja - Efectivo físico: {monto_fisico}, Sistema: {saldo_sistema}',
                monto=monto_fisico,
                saldo_faltante=faltante,
                saldo_sobrante=sobrante,
                tipo='CIERRE',
                forma_pago='EFECTIVO',
                saldo_anterior_efectivo=caja.efectivo,
                saldo_anterior_transferencia=caja.transferencia,
                saldo_anterior_cheque=caja.cheque,
                usuario_crea=request.user.id,
                usuario_actualiza=request.user.id
            )

            caja.efectivo = 10
            caja.transferencia = 0
            caja.cheque = 0
            caja.monto_total = 10
            caja.estado_caja = False
            caja.monto_fisico_arqueo = 0
            caja.monto_fisico_cheque_arqueo = 0
            caja.monto_fisico_transferencia_arqueo = 0
            caja.arqueo_realizado = False
            caja.usuario_actualiza = request.user.id
            caja.save()

            Auditoria.objects.create(
                tabla_afectada='caja',
                operacion='UPDATE',
                registro_id=caja.id,
                datos_nuevos={'estado_caja': False, 'efectivo': 10},
                usuario_actualiza=request.user.id,
                descripcion=f'Cierre de caja "{caja.nombre}" por {request.user.username} - Faltante: {faltante}, Sobrante: {sobrante}'
            )

        if faltante > 0:
            messages.warning(request, f' Hay un faltante de ${faltante:.2f} en la caja.')
        elif sobrante > 0:
            messages.info(request, f' Hay un sobrante de ${sobrante:.2f} en la caja.')
        else:
            messages.success(request, ' La caja coincide exactamente.')

        messages.success(request, f' Caja "{caja.nombre}" cerrada correctamente.')
        return redirect('caja_list')

    context = {
        'caja': caja,
        'monto_fisico': monto_fisico,
        'saldo_sistema': saldo_sistema,
        'total_ingresos': total_ingresos,
        'total_egresos': total_egresos,
        'diferencia': diferencia,
        'faltante': faltante,
        'sobrante': sobrante,
        'title': f'Cerrar Caja - {caja.nombre}'
    }
    return render(request, 'caja_cerrar.html', context)



@login_required
@permission_required('caja.add_cajamovimiento', raise_exception=True)
def caja_movimiento(request, pk):
    caja = _get_caja_scoped(request, pk)
    if not caja.estado_caja:
        messages.error(request, ' No se pueden realizar movimientos en una caja cerrada.')
        return redirect('caja_list')

    if request.method == 'POST':
        form = MovimientoForm(request.POST)
        if form.is_valid():
            movimiento = form.save(commit=False)
            movimiento.caja = caja
            movimiento.tipo = form.cleaned_data['tipo']
            movimiento.usuario_crea = request.user.id
            movimiento.usuario_actualiza = request.user.id

            movimiento.saldo_anterior_efectivo = caja.efectivo
            movimiento.saldo_anterior_transferencia = caja.transferencia
            movimiento.saldo_anterior_cheque = caja.cheque

            monto = movimiento.monto
            forma = movimiento.forma_pago
            es_ingreso = movimiento.tipo in ['DEPOSITO']

            if not es_ingreso:
                if forma == 'EFECTIVO' and caja.efectivo < monto:
                    messages.error(request, f' Saldo insuficiente en efectivo. Disponible: ${caja.efectivo:.2f}')
                    return redirect('caja_movimiento', pk=pk)
                elif forma == 'TRANSFERENCIA' and caja.transferencia < monto:
                    messages.error(request, f' Saldo insuficiente en transferencia. Disponible: ${caja.transferencia:.2f}')
                    return redirect('caja_movimiento', pk=pk)
                elif forma == 'CHEQUE' and caja.cheque < monto:
                    messages.error(request, f' Saldo insuficiente en cheque. Disponible: ${caja.cheque:.2f}')
                    return redirect('caja_movimiento', pk=pk)

            if es_ingreso:
                if forma == 'EFECTIVO':
                    caja.efectivo += monto
                elif forma == 'TRANSFERENCIA':
                    caja.transferencia += monto
                elif forma == 'CHEQUE':
                    caja.cheque += monto
            else:
                if forma == 'EFECTIVO':
                    caja.efectivo -= monto
                elif forma == 'TRANSFERENCIA':
                    caja.transferencia -= monto
                elif forma == 'CHEQUE':
                    caja.cheque -= monto

            caja.monto_total = caja.efectivo + caja.transferencia + caja.cheque
            caja.usuario_actualiza = request.user.id
            caja.save()
            movimiento.save()

            datos_nuevos = {
                'tipo': movimiento.tipo,
                'motivo': movimiento.motivo,
                'monto': float(movimiento.monto),
                'forma_pago': movimiento.forma_pago,
            }

            Auditoria.objects.create(
                tabla_afectada='cajamovimiento',
                operacion='CREATE',
                registro_id=movimiento.id,
                datos_nuevos=datos_nuevos,
                usuario_crea=request.user.id,
                descripcion=f'Movimiento de caja "{caja.nombre}" - {movimiento.motivo} por {request.user.username}'
            )

            messages.success(request, f'Movimiento "{movimiento.motivo}" registrado correctamente.')
            return redirect('caja_list')
        else:
            errors = []
            for field, field_errors in form.errors.items():
                for error in field_errors:
                    errors.append(f"{form.fields[field].label}: {error}")
            messages.error(request, ' ' + ' | '.join(errors))
    else:
        form = MovimientoForm()

    return render(request, 'caja_movimiento.html', {
        'form': form,
        'caja': caja,
        'title': f'Realizar Movimiento - {caja.nombre}'
    })


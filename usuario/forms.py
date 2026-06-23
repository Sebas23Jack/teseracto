from django import forms
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth import authenticate
from .models import Persona
from django.core.validators import RegexValidator, MinValueValidator, MaxValueValidator
from .models import Empleado, Sucursal
from empresa.models import Localidad

from datetime import datetime, timedelta
from caja.models import Caja
from django.contrib.auth.models import Group

class LoginForm(AuthenticationForm):
    username = forms.CharField(
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Usuario o correo electrónico',
            'autofocus': True
        }),
        label='Usuario o correo electrónico'
    )
    
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Ingresa tu contraseña'
        }),
        label='Contraseña'
    )
    
    remember_me = forms.BooleanField(
        required=False,
        widget=forms.CheckboxInput(attrs={
            'id': 'id_remember_me'
        }),
        label='Recordarme'
    )
    
    def clean(self):
        username = self.cleaned_data.get('username')
        password = self.cleaned_data.get('password')
        
        if username and password:
            if '@' in username:
                try:
                    user_obj = Persona.objects.get(email=username.lower())
                    username = user_obj.username
                except Persona.DoesNotExist:
                    pass
            
            self.user_cache = authenticate(
                self.request, 
                username=username, 
                password=password
            )
            
            if self.user_cache is None:
                raise forms.ValidationError(
                    'Usuario/email o contraseña incorrectos.',
                    code='invalid_login'
                )
            else:
                self.confirm_login_allowed(self.user_cache)
        
        return self.cleaned_data

class EmpleadoForm(forms.ModelForm):
    first_name = forms.CharField(
        max_length=50,
        validators=[
            RegexValidator(
                regex=r'^[a-zA-Z\s]+$',
                message='El nombre solo puede contener letras y espacios.'
            )
        ],
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ej: Juan'}),
        label='Nombre'
    )
    last_name = forms.CharField(
        max_length=50,
        validators=[
            RegexValidator(
                regex=r'^[a-zA-Z\s]+$',
                message='El apellido solo puede contener letras y espacios.'
            )
        ],
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ej: Pérez'}),
        label='Apellido'
    )
    telefono = forms.CharField(
        required=False,
        max_length=10,
        validators=[
            RegexValidator(
                regex=r'^\d+$',
                message='El teléfono solo puede contener dígitos.'
            )
        ],
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': '0987654321'})
    )
    email = forms.EmailField(
        max_length=75,
        required=False,
        widget=forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'correo@ejemplo.com'})
    )
    provincia = forms.ModelChoiceField(
        queryset=Localidad.objects.filter(padre__isnull=True).order_by('nombre'),
        required=True,
        widget=forms.Select(attrs={'class': 'form-control'}),
        label='Provincia'
    )
    ciudad = forms.ModelChoiceField(
        queryset=Localidad.objects.filter(padre__isnull=False).order_by('nombre'),
        required=True,
        widget=forms.Select(attrs={'class': 'form-control'}),
        label='Ciudad'
    )
    direccion = forms.CharField(
        max_length=150,
        required=False,
        widget=forms.Textarea(attrs={'rows': 3, 'class': 'form-control', 'placeholder': 'Dirección completa'})
    )
    sucursal = forms.ModelChoiceField(
        queryset=Sucursal.objects.filter(estado=True),
        required=True,
        widget=forms.Select(attrs={'class': 'form-control'}),
        help_text='Seleccione la sucursal a la que pertenece el empleado.'
    )
    cargo = forms.CharField(
        max_length=50,
        required=False,
        validators=[
            RegexValidator(
                regex=r'^[a-zA-Z\s]+$',
                message='El cargo solo puede contener letras y espacios.'
            )
        ],
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ej: Gerente'})
    )
    fecha_ingreso = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={'type': 'date', 'class': 'form-control'})
    )

    # Nuevos campos
    caja = forms.ModelChoiceField(
        queryset=Caja.objects.filter(estado=True, empleado__isnull=True),  # Solo cajas sin empleado asignado
        required=False,
        label='Caja asignada',
        help_text='Seleccione una caja disponible para asignar a este empleado.'
    )
    grupo = forms.ModelChoiceField(
        queryset=Group.objects.all(),
        required=False,
        label='Grupo',
        help_text='Seleccione el grupo al que pertenecerá el empleado.'
    )

    class Meta:
        model = Empleado
        fields = [
            'first_name', 'last_name', 'telefono', 'email', 'direccion',
            'sucursal', 'cargo', 'fecha_ingreso'
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk:
            # Si el empleado ya tiene una caja asignada, mostrarla y permitir cambiarla
            caja_actual = Caja.objects.filter(empleado=self.instance).first()
            if caja_actual:
                self.fields['caja'].initial = caja_actual
                
            # Grupo actual
            grupo_actual = self.instance.groups.first()
            if grupo_actual:
                self.fields['grupo'].initial = grupo_actual

        if self.instance and self.instance.pk and self.instance.localidad:
            if self.instance.localidad.padre:
                self.fields['ciudad'].initial = self.instance.localidad
                self.fields['provincia'].initial = self.instance.localidad.padre

    def clean_telefono(self):
        telefono = self.cleaned_data.get('telefono')
        if telefono and len(telefono) != 10:
            raise forms.ValidationError('El teléfono debe tener exactamente 10 dígitos.')
        return telefono

    def clean_fecha_ingreso(self):
        fecha = self.cleaned_data.get('fecha_ingreso')
        if fecha:
            hoy = datetime.now().date()
            limite_inferior = hoy - timedelta(days=2)
            limite_superior = hoy + timedelta(days=30)
            if fecha < limite_inferior:
                raise forms.ValidationError(
                    f'La fecha no puede ser anterior a {limite_inferior.strftime("%d/%m/%Y")}.'
                )
            if fecha > limite_superior:
                raise forms.ValidationError(
                    f'La fecha no puede ser posterior a {limite_superior.strftime("%d/%m/%Y")}.'
                )
        return fecha

    def save(self, commit=True):
        empleado = super().save(commit=False)
        # Asignar ciudad (localidad)
        if self.cleaned_data.get('ciudad'):
            empleado.localidad = self.cleaned_data['ciudad']
        else:
            empleado.localidad = None

        if commit:
            empleado.save()
            # Manejar la asignación de la caja
            caja_seleccionada = self.cleaned_data.get('caja')
            caja_anterior = Caja.objects.filter(empleado=empleado).first()
            
            # Si se seleccionó una caja diferente a la anterior
            if caja_seleccionada != caja_anterior:
                # Desasignar la caja anterior (si existe)
                if caja_anterior:
                    caja_anterior.empleado = None
                    caja_anterior.save()
                # Asignar la nueva caja (si se seleccionó)
                if caja_seleccionada:
                    caja_seleccionada.empleado = empleado
                    caja_seleccionada.save()

            # Manejar el grupo (un solo grupo)
            grupo_seleccionado = self.cleaned_data.get('grupo')
            if grupo_seleccionado:
                empleado.groups.set([grupo_seleccionado])
            else:
                empleado.groups.clear()

            self.save_m2m()
        return empleado
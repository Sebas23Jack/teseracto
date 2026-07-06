from django import forms
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth import authenticate
from .models import Persona
from django.core.validators import RegexValidator
from .models import Empleado, Sucursal
from empresa.models import Localidad
import random
import string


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


def generar_password():
    minusculas = string.ascii_lowercase
    mayusculas = string.ascii_uppercase
    digitos = string.digits
    especiales = "!@#$%^&*()_+-=?"
    
    password = [
        random.choice(mayusculas),
        random.choice(minusculas),
        random.choice(digitos),
        random.choice(especiales)
    ]
    
    for _ in range(4):
        password.append(random.choice(minusculas + mayusculas + digitos + especiales))
    
    random.shuffle(password)
    return ''.join(password)

class EmpleadoForm(forms.ModelForm):
    first_name = forms.CharField(
        max_length=150,
        validators=[
            RegexValidator(
                regex=r'^[a-zA-ZáéíóúÁÉÍÓÚñÑ\s]+$',
                message='El nombre solo puede contener letras y espacios.'
            )
        ],
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ingrese el nombre'}),
        label='Nombre'
    )
    last_name = forms.CharField(
        max_length=150,
        validators=[
            RegexValidator(
                regex=r'^[a-zA-ZáéíóúÁÉÍÓÚñÑ\s]+$',
                message='El apellido solo puede contener letras y espacios.'
            )
        ],
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ingrese el apellido'}),
        label='Apellido'
    )
    cedula = forms.CharField(
        max_length=20,
        required=False,
        validators=[
            RegexValidator(
                regex=r'^\d+$',
                message='La cédula solo puede contener dígitos.'
            )
        ],
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ingrese la cédula'}),
        label='Cédula'
    )
    email = forms.EmailField(
        required=True,
        widget=forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'correo@ejemplo.com'}),
        label='Correo electrónico'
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
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': '0987654321'}),
        label='Teléfono'
    )
    direccion = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={'rows': 2, 'class': 'form-control', 'placeholder': 'Dirección completa'}),
        label='Dirección'
    )
    
    provincia = forms.ModelChoiceField(
        queryset=Localidad.objects.filter(padre__isnull=True).order_by('nombre'),
        required=False,
        widget=forms.Select(attrs={'class': 'form-control', 'id': 'id_provincia'}),
        label='Provincia'
    )
    canton = forms.ModelChoiceField(
        queryset=Localidad.objects.filter(padre__isnull=False).order_by('nombre'),
        required=False,
        widget=forms.Select(attrs={'class': 'form-control', 'id': 'id_canton'}),
        label='Cantón'
    )
    parroquia = forms.ModelChoiceField(
        queryset=Localidad.objects.filter(padre__isnull=False).order_by('nombre'),
        required=False,
        widget=forms.Select(attrs={'class': 'form-control', 'id': 'id_parroquia'}),
        label='Parroquia'
    )
    
    sucursal = forms.ModelChoiceField(
        queryset=Sucursal.objects.filter(estado=True),
        required=True,
        widget=forms.Select(attrs={'class': 'form-control'}),
        label='Sucursal'
    )
    fecha_ingreso = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
        label='Fecha de ingreso'
    )
    class Meta:
        model = Empleado
        fields = [
            'first_name', 'last_name', 'cedula', 'email', 'telefono', 'direccion', 'sucursal', 'fecha_ingreso'
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk and self.instance.localidad:
            loc = self.instance.localidad
            if loc.padre:
                if loc.padre.padre is None:
                    self.fields['canton'].initial = loc
                    self.fields['provincia'].initial = loc.padre
                else:
                    self.fields['parroquia'].initial = loc
                    self.fields['canton'].initial = loc.padre
                    self.fields['provincia'].initial = loc.padre.padre
            else:
                self.fields['provincia'].initial = loc

    def clean_cedula(self):
        cedula = self.cleaned_data.get('cedula')
        if cedula:
            if len(cedula) != 10:
                raise forms.ValidationError('La cédula debe tener exactamente 10 dígitos.')
            if Empleado.objects.filter(cedula=cedula).exclude(pk=self.instance.pk).exists():
                raise forms.ValidationError('Esta cédula ya está registrada.')
        return cedula

    def clean_telefono(self):
        telefono = self.cleaned_data.get('telefono')
        if telefono and len(telefono) != 10:
            raise forms.ValidationError('El teléfono debe tener exactamente 10 dígitos.')
        return telefono

    def clean_email(self):
        email = self.cleaned_data.get('email')
        if email and Empleado.objects.filter(email=email).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError('Este correo electrónico ya está registrado.')
        return email

    def save(self, commit=True):
        instance = super().save(commit=False)
        
        provincia = self.cleaned_data.get('provincia')
        canton = self.cleaned_data.get('canton')
        parroquia = self.cleaned_data.get('parroquia')
        
        if parroquia:
            instance.localidad = parroquia
        elif canton:
            instance.localidad = canton
        elif provincia:
            instance.localidad = provincia
        else:
            instance.localidad = None
        
        if commit:
            instance.save()
            self.save_m2m()
        return instance

from django.contrib.auth.models import Group, Permission

class AsignarRolesForm(forms.Form):
    groups_selected = forms.CharField(
        required=False,
        widget=forms.HiddenInput(),
        label='Roles seleccionados'
    )

# forms.py
from django import forms
from django.contrib.auth.models import Group, Permission

class GrupoForm(forms.ModelForm):
    name = forms.CharField(
        max_length=150,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Ej: Administradores, Vendedores, Gerentes'
        }),
        label='Nombre del grupo'
    )
    
    permissions_selected = forms.CharField(
        required=False,
        widget=forms.HiddenInput(),
        label='Permisos seleccionados'
    )

    class Meta:
        model = Group
        fields = ['name', 'permissions_selected']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk:
            perm_ids = list(self.instance.permissions.values_list('id', flat=True))
            self.fields['permissions_selected'].initial = ','.join(map(str, perm_ids))

    def save(self, commit=True):
        instance = super().save(commit=False)
        if commit:
            instance.save()
            perm_ids = self.cleaned_data.get('permissions_selected', '')
            if perm_ids:
                ids = [int(x) for x in perm_ids.split(',') if x.isdigit()]
                permissions = Permission.objects.filter(id__in=ids)
                instance.permissions.set(permissions)
            else:
                instance.permissions.clear()
        return instance



from django import forms
from caja.models import Caja

class AsignarCajaForm(forms.Form):
    caja = forms.ModelChoiceField(
        queryset=Caja.objects.none(),
        required=True,
        widget=forms.Select(attrs={'class': 'form-control'}),
        label='Seleccione una caja disponible'
    )

    def __init__(self, *args, **kwargs):
        empleado = kwargs.pop('empleado', None)
        super().__init__(*args, **kwargs)
        
        if empleado:
            sucursal_id = empleado.sucursal_id

            queryset = Caja.objects.filter(
                sucursal_codigo=sucursal_id,
                estado=True,
                empleado__isnull=True
            ) | Caja.objects.filter(
                sucursal_codigo=sucursal_id,
                estado=True,
                empleado=empleado
            )
            self.fields['caja'].queryset = queryset
            # Si el empleado ya tiene una caja, seleccionarla por defecto
            if empleado.caja_set.exists():
                caja_actual = empleado.caja_set.first()
                if caja_actual in queryset:
                    self.fields['caja'].initial = caja_actual.id
        else:
            # Si no hay empleado (por seguridad), mostrar vacío
            self.fields['caja'].queryset = Caja.objects.none()
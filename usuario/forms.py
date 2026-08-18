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
from empresa.models import Empresa


def validar_cedula_ecuatoriana(cedula):
    """Valida cédula ecuatoriana: 10 dígitos, provincia 01-24 y dígito verificador mod 10."""
    cedula = str(cedula)
    if not cedula.isdigit() or len(cedula) != 10:
        return False
    provincia = int(cedula[:2])
    if not (1 <= provincia <= 24) or int(cedula[2]) > 5:
        return False
    suma = 0
    for i in range(9):
        d = int(cedula[i])
        if i % 2 == 0:
            d *= 2
            if d > 9:
                d -= 9
        suma += d
    verificador = (10 - (suma % 10)) % 10
    return verificador == int(cedula[9])


def validar_ruc_ecuatoriano(ruc):
    """Valida RUC de persona natural: 13 dígitos, cédula válida y terminación 001."""
    ruc = str(ruc)
    return len(ruc) == 13 and ruc[-3:] == '001' and validar_cedula_ecuatoriana(ruc[:10])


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
        queryset=Localidad.objects.filter(padre__padre__isnull=True).order_by('nombre'),
        required=False,
        widget=forms.Select(attrs={'class': 'form-control', 'id': 'id_canton'}),
        label='Cantón'
    )
    parroquia = forms.ModelChoiceField(
        queryset=Localidad.objects.filter(padre__padre__isnull=False).order_by('nombre'),
        required=False,
        widget=forms.Select(attrs={'class': 'form-control', 'id': 'id_parroquia'}),
        label='Parroquia'
    )
    
    empresa = forms.ModelChoiceField(
        queryset=Empresa.objects.filter(estado=True).order_by('nombre'),
        required=False,
        widget=forms.Select(attrs={'class': 'form-control', 'id': 'id_empresa'}),
        label='Empresa'
    )
    sucursal = forms.ModelChoiceField(
        queryset=Sucursal.objects.none(),
        required=True,
        widget=forms.Select(attrs={'class': 'form-control', 'id': 'id_sucursal'}),
        label='Sucursal'
    )

    fecha_ingreso = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}, format='%Y-%m-%d'),
        label='Fecha de ingreso'
    )
    class Meta:
        model = Empleado
        fields = [
            'first_name', 'last_name', 'cedula', 'email', 'telefono', 'direccion', 'empresa','sucursal', 'fecha_ingreso'
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        if self.instance.pk and self.instance.sucursal:
            empresa = self.instance.sucursal.empresa
            self.fields['empresa'].initial = empresa
            self.fields['sucursal'].queryset = Sucursal.objects.filter(empresa=empresa, estado=True)
        else:
            empresa_id = self.data.get('empresa') or self.initial.get('empresa')
            if empresa_id:
                self.fields['sucursal'].queryset = Sucursal.objects.filter(empresa_id=empresa_id, estado=True)
            else:
                self.fields['sucursal'].queryset = Sucursal.objects.none()

        if self.instance and self.instance.pk and self.instance.localidad:
            loc = self.instance.localidad
            if loc.padre:
                if loc.padre.padre is None:
                    self.fields['canton'].initial = loc.pk
                    self.fields['provincia'].initial = loc.padre.pk
                else:
                    self.fields['parroquia'].initial = loc.pk
                    self.fields['canton'].initial = loc.padre.pk
                    self.fields['provincia'].initial = loc.padre.padre.pk
            else:
                self.fields['provincia'].initial = loc.pk

    def clean_cedula(self):
        cedula = self.cleaned_data.get('cedula')
        if cedula:
            cedula = cedula.strip()
            if cedula == '9999999999':
                return cedula
            if not validar_cedula_ecuatoriana(cedula):
                raise forms.ValidationError('Cédula ecuatoriana inválida: debe tener 10 dígitos válidos.')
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
from django.db.models import Q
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

            queryset = (
                Caja.objects.filter(
                    Q(estado=True),
                    Q(empleado__isnull=True),
                    Q(sucursal_codigo=sucursal_id) | Q(sucursal_codigo__isnull=True),
                )
                | Caja.objects.filter(
                    Q(estado=True),
                    Q(empleado=empleado),
                    Q(sucursal_codigo=sucursal_id) | Q(sucursal_codigo__isnull=True),
                )
            ).distinct()
            self.fields['caja'].queryset = queryset
            if empleado.caja_set.exists():
                caja_actual = empleado.caja_set.first()
                if caja_actual in queryset:
                    self.fields['caja'].initial = caja_actual.id
        else:
            self.fields['caja'].queryset = Caja.objects.none()

from .models import *
class ClienteCrearForm(forms.ModelForm):
    class Meta:
        model = Cliente
        fields = ['username', 'first_name', 'last_name', 'cedula', 'telefono', 'direccion', 'email']
        widgets = {
            'username': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Usuario'}),
            'first_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Nombres'}),
            'last_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Apellidos'}),
            'cedula': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Cédula'}),
            'telefono': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Teléfono'}),
            'direccion': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Dirección'}),
            'email': forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'Email'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['email'].required = False
        self.fields['telefono'].required = False
        self.fields['direccion'].required = False


class ClienteForm(forms.ModelForm):
    first_name = forms.CharField(max_length=150, widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Nombres'}), label='Nombres')
    last_name = forms.CharField(max_length=150, widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Apellidos'}), label='Apellidos')
    cedula = forms.CharField(max_length=20, widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Cédula'}), label='Cédula')
    telefono = forms.CharField(max_length=10, required=False, widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': '0987654321'}), label='Teléfono')
    email = forms.EmailField(required=False, widget=forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'correo@ejemplo.com'}), label='Correo electrónico')
    direccion = forms.CharField(required=False, widget=forms.Textarea(attrs={'rows': 2, 'class': 'form-control', 'placeholder': 'Dirección completa'}), label='Dirección')
    tipo_cliente = forms.ChoiceField(choices=Cliente.TIPO_CLIENTE_CHOICES, widget=forms.Select(attrs={'class': 'form-control'}), label='Tipo de cliente')
    limite_credito = forms.DecimalField(max_digits=12, decimal_places=2, required=False, widget=forms.NumberInput(attrs={'class': 'form-control', 'placeholder': '0.00'}), label='Límite de crédito')
    acepta_credito = forms.BooleanField(required=False, widget=forms.CheckboxInput(attrs={'class': 'form-check-input'}), label='Acepta crédito')
    dias_credito = forms.IntegerField(required=False, widget=forms.NumberInput(attrs={'class': 'form-control', 'placeholder': '0'}), label='Días de crédito')
    observacion = forms.CharField(required=False, widget=forms.Textarea(attrs={'rows': 2, 'class': 'form-control', 'placeholder': 'Observaciones'}), label='Observaciones')

    provincia = forms.ModelChoiceField(
        queryset=Localidad.objects.filter(padre__isnull=True).order_by('nombre'),
        required=False,
        widget=forms.Select(attrs={'class': 'form-control', 'id': 'id_provincia'}),
        label='Provincia'
    )
    canton = forms.ModelChoiceField(
        queryset=Localidad.objects.filter(padre__padre__isnull=True).order_by('nombre'),
        required=False,
        widget=forms.Select(attrs={'class': 'form-control', 'id': 'id_canton'}),
        label='Cantón'
    )
    parroquia = forms.ModelChoiceField(
        queryset=Localidad.objects.filter(padre__padre__isnull=False).order_by('nombre'),
        required=False,
        widget=forms.Select(attrs={'class': 'form-control', 'id': 'id_parroquia'}),
        label='Parroquia'
    )

    class Meta:
        model = Cliente
        fields = ['first_name', 'last_name', 'cedula', 'telefono', 'email', 'direccion', 'tipo_cliente', 'limite_credito', 'acepta_credito', 'dias_credito', 'observacion']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk and self.instance.localidad:
            loc = self.instance.localidad
            if loc.padre:
                if loc.padre.padre is None:
                    self.fields['canton'].initial = loc.pk
                    self.fields['provincia'].initial = loc.padre.pk
                else:
                    self.fields['parroquia'].initial = loc.pk
                    self.fields['canton'].initial = loc.padre.pk
                    self.fields['provincia'].initial = loc.padre.padre.pk
            else:
                self.fields['provincia'].initial = loc.pk

    def clean_cedula(self):
        cedula = self.cleaned_data.get('cedula')
        if cedula:
            cedula = cedula.strip()
            if cedula == '9999999999':
                return cedula
            if not validar_cedula_ecuatoriana(cedula):
                raise forms.ValidationError('Cédula ecuatoriana inválida: debe tener 10 dígitos válidos.')
            if Cliente.objects.filter(cedula=cedula).exclude(pk=self.instance.pk).exists():
                raise forms.ValidationError('Esta cédula ya está registrada.')
        return cedula

    def clean_limite_credito(self):
        val = self.cleaned_data.get('limite_credito')
        return val if val is not None else 0

    def clean_dias_credito(self):
        val = self.cleaned_data.get('dias_credito')
        return val if val is not None else 0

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


class ProveedorForm(forms.ModelForm):
    first_name = forms.CharField(max_length=150, widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Nombres'}), label='Nombres')
    last_name = forms.CharField(max_length=150, widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Apellidos'}), label='Apellidos')
    cedula = forms.CharField(max_length=20, required=False, widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Cédula'}), label='Cédula')
    ruc = forms.CharField(max_length=20, required=False, widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'RUC'}), label='RUC')
    telefono = forms.CharField(max_length=10, required=False, widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': '0987654321'}), label='Teléfono')
    email = forms.EmailField(required=False, widget=forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'correo@ejemplo.com'}), label='Correo electrónico')
    direccion = forms.CharField(required=False, widget=forms.Textarea(attrs={'rows': 2, 'class': 'form-control', 'placeholder': 'Dirección completa'}), label='Dirección')
    condiciones_pago = forms.CharField(required=False, widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ej: 30 días'}), label='Condiciones de pago')

    provincia = forms.ModelChoiceField(
        queryset=Localidad.objects.filter(padre__isnull=True).order_by('nombre'),
        required=False,
        widget=forms.Select(attrs={'class': 'form-control', 'id': 'id_provincia'}),
        label='Provincia'
    )
    canton = forms.ModelChoiceField(
        queryset=Localidad.objects.filter(padre__padre__isnull=True).order_by('nombre'),
        required=False,
        widget=forms.Select(attrs={'class': 'form-control', 'id': 'id_canton'}),
        label='Cantón'
    )
    parroquia = forms.ModelChoiceField(
        queryset=Localidad.objects.filter(padre__padre__isnull=False).order_by('nombre'),
        required=False,
        widget=forms.Select(attrs={'class': 'form-control', 'id': 'id_parroquia'}),
        label='Parroquia'
    )

    class Meta:
        model = Proveedor
        fields = ['first_name', 'last_name', 'cedula', 'ruc', 'telefono', 'email', 'direccion', 'condiciones_pago']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk and self.instance.localidad:
            loc = self.instance.localidad
            if loc.padre:
                if loc.padre.padre is None:
                    self.fields['canton'].initial = loc.pk
                    self.fields['provincia'].initial = loc.padre.pk
                else:
                    self.fields['parroquia'].initial = loc.pk
                    self.fields['canton'].initial = loc.padre.pk
                    self.fields['provincia'].initial = loc.padre.padre.pk
            else:
                self.fields['provincia'].initial = loc.pk

    def clean_cedula(self):
        cedula = self.cleaned_data.get('cedula')
        if cedula:
            cedula = cedula.strip()
            if cedula == '9999999999':
                return cedula
            if not validar_cedula_ecuatoriana(cedula):
                raise forms.ValidationError('Cédula ecuatoriana inválida: debe tener 10 dígitos válidos.')
            if Proveedor.objects.filter(cedula=cedula).exclude(pk=self.instance.pk).exists():
                raise forms.ValidationError('Esta cédula ya está registrada.')
        return cedula

    def clean_ruc(self):
        ruc = self.cleaned_data.get('ruc')
        if ruc:
            ruc = ruc.strip()
            if not validar_ruc_ecuatoriano(ruc):
                raise forms.ValidationError('RUC ecuatoriano inválido: debe tener 13 dígitos y terminar en 001.')
            if Proveedor.objects.filter(ruc=ruc).exclude(pk=self.instance.pk).exists():
                raise forms.ValidationError('Este RUC ya está registrado.')
        return ruc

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
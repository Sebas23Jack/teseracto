from django import forms
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth import authenticate
from .models import Persona
from django.core.validators import RegexValidator
from .models import Empleado, Sucursal
from empresa.models import Localidad
import random
import string
import re # CREADA X
from django.utils import timezone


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
    """Valida cédula ecuatoriana: 10 dígitos, provincia válida y dígito verificador mod 10."""
    cedula = str(cedula)
    # 1. Verificar longitud y que sean solo dígitos
    if not cedula.isdigit() or len(cedula) != 10:
        return False
    # Excepciones manuales: Bloquear números repetidos o secuencias falsas conocidas
    excepciones_invalidas = {
        "1616161616", "9999999999", "0000000000", 
        "1111111111", "2222222222", "3333333333", 
        "4444444444", "5555555555", "6666666666", 
        "7777777777", "8888888888"
    }
    if cedula in excepciones_invalidas:
        return False
    # 2. Validar código de provincia (01 a 24, o 30 para exterior)
    provincia = int(cedula[:2])
    if not ((1 <= provincia <= 24) or provincia == 30):
        return False   
    # 3. Validar tercer dígito (menor a 6 para personas naturales)
    if int(cedula[2]) > 5:
        return False
    # 4. Algoritmo Módulo 10
    suma = 0
    for i in range(9):
        d = int(cedula[i])
        if i % 2 == 0:  # Posiciones impares (1°, 3°, 5°, etc.)
            d *= 2
            if d > 9:
                d -= 9
        suma += d 
    verificador = (10 - (suma % 10)) % 10
    return verificador == int(cedula[9])

def validar_ruc_persona_natural(ruc):
    """Valida un RUC de persona natural en Ecuador (13 dígitos: Cédula válida + sufijo)."""
    ruc = str(ruc)
    # 1. Verificar longitud exacta de 13 dígitos numéricos
    if not ruc.isdigit() or len(ruc) != 13:
        return False
    # 2. Extraer los primeros 10 dígitos (que equivalen a la cédula)
    cedula = ruc[:10]
    # 3. Validar código de provincia en la cédula (01 a 24, o 30 para el exterior)
    provincia = int(cedula[:2])
    if not ((1 <= provincia <= 24) or provincia == 30):
        return False  
    # 4. Validar el tercer dígito (menor a 6 para personas naturales)
    if int(cedula[2]) > 5:
        return False   
    # 5. Aplicar el algoritmo Módulo 10 a los primeros 10 dígitos
    suma = 0
    for i in range(9):
        d = int(cedula[i])
        if i % 2 == 0:
            d *= 2
            if d > 9:
                d -= 9
        suma += d    
    verificador = (10 - (suma % 10)) % 10
    # Comprobar que el décimo dígito coincida con el verificador de la cédula
    if verificador != int(cedula[9]):
        return False   
    # 6. Validar los últimos 3 dígitos del RUC (sucursal)
    sufijo = int(ruc[10:])
    if sufijo <= 0: # No pueden ser '000'
        return False    
    return True

class EmpleadoForm(forms.ModelForm):
    first_name = forms.CharField(
        max_length=150,
        validators=[
            RegexValidator(
                regex=r'^[a-zA-ZáéíóúÁÉÍÓÚñÑ\s]+$',
                message='El nombre solo puede contener letras y espacios.'
            )
        ],
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ingrese el nombre', 'maxlength': '150'}),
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
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ingrese el apellido', 'maxlength': '150'}),
        label='Apellido'
    )
    cedula = forms.CharField(
        max_length=10,
        required=False,
        validators=[
            RegexValidator(
                regex=r'^\d{10}$',
                message='La identificación debe tener exactamente 10 dígitos.'
            )
        ],
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Identificación (10 dígitos)',
            'maxlength': '10',
            'inputmode': 'numeric',
            'pattern': '[0-9]*',
            'oninput': "this.value=this.value.replace(/[^0-9]/g,'')"
        }),
        label='Identificación'
    )
    email = forms.EmailField(
        required=True,
        widget=forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'correo@ejemplo.com', 'maxlength': '254'}),
        label='Correo electrónico'
    )
    telefono = forms.CharField(
        required=False,
        max_length=10,
        validators=[
            RegexValidator(
                regex=r'^\d{10}$',
                message='El teléfono debe tener exactamente 10 dígitos.'
            )
        ],
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': '0987654321',
            'maxlength': '10',
            'inputmode': 'numeric',
            'pattern': '[0-9]*',
            'oninput': "this.value=this.value.replace(/[^0-9]/g,'')"
        }),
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

        if not self.instance.pk and not self.is_bound:
            self.fields['fecha_ingreso'].initial = timezone.localdate()
        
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

    # CREADA X
    def clean_first_name(self):
        first_name = self.cleaned_data.get('first_name')
        if first_name:
            first_name = first_name.strip().upper() 
        return first_name

    # CREADA X
    def clean_last_name(self):
        last_name = self.cleaned_data.get('last_name')
        if last_name:
            last_name = last_name.strip().upper() 
        return last_name

    def clean_cedula(self):
        cedula = self.cleaned_data.get('cedula')
        if cedula:
            cedula = cedula.strip()
            if cedula == '9999999999':
                return cedula
            if not validar_cedula_ecuatoriana(cedula):
                raise forms.ValidationError('Identificación inválida.')
            if Persona.objects.filter(cedula=cedula).exclude(pk=self.instance.pk).exists(): # EDIT X
                raise forms.ValidationError('Esta cédula ya está registrada.')
        return cedula or None

    def clean_telefono(self):
        telefono = self.cleaned_data.get('telefono')
        if telefono and Persona.objects.filter(telefono=telefono).exclude(pk=self.instance.pk).exists(): # CREADA X
            raise forms.ValidationError('Este número de teléfono ya está registrado.')
        if len(telefono) != 10:
            raise forms.ValidationError('El teléfono debe tener exactamente 10 dígitos.')
        return telefono

    def clean_email(self):
        email = self.cleaned_data.get('email')
        if email and Persona.objects.filter(email=email).exclude(pk=self.instance.pk).exists(): # EDIT X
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

    # CREADA X
    def clean_name(self):
        name = self.cleaned_data.get('name')
        if name:
            name = name.strip().upper()
            # ^[A-ZÁÉÍÓÚÑ ]+$ permite solo esos caracteres desde el inicio al fin
            if not re.match(r'^[A-ZÁÉÍÓÚÑ ]+$', name):
                raise forms.ValidationError(
                    'No se permiten caracteres especiales ni números'
                )
            if Group.objects.filter(name=name).exclude(pk=self.instance.pk).exists():
                raise forms.ValidationError('Este Grupo ya está registrado.')
        return name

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
        labels = {
            'username': 'Usuario',
            'first_name': 'Nombres',
            'last_name': 'Apellidos',
            'cedula': 'Identificación',
            'telefono': 'Teléfono',
            'direccion': 'Dirección',
            'email': 'Correo electrónico',
        }
        widgets = {
            'username': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Usuario', 'maxlength': '150'}),
            'first_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Nombres', 'maxlength': '150'}),
            'last_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Apellidos', 'maxlength': '150'}),
            'cedula': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Identificación (10 dígitos)', 'maxlength': '10', 'inputmode': 'numeric', 'pattern': '[0-9]*', 'oninput': "this.value=this.value.replace(/[^0-9]/g,'')"}),
            'telefono': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '0987654321', 'maxlength': '10', 'inputmode': 'numeric', 'pattern': '[0-9]*', 'oninput': "this.value=this.value.replace(/[^0-9]/g,'')"}),
            'direccion': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Dirección'}),
            'email': forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'Email', 'maxlength': '254'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['email'].required = False
        self.fields['telefono'].required = False
        self.fields['direccion'].required = False

    def clean_cedula(self):
        cedula = self.cleaned_data.get('cedula')
        if cedula:
            cedula = cedula.strip()
            if not validar_cedula_ecuatoriana(cedula) or cedula=='1616161616':
                raise forms.ValidationError('Identificación inválida.')
            if Persona.objects.filter(cedula=cedula).exclude(pk=self.instance.pk).exists(): # EDIT X
                raise forms.ValidationError('Esta cédula ya está registrada.')
        return cedula or None


class ClienteForm(forms.ModelForm):
    first_name = forms.CharField(max_length=150, widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Nombres', 'maxlength': '150'}), label='Nombres')
    last_name = forms.CharField(max_length=150, widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Apellidos', 'maxlength': '150'}), label='Apellidos')
    cedula = forms.CharField(
        max_length=10,
        validators=[RegexValidator(regex=r'^\d{10}$', message='La identificación debe tener exactamente 10 dígitos.')],
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Identificación (10 dígitos)', 'maxlength': '10', 'inputmode': 'numeric', 'pattern': '[0-9]*', 'oninput': "this.value=this.value.replace(/[^0-9]/g,'')"}),
        label='Identificación'
    )
    telefono = forms.CharField(
        max_length=10,
        required=False,
        validators=[RegexValidator(regex=r'^\d{10}$', message='El teléfono debe tener exactamente 10 dígitos.')],
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': '0987654321', 'maxlength': '10', 'inputmode': 'numeric', 'pattern': '[0-9]*', 'oninput': "this.value=this.value.replace(/[^0-9]/g,'')"}),
        label='Teléfono'
    )
    email = forms.EmailField(required=False, widget=forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'correo@ejemplo.com', 'maxlength': '254'}), label='Correo electrónico')
    direccion = forms.CharField(required=False, widget=forms.Textarea(attrs={'rows': 2, 'class': 'form-control', 'placeholder': 'Dirección completa'}), label='Dirección')
    tipo_cliente = forms.ChoiceField(choices=Cliente.TIPO_CLIENTE_CHOICES, widget=forms.Select(attrs={'class': 'form-control'}), label='Tipo de cliente')
    limite_credito = forms.DecimalField(
        max_digits=12, decimal_places=2, required=False,
        widget=forms.NumberInput(attrs={
            'class': 'form-control', 
            'placeholder': '0.00',
            'step': '0.01', # CREADA X
            'min': '0', # CREADA X
            # JavaScript: Permite números enteros y evalúa que no se repita el punto decimal
            'onkeypress': ( # CREADA X
                "if(/[0-9]/.test(event.key)) return true; "
                "if(event.key === '.' && !this.value.includes('.')) return true; "
                "return event.key === 'Backspace' || event.key === 'Delete' || "
                "event.key === 'ArrowLeft' || event.key === 'ArrowRight';"
            )
            }), 
            label='Límite de crédito'
    )
    acepta_credito = forms.BooleanField(required=False, widget=forms.CheckboxInput(attrs={'class': 'form-check-input'}), label='Acepta crédito')
    dias_credito = forms.IntegerField(
        required=False, 
        widget=forms.NumberInput(attrs={
            'class': 'form-control', 
            'placeholder': '0',
            'min': '0',
            # JavaScript: Solo permite presionar números del 0 al 9
            'onkeypress': ( # CREADA X
                "return /[0-9]/.test(event.key) || "
                "event.key === 'Backspace' || event.key === 'Delete' || "
                "event.key === 'ArrowLeft' || event.key === 'ArrowRight';"
            )
            }), 
            label='Días de crédito'
    )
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

    # CREADA X
    def clean_first_name(self):
        first_name = self.cleaned_data.get('first_name')
        if first_name:
            first_name = first_name.strip().upper() 
        return first_name

    # CREADA X
    def clean_last_name(self):
        last_name = self.cleaned_data.get('last_name')
        if last_name:
            last_name = last_name.strip().upper()
        return last_name

    def clean_cedula(self):
        cedula = self.cleaned_data.get('cedula')
        if cedula:
            cedula = cedula.strip()
            if cedula == '9999999999':
                return cedula
            if not validar_cedula_ecuatoriana(cedula):
                raise forms.ValidationError('Identificación inválida')
            if Persona.objects.filter(cedula=cedula).exclude(pk=self.instance.pk).exists():
                raise forms.ValidationError('Esta cédula ya está registrada.')
        return cedula or None

    # CREADA X
    def clean_telefono(self):
        telefono = self.cleaned_data.get('telefono')
        if telefono and len(telefono) != 10:
            raise forms.ValidationError('El teléfono debe tener exactamente 10 dígitos.')
        return telefono

    # CREADA X
    def clean_email(self):
        email = self.cleaned_data.get('email')
        if email and Persona.objects.filter(email=email).exclude(pk=self.instance.pk).exists(): # EDIT X
            raise forms.ValidationError('Este correo electrónico ya está registrado.')
        return email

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
    cedula = forms.CharField(
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Identificación (13 dígitos)',
            'maxlength': '13',
            'inputmode': 'numeric',
            'pattern': '[0-9]*',
            'oninput': "this.value=this.value.replace(/[^0-9]/g,'')"
        }),
        label='Identificación'
    )
    first_name = forms.CharField(
        max_length=150,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Nombre comercial', 'maxlength': '150'}),
        label='Nombre comercial'
    )
    telefono = forms.CharField(
        max_length=10,
        required=False,
        validators=[RegexValidator(regex=r'^\d{10}$', message='El teléfono debe tener exactamente 10 dígitos.')],
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': '0987654321',
            'maxlength': '10',
            'inputmode': 'numeric',
            'pattern': '[0-9]*',
            'oninput': "this.value=this.value.replace(/[^0-9]/g,'')"
        }),
        label='Teléfono'
    )
    email = forms.EmailField(
        required=False,
        widget=forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'correo@ejemplo.com', 'maxlength': '254'}),
        label='Correo electrónico'
    )

    class Meta:
        model = Proveedor
        fields = ['first_name', 'cedula', 'telefono', 'email']

    # CREADA X
    def clean_first_name(self):
        first_name = self.cleaned_data.get('first_name')
        if first_name:
            first_name = first_name.strip().upper()
            # ^[A-ZÁÉÍÓÚÑ ]+$ permite solo esos caracteres desde el inicio al fin
            if not re.match(r'^[A-ZÁÉÍÓÚÑ ]+$', first_name):
                raise forms.ValidationError(
                    'No se permiten caracteres especiales ni números'
                )
            if Persona.objects.filter(first_name=first_name).exclude(pk=self.instance.pk).exists():
                raise forms.ValidationError('Este Proveedor ya está registrado.')
        return first_name

    def clean_cedula(self):
        cedula = self.cleaned_data.get('cedula')
        if cedula:
            cedula = cedula.strip()
            if len(cedula) != 13:
                raise forms.ValidationError('La identificación debe tener 13 dígitos.')
            if not validar_ruc_persona_natural(cedula):
                raise forms.ValidationError('Identificación inválida.')
            if Proveedor.objects.filter(cedula=cedula).exclude(pk=self.instance.pk).exists(): # EDIT X
                raise forms.ValidationError('Esta identifiación ya está registrada.')
        return cedula or None

    def clean_telefono(self):
        telefono = self.cleaned_data.get('telefono')
        if telefono and Persona.objects.filter(telefono=telefono).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError('Este número de teléfono ya está registrado.')
        if telefono and len(telefono) != 10:
            raise forms.ValidationError('El teléfono debe tener exactamente 10 dígitos.')
        return telefono

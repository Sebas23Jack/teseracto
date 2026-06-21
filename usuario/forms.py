from django import forms
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth import authenticate
from .models import Persona
from django.core.validators import RegexValidator, MinValueValidator, MaxValueValidator
from .models import Empleado, Sucursal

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

    class Meta:
        model = Empleado
        fields = [
            'first_name', 'last_name', 'telefono', 'email', 'direccion',
            'sucursal', 'cargo', 'fecha_ingreso'
        ]

    def clean_telefono(self):
        telefono = self.cleaned_data.get('telefono')
        if telefono and len(telefono) != 10:
            raise forms.ValidationError('El teléfono debe tener exactamente 10 dígitos.')
        return telefono

from django import forms
from empresa.models import Empresa, Sucursal
from django.core.validators import RegexValidator, MaxLengthValidator

class EmpresaForm(forms.ModelForm):
    class Meta:
        model = Empresa
        fields = ['nombre', 'ruc', 'direccion', 'telefono', 'email', 'logo']
        widgets = {
            'direccion': forms.Textarea(attrs={'rows': 3}),
            'logo': forms.FileInput(attrs={'class': 'form-control-file'}),
        }

    def clean_nombre(self):
        nombre = self.cleaned_data.get('nombre')
        if any(c.isdigit() for c in nombre):
            raise forms.ValidationError('El nombre no puede contener números.')
        return nombre

    def clean_ruc(self):
        ruc = self.cleaned_data.get('ruc')
        if ruc and (not ruc.isdigit() or len(ruc) != 13):
            raise forms.ValidationError('El RUC debe tener exactamente 13 dígitos numéricos.')
        return ruc

    def clean_direccion(self):
        direccion = self.cleaned_data.get('direccion')
        if direccion and len(direccion) > 200:
            raise forms.ValidationError('La dirección no puede exceder los 200 caracteres.')
        return direccion

    def clean_telefono(self):
        telefono = self.cleaned_data.get('telefono')
        if telefono and (not telefono.isdigit() or len(telefono) != 10):
            raise forms.ValidationError('El teléfono debe tener exactamente 10 dígitos.')
        return telefono

    def clean_email(self):
        email = self.cleaned_data.get('email')
        if email and len(email) > 254:
            raise forms.ValidationError('El correo no puede superar los 254 caracteres.')
        return email

    def clean_logo(self):
        logo = self.cleaned_data.get('logo')
        if logo:
            if not logo.name.lower().endswith('.png'):
                raise forms.ValidationError('Solo se permiten imágenes PNG.')
            if logo.size > 2 * 1024 * 1024:
                raise forms.ValidationError('El logo no debe superar los 2 MB.')
        return logo

class SucursalForm(forms.ModelForm):
    nombre = forms.CharField(
        max_length=120,
        validators=[
            RegexValidator(
                regex=r'^[a-zA-Z0-9\s]+$',
                message='El nombre solo puede contener letras, números y espacios.'
            )
        ],
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ej: Sucursal Norte'})
    )
    ciudad = forms.CharField(
        validators=[
            RegexValidator(
                regex=r'^[a-zA-Z\s]+$',
                message='La ciudad solo puede contener letras y espacios.'
            )
        ],
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ej: Quito'})
    )
    telefono = forms.CharField(
        required=False,
        validators=[
            RegexValidator(
                regex=r'^\d+$',
                message='El teléfono solo puede contener dígitos.'
            )
        ],
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': '0987654321'})
    )
    direccion = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={'rows': 3, 'class': 'form-control', 'placeholder': 'Dirección completa'})
    )

    class Meta:
        model = Sucursal
        fields = ['nombre', 'ciudad', 'direccion', 'telefono']  # empresa NO está incluido

    def clean_telefono(self):
        telefono = self.cleaned_data.get('telefono')
        if telefono and len(telefono) != 10:
            raise forms.ValidationError('El teléfono debe tener exactamente 10 dígitos.')
        return telefono
# inventario/forms.py
from django import forms
from django.core.validators import RegexValidator, MinLengthValidator
from .models import Bodega, UnidadMedida, CategoriaProducto, SubcategoriaProducto
from empresa.models import Sucursal  # ajusta import

class BodegaForm(forms.ModelForm):
    nombre = forms.CharField(
        max_length=75,
        validators=[RegexValidator(r'^[a-zA-Z0-9\s]+$', 'Solo letras, números y espacios')],
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ej: Bodega Principal'})
    )
    tipo = forms.ChoiceField(
        choices=Bodega.TIPOS,
        required=True,
        initial='PRINCIPAL',
        widget=forms.Select(attrs={'class': 'form-control'}),
        label='Tipo de bodega'
    )
    class Meta:
        model = Bodega
        fields = ['nombre', 'tipo']

class UnidadMedidaForm(forms.ModelForm):
    nombre = forms.CharField(
        max_length=30,
        validators=[RegexValidator(r'^[a-zA-Z\s]+$', 'Solo letras y espacios')],
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ej: Kilogramo'})
    )
    abreviatura = forms.CharField(
        max_length=10,
        validators=[RegexValidator(r'^[a-zA-Z0-9]+$', 'Solo letras y números')],
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ej: kg'})
    )
    class Meta:
        model = UnidadMedida
        fields = ['nombre', 'abreviatura']

class CategoriaProductoForm(forms.ModelForm):
    nombre = forms.CharField(
        max_length=100,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ej: Electrónicos'})
    )
    descripcion = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={'rows': 3, 'class': 'form-control', 'placeholder': 'Descripción de la categoría'})
    )
    class Meta:
        model = CategoriaProducto
        fields = ['nombre', 'descripcion']

class SubcategoriaProductoForm(forms.ModelForm):
    categoria = forms.ModelChoiceField(
        queryset=CategoriaProducto.objects.filter(estado=True),
        required=True,
        widget=forms.Select(attrs={'class': 'form-control'}),
        label='Categoría padre'
    )
    nombre = forms.CharField(
        max_length=100,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ej: Laptops'})
    )
    descripcion = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={'rows': 3, 'class': 'form-control', 'placeholder': 'Descripción de la subcategoría'})
    )
    class Meta:
        model = SubcategoriaProducto
        fields = ['categoria', 'nombre', 'descripcion']
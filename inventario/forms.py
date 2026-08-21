from unicodedata import decimal
import re

from django import forms
from django.core.validators import RegexValidator, MinLengthValidator
from .models import Bodega
from teseracto.ortografia import validar_ortografia

class BodegaForm(forms.ModelForm):
    nombre = forms.CharField(
        max_length=75,
        validators=[RegexValidator(r'^[a-zA-Z0-9\s]+$', 'Solo letras, números y espacios')],
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ej: Bodega Principal'}),
        label='Nombre'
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

    # CREADA X
    def clean_nombre(self):
        nombre = self.cleaned_data.get('nombre')
        if nombre:
            nombre = nombre.strip().upper() 
            if Bodega.objects.filter(nombre=nombre).exclude(pk=self.instance.pk).exists():
                raise forms.ValidationError('Este nombre de Bodega ya existe.')
        return nombre


from django import forms
from django.core.validators import ValidationError
from .models import (
    Categoria, Marca, UnidadMedida, Producto,
    BodegaProducto
)
import re
from empresa.models import Sucursal, Empresa
from usuario.models import Proveedor, Cliente
from caja.models import Caja

def _campo_empresa(form, user):
    """Configura el campo empresa_id: combo para superusuarios, oculto con la
    empresa del empleado para el resto."""
    empresas = Empresa.objects.filter(estado=True).order_by('id')
    form.fields['empresa_id'] = forms.TypedChoiceField(
        coerce=int,
        required=False,
        label='Empresa',
        choices=[(e.id, e.nombre) for e in empresas],
        widget=forms.Select(attrs={'class': 'form-control'}),
    )
    es_super = user is not None and getattr(user, 'is_superuser', False)
    if es_super:
        if not form.initial.get('empresa_id') and empresas.exists():
            form.fields['empresa_id'].initial = empresas.first().id
    else:
        form.fields['empresa_id'].widget = forms.HiddenInput()
        if user is not None:
            try:
                empleado = getattr(user, 'empleado', None)
                if empleado and empleado.sucursal and empleado.sucursal.empresa_id:
                    form.fields['empresa_id'].initial = empleado.sucursal.empresa_id
            except Exception:
                pass

class CategoriaForm(forms.ModelForm):
    class Meta:
        model = Categoria
        fields = ['nombre', 'empresa_id']
        labels = {
            'nombre': 'Nombre',
            'empresa_id': 'Empresa',
        }
        widgets = {
            'nombre': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ej: Electrónicos'}),
        }

    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        _campo_empresa(self, self.user)

    # CREADA X
    def clean_nombre(self):
        nombre = self.cleaned_data.get('nombre')
        if nombre:
            nombre = nombre.strip().upper()
            if not re.match(r'^[a-zA-ZáéíóúÁÉÍÓÚñÑ0-9\s]+$', nombre):
                raise ValidationError('El nombre solo puede contener letras, números y espacios (sin signos especiales como #, $, %, etc.).')
            if Categoria.objects.filter(nombre=nombre).exclude(pk=self.instance.pk).exists():
                raise forms.ValidationError('Esta Categoría ya existe.')
        return nombre

class SubCategoriaForm(forms.ModelForm):
    class Meta:
        model = Categoria
        fields = ['categoria_padre', 'nombre', 'empresa_id']
        # Diccionario para agregar o cambiar el texto de las etiquetas
        labels = {  # CREADA X
            'categoria_padre': 'Categoría padre',
            'nombre': 'Nombre',
            'empresa_id': 'Empresa',
        }
        widgets = {
            'categoria_padre': forms.Select(attrs={'class': 'form-control'}),
            'nombre': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ej: Electrónicos'}),
        }

    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        _campo_empresa(self, self.user)

    def clean_nombre(self):
        nombre = self.cleaned_data.get('nombre')
        if nombre:
            nombre = nombre.strip().upper()
            if not re.match(r'^[a-zA-ZáéíóúÁÉÍÓÚñÑ0-9\s]+$', nombre):
                raise ValidationError('El nombre solo puede contener letras, números y espacios (sin signos especiales como #, $, %, etc.).')
            if Categoria.objects.filter(nombre=nombre).exclude(pk=self.instance.pk).exists():
                raise forms.ValidationError('Esta Subcategoría ya existe.')
        return nombre


class MarcaForm(forms.ModelForm):
    class Meta:
        model = Marca
        fields = ['nombre', 'empresa_id']
        labels = {
            'nombre': 'Nombre',
            'empresa_id': 'Empresa',
        }
        widgets = {
            'nombre': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ej: Samsung'}),
        }

    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        _campo_empresa(self, self.user)

    def clean_nombre(self):
        nombre = self.cleaned_data.get('nombre')
        import re
        if nombre:
            nombre = nombre.strip().upper()
            if not re.match(r'^[a-zA-ZáéíóúÁÉÍÓÚñÑ0-9\s]+$', nombre):
                raise forms.ValidationError('El nombre solo puede contener letras, números y espacios (sin signos especiales como #, $, %, etc.).')
            if Marca.objects.filter(nombre=nombre).exclude(pk=self.instance.pk).exists():
                raise forms.ValidationError('Esta Marca ya existe.')
        return nombre

class UnidadMedidaForm(forms.ModelForm):
    class Meta:
        model = UnidadMedida
        fields = ['nombre', 'abreviatura', 'empresa_id']
        labels = {
            'nombre': 'Nombre',
            'abreviatura': 'Abreviatura',
            'empresa_id': 'Empresa',
        }
        widgets = {
            'nombre': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ej: Kilogramo'}),
            'abreviatura': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ej: kg'}),
        }

    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        _campo_empresa(self, self.user)

    def clean_nombre(self):
        nombre = self.cleaned_data.get('nombre')
        import re
        if nombre:
            nombre = nombre.strip().upper()
            if not re.match(r'^[a-zA-ZáéíóúÁÉÍÓÚñÑ0-9\s]+$', nombre):
                raise forms.ValidationError('El nombre solo puede contener letras, números y espacios (sin signos especiales como #, $, %, etc.).')
            if UnidadMedida.objects.filter(nombre=nombre).exclude(pk=self.instance.pk).exists():
                raise forms.ValidationError('Esta Unidad de Medida ya existe.')
        return nombre

def _detectar_errores_ortografia(texto):
    errores = []
    palabras = texto.split()
    for palabra in palabras:
        p = palabra.upper()
        if len(p) < 3:
            continue
        for v in 'AEIOU':
            if re.search(v + '{3,}', p):
                errores.append('Triple vocal "' + v.lower() * 3 + '"')
        consonantes = re.findall(r'([^AEIOU])\1{2,}', p)
        for c in consonantes:
            errores.append('Triple consonante "' + c.lower() * 3 + '"')
    return errores

class ProductoForm(forms.ModelForm):
    class Meta:
        model = Producto
        fields = [
            'categoria', 'unidad_medida', 'marca', 'nombre', 'modelo',
            'descripcion', 'stock_minimo', 'stock_maximo',
            'tipo'
        ]
        # Diccionario para agregar o cambiar el texto de las etiquetas
        labels = {  # CREADA X
            'categoria': 'Categoría', 'unidad_medida' : 'Unidad medida', 'marca': 'Marca', 'nombre': 'Nombre',
            'modelo': 'Modelo', 'descripcion': 'Descripción', 'stock_minimo': 'Stock mínimo',
            'stock_maximo': 'Stock máximo', 'tipo': 'Tipo'
        }
        # Validación para stock (SOLO números enteros del 0 al 9)
        restrict_integer = {    # CREADA X
            'onkeypress': "return event.charCode >= 48 && event.charCode <= 57;"
        }
        widgets = {
            'categoria': forms.Select(attrs={'class': 'form-control'}),
            'unidad_medida': forms.Select(attrs={'class': 'form-control'}),
            'marca': forms.Select(attrs={'class': 'form-control'}),
            'nombre': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Nombre del producto'}),
            'modelo': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Modelo (opcional)'}),
            'descripcion': forms.Textarea(attrs={
                'class': 'form-control', 
                'rows': 3, 
                'placeholder': 'Descripción del producto',
                'style': 'resize: none;' # CREADA X
            }),
            'stock_minimo': forms.NumberInput(attrs={'class': 'form-control','step': '0.01', 'min': '0', **restrict_integer}), # EDIT X
            'stock_maximo': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'min': '0', **restrict_integer}), # EDIT X
            'tipo': forms.Select(attrs={'class': 'form-control'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

    def clean_stock_minimo(self):
        value = self.cleaned_data.get('stock_minimo')
        if value is not None and value < 0:
            raise forms.ValidationError('El stock mínimo no puede ser negativo.')
        return value

    def clean_stock_maximo(self):
        value = self.cleaned_data.get('stock_maximo')
        if value is not None and value < 0:
            raise forms.ValidationError('El stock máximo no puede ser negativo.')
        return value

    def clean(self):
        cleaned_data = super().clean()
        min_val = cleaned_data.get('stock_minimo')
        max_val = cleaned_data.get('stock_maximo')
        if min_val is not None and max_val is not None and min_val > max_val:
            raise forms.ValidationError('El stock mínimo no puede ser mayor que el stock máximo.')
        nombre = cleaned_data.get('nombre', '')
        if nombre:
            errores = _detectar_errores_ortografia(nombre)
            if errores:
                raise forms.ValidationError({
                    'nombre': 'Posible error de ortografía: ' + ', '.join(errores)
                })
        descripcion = cleaned_data.get('descripcion', '')
        if descripcion:
            errores = validar_ortografia(descripcion, 'descripción')
            if errores:
                raise forms.ValidationError({
                    'descripcion': 'La descripción parece tener faltas ortográficas: ' + '; '.join(errores)
                })
        return cleaned_data

    def save(self, commit=True):
        instance = super().save(commit=False)
        if not instance.pk:
            instance.codigo = instance.generar_codigo()
        if commit:
            instance.save()
        return instance

class ProductoPreciosForm(forms.ModelForm):
    class Meta:
        model = Producto
        fields = [
            'precio_compra', 'porcentaje_cliente', 'precio_venta_cliente',
            'porcentaje_distribuidor', 'precio_venta_distribuidor',
            'porcentaje_promocion', 'precio_venta_promocion'
        ]
        # JS que permite números (48-57) o un único punto (46) si no está ya en el texto
        restrict_input = {  # CREADA X
            'onkeypress': (
                "return (event.charCode >= 48 && event.charCode <= 57) || "
                "(event.charCode == 46 && !this.value.includes('.'));"
            )
        }
        widgets = {
            'precio_compra': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'min': '0', **restrict_input}), # EDIT X
            'porcentaje_cliente': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'min': '0', **restrict_input}), # EDIT X
            'precio_venta_cliente': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'min': '0', **restrict_input}), # EDIT X
            'porcentaje_distribuidor': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'min': '0', **restrict_input}), # EDIT X
            'precio_venta_distribuidor': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'min': '0', **restrict_input}), # EDIT X
            'porcentaje_promocion': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'min': '0', **restrict_input}), # EDIT X
            'precio_venta_promocion': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'min': '0', **restrict_input}), # EDIT X
        }

    def clean_precio_compra(self):
        value = self.cleaned_data.get('precio_compra')
        if value is not None and value < 0:
            raise forms.ValidationError('El precio de compra no puede ser negativo.')
        return value

    def clean_porcentaje_cliente(self):
        value = self.cleaned_data.get('porcentaje_cliente')
        if value is not None and value < 0:
            raise forms.ValidationError('El porcentaje cliente no puede ser negativo.')
        return value

    def clean_precio_venta_cliente(self):
        value = self.cleaned_data.get('precio_venta_cliente')
        if value is not None and value < 0:
            raise forms.ValidationError('El precio venta cliente no puede ser negativo.')
        return value

    def clean_porcentaje_distribuidor(self):
        value = self.cleaned_data.get('porcentaje_distribuidor')
        if value is not None and value < 0:
            raise forms.ValidationError('El porcentaje distribuidor no puede ser negativo.')
        return value

    def clean_precio_venta_distribuidor(self):
        value = self.cleaned_data.get('precio_venta_distribuidor')
        if value is not None and value < 0:
            raise forms.ValidationError('El precio venta distribuidor no puede ser negativo.')
        return value

    def clean_porcentaje_promocion(self):
        value = self.cleaned_data.get('porcentaje_promocion')
        if value is not None and value < 0:
            raise forms.ValidationError('El porcentaje promoción no puede ser negativo.')
        return value

    def clean_precio_venta_promocion(self):
        value = self.cleaned_data.get('precio_venta_promocion')
        if value is not None and value < 0:
            raise forms.ValidationError('El precio venta promoción no puede ser negativo.')
        return value



from django import forms
from .models import BodegaProducto, Producto, Sucursal
from decimal import Decimal

class BodegaProductoForm(forms.ModelForm):
    producto = forms.ModelChoiceField(
        queryset=Producto.objects.filter(estado=True),
        widget=forms.Select(attrs={'class': 'form-control'}),
        label='Producto',
        required=True
    )
    stock = forms.IntegerField(
        widget=forms.NumberInput(attrs={'class': 'form-control', 'step': '1', 'min': '0'}),
        label='Stock',
        required=False
    )
    aplicar_incremento = forms.BooleanField(
        required=False,
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input', 'id': 'id_aplicar_incremento'}),
        label='Aplicar incremento (% ganancia)'
    )

    class Meta:
        model = BodegaProducto
        fields = ['stock']
        widgets = {
            'stock': forms.NumberInput(attrs={'class': 'form-control', 'step': '1', 'min': '0'}),
        }

    def __init__(self, *args, **kwargs):
        self.bodega_instance = kwargs.pop('bodega', None)
        self.producto_instance = kwargs.pop('producto', None)
        super().__init__(*args, **kwargs)

        if self.bodega_instance and not self.producto_instance:
            asignados = BodegaProducto.objects.filter(
                bodega_id=self.bodega_instance.id
            ).values_list('producto_id', flat=True)
            self.fields['producto'].queryset = Producto.objects.filter(estado=True).exclude(id__in=asignados)

        if self.producto_instance:
            self.fields['producto'].initial = self.producto_instance.id
            self.fields['producto'].disabled = True

        for field in ['precio_compra', 'porcentaje_cliente', 'precio_venta_cliente',
                      'porcentaje_distribuidor', 'precio_venta_distribuidor',
                      'porcentaje_promocion', 'precio_venta_promocion']:
            self.fields[field] = forms.DecimalField(
                widget=forms.HiddenInput(),
                required=False
            )
    
    def save(self, commit=True, producto=None, empresa=None, costo_produccion=0, porcentaje_ganancia=0, aplicar_incremento=False):
        instance = super().save(commit=False)
        
        if self.bodega_instance:
            instance.bodega_id = self.bodega_instance.id
        if producto:
            instance.producto_id = producto.id

        precio_compra_base = Decimal(producto.precio_compra or 0)
        precio_cliente_base = Decimal(producto.precio_venta_cliente or 0)
        precio_dist_base = Decimal(producto.precio_venta_distribuidor or 0)
        precio_promo_base = Decimal(producto.precio_venta_promocion or 0)

        precio_compra_final = precio_compra_base

        costo_produccion = Decimal(costo_produccion or 0)
        if costo_produccion > 0:
            precio_cliente_final = precio_cliente_base + costo_produccion
            precio_dist_final = precio_dist_base + costo_produccion
            precio_promo_final = precio_promo_base + costo_produccion
        else:
            precio_cliente_final = precio_cliente_base
            precio_dist_final = precio_dist_base
            precio_promo_final = precio_promo_base

        if precio_compra_final > 0:
            porc_cliente_final = ((precio_cliente_final / precio_compra_final) - 1) * 100
            porc_dist_final = ((precio_dist_final / precio_compra_final) - 1) * 100
            porc_promo_final = ((precio_promo_final / precio_compra_final) - 1) * 100
        else:
            porc_cliente_final = Decimal(0)
            porc_dist_final = Decimal(0)
            porc_promo_final = Decimal(0)

        if aplicar_incremento and porcentaje_ganancia > 0:
            porcentaje_ganancia = Decimal(porcentaje_ganancia)
            porc_cliente_final = porc_cliente_final + porcentaje_ganancia
            porc_dist_final = porc_dist_final + porcentaje_ganancia
            porc_promo_final = porc_promo_final + porcentaje_ganancia

            precio_cliente_final = precio_compra_final * (1 + porc_cliente_final / 100)
            precio_dist_final = precio_compra_final * (1 + porc_dist_final / 100)
            precio_promo_final = precio_compra_final * (1 + porc_promo_final / 100)

        instance.precio_compra = round(precio_compra_final, 2)
        instance.precio_venta_cliente = round(precio_cliente_final, 2)
        instance.precio_venta_distribuidor = round(precio_dist_final, 2)
        instance.precio_venta_promocion = round(precio_promo_final, 2)
        instance.porcentaje_cliente = round(porc_cliente_final, 2)
        instance.porcentaje_distribuidor = round(porc_dist_final, 2)
        instance.porcentaje_promocion = round(porc_promo_final, 2)

        if commit:
            instance.save()
        return instance
    

from django import forms
from .models import Compra, DetallePagoCompra
from usuario.models import Proveedor
from .models import Bodega
from django.utils import timezone

class CompraCreateForm(forms.ModelForm):
    proveedor_id = forms.ModelChoiceField(
        queryset=Proveedor.objects.none(),
        widget=forms.Select(attrs={'class': 'form-control', 'id': 'id_proveedor'}),
        required=True,
        label='Proveedor',
        empty_label='Seleccione un proveedor',
    )
    proforma = forms.FileField(
        required=False,
        widget=forms.ClearableFileInput(attrs={'id': 'id_proforma'}),
        label='Proforma (opcional)'
    )

    def clean_proforma(self):
        archivo = self.cleaned_data.get('proforma')
        if archivo:
            es_pdf = (archivo.name or '').lower().endswith('.pdf') and archivo.content_type == 'application/pdf'
            if not es_pdf:
                raise forms.ValidationError('Solo se permiten archivos PDF.')
            if archivo.size > 20 * 1024 * 1024:
                raise forms.ValidationError('El PDF no puede superar los 20MB.')
        return archivo

    class Meta:
        model = Compra
        fields = ['fecha_documento']
        widgets = {
            'fecha_documento': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}, format='%Y-%m-%d'),
        }

    def __init__(self, *args, **kwargs):
        user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        if user:
            empresa_id = None
            try:
                empleado = user.empleado
                if empleado and empleado.sucursal:
                    empresa_id = empleado.sucursal.empresa_id
            except Exception:
                pass
            if empresa_id:
                self.fields['proveedor_id'].queryset = Proveedor.objects.filter(
                    estado=True, empresa_id=empresa_id
                )
            else:
                self.fields['proveedor_id'].queryset = Proveedor.objects.filter(estado=True)
        self.fields['fecha_documento'].widget.attrs['min'] = timezone.localdate().isoformat()
        if not self.instance.pk and not self.is_bound:
            self.fields['fecha_documento'].initial = timezone.localdate()


class AutorizarCompraForm(forms.Form):
    """Formulario para autorizar: el administrador ingresa el número de autorización (opcional)."""
    numero_autorizacion = forms.CharField(
        max_length=255,
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Ej: 001-001-000000123 (opcional)',
        }),
        label='Número de autorización',
    )


class PagarCompraForm(forms.Form):
    monto = forms.DecimalField(
        max_digits=12, decimal_places=2,
        widget=forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'min': '0.01'}),
        label='Monto a pagar'
    )
    forma_pago = forms.ChoiceField(
        choices=DetallePagoCompra.FORMA_CHOICES,
        widget=forms.Select(attrs={'class': 'form-control'}),
        label='Forma de pago'
    )
    descripcion = forms.CharField(
        max_length=200, required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Descripción (opcional)'}),
        label='Descripción'
    )

    def clean_descripcion(self):
        descripcion = self.cleaned_data.get('descripcion')
        errores = validar_ortografia(descripcion, 'descripción')
        if errores:
            raise forms.ValidationError('La descripción parece tener faltas ortográficas: ' + '; '.join(errores))
        return descripcion


class RecibirCompraForm(forms.Form):
    pass

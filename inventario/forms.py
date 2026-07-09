# inventario/forms.py
from unicodedata import decimal

from django import forms
from django.core.validators import RegexValidator, MinLengthValidator
from .models import Bodega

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


from django import forms
from django.core.validators import ValidationError
from .models import (
    Categoria, Marca, UnidadMedida, Producto,
    Compra, CompraDetalle, DetallePagoCompra,
    Venta, VentaDetalle, Pago, DetallePago,
    BodegaProducto
)
import re
from empresa.models import Sucursal, Empresa
from usuario.models import Proveedor, Cliente
from caja.models import Caja

class CategoriaForm(forms.ModelForm):
    class Meta:
        model = Categoria
        fields = ['nombre', 'descripcion']
        widgets = {
            'nombre': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ej: Electrónicos'}),
            'descripcion': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Descripción de la categoría'}),
        }

    def clean_nombre(self):
        nombre = self.cleaned_data.get('nombre')
        if not re.match(r'^[a-zA-ZáéíóúÁÉÍÓÚñÑ0-9\s]+$', nombre):
            raise ValidationError('El nombre solo puede contener letras, números y espacios (sin signos especiales como #, $, %, etc.).')
        return nombre

class SubCategoriaForm(forms.ModelForm):
    class Meta:
        model = Categoria
        fields = ['categoria_padre', 'nombre', 'descripcion']
        widgets = {
            'categoria_padre': forms.Select(attrs={'class': 'form-control'}),
            'nombre': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ej: Electrónicos'}),
            'descripcion': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Descripción de la categoría'}),
        }

    def clean_nombre(self):
        nombre = self.cleaned_data.get('nombre')
        if not re.match(r'^[a-zA-ZáéíóúÁÉÍÓÚñÑ0-9\s]+$', nombre):
            raise ValidationError('El nombre solo puede contener letras, números y espacios (sin signos especiales como #, $, %, etc.).')
        return nombre


class MarcaForm(forms.ModelForm):
    class Meta:
        model = Marca
        fields = ['nombre', 'descripcion']
        widgets = {
            'nombre': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ej: Samsung'}),
            'descripcion': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Descripción de la marca'}),
        }

    def clean_nombre(self):
        nombre = self.cleaned_data.get('nombre')
        import re
        if not re.match(r'^[a-zA-ZáéíóúÁÉÍÓÚñÑ0-9\s]+$', nombre):
            raise forms.ValidationError('El nombre solo puede contener letras, números y espacios (sin signos especiales como #, $, %, etc.).')
        return nombre

class UnidadMedidaForm(forms.ModelForm):
    class Meta:
        model = UnidadMedida
        fields = ['nombre', 'abreviatura']
        widgets = {
            'nombre': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ej: Kilogramo'}),
            'abreviatura': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ej: kg'}),
        }

    def clean_nombre(self):
        nombre = self.cleaned_data.get('nombre')
        import re
        if not re.match(r'^[a-zA-ZáéíóúÁÉÍÓÚñÑ0-9\s]+$', nombre):
            raise forms.ValidationError('El nombre solo puede contener letras, números y espacios (sin signos especiales como #, $, %, etc.).')
        return nombre

class ProductoForm(forms.ModelForm):
    empresa = forms.ModelChoiceField(
        queryset=Empresa.objects.filter(estado=True),
        widget=forms.Select(attrs={'class': 'form-control'}),
        label='Empresa',
        empty_label='Seleccione una empresa'
    )

    class Meta:
        model = Producto
        fields = [
            'categoria', 'unidad_medida', 'marca', 'nombre', 'modelo',
            'descripcion', 'stock_minimo', 'stock_maximo', 'empresa',
            'tipo'
        ]
        widgets = {
            'categoria': forms.Select(attrs={'class': 'form-control'}),
            'unidad_medida': forms.Select(attrs={'class': 'form-control'}),
            'marca': forms.Select(attrs={'class': 'form-control'}),
            'nombre': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Nombre del producto'}),
            'modelo': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Modelo (opcional)'}),
            'descripcion': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Descripción del producto'}),
            'stock_minimo': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'min': '0'}),
            'stock_maximo': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'min': '0'}),
            'tipo': forms.Select(attrs={'class': 'form-control'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['empresa'].queryset = Empresa.objects.filter(estado=True)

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
        widgets = {
            'precio_compra': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'min': '0'}),
            'porcentaje_cliente': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'min': '0'}),
            'precio_venta_cliente': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'min': '0'}),
            'porcentaje_distribuidor': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'min': '0'}),
            'precio_venta_distribuidor': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'min': '0'}),
            'porcentaje_promocion': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'min': '0'}),
            'precio_venta_promocion': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'min': '0'}),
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

        # Excluir productos ya asignados a esta bodega
        if self.bodega_instance and not self.producto_instance:
            asignados = BodegaProducto.objects.filter(
                bodega_id=self.bodega_instance.id
            ).values_list('producto_id', flat=True)
            self.fields['producto'].queryset = Producto.objects.filter(estado=True).exclude(id__in=asignados)

        # Si se pasa un producto fijo, deshabilitar el campo
        if self.producto_instance:
            self.fields['producto'].initial = self.producto_instance.id
            self.fields['producto'].disabled = True

        # Ocultar campos de precios (se calculan automáticamente)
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

        # --- Valores base del producto (sin modificar precio_compra) ---
        precio_compra_base = Decimal(producto.precio_compra or 0)
        precio_cliente_base = Decimal(producto.precio_venta_cliente or 0)
        precio_dist_base = Decimal(producto.precio_venta_distribuidor or 0)
        precio_promo_base = Decimal(producto.precio_venta_promocion or 0)
        porc_cliente_base = Decimal(producto.porcentaje_cliente or 0)
        porc_dist_base = Decimal(producto.porcentaje_distribuidor or 0)
        porc_promo_base = Decimal(producto.porcentaje_promocion or 0)

        # --- El precio de compra siempre es el base (no se modifica) ---
        precio_compra_final = precio_compra_base

        if aplicar_incremento and porcentaje_ganancia > 0:
            # Con check: sumar porcentaje_ganancia a los porcentajes base
            porc_cliente_final = porc_cliente_base + Decimal(porcentaje_ganancia)
            porc_dist_final = porc_dist_base + Decimal(porcentaje_ganancia)
            porc_promo_final = porc_promo_base + Decimal(porcentaje_ganancia)

            # Recalcular precios de venta con los nuevos porcentajes usando precio_compra_base
            precio_cliente_final = precio_compra_final * (1 + porc_cliente_final / 100)
            precio_dist_final = precio_compra_final * (1 + porc_dist_final / 100)
            precio_promo_final = precio_compra_final * (1 + porc_promo_final / 100)
        else:
            # Sin check: mantener precios de venta base y recalcular porcentajes (por si acaso)
            precio_cliente_final = precio_cliente_base
            precio_dist_final = precio_dist_base
            precio_promo_final = precio_promo_base

            # Recalcular porcentajes a partir de los precios base (opcional, pero consistente)
            if precio_compra_final > 0:
                porc_cliente_final = ((precio_cliente_final / precio_compra_final) - 1) * 100
                porc_dist_final = ((precio_dist_final / precio_compra_final) - 1) * 100
                porc_promo_final = ((precio_promo_final / precio_compra_final) - 1) * 100
            else:
                porc_cliente_final = porc_cliente_base
                porc_dist_final = porc_dist_base
                porc_promo_final = porc_promo_base

        # Asignar valores finales a la instancia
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


# ========== COMPRA ==========
class CompraForm(forms.ModelForm):
    proveedor = forms.ModelChoiceField(
        queryset=Proveedor.objects.none(),
        widget=forms.Select(attrs={'class': 'form-control'}),
        label='Proveedor',
        empty_label='Seleccione un proveedor'
    )
    bodega = forms.ModelChoiceField(
        queryset=Sucursal.objects.filter(estado=True),
        widget=forms.Select(attrs={'class': 'form-control'}),
        label='Bodega'
    )

    class Meta:
        model = Compra
        fields = [
            'proveedor', 'bodega', 'fecha_contable', 'fecha_documento',
            'numero_autorizacion', 'forma_pago', 'numero_cuotas',
            'porcentaje_interes', 'descuento',  # 'observacion' eliminado
        ]
        widgets = {
            'fecha_contable': forms.DateTimeInput(attrs={'class': 'form-control', 'type': 'datetime-local'}),
            'fecha_documento': forms.DateTimeInput(attrs={'class': 'form-control', 'type': 'datetime-local'}),
            'numero_autorizacion': forms.TextInput(attrs={'class': 'form-control'}),
            'forma_pago': forms.Select(attrs={'class': 'form-control'}, choices=[('CONTADO', 'Contado'), ('CREDITO', 'Crédito')]),
            'numero_cuotas': forms.NumberInput(attrs={'class': 'form-control'}),
            'porcentaje_interes': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'descuento': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['proveedor'].queryset = Proveedor.objects.filter(estado=True)


class CompraDetalleForm(forms.ModelForm):
    class Meta:
        model = CompraDetalle
        fields = ['producto_id', 'nombre_producto', 'cantidad', 'precio', 'detalles']
        widgets = {
            'producto_id': forms.NumberInput(attrs={'class': 'form-control'}),
            'nombre_producto': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Nombre del producto'}),
            'cantidad': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'precio': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'detalles': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
        }


class DetallePagoCompraForm(forms.ModelForm):
    class Meta:
        model = DetallePagoCompra
        fields = ['numero_cuota', 'forma_pago', 'monto', 'descripcion']
        widgets = {
            'numero_cuota': forms.NumberInput(attrs={'class': 'form-control'}),
            'forma_pago': forms.Select(attrs={'class': 'form-control'}, choices=[('EFECTIVO', 'Efectivo'), ('TRANSFERENCIA', 'Transferencia'), ('CHEQUE', 'Cheque')]),
            'monto': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'descripcion': forms.TextInput(attrs={'class': 'form-control'}),
        }


# ========== VENTA ==========
class VentaForm(forms.ModelForm):
    cliente = forms.ModelChoiceField(
        queryset=Cliente.objects.none(),
        widget=forms.Select(attrs={'class': 'form-control'}),
        label='Cliente',
        empty_label='Seleccione un cliente'
    )
    caja = forms.ModelChoiceField(
        queryset=Caja.objects.none(),
        widget=forms.Select(attrs={'class': 'form-control'}),
        label='Caja',
        empty_label='Seleccione una caja'
    )
    bodega = forms.ModelChoiceField(
        queryset=Sucursal.objects.filter(estado=True),
        widget=forms.Select(attrs={'class': 'form-control'}),
        label='Bodega'
    )

    class Meta:
        model = Venta
        fields = [
            'cliente', 'caja', 'bodega', 'fecha',
            'numero_comprobante', 'forma_pago', 'numero_cuotas',
            'porcentaje_interes', 'entrada', 'descuento',
            'archivo_contrato'
        ]
        widgets = {
            'fecha': forms.DateTimeInput(attrs={'class': 'form-control', 'type': 'datetime-local'}),
            'numero_comprobante': forms.TextInput(attrs={'class': 'form-control'}),
            'forma_pago': forms.Select(attrs={'class': 'form-control'}, choices=[('CONTADO', 'Contado'), ('CREDITO', 'Crédito')]),
            'numero_cuotas': forms.NumberInput(attrs={'class': 'form-control'}),
            'porcentaje_interes': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'entrada': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'descuento': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'archivo_contrato': forms.FileInput(attrs={'class': 'form-control'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['cliente'].queryset = Cliente.objects.filter(estado=True)
        self.fields['caja'].queryset = Caja.objects.filter(estado=True)


class VentaDetalleForm(forms.ModelForm):
    class Meta:
        model = VentaDetalle
        fields = ['producto_id', 'nombre_producto', 'cantidad', 'precio_venta', 'detalles']
        widgets = {
            'producto_id': forms.NumberInput(attrs={'class': 'form-control'}),
            'nombre_producto': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Nombre del producto'}),
            'cantidad': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'precio_venta': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'detalles': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
        }


class PagoForm(forms.ModelForm):
    class Meta:
        model = Pago
        fields = ['forma_pago', 'numero_cuotas', 'porcentaje_interes', 'entrada', 'monto_cuota', 'monto_pago_total', 'archivo_contrato']
        widgets = {
            'forma_pago': forms.Select(attrs={'class': 'form-control'}, choices=[('EFECTIVO', 'Efectivo'), ('TRANSFERENCIA', 'Transferencia'), ('CHEQUE', 'Cheque')]),
            'numero_cuotas': forms.NumberInput(attrs={'class': 'form-control'}),
            'porcentaje_interes': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'entrada': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'monto_cuota': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'monto_pago_total': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'archivo_contrato': forms.FileInput(attrs={'class': 'form-control'}),
        }


class DetallePagoForm(forms.ModelForm):
    class Meta:
        model = DetallePago
        fields = ['numero_cuota', 'forma_pago', 'monto', 'descripcion', 'fecha_pago']
        widgets = {
            'numero_cuota': forms.NumberInput(attrs={'class': 'form-control'}),
            'forma_pago': forms.Select(attrs={'class': 'form-control'}, choices=[('E', 'Efectivo'), ('T', 'Transferencia'), ('C', 'Cheque')]),
            'monto': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'descripcion': forms.TextInput(attrs={'class': 'form-control'}),
            'fecha_pago': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
        }
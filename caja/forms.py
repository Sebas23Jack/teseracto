from django import forms
from .models import Caja, CajaMovimiento, InstitucionFinanciera

class CajaCreateForm(forms.ModelForm):
    class Meta:
        model = Caja
        fields = ['nombre']
        labels = {'nombre': 'Nombre'}
        widgets = {
            'nombre': forms.TextInput(attrs={
                'class': 'form-control', 
                'placeholder': 'Ingrese el nombre de la caja',
                }),
        }

    # CREADA X
    def clean_nombre(self):
        nombre = self.cleaned_data.get('nombre')
        if nombre and Caja.objects.filter(nombre=nombre).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError('Este nombre de Caja ya existe.')
        return nombre

class CajaEditForm(forms.ModelForm):
    class Meta:
        model = Caja
        fields = ['nombre', 'efectivo', 'transferencia', 'cheque']
        # JS que permite números (48-57) o un único punto (46) si no está ya en el texto
        restrict_input = {  # CREADA X
            'onkeypress': (
                "return (event.charCode >= 48 && event.charCode <= 57) || "
                "(event.charCode == 46 && !this.value.includes('.'));"
            )
        }
        widgets = {
            'nombre': forms.TextInput(attrs={
                'class': 'form-control'
                }),
            'efectivo': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', **restrict_input}), # EDIT X
            'transferencia': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', **restrict_input}), # EDIT X
            'cheque': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', **restrict_input}), # EDIT X
        }

    # CREADA X
    def clean_nombre(self):
        nombre = self.cleaned_data.get('nombre')
        if nombre:
            nombre = nombre.strip().upper() 
            if Caja.objects.filter(nombre=nombre).exclude(pk=self.instance.pk).exists():
                raise forms.ValidationError('Este nombre de Caja ya existe.')
        return nombre

    def save(self, commit=True):
        instance = super().save(commit=False)
        instance.monto_total = (instance.efectivo or 0) + (instance.transferencia or 0) + (instance.cheque or 0)
        if commit:
            instance.save()
        return instance


class MovimientoForm(forms.ModelForm):
    tipo = forms.ChoiceField(
        choices=[
            ('RETIRO', 'Retiro'),
            ('DEPOSITO', 'Depósito'),
            ('COMPRA', 'Compra'),
            ('OTRO', 'Otro'),
        ],
        widget=forms.Select(attrs={'class': 'form-control'}),
        label='Tipo de movimiento'
    )
    
    forma_pago = forms.ChoiceField(
        choices=[('EFECTIVO', 'Efectivo'), ('TRANSFERENCIA', 'Transferencia'), ('CHEQUE', 'Cheque')],
        widget=forms.Select(attrs={'class': 'form-control'}),
        label='Forma de pago'
    )
    
    institucion_financiera = forms.ModelChoiceField(
        queryset=InstitucionFinanciera.objects.filter(estado=True),
        required=False,
        widget=forms.Select(attrs={'class': 'form-control'}),
        label='Institución financiera (opcional)'
    )

    class Meta:
        model = CajaMovimiento
        fields = ['tipo', 'motivo', 'detalle', 'monto', 'forma_pago', 'institucion_financiera']
        widgets = {
            'motivo': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ej: Compra de insumos'}),
            'detalle': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Detalle (opcional)'}),
            'monto': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['detalle'].required = False

    def clean_monto(self):
        monto = self.cleaned_data.get('monto')
        if monto is None or monto <= 0:
            raise forms.ValidationError('El monto debe ser mayor a cero.')
        return monto

class ArqueoForm(forms.Form):
    monto_fisico = forms.DecimalField(
        max_digits=12,
        decimal_places=2,
        widget=forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
        label='Monto físico en efectivo'
    )
    monto_fisico_cheque = forms.DecimalField(
        max_digits=12,
        decimal_places=2,
        widget=forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
        label='Monto físico en cheque'
    )
    monto_fisico_transferencia = forms.DecimalField(
        max_digits=12,
        decimal_places=2,
        widget=forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
        label='Monto físico en transferencia'
    )

    def clean_monto_fisico(self):
        monto = self.cleaned_data.get('monto_fisico')
        if monto is None or monto < 0:
            raise forms.ValidationError('El monto no puede ser negativo.')
        return monto

    def clean_monto_fisico_cheque(self):
        monto = self.cleaned_data.get('monto_fisico_cheque')
        if monto is None or monto < 0:
            raise forms.ValidationError('El monto no puede ser negativo.')
        return monto

    def clean_monto_fisico_transferencia(self):
        monto = self.cleaned_data.get('monto_fisico_transferencia')
        if monto is None or monto < 0:
            raise forms.ValidationError('El monto no puede ser negativo.')
        return monto

class CierreForm(forms.Form):
    monto_fisico = forms.DecimalField(
        max_digits=12,
        decimal_places=2,
        widget=forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
        label='Monto físico en efectivo'
    )

    def clean_monto_fisico(self):
        monto = self.cleaned_data.get('monto_fisico')
        if monto is None or monto < 0:
            raise forms.ValidationError('El monto no puede ser negativo.')
        return monto
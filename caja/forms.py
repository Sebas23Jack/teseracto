# forms.py
from django import forms
from django.core.validators import RegexValidator, MinValueValidator
from .models import Caja
from usuario.models import Empleado

class CajaForm(forms.ModelForm):
    nombre = forms.CharField(
        max_length=100,
        validators=[
            RegexValidator(
                regex=r'^[a-zA-Z0-9\s]+$',
                message='El nombre solo puede contener letras, números y espacios.'
            )
        ],
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ej: Caja Principal'})
    )
    empleado = forms.ModelChoiceField(
        queryset=Empleado.objects.filter(estado=True, groups__name='Vendedor').order_by('first_name', 'last_name'),
        required=True,
        widget=forms.Select(attrs={'class': 'form-control'}),
        label='Empleado asignado',
        help_text='Seleccione el empleado que usará esta caja.'
    )
    monto_actual = forms.DecimalField(
        max_digits=12,
        decimal_places=2,
        required=False,
        initial=0,
        widget=forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
        validators=[MinValueValidator(0)],
        help_text='Monto inicial en la caja (opcional).'
    )

    class Meta:
        model = Caja
        fields = ['nombre', 'empleado', 'monto_actual']

    def clean_monto_actual(self):
        monto = self.cleaned_data.get('monto_actual')
        if monto is None:
            return 0
        if monto < 0:
            raise forms.ValidationError('El monto actual no puede ser negativo.')
        return monto
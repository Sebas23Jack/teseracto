# ventas/forms.py
from django import forms
from ventas.models import Venta


class VentaForm(forms.ModelForm):
    es_proforma = forms.BooleanField(
        required=False,
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input', 'id': 'id_es_proforma'}),
        label='Marcar como proforma (solo genera PDF, sin afectar stock ni caja)'
    )

    class Meta:
        model = Venta
        fields = ['tipo_venta', 'metodo_pago', 'observacion']
        labels = {
            'tipo_venta': 'Tipo de venta',
            'metodo_pago': 'Método de pago',
            'observacion': 'Observaciones',
        }
        widgets = {
            'tipo_venta': forms.Select(attrs={'class': 'form-control', 'id': 'id_tipo_venta'}),
            'metodo_pago': forms.Select(attrs={'class': 'form-control', 'id': 'id_metodo_pago'}),
            'observacion': forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': 'Observaciones'}),
        }

from django import forms
from django.core.validators import RegexValidator
from empresa.models import Empresa, Sucursal, Localidad, Configuracion, ConfiguracionEmpresa


def validar_identificacion_ecuatoriana(identificacion):
    identificacion = str(identificacion)
    if not identificacion.isdigit() or len(identificacion) != 10:
        return False
    excepciones_invalidas = {
        "1616161616", "9999999999", "0000000000",
        "1111111111", "2222222222", "3333333333",
        "4444444444", "5555555555", "6666666666",
        "7777777777", "8888888888"
    }
    if identificacion in excepciones_invalidas:
        return False
    provincia = int(identificacion[:2])
    if not ((1 <= provincia <= 24) or provincia == 30):
        return False
    if int(identificacion[2]) > 5:
        return False
    suma = 0
    for i in range(9):
        d = int(identificacion[i])
        if i % 2 == 0:
            d *= 2
            if d > 9:
                d -= 9
        suma += d
    verificador = (10 - (suma % 10)) % 10
    return verificador == int(identificacion[9])

class EmpresaForm(forms.ModelForm):
    nombre = forms.CharField(
        max_length=30,
        validators=[
            RegexValidator(
                regex=r'^[a-zA-Z\s]+$',
                message='El nombre solo puede contener letras y espacios.'
            )
        ],
        widget=forms.TextInput(attrs={
            'class': 'form-control', 
            'placeholder': 'Nombre de la empresa'
            })
    )
    ruc = forms.CharField(
        required=True,
        max_length=13,
        label='RUC',
        validators=[
            RegexValidator(
                regex=r'^\d+$',
                message='El RUC solo puede contener dígitos.'
            )
        ],
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': '0912345675001'})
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
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': '0999999999'}),
        label='Teléfono' # CREADA X
    )
    email = forms.EmailField(
        required=False,
        label='Correo electrónico',
        widget=forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'correo@empresa.com'})
    )
    direccion = forms.CharField(
        max_length=200,
        required=False,
        widget=forms.Textarea(attrs={'rows': 3, 'class': 'form-control', 'placeholder': 'Dirección completa'}),
        label='Dirección' # CREADA X
    )
    logo = forms.ImageField(
        required=False,
        widget=forms.FileInput(attrs={
            'class': 'form-control-file', 
            'accept': 'image/png, image/jpeg, image/jpg' # EDIT X
            })
    )

    class Meta:
        model = Empresa
        fields = ['nombre', 'ruc', 'telefono', 'email', 'direccion', 'logo']
        labels = {
            'nombre': 'Nombre',
            'ruc': 'RUC',
            'telefono': 'Teléfono',
            'email': 'Correo electrónico',
            'direccion': 'Dirección',
            'logo': 'Logo',
        }

    # CREADA X
    def clean_nombre(self):
        nombre = self.cleaned_data.get('nombre')
        if nombre:
            nombre = nombre.strip().upper() 
            if Empresa.objects.filter(nombre=nombre).exclude(pk=self.instance.pk).exists():
                raise forms.ValidationError('Este nombre de Empresa ya existe.')
        return nombre

    def clean_ruc(self):
        ruc = self.cleaned_data.get('ruc')
        if ruc:
            ruc = ruc.strip()
            if len(ruc) != 13:
                raise forms.ValidationError('El RUC debe tener exactamente 13 dígitos.')
            if not validar_identificacion_ecuatoriana(ruc[:10]):
                raise forms.ValidationError('RUC inválido: los primeros 10 dígitos no corresponden a una identificación válida.')
        return ruc

    def clean_telefono(self):
        telefono = self.cleaned_data.get('telefono')
        if telefono and len(telefono) != 10:
            raise forms.ValidationError('El teléfono debe tener exactamente 10 dígitos.')
        return telefono

    def clean_logo(self):
        logo = self.cleaned_data.get('logo')
        if logo:
            if not logo.name.lower().endswith(('.png', '.jpg', '.jpeg')):
                raise forms.ValidationError('Solo se permiten imágenes PNG o JPG.')
            if logo.size > 5 * 1024 * 1024:
                raise forms.ValidationError('El logo no debe superar los 5 MB.')
        return logo

    def save(self, commit=True):
        instance = super().save(commit=False)
        if commit:
            instance.save()
            self.save_m2m()
        return instance
    
class SucursalForm(forms.ModelForm):
    nombre = forms.CharField(
        max_length=120,
        validators=[
            RegexValidator(
                regex=r'^[a-zA-Z0-9\s]+$',
                message='El nombre solo puede contener letras, números y espacios.'
            )
        ],
        widget=forms.TextInput(attrs={
            'class': 'form-control', 
            'placeholder': 'Ej: Sucursal Norte'
            })
    )
    provincia = forms.ModelChoiceField(
        queryset=Localidad.objects.filter(padre__isnull=True).order_by('nombre'),
        required=True,
        widget=forms.Select(attrs={'class': 'form-control', 'id': 'id_provincia'}),
        label='Provincia'
    )
    canton = forms.ModelChoiceField(
        queryset=Localidad.objects.filter(padre__padre__isnull=True).order_by('nombre'),
        required=True,
        widget=forms.Select(attrs={'class': 'form-control', 'id': 'id_canton'}),
        label='Cantón'
    )
    parroquia = forms.ModelChoiceField(
        queryset=Localidad.objects.filter(padre__padre__isnull=False).order_by('nombre'),
        required=False,
        widget=forms.Select(attrs={'class': 'form-control', 'id': 'id_parroquia'}),
        label='Parroquia'
    )
    telefono = forms.CharField(
        required=False,
        validators=[
            RegexValidator(
                regex=r'^\d+$',
                message='El teléfono solo puede contener dígitos.'
            )
        ],
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': '0987654321'}),
        label='Teléfono' # CREADA X
    )
    direccion = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={'rows': 3, 'class': 'form-control', 'placeholder': 'Dirección completa'}),
        label='Dirección' # CREADA X
    )

    class Meta:
        model = Sucursal
        fields = ['nombre', 'provincia', 'canton', 'parroquia', 'direccion', 'telefono']
        labels = {
            'nombre': 'Nombre',
            'provincia': 'Provincia',
            'canton': 'Cantón',
            'parroquia': 'Parroquia',
            'direccion': 'Dirección',
            'telefono': 'Teléfono',
        }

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
    def clean_nombre(self):
        nombre = self.cleaned_data.get('nombre')
        if nombre:
            nombre = nombre.strip().upper() 
            if Sucursal.objects.filter(nombre=nombre).exclude(pk=self.instance.pk).exists():
                raise forms.ValidationError('Este nombre de Sucursal ya existe.')
        return nombre

    def clean_telefono(self):
        telefono = self.cleaned_data.get('telefono')
        if telefono and len(telefono) != 10:
            raise forms.ValidationError('El teléfono debe tener exactamente 10 dígitos.')
        return telefono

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

class ConfiguracionForm(forms.ModelForm):
    class Meta:
        model = Configuracion
        fields = ['id_auxiliar', 'nombre', 'descripcion']
        labels = {
            'id_auxiliar': 'ID auxiliar',
            'nombre': 'Nombre',
            'descripcion': 'Descripción',
        }
        widgets = {
            'id_auxiliar': forms.NumberInput(attrs={'class': 'form-control'}),
            'nombre': forms.TextInput(attrs={
                'class': 'form-control', 
                'placeholder': 'Ej: Configuración de facturación'
                }),
            'descripcion': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ej: CFG_FACTURA'}),
            'estado': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }
    # CREADA X
    def clean_nombre(self):
        nombre = self.cleaned_data.get('nombre')
        if nombre:
            nombre = nombre.strip().upper() 
            if Configuracion.objects.filter(nombre=nombre).exclude(pk=self.instance.pk).exists():
                raise forms.ValidationError('Esta configuración ya existe.')
        return nombre


from caja.models import Caja

class AsignarCajaSucursalForm(forms.Form):
    caja = forms.ModelChoiceField(
        queryset=Caja.objects.filter(sucursal_codigo__isnull=True, estado=True),
        required=True,
        widget=forms.Select(attrs={'class': 'form-control'}),
        label='Seleccione una caja disponible'
    )

    def __init__(self, *args, **kwargs):
        sucursal_codigo = kwargs.pop('sucursal_codigo', None)
        super().__init__(*args, **kwargs)
        if sucursal_codigo:
            self.fields['caja'].queryset = Caja.objects.filter(
                sucursal_codigo__isnull=True, estado=True
            )


class AsignacionConfiguracionForm(forms.Form):
    configuracion = forms.ModelChoiceField(
        queryset=Configuracion.objects.none(),
        required=True,
        widget=forms.Select(attrs={'class': 'form-control'}),
        label='Configuración'
    )
    valor = forms.CharField(
        required=True,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ingrese el valor'}),
        label='Valor'
    )

    def __init__(self, *args, **kwargs):
        empresa_id = kwargs.pop('empresa_id', None)
        current_config_id = kwargs.pop('current_config_id', None)
        super().__init__(*args, **kwargs)

        if empresa_id:
            asignadas_ids = ConfiguracionEmpresa.objects.filter(
                empresa_id=empresa_id,
                estado=True
            ).values_list('configuracion_id', flat=True)

            if current_config_id:
                asignadas_ids = [id for id in asignadas_ids if id != current_config_id]

            self.fields['configuracion'].queryset = Configuracion.objects.filter(
                estado=True
            ).exclude(id__in=asignadas_ids).order_by('nombre')
        else:
            self.fields['configuracion'].queryset = Configuracion.objects.none()
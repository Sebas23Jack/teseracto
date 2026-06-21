from empresa.models import Empresa

def empresa_logo(request):
    empresa = Empresa.objects.first()
    return {
        'empresa_logo_url': empresa.logo.url if empresa and empresa.logo else None,
        'empresa_nombre': empresa.nombre if empresa else 'Mi Empresa'
    }
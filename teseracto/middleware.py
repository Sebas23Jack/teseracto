from django.utils.deprecation import MiddlewareMixin
from django.shortcuts import redirect
from django.urls import reverse
from django.http import JsonResponse
from datetime import timedelta
from django.utils import timezone
import re


class PasswordChangeMiddleware(MiddlewareMixin):
    def process_request(self, request):
        if not request.user.is_authenticated:
            return None

        if request.path in [
            reverse('login'),
            reverse('logout'),
            reverse('cambiar_clave'),
            reverse('editar_perfil'),
        ]:
            return None

        if request.path.startswith('/admin/'):
            return None

        if request.user.is_superuser:
            return None

        try:
            password_changed = request.user.password_changed
        except Exception:
            password_changed = None
        if password_changed is None:
            return None

        if password_changed:
            dias_desde_cambio = (timezone.now() - password_changed).days
            if dias_desde_cambio >= 60:
                if request.path != reverse('cambiar_clave'):
                    return redirect('cambiar_clave')

        return None


class SecurityHeadersMiddleware(MiddlewareMixin):
    def process_response(self, request, response):
        response['X-Content-Type-Options'] = 'nosniff'
        response['X-Frame-Options'] = 'SAMEORIGIN'
        response['X-XSS-Protection'] = '1; mode=block'
        response['Referrer-Policy'] = 'strict-origin-when-cross-origin'
        if request.path.startswith('/asistente'):
            response['Permissions-Policy'] = 'camera=(self "http://127.0.0.1:7860"), microphone=(self "http://127.0.0.1:7860"), geolocation=()'
        else:
            response['Permissions-Policy'] = 'camera=(), microphone=(), geolocation=()'
        return response


class InputSanitizationMiddleware(MiddlewareMixin):
    SQL_PATTERNS = [
        re.compile(r"\b(SELECT|INSERT|UPDATE|DELETE|DROP|CREATE|ALTER|EXEC|EXECUTE|UNION|TRUNCATE|REPLACE|GRANT|REVOKE)\b", re.IGNORECASE),
        re.compile(r"(--|/\*|\*/)", re.IGNORECASE),
        re.compile(r"\b(OR|AND)\b\s+\w+\s*=\s*\w+", re.IGNORECASE),
    ]

    def process_request(self, request):
        if request.method not in ('POST', 'PUT', 'PATCH'):
            return None

        if request.path.startswith('/admin/'):
            return None

        for key, value in request.POST.items():
            if key == 'csrfmiddlewaretoken':
                continue
            if isinstance(value, str) and value:
                for pattern in self.SQL_PATTERNS:
                    if pattern.search(value):
                        if request.path.startswith('/api/'):
                            return JsonResponse({'error': 'Entrada no valida'}, status=400)
                        from django.contrib import messages
                        messages.warning(request, 'Se detectó contenido no permitido en el campo "{}". No se permiten palabras reservadas de SQL.'.format(key))
                        return redirect(request.path)
        return None

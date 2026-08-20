from django.utils.deprecation import MiddlewareMixin
from django.shortcuts import redirect
from django.urls import reverse
from django.http import JsonResponse
from datetime import timedelta
from django.utils import timezone
import os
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
        response['Referrer-Policy'] = 'strict-origin-when-cross-origin'
        response['Cross-Origin-Opener-Policy'] = 'same-origin'
        response['Cross-Origin-Resource-Policy'] = 'same-origin'
        port = os.getenv("GRADIO_PUBLIC_PORT", "").strip() or os.getenv("GRADIO_SERVER_PORT", "7860").strip() or "7860"
        certfile = os.getenv("GRADIO_SSL_CERTFILE", "").strip()
        keyfile = os.getenv("GRADIO_SSL_KEYFILE", "").strip()
        gradio_ssl = bool(certfile and keyfile and os.path.exists(certfile) and os.path.exists(keyfile))
        if gradio_ssl or request.is_secure():
            gradio_origin = f"https://{request.get_host().split(':')[0]}:{port}"
            gradio_ws = f"wss://{request.get_host().split(':')[0]}:{port}"
        else:
            gradio_origin = f"http://{request.get_host().split(':')[0]}:{port}"
            gradio_ws = f"ws://{request.get_host().split(':')[0]}:{port}"
        response['Content-Security-Policy'] = (
            "default-src 'self'; "
            "script-src 'self' 'unsafe-inline' https://code.jquery.com https://cdn.datatables.net https://cdn.jsdelivr.net https://cdnjs.cloudflare.com; "
            "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com https://cdnjs.cloudflare.com https://cdn.jsdelivr.net; "
            "font-src 'self' data: https://fonts.gstatic.com https://cdnjs.cloudflare.com; "
            "img-src 'self' data: blob: https:; "
            f"connect-src 'self' {gradio_origin} {gradio_ws} https:; "
            f"frame-src 'self' {gradio_origin}; "
            "frame-ancestors 'self'; "
            "object-src 'none'; "
            "base-uri 'self'; "
            "form-action 'self'"
        )
        if request.path.startswith('/asistente'):
            response['Permissions-Policy'] = f'camera=(self "{gradio_origin}"), microphone=(self "{gradio_origin}"), geolocation=()'
        else:
            response['Permissions-Policy'] = 'camera=(), microphone=(), geolocation=()'

        if request.user.is_authenticated:
            path = request.path
            if not (path.startswith('/static') or path.startswith('/media')):
                response['Cache-Control'] = 'no-store, no-cache, must-revalidate, max-age=0'
        return response


class InputSanitizationMiddleware(MiddlewareMixin):
    SQL_PATTERNS = [
        re.compile(r"\b(?:insert\s+into|update\s+\w+\s+set|delete\s+from|drop\s+table|drop\s+database|alter\s+table|truncate\s+table|create\s+table|grant\s+all|revoke\s+all)\b", re.IGNORECASE),
        re.compile(r"\bunion\s+(?:all\s+)?select\b", re.IGNORECASE),
        re.compile(r"select\b.{0,80}\bfrom\b", re.IGNORECASE | re.DOTALL),
        re.compile(r"/\*![0-9]{5}", re.IGNORECASE),
        re.compile(r"\b(pg_sleep|waitfor\s+delay|benchmark|xp_cmdshell|information_schema)\b", re.IGNORECASE),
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
                        return JsonResponse(
                            {'error': 'Entrada no válida: contenido SQL no permitido.'},
                            status=400,
                        )
        return None

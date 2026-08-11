import jwt
import logging
from datetime import datetime, timedelta, timezone

from django.conf import settings
from django.contrib.auth import logout
from django.http import JsonResponse
from django.shortcuts import redirect

logger = logging.getLogger(__name__)

JWT_SESSION_KEY = 'jwt_token'
JWT_TTL_HORAS = 8
JWT_RENOVAR_ANTES_DE_MINUTOS = 60


def crear_token(user_id):
    """Genera un JWT firmado para la sesión del usuario."""
    ahora = datetime.now(timezone.utc)
    payload = {
        'sub': str(user_id),
        'iat': ahora,
        'exp': ahora + timedelta(hours=JWT_TTL_HORAS),
    }
    return jwt.encode(payload, settings.SECRET_KEY, algorithm='HS256')


def validar_token(token):
    """Valida el JWT. Devuelve el payload o None si es inválido/expirado."""
    if not token:
        return None
    try:
        return jwt.decode(token, settings.SECRET_KEY, algorithms=['HS256'])
    except jwt.ExpiredSignatureError:
        return None
    except jwt.InvalidTokenError:
        logger.warning('JWT inválido en sesión.')
        return None


class JWTSessionMiddleware:
    """Exige un JWT válido en la sesión de todo usuario autenticado.

    Si falta o es inválido, cierra la sesión y redirige al login.
    Renueva el token de forma deslizante cuando está por expirar.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.user.is_authenticated:
            token = request.session.get(JWT_SESSION_KEY)
            payload = validar_token(token)

            if payload is None:
                logout(request)
                if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    return JsonResponse({'error': 'Sesión expirada. Inicie sesión de nuevo.'}, status=401)
                return redirect(settings.LOGIN_URL)

            exp = datetime.fromtimestamp(payload['exp'], tz=timezone.utc)
            restante = exp - datetime.now(timezone.utc)
            if restante < timedelta(minutes=JWT_RENOVAR_ANTES_DE_MINUTOS):
                request.session[JWT_SESSION_KEY] = crear_token(request.user.id)

        return self.get_response(request)

"""JWT para sesiones: token firmado emitido al iniciar sesión y validado en cada request."""

from datetime import datetime, timedelta, timezone

import jwt
from django.conf import settings

JWT_TTL_HORAS = 8
JWT_SESSION_KEY = "jwt_token"


def crear_token(user_id: int) -> str:
    ahora = datetime.now(timezone.utc)
    payload = {
        "uid": user_id,
        "iat": ahora,
        "exp": ahora + timedelta(hours=JWT_TTL_HORAS),
    }
    return jwt.encode(payload, settings.SECRET_KEY, algorithm="HS256")


def validar_token(token: str) -> int | None:
    """Devuelve el user_id si el token es valido, None en caso contrario."""
    if not token:
        return None
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=["HS256"])
        return payload.get("uid")
    except jwt.ExpiredSignatureError:
        return None
    except jwt.InvalidTokenError:
        return None


class JWTSessionMiddleware:
    """Valida el JWT de la sesion en cada request autenticado.

    - Sin token valido -> cierra la sesion y redirige a login.
    - Token valido -> renueva la expiracion (ventana deslizante).
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        user = getattr(request, "user", None)
        path = request.path

        if user is not None and user.is_authenticated and not path.startswith("/admin/"):
            token = request.session.get(JWT_SESSION_KEY)
            uid = validar_token(token) if token else None
            if uid is None or uid != user.id:
                from django.contrib.auth import logout

                logout(request)
                from django.shortcuts import redirect

                return redirect("login")
            request.session[JWT_SESSION_KEY] = crear_token(user.id)

        return self.get_response(request)

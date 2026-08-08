# utils.py
from django.core.mail import EmailMessage
from django.template.loader import render_to_string
from django.conf import settings

def enviar_credenciales(email, nombre_completo, username, password):
    subject = f'Bienvenido al sistema - {settings.SITE_NAME}'
    
    context = {
        'nombre': nombre_completo,
        'username': username,
        'password': password,
        'site_name': settings.SITE_NAME,
        'site_url': settings.SITE_URL,
    }
    
    html_message = render_to_string('credenciales_empleado.html', context)
    
    email_msg = EmailMessage(
        subject=subject,
        body=html_message,
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=[email],
        reply_to=[settings.DEFAULT_FROM_EMAIL],
    )
    email_msg.content_subtype = 'html'
    
    try:
        email_msg.send(fail_silently=False)
        return True, "Correo enviado exitosamente"
    except Exception as e:
        return False, f"Error al enviar correo: {str(e)}"


def enviar_nueva_contrasena(email, nombre_completo, username, password):
    subject = f'Recuperación de contraseña - {settings.SITE_NAME}'

    context = {
        'nombre': nombre_completo,
        'username': username,
        'password': password,
        'site_name': settings.SITE_NAME,
        'site_url': settings.SITE_URL,
    }

    html_message = render_to_string('nueva_contrasena.html', context)

    email_msg = EmailMessage(
        subject=subject,
        body=html_message,
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=[email],
        reply_to=[settings.DEFAULT_FROM_EMAIL],
    )
    email_msg.content_subtype = 'html'

    try:
        email_msg.send(fail_silently=False)
        return True, "Correo enviado exitosamente"
    except Exception as e:
        return False, f"Error al enviar correo: {str(e)}"
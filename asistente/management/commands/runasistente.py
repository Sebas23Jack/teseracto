"""Ejecuta el servidor Gradio del asistente en primer plano.

Uso: python manage.py runasistente
"""

from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Inicia el servidor Gradio del asistente inteligente (puerto 7860)."

    def handle(self, *args, **options):
        from asistente.app import start_server

        start_server(block=True)

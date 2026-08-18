"""Arranca todo: arregla URLs, firewall, migraciones, Django y Gradio.

Uso: python manage.py startall
"""

import os
import subprocess
import sys

from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Configura y arranca Django + Gradio para suencarguito.de"

    def handle(self, *args, **options):
        base = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

        self.stdout.write(self.style.NOTICE("1/4 Corrigiendo URLs del asistente..."))

        views_path = os.path.join(base, "asistente", "views.py")
        middleware_path = os.path.join(base, "teseracto", "middleware.py")

        with open(views_path, "r", encoding="utf-8") as f:
            content = f.read()
        import re
        content = re.sub(
            r'asistente_url = ".*?"',
            'asistente_url = "http://suencarguito.de:7860"',
            content,
        )
        with open(views_path, "w", encoding="utf-8") as f:
            f.write(content)

        with open(middleware_path, "r", encoding="utf-8") as f:
            content = f.read()
        content = re.sub(
            r'gradio_origin = ".*?"',
            'gradio_origin = "http://suencarguito.de:7860"',
            content,
        )
        content = re.sub(
            r'gradio_ws = ".*?"',
            'gradio_ws = "ws://suencarguito.de:7860"',
            content,
        )
        with open(middleware_path, "w", encoding="utf-8") as f:
            f.write(content)

        self.stdout.write(self.style.SUCCESS("   URLs correctas"))

        self.stdout.write(self.style.NOTICE("2/4 Abriendo puerto 7860..."))
        try:
            subprocess.run(["sudo", "ufw", "allow", "7860"], capture_output=True, timeout=10)
            self.stdout.write(self.style.SUCCESS("   Puerto 7860 abierto"))
        except Exception:
            self.stdout.write(self.style.WARNING("   No se pudo abrir firewall (seguimos)"))

        self.stdout.write(self.style.NOTICE("3/4 Ejecutando migraciones..."))
        result = subprocess.run(
            [sys.executable, "manage.py", "migrate", "--noinput"],
            cwd=base,
            capture_output=True,
            text=True,
        )
        if result.returncode == 0:
            self.stdout.write(self.style.SUCCESS("   Migraciones listas"))
        else:
            self.stdout.write(self.style.WARNING(f"   Aviso: {result.stderr[:200]}"))

        self.stdout.write(self.style.NOTICE("4/4 Arrancando Django + Gradio..."))
        self.stdout.write(self.style.SUCCESS("=" * 50))
        self.stdout.write(self.style.SUCCESS("  TESERACTO - suencarguito.de"))
        self.stdout.write(self.style.SUCCESS("  Django:    http://suencarguito.de:8000"))
        self.stdout.write(self.style.SUCCESS("  Asistente: http://suencarguito.de:7860"))
        self.stdout.write(self.style.SUCCESS("=" * 50))

        os.environ["GRADIO_SERVER_NAME"] = "0.0.0.0"

        from django.core.management import call_command
        call_command("runserver", "0.0.0.0:8000", "--noreload")

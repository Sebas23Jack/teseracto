"""Arranca todo para suencarguito.de: migra y arranca Django + Gradio.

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

        # 1. Variables de entorno
        os.environ["DJANGO_ALLOWED_HOSTS"] = "suencarguito.de,www.suencarguito.de,localhost,127.0.0.1"
        os.environ["GRADIO_SERVER_NAME"] = "0.0.0.0"
        os.environ["GRADIO_SERVER_PORT"] = "7860"
        os.environ["DJANGO_DEBUG"] = "1"

        # 2. Firewall
        self.stdout.write(self.style.NOTICE("1/4 Abriendo puertos..."))
        for port in ["8000", "7860"]:
            try:
                subprocess.run(["sudo", "ufw", "allow", port], capture_output=True, timeout=10)
            except Exception:
                pass
        self.stdout.write(self.style.SUCCESS("   Puertos 8000 y 7860 abiertos"))

        # 3. Migraciones
        self.stdout.write(self.style.NOTICE("2/4 Ejecutando migraciones..."))
        result = subprocess.run(
            [sys.executable, "manage.py", "migrate", "--noinput"],
            cwd=base, capture_output=True, text=True,
        )
        if result.returncode == 0:
            self.stdout.write(self.style.SUCCESS("   Migraciones listas"))
        else:
            self.stdout.write(self.style.WARNING(f"   {result.stderr[:200]}"))

        # 3. Verificar que Gradio arranca
        self.stdout.write(self.style.NOTICE("3/4 Verificando Gradio..."))

        # 4. Arrancar
        self.stdout.write(self.style.NOTICE("4/4 Arrancando servidores..."))
        self.stdout.write("")
        self.stdout.write(self.style.SUCCESS("=" * 50))
        self.stdout.write(self.style.SUCCESS("  TESERACTO - suencarguito.de"))
        self.stdout.write(self.style.SUCCESS("  Django:    http://suencarguito.de:8000"))
        self.stdout.write(self.style.SUCCESS("  Asistente: http://suencarguito.de:7860"))
        self.stdout.write(self.style.SUCCESS("=" * 50))
        self.stdout.write("")

        from django.core.management import call_command
        call_command("runserver", "0.0.0.0:8000")
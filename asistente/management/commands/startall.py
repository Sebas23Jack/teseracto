"""Arranca todo para suencarguito.de: SSL, puertos, migraciones y servidores.

Uso: python manage.py startall
"""

import glob
import os
import subprocess
import sys

from django.core.management.base import BaseCommand


def _detectar_certificado():
    env_cert = os.getenv("GRADIO_SSL_CERTFILE", "").strip()
    env_key = os.getenv("GRADIO_SSL_KEYFILE", "").strip()
    if env_cert and env_key and os.path.exists(env_cert) and os.path.exists(env_key):
        return env_cert, env_key
    if os.path.isdir("/etc/letsencrypt/live"):
        for dirpath in sorted(glob.glob("/etc/letsencrypt/live/*")):
            cert = os.path.join(dirpath, "fullchain.pem")
            key = os.path.join(dirpath, "privkey.pem")
            if os.path.exists(cert) and os.path.exists(key):
                return cert, key
    return None, None


def _buscar_sql(base):
    candidatas = []
    env_sql = os.getenv("IMPORTAR_SQL", "").strip()
    if env_sql:
        candidatas.append(env_sql)
    candidatas.append(os.path.join(base, "solucion_ventas.sql"))
    descargas = os.path.join(os.path.expanduser("~"), "Downloads")
    candidatas.append(os.path.join(descargas, "solucion_ventas (1).sql"))
    candidatas.append(os.path.join(descargas, "solucion_ventas.sql"))
    for ruta in candidatas:
        if os.path.exists(ruta):
            return ruta
    return None


class Command(BaseCommand):
    help = "Configura y arranca Django + Gradio para suencarguito.de"

    def handle(self, *args, **options):
        base = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

        # 1. Variables de entorno
        host = "suencarguito.de"
        os.environ["DJANGO_ALLOWED_HOSTS"] = f"{host},www.{host},localhost,127.0.0.1"
        os.environ["GRADIO_SERVER_NAME"] = "0.0.0.0"
        os.environ["GRADIO_SERVER_PORT"] = "7860"
        os.environ["DJANGO_DEBUG"] = "1"

        cert, key = _detectar_certificado()
        if cert and key:
            os.environ["GRADIO_SSL_CERTFILE"] = cert
            os.environ["GRADIO_SSL_KEYFILE"] = key
            self.stdout.write(self.style.SUCCESS(f"   SSL encontrado: {cert}"))
        else:
            self.stdout.write(self.style.WARNING("   Sin certificado SSL local (se usara HTTP)"))

        # 2. Firewall
        self.stdout.write(self.style.NOTICE("1/5 Abriendo puertos..."))
        for port in ["8000", "7860"]:
            try:
                subprocess.run(["sudo", "ufw", "allow", port], capture_output=True, timeout=10)
            except Exception:
                pass
        self.stdout.write(self.style.SUCCESS("   Puertos 8000 y 7860 abiertos"))

        # 3. Migraciones
        self.stdout.write(self.style.NOTICE("2/5 Ejecutando migraciones..."))
        result = subprocess.run(
            [sys.executable, "manage.py", "migrate", "--noinput"],
            cwd=base, capture_output=True, text=True,
        )
        if result.returncode == 0:
            self.stdout.write(self.style.SUCCESS("   Migraciones listas"))
        else:
            self.stdout.write(self.style.WARNING(f"   {result.stderr[:200]}"))

        # 3.5 Importar datos del sistema anterior a esta base
        ruta_sql = _buscar_sql(base)
        if ruta_sql:
            self.stdout.write(self.style.NOTICE(f"3/5 Importando datos desde: {ruta_sql}"))
            result = subprocess.run(
                [sys.executable, "manage.py", "importardatos", ruta_sql],
                cwd=base, capture_output=True, text=True,
            )
            if result.returncode == 0:
                self.stdout.write(self.style.SUCCESS("   Datos importados correctamente"))
            else:
                self.stdout.write(self.style.WARNING(f"   {result.stderr[:200]}"))
        else:
            self.stdout.write(self.style.WARNING("   No se encontró SQL de importación, se omite"))

        # 4. Arrancar servidores
        self.stdout.write(self.style.NOTICE("4/5 Arrancando servidores..."))
        self.stdout.write("")
        self.stdout.write(self.style.SUCCESS("=" * 50))
        self.stdout.write(self.style.SUCCESS(f"  TESERACTO - {host}"))
        self.stdout.write(self.style.SUCCESS(f"  Django:    http://{host}:8000"))
        scheme = "https" if cert and key else "http"
        self.stdout.write(self.style.SUCCESS(f"  Asistente: {scheme}://{host}:7860"))
        self.stdout.write(self.style.SUCCESS("=" * 50))
        self.stdout.write("")

        proc = subprocess.Popen(
            [sys.executable, "manage.py", "runserver", "0.0.0.0:8000", "--noreload"],
            cwd=base,
        )
        try:
            proc.wait()
        except KeyboardInterrupt:
            proc.terminate()
            proc.wait(timeout=5)
"""Reconstruye las localidades del Ecuador con los datos canonicos (INEC).

Reconstruye localidades mal cargadas (imports previos) usando
empresa.data.localidades.DATOS_ECUADOR y re-mapea las referencias
existentes (empresas, sucursales y personas) por su ruta de nombres.

Uso: python manage.py cargar_localidades
"""

from django.core.management.base import BaseCommand
from django.db import transaction
from django.db.models import Q

from empresa.data.localidades import DATOS_ECUADOR
from empresa.models import Empresa, Localidad, Sucursal
from usuario.models import Persona


def _ruta(localidad):
    """Devuelve la ruta de nombres raiz->hoja, p.ej. 'Pichincha|Quito|Alianza Solidaria'."""
    partes = []
    nodo = localidad
    for _ in range(4):
        if nodo is None:
            break
        partes.append(nodo.nombre)
        nodo = nodo.padre
    return "|".join(reversed(partes))


class Command(BaseCommand):
    help = "Reconstruye las localidades (provincias/cantones/parroquias) con datos canonicos y re-mapea referencias."

    def handle(self, *args, **options):
        with transaction.atomic():
            # 1) Referencias actuales -> ruta de nombres
            refs = []
            for modelo, nombre in ((Empresa, "empresa"), (Sucursal, "sucursal"), (Persona, "persona")):
                for obj in modelo.objects.filter(localidad__isnull=False):
                    refs.append((nombre, obj.id, _ruta(obj.localidad)))
            self.stdout.write(f"Referencias a re-mapear: {len(refs)}")

            # 2) ANTES de vaciar: desanclar TODAS las referencias (evita borrado en cascada)
            for modelo in (Empresa, Sucursal, Persona):
                n = modelo.objects.filter(localidad__isnull=False).update(localidad=None)
                self.stdout.write(f"  {modelo.__name__}: {n} localidad(es) desancladas")
            Localidad.objects.all().delete()

            # 3) Crear arbol canonico
            for p in DATOS_ECUADOR:
                provincia = Localidad.objects.create(nombre=p["nombre"], tipo="PROVINCIA", padre=None)
                for c in p["cantones"]:
                    canton = Localidad.objects.create(nombre=c["nombre"], tipo="CANTON", padre=provincia)
                    for par in c["parroquias"]:
                        Localidad.objects.create(nombre=par, tipo="PARROQUIA", padre=canton)
            total = Localidad.objects.count()
            n_prov = Localidad.objects.filter(padre__isnull=True).count()
            n_can = Localidad.objects.filter(padre__padre__isnull=True).exclude(padre__isnull=True).count()
            n_par = Localidad.objects.filter(padre__padre__isnull=False).count()
            self.stdout.write(f"Localidades creadas: {total} (provincias {n_prov}, cantones {n_can}, parroquias {n_par})")

            # 4) Indice ruta -> nueva localidad
            por_ruta = {_ruta(l): l for l in Localidad.objects.all()}

            # 5) Re-mapear referencias (con fallback: parroquia -> canton -> provincia)
            reasignadas = 0
            sin_espejo = 0
            for nombre, obj_id, ruta in refs:
                modelo = {"empresa": Empresa, "sucursal": Sucursal, "persona": Persona}[nombre]
                nueva = None
                partes = ruta.split("|")
                while partes:
                    nueva = por_ruta.get("|".join(partes))
                    if nueva is not None:
                        break
                    partes.pop()
                if nueva is None:
                    sin_espejo += 1
                    self.stdout.write(self.style.WARNING(f"  sin espejo: {nombre} {obj_id} -> {ruta}"))
                    modelo.objects.filter(pk=obj_id).update(localidad=None)
                else:
                    modelo.objects.filter(pk=obj_id).update(localidad=nueva)
                    reasignadas += 1
            self.stdout.write(self.style.SUCCESS(f"Re-mapeadas {reasignadas}, sin coincidencia {sin_espejo}."))
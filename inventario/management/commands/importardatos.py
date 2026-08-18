import re
import unicodedata
from datetime import date, datetime, time
from decimal import Decimal

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from caja.models import Caja
from empresa.models import Empresa, Sucursal
from inventario.models import Categoria, Marca, Producto, UnidadMedida
from usuario.models import Cliente, Empleado, Persona
from ventas.models import Venta, VentaDetalle


def s(valor):
    return (valor or "").strip()


def dec(valor, por_defecto="0"):
    try:
        return Decimal(str(valor).strip().replace(",", "."))
    except Exception:
        return Decimal(por_defecto)


def limpiar_email(valor, usados):
    v = s(valor)
    if "@" not in v or " " in v:
        return ""
    if v.lower() in usados:
        return ""
    usados.add(v.lower())
    return v


def parse_hora(valor):
    m = re.match(r"^(\d{1,2}):(\d{2})\s*(am|pm)?$", s(valor).lower())
    if not m:
        return None
    hh, mm = int(m.group(1)), int(m.group(2))
    ampm = m.group(3)
    if ampm == "pm" and hh < 12:
        hh += 12
    if ampm == "am" and hh == 12:
        hh = 0
    return time(hh, mm)


def parse_fecha(valor, hora_extra=None):
    try:
        d = date.fromisoformat(s(valor))
    except Exception:
        return None
    hr = parse_hora(hora_extra) if hora_extra else None
    if hr:
        return datetime.combine(d, hr)
    return datetime.combine(d, time(0, 0))


def quitar_escapes(texto):
    escapes = {
        "\\": "\\",
        "'": "'",
        '"': '"',
        "0": "\0",
        "b": "\b",
        "n": "\n",
        "r": "\r",
        "t": "\t",
        "Z": "\x1a",
    }
    partes = []
    i = 0
    n = len(texto)
    while i < n:
        c = texto[i]
        if c == "\\" and i + 1 < n:
            prox = texto[i + 1]
            partes.append(escapes.get(prox, prox))
            i += 2
        else:
            partes.append(c)
            i += 1
    return "".join(partes)


def parsear_tupla(linea):
    valores = []
    i = 0
    n = len(linea)
    while i < n:
        c = linea[i]
        if c == "'":
            j = i + 1
            buf = []
            while j < n:
                if linea[j] == "\\":
                    buf.append(linea[j:j + 2])
                    j += 2
                    continue
                if linea[j] == "'":
                    if j + 1 < n and linea[j + 1] == "'":
                        buf.append("''")
                        j += 2
                        continue
                    break
                buf.append(linea[j])
                j += 1
            valores.append(quitar_escapes("".join(buf)))
            i = j + 1
        elif linea[i : i + 4].upper() == "NULL":
            valores.append(None)
            i += 4
        elif c in "0123456789-.":
            m = re.match(r"-?\d+(\.\d+)?", linea[i:])
            if m:
                valores.append(m.group(0))
                i += len(m.group(0))
            else:
                i += 1
        else:
            i += 1
    return valores


def parsear_sql(ruta):
    """Devuelve {tabla: [ {columna: valor, ...}, ... ]}."""
    with open(ruta, "r", encoding="utf-8", errors="replace") as f:
        lineas = f.readlines()

    tablas = {}
    tabla_actual = None
    columnas = None
    fila_actual = []

    for linea in lineas:
        linea = linea.rstrip("\r\n")
        m_head = re.match(r"^\s*INSERT INTO `(\w+)` \((.*)\) VALUES\s*$", linea, re.I)
        if m_head:
            tabla_actual = m_head.group(1)
            columnas = [c.strip().strip("`") for c in m_head.group(2).split(",")]
            tablas.setdefault(tabla_actual, [])
            fila_actual = []
            continue

        if tabla_actual is None:
            if re.match(r"^\s*INSERT INTO `(\w+)`", linea, re.I):
                tabla_actual = re.match(r"^\s*INSERT INTO `(\w+)`", linea, re.I).group(1)
                columnas = None
                tablas.setdefault(tabla_actual, [])
            continue

        lineaLimpia = linea.strip()
        if not lineaLimpia:
            continue

        if not lineaLimpia.startswith("("):
            if lineaLimpia.endswith(";"):
                tabla_actual = None
                fila_actual = []
            continue

        fila_actual.append(lineaLimpia)
        if lineaLimpia.endswith(";") or lineaLimpia.endswith("),"):
            contenido = "".join(fila_actual)
            if contenido.endswith(";"):
                contenido = contenido[:-1]
            if contenido.endswith("),"):
                contenido = contenido[:-1]
            while contenido.startswith("(") and contenido.endswith(")"):
                contenido = contenido[1:-1]
            valores = parsear_tupla(contenido)
            if columnas is None:
                columnas = [f"col{i}" for i in range(len(valores))]
            if len(valores) == len(columnas):
                tablas[tabla_actual].append(dict(zip(columnas, valores)))
            fila_actual = []
            if lineaLimpia.endswith(";"):
                tabla_actual = None

    return tablas


def usuario_disponible(username):
    if not username:
        return None
    if Persona.objects.filter(username=username).exists():
        return None
    return username


def normalizar(texto):
    t = unicodedata.normalize('NFKD', str(texto or "").upper())
    t = "".join(c for c in t if not unicodedata.combining(c))
    return re.sub(r"[^A-Z0-9]", "", t)


def cedula_import(valor, usadas):
    v = s(valor)
    if not v.isdigit() or len(v) > 20 or v in usadas:
        return None
    usadas.add(v)
    return v


class Command(BaseCommand):
    help = (
        "Importa los datos del sistema antiguo (dump SQL de MariaDB/phpMyAdmin "
        "del sistema solucion_ventas) a la base de datos actual.\n"
        "Uso: python manage.py importardatos [ruta_del_sql] [--seco]"
    )

    def add_arguments(self, parser):
        parser.add_argument("ruta", nargs="?", default="solucion_ventas.sql",
                            help="Ruta al archivo .sql exportado por phpMyAdmin")
        parser.add_argument("--seco", action="store_true",
                            help="Solo analiza el archivo y muestra conteos, no escribe nada")

    def _reportar(self, tabla, conteo, estado="OK"):
        self.stdout.write(self.style.SUCCESS(f"  {tabla:<14} {conteo:>6} filas  [{estado}]"))

    @transaction.atomic
    def handle(self, *args, **opts):
        ruta = opts["ruta"]
        seco = opts["seco"]

        try:
            tablas = parsear_sql(ruta)
        except FileNotFoundError:
            raise CommandError(f"No se encontró el archivo: {ruta}")

        if not tablas:
            raise CommandError("No se encontraron sentencias INSERT INTO en el archivo.")

        if seco:
            self.stdout.write("ANÁLISIS (modo seco) — conteos por tabla:")
            for tabla, filas in sorted(tablas.items()):
                self._reportar(tabla, len(filas))
            return

        self.stdout.write("Iniciando importación de datos...")

        ids_empleado, ids_cliente, ids_caja = {}, {}, {}
        ids_producto = {}
        ids_venta = {}
        unid_venta_codigo = {}
        cedulas_usadas = set()
        sustituciones = {"empleado": 0, "cliente": 0, "caja": 0, "producto": 0, "venta": 0, "venta_detalle": 0}

        # ---------------- EMPRESA ----------------
        if "empresa" in tablas:
            if Empresa.objects.exists():
                self._reportar("empresa", len(tablas["empresa"]), "SKIP (ya existen)")
            else:
                for r in tablas["empresa"]:
                    Empresa.objects.create(
                        nombre=s(r["empresa_nombre"]),
                        direccion=s(r["empresa_direccion"]),
                        telefono=s(r["empresa_telefono"])[:10],
                        email=s(r["empresa_email"]),
                        estado=True,
                        usuario_crea=1,
                    )
                self._reportar("empresa", len(tablas["empresa"]))

        sucursal = Sucursal.objects.first() or Sucursal.objects.create(
            empresa=Empresa.objects.first() or Empresa.objects.create(nombre="SU ENCARGUITO", usuario_crea=1),
            nombre="PRINCIPAL",
            estado=True,
            usuario_crea=1,
        )

        # ---------------- CAJA ----------------
        if "caja" in tablas:
            if Caja.objects.exists():
                self._reportar("caja", len(tablas["caja"]), "SKIP (ya existen)")
            else:
                for r in tablas["caja"]:
                    caja = Caja.objects.create(
                        id=int(r["caja_id"]),
                        nombre=s(r["caja_nombre"]),
                        sucursal_codigo=sucursal.pk,
                        efectivo=dec(r["caja_efectivo"]),
                        usuario_crea=1,
                    )
                    ids_caja[int(r["caja_id"])] = caja.pk
                self._reportar("caja", len(tablas["caja"]))

        # ---------------- CATEGORIA ----------------
        if "categoria" in tablas:
            existentes = {normalizar(c.nombre): c.pk for c in Categoria.objects.all()}
            ids_categoria = {}
            creadas = 0
            for r in tablas["categoria"]:
                nombre = s(r["categoria_nombre"])
                clave = normalizar(nombre)
                pk = existentes.get(clave)
                if pk is None:
                    for clave_ex, pk_ex in existentes.items():
                        if (
                            len(clave) >= 6 and len(clave_ex) >= 6
                            and (clave_ex.startswith(clave) or clave.startswith(clave_ex))
                        ):
                            pk = pk_ex
                            break
                if pk is None:
                    nombre_limpio = re.sub(r'[\ufffd"]', "", nombre).strip() or "SIN CATEGORIA"
                    cat = Categoria.objects.create(
                        nombre=nombre_limpio,
                        descripcion=s(r["categoria_ubicacion"]),
                        estado=True,
                        usuario_crea=1,
                    )
                    pk = cat.pk
                    existentes[clave] = pk
                    creadas += 1
                ids_categoria[int(r["categoria_id"])] = pk
            self.ids_categoria = ids_categoria
            self._reportar(
                "categoria", len(tablas["categoria"]),
                f"OK ({creadas} creadas, {len(tablas['categoria']) - creadas} existentes)",
            )

        # ---------------- MARCA ----------------
        if "producto" in tablas and not Marca.objects.exists():
            marcas = {}
            for r in tablas["producto"]:
                nombre = s(r["producto_marca"])
                if not nombre:
                    continue
                clave = nombre.upper()
                if clave not in marcas:
                    marca, _ = Marca.objects.get_or_create(
                        nombre=nombre,
                        defaults={"usuario_crea": 1},
                    )
                    marcas[clave] = marca.pk
            self._reportar("marca", len(marcas))

        # ---------------- UNIDAD DE MEDIDA ----------------
        if "producto" in tablas and not UnidadMedida.objects.exists():
            abreviacion = {
                "UNIDAD": "UND",
                "UND": "UND",
                "LIBRA": "LB",
                "LB": "LB",
                "KILOGRAMO": "KG",
                "KILO": "KG",
                "KG": "KG",
                "GRAMO": "GR",
                "LITRO": "LT",
                "MILILITRO": "ML",
                "ML": "ML",
                "CAJA": "CAJ",
                "GALON": "GL",
                "PAQUETE": "PQ",
                "DOCENA": "DOC",
                "METRO": "M",
            }
            unidades = {}
            for r in tablas["producto"]:
                nombre = s(r["producto_tipo_unidad"]).upper() or "UNIDAD"
                if nombre in unidades:
                    continue
                abr = abreviacion.get(nombre, nombre[:3])
                base = abr
                contador = 1
                while UnidadMedida.objects.filter(abreviatura=abr).exists():
                    abr = f"{base}{contador}"
                    contador += 1
                unidad = UnidadMedida.objects.create(
                    nombre=nombre,
                    abreviatura=abr,
                    estado=True,
                    usuario_crea=1,
                )
                unidades[nombre] = unidad.pk
            self._reportar("unidad_medida", len(unidades))

        # ---------------- USUARIO -> EMPLEADO ----------------
        if "usuario" in tablas:
            if Empleado.objects.exists():
                self._reportar("usuario", len(tablas["usuario"]), "SKIP (ya existen)")
            else:
                emails = set()
                for r in tablas["usuario"]:
                    username = s(r["usuario_usuario"]) or f"empleado{r['usuario_id']}"
                    if not usuario_disponible(username):
                        username = f"{username}_{r['usuario_id']}"
                    cedula = cedula_import(username if username.isdigit() else "", cedulas_usadas)
                    es_admin = s(r["usuario_nombre"]).lower() == "administrador"
                    emp = Empleado.objects.create(
                        username=username,
                        first_name=s(r["usuario_nombre"]),
                        last_name=s(r["usuario_apellido"]),
                        email=limpiar_email(r["usuario_email"], emails),
                        cedula=cedula,
                        is_superuser=es_admin,
                        is_staff=es_admin,
                        estado=True,
                        usuario_crea=1,
                    )
                    clave_vieja = s(r["usuario_clave"])
                    if clave_vieja:
                        emp.password = f"bcrypt${clave_vieja}"
                        emp.save(update_fields=["password"])
                    ids_empleado[int(r["usuario_id"])] = emp.pk
                self._reportar("usuario", len(tablas["usuario"]))

        # ---------------- CLIENTE ----------------
        if "cliente" in tablas:
            if Cliente.objects.exists():
                self._reportar("cliente", len(tablas["cliente"]), "SKIP (ya existen)")
            else:
                emails = set()
                conteo = 0
                for r in tablas["cliente"]:
                    doc = s(r["cliente_numero_documento"])
                    if not doc or doc.upper() == "N/A":
                        username = f"cliente{r['cliente_id']}"
                        cedula = None
                    else:
                        username = doc
                        cedula = cedula_import(doc, cedulas_usadas)
                    if not usuario_disponible(username):
                        username = f"{username}_{r['cliente_id']}"
                    direccion = s(r["cliente_direccion"]).replace("N/A", "").strip()
                    ciudad = s(r["cliente_ciudad"]).replace("N/A", "").strip()
                    provincia = s(r["cliente_provincia"]).replace("N/A", "").strip()
                    une = ", ".join(x for x in (direccion, ciudad, provincia) if x)
                    tipo_doc = s(r["cliente_tipo_documento"]).upper()
                    tipo_cliente = "EMPRESA" if tipo_doc == "RUC" else "MINORISTA"
                    cliente = Cliente.objects.create(
                        username=username,
                        first_name=s(r["cliente_nombre"]),
                        last_name=s(r["cliente_apellido"]),
                        email=limpiar_email(r["cliente_email"], emails),
                        cedula=cedula,
                        telefono=s(r["cliente_telefono"])[:10],
                        direccion=une,
                        tipo_cliente=tipo_cliente,
                        estado=True,
                        usuario_crea=1,
                    )
                    ids_cliente[int(r["cliente_id"])] = cliente.pk
                    conteo += 1
                self._reportar("cliente", conteo)

        # ---------------- PRODUCTO ----------------
        if "producto" in tablas and not Producto.objects.exists():
            ids_categoria = getattr(self, "ids_categoria", {}) or {
                c.pk: c.pk for c in Categoria.objects.all()
            }
            marcas = {normalizar(m.nombre): m.pk for m in Marca.objects.all()}
            marcas.setdefault(
                normalizar("SIN MARCA"),
                Marca.objects.get_or_create(nombre="SIN MARCA", defaults={"usuario_crea": 1})[0].pk,
            )
            unidades = {normalizar(u.nombre): u.pk for u in UnidadMedida.objects.all()}
            unidades.setdefault(
                "UNIDAD",
                UnidadMedida.objects.get_or_create(
                    nombre="UNIDAD", defaults={"abreviatura": "UND", "usuario_crea": 1}
                )[0].pk,
            )
            categorias = list(Categoria.objects.all().order_by("id"))
            if not categorias:
                categorias = [Categoria.objects.create(nombre="GENERAL", usuario_crea=1)]
            cat_fallback = {c.pk: c.pk for c in categorias}
            empresa_pk = Empresa.objects.first().pk

            conteo, omitidos = 0, 0
            for r in tablas["producto"]:
                prod_id = int(r["producto_id"])
                codigo = s(r["producto_codigo"])
                if Producto.objects.filter(codigo=codigo).exists():
                    codigo = f"{codigo}-{prod_id}"
                marca_pk = marcas.get(normalizar(s(r["producto_marca"])), marcas[normalizar("SIN MARCA")])
                unid_pk = unidades.get(normalizar(s(r["producto_tipo_unidad"])), unidades["UNIDAD"])
                cat_pk = ids_categoria.get(int(r["categoria_id"])) or cat_fallback[categorias[0].pk]
                estado = s(r["producto_estado"]).lower() != "deshabilitado"
                precio = dec(r["producto_precio_venta"])
                Producto.objects.create(
                    id=prod_id,
                    codigo=codigo,
                    categoria_id=cat_pk,
                    unidad_medida_id=unid_pk,
                    marca_id=marca_pk,
                    nombre=s(r["producto_nombre"]),
                    modelo=s(r["producto_modelo"]),
                    stock=dec(r["producto_stock_total"]),
                    precio_compra=dec(r["producto_precio_compra"]),
                    precio_venta_cliente=precio,
                    precio_venta_distribuidor=precio,
                    precio_venta_promocion=precio,
                    tipo="P",
                    estado=estado,
                    empresa_id=empresa_pk,
                    usuario_crea=1,
                )
                ids_producto[prod_id] = prod_id
                conteo += 1
            self._reportar("producto", conteo, f"OK ({omitidos} omitidos)" if omitidos else "OK")
        elif "producto" in tablas:
            self._reportar("producto", len(tablas["producto"]), "SKIP (ya existen)")

        # ---------------- VENTA ----------------
        if "venta" in tablas:
            if Venta.objects.exists():
                self._reportar("venta", len(tablas["venta"]), "SKIP (ya existen)")
            else:
                fallback_empleado = Empleado.objects.exclude(username__startswith="cliente").first()
                fallback_cliente = None
                primera_caja = Caja.objects.first()
                usados = set()
                conteo, sin_fk = 0, 0
                for r in tablas["venta"]:
                    emp = ids_empleado.get(int(r["usuario_id"])) or (fallback_empleado.pk if fallback_empleado else None) or 1
                    if emp is None:
                        sustituciones["empleado"] += 1
                        continue
                    cli = ids_cliente.get(int(r["cliente_id"]))
                    if cli is None:
                        if fallback_cliente is None:
                            fallback_username = "publico_general"
                            if not usuario_disponible(fallback_username):
                                fallback_username = "publico_general_1"
                            fallback_cliente = Cliente.objects.create(
                                username=fallback_username,
                                first_name="PUBLICO",
                                last_name="GENERAL",
                                estado=True,
                                usuario_crea=1,
                            )
                        cli = fallback_cliente.pk
                        sustituciones["cliente"] += 1
                    caj = ids_caja.get(int(r["caja_id"])) or (primera_caja.pk if primera_caja else None)
                    if caj is None:
                        sustituciones["caja"] += 1
                    comprobante = s(r["venta_codigo"])[:30]
                    base = comprobante
                    n = 1
                    while comprobante in usados or comprobante == "":
                        comprobante = f"{base}-{n}"
                        n += 1
                    usados.add(comprobante)
                    fecha = parse_fecha(r["venta_fecha"], r["venta_hora"]) or datetime.now()
                    total = dec(r["venta_total"])
                    venta = Venta.objects.create(
                        numero_comprobante=comprobante,
                        usuario_id=emp,
                        caja_id=caj,
                        cliente_id=cli,
                        tipo_venta="CONTADO",
                        metodo_pago="EFECTIVO",
                        base_imponible=total,
                        subtotal=total,
                        total=total,
                        estado="REGISTRADA",
                        fecha=fecha,
                    )
                    ids_venta[s(r["venta_codigo"])] = venta.pk
                    conteo += 1
                self._reportar("venta", conteo, f"OK ({sin_fk} sin FK)" if sin_fk else "OK")

        # ---------------- VENTA DETALLE ----------------
        unid_venta_codigo = ids_venta
        if "venta_detalle" in tablas:
            if VentaDetalle.objects.exists():
                self._reportar("venta_detalle", len(tablas["venta_detalle"]), "SKIP (ya existen)")
            else:
                primera_producto = Producto.objects.first()
                conteo, omitidos = 0, 0
                for r in tablas["venta_detalle"]:
                    venta_pk = unid_venta_codigo.get(s(r["venta_codigo"]))
                    if venta_pk is None:
                        sustituciones["venta_detalle"] += 1
                        continue
                    prod_pk = ids_producto.get(int(r["producto_id"]))
                    if prod_pk is None:
                        if primera_producto is None:
                            omitidos += 1
                            continue
                        prod_pk = primera_producto.pk
                        sustituciones["producto"] += 1
                    VentaDetalle.objects.create(
                        venta_id=venta_pk,
                        producto_id=prod_pk,
                        nombre_producto=s(r["venta_detalle_descripcion"])[:250],
                        cantidad=dec(r["venta_detalle_cantidad"]),
                        precio_compra=dec(r["venta_detalle_precio_compra"]),
                        precio_unitario=dec(r["venta_detalle_precio_venta"]),
                        subtotal=dec(r["venta_detalle_total"]),
                    )
                    conteo += 1
                self._reportar("venta_detalle", conteo, f"OK ({omitidos} sin producto)" if omitidos else "OK")

        self.stdout.write(self.style.SUCCESS("Importación completada."))
        for clave, n in sustituciones.items():
            if n:
                self.stdout.write(self.style.WARNING(f"  {clave}: {n} registros usaron valores de respaldo"))
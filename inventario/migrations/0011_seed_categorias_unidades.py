from django.db import migrations


CATEGORIAS_TECNOLOGIA = [
    "LAPTOP NOTEBOOK PORTÁTILES",
    "PC DE ESCRITORIO",
    "TELEVISORES",
    "IMPRESORAS",
    "PROYECTORES",
    "TELÉFONOS CELULARES Y TABLETS",
    "ACCESORIOS PARA CELULAR",
    "SMARTWATCH",
    "ACCESORIOS",
    "AUDIO Y SONIDO",
    "REDES Y COMUNICACIONES",
    "ALMACENAMIENTO",
    "LICENCIAS SOFTWARE",
    "HOSTING Y DOMINIO",
    "ASISTENTES DE VOZ",
    "ILUMINACIÓN",
    "SEGURIDAD DEL HOGAR",
]

CATEGORIAS_OTRAS = [
    "HERRAMIENTAS",
    "ESTUCHE Y MOCHILAS",
    "SILLAS GAMING EJECUTIVAS OFICINA",
    "ELECTRODOMÉSTICOS",
    "UTENSILIOS DE COCINA",
    "JUGUETES",
    "PRENDAS DE VESTIR",
    "CUIDADO PERSONAL",
    "LIMPIEZA",
    "SNACKS",
    "HELADOS DE SALCEDO",
    "HELADOS SALCEDO IVONDY",
    "HELADOS DE SALCEDO MINI",
    "COLADA MORADA",
]

UNIDADES_BASICAS = [
    ("UNIDAD", "und"),
    ("CAJA", "cj"),
    ("DOCENA", "doc"),
    ("PAR", "par"),
    ("PIEZA", "pza"),
    ("PAQUETE", "paq"),
    ("KILOGRAMO", "kg"),
    ("GRAMO", "g"),
    ("LIBRA", "lb"),
    ("LITRO", "lt"),
    ("MILILITRO", "ml"),
    ("GALÓN", "gal"),
    ("METRO", "m"),
    ("CENTÍMETRO", "cm"),
    ("METRO CUADRADO", "m2"),
    ("METRO CÚBICO", "m3"),
    ("BOTELLA", "bot"),
    ("TARRO", "tar"),
    ("TUBO", "tub"),
    ("ROLLO", "rll"),
    ("RESMA", "rsm"),
    ("BOLSA", "bol"),
    ("SOBRE", "sob"),
]


def seed_datos(apps, schema_editor):
    Categoria = apps.get_model("inventario", "Categoria")
    UnidadMedida = apps.get_model("inventario", "UnidadMedida")

    padre_tecnologia, _ = Categoria.objects.get_or_create(
        nombre="Categorías de tecnología",
        defaults={"descripcion": "Categorías de tecnología", "usuario_crea": 1},
    )
    for nombre in CATEGORIAS_TECNOLOGIA:
        Categoria.objects.get_or_create(
            nombre=nombre,
            defaults={
                "categoria_padre": padre_tecnologia,
                "descripcion": "Categoría de tecnología",
                "usuario_crea": 1,
            },
        )

    padre_otras, _ = Categoria.objects.get_or_create(
        nombre="Otras categorías",
        defaults={"descripcion": "Otras categorías", "usuario_crea": 1},
    )
    for nombre in CATEGORIAS_OTRAS:
        Categoria.objects.get_or_create(
            nombre=nombre,
            defaults={
                "categoria_padre": padre_otras,
                "descripcion": "Otra categoría",
                "usuario_crea": 1,
            },
        )

    for nombre, abreviatura in UNIDADES_BASICAS:
        UnidadMedida.objects.get_or_create(
            nombre=nombre,
            defaults={"abreviatura": abreviatura, "usuario_crea": 1},
        )


def reverse_seed(apps, schema_editor):
    Categoria = apps.get_model("inventario", "Categoria")
    UnidadMedida = apps.get_model("inventario", "UnidadMedida")
    Categoria.objects.filter(
        nombre__in=CATEGORIAS_TECNOLOGIA + CATEGORIAS_OTRAS
        + ["Categorías de tecnología", "Otras categorías"]
    ).delete()
    UnidadMedida.objects.filter(
        nombre__in=[n for n, _ in UNIDADES_BASICAS]
    ).delete()


class Migration(migrations.Migration):
    dependencies = [
        ("inventario", "0010_alter_proveedorproducto_unique_together_and_more"),
    ]
    operations = [
        migrations.RunPython(seed_datos, reverse_seed),
    ]

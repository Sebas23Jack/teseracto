from django.db import migrations


INSTITUCIONES = [
    ("Banco Pichincha", "Banco"),
    ("Banco Guayaquil", "Banco"),
    ("Banco del Pacífico", "Banco"),
    ("Banco Produbanco", "Banco"),
    ("Banco Internacional", "Banco"),
    ("Banco Bolivariano", "Banco"),
    ("Banco de Machala", "Banco"),
    ("Banco de Loja", "Banco"),
    ("Banco Austro", "Banco"),
    ("Banco Solidario", "Banco"),
    ("Banco Amibank", "Banco"),
    ("Cooperativa de Ahorro y Crédito Jardín Azuayo", "Cooperativa"),
    ("Cooperativa de Ahorro y Crédito Juventud Ecuatoriana Progresista (JEP)", "Cooperativa"),
    ("Cooperativa de Ahorro y Crédito Alianza del Valle", "Cooperativa"),
    ("Cooperativa de Ahorro y Crédito Andalucía", "Cooperativa"),
]


def seed_instituciones(apps, schema_editor):
    InstitucionFinanciera = apps.get_model("caja", "InstitucionFinanciera")
    for nombre, descripcion in INSTITUCIONES:
        InstitucionFinanciera.objects.get_or_create(
            nombre=nombre,
            defaults={"descripcion": descripcion, "usuario_crea": 1},
        )


def reverse_seed(apps, schema_editor):
    InstitucionFinanciera = apps.get_model("caja", "InstitucionFinanciera")
    InstitucionFinanciera.objects.filter(
        nombre__in=[n for n, _ in INSTITUCIONES]
    ).delete()


class Migration(migrations.Migration):
    dependencies = [
        ("caja", "0001_initial"),
    ]
    operations = [
        migrations.RunPython(seed_instituciones, reverse_seed),
    ]

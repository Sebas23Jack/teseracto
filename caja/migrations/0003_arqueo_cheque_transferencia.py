from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("caja", "0002_seed_instituciones_financieras"),
    ]
    operations = [
        migrations.AddField(
            model_name="caja",
            name="monto_fisico_cheque_arqueo",
            field=models.DecimalField(decimal_places=2, default=0, max_digits=12),
        ),
        migrations.AddField(
            model_name="caja",
            name="monto_fisico_transferencia_arqueo",
            field=models.DecimalField(decimal_places=2, default=0, max_digits=12),
        ),
    ]

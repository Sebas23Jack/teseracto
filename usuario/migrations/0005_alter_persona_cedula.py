from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('usuario', '0004_empleado_porcentaje_cliente_and_more'),
    ]

    operations = [
        migrations.AlterField(
            model_name='persona',
            name='cedula',
            field=models.CharField(blank=True, max_length=20, null=True, unique=True),
        ),
    ]
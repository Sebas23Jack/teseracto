from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('menu', '0009_add_auditoria_menu'),
    ]

    operations = [
        migrations.RunSQL(
            sql="SELECT setval('menu_id_seq', COALESCE((SELECT MAX(id) FROM menu), 1));",
            reverse_sql="SELECT setval('menu_id_seq', 1);",
        ),
    ]

from django.db import migrations


ICONOS = {
    1: "fas fa-speedometer",
    2: "fas fa-shield-alt",
    3: "fas fa-cart-shopping",
    4: "fas fa-user-tie",
    5: "fas fa-cash-register",
    6: "fas fa-plus-circle",
    7: "fas fa-list-ul",
    8: "fas fa-file-invoice",
    9: "fas fa-boxes-stacked",
    10: "fas fa-box",
    11: "fas fa-tags",
    12: "fas fa-bookmark",
    13: "fas fa-ruler-combined",
    14: "fas fa-warehouse",
    15: "fas fa-truck",
    16: "fas fa-plus-circle",
    17: "fas fa-list-ul",
    18: "fas fa-money-bill-wave",
    19: "fas fa-cash",
    20: "fas fa-plus-circle",
    21: "fas fa-building",
    22: "fas fa-building-columns",
    23: "fas fa-gear",
    24: "fas fa-users",
    25: "fas fa-id-badge",
    26: "fas fa-user-group",
    27: "fas fa-user-pen",
    28: "fas fa-key",
    29: "fas fa-user-plus",
    30: "fas fa-truck-field",
    31: "fas fa-robot",
    32: "fas fa-comments",
    33: "fas fa-file-pdf",
}


def update_iconos(apps, schema_editor):
    Menu = apps.get_model("menu", "Menu")
    for menu_id, icono in ICONOS.items():
        Menu.objects.filter(id=menu_id).update(icono=icono)


def reverse_update(apps, schema_editor):
    pass


class Migration(migrations.Migration):
    dependencies = [
        ("menu", "0006_normalizar_menu"),
    ]
    operations = [
        migrations.RunPython(update_iconos, reverse_update),
    ]

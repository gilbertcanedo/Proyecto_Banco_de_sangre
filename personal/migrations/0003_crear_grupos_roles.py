from django.db import migrations

GRUPOS_NUEVOS = [
    "Recepcionista",
    "Laboratorista",
    "Produccion",
    "Almacenero",
    "Distribuidor",
    "Configurador",
    "Supervisor",
]


def crear_grupos(apps, schema_editor):
    Group = apps.get_model("auth", "Group")
    for nombre in GRUPOS_NUEVOS:
        Group.objects.get_or_create(name=nombre)


def eliminar_grupos(apps, schema_editor):
    Group = apps.get_model("auth", "Group")
    Group.objects.filter(name__in=GRUPOS_NUEVOS).delete()


class Migration(migrations.Migration):

    dependencies = [
        ("personal", "0002_personalresponsable_activo_personalresponsable_cargo_and_more"),
        ("auth", "0012_alter_user_first_name_max_length"),
    ]

    operations = [
        migrations.RunPython(crear_grupos, eliminar_grupos),
    ]

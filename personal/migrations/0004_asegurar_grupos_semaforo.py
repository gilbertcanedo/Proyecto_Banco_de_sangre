from django.db import migrations

# Los 3 grupos del semáforo original (core/views.py) nunca existían como filas
# reales en auth_group -- el código los referenciaba por nombre pero nadie los
# había creado. Se agregan aquí de forma idempotente (get_or_create) para que
# el semáforo funcione con usuarios no-superusuario. No se modifica ni se
# elimina nada existente.
GRUPOS_SEMAFORO = [
    "Banco_de_Sangre",
    "Transfusion",
    "PNS",
]


def crear_grupos(apps, schema_editor):
    Group = apps.get_model("auth", "Group")
    for nombre in GRUPOS_SEMAFORO:
        Group.objects.get_or_create(name=nombre)


def eliminar_grupos_reversa(apps, schema_editor):
    # No revertir: estos grupos son parte del semáforo original y no deben
    # eliminarse aunque se revierta esta migración de datos.
    pass


class Migration(migrations.Migration):

    dependencies = [
        ("personal", "0003_crear_grupos_roles"),
    ]

    operations = [
        migrations.RunPython(crear_grupos, eliminar_grupos_reversa),
    ]

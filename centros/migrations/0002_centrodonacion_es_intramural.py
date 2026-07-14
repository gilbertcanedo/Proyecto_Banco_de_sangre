from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('centros', '0001_initial'),
    ]

    operations = [
        migrations.AddField(
            model_name='centrodonacion',
            name='es_intramural',
            field=models.BooleanField(default=False),
        ),
    ]

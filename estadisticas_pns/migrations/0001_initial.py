from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
    ]

    operations = [
        migrations.CreateModel(
            name='ConfiguracionPNS',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('banco_nombre', models.CharField(blank=True, max_length=200)),
                ('sector_salud', models.CharField(blank=True, max_length=200)),
                ('municipio', models.CharField(blank=True, max_length=200)),
                ('departamento', models.CharField(blank=True, max_length=200)),
                ('director', models.CharField(blank=True, max_length=200)),
                ('responsable_info', models.CharField(blank=True, max_length=200)),
            ],
            options={
                'verbose_name': 'Configuracion PNS',
                'verbose_name_plural': 'Configuracion PNS',
                'db_table': 'configuracion_pns',
            },
        ),
    ]

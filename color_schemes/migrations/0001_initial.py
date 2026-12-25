import color_schemes.presets
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
    ]

    operations = [
        migrations.CreateModel(
            name='ColorScheme',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('light_preset', models.CharField(choices=color_schemes.presets.preset_choices, default='lavanta', max_length=40, verbose_name='Açık mod')),
                ('dark_preset', models.CharField(choices=color_schemes.presets.preset_choices, default='lavanta', max_length=40, verbose_name='Koyu mod')),
                ('starts_on', models.DateField(blank=True, null=True, verbose_name='Başlangıç günü')),
                ('ends_on', models.DateField(blank=True, null=True, verbose_name='Bitiş günü')),
                ('updated_at', models.DateTimeField(auto_now=True, verbose_name='Son kayıt')),
            ],
            options={
                'verbose_name': 'Renk düzeni',
                'verbose_name_plural': 'Renk düzenleri',
                'ordering': ['-updated_at'],
            },
        ),
    ]

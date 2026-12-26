from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('logs', '0007_rename_turnstile_action'),
    ]

    operations = [
        migrations.AlterField(
            model_name='bannedip',
            name='ip',
            field=models.GenericIPAddressField(help_text="Bu IP'den gelen istekler 403 alır.", unique=True, verbose_name='IP'),
        ),
    ]

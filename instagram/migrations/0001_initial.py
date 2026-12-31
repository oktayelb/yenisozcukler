import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        ('words', '0010_fill_foreign_words'),
    ]

    operations = [
        migrations.CreateModel(
            name='UnsharedWord',
            fields=[
            ],
            options={
                'verbose_name': 'Paylaşılacak sözcük',
                'verbose_name_plural': 'Paylaşılacak sözcükler',
                'proxy': True,
                'indexes': [],
                'constraints': [],
            },
            bases=('words.word',),
        ),
        migrations.CreateModel(
            name='InstagramPost',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('caption', models.TextField(blank=True, verbose_name='Açıklama')),
                ('media_id', models.CharField(blank=True, max_length=40, verbose_name='Instagram numarası')),
                ('shared_at', models.DateTimeField(auto_now_add=True, verbose_name='Paylaşılma zamanı')),
                ('word', models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, related_name='instagram_post', to='words.word', verbose_name='Sözcük')),
            ],
            options={
                'verbose_name': 'Paylaşılan sözcük',
                'verbose_name_plural': 'Paylaşılanlar',
                'ordering': ['-shared_at'],
            },
        ),
    ]

from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        ('words', '0005_remove_author'),
    ]

    operations = [
        migrations.SeparateDatabaseAndState(
            state_operations=[
                migrations.CreateModel(
                    name='Category',
                    fields=[
                        ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                        ('name', models.CharField(max_length=30)),
                        ('slug', models.SlugField(unique=True)),
                        ('description', models.CharField(max_length=150)),
                        ('order', models.IntegerField(default=0)),
                        ('is_active', models.BooleanField(default=True)),
                    ],
                    options={
                        'verbose_name_plural': 'Categories',
                        'db_table': 'words_category',
                        'ordering': ['order', 'name'],
                    },
                ),
            ],
            database_operations=[],
        ),
    ]

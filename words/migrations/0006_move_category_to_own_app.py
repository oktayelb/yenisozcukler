from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('words', '0005_remove_author'),
        ('category', '0001_initial'),
    ]

    operations = [
        migrations.SeparateDatabaseAndState(
            state_operations=[
                migrations.AlterField(
                    model_name='word',
                    name='categories',
                    field=models.ManyToManyField(blank=True, related_name='words', to='category.category'),
                ),
                migrations.DeleteModel(
                    name='Category',
                ),
            ],
            database_operations=[],
        ),
    ]

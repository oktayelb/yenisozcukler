import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        ('words', '0007_delete_old_vote_models'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.SeparateDatabaseAndState(
            state_operations=[
                migrations.CreateModel(
                    name='Comment',
                    fields=[
                        ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                        ('comment', models.CharField(max_length=200)),
                        ('timestamp', models.DateTimeField(auto_now_add=True)),
                        ('score', models.IntegerField(db_index=True, default=0)),
                        ('user', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='comments', to=settings.AUTH_USER_MODEL)),
                        ('word', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='comments', to='words.word')),
                    ],
                    options={
                        'db_table': 'words_comment',
                        'indexes': [models.Index(fields=['word', 'timestamp'], name='words_comme_word_id_859436_idx')],
                    },
                ),
            ],
            database_operations=[],
        ),
    ]

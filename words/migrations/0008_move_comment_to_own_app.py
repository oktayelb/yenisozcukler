from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('words', '0007_delete_old_vote_models'),
        ('comments', '0001_initial'),
        ('votes', '0003_point_to_comments_app'),
        ('notifications', '0005_point_to_comments_app'),
    ]

    operations = [
        migrations.SeparateDatabaseAndState(
            state_operations=[
                migrations.DeleteModel(
                    name='Comment',
                ),
            ],
            database_operations=[],
        ),
    ]

from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('words', '0006_move_category_to_own_app'),
        ('votes', '0002_copy_old_votes'),
    ]

    operations = [
        migrations.DeleteModel(
            name='CommentVote',
        ),
        migrations.DeleteModel(
            name='WordVote',
        ),
    ]

from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('comments', '0001_initial'),
        ('words', '0008_move_comment_to_own_app'),
    ]

    operations = [
        migrations.RenameIndex(
            model_name='comment',
            new_name='comments_co_word_id_8d6c01_idx',
            old_name='words_comme_word_id_859436_idx',
        ),
        migrations.AlterModelTable(
            name='comment',
            table=None,
        ),
    ]

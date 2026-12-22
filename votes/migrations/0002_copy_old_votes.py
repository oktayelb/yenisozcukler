from django.db import migrations

COPY_WORD_VOTES = """
    INSERT INTO votes_vote (user_id, word_id, comment_id, value, timestamp)
    SELECT user_id, word_id, NULL, value, timestamp FROM words_wordvote ORDER BY id
"""

COPY_COMMENT_VOTES = """
    INSERT INTO votes_vote (user_id, word_id, comment_id, value, timestamp)
    SELECT user_id, NULL, comment_id, value, timestamp FROM words_commentvote ORDER BY id
"""

RESTORE_WORD_VOTES = """
    INSERT INTO words_wordvote (user_id, word_id, value, timestamp)
    SELECT user_id, word_id, value, timestamp FROM votes_vote WHERE word_id IS NOT NULL ORDER BY id
"""

RESTORE_COMMENT_VOTES = """
    INSERT INTO words_commentvote (user_id, comment_id, value, timestamp)
    SELECT user_id, comment_id, value, timestamp FROM votes_vote WHERE comment_id IS NOT NULL ORDER BY id
"""


class Migration(migrations.Migration):

    dependencies = [
        ('votes', '0001_initial'),
    ]

    operations = [
        migrations.RunSQL(sql=COPY_WORD_VOTES, reverse_sql=RESTORE_WORD_VOTES),
        migrations.RunSQL(sql=COPY_COMMENT_VOTES, reverse_sql=RESTORE_COMMENT_VOTES),
    ]

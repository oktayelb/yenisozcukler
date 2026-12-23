from django.conf import settings
from django.db import migrations, models


def delete_hidden_notifications(apps, schema_editor):
    Notification = apps.get_model('notifications', 'Notification')
    Notification.objects.filter(is_active=False).delete()


class Migration(migrations.Migration):

    dependencies = [
        ('comments', '0002_rename_table'),
        ('notifications', '0005_point_to_comments_app'),
        ('words', '0008_move_comment_to_own_app'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.RunPython(delete_hidden_notifications, migrations.RunPython.noop),
        migrations.RemoveIndex(
            model_name='notification',
            name='notificatio_recipie_393d29_idx',
        ),
        migrations.AddIndex(
            model_name='notification',
            index=models.Index(fields=['recipient', 'is_read', '-timestamp'], name='notificatio_recipie_b032c9_idx'),
        ),
        migrations.RemoveField(
            model_name='notification',
            name='is_active',
        ),
    ]

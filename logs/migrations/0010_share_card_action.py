from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('logs', '0009_telegram_action'),
    ]

    operations = [
        migrations.AlterField(
            model_name='activitylog',
            name='action',
            field=models.CharField(choices=[('page_view', 'Sayfa görüntüleme'), ('api', 'API isteği'), ('admin', 'Admin paneli'), ('login', 'Giriş'), ('login_failed', 'Başarısız giriş'), ('logout', 'Çıkış'), ('register', 'Kayıt'), ('register_failed', 'Başarısız kayıt'), ('word_add', 'Sözcük ekleme'), ('turnstile_check', 'Robot doğrulaması'), ('comment_add', 'Yorum ekleme'), ('vote', 'Oylama'), ('example_add', 'Örnek cümle ekleme'), ('password_change', 'Şifre değişikliği'), ('username_change', 'Kullanıcı adı değişikliği'), ('notifications_read', 'Bildirim okundu'), ('admin_word_action', 'Admin sözcük işlemi'), ('telegram', 'Telegram'), ('share_card', 'Paylaşım kartı'), ('blocked', 'Engellendi'), ('ban_pass', 'Yasak doğrulamayla aşıldı'), ('ban_pass_failed', 'Yasak doğrulaması başarısız')], default='page_view', max_length=24, verbose_name='Eylem'),
        ),
    ]

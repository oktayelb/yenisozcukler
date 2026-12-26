from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.urls import reverse

from telegram_bot import client
from telegram_bot.messages import NO_BUTTONS


class Command(BaseCommand):
    help = 'Telegram botunu siteye bağlar ve sohbete bir deneme mesajı gönderir.'

    def add_arguments(self, parser):
        parser.add_argument('site', help='Sitenin adresi, örneğin https://yenisozcukler.com')

    def handle(self, *args, **options):
        for name in ('TELEGRAM_BOT_TOKEN', 'TELEGRAM_CHAT_ID', 'TELEGRAM_WEBHOOK_SECRET'):
            if not getattr(settings, name):
                raise CommandError(f'.env dosyasında {name} eksik.')

        url = options['site'].rstrip('/') + reverse('receive_telegram_update')
        if not client.set_webhook(url):
            raise CommandError('Telegram site adresini kabul etmedi.')
        if not client.send_message('Yeni sözcükler bu sohbete gelecek.', NO_BUTTONS):
            raise CommandError('Deneme mesajı gönderilemedi. TELEGRAM_CHAT_ID doğru mu?')

        self.stdout.write(f'Bot bağlandı: {url}')

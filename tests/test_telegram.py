import json
from io import StringIO
from unittest.mock import patch

import requests
from django.contrib.auth.models import User
from django.core.management import CommandError, call_command
from django.test import TestCase, override_settings
from django.urls import reverse

from logs.models import ActivityLog
from words.models import REJECTION_REASONS, Word

from .helpers import _make_approved_word, _make_pending_word

CHAT_ID = '42'
SECRET = 'webhook-sirri'
WORD_MESSAGE_ID = 900


@override_settings(
    TELEGRAM_BOT_TOKEN='bot-anahtari',
    TELEGRAM_CHAT_ID=CHAT_ID,
    TELEGRAM_WEBHOOK_SECRET=SECRET,
    RATELIMIT_ENABLE=False,
)
class TelegramTestCase(TestCase):

    def setUp(self):
        patcher = patch('telegram_bot.client.requests.post')
        self.telegram = patcher.start()
        self.telegram.return_value.json.return_value = {'ok': True}
        self.addCleanup(patcher.stop)

        self.author = User.objects.create_user(username='yazar', password='pass123')
        self.word = _make_pending_word(user=self.author)

    def _sent(self, method):
        bodies = []
        for call in self.telegram.call_args_list:
            if call.args[0].endswith(f'/{method}'):
                bodies.append(call.kwargs['json'])
        return bodies

    def _update(self, update, secret=SECRET):
        return self.client.post(
            reverse('receive_telegram_update'),
            data=json.dumps(update),
            content_type='application/json',
            headers={'X-Telegram-Bot-Api-Secret-Token': secret},
        )

    def _press(self, data, chat_id=CHAT_ID, **kwargs):
        return self._update({'callback_query': {
            'id': 'basis-1',
            'data': data,
            'message': {'message_id': WORD_MESSAGE_ID, 'chat': {'id': int(chat_id)}},
        }}, **kwargs)

    def _reply(self, text, prompt):
        return self._update({'message': {
            'message_id': 902,
            'chat': {'id': int(CHAT_ID)},
            'text': text,
            'reply_to_message': {'message_id': 901, 'text': prompt},
        }})

    def _buttons(self, body):
        return [button for row in body['reply_markup']['inline_keyboard'] for button in row]

    def _word_status(self):
        self.word.refresh_from_db()
        return self.word.status


class NewWordMessageTests(TelegramTestCase):

    def _submit(self):
        self.client.force_login(self.author)
        return self.client.post(
            reverse('add_word'),
            data=json.dumps({
                'word': 'gözaydın', 'definition': 'yeni tanım', 'example': 'Örnek cümle.', 'etymology': 'göz + aydın',
            }),
            content_type='application/json',
        )

    def test_new_word_arrives_with_its_details_and_two_buttons(self):
        self.assertEqual(self._submit().status_code, 200)

        word = Word.objects.get(word='gözaydın')
        message = self._sent('sendMessage')[0]
        self.assertEqual(message['chat_id'], CHAT_ID)
        for detail in ('gözaydın', 'yeni tanım', 'Örnek cümle.', 'göz + aydın', 'yazar', 'bekleyen sözcük: 2'):
            self.assertIn(detail, message['text'])
        self.assertEqual(self._buttons(message), [
            {'text': 'Onayla', 'callback_data': f'approve:{word.id}'},
            {'text': 'Reddet', 'callback_data': f'choose_reason:{word.id}'},
        ])

    def test_word_is_saved_when_telegram_is_unreachable(self):
        self.telegram.side_effect = requests.ConnectionError('https://api.telegram.org/botbot-anahtari/sendMessage')
        with self.assertLogs('telegram_bot.client', level='ERROR') as logs:
            response = self._submit()

        self.assertEqual(response.status_code, 200)
        self.assertTrue(Word.objects.filter(word='gözaydın').exists())
        self.assertNotIn('bot-anahtari', ''.join(logs.output))

    def test_word_is_saved_when_the_bot_breaks(self):
        self.telegram.side_effect = RuntimeError
        with self.assertLogs('telegram_bot.messages', level='ERROR'):
            response = self._submit()

        self.assertEqual(response.status_code, 200)
        self.assertEqual(Word.objects.filter(word='gözaydın').count(), 1)

    def test_word_is_saved_when_telegram_answers_nonsense(self):
        self.telegram.return_value.json.return_value = ['beklenmeyen']
        with self.assertLogs('telegram_bot.messages', level='ERROR'):
            self.assertEqual(self._submit().status_code, 200)

    @override_settings(DEBUG=True)
    def test_nothing_is_sent_in_development(self):
        self.assertEqual(self._submit().status_code, 200)
        self.telegram.assert_not_called()

    @override_settings(TELEGRAM_BOT_TOKEN='')
    def test_nothing_is_sent_without_a_token(self):
        self.assertEqual(self._submit().status_code, 200)
        self.telegram.assert_not_called()


class DecisionTests(TelegramTestCase):

    def test_approve_publishes_the_word_and_removes_the_buttons(self):
        self.assertEqual(self._press(f'approve:{self.word.id}').status_code, 200)

        self.assertEqual(self._word_status(), 'approved')
        message = self._sent('editMessageText')[0]
        self.assertEqual(message['message_id'], WORD_MESSAGE_ID)
        self.assertIn('Onaylandı', message['text'])
        self.assertEqual(self._buttons(message), [])
        self.assertEqual(self._sent('answerCallbackQuery'), [{'callback_query_id': 'basis-1'}])

    def test_reject_first_offers_the_reasons_of_the_admin_panel(self):
        self._press(f'choose_reason:{self.word.id}')

        self.assertEqual(self._word_status(), 'pending')
        labels = [button['text'] for button in self._buttons(self._sent('editMessageText')[0])]
        admin_labels = [label for _, label in REJECTION_REASONS]
        self.assertEqual(labels, admin_labels + ['Özel sebep yaz...', 'Vazgeç'])

    def test_every_reason_button_rejects_with_its_own_reason(self):
        self._press(f'choose_reason:{self.word.id}')
        buttons = self._buttons(self._sent('editMessageText')[0])

        for button, (reason, _) in zip(buttons, REJECTION_REASONS):
            with self.subTest(reason=reason):
                Word.objects.filter(pk=self.word.pk).update(status='pending', rejection_reason='')
                self._press(button['callback_data'])
                self.assertEqual(self._word_status(), 'rejected')
                self.assertEqual(self.word.rejection_reason, reason)

    def test_rejection_notifies_the_author_once(self):
        self._press(f'reject:{self.word.id}:1')
        self._press(f'reject:{self.word.id}:2')

        notification = self.author.notifications.get()
        self.assertEqual(notification.notification_type, 'word_rejected')
        self.assertEqual(notification.message, REJECTION_REASONS[1][0])

    def test_cancel_brings_back_the_first_buttons(self):
        self._press(f'cancel:{self.word.id}')

        self.assertEqual(self._word_status(), 'pending')
        labels = [button['text'] for button in self._buttons(self._sent('editMessageText')[0])]
        self.assertEqual(labels, ['Onayla', 'Reddet'])

    def test_custom_reason_is_taken_from_the_reply(self):
        self._press(f'write_reason:{self.word.id}')
        prompt = self._sent('sendMessage')[0]
        self.assertTrue(prompt['reply_markup']['force_reply'])

        self._reply('Yazım hatası var.', prompt['text'])

        self.assertEqual(self._word_status(), 'rejected')
        self.assertEqual(self.word.rejection_reason, 'Yazım hatası var.')
        message = self._sent('editMessageText')[-1]
        self.assertEqual(message['message_id'], WORD_MESSAGE_ID)
        self.assertIn('Reddedildi: Yazım hatası var.', message['text'])

    def test_too_long_custom_reason_is_asked_again(self):
        self._press(f'write_reason:{self.word.id}')
        prompt = self._sent('sendMessage')[0]

        self._reply('a' * 301, prompt['text'])

        self.assertEqual(self._word_status(), 'pending')
        self.assertEqual(self._sent('sendMessage'), [prompt, prompt])

    def test_old_message_cannot_change_a_decided_word(self):
        approved = _make_approved_word(user=self.author)
        self._press(f'reject:{approved.id}:0')

        approved.refresh_from_db()
        self.assertEqual(approved.status, 'approved')
        self.assertIn('Onaylandı', self._sent('editMessageText')[0]['text'])

    def test_deleted_word_is_reported(self):
        word_id = self.word.id
        self.word.delete()
        self.assertEqual(self._press(f'approve:{word_id}').status_code, 200)
        self.assertIn('silinmiş', self._sent('editMessageText')[0]['text'])

    def test_broken_update_is_logged_and_changes_nothing(self):
        with self.assertLogs('telegram_bot.views', level='ERROR'):
            self.assertEqual(self._press(f'reject:{self.word.id}:99').status_code, 200)
        self.assertEqual(self._word_status(), 'pending')

    def test_decision_is_written_to_the_activity_log(self):
        self._press(f'approve:{self.word.id}')

        row = ActivityLog.objects.get(path=reverse('receive_telegram_update'))
        self.assertEqual(row.action, 'telegram')
        self.assertEqual(row.detail, f'"bekliyor" (#{self.word.id}) onaylandı')


class WebhookSecurityTests(TelegramTestCase):

    def test_wrong_secret_is_refused(self):
        self.assertEqual(self._press(f'approve:{self.word.id}', secret='tahmin').status_code, 403)
        self.assertEqual(self._word_status(), 'pending')

    @override_settings(TELEGRAM_WEBHOOK_SECRET='')
    def test_missing_secret_setting_refuses_everything(self):
        self.assertEqual(self._press(f'approve:{self.word.id}', secret='').status_code, 403)
        self.assertEqual(self._word_status(), 'pending')

    def test_other_chats_are_ignored(self):
        self.assertEqual(self._press(f'approve:{self.word.id}', chat_id='99').status_code, 200)
        self.assertEqual(self._word_status(), 'pending')
        self.telegram.assert_not_called()


class SetWebhookCommandTests(TelegramTestCase):

    def test_registers_the_address_and_sends_a_test_message(self):
        output = StringIO()
        call_command('set_telegram_webhook', 'https://ornek.com/', stdout=output)

        webhook = self._sent('setWebhook')[0]
        self.assertEqual(webhook['url'], 'https://ornek.com/api/telegram-update')
        self.assertEqual(webhook['secret_token'], SECRET)
        self.assertEqual(len(self._sent('sendMessage')), 1)
        self.assertIn(webhook['url'], output.getvalue())

    @override_settings(TELEGRAM_CHAT_ID='')
    def test_names_the_missing_setting(self):
        with self.assertRaisesMessage(CommandError, 'TELEGRAM_CHAT_ID'):
            call_command('set_telegram_webhook', 'https://ornek.com')
        self.telegram.assert_not_called()
